# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 dontstopbelieve — Markinho
"""Tarja preta (ocultação malfeita): texto que continua no PDF debaixo de um retângulo escuro.

Muita gente “tarja” um CPF ou um nome desenhando um retângulo preto por cima — mas o texto continua no arquivo e
qualquer conversor o devolve inteiro. Quem pôs a tarja queria esconder: por padrão o Markinho **tira** esse texto
do resultado e avisa (``out.tarja = "tirar"``); a pessoa pode escolher **manter** (por exemplo, é o próprio autor
conferindo). Só PDF digital: no escaneado a tarja já apaga as letras da imagem.

Conta como tarja: retângulo (ou forma) preenchido de cor bem escura, opaco, que cobre ≥ 70% da palavra e não é
uma faixa de fundo atrás de texto claro (texto branco sobre barra preta de título é legível — não é tarja).
"""
from __future__ import annotations

from dataclasses import dataclass

MODES = ("tirar", "manter")
DEFAULT = "tirar"
DARK = 0.25            # cor de preenchimento até 25% de claridade


@dataclass
class Covered:
    text: str
    page: int


def _lightness(color) -> float | None:
    """Claridade 0 (preto) a 1 (branco) da cor do pdfplumber (cinza, RGB ou CMYK)."""
    if color is None:
        return None
    if isinstance(color, (int, float)):
        return float(color)
    c = list(color)
    if len(c) == 1:
        return float(c[0])
    if len(c) == 3:
        return 0.299 * c[0] + 0.587 * c[1] + 0.114 * c[2]
    if len(c) == 4:                                    # CMYK
        k = c[3]
        return (1 - min(1, c[0] + k)) * 0.299 + (1 - min(1, c[1] + k)) * 0.587 + (1 - min(1, c[2] + k)) * 0.114
    return None


def _boxes(page) -> list[tuple[float, float, float, float]]:
    out = []
    for r in list(getattr(page, "rects", None) or []) + list(getattr(page, "curves", None) or []):
        if not r.get("fill"):
            continue
        light = _lightness(r.get("non_stroking_color"))
        if light is None or light > DARK:
            continue
        w, h = r["x1"] - r["x0"], r["bottom"] - r["top"]
        if w < 4 or h < 4:                              # fio/linha, não tarja
            continue
        pw, ph = float(getattr(page, "width", 0) or 0), float(getattr(page, "height", 0) or 0)
        if pw and ph and w * h > 0.25 * pw * ph:          # fundo da página (ou de um quadro grande), não tarja
            continue
        out.append((r["x0"], r["top"], r["x1"], r["bottom"]))
    return out


def _covered(box, w) -> bool:
    ix = min(box[2], w["x1"]) - max(box[0], w["x0"])
    iy = min(box[3], w["bottom"]) - max(box[1], w["top"])
    if ix <= 0 or iy <= 0:
        return False
    area = (w["x1"] - w["x0"]) * (w["bottom"] - w["top"])
    return area > 0 and ix * iy >= 0.7 * area


RENDER_DPI = 100


def covered_words(page, words: list[dict]) -> list[dict]:
    """As palavras debaixo de uma tarja escura que **não dá para ver** na página desenhada. Título em letra branca
    sobre faixa escura é legível (tem pontos claros onde estão as letras): não conta."""
    boxes = _boxes(page)
    if not boxes:
        return []
    def light_text(w) -> bool:                            # letra clara sobre fundo escuro: feita para ser lida
        lt = _lightness(w.get("non_stroking_color"))
        return lt is not None and lt > 0.5

    cand = [(w, next(b for b in boxes if _covered(b, w))) for w in words
            if not light_text(w) and any(_covered(b, w) for b in boxes)]
    if not cand:
        return []
    from .pdfreader import render_page

    try:
        img = render_page(page, RENDER_DPI).convert("L")
    except Exception:  # noqa: BLE001 - sem desenho, sem certeza: não tira nada
        return []
    k = RENDER_DPI / 72.0
    out = []
    for w, b in cand:                                     # só a parte coberta da palavra
        x0, top = max(w["x0"], b[0]), max(w["top"], b[1])
        x1, bottom = min(w["x1"], b[2]), min(w["bottom"], b[3])
        box = (int(x0 * k), int(top * k), max(int(x1 * k), int(x0 * k) + 1), max(int(bottom * k), int(top * k) + 1))
        hist = img.crop(box).histogram()
        total = sum(hist) or 1
        light = sum(hist[100:]) / total                   # pontos claros: letra (ou fundo) visível
        if light <= 0.03:
            out.append(w)
    return out


def find(path) -> list[Covered]:
    """Trechos debaixo de tarja no PDF (para o aviso e para os outros motores)."""
    from .pdfreader import open_pdf

    out: list[Covered] = []
    try:
        with open_pdf(path) as pdf:
            for page in pdf.pages:
                if not (getattr(page, "rects", None) or getattr(page, "curves", None)):
                    continue
                words = page.extract_words(extra_attrs=["non_stroking_color"])
                hidden = covered_words(page, words)
                if hidden:
                    out += _runs(hidden, page.page_number)
    except Exception:  # noqa: BLE001 - nunca derruba a conversão
        return out
    return out


def _runs(words: list[dict], page: int) -> list[Covered]:
    """Palavras vizinhas da mesma linha viram um trecho só (“JOAO SECRETO DA SILVA”)."""
    words = sorted(words, key=lambda w: (round(w["top"]), w["x0"]))
    out: list[Covered] = []
    cur: list[dict] = []
    for w in words:
        if cur and abs(w["top"] - cur[-1]["top"]) <= 2 and w["x0"] - cur[-1]["x1"] <= 3 * (w["bottom"] - w["top"]):
            cur.append(w)
        else:
            if cur:
                out.append(Covered(" ".join(x["text"] for x in cur), page))
            cur = [w]
    if cur:
        out.append(Covered(" ".join(x["text"] for x in cur), page))
    return out


def strip(md: str, items: list[Covered], mark: str = "█████") -> str:
    """Tira do Markdown o texto debaixo das tarjas (motores que não sabem a posição das palavras): troca por ■."""
    import re

    for it in sorted(items, key=lambda i: -len(i.text)):
        words = it.text.split()
        if not words:
            continue
        pat = re.compile(r"(?<!\w)" + r"\s+".join(re.escape(w) for w in words) + r"(?!\w)")
        md = pat.sub(mark, md)
    return md


def summary(items: list[Covered]) -> str:
    from .i18n import tr

    n = len(items)
    if not n:
        return ""
    return tr("1 trecho debaixo de tarja preta no original") if n == 1 else \
        tr("{0} trechos debaixo de tarja preta no original").format(n)


def mode_label(mode: str) -> str:
    from .i18n import tr

    return tr("mantidos (o texto continuava no arquivo, debaixo da tarja)") if mode == "manter" else \
        tr("tirados do resultado (trocados por █████)")
