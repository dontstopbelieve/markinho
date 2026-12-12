# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 dontstopbelieve — Markinho
"""Treino do Tesseract português para ESCANEADOS RUINS (xerox, foto de celular, carimbo, papel velho).

Roda no processador (Kaggle CPU ou qualquer Linux com tesseract-ocr). Passos:
 1. Baixa artigos jurídicos brasileiros em PDF com licença CC BY (Zenodo; lista fixa em FONTES, com checksum).
 2. Tira linhas de texto (sem e-mail, endereço web, ORCID nem DOI: nada de dado pessoal dos autores).
 3. Separa por DOCUMENTO: treino × teste (o teste nunca aparece no treino).
 4. Desenha cada linha com fontes livres e estraga de propósito (inclinação, borrão, xerox, foto, carimbo…).
 5. Ajuste fino do por.traineddata (tessdata_best, commit fixo) com lstmtraining.
 6. Mede o erro (CER) no teste: Tesseract original × ajustado, em linhas estragadas E limpas (não pode piorar o limpo).
Nada vem dos benchmarks (olmOCR-bench, opendataloader-bench): eles ficam só para medir depois, no Markinho.
"""
from __future__ import annotations

import hashlib
import io
import json
import os
import random
import re
import subprocess
import sys
import time
import unicodedata
import urllib.request
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

# ---------------------------------------------------------------- configuração
CFG = {
    "n_docs": int(os.environ.get("N_DOCS", 500)),          # PDFs usados (de FONTES)
    "linhas_treino": int(os.environ.get("N_TREINO", 60000)),
    "linhas_teste": int(os.environ.get("N_TESTE", 2000)),
    "max_iter": int(os.environ.get("MAX_ITER", 30000)),
    "horas_max": float(os.environ.get("HORAS_MAX", 8.0)),   # para antes do limite do Kaggle (12 h)
    "taxa": float(os.environ.get("TAXA", 0.0001)),
    "semente": 2026,
}
TRAB = Path(os.environ.get("TRAB", "/kaggle/working" if Path("/kaggle").exists() else "trab"))
FONTES = Path(os.environ.get("FONTES", "fontes_zenodo.json"))
TESSDATA_BEST = ("https://raw.githubusercontent.com/tesseract-ocr/tessdata_best/"
                 "e12c65a915945e4c28e237a9b52bc4a8f39a0cec/por.traineddata")
FONTES_TIPO = [  # (família, peso) — fontes livres (OFL/GPL com exceção de fonte/URW); escolhidas ao acaso
    ("Liberation Serif", 4), ("Liberation Sans", 4), ("Liberation Mono", 2), ("DejaVu Serif", 2),
    ("DejaVu Sans", 2), ("FreeSerif", 2), ("FreeSans", 2), ("FreeMono", 2), ("Nimbus Roman", 2),
    ("Nimbus Sans", 2), ("Nimbus Mono PS", 2), ("Carlito", 2), ("Caladea", 1), ("Noto Serif", 1), ("Noto Sans", 1),
]
RUIM = re.compile(r"@|https?:|www\.|orcid|doi\.org|doi:|\bdoi\b|e-?mail|lattes|\.com\b|\.br/", re.I)
LOG = []


def log(*a):
    msg = " ".join(str(x) for x in a)
    print(msg, flush=True)
    LOG.append(msg)


# ---------------------------------------------------------------- 1-3. texto
def baixar_pdfs(fontes: list[dict], pasta: Path) -> list[Path]:
    pasta.mkdir(parents=True, exist_ok=True)
    out = []
    for r in fontes:
        p = pasta / f"{r['id']}.pdf"
        if not p.is_file():
            try:
                data = urllib.request.urlopen(r["url"], timeout=120).read()
            except Exception as e:  # noqa: BLE001
                log("falhou", r["id"], e)
                continue
            algo, val = r["checksum"].split(":")
            if hashlib.new(algo, data).hexdigest() != val:
                log("checksum diferente, ignorado:", r["id"])
                continue
            p.write_bytes(data)
        out.append(p)
    return out


def linhas_do_pdf(p: Path) -> list[str]:
    import pdfplumber

    out = []
    try:
        with pdfplumber.open(p) as pdf:
            for pg in pdf.pages[1:40]:                       # sem a 1ª página (nomes, e-mails, afiliações)
                for ln in (pg.extract_text() or "").splitlines():
                    ln = unicodedata.normalize("NFC", " ".join(ln.split()))
                    if not 12 <= len(ln) <= 85 or RUIM.search(ln):
                        continue
                    letras = sum(c.isalpha() for c in ln)
                    if letras < 0.6 * len(ln) or "�" in ln or "(cid:" in ln:
                        continue
                    out.append(ln)
    except Exception as e:  # noqa: BLE001
        log("pdf ilegível", p.name, e)
    return out


