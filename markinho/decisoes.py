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

KINDS = ("tarja", "struck", "comments", "doc_revisions", "watermark", "attachments")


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
    if kind == "watermark":
        return len(getattr(result, "watermarks", None) or [])
    if kind == "attachments":
        return len(getattr(result, "attachments", None) or [])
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
            "comments": tr("Comentários do original"), "doc_revisions": tr("Alterações controladas no .doc"),
            "watermark": tr("Marca d'água do PDF"), "attachments": tr("Anexos dentro do PDF")}


def describe(result) -> list[str]:
    """Frases curtas dos pendentes (para a lista e o fim do lote)."""
    lab = labels()
    return [f"{lab[k]}: {count(result, k)}" for k in pending(result)]


# --------------------------------------------------------------------------- #
# Fora da janela (terminal, MCP): as mesmas decisões, por opção
# --------------------------------------------------------------------------- #
def options() -> dict[str, tuple[str, ...]]:
    from . import comentarios, riscado

    from . import marcas

    return {"tarja": ("tirar", "manter"), "struck": riscado.MODES, "comments": comentarios.MODES,
            "doc_revisions": ("conferir",), "watermark": marcas.WM_MODES, "attachments": marcas.AT_MODES}


_FIELD = {"tarja": "tarja", "struck": "struck", "comments": "comments", "watermark": "watermark",
          "attachments": "attachments"}
CLI_FLAG = {"tarja": "--tarja", "struck": "--riscado", "comments": "--comentarios", "doc_revisions": "--conferi-alteracoes",
            "watermark": "--marca-dagua", "attachments": "--anexos"}
# o que só a pessoa decide, na janela: um assistente nunca pode revelar o que alguém tarjou
WINDOW_ONLY = {("tarja", "manter")}


def apply_choices(result, choices: dict[str, str], from_assistant: bool = False) -> list[str]:
    """Aplica escolhas (``{"struck": "fim", ...}``) e marca esses tipos como decididos. Devolve os erros (opção
    desconhecida, ou só permitida na janela quando vem de um assistente)."""
    import dataclasses

    from .i18n import tr

    errors = []
    ok: dict[str, str] = {}
    valid = options()
    for kind, mode in (choices or {}).items():
        if kind not in valid or mode not in valid[kind]:
            errors.append(tr("opção inválida: {0}={1}").format(kind, mode))
        elif from_assistant and (kind, mode) in WINDOW_ONLY:
            errors.append(tr("{0}={1} só pode ser escolhido pela pessoa, na janela do Markinho").format(kind, mode))
        else:
            ok[kind] = mode
    if not ok:
        return errors
    fields = {_FIELD[k]: v for k, v in ok.items() if k in _FIELD}
    if fields and getattr(result, "output", None) is not None:
        from .core import finalize_result

        out = dataclasses.replace(result.output, **fields)
        finalize_result(result, result.fix, out)
    confirm(result, list(ok))
    return errors


def to_dict(result) -> list[dict]:
    """Os pendentes, para o --json e o MCP: tipo, quantos, opções e como decidir."""
    lab = labels()
    valid = options()
    return [{"kind": k, "label": lab[k], "count": count(result, k), "options": list(valid[k]),
             "cli": CLI_FLAG[k]} for k in pending(result)]


def waiting_answer(result) -> dict:
    """Resposta “esperando decisão” (amarelos): nada do texto vai junto."""
    return {"status": "needs_decision", "output": None, "pending_decisions": to_dict(result),
            "next_step": "Ask the user what to do with each item (show the label, count and options). Only the user "
                         "decides; then call again with their choices (MCP: decisions={kind: option}; terminal: "
                         "the cli flag). Keeping text found under a black redaction box can only be chosen by the "
                         "user in the Markinho window."}
