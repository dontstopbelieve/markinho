# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 dontstopbelieve — Markinho
"""Itens do original que pedem uma decisão antes de o Markdown ser entregue (na janela).

Vermelho (segurança): possível manipulação da IA — ``injection.needs_decision``. Amarelos (cada um com a sua
escolha, porque servem a usos diferentes):

* ``tarja`` — texto debaixo de tarja preta (padrão: tirar);
* ``struck`` — texto riscado (padrão: manter riscado);
* ``comments`` — comentários do original (padrão: ficam de fora);
* ``doc_revisions`` — ``.doc`` antigo com alterações controladas (o excluído pode ter vindo junto: conferir).

Enquanto houver item sem decisão, o documento fica **pendente**: nada é salvo, copiado ou exportado. Quem decide
é a pessoa, no popup; um tipo com “não perguntar de novo” entra já decidido (``confirmed``) com o padrão dela.
Terminal e assistentes (MCP) seguem o padrão configurado e informam os itens no resumo.
"""
from __future__ import annotations

KINDS = ("tarja", "struck", "comments", "doc_revisions")


def count(result, kind: str) -> int:
    if result is None:
        return 0
    if kind == "tarja":
        return len(getattr(result, "covered", None) or [])
    if kind == "struck":
        return len(getattr(result, "struck", None) or [])
    if kind == "comments":
        return len(getattr(result, "comments", None) or [])
    if kind == "doc_revisions":
        src = getattr(result, "source", None)
        return int(bool(getattr(result, "revision_notes", None)) and src is not None
                   and str(src).lower().endswith(".doc"))
    return 0


def pending(result) -> list[str]:
    """Os tipos amarelos com itens e ainda sem decisão."""
    if result is None:
        return []
    done = getattr(result, "confirmed", None) or set()
    return [k for k in KINDS if k not in done and count(result, k)]


def confirm(result, kinds=None) -> None:
    """A pessoa decidiu (todos os tipos, ou só os indicados)."""
    if result is None:
        return
    if getattr(result, "confirmed", None) is None:
        result.confirmed = set()
    result.confirmed.update(KINDS if kinds is None else kinds)


def waiting(result) -> bool:
    """Pendente: alerta vermelho sem decisão ou algum amarelo sem decisão."""
    from .injection import needs_decision

    return result is not None and (needs_decision(result) or bool(pending(result)))


def labels() -> dict[str, str]:
    from .i18n import tr

    return {"tarja": tr("Texto debaixo de tarja preta"), "struck": tr("Texto riscado (tachado)"),
            "comments": tr("Comentários do original"), "doc_revisions": tr("Alterações controladas no .doc")}


def describe(result) -> list[str]:
    """Frases curtas dos pendentes (para a lista e o fim do lote)."""
    lab = labels()
    return [f"{lab[k]}: {count(result, k)}" for k in pending(result)]
