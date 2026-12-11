# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 dontstopbelieve — Markinho
"""Aparência e acessibilidade: modelo da janela, tema, fonte, tamanho e espaçamento das letras.

- **Modelo** (``ui/template``): ``central`` (padrão: menu lateral, faixa de informações no alto, cartão do
  resultado e rodapé do lote) ou ``classico`` (a janela de antes: barra de ferramentas e etapas).
- **Tema** (``theme``): do sistema, claro ou escuro — vale para qualquer modelo.
- **Fonte** (``ui/font``): a do sistema ou uma das fontes livres que acompanham o programa (licença SIL OFL 1.1):
  Atkinson Hyperlegible (letras fáceis de distinguir, do Braille Institute), OpenDyslexic (para quem tem
  dislexia) e JetBrains Mono (letras de mesma largura; também usada nos rótulos do modelo Central).
- **Tamanho** (``ui/font_scale``, 80–200%) e **espaçamento entre as letras** (``ui/letter_spacing``, 0–30%):
  valem para a janela inteira, em qualquer modelo e tema.

Nada aqui muda o que os leitores de tela (NVDA, Narrador, VoiceOver, Orca) recebem: os nomes acessíveis
ficam nos próprios botões, e o tamanho e o espaçamento são só desenho.
"""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from .i18n import tr

FONTS_DIR = Path(__file__).parent / "resources" / "fonts"

TEMPLATES = ("central", "classico")
THEMES = ("system", "light", "dark", "contrast")
FONTS = ("system", "atkinson", "opendyslexic", "jetbrains")
FONT_FILES = {
    "atkinson": ("AtkinsonHyperlegible-Regular.ttf", "AtkinsonHyperlegible-Bold.ttf"),
    "opendyslexic": ("OpenDyslexic-Regular.otf", "OpenDyslexic-Bold.otf"),
    "jetbrains": ("JetBrainsMono-Regular.ttf", "JetBrainsMono-Bold.ttf"),
}
SCALE_MIN, SCALE_MAX = 80, 200
SPACING_MAX = 30

# Cores do modelo Central (mesmas chaves das cores do Clássico em gui_simple.LIGHT/DARK).
CENTRAL_DARK = {"bg": "#0a0e13", "card": "#10161d", "line": "#1d2731", "text": "#d6dee6", "muted": "#909fae",
                "blue": "#4fc3f7", "blue2": "#29a8e0", "sel": "#16303f", "ok": "#3ddc84", "hover": "#152029",
                "warn_bg": "#2a2110", "warn_line": "#ffb020", "warn_text": "#ffe2a8", "drop": "#52677a",
                "on_blue": "#06121a", "panel": "#121a22"}
CENTRAL_LIGHT = {"bg": "#f3f5f7", "card": "#ffffff", "line": "#dde3e9", "text": "#1b2530", "muted": "#566370",
                 "blue": "#0269a8", "blue2": "#01579b", "sel": "#e1f0fa", "ok": "#1a7040", "hover": "#eef4f8",
                 "warn_bg": "#fff4dc", "warn_line": "#c77700", "warn_text": "#3d2a00", "drop": "#7d8b98",
                 "on_blue": "#ffffff", "panel": "#f8fafb"}
# Alto contraste (nos dois modelos): preto, branco e amarelo; contornos brancos para ver onde cada coisa termina.
HIGH_CONTRAST = {"bg": "#000000", "card": "#000000", "line": "#ffffff", "text": "#ffffff", "muted": "#e0e0e0",
                 "blue": "#ffff00", "blue2": "#ffd400", "sel": "#1a1a66", "ok": "#7CFC00", "hover": "#262626",
                 "warn_bg": "#000000", "warn_line": "#ffff00", "warn_text": "#ffff00", "drop": "#ffffff",
                 "on_blue": "#000000", "panel": "#000000"}


def primary_colors(theme: str) -> tuple[str, str, str]:
    """(fundo, texto e ícone, fundo ao passar o mouse) do botão de destaque da barra do modelo Clássico."""
    if theme == "contrast":
        return HIGH_CONTRAST["blue"], HIGH_CONTRAST["on_blue"], HIGH_CONTRAST["blue2"]
    return "#1565C0", "#ffffff", "#0D47A1"


def template_label(key: str) -> str:
    return {"central": tr("Central (padrão)"), "classico": tr("Clássico")}.get(key, key)


