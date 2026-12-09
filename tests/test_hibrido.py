"""Modo híbrido (COMPLETA): o nativo pede ajuda ao Docling só nas páginas difíceis."""
from collections import Counter
from pathlib import Path

import pytest

from markinho import hibrido


def test_conferencia_por_pagina():
    tabela = [{"kind": "table", "top": 10}]
    alinhado = [{"kind": "line", "top": t, "x0": x, "x1": x + 50} for t in (100, 120, 140) for x in (0, 200, 400)]
    texto = [{"kind": "line", "top": t, "x0": 0, "x1": 450} for t in (100, 120, 140, 160)]
    notas = [{"kind": "line", "top": t, "x0": x0, "x1": x1} for t in (100, 120, 140)
             for x0, x1 in ((0, 210), (220, 235), (245, 450))]       # notas em duas colunas + número no meio
    pages = [(0, tabela), (1, alinhado), (2, texto), (3, texto), (4, notas)]
    md = {3: "Table 2. Resultados por região\n\nTexto que segue sem tabela nenhuma.", 4: "Só texto."}
    assert hibrido.suspects(pages, md) == [1, 2, 3]            # tabela achada, cara de tabela, legenda sem tabela
    assert not hibrido.orphan_caption("Table 2. Resultados\n\n| a | b |\n|---|---|\n| 1 | 2 |")
    sumario = [{"kind": "line", "top": t, "text": x} for t, x in ((10, "Table of contents"), (30, "1. Intro"),
                                                                   (30, "7"), (30, "x"), (50, "2. Fim"), (50, "9"),
                                                                   (50, "y"), (70, "a"), (70, "b"), (70, "c"))]
    assert hibrido.suspects([(0, sumario)], {}) == []          # sumário fica com o nativo (lista)


def test_resposta_do_docling_so_entra_se_passar_na_conferencia():
    corpo = " ".join(f"palavra{i}" for i in range(20))
    original = Counter({"receita": 2, "total": 1, "julho": 1, "agosto": 1}) + Counter(corpo.split())
    nativo = corpo + " receita julho agosto receita"
    assert hibrido.accept(original, nativo, corpo + "\n| receita | julho |\n| receita | agosto |\n| total | |")
    assert not hibrido.accept(original, nativo, corpo + " receita")      # perdeu palavras: fica a do nativo
    assert not hibrido.accept(original, nativo, "   ")


def test_escaneada_confere_com_o_ocr_do_nativo():
    ocr = " ".join(f"palavra{i}" for i in range(40))
    assert not hibrido.accept(Counter(), ocr, "ee\n\n|\n\nscan\n\nalanine")   # lixo não passa mais
    assert hibrido.accept(Counter(), ocr, "# Título\n\n" + ocr)
    assert hibrido.accept(Counter(), "", "texto que o nativo não achou")       # o nativo não leu nada


def test_linhas_tiradas_pelo_nativo_saem_da_pagina_do_ajudante():
    md = "Page 6 of 11\n\n# Resultados\n\nTexto do corpo.\n\n| 6 | 11 |\n\nhttp://www.ojrd.com/content/5/1/10"
    out = hibrido.without_dropped(md, ["Page 6 of 11", "http://www.ojrd.com/content/5/1/10"])
    assert "Page 6" not in out and "ojrd" not in out
    assert "# Resultados" in out and "Texto do corpo." in out and "| 6 | 11 |" in out   # tabela fica
    assert hibrido.without_dropped(md, []) == md


def test_troca_so_as_paginas_aceitas(monkeypatch):
    parts = ["# Título", "<!-- Página 1 -->", "texto da um", "<!-- Página 2 -->", "Tabela 1. X sem tabela",
             "![fig](a.png)", "<!-- Página 3 -->", "texto da três"]
    pages = [(0, []), (1, []), (2, [{"kind": "table", "top": 1}])]
    monkeypatch.setattr(hibrido, "docling_pages", lambda path, pp: {2: "| x | y |\n|---|---|\n| 1 | 2 |",
                                                                      3: ""})
    monkeypatch.setattr(hibrido, "original_words", lambda path, pp: {2: Counter({"x": 1}), 3: Counter({"texto": 1})})
    warnings = []
    monkeypatch.setattr("markinho.core.warn", lambda msg, *a, **k: warnings.append(msg))
    starts = [(1, "texto da um"), (2, "Tabela 1. X sem tabela"), (3, "texto da três")]
    out = hibrido.improve(Path("x.pdf"), pages, parts, keep_markers=False, starts=starts)
    assert out == ["# Título", "texto da um", "| x | y |\n|---|---|\n| 1 | 2 |", "![fig](a.png)", "texto da três"]
    assert starts[1] == (2, "| x | y |")                       # “rolar junto” acompanha a página trocada
    assert any("refeita" in w and "2" in w for w in warnings)
    kept = hibrido.improve(Path("x.pdf"), pages, parts, keep_markers=True)
    assert "<!-- Página 2 -->" in kept


