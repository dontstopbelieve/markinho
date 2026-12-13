# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 dontstopbelieve — Markinho
"""Mede um modelo `por.traineddata` novo no olmOCR-bench (escaneados antigos e letra miúda) contra o `por` original.

Só ferramenta de desenvolvimento: baixa o teste público (Allen AI, ODC-BY) e o avaliador oficial para uma pasta de
trabalho FORA do repositório. Nada disso entra no Markinho nem no treino.

Uso:
    python treino/medir_olmocr.py --trab /pasta/fora/do/repo --novo por_tipografia.traineddata [--limite 12]

Precisa de acesso a huggingface.co, raw.githubusercontent.com e pypi.org. O Tesseract do sistema é usado com os modelos
“best” (o Markinho com `ocr_model=best`), um por variante: `base` (original) e `novo`.
"""
from __future__ import annotations

import argparse
import collections
import json
import os
import subprocess
import sys
import urllib.request
import zipfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
BENCH = "https://huggingface.co/datasets/allenai/olmOCR-bench/resolve/main/"
BEST = "https://raw.githubusercontent.com/tesseract-ocr/tessdata_best/e12c65a915945e4c28e237a9b52bc4a8f39a0cec/"
CATEGORIAS = ("old_scans", "long_tiny_text")
FUZZY = '''"""Substituto de fuzzysearch.find_near_matches (só medição): trecho a distância de edição <= max_l_dist."""
from types import SimpleNamespace


def find_near_matches(sub, seq, max_l_dist=0, **kw):
    n = len(sub)
    if n == 0:
        return []
    if max_l_dist == 0:
        i = seq.find(sub)
        return [SimpleNamespace(start=i, end=i + n, dist=0)] if i >= 0 else []
    prev = list(range(n + 1))
    for j, ch in enumerate(seq):
        cur = [0]
        for i in range(1, n + 1):
            cur.append(min(prev[i - 1] + (sub[i - 1] != ch), prev[i] + 1, cur[i - 1] + 1))
        if cur[n] <= max_l_dist:
            return [SimpleNamespace(start=max(0, j - n), end=j + 1, dist=cur[n])]
        prev = cur
    return []
'''


def baixar(url: str, destino: Path) -> None:
    if destino.is_file() and destino.stat().st_size:
        return
    destino.parent.mkdir(parents=True, exist_ok=True)
    urllib.request.urlretrieve(url, destino)


def preparar_avaliador(trab: Path) -> Path:
    """Código de testes do olmocr (Apache-2.0) com dois pedaços trocados: fuzzysearch (não instala sem compilador) e
    a conta de fórmulas (não usada nas categorias medidas aqui)."""
    ev = trab / "ev"
    if (ev / "olmocr/bench/tests.py").is_file():
        return ev
    pk = trab / "pk"
    pk.mkdir(parents=True, exist_ok=True)
    subprocess.run([sys.executable, "-m", "pip", "download", "olmocr==0.4.27", "--no-deps", "-d", str(pk), "-q"], check=True)
    whl = next(pk.glob("olmocr-*.whl"))
    with zipfile.ZipFile(whl) as z:
        z.extractall(ev, [n for n in z.namelist() if n.startswith("olmocr/bench/")])
    (ev / "olmocr/__init__.py").touch()
    (ev / "olmocr/bench/__init__.py").write_text("")
    (ev / "olmocr/repeatdetect.py").write_text("class RepeatDetector:\n    pass\n")
    (ev / "olmocr/bench/katex").mkdir(exist_ok=True)
    (ev / "olmocr/bench/katex/render.py").write_text(
        "def compare_rendered_equations(*a, **k): return False\ndef render_equation(*a, **k): return None\n")
    (ev / "fuzzysearch.py").write_text(FUZZY)
    subprocess.run([sys.executable, "-m", "pip", "install", "-q", "rapidfuzz", "beautifulsoup4", "tqdm", "numpy"], check=True)
    return ev


