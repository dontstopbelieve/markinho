"""Métricas do resultado: palavras, tabelas, imagens e como as páginas do PDF foram lidas (texto × OCR)."""
from pathlib import Path

from markinho import convert
from markinho.report import metrics

EX = Path(__file__).resolve().parent.parent / "exemplos"


class _R:
    def __init__(self, md, assets=None, stats=None):
        self.markdown, self.assets, self.stats = md, assets or {}, stats or {}


def test_conta_palavras_sem_imagens_comentarios_nem_frontmatter():
    md = ('---\ntitle: "x y z"\n---\n# Título do texto\n\nGuarda-chuva e d’água.\n\n'
          "![foto do gato](a_assets/imagem_001.png)\n<!-- Página 2 -->\n\n| A | B |\n|---|---|\n| 1 | 2 |\n")
    m = metrics(_R(md, {"a_assets/imagem_001.png": b"x"}))
    assert m == {"words": 10, "tables": 1, "images": 1}     # Título do texto Guarda-chuva e d’água A B 1 2


def test_paginas_por_texto_e_por_ocr(tmp_path):
    from PIL import Image, ImageDraw, ImageFont
    from pypdf import PdfReader, PdfWriter

    img = Image.new("RGB", (1240, 600), "white")
    try:
        font = ImageFont.truetype("DejaVuSans.ttf", 60)
    except OSError:
        font = ImageFont.load_default()
    ImageDraw.Draw(img).text((60, 200), "Pagina escaneada de teste", fill="black", font=font)
    img.save(tmp_path / "scan.pdf")
    w = PdfWriter()
    for f in (tmp_path / "scan.pdf", EX / "relatorio.pdf"):
        for p in PdfReader(str(f)).pages:
            w.add_page(p)
    w.write(str(tmp_path / "misto.pdf"))
    r = convert(tmp_path / "misto.pdf", "native")
    m = metrics(r)
    from markinho.ocr import pick_backend

    if pick_backend():
        assert m["pages_ocr"] == 1 and m["pages_text"] == 3
    assert m["words"] > 50 and m["tables"] >= 1


def test_json_do_terminal_traz_as_metricas(tmp_path):
    import contextlib
    import io
    import json

    from markinho.__main__ import cli

    buf = io.StringIO()
    with contextlib.redirect_stdout(buf), contextlib.redirect_stderr(io.StringIO()):
        cli([str(EX / "relatorio.docx"), "--json", "-o", str(tmp_path / "r.md")])
    f = json.loads(buf.getvalue())["files"][0]
    assert f["words"] > 10 and f["tables"] == 1 and f["images"] == 0
