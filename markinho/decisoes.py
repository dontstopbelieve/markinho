# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 dontstopbelieve — Markinho
"""Itens do original que pedem uma decisão antes de o Markdown ser entregue (na janela).

Vermelho (segurança): possível manipulação da IA — ``injection.needs_decision``. Amarelos: ``TABLE`` é a fonte
única de cada tipo (campo de OutputOptions, opções, opção do terminal, o que se conta) — tarja, riscado, comentários,
alterações no .doc, marca d'água e anexos. Cada um tem a sua escolha, porque servem a usos diferentes.

Enquanto houver item sem decisão, o documento fica **pendente**: nada é salvo, copiado ou exportado. Quem decide
é a pessoa (popup na janela, pergunta no terminal, ``decisions`` no MCP); um tipo com “não perguntar de novo” entra
já decidido (``confirmed``) com a escolha salva.
"""
from __future__ import annotations

from dataclasses import dataclass

from . import comentarios, marcas, riscado, tarja


@dataclass(frozen=True)
class Kind:
    """Um tipo amarelo: onde mora a escolha e como ela é dada em cada lugar (janela, terminal, MCP)."""
    id: str
    field: str | None        # campo de OutputOptions (e chave salva ``out/<campo>``); None = só confirmar
    modes: tuple[str, ...]   # opções válidas; a primeira é o padrão do Markinho
    flag: str                # opção do terminal
    items: str | None        # lista do ConversionResult que se conta (None = regra própria)

    @property
    def dest(self) -> str:
        return self.flag.lstrip("-").replace("-", "_")


TABLE: dict[str, Kind] = {k.id: k for k in (
    Kind("tarja", "tarja", tarja.MODES, "--tarja", "covered"),
    Kind("struck", "struck", riscado.MODES, "--riscado", "struck"),
    Kind("comments", "comments", comentarios.MODES, "--comentarios", "comments"),
    Kind("doc_revisions", None, ("conferir",), "--conferi-alteracoes", None),
    Kind("watermark", "watermark", marcas.WM_MODES, "--marca-dagua", "watermarks"),
    Kind("attachments", "attachments", marcas.AT_MODES, "--anexos", "attachments"),
)}
KINDS = tuple(TABLE)
FIELDS = tuple(k.field for k in TABLE.values() if k.field)
# chaves salvas (janela, botão direito, pasta monitorada): a escolha padrão e o “não perguntar de novo”
SETTINGS_KEYS = tuple(f"out/{f}" for f in FIELDS) + tuple(f"out/ask_{k}" for k in KINDS)


def count(result, kind: str) -> int:
    if result is None or kind not in TABLE:
        return 0
    k = TABLE[kind]
    if k.items:
        return len(getattr(result, k.items, None) or [])
    src = getattr(result, "source", None)       # doc_revisions: só o .doc antigo mistura o excluído no texto
    return int(bool(getattr(result, "revision_notes", None)) and src is not None
               and str(src).lower().endswith(".doc"))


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


def default(kind: str) -> str:
    return TABLE[kind].modes[0]


def modes_of(out) -> dict[str, str]:
    """A escolha de cada tipo nas opções de saída."""
    return {k.id: getattr(out, k.field) for k in TABLE.values() if k.field}


def fields_for(choices: dict[str, str]) -> dict[str, str]:
    """``{tipo: modo}`` → campos de OutputOptions (o que não tem campo fica de fora)."""
    return {TABLE[k].field: v for k, v in (choices or {}).items() if k in TABLE and TABLE[k].field}


def saved_fields(value) -> dict[str, str]:
    """Campos de OutputOptions com a escolha salva; ``value(chave, padrão)`` lê das configurações."""
    return {k.field: str(value(f"out/{k.field}", k.modes[0])) for k in TABLE.values() if k.field}


def not_asked(value) -> list[str]:
    """Tipos com “não perguntar de novo”: entram já decididos com a escolha salva."""
    def asks(key):
        v = value(key, True)
        return v not in (False, "false", "False", "0", 0)

    return [k for k in KINDS if not asks(f"out/ask_{k}")]


# --------------------------------------------------------------------------- #
# Fora da janela (terminal, MCP): as mesmas decisões, por opção
# --------------------------------------------------------------------------- #
def options() -> dict[str, tuple[str, ...]]:
    return {k.id: k.modes for k in TABLE.values()}


CLI_FLAG = {k.id: k.flag for k in TABLE.values()}


def add_cli_options(ap) -> None:
    from .i18n import tr

    helps = {
        "tarja": tr("texto debaixo de tarja preta no PDF: tirar (troca por █████) ou manter"),
        "comments": tr("comentários do original: fora (só avisa), junto (quadro de nota), rodape, fim ou etiqueta"),
        "watermark": tr("marca d'água do PDF (MINUTA, CONFIDENCIAL…): aviso (só avisa) ou topo (linha no começo)"),
        "attachments": tr("anexos guardados dentro do PDF: fora (só avisa) ou converter (entram no fim)"),
        "doc_revisions": tr(".doc antigo com alterações controladas: você confere o texto (o excluído pode vir junto)"),
        "struck": tr("o que fazer com o texto riscado (tachado) do original: manter (~~texto~~, padrão), tirar, "
                     "fim (vai para uma seção no fim, com a página), etiqueta ([riscado no original: …], "
                     "mais claro para IA) ou ignorar (texto comum)"),
    }
    for k in TABLE.values():
        if len(k.modes) == 1:
            ap.add_argument(k.flag, action="store_true", help=helps[k.id])
        else:
            ap.add_argument(k.flag, choices=k.modes, default=None, help=helps[k.id])


def cli_choices(args) -> dict[str, str]:
    """As escolhas dadas no comando: ``{tipo: modo}`` (só as que vieram)."""
    out = {}
    for k in TABLE.values():
        v = getattr(args, k.dest, None)
        if v is True:
            v = k.modes[0]
        if v:
            out[k.id] = v
    return out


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
    fields = fields_for(ok)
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


def blocked(result) -> dict | None:
    """O portão: o que é entregue enquanto falta decisão (o vermelho primeiro). None = liberado. Nada do texto
    do documento vai junto."""
    from .injection import needs_decision
    from .injection import waiting_answer as red_answer

    if needs_decision(result):
        return red_answer(result.injection)
    return waiting_answer(result) if pending(result) else None


def gate(result, choices: dict[str, str] | None = None, from_assistant: bool = False) -> dict | None:
    """Aplica as escolhas dadas (MCP: ``decisions``) e passa pelo portão. Com o vermelho sem decisão, nenhuma
    escolha amarela é aplicada."""
    from .injection import needs_decision

    if needs_decision(result):
        return blocked(result)
    errors = apply_choices(result, choices or {}, from_assistant=from_assistant)
    out = blocked(result)
    if errors:
        out = {**(out or waiting_answer(result)), "errors": errors}
    return out