# ---------------------------------------------------------------- 4. desenhar e estragar
def achar_fontes() -> list[tuple[str, int]]:
    """Caminho do arquivo de cada família disponível (fc-match), com o peso."""
    out = []
    for fam, w in FONTES_TIPO:
        for estilo in ("", ":bold"):
            r = subprocess.run(["fc-match", "-f", "%{file}|%{family}", fam + estilo], capture_output=True, text=True)
            arq, _, achada = r.stdout.partition("|")
            if arq and fam.split()[0].lower() in achada.lower():
                out.append((arq, w if not estilo else max(1, w // 2)))
    return out


def desenhar(texto: str, fonte: str, tam: int, rng: random.Random) -> Image.Image:
    f = ImageFont.truetype(fonte, tam)
    x0, y0, x1, y1 = f.getbbox(texto)
    m = rng.randint(4, 14)
    img = Image.new("L", (x1 - x0 + 2 * m, y1 - y0 + 2 * m + rng.randint(0, 6)), 255)
    tinta = rng.randint(0, 60)
    ImageDraw.Draw(img).text((m - x0, m - y0), texto, font=f, fill=tinta)
    return img


def estragar(img: Image.Image, rng: random.Random) -> Image.Image:
    """Defeitos de escaneado/foto comuns em documento brasileiro. Cada um entra com uma chance."""
    import cv2

    a = np.asarray(img).astype(np.float32)
    h, w = a.shape
    if rng.random() < 0.6:                                   # papel amarelado/cinza, com manchas suaves
        fundo = rng.uniform(170, 245)
        manchas = cv2.GaussianBlur(np.random.default_rng(rng.randrange(1 << 30)).normal(0, 18, (h, w)).astype(np.float32),
                                   (0, 0), rng.uniform(8, 25))
        a = np.minimum(a, fundo + manchas)
    if rng.random() < 0.35:                                  # sombra de foto de celular (gradiente)
        g = np.linspace(rng.uniform(-60, 0), rng.uniform(-60, 0), w)[None, :]
        a = a + g
    if rng.random() < 0.3:                                   # carimbo / risco por cima (cinza claro)
        c = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))
        d = ImageDraw.Draw(c)
        cx, cy, r = rng.randint(0, w), rng.randint(0, h), rng.randint(h // 2, 2 * h)
        d.ellipse([cx - r, cy - r, cx + r, cy + r], outline=rng.randint(110, 190), width=rng.randint(2, 4))
        a = np.asarray(c).astype(np.float32)
    if rng.random() < 0.5:                                   # tinta fina (desbotada) ou grossa (xerox escuro)
        k = np.ones((2, 2), np.uint8)
        a = cv2.dilate(a, k) if rng.random() < 0.5 else cv2.erode(a, k)
    if rng.random() < 0.5:
        a = cv2.GaussianBlur(a, (0, 0), rng.uniform(0.4, 1.3))
    if rng.random() < 0.5:                                   # ruído de scanner / pontinhos de xerox
        nz = np.random.default_rng(rng.randrange(1 << 30))
        a = a + nz.normal(0, rng.uniform(4, 18), a.shape)
        if rng.random() < 0.4:
            pts = nz.random(a.shape) < rng.uniform(0.001, 0.01)
            a[pts] = rng.uniform(0, 80)
    im = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))
    if rng.random() < 0.7:                                   # página torta
        im = im.rotate(rng.uniform(-1.8, 1.8), resample=Image.BILINEAR, expand=True, fillcolor=int(np.median(a)))
    if rng.random() < 0.5:                                   # baixa resolução (escaneado a 150 dpi, foto pequena)
        f = rng.uniform(0.45, 0.85)
        im = im.resize((max(8, int(im.width * f)), max(8, int(im.height * f))), Image.BILINEAR)
    if rng.random() < 0.5:                                   # compressão de foto/PDF escaneado
        b = io.BytesIO()
        im.save(b, "JPEG", quality=rng.randint(25, 70))
        im = Image.open(io.BytesIO(b.getvalue())).convert("L")
    if rng.random() < 0.25:                                  # binarizado pelo scanner
        t = rng.uniform(110, 170)
        im = im.point(lambda v: 255 if v > t else 0)
    return im


