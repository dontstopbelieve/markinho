# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 dontstopbelieve — Markinho
"""Treino do Tesseract português para TIPOGRAFIA ANTIGA: jornal e livro antigo, e datilografia (máquina de escrever).

Continuação de `treino_escaneados.py` (que ajustou só com fontes modernas e não melhorou escaneados reais).
Aqui o que muda é o QUE se desenha:
 1. Texto: livros em português e inglês em DOMÍNIO PÚBLICO do Projeto Gutenberg (autor morto até 1950, lista oficial
    do catálogo), com a ortografia da época; mais um pouco de texto moderno (artigos CC BY do Zenodo) para não esquecer o limpo.
 2. Fontes: de época (IM Fell, Old Standard TT, Sorts Mill Goudy) e de máquina de escrever (Courier Prime,
    Special Elite, Cutive Mono) — SIL OFL 1.1 / Apache-2.0, baixadas de commit fixo do repositório google/fonts.
 3. Defeitos: papel de jornal (grão, manchas, amarelado), tinta que se espalha ou falha, verso aparecendo (transparência),
    fita gasta e letras fora de linha na máquina de escrever, baixa resolução, JPEG, xerox.
 4. Separa por LIVRO/DOCUMENTO: o teste nunca aparece no treino. Ajuste fino do `por` (tessdata_best, commit fixo).
 5. Mede o erro (CER) do original × ajustado em quatro conjuntos: impresso antigo, datilografia, moderno estragado e
    moderno limpo (os dois últimos não podem piorar).
Nada vem dos benchmarks (olmOCR-bench, opendataloader-bench): eles ficam só para medir depois, no Markinho.
"""
from __future__ import annotations

import csv
import io
import json
import math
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
from PIL import Image, ImageDraw, ImageFont

import treino_escaneados as T

UA = {"User-Agent": "Mozilla/5.0 (compatible; treino-de-ocr)"}      # o Gutenberg recusa o cliente padrão do Python
GOOGLE_FONTS = "97b86ff6f36da243cc5de16185f9e82eebec2970"        # commit fixo (conferido em 12/12/2026)
_RAW = f"https://raw.githubusercontent.com/google/fonts/{GOOGLE_FONTS}/"
# arquivo → (caminho no repositório, tipo, peso do sorteio)
FONTES_ANTIGAS = {
    "IMFeENrm28P.ttf": ("ofl/imfellenglish/IMFeENrm28P.ttf", "impresso", 4),
    "IMFeENit28P.ttf": ("ofl/imfellenglish/IMFeENit28P.ttf", "impresso", 1),
    "IMFeFCrm28P.ttf": ("ofl/imfellfrenchcanon/IMFeFCrm28P.ttf", "impresso", 2),
    "IMFeGPrm28P.ttf": ("ofl/imfellgreatprimer/IMFeGPrm28P.ttf", "impresso", 2),
    "OldStandard-Regular.ttf": ("ofl/oldstandardtt/OldStandard-Regular.ttf", "impresso", 5),
    "OldStandard-Bold.ttf": ("ofl/oldstandardtt/OldStandard-Bold.ttf", "impresso", 1),
    "OldStandard-Italic.ttf": ("ofl/oldstandardtt/OldStandard-Italic.ttf", "impresso", 1),
    "SortsMillGoudy-Regular.ttf": ("ofl/sortsmillgoudy/SortsMillGoudy-Regular.ttf", "impresso", 3),
    "CourierPrime-Regular.ttf": ("ofl/courierprime/CourierPrime-Regular.ttf", "maquina", 4),
    "CourierPrime-Bold.ttf": ("ofl/courierprime/CourierPrime-Bold.ttf", "maquina", 1),
    "SpecialElite-Regular.ttf": ("apache/specialelite/SpecialElite-Regular.ttf", "maquina", 5),
    "CutiveMono-Regular.ttf": ("ofl/cutivemono/CutiveMono-Regular.ttf", "maquina", 3),
}
CATALOGO = "https://www.gutenberg.org/cache/epub/feeds/pg_catalog.csv"
TIPO: dict[str, str] = {}          # arquivo da fonte → "impresso" | "maquina" | "moderno" (preenchido em main)
CFGX = {
    "livros_pt": int(os.environ.get("LIVROS_PT", 90)),
    "livros_en": int(os.environ.get("LIVROS_EN", 60)),
    "morto_ate": int(os.environ.get("MORTO_ATE", 1950)),     # domínio público no Brasil: 70 anos após a morte
}


