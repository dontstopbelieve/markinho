# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 dontstopbelieve — Markinho
"""Estrutura de tabela por um modelo pequeno (SLANet-plus, PaddlePaddle, Apache-2.0; ~7,8 MB em ONNX).

Só a área da tabela é desenhada e lida (nunca a página toda). O modelo diz as linhas, as colunas, as células
mescladas e onde fica cada célula; o texto de cada célula vem do próprio PDF (sem OCR).

**Sem ONNX Runtime** (ele manda telemetria para a Microsoft): na montagem do instalador, o modelo é dividido em
duas partes. A que “olha” a imagem (``encoder.onnx``) roda no OpenCV; a que escreve a tabela marca por marca
(atenção + célula GRU, ``decoder.npz``, só os pesos) é feita aqui em NumPy, ``_decode``. Conferido: mesmas
marcas e mesmas posições que o modelo original.

Implementação própria a partir da descrição do modelo (``inference.yml``: entrada 488×488, média/desvio do
ImageNet, dicionário de marcas HTML) e do artigo do SLANet; nenhum código de terceiros copiado.
"""
from __future__ import annotations

import threading
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

SIZE = 488
MEAN = (0.485, 0.456, 0.406)
STD = (0.229, 0.224, 0.225)
MODEL_DIRNAME = "slanet_plus"
# modelo oficial da PaddlePaddle no Hugging Face, numa versão fixa e conferido byte a byte (SHA-256)
MODEL_URL = "https://huggingface.co/PaddlePaddle/SLANet_plus_onnx/resolve/7dbe640e127602bf506815e822c09758de73c482/"
MODEL_FILES = {"inference.onnx": "7790c0c13ce064782c9d22ebeb16b4da8216f83d3ba576da962c106ef58386da",
               "inference.yml": "8a6372d3269a6f112fe13a2da7952a84da6e112c10a3146cbb43de5bd01d19fa"}
ENCODER, DECODER, VOCAB = "encoder.onnx", "decoder.npz", "inference.yml"
_FEATURES = "p2o.pd_op.transpose.0.0"          # saída da parte que olha a imagem (posições × 96)
_WEIGHTS = ("linear_0.w_0", "linear_1.w_0", "linear_1.b_0", "linear_2.w_0", "Transpose.3", "gru_cell_0.b_0",
            "Transpose.5", "gru_cell_0.b_1", "linear_3.w_0", "linear_3.b_0", "linear_4.w_0", "linear_4.b_0",
            "linear_5.w_0", "linear_5.b_0", "linear_6.w_0", "linear_6.b_0")
MAX_STEPS = 501
_LOCK = threading.Lock()
_SESSION: Any = None


@dataclass
class Cell:
    row: int
    col: int
    rowspan: int = 1
    colspan: int = 1
    box: tuple[float, float, float, float] = (0, 0, 0, 0)     # x0, y0, x1, y1 na imagem recortada
    text: str = ""


@dataclass
class Structure:
    cells: list[Cell] = field(default_factory=list)
    n_rows: int = 0
    n_cols: int = 0
    header_rows: int = 0


def model_dir() -> Path | None:
    """Pasta do modelo: MARKINHO_SLANET, a que vem com o programa (como o PP-OCR) ou a dos modelos do usuário."""
    import os

    from .models import models_dir
    from .ocr import _bundle_dirs

    env = os.environ.get("MARKINHO_SLANET")
    cands = ([Path(env)] if env else []) + [d / MODEL_DIRNAME for d in _bundle_dirs()] + [models_dir() / MODEL_DIRNAME]
    for d in cands:
        if all((d / f).is_file() for f in (ENCODER, DECODER, VOCAB)):
            return d
    return None


def available() -> bool:
    """Modelo instalado e um OpenCV que roda o codificador (versão 5 ou mais nova)."""
    try:
        import cv2
    except ImportError:
        return False
    if int(cv2.__version__.split(".")[0]) < 5:
        return False
    return model_dir() is not None


def download(target: Path) -> Path:
    """Baixa o modelo (só na montagem dos instaladores) e confere cada arquivo; arquivo diferente é apagado."""
    import hashlib
    import os
    import urllib.request

    target.mkdir(parents=True, exist_ok=True)
    for name, sha in MODEL_FILES.items():
        dest = target / name
        if dest.is_file() and hashlib.sha256(dest.read_bytes()).hexdigest() == sha:
            continue
        part = target / (name + ".part")
        urllib.request.urlretrieve(MODEL_URL + name, part)
        if hashlib.sha256(part.read_bytes()).hexdigest() != sha:
            part.unlink()
            raise RuntimeError(f"SLANet-plus: {name} não confere (SHA-256)")
        os.replace(part, dest)
    split(target)
    return target


