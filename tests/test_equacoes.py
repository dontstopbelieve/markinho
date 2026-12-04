# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 dontstopbelieve — Markinho
"""Equações do Word e do PowerPoint (OMML) → LaTeX. Antes, elas sumiam do Markdown sem aviso (04/12/2026)."""
from __future__ import annotations

import pytest
from lxml import etree

from markinho import omml

NS = 'xmlns:m="http://schemas.openxmlformats.org/officeDocument/2006/math" ' \
     'xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"'


def r(t: str, sty: str = "", extra: str = "") -> str:
    pr = f'<m:rPr>{f"<m:sty m:val=\"{sty}\"/>" if sty else ""}{extra}</m:rPr>' if sty or extra else ""
    return f"<m:r>{pr}<m:t xml:space=\"preserve\">{t}</m:t></m:r>"


def tex(body: str, para: bool = False) -> str:
    xml = f"<m:oMath {NS}>{body}</m:oMath>"
    if para:
        xml = f"<m:oMathPara {NS}><m:oMath>{body}</m:oMath></m:oMathPara>"
    return omml.to_latex(etree.fromstring(xml))


@pytest.mark.parametrize("body,esperado", [
    # frações: comum, em linha e sem barra
    (f"<m:f><m:num>{r('a')}</m:num><m:den>{r('b')}</m:den></m:f>", r"\frac{a}{b}"),
    (f"<m:f><m:fPr><m:type m:val='lin'/></m:fPr><m:num>{r('x+1')}</m:num><m:den>{r('2')}</m:den></m:f>",
     "{x+1}/2"),
    (f"<m:f><m:fPr><m:type m:val='noBar'/></m:fPr><m:num>{r('n')}</m:num><m:den>{r('k')}</m:den></m:f>",
     r"{n \atop k}"),
    # potências e índices
    (f"<m:sSup><m:e>{r('x')}</m:e><m:sup>{r('2')}</m:sup></m:sSup>", "x^{2}"),
    (f"<m:sSub><m:e>{r('a')}</m:e><m:sub>{r('ij')}</m:sub></m:sSub>", "a_{ij}"),
    (f"<m:sSubSup><m:e>{r('x')}</m:e><m:sub>{r('1')}</m:sub><m:sup>{r('2')}</m:sup></m:sSubSup>", "x_{1}^{2}"),
    (f"<m:sPre><m:sub>{r('1')}</m:sub><m:sup>{r('2')}</m:sup><m:e>{r('F')}</m:e></m:sPre>", "{}_{1}^{2}F"),
    (f"<m:sSup><m:e>{r('xy')}</m:e><m:sup>{r('n')}</m:sup></m:sSup>", "{xy}^{n}"),
    (f"<m:sSup><m:e>{r('α')}</m:e><m:sup>{r('2')}</m:sup></m:sSup>", r"\alpha^{2}"),
    # raízes
    (f"<m:rad><m:radPr><m:degHide m:val='1'/></m:radPr><m:deg/><m:e>{r('x')}</m:e></m:rad>", r"\sqrt{x}"),
    (f"<m:rad><m:deg>{r('3')}</m:deg><m:e>{r('y')}</m:e></m:rad>", r"\sqrt[3]{y}"),
    # somatório, integral (caractere padrão) e limite escondido
    (f"<m:nary><m:naryPr><m:chr m:val='∑'/></m:naryPr><m:sub>{r('i=1')}</m:sub><m:sup>{r('n')}</m:sup>"
     f"<m:e>{r('i')}</m:e></m:nary>", r"\sum_{i=1}^{n} i"),
    (f"<m:nary><m:sub>{r('0')}</m:sub><m:sup>{r('1')}</m:sup><m:e>{r('f')}</m:e></m:nary>", r"\int_{0}^{1} f"),
    (f"<m:nary><m:naryPr><m:chr m:val='∮'/><m:subHide m:val='on'/><m:supHide/></m:naryPr><m:sub/><m:sup/>"
     f"<m:e>{r('F')}</m:e></m:nary>", r"\oint F"),
    (f"<m:nary><m:naryPr><m:chr m:val='⋃'/></m:naryPr><m:sub>{r('k')}</m:sub><m:e>{r('A')}</m:e></m:nary>",
     r"\bigcup_{k} A"),
    # delimitadores
    (f"<m:d><m:e>{r('x')}</m:e></m:d>", r"\left(x \right)"),
    (f"<m:d><m:dPr><m:begChr m:val='{{'/><m:endChr m:val=''/></m:dPr><m:e>{r('a')}</m:e></m:d>",
     r"\left\{a \right."),
    (f"<m:d><m:dPr><m:begChr m:val='⟨'/><m:endChr m:val='⟩'/><m:sepChr m:val='|'/></m:dPr>"
     f"<m:e>{r('a')}</m:e><m:e>{r('b')}</m:e></m:d>", r"\left\langle a | b \right\rangle"),
    (f"<m:d><m:dPr><m:begChr m:val='['/><m:endChr m:val=']'/></m:dPr><m:e>{r('0')}</m:e><m:e>{r('1')}</m:e></m:d>",
     r"\left[ 0 | 1 \right]"),
    # funções
    (f"<m:func><m:fName>{r('sin', 'p')}</m:fName><m:e>{r('x')}</m:e></m:func>", r"\sin x"),
    (f"<m:func><m:fName>{r('sen', 'p')}</m:fName><m:e>{r('x')}</m:e></m:func>", r"\operatorname{sen} x"),
    (f"<m:func><m:fName><m:limLow><m:e>{r('lim', 'p')}</m:e><m:lim>{r('n→∞')}</m:lim></m:limLow></m:fName>"
     f"<m:e>{r('a')}</m:e></m:func>", r"\lim_{n\to \infty} a"),
    (f"<m:limLow><m:e>{r('argmax', 'p')}</m:e><m:lim>{r('x')}</m:lim></m:limLow>", r"\operatorname*{argmax}_{x}"),
    (f"<m:limLow><m:e>{r('A')}</m:e><m:lim>{r('B')}</m:lim></m:limLow>", r"\underset{B}{A}"),
    (f"<m:limUpp><m:e>{r('A')}</m:e><m:lim>{r('def')}</m:lim></m:limUpp>", r"\overset{def}{A}"),
    # chaves por baixo/por cima (Word: groupChr; Pandoc: limLow/limUpp)
    (f"<m:groupChr><m:e>{r('a+b')}</m:e></m:groupChr>", r"\underbrace{a+b}"),
    (f"<m:groupChr><m:groupChrPr><m:chr m:val='⏞'/><m:pos m:val='top'/></m:groupChrPr><m:e>{r('c')}</m:e>"
     "</m:groupChr>", r"\overbrace{c}"),
    (f"<m:groupChr><m:groupChrPr><m:chr m:val='→'/><m:pos m:val='top'/></m:groupChrPr><m:e>{r('f')}</m:e>"
     "</m:groupChr>", r"\overset{\to}{f}"),
    (f"<m:groupChr><m:groupChrPr><m:chr m:val='←'/></m:groupChrPr><m:e>{r('g')}</m:e></m:groupChr>",
     r"\underset{\leftarrow}{g}"),
    (f"<m:limLow><m:e><m:limLow><m:e>{r('a')}</m:e><m:lim>{r('⏟')}</m:lim></m:limLow></m:e>"
     f"<m:lim>{r('n')}</m:lim></m:limLow>", r"\underbrace{a}_{n}"),
    (f"<m:limUpp><m:e><m:limUpp><m:e>{r('a')}</m:e><m:lim>{r('⏞')}</m:lim></m:limUpp></m:e>"
     f"<m:lim>{r('k')}</m:lim></m:limUpp>", r"\overbrace{a}^{k}"),
    # acentos e barras
    (f"<m:acc><m:e>{r('x')}</m:e></m:acc>", r"\hat{x}"),
    (f"<m:acc><m:accPr><m:chr m:val='⃗'/></m:accPr><m:e>{r('v')}</m:e></m:acc>", r"\vec{v}"),
    (f"<m:acc><m:accPr><m:chr m:val='‾'/></m:accPr><m:e>{r('y')}</m:e></m:acc>", r"\bar{y}"),
    (f"<m:acc><m:accPr><m:chr m:val='̇'/></m:accPr><m:e>{r('q')}</m:e></m:acc>", r"\dot{q}"),
    (f"<m:bar><m:barPr><m:pos m:val='top'/></m:barPr><m:e>{r('AB')}</m:e></m:bar>", r"\overline{AB}"),
    (f"<m:bar><m:e>{r('x')}</m:e></m:bar>", r"\underline{x}"),
    (f"<m:borderBox><m:e>{r('E=mc')}</m:e></m:borderBox>", r"\boxed{E=mc}"),
    # matriz, sistema de equações e caixa
    (f"<m:m><m:mr><m:e>{r('a')}</m:e><m:e>{r('b')}</m:e></m:mr><m:mr><m:e>{r('c')}</m:e><m:e>{r('d')}</m:e>"
     "</m:mr></m:m>", r"\begin{matrix} a & b \\ c & d \end{matrix}"),
    (f"<m:eqArr><m:e>{r('x=1')}</m:e><m:e>{r('y=2')}</m:e></m:eqArr>", r"\begin{aligned} x=1 \\ y=2 \end{aligned}"),
    (f"<m:box><m:e>{r('z')}</m:e></m:box>", "z"),
    # símbolos, letras, estilos
    (r("≤≥≠±×∞∂∇∈∀∃→"), r"\leq \geq \neq \pm \times \infty \partial \nabla \in \forall \exists \to"),
    (r("ΑΔω"), r"A\Delta \omega"),
    (r("50% de $3 &amp; #1 {a}"), r"50\% de \$3 \& \#1 \{a\}"),
    (r("R", extra="<m:scr m:val='double-struck'/>"), r"\mathbb{R}"),
    (r("F", extra="<m:scr m:val='script'/>"), r"\mathcal{F}"),
    (r("v", "b"), r"\mathbf{v}"),
    (r("β", "bi"), r"\boldsymbol{\beta}"),
    (r("max", "p"), r"\max"),
    (r("abc", "p"), r"\mathrm{abc}"),
    (r("se ", extra="<m:nor/>"), r"\text{se }"),
    (r("para todo", "p"), r"\text{para todo}"),
    (r("então"), r"\text{então}"),
    (r("x′ ‖v‖ 30°"), r"x' \|v\| 30^{\circ}"),
    (r("a b") + r("c"), "a bc"),
    ('<w:r><w:t>texto</w:t></w:r>', r"\text{texto}"),
    ("", ""),
])
def test_estruturas(body, esperado):
    assert tex(body) == esperado