def test_desligado_sem_docling_ou_por_variavel(monkeypatch):
    monkeypatch.setenv("MARKINHO_HYBRID", "0")
    assert not hibrido.available()


def test_hibrido_de_verdade_com_docling(tmp_path, monkeypatch):
    monkeypatch.delenv("MARKINHO_HYBRID", raising=False)
    if not hibrido.available():
        pytest.skip("Docling e modelos só na edição COMPLETA")
    pytest.importorskip("reportlab")
    from reportlab.lib.pagesizes import A4
    from reportlab.platypus import SimpleDocTemplate, Table

    pdf = tmp_path / "t.pdf"
    SimpleDocTemplate(str(pdf), pagesize=A4).build([Table([["Mês", "Receita"], ["Julho", "120"], ["Agosto", "135"]])])
    from markinho.core import convert

    res = convert(pdf, "native")
    assert "Julho" in res.markdown and "135" in res.markdown


def test_ordem_das_palavras():
    linhas = [{"kind": "line", "top": 10 * i, "x0": 0, "x1": 100, "text": f"palavra{i} outra{i} mais{i}"}
              for i in range(20)]
    certo = " ".join(b["text"] for b in linhas)
    assert hibrido.order_agreement(linhas, certo) == 1.0
    bagunca = " ".join(b["text"] for b in linhas[10:] + linhas[:10])
    assert hibrido.order_agreement(linhas, bagunca) < hibrido.ORDER_LIMIT
    assert hibrido.order_agreement(linhas[:3], "") == 1.0          # página quase sem texto: não decide nada


def test_quem_ajuda(monkeypatch):
    monkeypatch.delenv("MARKINHO_HYBRID", raising=False)
    monkeypatch.setattr(hibrido, "_docling_ready", lambda: True)
    assert hibrido.helper() == "docling"                       # COMPLETA
    monkeypatch.setattr(hibrido, "_docling_ready", lambda: False)
    assert hibrido.helper() in ("anydoc", None)                 # PADRÃO: AnyDoc (se instalado)
    monkeypatch.setenv("MARKINHO_HYBRID", "0")
    assert hibrido.helper() is None


def test_anydoc_so_ajuda_nas_tabelas():
    linhas = [{"kind": "line", "top": 10 * i, "x0": 0, "x1": 100, "text": f"palavra{i} outra{i} mais{i}"}
              for i in range(20)]
    bagunca = " ".join(b["text"] for b in linhas[10:] + linhas[:10])
    pages = [(0, linhas), (1, [{"kind": "table", "top": 1}])]
    assert hibrido.suspects(pages, {1: bagunca}, "docling") == [1, 2]
    assert hibrido.suspects(pages, {1: bagunca}, "anydoc") == [2]      # ordem fica com o nativo


def test_ajuda_do_anydoc_de_verdade(tmp_path, monkeypatch):
    pytest.importorskip("anydoc")
    pytest.importorskip("reportlab")
    from reportlab.lib.pagesizes import A4
    from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table
    from reportlab.lib.styles import getSampleStyleSheet

    pdf = tmp_path / "t.pdf"
    st = getSampleStyleSheet()["Normal"]
    SimpleDocTemplate(str(pdf), pagesize=A4).build(
        [Paragraph("Página de texto comum, sem tabela.", st), Spacer(1, 400),
         Paragraph("Mais texto.", st), Table([["Mês", "Receita", "Meta"], ["Julho", "120", "100"],
                                               ["Agosto", "135", "110"]])])
    out = hibrido.anydoc_pages(pdf, [1])
    assert "Julho" in out[1] and "135" in out[1]
