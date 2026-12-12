# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 dontstopbelieve — Markinho
"""O que vem no Markinho instalado (instalador único desde 12/12/2026).

Antes havia duas edições (PADRÃO e COMPLETA). Agora há um instalador só, com o código do Docling dentro; os modelos
do Docling vêm no pacote extra “IA de layout”. O instalador grava ``resources/edition.txt`` na hora do build (marca
de “instalado”); rodando pelo código-fonte, o Markinho informa o que estiver instalado.

O Markinho é software livre (AGPL-3.0). Os componentes incluídos têm licenças permissivas
(MIT, BSD, Apache, LGPL…; veja THIRD_PARTY_LICENSES.md).
"""
from __future__ import annotations

from .i18n import tr

from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class Edition:
    id: str
    name: str
    summary: str
    features: tuple[str, ...]


_BASE = (
    tr("Motor nativo: PDF (títulos, tabelas, colunas, código, imagens), Word, Excel, PowerPoint, HTML, EPUB, CSV…"),
    tr("AnyDoc: Word/Excel/PowerPoint antigos (.doc, .xls, .ppt), OpenDocument (.odt/.ods/.odp) e RTF"),
    tr("Correção de caracteres, imagens (pasta/base64), frontmatter e perfis de saída"),
    tr("Anonimização de dados pessoais (CPF, nomes, endereços, e-mails…), com aviso do que ainda identifica"),
    tr("Só as tabelas para Excel/CSV, comparar duas versões, dividir e juntar documentos"),
    tr("Guia de uso com busca (F1), em português, inglês e espanhol"),
    tr("Exportação para DOCX, PDF, HTML e TXT"),
    tr("Pedaços para RAG/IA (JSON/JSONL) com títulos, página e origem"),
    tr("Descrição de imagens com IA local (se o Ollama estiver instalado)"),
    tr("Servidor MCP local: Claude Desktop, Cursor e VS Code convertem arquivos pelo Markinho (só pastas autorizadas)"),
    tr("Pandoc: ~35 formatos de entrada (ODT, RTF, LaTeX, RST, Jupyter…) e 21 de exportação"),
    tr("OCR local para escaneados, fotos e prints: Tesseract e PP-OCR (letra miúda), com o idioma "
       "reconhecido sozinho (português e inglês; outros idiomas com o pacote extra)"),
)
MARKINHO = Edition("markinho", "Markinho", tr("Tudo para o dia a dia, inclusive escaneados (OCR); IA de layout com o "
                                              "pacote extra."),
                   _BASE + (tr("Docling: IA de layout (ordem de leitura, tabelas complexas, fórmulas), com o pacote "
                               "extra “IA de layout”"),))
EDITIONS = {MARKINHO.id: MARKINHO}

# recurso que depende de um pacote extra → mensagem de onde instalar
_PACK_OF = {"docling": "layout"}


def _marker() -> Path:
    return Path(__file__).resolve().parent / "resources" / "edition.txt"


def current() -> Edition | None:
    """O programa instalado (qualquer marca gravada pelo build), ou None quando roda pelo código-fonte."""
    try:
        return MARKINHO if _marker().read_text(encoding="utf-8").strip() else None
    except OSError:
        return None


def label() -> str:
    return tr("programa instalado") if current() else tr("código-fonte")


def upgrade_hint(feature: str) -> str:
    """Mensagem para um recurso que falta no programa instalado (vazio = nada a sugerir)."""
    pid = _PACK_OF.get(feature)
    if pid is None or current() is None:
        return ""
    from .packs import PACKS_BY_ID

    return tr("Instale o pacote extra “{0}” em Ferramentas › Pacotes extras.").format(PACKS_BY_ID[pid].name)
