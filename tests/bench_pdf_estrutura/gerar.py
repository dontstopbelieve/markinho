# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 dontstopbelieve — Markinho
"""Gera PDFs sintéticos de estrutura difícil e o gabarito de cada um (gabarito.json).

Uso: python tests/bench_pdf_estrutura/gerar.py PASTA
Casos: duas colunas, cabeçalho/rodapé repetidos, tabela com célula mesclada, tabela quebrada entre páginas,
recibo (texto disperso), escaneado com títulos e livro longo (tempo e memória).
Os textos são nossos: o resultado serve para achar defeitos e acompanhar a evolução, não para comparar com outras
ferramentas (os PDFs foram escritos por nós, então os números são otimistas)."""
from __future__ import annotations

import json
import sys
from pathlib import Path

from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas

W, H = A4
L1 = ["O contrato de locação residencial fixa prazo de trinta meses.",
      "O locatário paga o aluguel até o quinto dia útil de cada mês.",
      "A garantia é feita por caução equivalente a três aluguéis.",
      "Benfeitorias necessárias serão indenizadas ao fim do contrato."]
L2 = ["A rescisão antecipada exige aviso prévio por escrito de trinta dias.",
      "O imóvel será devolvido nas mesmas condições da vistoria inicial.",
      "Danos por mau uso são de responsabilidade exclusiva do locatário.",
      "Foro eleito é o da comarca onde se situa o imóvel locado."]


def _quebra(frase: str, largura: int = 40) -> list[str]:
    """Quebra a frase em linhas curtas, na palavra (a coluna fica bem mais estreita que a metade da página)."""
    import textwrap

    return textwrap.wrap(frase, largura)


def _txt(c, x, y, lines, size=11, lead=16):
    c.setFont("Helvetica", size)
    for ln in lines:
        c.drawString(x, y, ln)
        y -= lead
    return y


def _clausula(n: int) -> str:
    return (f"A cláusula {n} do contrato de locação fixa que o locatário pagará o aluguel até o dia {n + 4} de cada mês.")


def duas_colunas(p: Path) -> dict:
    """Texto corrido em duas colunas que ocupam a página (12 cláusulas de cada lado, de duas a três linhas cada)."""
    c = canvas.Canvas(str(p), pagesize=A4)
    c.setFont("Helvetica-Bold", 20)
    c.drawString(60, H - 80, "Contrato de Locação")
    c.setFont("Helvetica-Bold", 14)
    c.drawString(60, H - 120, "Cláusulas principais")
    esq, dir_ = [_clausula(n) for n in range(1, 13)], [_clausula(n) for n in range(13, 25)]
    for x, col in ((60, esq), (320, dir_)):
        y = H - 160
        for frase in col:
            y = _txt(c, x, y, _quebra(frase), 11, 14) - 8
    c.showPage(); c.save()
    return {"titulos": {"Contrato de Locação": 1, "Cláusulas principais": 2}, "ordem": esq + dir_}


def cabecalho_rodape(p: Path) -> dict:
    c = canvas.Canvas(str(p), pagesize=A4)
    corpo = []
    for n in range(1, 4):
        c.setFont("Helvetica", 9)
        c.drawString(60, H - 40, "RELATÓRIO ANUAL DA ASSOCIAÇÃO")
        c.drawString(W / 2 - 20, 30, f"Página {n} de 3")
        frase = [f"Este é o primeiro parágrafo da página {n} do relatório anual.",
                 f"A seguir vem o segundo parágrafo, também da página {n}, com fatos importantes."]
        corpo += frase
        _txt(c, 60, H - 120, frase, 12, 40)
        c.showPage()
    c.save()
    return {"corpo": corpo, "ruido": ["RELATÓRIO ANUAL DA ASSOCIAÇÃO", "Página 1 de 3", "Página 2 de 3", "Página 3 de 3"]}


