# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 dontstopbelieve — Markinho
"""Manuscrito antigo em português (letra de mão dos séculos XVI–XIX). Pacote extra “Manuscrito”.

Modelo próprio do Markinho: rede CRNN (convoluções + 2 LSTM bidirecionais + CTC, 5,6 milhões de números) treinada
no caderno ``treino/markinho_htr_por.ipynb`` com o conjunto TraPrInq (Zenodo 13986218, CC BY 4.0 — Baudry, Pedro,
de Campos, Soares Fatela, Garcia; processos da Inquisição portuguesa, Arquivo Nacional da Torre do Tombo). Na
montagem do pacote os pesos saem do ONNX do caderno (``pesos.npz``); aqui a rede roda **só com NumPy** — nada de
ONNX Runtime, nada que acesse a rede.

O leitor lê uma linha por vez; as linhas da página são achadas sem IA (``find_lines``): tinta mais escura que o papel
em volta (a tinta vazada do verso fica de fora), blocos de texto lado a lado (página dupla, coluna), faixas
horizontais por tiras verticais que acompanham a inclinação de cada linha. Cada linha sai “endireitada” e com 64 px
de altura, como no treino. Linhas em que o próprio leitor fica inseguro (manchas, verso) são descartadas.

Medido (11/12/2026, páginas de teste que o modelo nunca viu): erro por letra 9,8% nas linhas recortadas à mão;
página inteira, com as linhas achadas aqui, 19,5% em 210 páginas (página típica 11,6%; Tesseract: 76–84%). A transcrição é conservadora: devolve a grafia do
documento (“naõ”, “Juramto”), não a moderna. Só é usado quando a pessoa escolhe “Manuscrito” no motor de OCR.
"""
from __future__ import annotations

import json
import threading
from pathlib import Path

MODEL_DIRNAME = "manuscrito/htr-por"
PACK_FILES = ("pesos.npz", "htr_por.json", "AVISO.txt")
HEIGHT = 64
POOLS = ((2, 2), (2, 2), (2, 1), (2, 1), (2, 1))   # redução de cada bloco de convolução (altura, largura)
MIN_CONF = 0.7          # linha com confiança média menor que isso é mancha ou tinta do verso: fica de fora
UP, DOWN = 0.75, 0.75   # quanto da distância entre linhas pegar acima e abaixo do centro da linha
MIN_BLOCK = 0.3         # bloco de texto com menos de 30% da tinta do maior não conta (manchas, régua da foto)


def model_dir() -> Path:
    from .packs import models_root

    return models_root() / MODEL_DIRNAME


def available() -> bool:
    d = model_dir()
    return all((d / f).is_file() for f in ("pesos.npz", "htr_por.json"))


# --------------------------------------------------------------------------- a rede (NumPy)
def _conv3(x, w, b):
    """Convolução 3×3 com borda 1: x (C, A, L), w (S, C, 3, 3) → (S, A, L)."""
    import numpy as np

    c, h, wd = x.shape
    p = np.pad(x, ((0, 0), (1, 1), (1, 1)))
    cols = np.lib.stride_tricks.sliding_window_view(p, (3, 3), axis=(1, 2))
    cols = cols.transpose(1, 2, 0, 3, 4).reshape(h * wd, c * 9)
    return (cols @ w.reshape(w.shape[0], -1).T + b).T.reshape(-1, h, wd)


