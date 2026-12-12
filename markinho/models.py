# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 dontstopbelieve — Markinho
"""Modelos de IA para uso 100% offline.

O Markinho não baixa modelos: eles vêm só de dois lugares, ambos conferidos na montagem do instalador:

1. Embutidos no instalador (PP-OCR, tabelas; versões antigas traziam o Docling), na pasta do programa (`bundled_models_dir()`).
2. Pacotes extras oficiais, conferidos pelo SHA-256 gravado no programa e instalados em `models_dir()`.

Não há variável de ambiente nem botão para apontar outra pasta ou baixar outros modelos (decidido em 12/12/2026:
o usuário não dá ordem para o Markinho mudar o próprio funcionamento). A montagem baixa com
`packaging/baixar_modelos.py`, que não vai nos instaladores.
"""
from __future__ import annotations

from .i18n import tr

import os
import sys
from pathlib import Path


def user_data_dir() -> Path:
    if sys.platform == "win32":
        base = Path(os.environ.get("LOCALAPPDATA") or Path.home() / "AppData" / "Local")
        return base / "Markinho"
    if sys.platform == "darwin":
        return Path.home() / "Library" / "Application Support" / "Markinho"
    return Path(os.environ.get("XDG_DATA_HOME") or Path.home() / ".local" / "share") / "markinho"


def bundled_models_dir() -> Path | None:
    """Modelos que vêm junto do programa (versões antigas da COMPLETA ou modo portátil): somente leitura."""
    if getattr(sys, "frozen", False):
        exe = Path(sys.executable).parent
        # no macOS os modelos ficam em Markinho.app/Contents/Resources (a pasta MacOS é só para programas)
        for folder in (exe / "models", exe.parent / "Resources" / "models"):
            if folder.is_dir():
                return folder
    return None


def models_dir() -> Path:
    """Pasta do usuário onde ficam os pacotes extras instalados (conferidos pelo SHA-256)."""
    return user_data_dir() / "models"


def docling_artifacts() -> Path | None:
    """Pasta com os modelos do Docling (embutidos ou de pacotes extras), se houver."""
    from .packs import merged_docling_dir

    return merged_docling_dir()


def setup_environment() -> None:
    """Faz as bibliotecas de IA guardarem/procurarem modelos na pasta do Markinho."""
    root = models_dir()
    os.environ.setdefault("HF_HOME", str(root / "huggingface"))     # Docling, EasyOCR via HF Hub
    os.environ.setdefault("MODEL_CACHE_DIR", str(root / "datalab"))  # Marker / Surya
    os.environ.setdefault("EASYOCR_MODULE_PATH", str(root / "easyocr"))


def status() -> dict[str, str]:
    out = {}
    for name, sub in (("docling", "docling"), ("marker", "datalab")):
        p = (docling_artifacts() or models_dir() / sub) if name == "docling" else models_dir() / sub
        if p.is_dir() and any(p.rglob("*")):
            size = sum(f.stat().st_size for f in p.rglob("*") if f.is_file())
            out[name] = tr('instalados ({0:.0f} MB) em {1}').format(size / 1e6, p)
        else:
            out[name] = tr("não instalados")
    return out
