# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 dontstopbelieve — Markinho
"""Texto dos gráficos e diagramas de PDF digital (motor Docling).

O Docling troca cada figura por uma imagem e deixa de fora os números, rótulos e legendas que estão dentro dela,
mesmo quando o PDF os tem como texto. Aqui, só a área de cada figura é lida (nunca a página toda): as palavras
que o próprio PDF guarda ali, sem OCR nem modelo de IA, vão logo depois da imagem, linha a linha.
"""
from __future__ import annotations

import re
from typing import Any

MAX_WORDS = 400          # figura com mais texto que isso é, na prática, um bloco de texto: o Docling já o lê
_MARKER = re.compile(r"<!-- image -->|!\[[^\]\n]*\]\((?:data:[^)\s]*|[^)\s]*)\)")


def _lines(words: list[dict]) -> list[str]:
    """Palavras → linhas (de cima para baixo, da esquerda para a direita)."""
    rows: list[list[dict]] = []
    for w in sorted(words, key=lambda w: (w["top"], w["x0"])):
        h = max(1.0, w["bottom"] - w["top"])
        if rows and abs(w["top"] - rows[-1][0]["top"]) <= h * 0.5:
            rows[-1].append(w)
        else:
            rows.append([w])
    return [" ".join(x["text"] for x in sorted(r, key=lambda x: x["x0"])) for r in rows]


def _unrotate(w: dict) -> dict:
    """Texto escrito na vertical (eixos de gráfico): o pdfplumber o lê de cima para baixo; o que sobe na página
    (girado 90° para a esquerda, o comum nos eixos) sai invertido — “9102/10” — e é desvirado aqui."""
    if w.get("upright", True):
        return w
    chars = w.get("chars") or []
    m = chars[0].get("matrix") if chars else None
    if m and len(m) >= 2 and m[1] > 0 and len(chars) > 1 and chars[0]["top"] < chars[-1]["top"]:
        return {**w, "text": w["text"][::-1]}
    return w


def picture_texts(doc: Any, pdf_path: Any, layers: set | None = None) -> list[str]:
    """Para cada figura do documento Docling, na ordem da exportação, o texto do PDF que está dentro dela
    (vazio quando a figura é foto, é escaneada ou não tem texto)."""
    from .pdf import WORD_GAP
    from .pdfreader import open_pdf

    kwargs = {"included_content_layers": layers} if layers else {}
    items = [(it, lab) for it, _lv in doc.iterate_items(**kwargs)
             for lab in [str(getattr(getattr(it, "label", None), "value", getattr(it, "label", "")))]]
    pictures = [it for it, lab in items if lab in ("picture", "chart")]
    if not pictures:
        return []
    out: list[str] = []
    cache: dict[int, list[dict]] = {}
    with open_pdf(pdf_path) as pdf:
        for pic in pictures:
            prov = (getattr(pic, "prov", None) or [None])[0]
            if prov is None or not 1 <= prov.page_no <= len(pdf.pages):
                out.append("")
                continue
            no = prov.page_no
            if no not in cache:
                ws = pdf.pages[no - 1].extract_words(keep_blank_chars=False, extra_attrs=["upright"],
                                                     return_chars=True, **WORD_GAP)
                cache[no] = [_unrotate(w) for w in ws]
            height = doc.pages[no].size.height
            box = prov.bbox.to_top_left_origin(height)
            # o texto que o Docling já pôs fora da figura (legenda, parágrafos vizinhos) não se repete
            taken = []
            for it, lab in items:
                if it is pic or lab in ("picture", "chart"):
                    continue
                p = (getattr(it, "prov", None) or [None])[0]
                if p is not None and p.page_no == no:
                    taken.append(p.bbox.to_top_left_origin(height))

            def inside(w, b) -> bool:
                cx, cy = (w["x0"] + w["x1"]) / 2, (w["top"] + w["bottom"]) / 2
                return b.l - 1 <= cx <= b.r + 1 and b.t - 1 <= cy <= b.b + 1

            words = [w for w in cache[no] if inside(w, box) and not any(inside(w, t) for t in taken)]
            out.append("\n".join(_lines(words)) if 0 < len(words) <= MAX_WORDS else "")
    return out


