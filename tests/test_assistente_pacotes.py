# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 dontstopbelieve — Markinho
"""Assistente inicial: pergunta o tipo de documento e recomenda os pacotes extras que ajudam (IA de layout,
Idiomas do OCR, Fórmulas…) — ou avisa o que falta para usar um pacote."""
import pytest
from PySide6.QtCore import QSettings

from markinho import packs
from markinho.gui_tools import DOC_KIND_LABELS, FirstRunDialog, pack_advice


@pytest.fixture
def cfg(tmp_path):
    s = QSettings(str(tmp_path / "cfg.ini"), QSettings.IniFormat)
    yield s


def _situacao(monkeypatch, instalado: set[str], docling: bool):
    monkeypatch.setattr(packs, "installed", lambda pk: pk.id in instalado)
    monkeypatch.setattr(packs, "docling_available", lambda: docling)
    monkeypatch.setattr(packs, "tesseract_available", lambda: True)


def test_sugestoes_por_tipo(monkeypatch):
    _situacao(monkeypatch, set(), docling=False)
    assert packs.suggestions("dia_a_dia") == []
    assert [(p.id, s) for p, s in packs.suggestions("idiomas")] == [("idiomas", "falta")]
    assert [(p.id, s) for p, s in packs.suggestions("cientificos")] == [("layout", "indisponivel"),
                                                                         ("formulas", "indisponivel")]   # sem Docling
    _situacao(monkeypatch, {"idiomas"}, docling=True)
    assert [(p.id, s) for p, s in packs.suggestions("tudo")] == [("layout", "falta"), ("idiomas", "ok"),
                                                                 ("formulas", "falta"), ("nomes", "falta"),
                                                                 ("manuscrito", "falta")]
    assert {k for k, _ in DOC_KIND_LABELS()} == set(packs.DOC_KINDS)


def test_texto_do_aviso(monkeypatch):
    _situacao(monkeypatch, set(), docling=False)
    assert pack_advice("dia_a_dia") == ""
    assert "IA de layout" in pack_advice("cientificos") and "COMPLETA" not in pack_advice("cientificos")
    _situacao(monkeypatch, set(), docling=True)
    assert "MB" in pack_advice("cientificos") and "IA de layout (Docling)" in pack_advice("cientificos")


def test_assistente_grava_o_tipo_e_o_modo(monkeypatch, cfg):
    _situacao(monkeypatch, set(), docling=True)
    d = FirstRunDialog(None, cfg)
    d.kinds.button(2).setChecked(True)                       # científicos
    d._ok()
    assert cfg.value("ui/doc_kind") == "cientificos" and cfg.value("mode") == "qualidade"
    d2 = FirstRunDialog(None, cfg)
    assert d2.kinds.checkedId() == 2                         # lembra a escolha
    d2.kinds.button(0).setChecked(True)
    d2._ok()
    assert cfg.value("ui/doc_kind") == "dia_a_dia"


def test_padrao_nao_troca_o_modo_para_ia(monkeypatch, cfg):
    _situacao(monkeypatch, set(), docling=False)
    d = FirstRunDialog(None, cfg)
    d.kinds.button(2).setChecked(True)
    d._ok()
    assert cfg.value("mode") is None


def test_janela_oferece_os_pacotes(monkeypatch):
    from PySide6.QtWidgets import QMessageBox

    from markinho.gui import MainWindow

    _situacao(monkeypatch, set(), docling=True)
    abriu, mostrou = [], []

    def falso_exec(box):
        mostrou.append(box.text())
        box._clicked = [b for b in box.buttons() if box.buttonRole(b) == QMessageBox.AcceptRole][0]
        return 0

    monkeypatch.setattr(QMessageBox, "exec", falso_exec)
    monkeypatch.setattr(QMessageBox, "clickedButton", lambda box: box._clicked)
    w = MainWindow()
    try:
        monkeypatch.setattr(w, "open_packs", lambda: abriu.append(True))
        w.suggest_packs("dia_a_dia")
        assert mostrou == [] and abriu == []                 # nada a recomendar
        w.suggest_packs("tudo")
        assert mostrou and "MB" in mostrou[0] and abriu == [True]
    finally:
        w.close()
        w.deleteLater()
