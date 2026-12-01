# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 dontstopbelieve — Markinho
"""Ícones Lucide (ISC/MIT) no lugar de emojis: arquivos e licença presentes, cor do tema, estado desabilitado,
e nenhum emoji colorido nos botões e rótulos das janelas."""
import re
from pathlib import Path

from markinho import icons

ROOT = Path(__file__).resolve().parent.parent
EMOJI = re.compile(r"[\U0001F300-\U0001FAFF✨❤⤴⤵＋]")


def test_icones_e_licenca_presentes():
    assert {"save", "copy", "bot", "lock", "file-text", "circle-check", "lightbulb"} <= set(icons.names())
    lic = (icons.ICON_DIR / "LICENSE").read_text(encoding="utf-8")
    assert "ISC License" in lic and "Feather" in lic
    assert (ROOT / "licenses" / "Lucide-ISC.txt").read_text(encoding="utf-8") == lic
    assert "Lucide" in (ROOT / "THIRD_PARTY_LICENSES.md").read_text(encoding="utf-8")


def test_cor_e_traco_trocados():
    data = icons.svg("save", "#123456").decode()
    assert 'stroke="#123456"' in data and "currentColor" not in data and f'stroke-width="{icons.STROKE}"' in data


def test_icone_nitido_e_desabilitado():
    from PySide6.QtGui import QIcon

    ic = icons.icon("save", "#000000")
    assert not ic.isNull()
    normal = ic.pixmap(18, QIcon.Normal).toImage()
    off = ic.pixmap(18, QIcon.Disabled).toImage()
    assert normal != off                                 # desabilitado = cor apagada, não some
    assert not icons.pixmap("file-text", 48).isNull()
    assert icons.semantic("ok") and icons.muted_color().startswith("#")


def test_sem_emoji_colorido_nas_janelas():
    for name in ("gui.py", "gui_simple.py", "gui_tools.py"):
        text = (ROOT / "markinho" / name).read_text(encoding="utf-8")
        found = [ln.strip()[:80] for ln in text.splitlines() if EMOJI.search(ln) and not ln.lstrip().startswith("#")]
        assert not found, (name, found)


def test_creditos_do_lucide_e_unslop():
    from markinho.credits import INCLUDED, INSPIRED_BY

    assert any("Lucide" in c.name for c in INCLUDED)
    assert any(c.name == "unslop" for c in INSPIRED_BY)
