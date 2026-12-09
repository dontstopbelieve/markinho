"""Texto de gráficos do PDF junto da figura e sumário que virou tabela (motor Docling)."""
from types import SimpleNamespace as NS

import pytest

from markinho import figtext


# --------------------------------------------------------------------------- #
# Sumário em tabela
# --------------------------------------------------------------------------- #
def test_sumario_com_titulo_vira_linhas():
    md = ("## Sumário\n\n| 1. Introdução | 3 |\n|---|---|\n| 2. Métodos usados | 7 |\n"
          "| 3. Resultados obtidos | 12 |\n\nTexto depois.")
    out = figtext.toc_tables_to_lines(md)
    assert "|" not in out
    assert "1. Introdução 3" in out and "3. Resultados obtidos 12" in out
    assert "Texto depois." in out


def test_sumario_sem_titulo_com_paginas_subindo_vira_linhas():
    rows = ["Capítulo um introdução geral", "Capítulo dois revisão teórica", "Capítulo três método proposto",
            "Capítulo quatro análise final", "Capítulo cinco conclusões gerais"]
    md = "| " + rows[0] + " | 1 |\n|---|---|\n" + "".join(f"| {r} | {5 * k} |\n" for k, r in enumerate(rows[1:], 1))
    assert "|" not in figtext.toc_tables_to_lines(md)


def test_tabela_de_dados_continua_tabela():
    md = ("| Ano | Valor |\n|---|---|\n| 2019 | 10 |\n| 2020 | 12 |\n| 2021 | 15 |\n| 2022 | 18 |\n"
          "| 2023 | 21 |")
    assert figtext.toc_tables_to_lines(md) == md
    largas = "| a | b | c | d | e |\n|---|---|---|---|---|\n" + "| x | y | z | w | 1 |\n" * 4
    assert figtext.toc_tables_to_lines(largas) == largas


# --------------------------------------------------------------------------- #
# Texto dos gráficos
# --------------------------------------------------------------------------- #
def test_texto_entra_depois_da_imagem_certa():
    md = "A\n\n<!-- image -->\n\nB\n\n![fig](x.png)\n\nC"
    out = figtext.insert_after_images(md, ["", "10 20 30"])
    assert out == "A\n\n<!-- image -->\n\nB\n\n![fig](x.png)\n\n10 20 30\n\nC"
    assert figtext.insert_after_images(md, ["", ""]) == md


def test_texto_vertical_desvirado():
    w = {"text": "9102/10", "upright": False,
         "chars": [{"matrix": (0, 1, -1, 0, 0, 0), "top": 10}, {"matrix": (0, 1, -1, 0, 0, 0), "top": 50}]}
    assert figtext._unrotate(w)["text"] == "01/2019"
    assert figtext._unrotate({"text": "ok", "upright": True})["text"] == "ok"
    w["chars"] = [{"matrix": (0, -1, 1, 0, 0, 0), "top": 10}, {"matrix": (0, -1, 1, 0, 0, 0), "top": 50}]
    assert figtext._unrotate(w)["text"] == "9102/10"


def test_linhas_na_ordem_de_leitura():
    ws = [{"text": "b", "x0": 50, "top": 10, "bottom": 20}, {"text": "a", "x0": 10, "top": 11, "bottom": 21},
          {"text": "c", "x0": 10, "top": 40, "bottom": 50}]
    assert figtext._lines(ws) == ["a b", "c"]


def _grafico(target):
    from reportlab.pdfgen.canvas import Canvas

    c = Canvas(str(target), pagesize=(600, 800))
    c.setFont("Helvetica", 12)
    c.drawString(72, 760, "Parágrafo antes do gráfico.")
    c.rect(100, 400, 300, 250)                      # o gráfico: topo em y=150 e base em y=400 (de cima)
    c.drawString(120, 620, "Vendas 2019")
    c.drawString(120, 420, "120 mil")
    c.saveState()
    c.translate(110, 450)
    c.rotate(90)
    c.drawString(0, 0, "01/2019")
    c.restoreState()
    c.drawString(120, 600, "Legenda dentro")       # já lida pelo Docling como texto: não se repete
    c.save()
    return target


def _box(l, t, r, b):
    return NS(page_no=1, bbox=NS(to_top_left_origin=lambda h, _x=NS(l=l, t=t, r=r, b=b): _x))


def test_texto_do_pdf_dentro_da_figura(tmp_path):
    pytest.importorskip("reportlab")
    pdf = _grafico(tmp_path / "grafico.pdf")
    pic = NS(label=NS(value="picture"), prov=[_box(100, 150, 400, 400)])
    legenda = NS(label=NS(value="text"), prov=[_box(115, 188, 250, 205)])
    sem_prov = NS(label=NS(value="picture"), prov=[])
    doc = NS(iterate_items=lambda **k: iter([(pic, 0), (legenda, 0), (sem_prov, 0)]),
             pages={1: NS(size=NS(height=800))})
    texts = figtext.picture_texts(doc, pdf)
    assert len(texts) == 2 and texts[1] == ""
    assert "Vendas 2019" in texts[0] and "120 mil" in texts[0] and "01/2019" in texts[0]
    assert "Legenda" not in texts[0] and "Parágrafo" not in texts[0]
    assert figtext.picture_texts(NS(iterate_items=lambda **k: iter([(legenda, 0)])), pdf) == []