def _grade(c, x, y, rows, cw, rh, merges=()):
    c.setFont("Helvetica", 10)
    for i, row in enumerate(rows):
        for j, cell in enumerate(row):
            c.rect(x + sum(cw[:j]), y - (i + 1) * rh, cw[j], rh)
            if cell:
                c.drawString(x + sum(cw[:j]) + 4, y - (i + 1) * rh + 7, cell)


def tabelas(p: Path) -> dict:
    c = canvas.Canvas(str(p), pagesize=A4)
    c.setFont("Helvetica-Bold", 13)
    c.drawString(60, H - 70, "Tabela 1 - Vendas por região")
    rows1 = [["Região", "Produto", "Total"], ["Norte", "Arroz", "120"], ["", "Feijão", "80"],
             ["Sul", "Arroz", "200"], ["", "Feijão", "150"]]            # "Norte"/"Sul" ocupam duas linhas (mesclado)
    _grade(c, 60, H - 90, rows1, [110, 130, 90], 24)
    c.setFont("Helvetica-Bold", 13)
    c.drawString(60, 330, "Tabela 2 - Estoque (continua na próxima página)")
    rows2a = [["Código", "Descrição", "Qtd"], ["A-01", "Parafuso", "500"], ["A-02", "Porca", "450"]]
    _grade(c, 60, 310, rows2a, [90, 150, 70], 24)
    c.showPage()
    rows2b = [["A-03", "Arruela", "300"], ["A-04", "Prego", "900"]]
    _grade(c, 60, H - 60, rows2b, [90, 150, 70], 24)
    c.showPage(); c.save()
    cel = {c_ for r in rows1[1:] for c_ in r if c_} | {"Região", "Produto", "Total"}
    cel |= {c_ for r in rows2a + rows2b for c_ in r}
    return {"celulas": sorted(cel), "tabelas_esperadas": 2}


def recibo(p: Path) -> dict:
    c = canvas.Canvas(str(p), pagesize=A4)
    c.setFont("Helvetica-Bold", 16)
    c.drawString(200, H - 70, "RECIBO DE PAGAMENTO")
    campos = [("Recebi de", "Maria Aparecida Souza"), ("A quantia de", "R$ 1.250,00"),
              ("Referente a", "serviços de pintura"), ("Data", "12/03/2026"), ("Emitente", "Joaquim Pereira Lima")]
    y = H - 130
    for k, v in campos:
        c.setFont("Helvetica-Bold", 11); c.drawString(70, y, k + ":")
        c.setFont("Helvetica", 11); c.drawString(190, y, v)
        y -= 34
    c.showPage(); c.save()
    return {"palavras": ["RECIBO", "PAGAMENTO", "Maria", "Aparecida", "Souza", "1.250,00", "pintura", "12/03/2026", "Joaquim",
                         "Pereira", "Lima", "Recebi", "quantia"]}


def livro(p: Path, paginas: int = 60) -> dict:
    c = canvas.Canvas(str(p), pagesize=A4)
    for n in range(1, paginas + 1):
        c.setFont("Helvetica-Bold", 14)
        c.drawString(60, H - 70, f"Capítulo {n}")
        _txt(c, 60, H - 110, [f"Parágrafo {k} do capítulo {n}: o prazo de entrega é de {k * 3} dias corridos." for k in range(1, 38)],
             10, 18)
        c.showPage()
    c.save()
    return {"paginas": paginas}


def main(pasta: str) -> None:
    out = Path(pasta); out.mkdir(parents=True, exist_ok=True)
    gab = {}
    for nome, fn in (("duas_colunas", duas_colunas), ("cabecalho_rodape", cabecalho_rodape), ("tabelas", tabelas),
                     ("recibo", recibo), ("livro", livro)):
        gab[nome] = fn(out / f"{nome}.pdf")
    (out / "gabarito.json").write_text(json.dumps(gab, ensure_ascii=False, indent=1), encoding="utf-8")
    print("PDFs em", out)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "bench_pdf")