def theme_label(key: str) -> str:
    return {"system": tr("Do sistema"), "light": tr("Claro"), "dark": tr("Escuro"),
            "contrast": tr("Alto contraste")}.get(key, key)


def font_label(key: str) -> str:
    return {"system": tr("Do sistema"), "atkinson": tr("Atkinson Hyperlegible (letras fáceis de distinguir)"),
            "opendyslexic": tr("OpenDyslexic (para dislexia)"),
            "jetbrains": tr("JetBrains Mono (letras de mesma largura)")}.get(key, key)


def _clamp(value, low: int, high: int, default: int) -> int:
    try:
        return max(low, min(high, int(float(value))))
    except (TypeError, ValueError):
        return default


@dataclass
class Look:
    template: str = "central"
    theme: str = "system"
    font: str = "system"
    scale: int = 100
    spacing: int = 0

    @classmethod
    def load(cls, settings) -> "Look":
        """Lê das configurações, consertando valores estranhos (arquivo mexido, versão antiga)."""
        def val(key, default):
            v = settings.value(key, default)
            return default if v is None else v

        t = str(val("ui/template", "central"))
        th = str(val("theme", "system"))
        f = str(val("ui/font", "system"))
        return cls(template=t if t in TEMPLATES else "central", theme=th if th in THEMES else "system",
                   font=f if f in FONTS else "system",
                   scale=_clamp(val("ui/font_scale", 100), SCALE_MIN, SCALE_MAX, 100),
                   spacing=_clamp(val("ui/letter_spacing", 0), 0, SPACING_MAX, 0))

    def save(self, settings) -> None:
        settings.setValue("ui/template", self.template)
        settings.setValue("theme", self.theme)
        settings.setValue("ui/font", self.font)
        settings.setValue("ui/font_scale", int(self.scale))
        settings.setValue("ui/letter_spacing", int(self.spacing))


DEFAULT = Look()

_families: dict[str, str] = {}
_base_point: list[float] = []


def register_fonts() -> dict[str, str]:
    """Registra as fontes que acompanham o programa (só para o Markinho, nada é instalado no sistema).
    Devolve {chave: nome da família}; fonte que falhar ao carregar simplesmente não aparece."""
    if _families:
        return dict(_families)
    from PySide6.QtGui import QFontDatabase

    for key, files in FONT_FILES.items():
        for name in files:
            path = FONTS_DIR / name
            if not path.is_file():
                continue
            fid = QFontDatabase.addApplicationFont(str(path))
            fams = QFontDatabase.applicationFontFamilies(fid) if fid >= 0 else []
            if fams:
                _families.setdefault(key, fams[0])
    return dict(_families)


def family(key: str) -> str | None:
    """Família registrada para a chave (None = fonte do sistema ou não carregou)."""
    return register_fonts().get(key) if key != "system" else None


def mono_family() -> str:
    return family("jetbrains") or "monospace"


def available_fonts() -> list[str]:
    """Chaves das fontes que dá para escolher agora (a do sistema sempre)."""
    fams = register_fonts()
    return [k for k in FONTS if k == "system" or k in fams]


def is_dark(theme: str) -> bool:
    if theme in ("dark", "contrast"):
        return True
    if theme == "light":
        return False
    try:
        from PySide6.QtCore import Qt
        from PySide6.QtGui import QGuiApplication

        return QGuiApplication.styleHints().colorScheme() == Qt.ColorScheme.Dark
    except (AttributeError, RuntimeError):
        return False


def colors(template: str, dark: bool, contrast: bool = False) -> dict[str, str]:
    from .gui_simple import DARK, LIGHT

    if contrast:
        return dict(HIGH_CONTRAST)
    if template == "central":
        return CENTRAL_DARK if dark else CENTRAL_LIGHT
    c = dict(DARK if dark else LIGHT)
    c.setdefault("on_blue", "#ffffff")
    c.setdefault("panel", c["card"])
    return c


