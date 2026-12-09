# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 dontstopbelieve — Markinho
"""Callouts: quadros de nota, dica e aviso viram ``> [!NOTE]`` (alertas do GitHub e callouts do Obsidian).

De onde vêm: estilos do Word com nome de nota/aviso, caixas de texto e molduras que começam por um rótulo
(“Nota:”, “Atenção:”…) e caixas de aviso de páginas da web (classes “admonition”, “alert”, “note”…). Parágrafo
comum que começa por “Nota:” fica como está: só vira callout o que já estava destacado no original.
"""
from __future__ import annotations

import re

TYPES = ("NOTE", "TIP", "IMPORTANT", "WARNING", "CAUTION")

# palavras (pt/en/es) de cada tipo; a ordem decide empates (o primeiro tipo que achar a palavra vence)
_WORDS = {
    "CAUTION": ("caution", "cuidado", "danger", "perigo", "peligro", "error", "erro"),
    "WARNING": ("warning", "aviso", "atenção", "atencao", "atención", "alerta", "advertencia", "advertência"),
    "IMPORTANT": ("important", "importante"),
    "TIP": ("tip", "dica", "sugestão", "sugestao", "sugerencia", "consejo", "hint", "success"),
    "NOTE": ("note", "nota", "observação", "observacao", "observación", "obs", "info", "informação",
             "informacao", "información", "notice"),
}
_LOOKUP = {w: t for t, words in _WORDS.items() for w in words}
_LABEL = re.compile(r"^\s*(?:\*\*|__)?\s*([A-Za-zÀ-ÿ]+)\s*(?:\*\*|__)?\s*[:：—–-]\s*(?:\*\*|__)?\s*", re.I)


def kind_from_name(name: str) -> str | None:
    """Tipo pelo nome de um estilo do Word ou pelas classes de um elemento HTML (ex.: “alert alert-warning”)."""
    tokens = re.split(r"[\s_\-./]+", (name or "").lower())
    for t in _WORDS:                                  # do mais grave ao mais leve
        if any(tok in _WORDS[t] for tok in tokens):
            return t
    return None


def split_label(text: str) -> tuple[str | None, str]:
    """“Atenção: não desligue” → ("WARNING", "não desligue"); sem rótulo conhecido → (None, texto)."""
    m = _LABEL.match(text or "")
    if m:
        kind = _LOOKUP.get(m.group(1).lower())
        if kind:
            rest = text[m.end():].lstrip()
            return kind, rest[:1].upper() + rest[1:]       # “Dica: salve…” → “Salve…”
    return None, text


def render(kind: str, body: str) -> str:
    """Bloco ``> [!TIPO]`` com o texto citado linha a linha (linhas vazias viram ``>``)."""
    kind = kind if kind in TYPES else "NOTE"
    lines = [f"> [!{kind}]"]
    for line in (body or "").strip("\n").split("\n"):
        lines.append(f"> {line}".rstrip())
    return "\n".join(lines)


def from_blocks(blocks: list[str]) -> str | None:
    """Caixa de texto/moldura do Word: vira callout se o primeiro bloco começa por um rótulo conhecido."""
    if not blocks:
        return None
    kind, rest = split_label(blocks[0])
    if kind is None or blocks[0].startswith(("#", "|", "```", ">")):
        return None
    body = [rest] if rest else []
    return render(kind, "\n\n".join(body + blocks[1:]))
