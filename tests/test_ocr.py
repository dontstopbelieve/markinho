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