def _abrir(url: str, espera: int) -> bytes:
    return urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=espera).read()


# ---------------------------------------------------------------- 1. textos (domínio público)
def morte_do_autor(campo: str) -> int | None:
    anos = re.findall(r"(\d{4})-(\d{4})", campo)
    return int(anos[-1][1]) if anos else None


def livros_gutenberg(rng: random.Random) -> list[dict]:
    """Sorteia livros do catálogo oficial: texto, pt/en, todos os autores mortos até `morto_ate`."""
    dados = _abrir(CATALOGO, 300).decode("utf-8")
    por_lingua: dict[str, list[dict]] = {"pt": [], "en": []}
    for r in csv.DictReader(io.StringIO(dados)):
        if r.get("Type") != "Text" or r.get("Language") not in por_lingua:
            continue
        autores = [a for a in (r.get("Authors") or "").split(";") if a.strip()]
        mortes = [morte_do_autor(a) for a in autores]
        if not autores or any(m is None or m > CFGX["morto_ate"] for m in mortes):
            continue
        por_lingua[r["Language"]].append({"id": r["Text#"], "titulo": r["Title"], "autores": r["Authors"],
                                          "lingua": r["Language"]})
    out = []
    for lg, n in (("pt", CFGX["livros_pt"]), ("en", CFGX["livros_en"])):
        pool = sorted(por_lingua[lg], key=lambda r: int(r["id"]))
        rng.shuffle(pool)
        out += pool[:n]
    return out


def linhas_do_livro(livro: dict, pasta: Path, rng: random.Random) -> list[str]:
    pasta.mkdir(parents=True, exist_ok=True)
    p = pasta / f"{livro['id']}.txt"
    if not p.is_file():
        for url in (f"https://www.gutenberg.org/cache/epub/{livro['id']}/pg{livro['id']}.txt",
                    f"https://www.gutenberg.org/files/{livro['id']}/{livro['id']}-0.txt"):
            try:
                p.write_bytes(_abrir(url, 120))
                break
            except Exception:  # noqa: BLE001
                continue
        else:
            return []
    txt = p.read_text("utf-8", errors="ignore")
    i = txt.find("*** START")
    if i >= 0:
        txt = txt[txt.find("\n", i) + 1:]
    j = txt.find("*** END")
    if j >= 0:
        txt = txt[:j]
    out = []
    for ln in txt.splitlines():
        ln = unicodedata.normalize("NFC", " ".join(ln.split()))
        if T.RUIM.search(ln) or "[" in ln or "�" in ln or len(ln) < 14:
            continue
        if sum(c.isalpha() for c in ln) < 0.65 * len(ln):
            continue
        while len(ln) > 62:                                  # coluna de jornal: linhas curtas
            corte = ln.rfind(" ", 20, rng.randint(32, 60))
            if corte < 0:
                break
            if rng.random() < 0.7:
                out.append(ln[:corte])
            ln = ln[corte + 1:]
        if 14 <= len(ln) <= 70:
            out.append(ln)
    return out


# ---------------------------------------------------------------- 2. fontes
def baixar_fontes(pasta: Path) -> list[tuple[str, str, int]]:
    pasta.mkdir(parents=True, exist_ok=True)
    out = []
    for nome, (caminho, tipo, peso) in FONTES_ANTIGAS.items():
        p = pasta / nome
        if not p.is_file():
            try:
                p.write_bytes(urllib.request.urlopen(_RAW + caminho, timeout=120).read())
            except Exception as e:  # noqa: BLE001
                T.log("fonte falhou", nome, e)
                continue
        try:
            f = ImageFont.truetype(str(p), 30)
            if any(f.getmask(c).getbbox() is None for c in "ãõçáéíóúâêôÉ"):
                T.log("fonte sem acentos, ignorada:", nome)
                continue
        except Exception:  # noqa: BLE001
            continue
        out.append((str(p), tipo, peso))
    return out


