"""Modos Simples e Completo (como a calculadora do Windows)."""
import os
from pathlib import Path

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
QtWidgets = pytest.importorskip("PySide6.QtWidgets")

ROOT = Path(__file__).resolve().parent.parent
FILES = [str(ROOT / "exemplos" / "relatorio.docx"), str(ROOT / "exemplos" / "clientes.csv")]


@pytest.fixture
def win(tmp_path, monkeypatch):
    from PySide6.QtCore import QSettings

    from markinho.gui import MainWindow

    QSettings.setPath(QSettings.IniFormat, QSettings.UserScope, str(tmp_path))
    QSettings.setDefaultFormat(QSettings.IniFormat)
    monkeypatch.setattr(MainWindow, "DEFAULT_MODE", "simple")       # como na 1ª abertura de verdade
    app = QtWidgets.QApplication.instance()
    QSettings("Markinho", "Markinho").remove("ui/mode")
    w = MainWindow()
    yield app, w
    w.close()


def wait(app, w, timeout=30):
    import time

    end = time.time() + timeout
    while any(e.busy for e in w.entries.values()) and time.time() < end:
        app.processEvents()
        time.sleep(0.02)
    app.processEvents()


def test_abre_no_simples_e_troca(win):
    app, w = win
    assert w.mode == "simple" and w.root_stack.currentWidget() is w.simple
    assert w.menuBar().isHidden() and w._toolbar.isHidden() and not w._dock.isVisible()
    assert w.simple.stack.currentIndex() == 0                    # área de soltar arquivos
    assert w.header.simple_btn.isChecked() and not w.header.help_btn.isHidden()
    w.set_mode("complete")
    assert w.root_stack.currentWidget() is w._main_split and not w.menuBar().isHidden()
    assert w.header.full_btn.isChecked() and w.header.help_btn.isHidden()
    assert w.list.parent() is w._left                            # a lista voltou para o Completo
    assert w.settings.value("ui/mode") == "complete"             # lembra o último modo
    w.set_mode("simple")
    assert w.list.parent() is not w._left


def test_simples_converte_sozinho_e_mostra_acoes(win):
    app, w = win
    w.add_paths(FILES)
    wait(app, w)
    assert all(e.result is not None for e in w.entries.values())   # sem precisar clicar em Converter
    w.list.setCurrentRow(0)
    app.processEvents()
    s = w.simple
    assert s.stack.currentIndex() == 1 and "(2)" in s.count.text()
    assert s.save_btn.isEnabled() and s.export_btn.isEnabled() and "palavras" in s.words.text()
    assert "Relat" in s.preview.toPlainText()
    w.set_mode("complete")                                        # mesma fila e mesmos textos
    assert len(w.entries) == 2 and w.list.count() == 2


def test_aviso_leva_ao_completo(win):
    app, w = win
    w.add_paths(FILES[:1])
    wait(app, w)
    w.list.setCurrentRow(0)
    e = w._current()
    e.result.warnings.append("OCR com baixa confiança na página 1")
    w.simple.refresh()
    assert not w.simple.warn.isHidden() and "modo completo" in w.simple.warn.text()
    w.open_in_complete()
    assert w.mode == "complete"


def test_anonimizar_e_a_mesma_opcao_do_painel(win, monkeypatch):
    from PySide6.QtWidgets import QDialog

    from markinho import gui

    app, w = win
    monkeypatch.setattr(gui.QDialog, "exec", lambda self: QDialog.Accepted)   # aviso da anonimização aceito
    w.simple.anon.setChecked(True)
    assert w.panel.anon.isChecked() == w.simple.anon.isChecked()