def split(target: Path) -> None:
    """Divide o modelo baixado em codificador (OpenCV) e pesos do decodificador (NumPy). Só na montagem dos
    instaladores: usa o pacote ``onnx`` (Apache-2.0), que não vai junto com o programa."""
    import numpy as np
    import onnx
    from onnx import numpy_helper, utils

    src = target / "inference.onnx"
    utils.extract_model(str(src), str(target / ENCODER), ["x"], [_FEATURES])
    model = onnx.load(str(src))
    loop = next(n for n in model.graph.node if n.op_type == "Loop")
    body = next(a.g for a in loop.attribute if a.name == "body")
    found = {i.name: numpy_helper.to_array(i) for i in list(body.initializer) + list(model.graph.initializer)}
    np.savez(target / DECODER, **{k.replace(".", "_"): found[k].astype("float32") for k in _WEIGHTS})


def _vocab(d: Path) -> list[str]:
    import yaml

    chars = list(yaml.safe_load((d / "inference.yml").read_text(encoding="utf-8"))["PostProcess"]["character_dict"])
    if "<td></td>" not in chars:       # merge_no_span_structure: célula simples numa marca só
        chars.append("<td></td>")
    if "<td>" in chars:
        chars.remove("<td>")
    return ["sos", *chars, "eos"]


def _session():
    """Codificador no OpenCV + pesos do decodificador + vocabulário (carregados uma vez)."""
    global _SESSION
    if _SESSION is None:
        import cv2
        import numpy as np

        d = model_dir()
        if d is None:
            raise RuntimeError("SLANet-plus não instalado")
        with np.load(d / DECODER) as z:
            weights = {k: z[k] for k in z.files}
        _SESSION = (cv2.dnn.readNetFromONNX(str(d / ENCODER)), weights, _vocab(d))
    return _SESSION


def _decode(feats, w: dict, eos: int):
    """Escreve a tabela marca por marca (atenção sobre a imagem + célula GRU), como o modelo original.
    Devolve, para cada passo, as chances de cada marca e a posição (8 números, de 0 a 1)."""
    import numpy as np

    def sig(v):
        return 1.0 / (1.0 + np.exp(-v))

    n_tok = w["linear_4_w_0"].shape[1]
    proj = feats @ w["linear_0_w_0"]
    h = np.zeros((1, w["linear_1_w_0"].shape[0]), "float32")
    prev, logits, locs = 0, [], []
    for _ in range(MAX_STEPS):
        e = np.tanh(proj + (h @ w["linear_1_w_0"] + w["linear_1_b_0"])[:, None, :])
        score = (e @ w["linear_2_w_0"])[..., 0]
        att = np.exp(score - score.max(1, keepdims=True))
        att /= att.sum(1, keepdims=True)
        ctx = (att[:, :, None] * feats).sum(1)
        onehot = np.zeros((1, n_tok), "float32")
        onehot[0, prev] = 1.0
        xr, xz, xc = np.split(np.concatenate([ctx, onehot], 1) @ w["Transpose_3"] + w["gru_cell_0_b_0"], 3, 1)
        hr, hz, hc = np.split(h @ w["Transpose_5"] + w["gru_cell_0_b_1"], 3, 1)
        r, z = sig(xr + hr), sig(xz + hz)
        c = np.tanh(xc + r * hc)
        h = (h - c) * z + c
        logit = (h @ w["linear_3_w_0"] + w["linear_3_b_0"]) @ w["linear_4_w_0"] + w["linear_4_b_0"]
        locs.append(sig((h @ w["linear_5_w_0"] + w["linear_5_b_0"]) @ w["linear_6_w_0"] + w["linear_6_b_0"])[0])
        logits.append(logit[0])
        prev = int(logit.argmax())
        if prev == eos:
            break
    return np.array(logits), np.array(locs)


def _prepare(img):
    """Imagem PIL → tensor 1×3×488×488 (lado maior em 488, resto preenchido com zero) e a escala usada."""
    import numpy as np

    rgb = img.convert("RGB")
    w, h = rgb.size
    ratio = SIZE / max(w, h)
    nw, nh = max(1, int(round(w * ratio))), max(1, int(round(h * ratio)))
    arr = np.asarray(rgb.resize((nw, nh)), dtype="float32")[:, :, ::-1] / 255.0     # o modelo espera BGR
    arr = (arr - np.array(MEAN, dtype="float32")) / np.array(STD, dtype="float32")
    pad = np.zeros((SIZE, SIZE, 3), dtype="float32")
    pad[:nh, :nw] = arr
    return pad.transpose(2, 0, 1)[None], (w, h)