def _pool(x, ph: int, pw: int):
    c, h, w = x.shape
    x = x[:, :h // ph * ph, :w // pw * pw]
    return x.reshape(c, h // ph, ph, w // pw, pw).max(axis=(2, 4))


def _lstm(x, w, r, b, reverse: bool):
    """Uma direção da LSTM no formato do ONNX (portas na ordem entrada, saída, esquecimento, célula)."""
    import numpy as np

    n = r.shape[1]
    xs = x @ w.T + b[:4 * n] + b[4 * n:]
    h = np.zeros(n, np.float32)
    c = np.zeros(n, np.float32)
    out = np.zeros((x.shape[0], n), np.float32)
    for t in (range(x.shape[0] - 1, -1, -1) if reverse else range(x.shape[0])):
        g = xs[t] + r @ h
        i, o, f = (0.5 + 0.5 * np.tanh(0.5 * g[k * n:(k + 1) * n]) for k in range(3))   # sigmoide sem estouro
        c = f * c + i * np.tanh(g[3 * n:])
        h = o * np.tanh(c)
        out[t] = h
    return out


class Reader:
    """Lê uma linha (imagem cinza, 64 px de altura, 1 = tinta) → (texto, confiança média de 0 a 1)."""

    def __init__(self, folder: Path):
        import numpy as np

        with np.load(folder / "pesos.npz") as z:
            self.w = {k: z[k].astype(np.float32) for k in z.files}
        meta = json.loads((folder / "htr_por.json").read_text(encoding="utf-8"))
        self.chars = list(meta["alfabeto"])
        if int(meta.get("altura", HEIGHT)) != HEIGHT or int(meta.get("branco", 0)) != 0:
            raise ValueError("modelo de manuscrito em formato desconhecido")

    def logits(self, img):
        import numpy as np

        x = img[None].astype(np.float32)
        w = self.w
        for i, (ph, pw) in enumerate(POOLS):
            x = _pool(np.maximum(_conv3(x, w[f"c{i}w"], w[f"c{i}b"]), 0), ph, pw)
        c, h, wd = x.shape
        f = x.transpose(2, 0, 1).reshape(wd, c * h)
        for i in range(2):
            W, R, B = w[f"l{i}W"], w[f"l{i}R"], w[f"l{i}B"]
            f = np.concatenate([_lstm(f, W[0], R[0], B[0], False), _lstm(f, W[1], R[1], B[1], True)], 1)
        return f @ w["fcW"] + w["fcb"]

    def read(self, img) -> tuple[str, float]:
        import numpy as np

        if img.shape[1] < 8:
            return "", 0.0
        img = np.pad(img, ((0, 0), (0, (-img.shape[1]) % 8)))
        lg = self.logits(img)
        e = np.exp(lg - lg.max(-1, keepdims=True))
        pr = e / e.sum(-1, keepdims=True)
        out, confs, prev = [], [], 0
        for t, k in enumerate(pr.argmax(-1)):        # CTC: junta repetidos, tira o “vazio” (0)
            if k != prev and k != 0:
                out.append(self.chars[k - 1])
                confs.append(float(pr[t, k]))
            prev = k
        return "".join(out), (sum(confs) / len(confs) if confs else 0.0)


_LOCK = threading.Lock()
_READER: Reader | None = None


def reader() -> Reader:
    global _READER
    with _LOCK:
        if _READER is None:
            _READER = Reader(model_dir())
        return _READER


# --------------------------------------------------------------------------- achar as linhas (sem IA)
def _smooth(v, s: float):
    import numpy as np

    k = np.exp(-0.5 * (np.arange(-3 * s, 3 * s + 1) / s) ** 2)
    return np.convolve(v, k / k.sum(), "same")


def ink_mask(gray):
    """Tinta = bem mais escura que o papel em volta (limiar de Otsu sobre a diferença); tira bordas e sujeira."""
    import cv2
    import numpy as np

    h, w = gray.shape
    k = max(15, (min(h, w) // 30) | 1)
    bg = cv2.GaussianBlur(cv2.morphologyEx(gray, cv2.MORPH_CLOSE, np.ones((k // 3, k // 3), np.uint8)), (k, k), 0)
    diff = cv2.subtract(bg, gray)
    t, _ = cv2.threshold(diff, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
    ink = (diff > max(t, 12)).astype(np.uint8)
    n, lab, st, _ = cv2.connectedComponentsWithStats(ink, 8)
    bad = (st[:, cv2.CC_STAT_HEIGHT] > 0.15 * h) | (st[:, cv2.CC_STAT_WIDTH] > 0.5 * w) | (st[:, cv2.CC_STAT_AREA] < 12)
    bad[0] = True
    return np.where(bad[lab], 0, ink).astype(np.uint8)


def _period(profile, lo: int, hi: int) -> int:
    import numpy as np

    p = profile - profile.mean()
    ac = np.correlate(p, p, "full")[len(p) - 1:]
    hi = min(hi, len(ac) - 1)
    return lo + int(np.argmax(ac[lo:hi])) if hi > lo else max(lo, 20)


def _peaks(v, min_dist: int) -> list[int]:
    top = v.max() if len(v) else 0
    idx = [i for i in range(1, len(v) - 1) if v[i] >= v[i - 1] and v[i] > v[i + 1] and v[i] > 0.15 * top]
    idx.sort(key=lambda i: -v[i])
    keep: list[int] = []
    for i in idx:
        if all(abs(i - j) >= min_dist for j in keep):
            keep.append(i)
    return sorted(keep)


def _band(a, yy, x0: int, x1: int, up: int, down: int, fill: int):
    """Faixa que segue a linha: em cada coluna x, de c(x)−up até c(x)+down (fora da imagem = ``fill``)."""
    import numpy as np

    h = a.shape[0]
    xs = np.arange(x0, x1 + 1)
    rows = np.round(yy[xs]).astype(int)[None, :] + np.arange(-up, down)[:, None]
    inside = (rows >= 0) & (rows < h)
    return np.where(inside, a[np.clip(rows, 0, h - 1), xs[None, :]], fill).astype(a.dtype)


def _block_lines(ink, x0: int, x1: int) -> list[tuple]:
    import cv2
    import numpy as np

    w = ink.shape[1]
    _n, _l, st, _c = cv2.connectedComponentsWithStats(np.ascontiguousarray(ink[:, x0:x1 + 1]), 8)
    hs = st[1:, cv2.CC_STAT_HEIGHT]
    hs = hs[hs >= 4]
    xh = float(np.median(hs)) if len(hs) else 12.0          # altura típica das letras
    per = _period(_smooth(ink[:, x0:x1].sum(1).astype(float), max(2, int(xh / 3))), int(1.8 * xh), int(8 * xh))
    nstrip = max(1, int((x1 - x0) / (6 * per)))
    edges = np.linspace(x0, x1, nstrip + 1).astype(int)
    strip_peaks = [np.array(_peaks(_smooth(ink[:, a:b].sum(1).astype(float), max(2, per // 6)), int(0.6 * per)))
                   for a, b in zip(edges[:-1], edges[1:])]
    mid = nstrip // 2
    curves = []
    for y in strip_peaks[mid]:            # cada linha: parte da tira do meio e segue para os lados
        ys = {mid: int(y)}
        for steps in (range(mid + 1, nstrip), range(mid - 1, -1, -1)):
            cur = int(y)
            for j in steps:
                pk = strip_peaks[j]
                if len(pk) and np.min(np.abs(pk - cur)) < 0.4 * per:
                    cur = int(pk[np.argmin(np.abs(pk - cur))])
                ys[j] = cur
        order = sorted(ys)
        curves.append(np.interp(np.arange(w), [(edges[j] + edges[j + 1]) / 2 for j in order], [ys[j] for j in order]))
    q = max(1, int(0.25 * per))
    dens = [_band(ink, yy, x0, x1, q, q, 0).sum() for yy in curves]
    floor = 0.25 * float(np.median(dens)) if dens else 0
    up, down = int(UP * per), int(DOWN * per)
    out = []
    for yy, d in zip(curves, dens):
        if d < floor:
            continue
        cols = x0 + np.flatnonzero(_band(ink, yy, x0, x1, up, down, 0).sum(0) > 0)
        if len(cols) >= per:
            out.append((int(cols[0]), int(cols[-1]), yy, up, down))
    return out


def find_lines(gray) -> list[tuple]:
    """Linhas da página (cinza, uint8), na ordem de leitura: blocos da esquerda para a direita, linhas de cima
    para baixo. Cada uma: (x0, x1, centro_y_por_coluna, acima, abaixo)."""
    import numpy as np

    ink = ink_mask(gray)
    w = ink.shape[1]
    colsum = _smooth(ink.sum(0).astype(float), 15)
    xs = np.flatnonzero(colsum > 0.2 * colsum.max()) if colsum.max() > 0 else np.array([], int)
    if not len(xs):
        return []
    runs, start = [], int(xs[0])
    for a, b in zip(xs[:-1], xs[1:]):
        if b - a > w * 0.03:
            runs.append((start, int(a)))
            start = int(b)
    runs.append((start, int(xs[-1])))
    mass = [int(ink[:, a:b + 1].sum()) for a, b in runs]
    out: list[tuple] = []
    for (a, b), m in zip(runs, mass):
        if m >= MIN_BLOCK * max(mass) and b - a > 0.08 * w:
            out += _block_lines(ink, a, b)
    return out


# --------------------------------------------------------------------------- achar as linhas com o modelo (2ª rodada)
LINE_MODEL = "linhas.npz"   # U-Net pequena (caderno markinho_htr_por_v2): pinta o meio de cada linha
LINE_THRESH = 0.5           # chance mínima para o ponto ser “meio de linha”
LINE_SPAN = 1.0             # recorte = altura estimada da linha × isto, centrado no meio dela (+ 4 px, como no treino)


def _conv(x, w, b):
    """Convolução k×k (k ímpar) com borda: soma de k² multiplicações deslocadas — pouca memória em páginas grandes."""
    import numpy as np

    c, h, wd = x.shape
    k = w.shape[-1]
    p = k // 2
    xp = np.pad(x, ((0, 0), (p, p), (p, p))) if p else x
    out = np.empty((w.shape[0], h * wd), np.float32)
    out[:] = b[:, None]
    for dy in range(k):
        for dx in range(k):
            out += w[:, :, dy, dx] @ np.ascontiguousarray(xp[:, dy:dy + h, dx:dx + wd]).reshape(c, -1)
    return out.reshape(-1, h, wd)


class LineModel:
    """Achador de linhas: página (lado maior reduzido, 1 = tinta) → chance de cada ponto ser o meio de uma linha."""

    def __init__(self, folder: Path):
        import numpy as np

        with np.load(folder / LINE_MODEL) as z:
            self.w = {k: z[k].astype(np.float32) for k in z.files}
        meta = json.loads((folder / "htr_por.json").read_text(encoding="utf-8")).get("linhas") or {}
        self.long_side = int(meta.get("lado_maior", 1280))
        self.core = float(meta.get("faixa", 0.4))

    def prob(self, a):
        import numpy as np

        w, skips, x = self.w, [], a[None].astype(np.float32)
        for i in range(4):
            if i:
                c, h, wd = x.shape
                x = x.reshape(c, h // 2, 2, wd // 2, 2).max(axis=(2, 4))
            for j in range(2):
                x = np.maximum(_conv(x, w[f"e{i}{j}w"], w[f"e{i}{j}b"]), 0)
            skips.append(x)
        for i in (2, 1, 0):
            x = np.concatenate([x.repeat(2, 1).repeat(2, 2), skips[i]], 0)
            for j in range(2):
                x = np.maximum(_conv(x, w[f"d{i}{j}w"], w[f"d{i}{j}b"]), 0)
        z = _conv(x, w["ow"], w["ob"])[0]
        return 0.5 + 0.5 * np.tanh(0.5 * z)


_LINE_MODEL: LineModel | None = None


def line_model() -> LineModel | None:
    global _LINE_MODEL
    with _LOCK:
        if _LINE_MODEL is None and (model_dir() / LINE_MODEL).is_file():
            _LINE_MODEL = LineModel(model_dir())
        return _LINE_MODEL


def _reading_order(lines: list[tuple]) -> list[tuple]:
    """Colunas (linhas que se sobrepõem na horizontal) da esquerda para a direita; em cada uma, de cima para baixo."""
    n = len(lines)
    parent = list(range(n))

    def root(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i

    for i in range(n):
        for j in range(i + 1, n):
            a, b = lines[i], lines[j]
            ov = min(a[1], b[1]) - max(a[0], b[0])
            if ov > 0.3 * min(a[1] - a[0], b[1] - b[0]):
                parent[root(i)] = root(j)
    cols: dict[int, list[tuple]] = {}
    for i, ln in enumerate(lines):
        cols.setdefault(root(i), []).append(ln)

    def mid_y(ln):
        return float(ln[2][(ln[0] + ln[1]) // 2])

    out = []
    for col in sorted(cols.values(), key=lambda c: min(ln[0] for ln in c)):
        out += sorted(col, key=mid_y)
    return out


def find_lines_model(gray, model: LineModel) -> list[tuple]:
    """Linhas pelo modelo: cada mancha pintada é o meio de uma linha; a grossura dela dá a altura da linha."""
    import cv2
    import numpy as np

    h, w = gray.shape
    k = model.long_side / max(h, w)
    small = cv2.resize(gray, (max(8, round(w * k)), max(8, round(h * k))), interpolation=cv2.INTER_AREA)
    sh, sw = small.shape
    a = 1 - np.pad(small, ((0, (-sh) % 8), (0, (-sw) % 8)), constant_values=255).astype(np.float32) / 255
    mask = (model.prob(a)[:sh, :sw] > LINE_THRESH).astype(np.uint8)
    n, lab, st, _ = cv2.connectedComponentsWithStats(mask, 8)
    found = []
    for i in range(1, n):
        if st[i, cv2.CC_STAT_WIDTH] < 6 or st[i, cv2.CC_STAT_AREA] < 12:
            continue
        x0, y0 = st[i, cv2.CC_STAT_LEFT], st[i, cv2.CC_STAT_TOP]
        sub = lab[y0:y0 + st[i, cv2.CC_STAT_HEIGHT], x0:x0 + st[i, cv2.CC_STAT_WIDTH]] == i
        cnt = sub.sum(0)
        cols = np.flatnonzero(cnt)
        centers = (np.arange(sub.shape[0])[:, None] * sub).sum(0)[cols] / cnt[cols] + y0
        thick = float(np.median(cnt[cols]))
        xs = (cols + x0 + 0.5) / k
        found.append((xs, centers / k + 0.5 / k, thick / k))
    found.sort(key=lambda f: f[0][0])
    merged: list[list] = []                    # pedaços da mesma linha partida (lado a lado, mesma altura)
    for xs, ys, t in found:
        hl = t / model.core
        for m in merged:
            gap = xs[0] - m[0][-1]
            if -0.2 * hl < gap < 2 * hl and abs(ys[0] - m[1][-1]) < 0.4 * hl:
                m[0] = np.concatenate([m[0], xs])
                m[1] = np.concatenate([m[1], ys])
                m[2] = max(m[2], t)
                break
        else:
            merged.append([xs, ys, t])
    out = []
    for xs, ys, t in merged:
        hl = t / model.core
        half = int(round(LINE_SPAN * hl / 2)) + 4
        yy = np.interp(np.arange(w), xs, ys)
        x0, x1 = int(max(0, xs[0] - 0.15 * hl)), int(min(w - 1, xs[-1] + 0.15 * hl))
        if x1 - x0 >= hl:
            out.append((x0, x1, yy, half, half))
    return _reading_order(out)


def line_image(gray, line, pad: int = 4):
    """Recorte endireitado da linha, já no formato do leitor (64 px de altura, 1 = tinta)."""
    import numpy as np
    from PIL import Image

    x0, x1, yy, up, down = line
    w = gray.shape[1]
    band = _band(gray, yy, max(0, x0 - pad), min(w - 1, x1 + pad), up, down, 255)
    im = Image.fromarray(band)
    nw = max(8, round(im.width * HEIGHT / max(1, im.height)))
    return 1 - np.asarray(im.resize((nw, HEIGHT), Image.LANCZOS), dtype=np.float32) / 255


def page_lines(img) -> list[dict]:
    """Imagem PIL → linhas lidas, no formato de ``ocr.ocr_lines`` (text, x0, x1, top, bottom, height, conf, chars)."""
    import numpy as np

    gray = np.asarray(img.convert("L"))
    rd = reader()
    lm = line_model()
    out = []
    for ln in (find_lines_model(gray, lm) if lm is not None else find_lines(gray)):
        text, conf = rd.read(line_image(gray, ln))
        text = " ".join(text.split())
        if not text or conf < MIN_CONF:
            continue
        x0, x1, yy, up, down = ln
        top, bottom = int(yy[x0:x1 + 1].min()) - up, int(yy[x0:x1 + 1].max()) + down
        out.append({"text": text, "x0": x0, "x1": x1, "top": max(0, top), "bottom": min(gray.shape[0], bottom),
                    "height": up + down, "conf": conf * 100, "chars": len(text)})
    return out


# --------------------------------------------------------------------------- montagem do pacote (só no build)
NOTICE = """Pacote extra “Manuscrito” do Markinho — leitor de manuscrito antigo em português.

Modelo treinado pelo projeto Markinho (caderno treino/markinho_htr_por.ipynb) com o conjunto de dados:
  Baudry, Pedro, de Campos, Soares Fatela, Garcia — “Portuguese Handwriting 16th–19th c.” (TraPrInq),
  Zenodo, registro 13986218, licença Creative Commons Atribuição 4.0 (CC BY 4.0),
  https://zenodo.org/records/13986218 — imagens do Arquivo Nacional da Torre do Tombo.
Mudanças: as linhas foram recortadas e reduzidas a 64 px de altura e os sinais de abreviatura foram trocados pela
letra-base para o treino. Os pesos não contêm as imagens do conjunto.
"""


SOURCE_DIR = "packaging/modelos/manuscrito"      # no repositório: pesos já convertidos (modelo próprio)
SOURCE_SHA256 = {
    "pesos.npz": "52f7e4f4554b0bcbf1b31c15c82ad3f18019666f5d48187203875535b5108f8a",
    "htr_por.json": "d695c4eb1a06bd3d279e7eb0c701bb7b38f6b88c58de320fef31e6dd084b8d74",
}


def convert(onnx_path: Path, meta_path: Path, out_dir: Path) -> None:
    """ONNX do caderno (Kaggle/Colab) → pesos.npz + htr_por.json + AVISO.txt em ``SOURCE_DIR``. Só para quem
    treina um modelo novo (precisa do pacote ``onnx``); depois, atualize ``SOURCE_SHA256``."""
    import numpy as np
    import onnx
    from onnx import numpy_helper

    m = onnx.load(str(onnx_path))
    init = {t.name: numpy_helper.to_array(t) for t in m.graph.initializer}
    ops = {n.op_type for n in m.graph.node}
    allowed = {"Conv", "Relu", "MaxPool", "Shape", "Gather", "Transpose", "Mul", "Unsqueeze", "Concat", "Reshape",
               "Slice", "ConstantOfShape", "LSTM", "MatMul", "Add", "Constant"}
    if not ops <= allowed:
        raise ValueError(f"operações inesperadas no modelo: {sorted(ops - allowed)}")
    w = {}
    for i, n in enumerate(x for x in m.graph.node if x.op_type == "Conv"):
        w[f"c{i}w"], w[f"c{i}b"] = init[n.input[1]], init[n.input[2]]
    for i, n in enumerate(x for x in m.graph.node if x.op_type == "LSTM"):
        w[f"l{i}W"], w[f"l{i}R"], w[f"l{i}B"] = init[n.input[1]], init[n.input[2]], init[n.input[3]]
    mm = next(x for x in m.graph.node if x.op_type == "MatMul")
    add = next(x for x in m.graph.node if x.op_type == "Add")
    w["fcW"] = init[mm.input[1]]
    w["fcb"] = init[next(i for i in add.input if i in init)]
    if len([k for k in w if k.startswith("c") and k.endswith("w")]) != len(POOLS) or "l1W" not in w:
        raise ValueError("modelo de manuscrito com formato diferente do caderno")
    out_dir.mkdir(parents=True, exist_ok=True)
    # meia precisão: metade do tamanho; texto igual ao do modelo original em 298 de 300 linhas de teste
    np.savez_compressed(out_dir / "pesos.npz", **{k: v.astype(np.float16) for k, v in w.items()})
    meta = json.loads(Path(meta_path).read_text(encoding="utf-8"))
    (out_dir / "htr_por.json").write_text(json.dumps(meta, ensure_ascii=False, indent=1), encoding="utf-8")
    (out_dir / "AVISO.txt").write_text(NOTICE, encoding="utf-8")
