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


# ---------------------------------------------------------------- busca no guia
from markinho.guide_search import build_index, first_hit, search, snippet, terms  # noqa: E402


@pytest.mark.parametrize("lang,pergunta,assunto", [
    ("pt", "como escondo o CPF?", "Anonimizar"),
    ("pt", "tirar o nome das pessoas", "Anonimizar"),
    ("pt", "quero passar para planilha", "Excel"),
    ("pt", "documento escaneado", "OCR"),
    ("pt", "mandar pro chatgpt", "IA"),
    ("pt", "converter vários de uma vez", "Vários"),
    ("pt", "como mudar para word", "Word"),
    ("pt", "o que mudou no contrato", "Comparar"),
    ("en", "how do I hide personal data?", "Anonymizing"),
    ("en", "spreadsheet", "Excel"),
    ("es", "cómo oculto el CPF", "Anonimizar"),
    ("es", "foto escaneada", "OCR"),
])
def test_busca_acha_o_assunto_certo(lang, pergunta, assunto):
    md = guide_markdown(lang)
    res = search(build_index(md, guide_sections(md)), pergunta)
    assert res and assunto in res[0][1].section


def test_busca_sem_resultado_e_palavras_vazias():
    md = guide_markdown("pt")
    idx = build_index(md, guide_sections(md))
    assert search(idx, "xyzzy qwerty") == []
    assert search(idx, "como o de para") == []                 # só palavras de ligação
    assert terms("Anonimização ANONIMIZAR anonimizado") == ["anonimiz"] * 3


def test_trecho_e_palavra_destacada():
    t = "Marque Anonimizar dados pessoais nas configurações e clique em Opções."
    assert "Anonimizar" in snippet(t, "anonimizar") and first_hit(t, "como anonimizo?") == "Anonimizar"


def test_janela_com_busca():
    from markinho.gui_tools import GuideDialog

    d = GuideDialog(None, "pt")
    d.search.setText("como escondo o CPF?")
    d._do_search()
    assert d.results and "Anonimizar" in d.topics.item(0).text()
    assert d.view.textCursor().hasSelection()                   # foi até o trecho e destacou a palavra
    d.search.setText("xyzzy")
    d._do_search()
    assert d.results == [] and "Nada encontrado" in d.topics.item(0).text()
    d.search.setText("")
    d._do_search()
    assert d.results is None and d.topics.count() == len(d.sections)
    d.close()


@pytest.mark.parametrize("lang", ["pt", "en", "es"])
def test_guia_orienta_a_escanear_e_explica_nao_inteligivel(lang):
    md = guide_markdown(lang)
    assert "24" in md and "300" in md and "400 dpi" in md
    assert "[não inteligível]" in md and "ocr_ilegivel" in md


@pytest.mark.parametrize("lang,termos", [("pt", ("Mais formatos", "--substituir", "Páginas (opcional)", "Novo documento")),
                                         ("en", ("More formats", "--substituir", "Pages (optional)", "New document")),
                                         ("es", ("Más formatos", "--substituir", "Páginas (opcional)", "Documento nuevo"))])
def test_guia_cobre_os_recursos_novos(lang, termos):
    md = guide_markdown(lang)
    assert all(t in md for t in termos)
