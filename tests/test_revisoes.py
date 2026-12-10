# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 dontstopbelieve — Markinho
"""Controle de versão: alterações controladas (Word, OpenDocument, RTF, .doc) e PDF salvo por cima."""
from docx import Document
from docx.oxml import parse_xml

from markinho import revisoes

_NS = 'xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"'
RTF = (rb"{\rtf1\ansi {\loch O valor do contrato e de }{\deleted\revauthdel1 \loch DEZ_MIL_ANTIGO}"
       rb"{\revised\revauth1 \loch VINTE_MIL_NOVO}{\loch  reais \{chave\}.}\par }")


def test_rtf_without_deleted():
    out, n = revisoes.rtf_without_deleted(RTF)
    assert n == 1 and b"DEZ_MIL" not in out and b"VINTE_MIL_NOVO" in out and rb"\{chave\}" in out
    assert revisoes.rtf_without_deleted(rb"{\rtf1 sem nada}") == (rb"{\rtf1 sem nada}", 0)
    assert revisoes.rtf_without_deleted(rb"{\rtf1 {\deletedx nada}}")[1] == 0      # outra palavra de controle


def test_notes_docx_and_pdf(tmp_path):
    d = Document()
    p = d.add_paragraph("Prazo de ")
    p._p.append(parse_xml(f'<w:del {_NS} w:id="1" w:author="A"><w:r><w:delText>30</w:delText></w:r></w:del>'))
    p._p.append(parse_xml(f'<w:ins {_NS} w:id="2" w:author="A"><w:r><w:t>60</w:t></w:r></w:ins>'))
    d.save(tmp_path / "v.docx")
    (note,) = revisoes.notes(tmp_path / "v.docx")
    assert "inclusões: 1; exclusões: 1" in note
    Document().save(tmp_path / "limpo.docx")
    assert revisoes.notes(tmp_path / "limpo.docx") == []
    from reportlab.pdfgen import canvas

    c = canvas.Canvas(str(tmp_path / "a.pdf"))
    c.drawString(72, 750, "Valor antigo")
    c.save()
    assert revisoes.notes(tmp_path / "a.pdf") == [] and revisoes.pdf_saves(tmp_path / "a.pdf") == 1
    import pypdf
    from pypdf.generic import DecodedStreamObject, NameObject

    w = pypdf.PdfWriter(str(tmp_path / "a.pdf"), incremental=True)
    s = DecodedStreamObject()
    s.set_data(b"BT /F1 12 Tf 72 750 Td (Valor novo) Tj ET")
    w.pages[0][NameObject("/Contents")] = w._add_object(s)
    w.write(tmp_path / "b.pdf")
    (note,) = revisoes.notes(tmp_path / "b.pdf")
    assert "2 versões" in note


def test_notes_rtf_and_broken(tmp_path):
    (tmp_path / "v.rtf").write_bytes(RTF)
    assert "trechos excluídos: 1" in revisoes.notes(tmp_path / "v.rtf")[0]
    (tmp_path / "x.docx").write_bytes(b"lixo")
    (tmp_path / "x.doc").write_bytes(b"lixo")
    assert revisoes.notes(tmp_path / "x.docx") == [] and revisoes.notes(tmp_path / "x.doc") == []