def test_equacao_destacada_e_varias_linhas():
    el = etree.fromstring(f"<m:oMathPara {NS}><m:oMath>{r('a')}</m:oMath><m:oMath>{r('b')}</m:oMath></m:oMathPara>")
    assert omml.to_latex(el) == r"a \\ b"
    assert omml.is_display(el)
    assert omml.markdown(el) == "\n\n$$\na \\\\ b\n$$\n\n"
    inline = etree.fromstring(f"<m:oMath {NS}>{r('x')}</m:oMath>")
    assert omml.markdown(inline) == "$x$" and not omml.is_display(inline)
    assert omml.markdown(etree.fromstring(f"<m:oMath {NS}/>")) == ""


def test_espacos_largos_viram_comandos_e_texto_mantem_espacos():
    # a correção de caracteres troca espaços largos; dentro da fórmula eles viram comandos do LaTeX
    assert tex(r("a\u2003b\u2009c")) == r"a\quad b\,c"
    assert tex(r("x") + r(" se ", extra="<m:nor/>") + r("y")) == r"x\text{ se }y"


# --------------------------------------------------------------------------- #
# Word e PowerPoint de verdade
# --------------------------------------------------------------------------- #
M_NS = 'xmlns:m="http://schemas.openxmlformats.org/officeDocument/2006/math"'


