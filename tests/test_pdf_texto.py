"""PDF nativo: espaço estreito entre palavras (LaTeX, jornais) e seções numeradas em negrito."""
from pathlib import Path

import pytest

pytest.importorskip("reportlab")

from markinho.core import convert


def _tight_words(target: Path) -> Path:
    """Palavras desenhadas uma a uma, separadas por 1,5 pt e sem o caractere de espaço (como faz o LaTeX)."""
    from reportlab.pdfbase.pdfmetrics import stringWidth
    from reportlab.pdfgen.canvas import Canvas

    c = Canvas(str(target))
    y = 760
    for line in ("Despite the substantial improvements achieved with machine learning approaches",
                 "document conversion remains a challenging problem for many documents"):
        x = 72
        for w in line.split():
            c.setFont("Times-Roman", 10)
            c.drawString(x, y, w)
            x += stringWidth(w, "Times-Roman", 10) + 1.5
        y -= 14
    c.save()
    return target


def test_palavras_com_espaco_estreito_nao_grudam(tmp_path):
    md = convert(_tight_words(tmp_path / "apertado.pdf"), "native").markdown
    assert "Despite the substantial improvements" in md
    assert "Despitethe" not in md


def _sections(target: Path) -> Path:
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.styles import ParagraphStyle
    from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer

    body = ParagraphStyle("b", fontName="Helvetica", fontSize=10, leading=13)
    bold = ParagraphStyle("h", fontName="Helvetica-Bold", fontSize=10, leading=13)
    title = ParagraphStyle("t", fontName="Helvetica-Bold", fontSize=18, leading=22)
    text = ("Este é um parágrafo comum do artigo, com várias palavras para formar uma linha inteira de texto "
            "e mais algumas para quebrar a linha e continuar logo abaixo, como acontece no corpo.")
    story = [Paragraph("Título do Artigo", title), Spacer(1, 12)]
    for head in ("1. Introdução", "2. Métodos", "2.1. Coleta de dados", "3. Resultados"):
        story += [Paragraph(head, bold), Spacer(1, 4), Paragraph(text, body), Spacer(1, 10)]
    story += [Paragraph("1. Este item numerado em negrito é uma frase longa que termina com ponto final.", bold),
              Paragraph(text, body)]
    SimpleDocTemplate(str(target), pagesize=A4).build(story)
    return target


def test_secoes_numeradas_em_negrito_viram_titulos(tmp_path):
    md = convert(_sections(tmp_path / "artigo.pdf"), "native").markdown
    heads = [ln for ln in md.splitlines() if ln.startswith("#")]
    assert any(h.endswith("1. Introdução") for h in heads)
    assert any(h.endswith("3. Resultados") for h in heads)
    sub = next(h for h in heads if h.endswith("2.1. Coleta de dados"))
    main = next(h for h in heads if h.endswith("2. Métodos"))
    assert len(sub.split()[0]) == len(main.split()[0]) + 1          # subseção um nível abaixo
    assert not any("termina com ponto final" in h for h in heads)    # frase numerada não é título


def _narrow_columns(target: Path) -> Path:
    """Duas colunas de texto miúdo separadas por só 6 pt (enciclopédias, jornais)."""
    from reportlab.pdfbase.pdfmetrics import stringWidth
    from reportlab.pdfgen.canvas import Canvas

    c = Canvas(str(target))
    left = [f"Esquerda linha {i} com palavras da primeira coluna aqui" for i in range(30)]
    right = [f"Direita linha {i} segue a segunda coluna até o fim" for i in range(30)]
    width = max(stringWidth(t, "Times-Roman", 7) for t in left)
    y = 780
    for a, b in zip(left, right):
        c.setFont("Times-Roman", 7)
        c.drawString(40, y, a)
        c.drawString(40 + width + 6, y, b)
        y -= 9
    c.save()
    return target


def test_colunas_bem_juntas_nao_se_misturam(tmp_path):
    md = convert(_narrow_columns(tmp_path / "enciclopedia.pdf"), "native").markdown
    flat = " ".join(md.split())
    assert "Esquerda linha 0" in flat and "Direita linha 0" in flat
    assert flat.index("Esquerda linha 29") < flat.index("Direita linha 0")     # a coluna da esquerda inteira antes
    assert "aqui Direita linha 5 " not in flat and "aqui Esquerda linha 1 " in flat     # linha seguinte da mesma coluna


def _pdf_com_branca(target):
    """3 páginas: texto, folha em branco, desenho sem texto (um retângulo preto grande)."""
    from reportlab.lib.pagesizes import A4
    from reportlab.pdfgen import canvas

    c = canvas.Canvas(str(target), pagesize=A4)
    c.drawString(72, 760, "Primeira pagina com texto")
    c.showPage()
    c.showPage()                                             # página 2: em branco
    c.rect(100, 300, 300, 300, fill=1)                       # página 3: só desenho
    c.showPage()
    c.drawString(72, 760, "Quarta pagina com texto")
    c.save()
    return target


def test_paginas_em_branco_saem_so_se_pedir(tmp_path):
    from markinho import convert

    f = _pdf_com_branca(tmp_path / "b.pdf")
    padrao = convert(f, "native", {"pdf_page_markers": True})
    assert "<!-- Página 2 -->" in padrao.markdown                  # padrão: o arquivo sai completo
    r = convert(f, "native", {"pdf_strip_blank": True, "pdf_page_markers": True})
    assert "<!-- Página 2 -->" not in r.markdown and "<!-- Página 3 -->" in r.markdown   # o desenho fica
    assert "Primeira" in r.markdown and "Quarta" in r.markdown
    assert any("1 página em branco tirada (página 2)" in w for w in r.warnings)


def test_marca_de_pagina_visivel_e_opcional(tmp_path):
    from markinho import convert

    f = _pdf_com_branca(tmp_path / "v.pdf")
    comum = convert(f, "native", {"pdf_page_markers": True}).markdown
    assert "<!-- Página 2 -->" in comum and "*[página 2]*" not in comum          # padrão: só o comentário invisível
    visivel = convert(f, "native", {"pdf_page_markers_visible": True}).markdown   # sozinha já liga as marcas
    assert "<!-- Página 2 -->" in visivel and "*[página 2]*" in visivel          # o comentário continua (a navegação usa)