def test_exportar_rapido(win, tmp_path, monkeypatch):
    from PySide6.QtWidgets import QFileDialog, QMessageBox

    app, w = win
    w.add_paths(FILES[:1])
    wait(app, w)
    w.list.setCurrentRow(0)
    target = tmp_path / "saida.html"
    monkeypatch.setattr(QFileDialog, "getSaveFileName", staticmethod(lambda *a, **k: (str(target), "")))
    monkeypatch.setattr(QMessageBox, "exec", lambda self: 0)
    w.quick_export("html")
    assert target.is_file() and "Relat" in target.read_text(encoding="utf-8")
    assert not list(tmp_path.glob(".~*"))
    labels = [a.text() for a in w.simple.export_btn.menu().actions() if a.text()]
    assert any("Word" in t for t in labels) and any("Mais formatos" in t for t in labels)


def test_atalhos_de_modo(win):
    app, w = win
    keys = {a.shortcut().toString(): a for a in w.actions() if a.shortcut().toString() in ("Ctrl+1", "Ctrl+2")}
    keys["Ctrl+2"].trigger()
    assert w.mode == "complete"
    keys["Ctrl+1"].trigger()
    assert w.mode == "simple"


def test_janela_estreita_cabe_em_notebook_com_zoom(win):
    """Revisão de 09/12/2026: 1366 px com zoom de 150% deixam ~910 px; a janela precisa caber nos dois modos."""
    app, win = win
    win.show()
    app.processEvents()
    assert win.minimumSizeHint().width() <= 900
    win.set_mode("complete")
    app.processEvents()
    assert win.minimumSizeHint().width() <= 900


def test_botoes_de_acao_viram_icones_na_janela_estreita(win):
    sv = win[1].simple
    labels = dict(sv._action_labels)
    sv.set_compact(True)
    assert all(b.text() == "" for b in labels)
    assert all(b.accessibleName() == t and t for b, t in labels.items())     # o leitor de tela ainda lê o nome
    assert sv.side.width() == 220 or sv.side.minimumWidth() == 220
    sv.set_compact(False)
    assert all(b.text() == t for b, t in labels.items())


def test_area_ocupa_so_a_pagina_a_mostra():
    from PySide6.QtWidgets import QLabel, QStackedWidget

    from markinho.gui_simple import fit_to_page

    stack = QStackedWidget()
    small, big = QLabel("a"), QLabel("x" * 400)
    stack.addWidget(small)
    stack.addWidget(big)
    fit_to_page(stack)
    assert stack.minimumSizeHint().width() < 2000           # a página grande escondida não conta
    stack.setCurrentIndex(1)
    assert big.sizePolicy().horizontalPolicy() != small.sizePolicy().horizontalPolicy()


def test_completo_sem_repeticoes_e_menu_agrupado(win):
    """Revisão de 09/12/2026: nome e “sem internet” só no cabeçalho; menu lateral em Ações / Painéis / Ajustes."""
    from PySide6.QtWidgets import QLabel

    from markinho.gui_central import NavRail, TopStrip

    app, w = win
    w.set_mode("complete")
    app.processEvents()
    rail = w.findChild(NavRail)
    groups = [lb.text() for lb in rail.findChildren(QLabel) if lb.objectName() == "railGroup"]
    assert groups == ["AÇÕES", "PAINÉIS", "AJUSTES"]
    assert not any("MARKINHO" in lb.text() or "INTERNET" in lb.text() for lb in rail.findChildren(QLabel))
    assert "net" not in w.findChild(TopStrip).labels


def test_barra_de_menus_no_mac_fica_nos_dois_modos():
    from markinho.gui import menu_bar_visible

    assert menu_bar_visible(True, "darwin") and menu_bar_visible(False, "darwin")
    assert not menu_bar_visible(True, "win32") and menu_bar_visible(False, "linux")


