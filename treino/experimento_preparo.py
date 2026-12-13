# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 dontstopbelieve — Markinho
"""Experimento: o que ganhamos se cada página escolher o próprio preparo de imagem antes do OCR?

Só ferramenta de desenvolvimento (dados do olmOCR-bench numa pasta de trabalho FORA do repositório). Nada é inventado:
cada variante é uma leitura real da mesma página; a escolha automática usa só o que o OCR devolveu (quantas palavras
existem no dicionário do idioma), sem olhar o gabarito. O gabarito só serve para medir o resultado.

Para cada página de `old_scans`: variantes do preparo (original, contraste local, nitidez, binarização adaptativa,
fundo uniformizado, ampliada), cada uma convertida pelo Markinho (Tesseract “best”, `--limpar`). Mede:
 - cada variante sozinha (como se fosse a receita fixa);
 - ESCOLHA AUTOMÁTICA (a variante com mais palavras válidas na saída);
 - TETO (oráculo: a melhor variante de cada página, vista pelo gabarito — não é alcançável, só mostra o limite).

Uso: python treino/experimento_preparo.py --trab /pasta/fora/do/repo  (usa o que `medir_olmocr.py` já baixou, ou baixa)
"""
from __future__ import annotations

import argparse
import collections
import json
import re
import subprocess
import sys
import unicodedata
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import medir_olmocr as M

VARIANTES = ("orig", "clahe", "nitidez", "binaria", "fundo", "ampliada")


def preparar(img, nome: str):
    import cv2
    import numpy as np

    g = np.asarray(img.convert("L"))
    if nome == "clahe":
        g = cv2.createCLAHE(clipLimit=3.0, tileGridSize=(8, 8)).apply(g)
    elif nome in ("nitidez", "ampliada"):
        if nome == "ampliada":
            g = cv2.resize(g, None, fx=1.5, fy=1.5, interpolation=cv2.INTER_CUBIC)
        fino = cv2.GaussianBlur(g, (0, 0), 2.0)
        g = cv2.addWeighted(g, 1.8, fino, -0.8, 0)
    elif nome == "binaria":
        g = cv2.adaptiveThreshold(g, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C, cv2.THRESH_BINARY, 51, 15)
    elif nome == "fundo":
        fundo = cv2.GaussianBlur(cv2.dilate(g, np.ones((15, 15), np.uint8)), (0, 0), 30)
        g = cv2.divide(g, np.maximum(fundo, 1), scale=255)
        g = cv2.normalize(g, None, 0, 255, cv2.NORM_MINMAX)
    from PIL import Image

    return Image.fromarray(g)


def imagem_da_pagina(pdf: Path, tmp: Path):
    """Imagem original embutida no PDF (sem redesenhar) e a resolução dela."""
    from PIL import Image

    tmp.mkdir(parents=True, exist_ok=True)
    subprocess.run(["pdfimages", "-all", "-f", "1", "-l", "1", str(pdf), str(tmp / "i")], check=True, capture_output=True)
    arq = sorted(tmp.glob("i-*"))[0]
    lista = subprocess.run(["pdfimages", "-list", "-f", "1", "-l", "1", str(pdf)], capture_output=True, text=True).stdout.split("\n")
    ppi = int(float(lista[2].split()[12])) if len(lista) > 2 and len(lista[2].split()) > 12 else 96
    return Image.open(arq), ppi


def gerar_variante(args) -> None:
    pdf, nome, destino = args
    if destino.is_file():
        return
    tmp = destino.parent / ("_" + destino.stem)
    try:
        img, ppi = imagem_da_pagina(pdf, tmp)
        out = preparar(img, nome)
        destino.parent.mkdir(parents=True, exist_ok=True)
        fator = 1.5 if nome == "ampliada" else 1
        out.save(destino, "PDF", resolution=ppi * fator)
    finally:
        for f in tmp.glob("*"):
            f.unlink()
        if tmp.is_dir():
            tmp.rmdir()