def baixar_teste(trab: Path, cats: tuple[str, ...]) -> list[str]:
    meta = json.load(urllib.request.urlopen("https://huggingface.co/api/datasets/allenai/olmOCR-bench"))
    arqs = [s["rfilename"] for s in meta["siblings"]
            if any(s["rfilename"] == f"bench_data/{c}.jsonl" or s["rfilename"].startswith(f"bench_data/pdfs/{c}/") for c in cats)]
    with ThreadPoolExecutor(8) as ex:
        list(ex.map(lambda f: baixar(BENCH + f, trab / f), arqs))
    return sorted(f for f in arqs if f.endswith(".pdf"))


def variante(trab: Path, nome: str, por: Path | None) -> Path:
    d = trab / "td" / nome
    baixar(BEST + "por.traineddata", d / "por.traineddata") if por is None else (d.mkdir(parents=True, exist_ok=True),
                                                                              (d / "por.traineddata").write_bytes(por.read_bytes()))
    baixar(BEST + "eng.traineddata", d / "eng.traineddata")
    return d


def converter(args) -> None:
    pdf, saida, td = args
    if saida.is_file() and saida.stat().st_size:
        return
    saida.parent.mkdir(parents=True, exist_ok=True)
    env = dict(os.environ, MARKINHO_TESSDATA_BEST=str(td), QT_QPA_PLATFORM="offscreen")
    subprocess.run([sys.executable, "-m", "markinho", str(pdf), "-e", "native", "--opt", "ocr=auto", "--opt", "ocr_model=best",
                    "--limpar", "-o", str(saida)], cwd=REPO, env=env, capture_output=True, timeout=900)


def pontuar(trab: Path, ev: Path, nome: str, cat: str) -> tuple[int, int, dict, dict]:
    sys.path.insert(0, str(ev))
    from olmocr.bench.tests import load_tests

    ok, tot = collections.Counter(), collections.Counter()
    for t in load_tests(str(trab / f"bench_data/{cat}.jsonl")):
        f = trab / "out" / nome / (t.pdf[:-4] + ".md")
        if not f.is_file():
            continue
        try:
            passou, _ = t.run(f.read_text(encoding="utf-8"))
        except Exception:  # noqa: BLE001
            passou = False
        tot[t.type] += 1
        ok[t.type] += bool(passou)
    return sum(ok.values()), sum(tot.values()), dict(ok), dict(tot)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--trab", required=True, type=Path, help="pasta de trabalho, fora do repositório")
    ap.add_argument("--novo", required=True, type=Path, help="por.traineddata a medir")
    ap.add_argument("--limite", type=int, default=0, help="só os N primeiros PDFs de cada categoria (teste rápido)")
    ap.add_argument("--paralelo", type=int, default=4)
    a = ap.parse_args()
    trab = a.trab.resolve()
    if REPO in trab.parents or trab == REPO:
        sys.exit("a pasta de trabalho tem de ficar FORA do repositório")
    trab.mkdir(parents=True, exist_ok=True)
    ev = preparar_avaliador(trab)
    pdfs = baixar_teste(trab, CATEGORIAS)
    if a.limite:
        por_cat = collections.defaultdict(list)
        for f in pdfs:
            por_cat[f.split("/")[2]].append(f)
        pdfs = [f for c in por_cat for f in por_cat[c][: a.limite]]
    tds = {"base": variante(trab, "base", None), "novo": variante(trab, "novo", a.novo)}
    tarefas = [(trab / f, trab / "out" / n / (f.split("pdfs/")[1][:-4] + ".md"), td) for n, td in tds.items() for f in pdfs]
    with ThreadPoolExecutor(a.paralelo) as ex:
        list(ex.map(converter, tarefas))
    res = {}
    for cat in CATEGORIAS:
        for n in tds:
            k, t, ok, tot = pontuar(trab, ev, n, cat)
            res[f"{cat}/{n}"] = {"acertos": k, "testes": t, "pct": round(100 * k / max(1, t), 2), "por_tipo": ok, "totais": tot}
            print(f"{cat:15s} {n:5s} {k}/{t} = {res[f'{cat}/{n}']['pct']}%")
    (trab / "resultado_olmocr.json").write_text(json.dumps(res, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()
