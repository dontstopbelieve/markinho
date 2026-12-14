# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 dontstopbelieve — Markinho
"""Site do GitHub Pages (docs/): página inicial com selos, faixa de números e mosaico de recursos nos três idiomas,
e as páginas geradas em dia com o gerador (packaging/vitrine/site.py)."""
import importlib.util
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
_spec = importlib.util.spec_from_file_location("vitrine_site", ROOT / "packaging" / "vitrine" / "site.py")
site = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(site)


@pytest.mark.parametrize("lang", ["en", "pt", "es"])
def test_inicial_tem_selos_numeros_e_mosaico(lang):
    h = site.HOME[lang]
    page = site.home_page(lang)
    assert len(h["pills"]) == 3 and page.count('class="pills"') == 1
    assert len(h["stats"]) == 4 and page.count("<li><b>") == 4
    cards = sum(len(c) for _, c in h["bento"])
    assert page.count('class="bcard"') == cards == 12
    assert page.count("<svg") >= cards                      # um ícone por cartão (SVG nosso, sem emoji)
    assert not any(ch in page for ch in "📄🔍📊🛡🤖🔐🚩👁📏🎛⚖")
    assert page.count("<details><summary>" + h["more_label"]) == cards     # texto completo continua na página


@pytest.mark.parametrize("lang", ["en", "pt", "es"])
def test_cartoes_apontam_para_textos_que_existem(lang):
    h = site.HOME[lang]
    for _, cards in h["bento"]:
        for icon, kind, i, short in cards:
            assert icon in site._SVG and short
            assert i < len({"f": h["features"], "u": h["unique"]}[kind])


def test_sem_promessa_de_nada_sai_nos_numeros():
    # regra 2 do projeto: nos textos públicos, nunca “0 uploads”/“nada sai”; só “funciona sem internet”
    for lang in ("en", "pt", "es"):
        txt = " ".join(t for _, t in site.HOME[lang]["stats"]).lower()
        assert "upload" not in txt and "carga" not in txt


@pytest.mark.parametrize("lang", ["en", "pt", "es"])
def test_docs_em_dia_com_o_gerador(lang):
    f = ROOT / "docs" / site.PREFIX[lang] / "index.html"
    assert f.read_text(encoding="utf-8") == site.home_page(lang), "rode: python packaging/vitrine/site.py"
    assert site.CSS == (ROOT / "docs" / "assets" / "site.css").read_text(encoding="utf-8")