def _docx_com_equacoes(path):
    import docx
    from docx.oxml import parse_xml

    d = docx.Document()
    p = d.add_paragraph("A área é ")
    p._p.append(parse_xml(f"<m:oMath {M_NS}>{r('A=π')}<m:sSup><m:e>{r('r')}</m:e><m:sup>{r('2')}</m:sup>"
                          "</m:sSup></m:oMath>"))
    p.add_run(" no círculo.")
    d.add_paragraph()._p.append(parse_xml(
        f"<m:oMathPara {M_NS}><m:oMath><m:f><m:num>{r('a')}</m:num><m:den>{r('b')}</m:den></m:f>"
        "</m:oMath></m:oMathPara>"))
    cell = d.add_table(rows=1, cols=1).cell(0, 0).paragraphs[0]
    cell._p.append(parse_xml(f"<m:oMath {M_NS}>{r('x≥0')}</m:oMath>"))
    d.save(path)


def test_docx_equacoes_no_texto_destacadas_e_em_tabela(tmp_path):
    from markinho.core import convert

    f = tmp_path / "eq.docx"
    _docx_com_equacoes(f)
    md = convert(f, "auto").markdown
    assert "A área é $A=\\pi r^{2}$ no círculo." in md
    assert "$$\n\\frac{a}{b}\n$$" in md
    assert "$x\\geq 0$" in md


