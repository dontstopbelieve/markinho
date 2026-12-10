# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 dontstopbelieve — Markinho
"""Tarja preta malfeita: o texto continua no PDF debaixo do retângulo escuro e não pode vazar no resultado."""
from markinho import tarja


def _pdf(path, white_title=False):
    from reportlab.pdfgen import canvas

    c = canvas.Canvas(str(path))
    c.drawString(72, 750, "Requerente: JOAO SECRETO DA SILVA, CPF 123.456.789-09")
    c.setFillColorRGB(0, 0, 0)
    c.rect(140, 745, 260, 16, fill=1, stroke=0)               # a tarja por cima do nome e do CPF
    if white_title:                                            # título legível: letra branca sobre faixa preta
        c.rect(60, 690, 300, 24, fill=1, stroke=0)
        c.setFillColorRGB(1, 1, 1)
        c.drawString(72, 698, "TITULO EM FAIXA PRETA")
    c.setFillColorRGB(0, 0, 0)
    c.drawString(72, 650, "Texto normal visível.")
    c.save()
    return path


def test_find_covered_text(tmp_path):
    items = tarja.find(_pdf(tmp_path / "t.pdf", white_title=True))
    assert [(i.text, i.page) for i in items] == [("JOAO SECRETO DA SILVA, CPF 123.456.789-09", 1)]


def test_strip_and_summary():
    items = [tarja.Covered("JOAO SECRETO DA SILVA", 1)]
    assert tarja.strip("Requerente: JOAO SECRETO DA SILVA, ok", items) == "Requerente: █████, ok"
    assert "1 trecho" in tarja.summary(items) and tarja.summary([]) == ""


def test_no_boxes_no_findings(tmp_path):
    from reportlab.pdfgen import canvas

    c = canvas.Canvas(str(tmp_path / "x.pdf"))
    c.drawString(72, 750, "Nada escondido")
    c.save()
    assert tarja.find(tmp_path / "x.pdf") == []
    assert tarja.find(tmp_path / "nao_existe.pdf") == []
