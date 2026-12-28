# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 dontstopbelieve — Markinho
"""Mede o Markinho nos PDFs de estrutura difícil gerados por `gerar.py` (métricas automáticas, sem IA de juiz).

Uso: python tests/bench_pdf_estrutura/medir.py PASTA [--json saida.json]
Métricas: ordem de leitura, títulos, cabeçalho/rodapé, células de tabela, palavras de recibo, páginas escaneadas
(OCR), e tempo e memória por página num livro de 60 páginas."""
from __future__ import annotations

import json
import re
import resource
import sys
import tempfile
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from markinho import convert  # noqa: E402


def _norm(s: str) -> str:
    return re.sub(r"\s+", " ", re.sub(r"[*_`#|>-]", " ", s)).strip().lower()


def _md(path: Path, opts: dict | None = None) -> str:
    return convert(path, "auto", opts or {}).markdown


def _recall(md: str, itens: list[str]) -> float:
    n = _norm(md)
    return sum(_norm(i) in n for i in itens) / len(itens)


def _ordem(md: str, frases: list[str]) -> bool:  # noqa: F811 — usada só por quem quiser a ordem das frases inteiras
    n, pos = _norm(md), []
    for f in frases:
        k = n.find(_norm(f))
        if k < 0:
            return False
        pos.append(k)
    return pos == sorted(pos)


def _clausulas(md: str, total: int) -> dict:
    """Ordem de leitura pelos números das cláusulas (aguenta o OCR quebrar as linhas de outro jeito)."""
    nums = [int(n) for n in re.findall(r"cl[aá]usula\s+(\d+)", md, re.I)]
    return {"clausulas_achadas": f"{len(set(nums))}/{total}", "ordem_de_leitura_certa": nums == sorted(nums) and len(set(nums)) == total}


def _titulos(md: str, titulos: dict[str, int]) -> dict:
    achados = {}
    for ln in md.splitlines():
        m = re.match(r"^(#{1,6})\s+(.*)$", ln)
        if m:
            achados[_norm(m.group(2))] = len(m.group(1))
    ok = [t for t in titulos if _norm(t) in achados]
    hierarquia = (len(ok) == len(titulos) and achados[_norm("Contrato de Locação")] < achados[_norm("Cláusulas principais")]
                  if "Contrato de Locação" in titulos else None)
    return {"titulos_achados": f"{len(ok)}/{len(titulos)}", "hierarquia_certa": hierarquia}


def _tabelas_md(md: str) -> int:
    return len(re.findall(r"(?m)^\|\s*:?-{3,}", md))


def _escaneado(pdf: Path, destino: Path) -> Path:
    import pypdfium2 as pdfium

    page = pdfium.PdfDocument(str(pdf))[0]
    img = page.render(scale=200 / 72, grayscale=True).to_pil()
    img.save(destino, resolution=200)
    return destino


def main(pasta: str, saida: str | None = None) -> dict:
    d = Path(pasta)
    gab = json.loads((d / "gabarito.json").read_text(encoding="utf-8"))
    r: dict = {}

    md = _md(d / "duas_colunas.pdf")
    tot = len(gab["duas_colunas"]["ordem"])
    r["duas_colunas"] = {**_clausulas(md, tot), "frases_inteiras": round(_recall(md, gab["duas_colunas"]["ordem"]), 3),
                         **_titulos(md, gab["duas_colunas"]["titulos"])}

    g = gab["cabecalho_rodape"]
    for nome, opts in (("padrao", {}), ("tirando_cabecalhos", {"pdf_strip_headers": True})):
        md = _md(d / "cabecalho_rodape.pdf", opts)
        r.setdefault("cabecalho_rodape", {})[nome] = {
            "corpo": round(_recall(md, g["corpo"]), 3),
            "linhas_de_cabecalho_ou_rodape_no_texto": sum(_norm(x) in _norm(md) for x in g["ruido"])}

    md = _md(d / "tabelas.pdf")
    r["tabelas"] = {"celulas": round(_recall(md, gab["tabelas"]["celulas"]), 3),
                    "tabelas_no_markdown": _tabelas_md(md), "esperadas": gab["tabelas"]["tabelas_esperadas"]}

    md = _md(d / "recibo.pdf")
    r["recibo"] = {"palavras": round(_recall(md, gab["recibo"]["palavras"]), 3)}

    with tempfile.TemporaryDirectory() as tmp:
        t = Path(tmp)
        esc = _escaneado(d / "duas_colunas.pdf", t / "esc_colunas.pdf")
        md = _md(esc)
        r["escaneado_duas_colunas"] = {**_clausulas(md, tot),
                                       "frases_inteiras": round(_recall(md, gab["duas_colunas"]["ordem"]), 3),
                                       **_titulos(md, gab["duas_colunas"]["titulos"])}
        esc = _escaneado(d / "recibo.pdf", t / "esc_recibo.pdf")
        r["escaneado_recibo"] = {"palavras": round(_recall(_md(esc), gab["recibo"]["palavras"]), 3)}

    n = gab["livro"]["paginas"]
    t0 = time.time()
    md = _md(d / "livro.pdf")
    seg = time.time() - t0
    r["livro_texto"] = {"paginas": n, "segundos_por_pagina": round(seg / n, 3),
                        "pico_de_memoria_mb": resource.getrusage(resource.RUSAGE_SELF).ru_maxrss // 1024,
                        "capitulos_achados": len(set(re.findall(r"Capítulo (\d+)", md)))}
    print(json.dumps(r, ensure_ascii=False, indent=1))
    if saida:
        Path(saida).write_text(json.dumps(r, ensure_ascii=False, indent=1), encoding="utf-8")
    return r


if __name__ == "__main__":
    a = sys.argv[1:]
    main(a[0], a[a.index("--json") + 1] if "--json" in a else None)
