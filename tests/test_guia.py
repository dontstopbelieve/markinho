# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 dontstopbelieve — Markinho
"""Guia do Markinho (Ajuda › F1) nos três idiomas e termos de uso do instalador nos três idiomas."""
import importlib.util
from pathlib import Path

import pytest

from markinho.gui_tools import guide_markdown, guide_sections

ROOT = Path(__file__).resolve().parent.parent


def test_tres_idiomas_com_os_mesmos_assuntos():
    counts = {lang: len(guide_sections(guide_markdown(lang))) for lang in ("pt", "en", "es")}
    assert counts["pt"] >= 15 and len(set(counts.values())) == 1, counts
    pt = guide_markdown("pt")
    for must in ("Anonimizar", "Para IA", "Pacotes extras", "Exemplo:", "OCR"):
        assert must in pt


def test_idioma_que_falta_cai_no_portugues():
    assert guide_markdown("xx") == guide_markdown("pt")


@pytest.mark.parametrize("lang", ["pt", "en", "es"])
def test_janela_do_guia(lang):
    from markinho.gui_tools import GuideDialog

    d = GuideDialog(None, lang)
    assert d.topics.count() == len(d.sections) >= 15
    assert d.sections[0][1] and "<a name=" in d.view.toHtml()
    d.topics.setCurrentRow(5)                    # clicar num assunto leva até ele (não quebra)
    d.close()


def test_menu_ajuda_tem_o_guia_com_f1(tmp_path, monkeypatch):
    from PySide6.QtCore import QSettings

    QSettings.setPath(QSettings.IniFormat, QSettings.UserScope, str(tmp_path))
    QSettings.setDefaultFormat(QSettings.IniFormat)
    import markinho.gui_tools as gt
    from markinho.gui import MainWindow

    opened = []
    monkeypatch.setattr(gt, "GuideDialog", lambda parent: type("D", (), {"exec": lambda s: opened.append(1)})())
    w = MainWindow()
    acts = [a for a in w._help_menu.actions() if a.text().startswith("Guia do Markinho")]
    assert acts and acts[0].shortcut().toString() == "F1"
    w.guide()
    assert opened == [1]
    w.close()


def test_termos_de_uso_nos_tres_idiomas_e_em_dia():
    spec = importlib.util.spec_from_file_location("make_terms", ROOT / "packaging" / "windows" / "make_terms.py")
    mt = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mt)
    for lang, name in mt.FILES.items():
        f = ROOT / "packaging" / "windows" / name
        assert f.read_text(encoding="ascii") == mt.build(lang), f"rode make_terms.py ({name} desatualizado)"
    assert "Termos de uso" in mt.build("pt") and "Terms of use" in mt.build("en")
    assert "T\\u233?rminos de uso" in mt.build("es")
    iss = (ROOT / "packaging" / "windows" / "markinho.iss").read_text(encoding="utf-8-sig")
    assert 'LicenseFile: "termos_en.rtf"' in iss and 'LicenseFile: "termos_es.rtf"' in iss
