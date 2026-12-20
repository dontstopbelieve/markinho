# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 dontstopbelieve — Markinho
"""Localizar e substituir com expressão regular no Markdown pronto (`--substituir 'padrão=>novo'`).

Ideia vinda do “Localizar nos arquivos” do Notepad++ (nenhum código copiado). Vale para todos os arquivos do lote.
"""
from __future__ import annotations

import re

from .i18n import tr

SEP = "=>"
MAX_PATTERN = 500


def parse_rules(specs: list[str]) -> list[tuple[re.Pattern[str], str]]:
    """Cada regra é `padrão=>novo` (novo pode ficar vazio; `\\1` usa grupos). Levanta ValueError se estiver errada."""
    rules = []
    for spec in specs:
        if SEP not in spec:
            raise ValueError(tr("regra sem “=>”: {0}").format(spec))
        pattern, new = spec.split(SEP, 1)
        if not pattern or len(pattern) > MAX_PATTERN:
            raise ValueError(tr("padrão vazio ou grande demais: {0}").format(spec[:60]))
        try:
            rules.append((re.compile(pattern, re.MULTILINE), new))
            re.sub(rules[-1][0], new, "")        # confere os grupos usados em `novo`
        except (re.error, IndexError) as e:
            raise ValueError(tr("expressão inválida {0}: {1}").format(pattern[:60], e)) from e
    return rules


def apply_rules(text: str, rules: list[tuple[re.Pattern[str], str]]) -> tuple[str, int]:
    """Aplica as regras em ordem; devolve (texto, total de trocas)."""
    total = 0
    for pat, new in rules:
        text, n = pat.subn(new, text)
        total += n
    return text, total