# ---------------------------------------------------------------- 3. desenhar e estragar à moda antiga
def _desenhar_maquina(texto: str, fonte: str, tam: int, rng: random.Random) -> Image.Image:
    """Letra por letra: força de batida diferente, letras fora de linha, fita gasta."""
    f = ImageFont.truetype(fonte, tam)
    larg = f.getlength("M")
    m = rng.randint(6, 16)
    img = Image.new("L", (int(larg * len(texto)) + 2 * m + 6, int(tam * 1.5) + 2 * m), 255)
    d = ImageDraw.Draw(img)
    fita = rng.randint(15, 105)                              # fita nova (escura) … gasta (clara)
    deriva = rng.uniform(-0.6, 0.6)
    x = m
    for i, ch in enumerate(texto):
        batida = min(175, max(5, fita + rng.randint(-20, 55)))
        dy = rng.gauss(0, 1.1) + deriva * math.sin(i / 9)
        dx = rng.gauss(0, 0.7)
        if ch != " ":
            d.text((x + dx, m + dy), ch, font=f, fill=batida)
        x += larg                                            # monoespaçada: avanço fixo
    return img


def desenhar_antigo(texto: str, fonte: str, tam: int, rng: random.Random) -> Image.Image:
    if TIPO.get(fonte) == "maquina":
        return _desenhar_maquina(texto, fonte, tam, rng)
    return T_desenhar_orig(texto, fonte, tam, rng)


def estragar_antigo(img: Image.Image, rng: random.Random, tipo: str) -> Image.Image:
    """Papel de jornal e tinta velha. Depois, metade das vezes, também os defeitos gerais de escaneado."""
    import cv2

    a = np.asarray(img).astype(np.float32)
    h, w = a.shape
    nz = np.random.default_rng(rng.randrange(1 << 30))
    if tipo == "impresso" and rng.random() < 0.7:            # tinta que se espalha no papel poroso
        a = cv2.GaussianBlur(a, (0, 0), rng.uniform(0.5, 1.1))
        a = 255 * (a / 255) ** rng.uniform(0.55, 0.9)
    if rng.random() < 0.55:                                  # tinta que falha: pontinhos brancos dentro da letra
        falha = nz.random((h, w)) < rng.uniform(0.002, 0.015)
        falha = cv2.dilate(falha.astype(np.uint8), np.ones((2, 2), np.uint8)).astype(bool)
        a[falha & (a < 160)] = rng.uniform(170, 235)
    if rng.random() < 0.35:                                  # verso aparecendo (transparência do papel fino)
        verso = np.asarray(img.transpose(Image.FLIP_LEFT_RIGHT).resize((w, h))).astype(np.float32)
        verso = np.roll(verso, rng.randint(-6, 6), axis=0)
        a = np.minimum(a, 255 - (255 - verso) * rng.uniform(0.08, 0.3))
    fundo = rng.uniform(150, 238)                            # papel envelhecido
    manchas = cv2.GaussianBlur(nz.normal(0, 1, (h, w)).astype(np.float32), (0, 0), rng.uniform(4, 22)) * rng.uniform(8, 28)
    grao = nz.normal(0, rng.uniform(5, 16), (h, w)).astype(np.float32)
    a = np.minimum(a, fundo + manchas + grao)
    if rng.random() < 0.35:                                  # mancha de umidade / dobra (faixa escura suave)
        x0 = rng.randint(0, w)
        faixa = np.exp(-((np.arange(w) - x0) ** 2) / (2 * rng.uniform(4, 30) ** 2))[None, :]
        a = a - faixa * rng.uniform(15, 70)
    a = np.clip(a, 0, 255).astype(np.uint8)
    im = Image.fromarray(a)
    if rng.random() < 0.8:                                   # microfilme / foto de acervo: baixa resolução
        f = rng.uniform(0.5, 0.9)
        im = im.resize((max(8, int(w * f)), max(8, int(h * f))), Image.BILINEAR)
    if rng.random() < 0.6:
        b = io.BytesIO()
        im.save(b, "JPEG", quality=rng.randint(20, 75))
        im = Image.open(io.BytesIO(b.getvalue())).convert("L")
    if rng.random() < 0.5:                                   # além disso, defeitos gerais de escaneado
        im = T_estragar_orig(im, rng)
    return im


