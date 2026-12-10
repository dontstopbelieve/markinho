"""Um único QApplication para todos os testes (criar e destruir aplicações do Qt entre testes
derruba o processo)."""
import os

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
os.environ["MARKINHO_LANG"] = "pt"          # os testes conferem os textos em português

from PySide6.QtWidgets import QApplication  # noqa: E402

_APP = QApplication.instance() or QApplication([])

import pytest  # noqa: E402


@pytest.fixture(autouse=True)
def _janela_no_modo_completo(monkeypatch):
    """Os testes da janela foram escritos para o modo Completo; os do Simples trocam de modo de propósito."""
    from PySide6.QtCore import QSettings

    from markinho.gui import MainWindow

    monkeypatch.setattr(MainWindow, "DEFAULT_MODE", "complete")
    monkeypatch.setattr(MainWindow, "_no_popup", True)          # popup de decisões: testado à parte
    monkeypatch.setattr(MainWindow, "DEFAULT_AUTO_CONVERT", False)    # testes da fila contam com ela parada
    QSettings("Markinho", "Markinho").remove("queue/auto")
    QSettings("Markinho", "Markinho").remove("ui/mode")      # o último modo não passa de um teste para outro
    QSettings("Markinho", "Markinho").remove("ui/panel")     # painel aberto/fechado também não passa


@pytest.fixture(autouse=True)
def _registros_de_lote_isolados(monkeypatch, tmp_path_factory):
    """Os registros de lote ficam na pasta interna do Markinho: nos testes, numa pasta temporária."""
    from markinho import batch

    d = tmp_path_factory.mktemp("lotes")
    monkeypatch.setattr(batch, "records_dir", lambda: d)


@pytest.fixture(autouse=True)
def _erros_da_sessao_limpos():
    """Os erros guardados para o relatório não passam de um teste para outro (a janela de críticas marca
    “levar o relatório” sozinha quando há erro)."""
    from markinho import diagnostics

    diagnostics._ERRORS.clear()
    diagnostics._documents = None
    yield
    diagnostics._ERRORS.clear()
    diagnostics._documents = None


def pytest_sessionfinish(session, exitstatus):
    """Fecha e apaga as janelas que sobraram antes de o Python encerrar: se o Qt as destruir na ordem errada
    durante o encerramento, o processo cai (segmentation fault) mesmo com todos os testes aprovados."""
    from PySide6.QtCore import QCoreApplication, QEvent

    for w in QApplication.topLevelWidgets():
        try:
            w.close()
            w.deleteLater()
        except RuntimeError:
            pass
    QCoreApplication.sendPostedEvents(None, QEvent.DeferredDelete)
    QCoreApplication.processEvents()
