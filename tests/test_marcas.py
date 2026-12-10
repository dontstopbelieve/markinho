# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 dontstopbelieve — Markinho
"""Marca d'água e anexos dentro do PDF: sumiam calados; agora avisam e a pessoa escolhe."""
from markinho import decisoes, marcas
from markinho.core import convert


def _wm_pdf(path, rotate=45):
    from reportlab.pdfgen import canvas

    c = canvas.Canvas(str(path))
    c.setFont("Helvetica", 11)
    for i in range(12):
        c.drawString(72, 750 - i * 15, f"Linha {i} do contrato de prestação de serviços.")
    c.saveState()
    c.setFont("Helvetica-Bold", 70)
    c.setFillColorRGB(0.85, 0.85, 0.85)
    c.translate(300, 400)
    c.rotate(rotate)
    c.drawCentredString(0, 0, "MINUTA")
    c.restoreState()
    c.save()
    return path


def _att_pdf(path):
    import pypdf
    from reportlab.pdfgen import canvas

    c = canvas.Canvas(str(path))
    c.drawString(72, 750, "Petição com anexo embutido, texto suficiente para não ir ao OCR.")
    c.save()
    w = pypdf.PdfWriter()
    w.append(str(path))
    w.add_attachment("procuracao.txt", "PROCURAÇÃO anexa ao pedido".encode())
    w.add_attachment("../fora/estranho.exe", b"MZ")
    w.write(str(path))
    return path


def test_watermark_detected_and_side_label_not(tmp_path):
    from reportlab.pdfgen import canvas

    assert [(w.text, w.pages) for w in marcas.watermarks(_wm_pdf(tmp_path / "a.pdf"))] == [("MINUTA", [1])]
    assert [w.text for w in marcas.watermarks(_wm_pdf(tmp_path / "v.pdf", rotate=90))] == ["MINUTA"]   # vertical
    c = canvas.Canvas(str(tmp_path / "b.pdf"))                    # rótulo lateral comum (artigo científico)
    c.setFont("Helvetica", 11)
    for i in range(12):
        c.drawString(72, 750 - i * 15, f"Linha {i} do artigo.")
    c.saveState()
    c.setFont("Helvetica-Bold", 14)
    c.translate(30, 400)
    c.rotate(90)
    c.drawString(0, 0, "Original article")
    c.restoreState()
    c.save()
    assert marcas.watermarks(tmp_path / "b.pdf") == []


def test_watermark_decision(tmp_path):
    r = convert(_wm_pdf(tmp_path / "a.pdf"), "native", {})
    assert decisoes.pending(r) == ["watermark"] and "MINUTA" not in r.markdown
    assert any("MINUTA" in w and "página 1" in w for w in r.warnings)
    decisoes.apply_choices(r, {"watermark": "topo"})
    assert r.markdown.startswith("> Marca d'água no original: MINUTA") and not decisoes.pending(r)


def test_attachments_listed_and_converted_safely(tmp_path):
    path = _att_pdf(tmp_path / "p.pdf")
    names = sorted(a.name for a in marcas.attachments(path))
    assert names == ["../fora/estranho.exe", "procuracao.txt"]
    r = convert(path, "native", {})
    assert decisoes.pending(r) == ["attachments"] and "PROCURAÇÃO" not in r.markdown
    decisoes.apply_choices(r, {"attachments": "converter"})
    md = r.markdown
    assert "## Anexo: procuracao.txt" in md and "PROCURAÇÃO anexa ao pedido" in md
    assert "## Anexo: estranho.exe" in md and "não lê" in md                    # nome limpo, nada executado
    assert not (tmp_path / "fora").exists()
