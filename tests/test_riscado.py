# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 dontstopbelieve — Markinho
"""Texto riscado (tachado) e alterações controladas do Word."""
from docx import Document
from docx.oxml import parse_xml

from markinho.converters import html_to_markdown
from markinho.core import convert

_NS = 'xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"'


def test_html_every_strike_form_kept():
    md = html_to_markdown('<p>A <s>a</s> <del>b</del> <strike>c</strike> '
                          '<span style="color:red; text-decoration: line-through">d</span> '
                          '<b style="text-decoration-line:line-through">e</b> fim</p>')
    assert md.strip() == "A ~~a~~ ~~b~~ ~~c~~ ~~d~~ ~~e~~ fim"


def test_html_underline_style_not_strike():
    assert "~~" not in html_to_markdown('<p><span style="text-decoration: underline">x</span></p>')


def test_docx_tracked_insertion_kept_deletion_dropped(tmp_path):
    d = Document()
    p = d.add_paragraph("O prazo é de ")
    p._p.append(parse_xml(f'<w:del {_NS} w:id="1" w:author="A"><w:r><w:delText>30 dias</w:delText></w:r></w:del>'))
    p._p.append(parse_xml(f'<w:ins {_NS} w:id="2" w:author="A"><w:r><w:t>60 dias</w:t></w:r></w:ins>'))
    p.add_run(" corridos.")
    q = d.add_paragraph("Campo: ")
    q._p.append(parse_xml(f'<w:sdt {_NS}><w:sdtContent><w:r><w:t>Maria</w:t></w:r></w:sdtContent></w:sdt>'))
    r = d.add_paragraph("Texto ")
    r.add_run("riscado").font.strike = True
    path = tmp_path / "alteracoes.docx"
    d.save(path)
    md = convert(path, "native", {}).markdown
    assert "O prazo é de 60 dias corridos." in md and "30 dias" not in md
    assert "Campo: Maria" in md
    assert "Texto ~~riscado~~" in md
