# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 dontstopbelieve — Markinho
"""Documento pendente: com tarja, riscado ou comentário sem decisão, nada sai da janela; o popup decide e libera."""
import time

import pytest
from PySide6 import QtWidgets
from PySide6.QtCore import QSettings

from markinho import decisoes


def _tarja_pdf(path):
    from reportlab.pdfgen import canvas

    c = canvas.Canvas(str(path))
    c.drawString(72, 750, "Requerente: JOAO SECRETO DA SILVA, CPF 123.456.789-09")
    c.setFillColorRGB(0, 0, 0)
    c.rect(140, 745, 260, 16, fill=1, stroke=0)
    c.save()
    return path


def _drain(app, w) -> None:
    """Janela destruída de vez e a fila de eventos vazia: nada dela roda no teste seguinte."""
    from PySide6.QtCore import QCoreApplication, QEvent

    w.deleteLater()
    end = time.time() + 1.0
    while time.time() < end:
        QCoreApplication.sendPostedEvents(None, QEvent.DeferredDelete)
        app.processEvents()
        time.sleep(0.01)


@pytest.fixture
def win(tmp_path, monkeypatch):
    QSettings.setPath(QSettings.IniFormat, QSettings.UserScope, str(tmp_path))
    QSettings.setDefaultFormat(QSettings.IniFormat)
    app = QtWidgets.QApplication.instance() or QtWidgets.QApplication([])
    from markinho.gui import MainWindow

    w = MainWindow()
    w.settings.clear()
    w.act_auto.setChecked(False)
    yield app, w
    w.close()
    from PySide6.QtCore import QThreadPool

    QThreadPool.globalInstance().waitForDone(10000)      # nada converte em segundo plano depois do teste
    _drain(app, w)


def _convert(app, w, path):
    w.add_paths([str(path)])
    w.convert_queue()
    end = time.time() + 60
    while time.time() < end and (w.entries[str(path)].result is None or w.entries[str(path)].busy):
        app.processEvents()
        time.sleep(0.02)
    app.processEvents()
    e = w.entries[str(path)]
    w._show_item(w._find(str(path)))
    return e


def test_core_pending_and_confirm(tmp_path):
    from markinho.core import convert

    r = convert(_tarja_pdf(tmp_path / "t.pdf"), "native", {})
    assert "SECRETO" not in r.markdown and "█████" in r.markdown          # padrão: tira o texto da tarja
    assert decisoes.pending(r) == ["tarja"] and decisoes.waiting(r)
    assert decisoes.describe(r) == ["Texto debaixo de tarja preta: 1"]
    decisoes.confirm(r, ["tarja"])
    assert not decisoes.waiting(r)


def test_janela_pendente_e_popup(win, tmp_path, monkeypatch):
    app, w = win
    from markinho import gui_tools
    from markinho.gui import waiting_decision

    e = _convert(app, w, _tarja_pdf(tmp_path / "t.pdf"))
    assert waiting_decision(e) and "pendente" in w._find(e.path).text()
    # sem popup (teste): salvar/copiar ficam bloqueados
    assert w._blocked(e) and "pendente" in w.statusBar().currentMessage().lower()
    # com o popup: a pessoa escolhe manter o texto e “não perguntar de novo”
    seen = {}

    def fake_exec(dlg):
        seen["kinds"] = list(dlg.combos)
        dlg.combos["tarja"].setCurrentIndex(dlg.combos["tarja"].findData("manter"))
        dlg.never["tarja"].setChecked(True)
        return 1

    monkeypatch.setattr(gui_tools.DecisionDialog, "exec", fake_exec)
    w._no_popup = False
    assert w.open_decisions(e.path)
    assert seen["kinds"] == ["tarja"] and not waiting_decision(e) and "JOAO SECRETO" in e.text
    assert w.settings.value("out/ask_tarja", True, type=bool) is False and w.settings.value("out/tarja") == "manter"
    # outro arquivo com tarja: já entra decidido (não pergunta de novo)
    w._no_popup = True
    e2 = _convert(app, w, _tarja_pdf(tmp_path / "t2.pdf"))
    assert not waiting_decision(e2) and "JOAO SECRETO" in e2.text          # e com a escolha lembrada


def test_batch_message_lists_pending():
    from markinho.gui_tools import batch_alert_message

    msg = batch_alert_message(["a.pdf"], [], [], ["b.pdf"])
    assert "Pendentes (1)" in msg and "b.pdf" in msg and "Esperando" not in msg


def test_tabela_dos_avisos_bate_com_as_opcoes_de_saida():
    """Cada aviso amarelo com campo: o padrão da tabela é o mesmo de OutputOptions (fonte única)."""
    import argparse
    import dataclasses

    from markinho.postprocess import OutputOptions

    out = OutputOptions()
    for k in decisoes.TABLE.values():
        if k.field:
            assert getattr(out, k.field) == decisoes.default(k.id)
    assert decisoes.modes_of(out) == {k: decisoes.default(k) for k in decisoes.KINDS if decisoes.TABLE[k].field}
    ap = argparse.ArgumentParser()
    decisoes.add_cli_options(ap)
    args = ap.parse_args(["--riscado", "fim", "--conferi-alteracoes", "--anexos", "converter"])
    given = decisoes.cli_choices(args)
    assert given == {"struck": "fim", "doc_revisions": "conferir", "attachments": "converter"}
    assert decisoes.fields_for(given) == {"struck": "fim", "attachments": "converter"}
    assert dataclasses.replace(out, **decisoes.fields_for(given)).struck == "fim"


def test_configuracoes_salvas_dos_avisos():
    salvo = {"out/tarja": "manter", "out/ask_struck": False, "out/ask_comments": "false"}

    def value(key, default):
        return salvo.get(key, default)

    campos = decisoes.saved_fields(value)
    assert campos["tarja"] == "manter" and campos["struck"] == "manter" and campos["comments"] == "fora"
    assert decisoes.not_asked(value) == ["struck", "comments"]
    assert all(k in decisoes.SETTINGS_KEYS for k in ("out/tarja", "out/ask_doc_revisions"))


def test_botao_direito_para_nos_amarelos(tmp_path):
    """Botão direito / pasta monitorada: com tarja sem decisão, nada gravado; com “não perguntar de novo”, grava."""
    from markinho.quick import convert_here, summary

    pdf = _tarja_pdf(tmp_path / "tarjado.pdf")
    s = QSettings(str(tmp_path / "markinho.ini"), QSettings.IniFormat)
    r = convert_here(pdf, s)
    assert r.waiting and not r.red and r.output is None and "tarja preta" in r.alert
    assert not list(tmp_path.glob("*.md"))
    title, text = summary([r])
    assert "decisão" in title and "tarjado.pdf" in text and "tarja preta" in text
    s.setValue("out/ask_tarja", False)
    r2 = convert_here(pdf, s)
    assert r2.output and "SECRETO" not in r2.output.read_text(encoding="utf-8")


def test_portao_unico_das_decisoes(tmp_path):
    from markinho.core import convert

    pdf = _tarja_pdf(tmp_path / "t.pdf")
    r = convert(pdf)
    wait = decisoes.blocked(r)
    assert wait["status"] == "needs_decision" and wait["output"] is None and "SECRETO" not in str(wait)
    erro = decisoes.gate(r, {"tarja": "manter"}, from_assistant=True)    # só a pessoa, na janela
    assert erro["errors"] and decisoes.pending(r) == ["tarja"]
    assert decisoes.gate(r, {"tarja": "tirar"}, from_assistant=True) is None
