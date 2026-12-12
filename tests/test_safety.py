"""Arquivos maliciosos: bomba de compressão, partes gigantes, páginas enormes, nomes e extensões."""
import io
from pathlib import Path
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


def test_docling_sem_modelos_recusa_em_vez_de_baixar(monkeypatch):
    """Sem os modelos no computador o Docling iria baixá-los da internet: o Markinho recusa."""
    pytest.importorskip("docling")
    import markinho.models
    from markinho.engines import ENGINES

    eng = ENGINES["docling"]
    monkeypatch.setattr(markinho.models, "docling_artifacts", lambda: None)
    monkeypatch.setattr(eng, "_cache", {})
    with pytest.raises(RuntimeError, match="IA de layout"):
        eng._converter({})


def test_bibliotecas_de_ia_sem_internet():
    import os

    import markinho  # noqa: F401

    for k in ("HF_HUB_OFFLINE", "TRANSFORMERS_OFFLINE", "HF_HUB_DISABLE_TELEMETRY", "DO_NOT_TRACK"):
        assert os.environ[k] == "1", k


def test_download_da_montagem_libera_a_rede_so_durante():
    import os

    from conftest import baixar_modelos

    with baixar_modelos().online_for_download():
        assert os.environ["HF_HUB_OFFLINE"] == "0"
    assert os.environ["HF_HUB_OFFLINE"] == "1"


def test_programa_nao_baixa_modelos():
    """Decidido em 12/12/2026: nenhuma ordem do usuário muda o funcionamento do Markinho. Não há botão, comando
    nem variável para baixar ou apontar modelos; o código de download fica só em packaging/ (fora do programa)."""
    import re
    from pathlib import Path

    import markinho
    from markinho import __main__ as cli

    pasta = Path(markinho.__file__).parent
    for f in pasta.glob("*.py"):
        texto = f.read_text(encoding="utf-8")
        assert not re.search(r"urlretrieve|urlopen|snapshot_download|hf_hub_download|model_downloader", texto), f.name
        assert "MARKINHO_MODELS" not in texto, f.name
        assert "download_models" not in texto, f.name
    with pytest.raises(SystemExit):
        cli.build_parser().parse_args(["--download-models", "docling"])


def test_trava_de_montagem_acha_telemetria(tmp_path):
    import importlib.util

    spec = importlib.util.spec_from_file_location("sem_telemetria", Path(__file__).parent.parent / "packaging" /
                                                  "sem_telemetria.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    (tmp_path / "limpo.so").write_bytes(b"\x00" * 100 + b"nada aqui")
    assert mod.main([str(tmp_path)]) == 0
    (tmp_path / "lib" ).mkdir()
    (tmp_path / "lib" / "libx.so.1").write_bytes(b"\x00" * (9 * 1024 * 1024 - 5) + b"https://mobile.events.data.microsoft.com")
    found = mod.scan(tmp_path)
    assert list(found.values()) == [["events.data.microsoft.com"]]                # achado até na emenda dos pedaços
    assert mod.main([str(tmp_path)]) == 1


def _trava():
    import importlib.util

    spec = importlib.util.spec_from_file_location("sem_telemetria", Path(__file__).parent.parent / "packaging" /
                                                  "sem_telemetria.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_inventario_acha_quem_acessa_a_rede(tmp_path):
    """O módulo socket do próprio Python importa connect/getaddrinfo: o inventário tem de apontá-lo."""
    import shutil
    import sys

    pytest.importorskip("elftools")
    if not sys.platform.startswith("linux"):
        pytest.skip("exemplo com binário ELF")
    import importlib.util

    origem = None
    for nome in ("_socket", "cryptography.hazmat.bindings._rust"):        # um que importe connect/getaddrinfo
        try:
            spec = importlib.util.find_spec(nome)
        except ImportError:
            continue
        if spec and spec.origin and spec.origin.endswith(".so"):
            origem = spec.origin
            break
    if origem is None:
        pytest.skip("nenhum binário de exemplo neste Python")
    mod = _trava()
    shutil.copy(origem, tmp_path / "_socket.so")
    (tmp_path / "texto.so").write_bytes(b"nada")                           # não é binário: ignorado
    caps = mod.capabilities(tmp_path)
    assert list(caps) == ["_socket.so"] and "rede:connect" in caps["_socket.so"]
    assert mod.unexplained(caps, [("_socket*", "motivo")]) == {}
    assert mod.unexplained(caps, [("outro*", "motivo")]) == caps


def test_lista_de_permitidos_tem_motivo_em_cada_linha():
    mod = _trava()
    rules = mod.allowed(Path(__file__).parent.parent / "packaging" / "rede_permitida.txt")
    assert rules and all(pat and len(why) > 10 for pat, why in rules)
    assert not any(pat in ("*", "*.so", "*.dll") for pat, _ in rules)      # nada de liberar tudo


def test_dll_vazia_no_lugar_do_libcurl():
    """O libcurl do Tesseract (Windows) vira uma DLL nossa: mesmas funções, nenhuma acessa a rede."""
    import importlib.util

    spec = importlib.util.spec_from_file_location(
        "tesseract_sem_rede", Path(__file__).parent.parent / "packaging" / "windows" / "tesseract_sem_rede.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    src = mod.stub_source(["curl_easy_init", "curl_easy_perform", "curl_easy_init"])
    assert src.count("dllexport") == 2 and "return 0;" in src and "socket" not in src
    with pytest.raises(ValueError):
        mod.stub_source(["curl(); system(\"x\")"])