def test_painel_aparece_na_primeira_troca_para_o_completo(tmp_path, monkeypatch):
    """Antes a janela guardava “painel fechado” por ainda não estar na tela e o Completo abria sem Configurações."""
    from PySide6.QtCore import QSettings

    from markinho.gui import MainWindow

    QSettings.setPath(QSettings.IniFormat, QSettings.UserScope, str(tmp_path))
    QSettings.setDefaultFormat(QSettings.IniFormat)
    monkeypatch.setattr(MainWindow, "DEFAULT_MODE", "simple")
    st = QSettings("Markinho", "Markinho")
    st.remove("ui/mode")
    st.setValue("ui/panel", True)
    w = MainWindow()
    try:
        assert w.mode == "simple"
        w.set_mode("complete")
        assert not w._dock.isHidden()
    finally:
        w.close()


def test_painel_de_configuracoes_cabe_na_coluna(win):
    app, w = win
    w.resize(1440, 900)
    w.show()
    w.set_mode("complete")
    w._dock.setVisible(True)
    w.panel.adv_toggle.setChecked(True)
    app.processEvents()
    viewport = w._dock.widget().viewport().width()
    assert w.panel.minimumSizeHint().width() <= viewport      # nada cortado à direita


def test_fechar_a_janela_sem_erro(tmp_path):
    """O painel avisava a janela já apagada ao fechar o programa (RuntimeError no terminal)."""
    import subprocess
    import sys

    code = ("from PySide6.QtWidgets import QApplication\n"
            "from PySide6.QtCore import QSettings\n"
            f"QSettings.setPath(QSettings.IniFormat, QSettings.UserScope, {str(tmp_path)!r})\n"
            "QSettings.setDefaultFormat(QSettings.IniFormat)\n"
            "QSettings('Markinho', 'Markinho').setValue('ui/panel', True)\n"
            "app = QApplication([])\n"
            "from markinho.gui import MainWindow\n"
            "w = MainWindow(); w.resize(1440, 900); w.show(); w.set_mode('complete'); app.processEvents()\n")
    env = dict(os.environ, QT_QPA_PLATFORM="offscreen", MARKINHO_LANG="pt", MARKINHO_QUIET="1")
    r = subprocess.run([sys.executable, "-c", code], cwd=ROOT, env=env, capture_output=True, text=True, timeout=120)
    assert r.returncode == 0, r.stderr[-2000:]
    assert "Traceback" not in r.stderr and "already deleted" not in r.stderr, r.stderr[-2000:]


def _pdf_de_6_paginas(tmp_path):
    import sys

    sys.path.insert(0, str(ROOT / "tests"))
    from make_pdf import make_pdf

    return make_pdf(tmp_path / "seis.pdf", pages=6)


def test_campo_de_paginas_nos_dois_modos_vale_so_para_esta_conversao(win, tmp_path):
    app, w = win
    pdf = _pdf_de_6_paginas(tmp_path)
    assert len(w._pages_fields) == 2                       # um no Simples e um no Completo
    w._pages_fields[0].setText("2-3")
    assert w._pages_fields[1].text() == "2-3"              # os dois campos andam juntos
    w.add_paths([str(pdf)])
    assert [f.text() for f in w._pages_fields] == ["", ""]  # volta vazio depois de usado
    wait(app, w)
    e = next(iter(w.entries.values()))
    md = e.result.markdown
    assert "Seção 2" in md and "Seção 1" not in md and e.result.coverage.percent > 90


def test_campo_de_paginas_invalido_e_ignorado(win, tmp_path):
    app, w = win
    w._pages_fields[1].setText("abc")
    assert w._pages_spec() == ""
    w._pages_fields[1].setText("1-2, 4")
    assert w._pages_spec() == "1-2,4"


def test_campo_de_paginas_vale_ao_reconverter(win, tmp_path):
    app, w = win
    pdf = _pdf_de_6_paginas(tmp_path)
    w.add_paths([str(pdf)])
    wait(app, w)
    key = next(iter(w.entries))
    assert "Seção 1" in w.entries[key].result.markdown
    w.list.setCurrentRow(0)
    w.list.item(0).setSelected(True)
    w._pages_fields[0].setText("3")
    w.reconvert(False)
    wait(app, w)
    md = w.entries[key].result.markdown
    assert "Seção 3" in md and "Seção 1" not in md
