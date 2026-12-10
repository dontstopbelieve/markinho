# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 dontstopbelieve — Markinho
"""Colunas em página escaneada: linhas do OCR encostadas, papel torto e página gigante."""
from markinho import pdf


def _ocr_page(skew: float = 0.0, touch: float = 0.0):
    """Duas colunas de linhas do OCR (500 pt cada), a da direita encostando na da esquerda (``touch`` pt de
    sobreposição) e a divisa deslocando ``skew`` pt de cima para baixo."""
    lines = []
    for r in range(40):
        y = 100 + r * 15
        cut = 520 + skew * r / 40
        lines.append({"kind": "line", "text": f"esquerda {r} texto corrido da coluna", "x0": 40, "x1": cut + touch,
                      "top": y, "bottom": y + 10, "size": 10, "upright": True})
        lines.append({"kind": "line", "text": f"direita {r} texto corrido da coluna", "x0": cut, "x1": 1000,
                      "top": y + 2, "bottom": y + 12, "size": 10, "upright": True})
    return lines


def _left_then_right(order):
    sides = [b["text"].split()[0] for b in order]
    return sides == ["esquerda"] * 40 + ["direita"] * 40


def test_ocr_lines_touching_columns_found():
    lines = _ocr_page(touch=2)
    rivers = pdf.column_rivers(lines, 1300, min_words=1)
    assert len(rivers) == 1 and 500 < rivers[0][0] < 540
    assert pdf.column_rivers(lines, 1300) == []          # texto digital: vão tão estreito não é coluna


def test_ocr_skewed_page_reads_column_by_column():
    lines = _ocr_page(skew=12, touch=1)
    rivers = pdf.column_rivers(lines, 1300, min_words=1)
    assert len(rivers) == 1
    assert rivers[0][1] <= 100 and rivers[0][2] >= 100 + 39 * 15 + 12      # vale da primeira à última linha
    order = pdf.river_order(lines, 1300, rivers, 1300 * pdf.OCR_RIVER_SLACK)
    assert _left_then_right(order)


def test_title_across_columns_still_splits():
    lines = _ocr_page(touch=1)
    lines.append({"kind": "line", "text": "TÍTULO QUE ATRAVESSA AS DUAS COLUNAS", "x0": 200, "x1": 860,
                  "top": 60, "bottom": 80, "size": 18, "upright": True})
    rivers = pdf.column_rivers(lines, 1300, min_words=1)
    order = pdf.river_order(lines, 1300, rivers, 1300 * pdf.OCR_RIVER_SLACK)
    assert order[0]["text"].startswith("TÍTULO") and _left_then_right(order[1:])


def test_giant_scanned_page_keeps_coordinates(tmp_path, monkeypatch):
    """Página maior que o limite de pixels é desenhada com menos de 300 dpi: as posições do OCR têm de voltar
    para pontos pelo tamanho real da imagem (antes ficavam espremidas no canto da página)."""
    from PIL import Image

    from markinho import safety

    path = tmp_path / "gigante.pdf"
    Image.new("RGB", (400, 300), "white").save(path, resolution=10)      # 2880 × 2160 pt
    monkeypatch.setattr(safety, "MAX_PAGE_PIXELS", 2_000_000)
    seen = {}

    def fake_blocks(img, scale, backend, lang):
        seen["w"] = img.width * scale
        return []

    monkeypatch.setattr(pdf, "_ocr_page_blocks", fake_blocks)
    from markinho.core import convert

    convert(path, "native", {"ocr": "force"})
    assert abs(seen["w"] - 2880) < 2