def dicionario() -> set[str]:
    def limpa(s: str) -> str:
        return "".join(c for c in unicodedata.normalize("NFD", s.lower()) if not unicodedata.combining(c))

    palavras = set()
    for arq in ("/usr/share/dict/american-english", "/usr/share/dict/brazilian"):
        p = Path(arq)
        if p.is_file():
            palavras |= {limpa(w) for w in p.read_text(encoding="utf-8", errors="ignore").split()}
    return palavras


def palavras_validas(texto: str, dic: set[str]) -> tuple[int, int]:
    def limpa(s: str) -> str:
        return "".join(c for c in unicodedata.normalize("NFD", s.lower()) if not unicodedata.combining(c))

    toks = [limpa(t) for t in re.findall(r"[^\W\d_]{3,}", texto)]
    ok = sum(t in dic for t in toks)
    return ok, len(toks) - ok


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--trab", required=True, type=Path)
    ap.add_argument("--limite", type=int, default=0)
    ap.add_argument("--paralelo", type=int, default=4)
    a = ap.parse_args()
    trab = a.trab.resolve()
    ev = M.preparar_avaliador(trab)
    pdfs = M.baixar_teste(trab, ("old_scans",))
    if a.limite:
        pdfs = pdfs[: a.limite]
    td = M.variante(trab, "base", None)
    # 1) variantes de imagem (PDF de uma imagem só) e 2) conversão de cada uma
    tarefas_img = [(trab / f, v, trab / "var" / v / f.split("pdfs/")[1]) for f in pdfs for v in VARIANTES if v != "orig"]
    with ThreadPoolExecutor(a.paralelo) as ex:
        list(ex.map(gerar_variante, tarefas_img))
    conv = []
    for f in pdfs:
        rel = f.split("pdfs/")[1]
        for v in VARIANTES:
            origem = trab / f if v == "orig" else trab / "var" / v / rel
            conv.append((origem, trab / "out" / ("prep_" + v) / (rel[:-4] + ".md"), td))
    with ThreadPoolExecutor(a.paralelo) as ex:
        list(ex.map(M.converter, conv))
    # 3) pontuação por página e variante
    sys.path.insert(0, str(ev))
    from olmocr.bench.tests import load_tests

    testes = collections.defaultdict(list)
    for t in load_tests(str(trab / "bench_data/old_scans.jsonl")):
        testes[t.pdf].append(t)
    dic = dicionario()
    tabela = {}                                               # página → variante → (acertos, total, válidas, inválidas)
    for pdf, ts in testes.items():
        for v in VARIANTES:
            f = trab / "out" / ("prep_" + v) / (pdf[:-4] + ".md")
            if not f.is_file():
                continue
            txt = f.read_text(encoding="utf-8")
            ok = 0
            for t in ts:
                try:
                    ok += bool(t.run(txt)[0])
                except Exception:  # noqa: BLE001
                    pass
            val, inval = palavras_validas(txt, dic)
            tabela.setdefault(pdf, {})[v] = (ok, len(ts), val, inval)
    # 4) resultados
    n = sum(len(testes[pdf]) for pdf in tabela)
    res = {}
    for v in VARIANTES:
        res[v] = sum(t[v][0] for t in tabela.values() if v in t)
    auto = oraculo = 0
    escolhas = collections.Counter()
    for pdf, t in tabela.items():
        vs = [v for v in VARIANTES if v in t]
        melhor = max(vs, key=lambda v: (t[v][2] - 0.3 * t[v][3], v == "orig"))          # mais palavras válidas, poucas inválidas
        escolhas[melhor] += 1
        auto += t[melhor][0]
        oraculo += max(t[v][0] for v in vs)
    print(f"{len(tabela)} páginas, {n} testes")
    for v in VARIANTES:
        print(f"  só {v:8s} {res[v]:4d} = {100 * res[v] / n:5.1f}%")
    print(f"  ESCOLHA AUTOMÁTICA {auto:4d} = {100 * auto / n:5.1f}%   (escolhas: {dict(escolhas)})")
    print(f"  TETO (oráculo)     {oraculo:4d} = {100 * oraculo / n:5.1f}%")
    (trab / "resultado_preparo.json").write_text(json.dumps(
        {"paginas": tabela, "por_variante": res, "auto": auto, "oraculo": oraculo, "testes": n}, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()
