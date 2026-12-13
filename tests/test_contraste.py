# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 dontstopbelieve
"""Contraste das cores da janela (WCAG 2.1, mínimo AA = 4,5:1 para texto) nos três temas.

Ideia de conferir o contraste automaticamente vem do verificador do formato DESIGN.md (Google, Apache-2.0);
o cálculo aqui é nosso."""
import pytest

from markinho import appearance

TEMAS = {"claro": appearance.CENTRAL_LIGHT, "escuro": appearance.CENTRAL_DARK, "alto contraste": appearance.HIGH_CONTRAST}

# (cor do texto, fundos em que ele aparece)
PARES = [
    ("text", ("bg", "card", "panel", "sel", "hover")),
    ("muted", ("bg", "card", "panel")),
    ("on_blue", ("blue", "blue2")),
    ("ok", ("bg", "card")),
    ("warn_text", ("warn_bg",)),
]


def _lum(cor: str) -> float:
    def lin(v: float) -> float:
        return v / 12.92 if v <= 0.03928 else ((v + 0.055) / 1.055) ** 2.4

    r, g, b = (int(cor[i:i + 2], 16) / 255 for i in (1, 3, 5))
    return 0.2126 * lin(r) + 0.7152 * lin(g) + 0.0722 * lin(b)


def contraste(a: str, b: str) -> float:
    la, lb = sorted((_lum(a), _lum(b)), reverse=True)
    return (la + 0.05) / (lb + 0.05)


def test_calculo_do_contraste():
    assert contraste("#000000", "#ffffff") == pytest.approx(21.0)
    assert contraste("#777777", "#777777") == pytest.approx(1.0)


@pytest.mark.parametrize("tema", TEMAS)
@pytest.mark.parametrize("texto,fundos", PARES)
def test_texto_legivel(tema, texto, fundos):
    cores = TEMAS[tema]
    for f in fundos:
        c = contraste(cores[texto], cores[f])
        assert c >= 4.5, f"tema {tema}: {texto} sobre {f} = {c:.2f}:1 (mínimo 4,5:1)"