def legivel(im: Image.Image) -> bool:
    """Descarta imagens destruídas pelos defeitos: tudo preto, tudo branco, sem contraste ou pequena demais."""
    a = np.asarray(im)
    p5, p95 = np.percentile(a, [5, 95])
    return im.height >= 20 and a.mean() >= 110 and p95 - p5 >= 70


def estragar_seguro(img: Image.Image, rng: random.Random, tipo: str) -> Image.Image:
    for _ in range(4):
        im = estragar_antigo(img, rng, tipo) if tipo != "moderno" else T_estragar_orig(img, rng)
        if legivel(im):
            return im
    return img                                               # nada legível saiu dos sorteios: fica o desenho limpo


def gerar_um_antigo(args) -> str | None:
    i, texto, fonte, pasta, sujo, semente = args
    rng = random.Random(semente)
    tipo = TIPO.get(fonte, "moderno")
    try:
        tam = rng.randint(24, 44) if tipo != "maquina" else rng.randint(24, 38)
        img = desenhar_antigo(texto, fonte, tam, rng)
        if sujo:
            img = estragar_seguro(img, rng, tipo)
        base = pasta / f"l{i:06d}"
        img.save(base.with_suffix(".tif"))
        base.with_suffix(".gt.txt").write_text(texto, encoding="utf-8")
        w, h = img.size
        caixas = "".join(f"{c} 0 0 {w} {h} 0\n" for c in texto) + f"\t 0 0 {w} {h} 0\n"
        base.with_suffix(".box").write_text(caixas, encoding="utf-8")
        return str(base)
    except Exception:  # noqa: BLE001
        return None


T_desenhar_orig = T.desenhar
T_estragar_orig = T.estragar