def predict(img) -> Structure:
    """Estrutura da tabela na imagem (só a tabela, recortada)."""
    import numpy as np

    net, weights, vocab = _session()
    x, (w, h) = _prepare(img)
    with _LOCK:                                   # uma inferência por vez: o OpenCV já usa os núcleos
        net.setInput(x)
        feats = net.forward().reshape(1, -1, weights["linear_0_w_0"].shape[0])
        logits, locs = _decode(feats, weights, vocab.index("eos"))
    ids = logits.argmax(-1)
    tokens: list[str] = []
    cell_boxes: list[tuple[float, float, float, float]] = []
    for step, k in enumerate(ids):
        tok = vocab[int(k)]
        if tok == "eos":
            break
        if tok == "sos":
            continue
        tokens.append(tok)
        if tok in ("<td></td>", "<td"):
            b = locs[step]
            side = max(w, h)                       # posição em relação ao quadrado de 488 (com o enchimento)
            xs, ys = b[0::2] * side, b[1::2] * side
            cell_boxes.append((float(np.min(xs)), float(np.min(ys)), float(np.max(xs)), float(np.max(ys))))
    return _grid(tokens, cell_boxes)


def _grid(tokens: list[str], boxes: list) -> Structure:
    """Marcas HTML (<tr>, <td colspan…>) → células com linha/coluna, respeitando as mesclagens."""
    st = Structure()
    taken: set[tuple[int, int]] = set()
    row, in_head, bi = -1, False, 0
    i = 0
    while i < len(tokens):
        t = tokens[i]
        if t == "<thead>":
            in_head = True
        elif t == "</thead>":
            in_head = False
        elif t == "<tr>":
            row += 1
            col = 0
            if in_head:
                st.header_rows = row + 1
        elif t in ("<td></td>", "<td"):
            rs = cs = 1
            if t == "<td":
                i += 1
                while i < len(tokens) and tokens[i] != ">":
                    a = tokens[i]
                    if "colspan" in a:
                        cs = int("".join(ch for ch in a if ch.isdigit()) or 1)
                    elif "rowspan" in a:
                        rs = int("".join(ch for ch in a if ch.isdigit()) or 1)
                    i += 1
            r = max(row, 0)
            while (r, col) in taken:
                col += 1
            for dr in range(rs):
                for dc in range(cs):
                    taken.add((r + dr, col + dc))
            box = boxes[bi] if bi < len(boxes) else (0, 0, 0, 0)
            bi += 1
            st.cells.append(Cell(r, col, rs, cs, box))
            col += cs
        i += 1
    if st.cells:
        st.n_rows = max(c.row + c.rowspan for c in st.cells)
        st.n_cols = max(c.col + c.colspan for c in st.cells)
    return st


def fill(st: Structure, words: list[dict]) -> Structure:
    """Põe cada palavra (coordenadas da imagem: x0, top, x1, bottom) na célula que contém o centro dela; se
    nenhuma contém, na célula mais próxima. Dentro da célula, de cima para baixo e da esquerda para a direita."""
    if not st.cells:
        return st
    bucket: dict[int, list[dict]] = {}
    for w in words:
        cx, cy = (w["x0"] + w["x1"]) / 2, (w["top"] + w["bottom"]) / 2
        best, dist = 0, float("inf")
        for k, c in enumerate(st.cells):
            x0, y0, x1, y1 = c.box
            dx = max(x0 - cx, 0, cx - x1)
            dy = max(y0 - cy, 0, cy - y1)
            d = dx * dx + dy * dy
            if d < dist:
                best, dist = k, d
                if d == 0:
                    break
        bucket.setdefault(best, []).append(w)
        w["_cell"] = best
    for k, ws in bucket.items():
        lines: list[list[dict]] = []
        for w in sorted(ws, key=lambda w: (w["top"], w["x0"])):
            if lines and abs(w["top"] - lines[-1][0]["top"]) <= max(2.0, (w["bottom"] - w["top"]) * 0.5):
                lines[-1].append(w)
            else:
                lines.append([w])
        st.cells[k].text = " ".join(" ".join(x["text"] for x in sorted(ln, key=lambda x: x["x0"])) for ln in lines)
    return st


def _lines_agree(st: Structure, words: list[dict]) -> bool:
    """Palavras na mesma linha da página precisam cair na mesma linha da tabela (ou numa célula que ocupa várias
    linhas). Quando o modelo corta um texto comprido no meio, isso falha; tolera 5% de linhas na divisa."""
    lines: list[list[dict]] = []
    for w in sorted(words, key=lambda w: (w["top"], w["x0"])):
        h = max(1.0, w["bottom"] - w["top"])
        if lines and abs(w["top"] - lines[-1][0]["top"]) <= h * 0.3:
            lines[-1].append(w)
        else:
            lines.append([w])
    bad = 0
    for ln in lines:
        span = set(range(st.n_rows))
        for w in ln:
            c = st.cells[w["_cell"]]
            span &= set(range(c.row, c.row + c.rowspan))
        bad += not span
    return bad <= 0.05 * len(lines)