def palette(template: str, dark: bool, app, contrast: bool = False):
    """Paleta do Fusion para o modelo e o tema (o Clássico usa exatamente as cores de antes)."""
    from PySide6.QtGui import QColor, QPalette

    if template == "classico" and not contrast:
        if not dark:
            p = app.style().standardPalette()
            p.setColor(QPalette.PlaceholderText, QColor(85, 85, 85))
            p.setColor(QPalette.Mid, QColor(70, 70, 70))
            p.setColor(QPalette.Link, QColor(21, 101, 192))
            return p
        from .gui_simple import DARK

        DARK_BLUE, DARK_ON_BLUE = DARK["blue"], DARK["on_blue"]
        p = QPalette()
        bg, base, text, mid = QColor(37, 37, 38), QColor(30, 30, 30), QColor(225, 225, 225), QColor(128, 128, 128)
        roles = [(QPalette.Window, bg), (QPalette.WindowText, text), (QPalette.Base, base),
                 (QPalette.AlternateBase, QColor(45, 45, 48)), (QPalette.ToolTipBase, bg),
                 (QPalette.ToolTipText, text), (QPalette.Text, text), (QPalette.Button, QColor(50, 50, 52)),
                 (QPalette.ButtonText, text), (QPalette.BrightText, QColor(255, 80, 80)),
                 (QPalette.Highlight, QColor(DARK_BLUE)), (QPalette.HighlightedText, QColor(DARK_ON_BLUE)),
                 (QPalette.Link, QColor(110, 168, 255)), (QPalette.PlaceholderText, mid), (QPalette.Mid, mid)]
        disabled = QColor(110, 110, 110)
    else:
        c = colors(template, dark, contrast)
        p = QPalette()
        roles = [(QPalette.Window, QColor(c["bg"])), (QPalette.WindowText, QColor(c["text"])),
                 (QPalette.Base, QColor(c["card"])), (QPalette.AlternateBase, QColor(c["panel"])),
                 (QPalette.ToolTipBase, QColor(c["card"])), (QPalette.ToolTipText, QColor(c["text"])),
                 (QPalette.Text, QColor(c["text"])), (QPalette.Button, QColor(c["card"])),
                 (QPalette.ButtonText, QColor(c["text"])), (QPalette.BrightText, QColor("#ff5050")),
                 (QPalette.Highlight, QColor(c["blue"])), (QPalette.HighlightedText, QColor(c["on_blue"])),
                 (QPalette.Link, QColor(c["blue"])), (QPalette.PlaceholderText, QColor(c["muted"])),
                 (QPalette.Mid, QColor(c["muted"])), (QPalette.Light, QColor(c["line"])),
                 (QPalette.Midlight, QColor(c["line"])), (QPalette.Dark, QColor(c["line"]))]
        disabled = QColor(c["muted"])
    for role, color in roles:
        p.setColor(role, color)
    for role in (QPalette.Text, QPalette.ButtonText, QPalette.WindowText):
        p.setColor(QPalette.Disabled, role, disabled)
    return p


def app_font(look: Look, base_point: float):
    """Fonte da janela: família escolhida, tamanho proporcional e espaçamento entre as letras."""
    from PySide6.QtGui import QFont, QGuiApplication

    f = QFont(QGuiApplication.font())
    f.setFamily(family(look.font) or _system_family())
    f.setPointSizeF(max(6.0, base_point * look.scale / 100))
    f.setLetterSpacing(QFont.PercentageSpacing, 100 + look.spacing)
    return f


_sys_family: list[str] = []


def _system_family() -> str:
    if not _sys_family:
        from PySide6.QtGui import QGuiApplication

        _sys_family.append(QGuiApplication.font().family())
    return _sys_family[0]


def apply(look: Look, app=None) -> None:
    """Aplica modelo, tema, fonte, tamanho e espaçamento na janela inteira (na hora, sem reabrir)."""
    from PySide6.QtWidgets import QApplication

    app = app or QApplication.instance()
    if app is None:
        return
    from .gui_simple import stylesheet

    register_fonts()
    _system_family()
    if not _base_point:                    # tamanho original do sistema: a escala não se acumula
        _base_point.append(app.font().pointSizeF() if app.font().pointSizeF() > 0 else 10.0)
    dark, contrast = is_dark(look.theme), look.theme == "contrast"
    app.setPalette(palette(look.template, dark, app, contrast))
    app.setFont(app_font(look, _base_point[0]))
    app.setStyleSheet(stylesheet(dark, template=look.template, scale=look.scale, mono=mono_family(),
                                 contrast=contrast))
    app.setProperty("markinho_template", look.template)


def current_template(app=None) -> str:
    from PySide6.QtWidgets import QApplication

    app = app or QApplication.instance()
    t = app.property("markinho_template") if app is not None else None
    return t if t in TEMPLATES else "central"
