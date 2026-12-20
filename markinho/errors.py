# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 dontstopbelieve — Markinho
"""Erros mapeados: cada falha conhecida tem um código fixo, a mensagem e “o que fazer”.

O código não muda entre versões nem entre idiomas (a IA e os scripts decidem por ele, nunca pelo texto); a
mensagem e a dica seguem o idioma da interface. Aparecem na janela, no ``--json`` do terminal e no MCP.
"""
from __future__ import annotations

from typing import Any

from .i18n import tr

UNKNOWN = "erro_inesperado"


class CodedError(RuntimeError):
    """Erro de um motor ou do núcleo que já sabe o próprio código (continua sendo um RuntimeError)."""

    def __init__(self, code: str, message: str) -> None:
        super().__init__(message)
        self.code = code


def hints() -> dict[str, str]:
    """O que fazer, por código (no idioma da interface)."""
    return {
        "cancelado": tr("Nada a fazer: a conversão foi interrompida por você."),
        "arquivo_nao_encontrado": tr("Confira se o arquivo não foi movido, renomeado ou apagado e adicione-o de novo."),
        "formato_nao_suportado": tr("Confira a lista de formatos no guia (F1) ou escolha outro motor em "
                                    "Configurações › Motor."),
        "arquivo_recusado_seguranca": tr("O arquivo parece malicioso ou grande demais para abrir com segurança. Se "
                                         "você confia nele, extraia o conteúdo e converta as partes."),
        "motor_nao_instalado": tr("Use o motor Automático ou instale o componente indicado na mensagem."),
        "pdf_com_senha": tr("Digite a senha quando a janela pedir (ou use --senha no terminal). Sem a senha: abra o "
                            "PDF e salve uma cópia sem proteção (Imprimir › Salvar como PDF)."),
        "pdf_escaneado": tr("Use o motor Automático ou o Nativo, que leem páginas escaneadas com OCR."),
        "arquivo_danificado": tr("Abra o arquivo no programa de origem, use “Salvar como” e converta a cópia; ou "
                                 "tente outro motor em Configurações › Motor."),
        "paginas_invalidas": tr("Escreva páginas e intervalos assim: 1-3,5,8."),
        "tempo_esgotado": tr("Converta menos páginas por vez ou use o modo Rápido."),
        "memoria_insuficiente": tr("Feche outros programas, converta menos páginas por vez ou escolha “Econômico” "
                                   "em Uso do computador."),
        "sem_permissao": tr("Escolha outra pasta de saída ou feche o arquivo, se estiver aberto em outro programa."),
        "disco_cheio": tr("Libere espaço no disco ou escolha outra pasta de saída."),
        "saida_invalida": tr("Escolha outro nome ou outra pasta de saída: a saída não pode ser o arquivo de entrada nem "
                             "algo que não seja um arquivo comum."),
        "falha_na_exportacao": tr("Tente outro formato ou escolha “Exportador: Nativo (sem Pandoc)” na janela de "
                                  "exportação."),
        "falha_no_motor": tr("Tente outro motor em Configurações › Motor. Se continuar, envie o relatório de erro "
                             "(Ajuda › Relatório de erro)."),
        UNKNOWN: tr("Tente de novo. Se continuar, envie o relatório de erro (Ajuda › Relatório de erro)."),
    }


CODES = tuple(hints())


def reasons() -> dict[str, str]:
    """O motivo em poucas palavras, no idioma da interface (o texto da biblioteca vem em inglês)."""
    return {
        "arquivo_danificado": tr("o arquivo parece danificado ou não é do tipo que a extensão indica"),
        "pdf_com_senha": tr("o PDF está protegido por senha"),
        "memoria_insuficiente": tr("faltou memória no computador"),
        "tempo_esgotado": tr("a conversão passou do tempo limite"),
        "sem_permissao": tr("sem permissão para ler ou gravar o arquivo"),
        "arquivo_nao_encontrado": tr("arquivo não encontrado"),
    }


