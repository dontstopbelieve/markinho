"""Tabelas “de artigo” (só réguas horizontais, sem linhas verticais) — medido no opendataloader-bench, 08/12/2026."""
from pathlib import Path

import pytest

from markinho.core import convert

pytest.importorskip("reportlab")

TEXT = ("Este é um parágrafo comum do relatório, com várias palavras para formar uma linha inteira de texto e "
        "mais algumas para quebrar a linha e continuar logo abaixo, como acontece no corpo do documento.")


def _page(target: Path, rows: list[tuple[str, str]] | None, chart: bool = False) -> Path:
    from reportlab.pdfgen.canvas import Canvas

    c = Canvas(str(target))
    c.setFont("Helvetica", 10)
    y = 780
    for line in (TEXT[:95], TEXT[95:]):
        c.drawString(60, y, line)
        y -= 14
    y -= 10
    c.setLineWidth(0.8)
    c.line(60, y, 300, y)                               # régua de cima
    y -= 14
    if chart:                                           # rótulos de gráfico: um número por linha, espalhados
        for i, label in enumerate(("44%", "12%", "8%", "32%", "4%")):
            c.drawString(70 + (i % 3) * 80, y, label)
            y -= 14
    else:
        c.setFont("Helvetica-Bold", 10)
        c.drawString(65, y, "Mineral")
        c.drawString(200, y, "CEC")
        c.setFont("Helvetica", 10)
        y -= 14
        for a, b in rows or []:
            c.drawString(65, y, a)
            c.drawString(200, y, b)
            y -= 14
    c.line(60, y + 4, 300, y + 4)                       # régua de baixo
    y -= 20
    c.drawString(60, y, "Depois da tabela o texto continua normalmente, como em qualquer documento.")
    c.save()
    return target


def test_tabela_so_com_reguas_horizontais(tmp_path):
    # como num roteiro de aula: a 2ª coluna fica em branco para o aluno preencher (o detector pelo alinhamento,
    # que pede 2+ células por linha, não pegava)
    rows = [("kaolinite", ""), ("illite", ""), ("smectite", ""), ("humus", "")]
    md = convert(_page(tmp_path / "tabela.pdf", rows), "native").markdown
    assert "| Mineral | CEC |" in md
    assert "| illite |  |" in md and "| humus |  |" in md
    flat = " ".join(md.split())
    assert flat.index("corpo do documento") < flat.index("| Mineral") < flat.index("Depois da tabela")


def test_rotulos_de_grafico_entre_reguas_nao_viram_tabela(tmp_path):
    md = convert(_page(tmp_path / "grafico.pdf", None, chart=True), "native").markdown
    assert "|" not in md
    assert "44%" in md and "32%" in md                  # o texto continua lá


def test_arrumar_grade_de_tabela_desenhada():
    from markinho.pdf import tidy_rows

    rows = [["Jurisdição", "Reserva", "Restrições", "", "Comunicação"],
            [None, None, None, None, "à autoridade"],             # cabeçalho que quebrou em 2 linhas
            ["Argentina", "S", "Proibição perto de rios", "", ""],
            ["Austrália", "N", "Aprovação do Tesouro", "Aquisições informadas", ""],
            [None, None, "linha sem a 1ª célula no meio", None, None]]
    out = tidy_rows(rows)
    assert out[0] == ["Jurisdição", "Reserva", "Restrições", "Comunicação à autoridade"]   # coluna partida juntada
    assert out[2] == ["Austrália", "N", "Aprovação do Tesouro", "Aquisições informadas"]
    assert out[3][2] == "linha sem a 1ª célula no meio"                 # no meio da tabela nada é juntado
    assert len(out) == 4
    # 1ª coluna toda vazia: não sobra tabela de uma coluna só
    one = [["", "Título"], ["", "item 1"], ["", "item 2"]]
    assert all(len(r) == 2 for r in tidy_rows(one))


def test_aviso_da_ia_de_layout_quando_ha_tabela(tmp_path):
    rows = [("Mineral", "Dureza"), ("Quartzo", "7"), ("Calcita", "3"), ("Talco", "1")]
    r = convert(_page(tmp_path / "tabela.pdf", rows), "native")
    assert any("Tabela na página 1" in w and "IA de layout" in w for w in r.warnings)
    sem = convert(_page(tmp_path / "sem.pdf", None), "native")
    assert not any("Tabela na página" in w for w in sem.warnings)
