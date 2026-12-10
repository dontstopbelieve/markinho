# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 dontstopbelieve — Markinho
"""Texto riscado (tachado): achar no resultado e tratar como a pessoa escolher.

Riscado costuma querer dizer “revogado” ou “removido” (contratos, leis, minutas). Os motores já marcam o riscado
como ``~~texto~~`` (Word, HTML, AnyDoc, Pandoc; no PDF, ``pdf.mark_struck`` pelo traço desenhado). Aqui:

* :func:`find` lista os trechos (com a página, pelas marcas ``<!-- Página N -->``);
* :func:`apply` aplica a escolha: ``manter`` (padrão: ``~~texto~~``), ``tirar``, ``fim`` (sai do texto e vai para
  uma seção no fim, com a página), ``etiqueta`` (``[riscado no original: texto]``, mais claro para IA) ou
  ``ignorar`` (texto comum, sem marca). Escolha por trecho em ``per_item`` (chave de :func:`item_key`).

No PDF o riscado é deduzido de um traço desenhado: é “provável”, não certeza (``certain=False``). Nunca se apaga
nada sem a pessoa escolher — o padrão é manter.
"""
from __future__ import annotations

import hashlib
import re
from dataclasses import dataclass

MODES = ("manter", "tirar", "fim", "etiqueta", "ignorar")
DEFAULT = "manter"

# ~~texto~~ numa linha (sem ~ dentro), como o GFM; não pega cerca de código (~~~)
_STRIKE = re.compile(r"(?<!~)~~(?!~)(?=\S)([^~\n]{1,2000}?)(?<=\S)~~(?!~)")
_PAGE = re.compile(r"<!--\s*P[áa]gina\s+(\d+)\s*-->", re.I)
_FENCE = re.compile(r"^[ \t]{0,3}(```|~~~)")


@dataclass
class Struck:
    text: str                 # o texto riscado (sem os ~~)
    page: int | None = None   # página do original, se o texto tem as marcas de página
    start: int = 0            # posição no Markdown (do primeiro ~)
    end: int = 0              # posição depois do último ~
    certain: bool = True      # False = deduzido de um traço desenhado (PDF): provável

    @property
    def key(self) -> str:
        return item_key(self.text, self.page)


def item_key(text: str, page: int | None) -> str:
    """Chave estável de um trecho (para a escolha “um a um” sobreviver a reconverter)."""
    return hashlib.sha256(f"{page}|{text}".encode()).hexdigest()[:16]


def _spans(md: str):
    """(início, fim, texto, página) de cada ~~texto~~ fora de blocos de código."""
    page = None
    pos = 0
    in_code = False
    for line in md.splitlines(keepends=True):
        if _FENCE.match(line):
            in_code = not in_code
        elif not in_code:
            for m in _PAGE.finditer(line):
                page = int(m.group(1))
            if "~~" in line:
                for m in _STRIKE.finditer(line):
                    yield pos + m.start(), pos + m.end(), m.group(1), page
        pos += len(line)


def find(md: str, certain: bool = True, page_starts: list[tuple[int, str]] | None = None) -> list[Struck]:
    """Os trechos riscados. A página vem das marcas ``<!-- Página N -->`` ou, sem elas, de ``page_starts`` (o começo
    de cada página no texto, de ``ConversionResult.page_starts``)."""
    items = [Struck(t, p, a, b, certain) for a, b, t, p in _spans(md)]
    if page_starts and items and all(it.page is None for it in items):
        from .pagesync import page_at, page_positions

        positions = page_positions(page_starts, md)
        for it in items:
            it.page = page_at(positions, it.start)
    return items


def _tidy(md: str) -> str:
    """Depois de tirar trechos: sem espaço dobrado, sem espaço antes de pontuação, sem linha só de espaços."""
    md = re.sub(r"[ \t]{2,}", " ", md)
    md = re.sub(r" +([,.;:!?)])", r"\1", md)
    md = re.sub(r"\( +", "(", md)
    md = re.sub(r"(?m)^[ \t]+$", "", md)
    return re.sub(r"\n{3,}", "\n\n", md)


def apply(md: str, mode: str = DEFAULT, per_item: dict[str, str] | None = None, title: str = "",
          page_starts: list[tuple[int, str]] | None = None) -> str:
    """Aplica a escolha a todos os trechos riscados (``per_item`` vale mais, por trecho)."""
    mode = mode if mode in MODES else DEFAULT
    per_item = per_item or {}
    items = find(md, page_starts=page_starts)
    if not items or (mode == "manter" and not per_item):
        return md
    out: list[str] = []
    moved: list[Struck] = []
    last = 0
    removed = False
    for it in items:
        choice = per_item.get(it.key, mode)
        if choice not in MODES:
            choice = DEFAULT
        out.append(md[last:it.start])
        if choice == "manter":
            out.append(md[it.start:it.end])
        elif choice == "etiqueta":
            from .i18n import tr

            out.append(tr("[riscado no original: {0}]").format(it.text))
        elif choice == "ignorar":
            out.append(it.text)
        else:                                   # tirar / fim
            removed = True
            if choice == "fim":
                moved.append(it)
        last = it.end
    out.append(md[last:])
    text = "".join(out)
    if removed:
        text = _tidy(text)
    if moved:
        from .i18n import tr

        head = title or tr("Trechos riscados no original")
        lines = [f"- {tr('página {0}').format(it.page)}: {it.text}" if it.page else f"- {it.text}" for it in moved]
        text = text.rstrip("\n") + f"\n\n## {head}\n\n" + "\n".join(lines) + "\n"
    return text


def mode_label(mode: str) -> str:
    """O que foi feito com os trechos (para o aviso)."""
    from .i18n import tr

    return {"manter": tr("mantidos riscados (~~texto~~)"),
            "tirar": tr("tirados do resultado"),
            "fim": tr("movidos para o fim, com a página"),
            "etiqueta": tr("marcados como [riscado no original: …]"),
            "ignorar": tr("mantidos como texto comum, sem marca")}.get(mode, tr("mantidos riscados (~~texto~~)"))


def summary(items: list[Struck]) -> str:
    """Frase curta para o aviso (“3 trechos riscados (2 prováveis, de traço desenhado no PDF)”)."""
    from .i18n import tr

    n = len(items)
    if not n:
        return ""
    probable = sum(1 for it in items if not it.certain)
    msg = tr("1 trecho riscado (tachado) no original") if n == 1 else \
        tr("{0} trechos riscados (tachados) no original").format(n)
    if probable:
        msg += " " + tr("(deduzido do traço desenhado no PDF: confira)")
    return msg
