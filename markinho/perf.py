# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 dontstopbelieve — Markinho
"""Quanto do computador o Markinho usa ao mesmo tempo.

O OCR de páginas escaneadas roda num **grupo único de trabalhadores** para o programa inteiro: várias conversões
ao mesmo tempo dividem os mesmos núcleos, em vez de multiplicar o uso. O padrão deixa um núcleo livre para a
janela e para o resto do computador. ``MARKINHO_WORKERS`` (ou ``set_workers``) muda o limite.
"""
from __future__ import annotations

import os
import threading
from concurrent.futures import ThreadPoolExecutor

_LOCK = threading.Lock()
_POOL: ThreadPoolExecutor | None = None
_POOL_SIZE = 0
_CHOSEN: int | None = None          # escolhido pela pessoa (None = automático)


def cpu_count() -> int:
    return max(1, os.cpu_count() or 1)


def default_workers() -> int:
    """Automático: todos os núcleos menos um (no mínimo 1)."""
    return max(1, cpu_count() - 1)


def workers() -> int:
    """Quantas páginas de OCR ao mesmo tempo: escolha da pessoa > MARKINHO_WORKERS > automático."""
    if _CHOSEN:
        return _CHOSEN
    env = os.environ.get("MARKINHO_WORKERS", "").strip()
    if env.isdigit() and int(env) > 0:
        return min(int(env), 64)
    return default_workers()


def set_workers(n: int | None) -> None:
    """Muda o limite (None ou 0 = automático). Vale para as próximas páginas; as em andamento terminam."""
    global _CHOSEN
    _CHOSEN = max(1, min(int(n), 64)) if n else None


def ocr_pool() -> ThreadPoolExecutor:
    """O grupo único de trabalhadores do OCR (refeito se o limite mudou)."""
    global _POOL, _POOL_SIZE
    size = workers()
    with _LOCK:
        if _POOL is None or _POOL_SIZE != size:
            old = _POOL
            _POOL = ThreadPoolExecutor(max_workers=size, thread_name_prefix="markinho-ocr")
            _POOL_SIZE = size
            if old is not None:
                old.shutdown(wait=False)          # o que já estava nele termina normalmente
        return _POOL


def submit(fn, *args):
    """Manda um trabalho ao grupo levando o contexto da conversão (opções, avisos, parar)."""
    import contextvars

    ctx = contextvars.copy_context()
    return ocr_pool().submit(ctx.run, fn, *args)