def insert_after_images(md: str, texts: list[str]) -> str:
    """Põe cada texto depois da imagem correspondente (a n-ésima marca de imagem do Markdown)."""
    if not any(texts):
        return md
    it = iter(texts)

    def repl(m: re.Match) -> str:
        t = next(it, "")
        return f"{m.group(0)}\n\n{t}" if t else m.group(0)

    return _MARKER.sub(repl, md)


# --------------------------------------------------------------------------- #
# Sumário que virou tabela
# --------------------------------------------------------------------------- #
_PAGE = re.compile(r"^(?:\d{1,4}|[ivxlcdm]{1,6})$", re.I)
_SEP = re.compile(r"^\s*\|?\s*:?-{3,}")
_TOC_TITLE = re.compile(r"^#*\s*(?:table of contents|contents|sumário|sumario|índice|indice|conteúdo|contenido)\b",
                        re.I)


def _cells(line: str) -> list[str]:
    return [c.strip() for c in line.strip().strip("|").split("|")]


def toc_tables_to_lines(md: str) -> str:
    """Sumário de livro que o motor montou como tabela (“1. Introdução | 7”) volta a ser linhas de texto, como
    está no original: a tabela inventa colunas que não existem e atrapalha a leitura e a busca."""
    lines = md.split("\n")
    out: list[str] = []
    i = 0
    while i < len(lines):
        if lines[i].lstrip().startswith("|") and i + 1 < len(lines) and _SEP.match(lines[i + 1]):
            j = i + 2
            while j < len(lines) and lines[j].lstrip().startswith("|"):
                j += 1
            rows = [_cells(lines[i])] + [_cells(x) for x in lines[i + 2:j]]
            if _is_toc(rows, out):
                out += [" ".join(c for c in r if c) for r in rows if any(r)]
                out = _space(out, len(rows))
                i = j
                continue
        out.append(lines[i])
        i += 1
    return "\n".join(out)


def _is_toc(rows: list[list[str]], before: list[str]) -> bool:
    """Tabela que é sumário: a última célula de quase toda linha é um número de página (crescente) e há
    título de sumário logo antes ou as páginas sobem em ordem em pelo menos 5 linhas."""
    if len(rows) < 3 or max(len(r) for r in rows) > 4:
        return False
    last = [next((c for c in reversed(r) if c), "") for r in rows]
    pages = [c for c in last if _PAGE.match(c)]
    if len(pages) < 0.8 * len(rows):
        return False
    titled = any(_TOC_TITLE.match(x.strip()) for x in [x for x in before if x.strip()][-2:]) or \
        _TOC_TITLE.match(rows[0][0] if rows[0] else "")
    nums = [int(c) for c in pages if c.isdigit()]
    rising = len(nums) >= 5 and sum(b >= a for a, b in zip(nums, nums[1:])) >= 0.8 * (len(nums) - 1)
    # sem título, só se o resto da linha parece título de capítulo (palavras, não números): uma tabela de
    # anos × valores crescentes continua tabela
    texts = [" ".join(r[:-1]) if len(r) > 1 else "" for r in rows]
    wordy = sum(len(re.findall(r"[^\W\d_]{3,}", t)) >= 2 for t in texts) >= 0.7 * len(rows)
    return bool(titled) or (rising and wordy)


def _space(out: list[str], n: int) -> list[str]:
    """As linhas do sumário ficam separadas por linha em branco (cada uma um parágrafo, como no original)."""
    head, tail = out[:-n] if n <= len(out) else [], out[-n:]
    spaced: list[str] = []
    for t in tail:
        spaced += [t, ""]
    return head + spaced[:-1]
