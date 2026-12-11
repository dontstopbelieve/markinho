# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 dontstopbelieve — Markinho
"""Selo do que só a janela do Markinho decide (pastas do MCP em ``mcp.json``, decisões de alerta em
``alertas.json``): HMAC-SHA256 com a chave ``mcp.key``, que só o usuário lê. Arquivo mexido por fora → o selo não
confere e vale como se nada tivesse sido decidido. **Nada entra no Markinho, só sai.**"""
from __future__ import annotations

import contextlib
import hashlib
import hmac
import os
from pathlib import Path


def data_dir() -> Path:
    """Pasta de dados do Markinho, onde ficam a chave e os arquivos selados."""
    from .models import user_data_dir

    return user_data_dir()


def key_path() -> Path:
    return data_dir() / "mcp.key"


def key(create: bool = False) -> bytes:
    """Chave do selo. ``create`` só a janela usa: é o usuário quem decide. Sem chave válida → ``b""``."""
    import secrets

    kp = key_path()
    try:
        k = kp.read_bytes()
    except OSError:
        k = b""
    if len(k) < 32 and create:
        kp.parent.mkdir(parents=True, exist_ok=True)
        k = secrets.token_hex(32).encode("ascii")
        kp.write_bytes(k)
        with contextlib.suppress(OSError):
            os.chmod(kp, 0o600)
    return k if len(k) >= 32 else b""


def sign(k: bytes, text: str) -> str:
    return hmac.new(k, text.encode("utf-8"), hashlib.sha256).hexdigest()


def verify(k: bytes, text: str, seal: object) -> bool:
    """Confere o selo (comparação em tempo constante); sem chave nunca confere."""
    return bool(k) and hmac.compare_digest(str(seal or ""), sign(k, text))