def os_reason(exc: OSError) -> str:
    """Erro do sistema (gravar, ler, apagar) no idioma da interface; sem tradução conhecida, o texto do sistema."""
    import errno

    table = {
        errno.EEXIST: tr("já existe um arquivo ou pasta com esse nome"),
        errno.ENOENT: tr("a pasta ou o arquivo não existe"),
        errno.EACCES: tr("sem permissão"),
        errno.EPERM: tr("sem permissão"),
        errno.EROFS: tr("o local é somente leitura"),
        errno.ENOSPC: tr("o disco está cheio"),
        errno.EISDIR: tr("o destino é uma pasta, não um arquivo"),
        errno.ENOTDIR: tr("um dos nomes do caminho não é uma pasta"),
        errno.ENAMETOOLONG: tr("o nome do arquivo ou o caminho é longo demais"),
        errno.EBUSY: tr("o arquivo está em uso por outro programa"),
        errno.EMFILE: tr("arquivos abertos demais"),
        errno.ENOTEMPTY: tr("a pasta não está vazia"),
    }
    if getattr(exc, "winerror", None) == 32:                       # Windows: arquivo aberto em outro programa
        return tr("o arquivo está em uso por outro programa")
    return table.get(exc.errno) or exc.strerror or str(exc)


def reason(exc: BaseException, code: str) -> str:
    """Motivo no idioma da interface; sem tradução conhecida, o texto original da biblioteca."""
    if isinstance(exc, OSError) and exc.errno:
        return os_reason(exc)
    return reasons().get(code) or str(exc)

# pistas no texto de erros de bibliotecas (inglês e português), na ordem em que são testadas
_MARKERS = (
    ("pdf_com_senha", ("password", "senha", "encrypted", "criptograf")),
    ("arquivo_danificado", ("eof marker", "unexpected eof", "badzipfile", "not a zip", "pdfreaderror",
                            "corrupt", "damaged", "danificad", "no relationship", "truncated",
                            "cannot identify image", "invalid pdf", "xref", "malformed", "package not found",
                            "not a word file", "unsupported format", "no /root object", "really a pdf")),
    ("tempo_esgotado", ("timeout", "timed out", "tempo esgotado")),
)


def code_of(exc: BaseException | None) -> str:
    """Código do erro: o que a exceção já traz, senão o tipo dela, senão pistas no texto."""
    if exc is None:
        return UNKNOWN
    code = getattr(exc, "code", None)
    if isinstance(code, str) and code in CODES:
        return code
    return guess(exc)


def guess(exc: BaseException | None) -> str:
    """Código pelo tipo da exceção e por pistas no texto (sem ler ``exc.code``)."""
    if exc is None:
        return UNKNOWN
    code = exc.__dict__.get("code") if hasattr(exc, "__dict__") else None
    code = code if isinstance(code, str) else getattr(type(exc), "code", None)   # CodedError / OcrTimeout
    if isinstance(code, str) and code in CODES:
        return code
    if isinstance(exc, MemoryError):
        return "memoria_insuficiente"
    if isinstance(exc, PermissionError):
        return "sem_permissao"
    if isinstance(exc, FileNotFoundError):
        return "arquivo_nao_encontrado"
    text = f"{type(exc).__name__} {exc}".lower()
    for c, keys in _MARKERS:
        if any(k in text for k in keys):
            return c
    return UNKNOWN


def classify(exc: BaseException, default: str = "falha_no_motor") -> str:
    """Como code_of, mas um erro sem pista vira ``default`` (falha de um motor, por exemplo)."""
    c = code_of(exc)
    return default if c == UNKNOWN else c


def hint(code: str) -> str:
    return hints().get(code, hints()[UNKNOWN])


def user_text(exc: BaseException) -> str:
    """Mensagem para a pessoa: o erro e, na linha de baixo, o que fazer."""
    code = code_of(exc)
    if code == "cancelado":
        return str(exc)
    return f"{exc}\n{tr('O que fazer:')} {hint(code)}"


def to_json(exc: BaseException) -> dict[str, Any]:
    """Para o --json e o MCP: código fixo, mensagem e dica."""
    code = code_of(exc)
    return {"code": code, "message": str(exc), "hint": hint(code)}
