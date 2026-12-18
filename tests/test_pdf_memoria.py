# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 dontstopbelieve — Markinho
"""PDF grande: a memória não cresce com o número de páginas (só as últimas ficam com as letras soltas)."""
import pytest


@pytest.fixture
def pdf_20_paginas(tmp_path):
    from reportlab.pdfgen import canvas
    f = tmp_path / "g.pdf"
    c = canvas.Canvas(str(f))
    for p in range(20):
        for i in range(30):
            c.drawString(60, 800 - i * 20, f"Página {p + 1} linha {i + 1}: o contratante pagará os honorários.")
        c.showPage()
    c.save()
    return f


def test_so_as_ultimas_paginas_ficam_com_as_letras(pdf_20_paginas):
    from markinho import pdfreader
    pdf = pdfreader.open_pdf(pdf_20_paginas)
    with pdf:
        for page in pdf.pages:
            assert page.extract_words()
        soltas = [p for p in pdf.pages if hasattr(p, "_objects")]
        assert len(soltas) <= pdfreader.RECENT_PAGES
        assert pdf.pages[0].extract_words()                     # página solta é lida de novo, sem erro
    pdfreader.forget()


def test_conversao_continua_igual_com_a_liberacao(pdf_20_paginas):
    from markinho import convert
    r = convert(pdf_20_paginas)
    assert "Página 1 linha 1" in r.markdown and "Página 20 linha 30" in r.markdown
    assert r.coverage is None or r.coverage.percent == 100.0