def gerar_um(args) -> str | None:
    i, texto, fonte, pasta, sujo, semente = args
    rng = random.Random(semente)
    try:
        img = desenhar(texto, fonte, rng.randint(20, 40), rng)
        if sujo:
            img = estragar(img, rng)
        base = pasta / f"l{i:06d}"
        img.save(base.with_suffix(".tif"))
        base.with_suffix(".gt.txt").write_text(texto, encoding="utf-8")
        w, h = img.size                       # caixas de linha inteira, como o generate_line_box.py do tesstrain
        caixas = "".join(f"{c} 0 0 {w} {h} 0\n" for c in texto) + f"\t 0 0 {w} {h} 0\n"
        base.with_suffix(".box").write_text(caixas, encoding="utf-8")
        return str(base)
    except Exception:  # noqa: BLE001
        return None


def para_lstmf(base: str) -> str | None:
    r = subprocess.run(["tesseract", base + ".tif", base, "--psm", "13", "lstm.train"], capture_output=True,
                       text=True, env=dict(os.environ, OMP_THREAD_LIMIT="1"))
    return base + ".lstmf" if Path(base + ".lstmf").is_file() else None


def ler(args) -> tuple[str, str]:
    base, modelo_dir, nome = args
    r = subprocess.run(["tesseract", base + ".tif", "stdout", "--psm", "7", "--tessdata-dir", modelo_dir, "-l", nome],
                       capture_output=True, text=True, env=dict(os.environ, OMP_THREAD_LIMIT="1"))
    return " ".join(r.stdout.split()), Path(base + ".gt.txt").read_text(encoding="utf-8")


def cer(pares) -> float:
    from rapidfuzz.distance import Levenshtein

    e = sum(Levenshtein.distance(p, g) for p, g in pares)
    n = sum(len(g) for _, g in pares)
    return round(100 * e / max(1, n), 2)