def test_pptx_caixa_com_equacao_nao_some(tmp_path):
    """O PowerPoint grava a caixa com equação em mc:AlternateContent: antes, ela sumia inteira."""
    from lxml import etree as et
    from pptx import Presentation
    from pptx.util import Inches

    from markinho.core import convert

    prs = Presentation()
    slide = prs.slides.add_slide(prs.slide_layouts[5])
    slide.shapes.title.text = "Física"
    box = slide.shapes.add_textbox(Inches(1), Inches(2), Inches(6), Inches(2))
    tf = box.text_frame
    tf.text = "Energia: "
    tf.add_paragraph()
    sp = box._element
    a14 = "http://schemas.microsoft.com/office/drawing/2010/main"
    mc = "http://schemas.openxmlformats.org/markup-compatibility/2006"
    p1, p2 = sp.findall(".//{http://schemas.openxmlformats.org/drawingml/2006/main}p")
    m1 = et.fromstring(f'<a14:m xmlns:a14="{a14}"><m:oMath {M_NS}>{r("E=m")}<m:sSup><m:e>{r("c")}</m:e>'
                       f'<m:sup>{r("2")}</m:sup></m:sSup></m:oMath></a14:m>')
    p1.append(m1)
    p2.append(et.fromstring(f'<a14:m xmlns:a14="{a14}"><m:oMathPara {M_NS}><m:oMath><m:f><m:num>{r("1")}</m:num>'
                            f'<m:den>{r("2")}</m:den></m:f></m:oMath></m:oMathPara></a14:m>'))
    # embrulha a forma como o PowerPoint faz (Choice com a forma; Fallback com uma imagem)
    tree = sp.getparent()
    alt = et.SubElement(tree, f"{{{mc}}}AlternateContent")
    choice = et.SubElement(alt, f"{{{mc}}}Choice", Requires="a14")
    et.SubElement(alt, f"{{{mc}}}Fallback")
    tree.remove(sp)
    choice.append(sp)
    f = tmp_path / "eq.pptx"
    prs.save(f)
    md = convert(f, "auto").markdown
    assert "Energia: $E=mc^{2}$" in md
    assert "\n\n$$\n\\frac{1}{2}\n$$" in md


# --------------------------------------------------------------------------- #
# Os perfis de saída e a correção de caracteres não estragam as fórmulas
# --------------------------------------------------------------------------- #
@pytest.mark.parametrize("perfil", ["gfm", "mdformat", "llm", "obsidian"])
def test_perfis_mantem_o_latex(tmp_path, perfil):
    from markinho.core import convert
    from markinho.postprocess import OutputOptions
    from markinho.textfix import FixOptions

    f = tmp_path / "eq.docx"
    _docx_com_equacoes(f)
    base = convert(f, "auto").markdown.strip()
    md = convert(f, "auto", fix=FixOptions(), output=OutputOptions(profile=perfil, frontmatter=False)).markdown
    assert "\\frac{a}{b}" in md and "$A=\\pi r^{2}$" in md
    if perfil in ("gfm", "mdformat", "llm"):
        assert md.strip() == base


def test_mdformat_nao_escapa_formulas_nem_confunde_dinheiro():
    from markinho.postprocess import mdformat_text, protect_math, restore_math

    pytest.importorskip("mdformat")
    src = "Preço R$10 e R$20, a_b.\n\n$$a_b + \\alpha$$\n\n$$\nx_1\n$$\n\nfim $y_1$ e *b*\n"
    out = mdformat_text(src)
    assert "$$a_b + \\alpha$$" in out and "$$\nx_1\n$$" in out and "$y_1$" in out
    texto, guardado = protect_math("custa $ 5 e $x$")
    assert guardado == ["$x$"] and restore_math(texto, guardado) == "custa $ 5 e $x$"
    assert restore_math("nada", []) == "nada"


def test_letras_matematicas_do_unicode_viram_letras_comuns():
    """A Cambria Math (Word) grava 𝑥 e 𝛼 como caracteres especiais; no LaTeX são letras comuns."""
    assert omml.latex_text("𝑥+𝑦=𝛼ℎ𝟐") == r"x+y=\alpha h2"