# ---------------------------------------------------------------- principal
def main() -> None:
    t0 = time.time()
    rng = random.Random(T.CFG["semente"])
    T.TRAB.mkdir(parents=True, exist_ok=True)
    trab = T.TRAB

    # textos antigos
    livros = livros_gutenberg(rng)
    por_livro = {}
    for lv in livros:
        ls = linhas_do_livro(lv, trab / "livros", rng)
        if len(ls) >= 200:
            por_livro[lv["id"]] = ls
    T.log(f"livros usados: {len(por_livro)} de {len(livros)}")
    ids = sorted(por_livro)
    rng.shuffle(ids)
    n_te = max(2, len(ids) // 10)
    te_ids, tr_ids = set(ids[:n_te]), set(ids[n_te:])
    pool_tr = sorted({ln for i in tr_ids for ln in por_livro[i]})
    pool_te = sorted({ln for i in te_ids for ln in por_livro[i]} - set(pool_tr))

    # textos modernos (artigos CC BY) — só para o “não esquecer o limpo”
    fontes_z = [r for r in json.loads(T.FONTES.read_text(encoding="utf-8")) if r.get("idioma")]
    rng.shuffle(fontes_z)
    fontes_z = fontes_z[: int(os.environ.get("N_DOCS_MODERNO", 120))]
    pdfs = T.baixar_pdfs(fontes_z, trab / "pdfs")
    with ProcessPoolExecutor() as ex:
        por_doc = dict(zip([p.stem for p in pdfs], ex.map(T.linhas_do_pdf, pdfs)))
    docs = sorted(d for d, ls in por_doc.items() if len(ls) >= 20)
    rng.shuffle(docs)
    nte = max(1, len(docs) // 10)
    mod_te_docs, mod_tr_docs = set(docs[:nte]), set(docs[nte:])
    mod_tr = sorted({ln for d in mod_tr_docs for ln in por_doc[d]})
    mod_te = sorted({ln for d in mod_te_docs for ln in por_doc[d]} - set(mod_tr))
    T.log(f"linhas antigas: treino {len(pool_tr)} ({len(tr_ids)} livros), teste {len(pool_te)} ({len(te_ids)} livros); "
          f"modernas: treino {len(mod_tr)}, teste {len(mod_te)}")

    # fontes
    antigas = baixar_fontes(trab / "fontes")
    for arq, tipo, _ in antigas:
        TIPO[arq] = tipo
    modernas = T.achar_fontes()
    for arq, _ in modernas:
        TIPO.setdefault(arq, "moderno")
    T.log("fontes antigas:", sorted(Path(a).stem for a, _, _ in antigas), "| modernas:", len(modernas))
    imp = [(a, p) for a, t, p in antigas if t == "impresso"]
    maq = [(a, p) for a, t, p in antigas if t == "maquina"]
    if not imp or not maq:
        raise SystemExit("sem fontes antigas: confira a internet do caderno")

    def sorteio(pool, n, pasta, grupos, sujo_frac, base_i):
        """grupos: lista de (peso do grupo, [(arquivo, peso)])."""
        pasta.mkdir(parents=True, exist_ok=True)
        tarefas = []
        pesos_g = [g[0] for g in grupos]
        for k in range(n):
            g = rng.choices(grupos, pesos_g)[0][1]
            arq = rng.choices([x[0] for x in g], [x[1] for x in g])[0]
            tarefas.append((base_i + k, rng.choice(pool), arq, pasta, rng.random() < sujo_frac, rng.randrange(1 << 30)))
        with ProcessPoolExecutor() as ex:
            return [b for b in ex.map(gerar_um_antigo, tarefas, chunksize=64) if b]

    n_tr, n_te = T.CFG["linhas_treino"], T.CFG["linhas_teste"]
    # treino: 45% impresso antigo, 25% datilografia (do texto antigo) + 30% moderno (fontes modernas, texto moderno)
    tr_ant = sorteio(pool_tr, int(n_tr * 0.7), trab / "linhas_treino", [(0.64, imp), (0.36, maq)], 0.9, 0)
    tr_mod = sorteio(mod_tr, n_tr - int(n_tr * 0.7), trab / "linhas_treino", [(1.0, modernas)], 0.7, 5_000_000)
    tr = tr_ant + tr_mod
    te_imp = sorteio(pool_te, n_te // 2, trab / "teste_impresso", [(1.0, imp)], 1.0, 10_000_000)
    te_maq = sorteio(pool_te, n_te // 2, trab / "teste_maquina", [(1.0, maq)], 1.0, 20_000_000)
    te_msujo = sorteio(mod_te, n_te // 2, trab / "teste_moderno_sujo", [(1.0, modernas)], 1.0, 30_000_000)
    te_mlimpo = sorteio(mod_te, n_te // 4, trab / "teste_moderno_limpo", [(1.0, modernas)], 0.0, 40_000_000)
    T.log(f"imagens: treino {len(tr)}; teste: impresso {len(te_imp)}, máquina {len(te_maq)}, "
          f"moderno sujo {len(te_msujo)}, moderno limpo {len(te_mlimpo)} ({(time.time() - t0) / 60:.0f} min)")

    ev = te_imp[:200] + te_maq[:200] + te_msujo[:100]
    with ProcessPoolExecutor() as ex:
        lst_tr = [x for x in ex.map(T.para_lstmf, tr, chunksize=64) if x]
        lst_ev = [x for x in ex.map(T.para_lstmf, ev, chunksize=32) if x]
    rng.shuffle(lst_tr)
    (trab / "treino.txt").write_text("\n".join(lst_tr) + "\n")
    (trab / "aval.txt").write_text("\n".join(lst_ev) + "\n")
    T.log(f"lstmf: treino {len(lst_tr)}, avaliação {len(lst_ev)} ({(time.time() - t0) / 60:.0f} min)")

    base = trab / "base"
    base.mkdir(exist_ok=True)
    td = base / "por.traineddata"
    if not td.is_file():
        td.write_bytes(urllib.request.urlopen(T.TESSDATA_BEST, timeout=300).read())
    subprocess.run(["combine_tessdata", "-e", str(td), str(base / "por.lstm")], check=True, capture_output=True)
    saida = trab / "modelo"
    saida.mkdir(exist_ok=True)
    resta_h = T.CFG["horas_max"] - (time.time() - t0) / 3600 - 0.6
    cmd = ["lstmtraining", "--model_output", str(saida / "por_tip"), "--continue_from", str(base / "por.lstm"),
           "--traineddata", str(td), "--train_listfile", str(trab / "treino.txt"),
           "--eval_listfile", str(trab / "aval.txt"), "--max_iterations", str(T.CFG["max_iter"]),
           "--learning_rate", str(T.CFG["taxa"]), "--target_error_rate", "0.5"]
    T.log("treino:", " ".join(cmd[1:3]), f"(até {resta_h:.1f} h)")
    proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    limite = time.time() + resta_h * 3600
    for linha in proc.stdout:
        if "At iteration" in linha or "New best" in linha or "Finished" in linha:
            T.log(linha.strip()[:200])
        if time.time() > limite:
            proc.terminate()
            T.log("tempo esgotado: para e usa o melhor ponto salvo")
            break
    proc.wait()
    ckpt = sorted(saida.glob("por_tip_*.checkpoint"), key=lambda p: float(re.findall(r"_([\d.]+)_", p.name)[0])
                  if re.findall(r"_([\d.]+)_", p.name) else 99)
    melhor = ckpt[0] if ckpt else saida / "por_tip_checkpoint"
    T.log("melhor ponto:", melhor.name)
    final = trab / "por_tipografia.traineddata"
    subprocess.run(["lstmtraining", "--stop_training", "--continue_from", str(melhor), "--traineddata", str(td),
                    "--model_output", str(final)], check=True, capture_output=True)
    final_int = trab / "por_tipografia_int.traineddata"
    subprocess.run(["lstmtraining", "--stop_training", "--convert_to_int", "--continue_from", str(melhor),
                    "--traineddata", str(td), "--model_output", str(final_int)], check=True, capture_output=True)

    mdir = trab / "medir"
    mdir.mkdir(exist_ok=True)
    for nome, arq in (("por", td), ("por_tipografia", final), ("por_tipografia_int", final_int)):
        (mdir / f"{nome}.traineddata").write_bytes(Path(arq).read_bytes())
    rel = {"cfg": T.CFG, "cfgx": CFGX, "livros_treino": len(tr_ids), "livros_teste": len(te_ids),
           "linhas_treino": len(lst_tr), "cer": {}}
    for conj, bases in (("impresso_antigo", te_imp), ("datilografia", te_maq), ("moderno_sujo", te_msujo),
                        ("moderno_limpo", te_mlimpo)):
        for nome in ("por", "por_tipografia", "por_tipografia_int"):
            with ProcessPoolExecutor() as ex:
                pares = list(ex.map(T.ler, [(b, str(mdir), nome) for b in bases], chunksize=32))
            rel["cer"][f"{conj}/{nome}"] = T.cer(pares)
            T.log(f"CER {conj:16s} {nome:20s} {rel['cer'][f'{conj}/{nome}']}%")
    rel["minutos"] = round((time.time() - t0) / 60)
    rel["livros"] = [{k: v for k, v in lv.items()} for lv in livros if lv["id"] in por_livro]
    rel["artigos_modernos"] = [{"id": r["id"], "doi": r.get("doi"), "titulo": r["titulo"], "autores": r["autores"],
                                "licenca": r["licenca"]} for r in fontes_z if r["id"] and str(r["id"]) in por_doc]
    rel["fontes"] = {Path(a).name: FONTES_ANTIGAS[Path(a).name][0] for a, _, _ in antigas}
    rel["registro"] = T.LOG
    (trab / "relatorio.json").write_text(json.dumps(rel, ensure_ascii=False, indent=1), encoding="utf-8")
    import zipfile

    z = trab / "markinho_tesseract_tipografia_antiga.zip"
    with zipfile.ZipFile(z, "w", zipfile.ZIP_DEFLATED) as zf:
        for f in (final, final_int, trab / "relatorio.json"):
            zf.write(f, f.name)
    T.log(f"pronto: {z} ({z.stat().st_size / 1e6:.1f} MB) — {rel['minutos']} min")


if __name__ == "__main__":
    sys.exit(main())