# ---------------------------------------------------------------- principal
def main() -> None:
    t0 = time.time()
    rng = random.Random(CFG["semente"])
    TRAB.mkdir(parents=True, exist_ok=True)
    fontes = [r for r in json.loads(FONTES.read_text(encoding="utf-8")) if r.get("idioma")]
    rng.shuffle(fontes)
    fontes = fontes[: CFG["n_docs"]]
    pdfs = baixar_pdfs(fontes, TRAB / "pdfs")
    log(f"PDFs: {len(pdfs)} de {len(fontes)}")
    with ProcessPoolExecutor() as ex:
        por_doc = dict(zip([p.stem for p in pdfs], ex.map(linhas_do_pdf, pdfs)))
    docs = [d for d, ls in por_doc.items() if len(ls) >= 20]
    rng.shuffle(docs)
    n_teste_docs = max(1, len(docs) // 10)
    teste_docs, treino_docs = set(docs[:n_teste_docs]), set(docs[n_teste_docs:])
    pool_tr = sorted({ln for d in treino_docs for ln in por_doc[d]})
    pool_te = sorted({ln for d in teste_docs for ln in por_doc[d]} - set(pool_tr))
    log(f"linhas: treino {len(pool_tr)} ({len(treino_docs)} docs), teste {len(pool_te)} ({len(teste_docs)} docs)")
    fontes_arq = achar_fontes()
    log("fontes:", len(fontes_arq), sorted({Path(f).stem for f, _ in fontes_arq}))
    arqs, pesos = zip(*fontes_arq)

    def sorteio(pool, n, pasta, sujo_frac, base_i):
        pasta.mkdir(parents=True, exist_ok=True)
        tarefas = []
        for k in range(n):
            tarefas.append((base_i + k, rng.choice(pool), rng.choices(arqs, pesos)[0], pasta,
                            rng.random() < sujo_frac, rng.randrange(1 << 30)))
        with ProcessPoolExecutor() as ex:
            return [b for b in ex.map(gerar_um, tarefas, chunksize=64) if b]

    tr = sorteio(pool_tr, CFG["linhas_treino"], TRAB / "linhas_treino", 0.85, 0)       # 15% limpas: não esquecer o limpo
    te_sujo = sorteio(pool_te, CFG["linhas_teste"], TRAB / "teste_sujo", 1.0, 10_000_000)
    te_limpo = sorteio(pool_te, CFG["linhas_teste"] // 2, TRAB / "teste_limpo", 0.0, 20_000_000)
    log(f"imagens: treino {len(tr)}, teste estragado {len(te_sujo)}, teste limpo {len(te_limpo)} ({(time.time()-t0)/60:.0f} min)")

    with ProcessPoolExecutor() as ex:
        lst_tr = [x for x in ex.map(para_lstmf, tr, chunksize=64) if x]
        lst_ev = [x for x in ex.map(para_lstmf, te_sujo[:500], chunksize=32) if x]
    (TRAB / "treino.txt").write_text("\n".join(lst_tr) + "\n")
    (TRAB / "aval.txt").write_text("\n".join(lst_ev) + "\n")
    log(f"lstmf: treino {len(lst_tr)}, avaliação {len(lst_ev)} ({(time.time()-t0)/60:.0f} min)")

    base = TRAB / "base"
    base.mkdir(exist_ok=True)
    td = base / "por.traineddata"
    if not td.is_file():
        td.write_bytes(urllib.request.urlopen(TESSDATA_BEST, timeout=300).read())
    subprocess.run(["combine_tessdata", "-e", str(td), str(base / "por.lstm")], check=True, capture_output=True)
    saida = TRAB / "modelo"
    saida.mkdir(exist_ok=True)
    resta_h = CFG["horas_max"] - (time.time() - t0) / 3600 - 0.6        # deixa tempo para medir e empacotar
    cmd = ["lstmtraining", "--model_output", str(saida / "por_esc"), "--continue_from", str(base / "por.lstm"),
           "--traineddata", str(td), "--train_listfile", str(TRAB / "treino.txt"),
           "--eval_listfile", str(TRAB / "aval.txt"), "--max_iterations", str(CFG["max_iter"]),
           "--learning_rate", str(CFG["taxa"]), "--target_error_rate", "0.5"]
    log("treino:", " ".join(cmd[1:3]), f"(até {resta_h:.1f} h)")
    proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    limite = time.time() + resta_h * 3600
    for linha in proc.stdout:
        if "At iteration" in linha or "New best" in linha or "Finished" in linha:
            log(linha.strip()[:200])
        if time.time() > limite:
            proc.terminate()
            log("tempo esgotado: para e usa o melhor ponto salvo")
            break
    proc.wait()
    ckpt = sorted(saida.glob("por_esc_*.checkpoint"), key=lambda p: float(re.findall(r"_([\d.]+)_", p.name)[0])
                  if re.findall(r"_([\d.]+)_", p.name) else 99)
    melhor = ckpt[0] if ckpt else saida / "por_esc_checkpoint"
    log("melhor ponto:", melhor.name)
    final = TRAB / "por_escaneado.traineddata"
    subprocess.run(["lstmtraining", "--stop_training", "--continue_from", str(melhor), "--traineddata", str(td),
                    "--model_output", str(final)], check=True, capture_output=True)
    final_int = TRAB / "por_escaneado_int.traineddata"
    subprocess.run(["lstmtraining", "--stop_training", "--convert_to_int", "--continue_from", str(melhor),
                    "--traineddata", str(td), "--model_output", str(final_int)], check=True, capture_output=True)

    # medir: original × ajustado, estragado e limpo
    mdir = TRAB / "medir"
    mdir.mkdir(exist_ok=True)
    for nome, arq in (("por", td), ("por_escaneado", final), ("por_escaneado_int", final_int)):
        (mdir / f"{nome}.traineddata").write_bytes(Path(arq).read_bytes())
    rel = {"cfg": CFG, "docs_treino": len(treino_docs), "docs_teste": len(teste_docs),
           "linhas_treino": len(lst_tr), "minutos": None, "cer": {}}
    for conj, bases in (("estragado", te_sujo), ("limpo", te_limpo)):
        for nome in ("por", "por_escaneado", "por_escaneado_int"):
            with ProcessPoolExecutor() as ex:
                pares = list(ex.map(ler, [(b, str(mdir), nome) for b in bases], chunksize=32))
            rel["cer"][f"{conj}/{nome}"] = cer(pares)
            log(f"CER {conj:9s} {nome:18s} {rel['cer'][f'{conj}/{nome}']}%")
    rel["minutos"] = round((time.time() - t0) / 60)
    rel["fontes_dos_textos"] = [{"id": r["id"], "doi": r.get("doi"), "titulo": r["titulo"], "autores": r["autores"],
                                 "licenca": r["licenca"]} for r in fontes if r["id"] and str(r["id"]) in por_doc]
    rel["registro"] = LOG
    (TRAB / "relatorio.json").write_text(json.dumps(rel, ensure_ascii=False, indent=1), encoding="utf-8")
    import zipfile

    z = TRAB / "markinho_tesseract_escaneados.zip"
    with zipfile.ZipFile(z, "w", zipfile.ZIP_DEFLATED) as zf:
        for f in (final, final_int, TRAB / "relatorio.json"):
            zf.write(f, f.name)
    log(f"pronto: {z} ({z.stat().st_size / 1e6:.1f} MB) — {rel['minutos']} min")


if __name__ == "__main__":
    sys.exit(main())
