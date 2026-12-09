"""Arquivos maliciosos: bomba de compressão, partes gigantes, páginas enormes, nomes e extensões."""
import io
import zipfile

import pytest

from markinho import convert
from markinho.assets import AssetSink
from markinho.core import ConversionError
from markinho.naming import validate
from markinho.safety import UnsafeFileError, check_zip, read_zip_member, safe_resolution


def _zip(path, entries):
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as zf:
        for name, data in entries.items():
            zf.writestr(name, data)
    return path


def test_zip_bomb_is_refused_before_opening(tmp_path):
    # 40 MB de zeros viram ~40 KB compactados: expansão ~1000×
    bomb = _zip(tmp_path / "relatorio.docx", {"word/document.xml": b"\0" * (40 * 1024 ** 2)})
    with pytest.raises(UnsafeFileError):
        check_zip(bomb)
    with pytest.raises(ConversionError, match="segurança"):
        convert(bomb)


def test_normal_office_file_passes(tmp_path):
    from pathlib import Path

    check_zip(Path(__file__).resolve().parent.parent / "exemplos" / "relatorio.docx")
    check_zip(tmp_path / "nao_existe.zip")                 # não é ZIP: não faz nada


def test_read_zip_member_caps_size():
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("a.txt", b"x" * 5000)
    with zipfile.ZipFile(buf) as zf:
        assert len(read_zip_member(zf, "a.txt", limit=5000)) == 5000
        with pytest.raises(UnsafeFileError):
            read_zip_member(zf, "a.txt", limit=1000)


def test_huge_pdf_page_resolution_is_limited():
    assert safe_resolution(595, 842, 300) == 300               # A4: resolução pedida
    giant = safe_resolution(200 * 72, 200 * 72, 300)            # página de 200 × 200 polegadas
    assert (200 * giant) ** 2 <= 40_000_000 * 1.01


def test_asset_extension_from_document_is_sanitized():
    sink = AssetSink("doc_assets")
    ref = sink.add(b"MZ\x90\x00 fake", ".exe")
    assert ref.endswith(".png)") and all(k.endswith(".png") for k in sink.files)


def test_nested_template_fields_are_rejected():
    assert validate("{n:{nome}}")
    assert validate("{nome.__class__}")
    assert validate("{n}_{nome}") is None


@pytest.mark.parametrize("make", [
    lambda n: ("chunk", "# " + "a" + " " * n + "b\n\ntexto"),
    lambda n: ("san", "<img " + "src='" * n),
    lambda n: ("san", "<script>" * n),
    lambda n: ("san", "<a" + " " * n + "onx"),
    lambda n: ("llm", "<!--" * n),
])
def test_no_slow_regex_on_crafted_text(make):
    """Textos preparados para travar expressões regulares precisam terminar rápido."""
    import time

    from markinho.chunker import chunk_markdown
    from markinho.postprocess import apply_profile
    from markinho.sanitize import sanitize_markdown

    kind, text = make(100_000)
    t = time.time()
    if kind == "chunk":
        chunk_markdown(text, 1500, 100, "title")
    elif kind == "san":
        sanitize_markdown(text)
    else:
        apply_profile(text, "llm")
    assert time.time() - t < 3


def test_describe_only_local_ollama():
    from markinho.describe import _request

    with pytest.raises(ValueError):
        _request("http://exemplo.com:11434/api/tags")


def _to_strict(src, dst):
    """Salva uma cópia como o Office faz no “Strict Open XML” (só os endereços de nome mudam)."""
    from markinho.safety import _STRICT_NS

    with zipfile.ZipFile(src) as zin, zipfile.ZipFile(dst, "w", zipfile.ZIP_DEFLATED) as zout:
        for info in zin.infolist():
            data = zin.read(info)
            if info.filename.endswith((".xml", ".rels")):
                for strict, common in _STRICT_NS:
                    data = data.replace(common, strict)
            zout.writestr(info.filename, data)
    return dst


def test_word_strict_abre_no_nativo(tmp_path):
    import docx

    from markinho.safety import is_strict_ooxml, ooxml_source

    d = docx.Document()
    d.add_heading("Relatório anual", 1)
    d.add_paragraph("Primeiro parágrafo com acentuação.")
    d.save(tmp_path / "comum.docx")
    f = _to_strict(tmp_path / "comum.docx", tmp_path / "estrito.docx")
    assert b"purl.oclc.org" in zipfile.ZipFile(f).read("word/document.xml")
    assert is_strict_ooxml(f) and not is_strict_ooxml(tmp_path / "comum.docx")
    assert ooxml_source(tmp_path / "comum.docx") == str(tmp_path / "comum.docx")    # comum: sem cópia
    r = convert(f, "native")
    assert "# Relatório anual" in r.markdown and "Primeiro parágrafo com acentuação." in r.markdown
    assert not r.warnings


