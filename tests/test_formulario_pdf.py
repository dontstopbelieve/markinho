# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 dontstopbelieve — Markinho
"""Formulário PDF preenchido: o que foi digitado/marcado nos campos entra no resultado, junto do rótulo."""
from markinho.core import convert


def _form(path):
    from reportlab.pdfgen import canvas

    c = canvas.Canvas(str(path))
    c.drawString(72, 750, "Nome do requerente:")
    c.acroForm.textfield(name="nome", value="Maria da Silva", x=200, y=740, width=200, height=20)
    c.drawString(72, 700, "Aceito os termos:")
    c.acroForm.checkbox(name="aceito", x=200, y=695, checked=True, buttonStyle="check")
    c.drawString(72, 650, "Recusa:")
    c.acroForm.checkbox(name="recusa", x=200, y=645, checked=False)
    c.drawString(72, 600, "Estado:")
    c.acroForm.choice(name="uf", value="SP", options=["SP", "RJ"], x=200, y=595, width=60, height=20)
    c.save()
    return path


def test_campos_preenchidos_entram_junto_do_rotulo(tmp_path):
    md = convert(_form(tmp_path / "requerimento.pdf"), "native", {}).markdown
    for line in ("Nome do requerente: Maria da Silva", "Aceito os termos: [x]", "Recusa: [ ]", "Estado: SP"):
        assert line in md, md


def test_form_words_sem_campos(tmp_path):
    import pdfplumber
    from reportlab.pdfgen import canvas

    from markinho.pdf import form_words

    p = tmp_path / "comum.pdf"
    c = canvas.Canvas(str(p))
    c.drawString(72, 750, "Sem formulário")
    c.save()
    with pdfplumber.open(p) as pdf:
        assert form_words(pdf.pages[0]) == []
