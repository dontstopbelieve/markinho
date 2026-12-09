# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 dontstopbelieve — Markinho
"""Ícones de traço fino do Lucide (licença ISC; alguns do Feather, MIT — resources/icons/LICENSE).

Um conjunto só, no mesmo tamanho e traço, na cor do texto (claro/escuro), em vez de emojis e ícones de estilos
diferentes. ``icon("save")`` → QIcon; ``pixmap("file-text", 48)`` → QPixmap. Cores semânticas só onde têm
significado (pronto, aviso, erro).
"""
from __future__ import annotations

from functools import lru_cache
from pathlib import Path

ICON_DIR = Path(__file__).resolve().parent / "resources" / "icons"
STROKE = "1.75"                     # traço um pouco mais fino que o padrão (2): mais discreto
OK, WARN, ERROR = "#2e7d32", "#b26a00", "#c62828"
OK_DARK, WARN_DARK, ERROR_DARK = "#66bb6a", "#f0b429", "#ef5350"


def names() -> list[str]:
    return sorted(p.stem for p in ICON_DIR.glob("*.svg"))


def svg(name: str, color: str) -> bytes:
    """O SVG do ícone com a cor e o traço do Markinho."""
    text = (ICON_DIR / f"{name}.svg").read_text(encoding="utf-8")
    text = text.replace('stroke="currentColor"', f'stroke="{color}"')
    text = text.replace('stroke-width="2"', f'stroke-width="{STROKE}"')
    return text.encode("utf-8")


def text_color() -> str:
    """Cor do texto do tema atual (o ícone acompanha o texto)."""
    from PySide6.QtGui import QGuiApplication, QPalette

    app = QGuiApplication.instance()
    return app.palette().color(QPalette.WindowText).name() if app else "#1f2328"


def is_dark() -> bool:
    from PySide6.QtGui import QGuiApplication, QPalette

    app = QGuiApplication.instance()
    return bool(app) and app.palette().color(QPalette.Window).lightness() < 128


def semantic(kind: str) -> str:
    """Cor para pronto/aviso/erro, mais clara no tema escuro."""
    dark = is_dark()
    return {"ok": OK_DARK if dark else OK, "warn": WARN_DARK if dark else WARN,
            "error": ERROR_DARK if dark else ERROR}[kind]


@lru_cache(maxsize=512)
def _pixmap(name: str, size: int, color: str, ratio: float):
    from PySide6.QtCore import QByteArray, Qt
    from PySide6.QtGui import QPainter, QPixmap
    from PySide6.QtSvg import QSvgRenderer

    px = max(1, round(size * ratio))
    pm = QPixmap(px, px)
    pm.fill(Qt.transparent)
    renderer = QSvgRenderer(QByteArray(svg(name, color)))
    painter = QPainter(pm)
    painter.setRenderHint(QPainter.Antialiasing)
    renderer.render(painter)
    painter.end()
    pm.setDevicePixelRatio(ratio)
    return pm


def pixmap(name: str, size: int = 18, color: str | None = None):
    from PySide6.QtGui import QGuiApplication

    app = QGuiApplication.instance()
    ratio = app.devicePixelRatio() if app else 1.0
    return _pixmap(name, size, color or text_color(), max(1.0, ratio))


def on_accent_color() -> str:
    """Cor do texto/ícone sobre o botão de destaque (azul) no tema em uso: branco ou quase preto."""
    from PySide6.QtGui import QGuiApplication, QPalette

    app = QGuiApplication.instance()
    return app.palette().color(QPalette.HighlightedText).name() if app else "#ffffff"


def muted_color() -> str:
    """Cor de texto apagado (ícones de botões desabilitados, ícone grande da área de soltar)."""
    return "#7d838c" if is_dark() else "#9aa0a8"


def icon(name: str, color: str | None = None):
    """QIcon nítido em 16/18/24/32 px (e no dobro, para telas de alta resolução); desabilitado = cor apagada."""
    from PySide6.QtGui import QIcon

    ic = QIcon()
    c, off = color or text_color(), muted_color()
    for size in (16, 18, 24, 32):
        for ratio in (1.0, 2.0):
            ic.addPixmap(_pixmap(name, size, c, ratio), QIcon.Normal)
            ic.addPixmap(_pixmap(name, size, off, ratio), QIcon.Disabled)
    return ic
