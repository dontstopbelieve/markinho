"""Modo híbrido (COMPLETA): o nativo pede ajuda ao Docling só nas páginas difíceis."""
from collections import Counter
from pathlib import Path

import pytest

from markinho import hibrido


def test_conferencia_por_pagina():
    tabela = [{"kind": "table", "top": 10}]
    alinhado = [{"kind": "line", "top": t} for t in (100, 100, 100, 120, 120, 120, 140, 140, 140)]
    texto = [{"kind": "line", "top": t} for t in (100, 120, 140, 160)]
    pages = [(0, tabela), (1, alinhado), (2, texto), (3, texto)]
    md = {3: "Table 2. Resultados por região\n\nTexto que segue sem tabela nenhuma.", 4: "Só texto."}
    assert hibrido.suspects(pages, md) == [1, 2, 3]            # tabela achada, cara de tabela, legenda sem tabela
    assert not hibrido.orphan_caption("Table 2. Resultados\n\n| a | b |\n|---|---|\n| 1 | 2 |")
    sumario = [{"kind": "line", "top": t, "text": x} for t, x in ((10, "Table of contents"), (30, "1. Intro"),
                                                                   (30, "7"), (30, "x"), (50, "2. Fim"), (50, "9"),
                                                                   (50, "y"), (70, "a"), (70, "b"), (70, "c"))]
    assert hibrido.suspects([(0, sumario)], {}) == []          # sumário fica com o nativo (lista)


def test_resposta_do_docling_so_entra_se_passar_na_conferencia():
    original = Counter({"receita": 2, "total": 1, "julho": 1, "agosto": 1})
    nativo = "receita julho agosto receita"
    assert hibrido.accept(original, nativo, "| receita | julho |\n| receita | agosto |\n| total | |")
    assert not hibrido.accept(original, nativo, "receita")      # perdeu palavras: fica a do nativo
    assert not hibrido.accept(original, nativo, "   ")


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
