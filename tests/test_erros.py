"""Erros mapeados: cada falha conhecida tem código fixo, mensagem e “o que fazer” (janela, --json e MCP)."""
import contextlib
import io
import json

import pytest

from markinho import ConversionError, convert
from markinho import errors


def _code(path, engine="auto"):
    with pytest.raises(ConversionError) as info:
        convert(path, engine)
    return info.value.code


def test_codigos_dos_erros_comuns(tmp_path):
    import pypdf

    (tmp_path / "x.docx").write_bytes(b"isto nao e um docx")
    (tmp_path / "y.xyz").write_text("a", encoding="utf-8")
    w = pypdf.PdfWriter()
    w.add_blank_page(100, 100)
    w.encrypt("abc")
    w.write(str(tmp_path / "s.pdf"))
    assert _code(tmp_path / "nada.pdf") == "arquivo_nao_encontrado"
    assert _code(tmp_path / "y.xyz") == "formato_nao_suportado"
    assert _code(tmp_path / "s.pdf") == "pdf_com_senha"
    assert _code(tmp_path / "x.docx", "native") == "arquivo_danificado"


def test_todo_codigo_tem_dica_e_nao_muda_com_o_idioma():
    from markinho import i18n

    pt = errors.hints()
    try:
        i18n.set_language_for_tests("en")
        en = errors.hints()
    finally:
        i18n.set_language_for_tests("pt")
    assert set(pt) == set(en) == set(errors.CODES)
    assert all(v.strip() for v in pt.values()) and pt["pdf_com_senha"] != en["pdf_com_senha"]


def test_classificacao_por_tipo_e_por_texto():
    assert errors.code_of(PermissionError("x")) == "sem_permissao"
    assert errors.code_of(MemoryError()) == "memoria_insuficiente"
    assert errors.code_of(RuntimeError("EOF marker not found")) == "arquivo_danificado"
    assert errors.code_of(RuntimeError("algo estranho")) == errors.UNKNOWN
    assert errors.classify(RuntimeError("algo estranho")) == "falha_no_motor"
    assert errors.code_of(errors.CodedError("pdf_escaneado", "x")) == "pdf_escaneado"
    from markinho.ocr import OcrTimeout

    assert errors.code_of(OcrTimeout("lento")) == "tempo_esgotado"
    from markinho.core import CANCELLED

    assert ConversionError(CANCELLED).code == "cancelado" and errors.user_text(ConversionError(CANCELLED)) == CANCELLED


def test_mensagem_para_a_pessoa_traz_o_que_fazer():
    exc = ConversionError("PDF protegido por senha.", "pdf_com_senha")
    text = errors.user_text(exc)
    assert text.startswith("PDF protegido por senha.") and "O que fazer:" in text and "cópia" in text
    assert errors.to_json(exc) == {"code": "pdf_com_senha", "message": "PDF protegido por senha.",
                                   "hint": errors.hint("pdf_com_senha")}


def test_json_do_terminal_tem_codigo_e_dica(tmp_path):
    from markinho.__main__ import cli

    (tmp_path / "y.xyz").write_text("a", encoding="utf-8")
    buf, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(buf), contextlib.redirect_stderr(err):
        code = cli([str(tmp_path / "y.xyz"), "--json", "-o", str(tmp_path / "o.md")])
    data = json.loads(buf.getvalue())
    f = data["files"][0]
    assert code == 1 and f["status"] == "error" and f["error_code"] == "formato_nao_suportado" and f["hint"]
    assert "[formato_nao_suportado]" in err.getvalue() and "O que fazer:" in err.getvalue()


def test_erro_do_mcp_comeca_pelo_codigo(tmp_path, monkeypatch):
    pytest.importorskip("mcp")
    from markinho import mcp_server

    @mcp_server._tool_errors
    def ferramenta():
        raise ConversionError("PDF protegido por senha.", "pdf_com_senha")

    with pytest.raises(Exception) as info:
        ferramenta()
    msg = str(info.value)
    assert msg.startswith("[pdf_com_senha] PDF protegido por senha.") and "O que fazer:" in msg


def test_pdf_vazio_ou_que_nao_e_pdf_vira_arquivo_danificado():
    from markinho.errors import classify
    assert classify(RuntimeError("No /Root object! - Is this really a PDF?")) == "arquivo_danificado"


@pytest.mark.parametrize("lang,trecho", [("pt", "danificado"), ("en", "damaged"), ("es", "dañado")])
def test_motivo_do_erro_sai_no_idioma_da_interface(tmp_path, lang, trecho):
    """O texto técnico da biblioteca vem em inglês; a pessoa lê o motivo no idioma que escolheu."""
    from markinho import convert, i18n
    f = tmp_path / "quebrado.docx"
    f.write_text("isto nao e docx")
    try:
        i18n.set_language_for_tests(lang)
        with pytest.raises(Exception) as e:
            convert(f, fallback=False)
        assert trecho in str(e.value) and "Package not found" not in str(e.value)
    finally:
        i18n.set_language_for_tests("pt")


def test_erro_do_sistema_sai_no_idioma_da_interface(monkeypatch):
    import errno

    from markinho import errors
    exc = FileExistsError(errno.EEXIST, "File exists", "x")
    assert errors.os_reason(exc) == "já existe um arquivo ou pasta com esse nome"
    assert errors.reason(exc, "falha_no_motor") == "já existe um arquivo ou pasta com esse nome"
    assert errors.os_reason(OSError(errno.ENOSPC, "No space left")) == "o disco está cheio"
    assert errors.os_reason(OSError(9999, "Algo raro")) == "Algo raro"