def test_planilha_e_apresentacao_strict(tmp_path):
    from openpyxl import Workbook
    from pptx import Presentation

    wb = Workbook()
    wb.active.append(["Produto", "Preço"])
    wb.active.append(["Café", 12])
    wb.save(tmp_path / "c.xlsx")
    prs = Presentation()
    s = prs.slides.add_slide(prs.slide_layouts[1])
    s.shapes.title.text = "Resultados"
    s.placeholders[1].text = "Vendas subiram"
    prs.save(tmp_path / "c.pptx")
    x = convert(_to_strict(tmp_path / "c.xlsx", tmp_path / "e.xlsx"), "native").markdown
    p = convert(_to_strict(tmp_path / "c.pptx", tmp_path / "e.pptx"), "native").markdown
    assert "Café" in x and "12" in x
    assert "Resultados" in p and "Vendas subiram" in p


def test_texto_escondido_no_word_strict_e_achado(tmp_path):
    import docx

    from markinho import injection as inj

    d = docx.Document()
    d.add_paragraph("Texto normal.")
    d.add_paragraph().add_run("conteudo oculto marcado como vanish para a IA ler escondido").font.hidden = True
    d.save(tmp_path / "c.docx")
    f = _to_strict(tmp_path / "c.docx", tmp_path / "e.docx")
    assert [how for _, _, how in inj.hidden_docx(f)] == ["vanish"]


def test_latex_nao_le_outros_arquivos_do_computador(tmp_path):
    """Auditoria PYA: \\input{...} num .tex trazia outro arquivo para o resultado (o Pandoc agora roda com --sandbox)."""
    from markinho.engines import ENGINES

    if not ENGINES["pandoc"].available()[0]:
        pytest.skip("Pandoc não instalado")
    segredo = tmp_path / "fora" / "segredo.txt"
    segredo.parent.mkdir()
    segredo.write_text("SEGREDO-DE-TESTE-123", encoding="utf-8")
    tex = tmp_path / "doc" / "a.tex"
    tex.parent.mkdir()
    tex.write_text("\\documentclass{article}\\begin{document}\nOla\n\\input{%s}\n\\end{document}\n"
                   % segredo.as_posix(), encoding="utf-8")
    r = convert(tex, "auto")
    assert "Ola" in r.markdown and "SEGREDO" not in r.markdown


def test_imagem_de_fora_da_pasta_nao_entra_no_resultado(tmp_path):
    """Auditoria PYA: ![](/caminho/qualquer) num .md copiava um arquivo de fora da pasta do documento."""
    from PIL import Image

    from markinho.postprocess import OutputOptions

    fora = tmp_path / "fora"
    doc = tmp_path / "doc"
    fora.mkdir()
    (doc / "img").mkdir(parents=True)
    Image.new("RGB", (4, 4), "red").save(fora / "foto.png")
    Image.new("RGB", (4, 4), "blue").save(doc / "img" / "minha.png")
    (doc / "img" / "nao_e_imagem.png").write_text("senha=123", encoding="utf-8")
    md = doc / "a.md"
    md.write_text(f"# A\n\n![x]({(fora / 'foto.png').as_posix()})\n\n![y](../fora/foto.png)\n\n"
                  "![z](img/minha.png)\n\n![w](img/nao_e_imagem.png)\n", encoding="utf-8")
    r = convert(md, "auto", output=OutputOptions(images="folder"))
    assert len(r.assets) == 1                                   # só a imagem da própria pasta
    assert all(b"senha" not in v for v in r.assets.values())


def test_onnx_sem_telemetria(monkeypatch):
    import sys
    import types

    from markinho import safety

    chamado = []
    falso = types.SimpleNamespace(disable_telemetry_events=lambda: chamado.append(1))
    monkeypatch.setitem(sys.modules, "onnxruntime", falso)
    monkeypatch.setattr("importlib.util.find_spec", lambda name: object())
    monkeypatch.setattr(safety, "_QUIET", False)
    assert safety.onnx_no_telemetry() and chamado == [1]
    assert safety.onnx_no_telemetry() and chamado == [1]             # uma vez só
    monkeypatch.setattr(safety, "_QUIET", False)
    monkeypatch.setattr("importlib.util.find_spec", lambda name: None)
    assert safety.onnx_no_telemetry() is False


def test_onnx_runtime_sem_telemetria_desde_a_importacao(tmp_path):
    """O ONNX Runtime 1.29 manda telemetria e grava ~/.cache/Microsoft/... já ao ser importado. Com o Markinho
    importado antes, a variável ORT_DISABLE_TELEMETRY desliga as duas coisas."""
    import importlib.util
    import os
    import subprocess
    import sys

    import markinho  # noqa: F401

    assert os.environ["ORT_DISABLE_TELEMETRY"] == "1"
    if importlib.util.find_spec("onnxruntime") is None:
        pytest.skip("ONNX Runtime não instalado")
    env = {k: v for k, v in os.environ.items() if k != "ORT_DISABLE_TELEMETRY"}
    env.update(HOME=str(tmp_path), XDG_CACHE_HOME=str(tmp_path / ".cache"), ORT_DISABLE_TELEMETRY="0")
    root = os.path.dirname(os.path.dirname(os.path.abspath(markinho.__file__)))
    subprocess.run([sys.executable, "-c", "import markinho, onnxruntime"], env=env, cwd=root, check=True,
                   timeout=120)
    assert not any(p.name == ".onnxruntime" for p in tmp_path.rglob("*")), "o ONNX Runtime gravou o identificador"
