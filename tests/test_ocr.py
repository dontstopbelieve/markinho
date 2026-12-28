# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 dontstopbelieve — Markinho
"""OCR: preparo da imagem."""


def test_realce_nao_apaga_pagina_com_pouca_tinta():
    """Recibo/formulário: menos de 1% de pixels escuros. O realce já deixou essa página toda branca."""
    from PIL import Image, ImageDraw

    from markinho import ocr

    img = Image.new("RGB", (1654, 2339), "white")
    ImageDraw.Draw(img).text((200, 300), "RECIBO", fill="black")
    out = ocr.enhance(img)
    assert out.getextrema()[0] < 100                         # o texto continua escuro, não sumiu


def test_ocr_de_pagina_escaneada_desenha_suavizado(monkeypatch):
    """O desenho que vai para o OCR é suavizado (antialias): sem isso “mês” virava “més” em escaneado de 200 dpi."""
    import pdfplumber.page as pp
    from PIL import Image

    pedidos = []
    original = pp.Page.to_image

    def espia(self, *a, **k):
        pedidos.append(k.get("antialias"))
        return original(self, *a, **k)

    monkeypatch.setattr(pp.Page, "to_image", espia)
    import tempfile
    from pathlib import Path

    from markinho import convert

    img = Image.new("L", (800, 1100), 255)
    from PIL import ImageDraw

    ImageDraw.Draw(img).text((100, 100), "Contrato de locacao mensal", fill=0)
    with tempfile.TemporaryDirectory() as d:
        f = Path(d) / "e.pdf"
        img.save(f, resolution=100)
        convert(f, "native", {})
    assert True in pedidos