def _no_glued_columns(st: Structure, words: list[dict]) -> bool:
    """Nenhuma célula junta duas colunas: numa mesma linha de texto, dentro da célula, não pode haver um vão
    maior que duas alturas de letra (espaço entre palavras é bem menor que isso; entre colunas, não)."""
    by_cell: dict[int, list[dict]] = {}
    for w in words:
        by_cell.setdefault(w["_cell"], []).append(w)
    for ws in by_cell.values():
        ws.sort(key=lambda w: (w["top"], w["x0"]))
        for a, b in zip(ws, ws[1:]):
            h = max(1.0, a["bottom"] - a["top"], b["bottom"] - b["top"])
            if abs(a["top"] - b["top"]) <= h * 0.3 and b["x0"] - a["x1"] > 2 * h:
                return False
    return True


def to_rows(st: Structure) -> list[list[tuple[str, int, int]]]:
    """Linhas no formato que o Markinho usa para escrever tabelas (texto, colspan, rowspan)."""
    rows: list[list[tuple[str, int, int]]] = [[] for _ in range(st.n_rows)]
    for c in sorted(st.cells, key=lambda c: (c.row, c.col)):
        rows[c.row].append((c.text, c.colspan, c.rowspan))
    return [r for r in rows if r]


# --------------------------------------------------------------------------- #
# Uso no PDF: só a área de cada tabela, em paralelo com o resto das páginas
# --------------------------------------------------------------------------- #
SCALE = 2.0              # 144 dpi: letra pequena de tabela ainda legível para o modelo, imagem leve


def crop_job(page, box: tuple[float, float, float, float], words: list[dict]):
    """Prepara (na linha principal, onde o pdfplumber é usado) a imagem só da tabela e as palavras dela."""
    x0, top, x1, bottom = box
    region = page.crop((max(0, x0 - 2), max(0, top - 2), min(float(page.width), x1 + 2),
                        min(float(page.height), bottom + 2)))
    img = region.to_image(resolution=72 * SCALE).original
    ox, oy = region.bbox[0], region.bbox[1]
    ws = [{"text": w["text"], "x0": (w["x0"] - ox) * SCALE, "x1": (w["x1"] - ox) * SCALE,
           "top": (w["top"] - oy) * SCALE, "bottom": (w["bottom"] - oy) * SCALE} for w in words
          if x0 - 2 <= (w["x0"] + w["x1"]) / 2 <= x1 + 2 and top - 2 <= (w["top"] + w["bottom"]) / 2 <= bottom + 2]
    return img, ws


def read_table(img, words: list[dict], native_rows: int = 0,
               native_cols: int = 0) -> list[list[tuple[str, int, int]]] | None:
    """Estrutura do modelo + texto do PDF. None quando o resultado não merece confiança (aí fica o que o leitor
    próprio achou): menos de 2 linhas ou colunas, palavras fora de qualquer célula, metade das células vazias,
    linha de texto da página partida entre linhas da tabela, muito mais linhas ou menos colunas que o leitor
    próprio achou, ou duas colunas grudadas numa célula."""
    if not words:
        return None
    st = predict(img)
    if st.n_rows < 2 or st.n_cols < 2 or len(st.cells) < 4:
        return None
    hits = 0
    for w in words:
        cx, cy = (w["x0"] + w["x1"]) / 2, (w["top"] + w["bottom"]) / 2
        if any(c.box[0] - 3 <= cx <= c.box[2] + 3 and c.box[1] - 3 <= cy <= c.box[3] + 3 for c in st.cells):
            hits += 1
    if hits < 0.85 * len(words):
        return None
    if native_rows and st.n_rows > native_rows * 1.5 + 1:
        return None
    if native_cols and st.n_cols < native_cols:
        return None
    words = [dict(w) for w in words]
    fill(st, words)
    if sum(1 for c in st.cells if c.text.strip()) < 0.5 * len(st.cells) or not _lines_agree(st, words) \
            or not _no_glued_columns(st, words):
        return None
    return to_rows(st)


def flat_rows(rows: list[list[tuple[str, int, int]]]) -> list[list[str]]:
    """Linhas com mesclagens → grade simples, todas da mesma largura (a célula mesclada fica na primeira)."""
    width = max(sum(cs for _, cs, _ in r) for r in rows)
    flat = []
    for r in rows:
        line: list[str] = []
        for text, cs, _rs in r:
            line += [text] + [""] * (cs - 1)
        flat.append(line + [""] * (width - len(line)))
    return flat


def to_markdown(rows: list[list[tuple[str, int, int]]]) -> str:
    """Linhas com mesclagens → tabela do Markinho (HTML só se houver mesclagem e a opção pedir)."""
    from .converters import table_md

    return table_md(rows, flat_rows(rows))
