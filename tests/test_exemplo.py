"""Botão “Experimente com um exemplo”: contrato fictício que vem com o programa."""
import os
import time

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
QtWidgets = pytest.importorskip("PySide6.QtWidgets")


def _wait(app, w, timeout=30):
    end = time.time() + timeout
    while (not w.entries or any(e.busy or e.result is None for e in w.entries.values())) and time.time() < end:
        app.processEvents()
        time.sleep(0.02)
    app.processEvents()


@pytest.mark.parametrize("lang", ["pt", "en", "es"])
def test_exemplo_existe_em_cada_idioma_e_converte_sem_alerta(lang):
    from markinho.core import convert
    from markinho.gui import sample_document

    p = sample_document(lang)
    assert p is not None and p.name == f"exemplo_{lang}.pdf"
    r = convert(p)
    assert "Ana Beatriz Souza" in r.markdown and "529.982.247-25" in r.markdown   # dados fictícios para anonimizar
    assert "|" in r.markdown                                                       # tem tabela
    assert not (r.injection and r.injection.findings)                              # não assusta com alerta


def test_idioma_sem_exemplo_cai_no_portugues(tmp_path):
    from markinho.gui import sample_copy, sample_document

    assert sample_document("de").name == "exemplo_pt.pdf"
    c = sample_copy("de", folder=tmp_path)
    assert c.name == "contrato_de_exemplo.pdf" and c.read_bytes() == sample_document("pt").read_bytes()
    assert sample_copy("en", folder=tmp_path).name == "sample_agreement.pdf"


def _window(tmp_path, monkeypatch, mode):
    from PySide6.QtCore import QSettings

    from markinho import gui

    QSettings.setPath(QSettings.IniFormat, QSettings.UserScope, str(tmp_path))
    QSettings.setDefaultFormat(QSettings.IniFormat)
    monkeypatch.setattr(gui.MainWindow, "DEFAULT_MODE", mode)
    real = gui.sample_copy
    monkeypatch.setattr(gui, "sample_copy", lambda lang=None, folder=None: real(lang, tmp_path / "ex"))
    QSettings("Markinho", "Markinho").remove("ui/mode")
    return gui.MainWindow()


@pytest.mark.parametrize("mode", ["simple", "complete"])
def test_botao_abre_e_converte_o_exemplo(tmp_path, monkeypatch, mode):
    app = QtWidgets.QApplication.instance()
    w = _window(tmp_path, monkeypatch, mode)
    try:
        buttons = [b for b in w.findChildren(QtWidgets.QPushButton, "tryExample")]
        assert buttons, "botão do exemplo não está na tela inicial"
        w.show()
        app.processEvents()
        visible = [b for b in buttons if b.isVisible()]
        assert visible, "o botão do exemplo deve aparecer na tela inicial deste modo"
        if mode == "complete":
            w.act_auto.setChecked(False)    # mesmo sem “Converter ao adicionar”, o exemplo converte
        visible[0].click()
        _wait(app, w)
        assert len(w.entries) == 1
        e = next(iter(w.entries.values()))
        assert e.result is not None and "Ana Beatriz Souza" in e.result.markdown
        msg = w.statusBar().currentMessage()
        assert "fictícios" in msg
        assert ("Esconder dados pessoais" in msg) == (mode == "simple")
        assert ("Ver original ao lado" in msg) == (mode == "complete")
        w.open_sample()                     # de novo: não duplica, só mostra
        app.processEvents()
        assert len(w.entries) == 1
    finally:
        w.close()


def test_exemplo_que_falta_avisa(tmp_path, monkeypatch):
    from markinho import gui

    app = QtWidgets.QApplication.instance()
    w = _window(tmp_path, monkeypatch, "complete")
    try:
        monkeypatch.setattr(gui, "sample_copy", lambda *a, **k: None)
        w.open_sample()
        app.processEvents()
        assert not w.entries and "não foi encontrado" in w.statusBar().currentMessage()
    finally:
        w.close()
