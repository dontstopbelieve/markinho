"""Lista padrão da anonimização (arquivo .txt) e “Esquecer pastas e listas guardadas”."""
import os

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

BASE = "# Lista do cliente X\nJoão da Silva\n[EMPRESA]\nEmpresa X Ltda\n"
EXTRA = "joao da silva\nMaria Souza\n[EMPRESA]\nEMPRESA X LTDA\nOutra S.A.\n[LOCAL]\nFazenda Boa Vista\n"


# ---------------------------------------------------------------- núcleo
def test_juntar_listas_sem_repetir_e_por_rotulo():
    from markinho.anonymize import count_terms, merge_lists

    m = merge_lists(BASE, EXTRA)
    assert m.startswith("# Lista do cliente X")                    # comentário do começo fica
    assert m.lower().count("joão da silva") + m.lower().count("joao da silva") == 1   # acento/maiúscula não repete
    assert m.count("Empresa X Ltda") == 1 and "EMPRESA X LTDA" not in m
    assert "[EMPRESA]\nEmpresa X Ltda\nOutra S.A." in m and "[LOCAL]\nFazenda Boa Vista" in m
    assert count_terms(m) == 5
    assert merge_lists(m, EXTRA) == m                               # juntar de novo não muda nada


def test_entradas_novas():
    from markinho.anonymize import new_terms

    n = new_terms(BASE, EXTRA)
    assert "Maria Souza" in n and "Outra S.A." in n and "Fazenda Boa Vista" in n
    assert "Silva" not in n and "Empresa X" not in n.replace("[EMPRESA]", "")
    assert new_terms(BASE, BASE).strip() == ""


def test_ler_lista_utf8_bom_bloco_de_notas_e_limite(tmp_path, monkeypatch):
    from markinho import anonymize as an

    a = tmp_path / "a.txt"
    a.write_bytes("\ufeffJoão\n".encode("utf-8"))
    assert an.read_list_file(a) == "João\n"
    b = tmp_path / "b.txt"
    b.write_bytes("Conceição\n".encode("cp1252"))                   # Bloco de Notas antigo
    assert an.read_list_file(b) == "Conceição\n"
    monkeypatch.setattr(an, "MAX_LIST_BYTES", 5)
    with pytest.raises(ValueError):
        an.read_list_file(a)


def test_anonimiza_com_lista_padrao_mais_a_da_janela(tmp_path):
    from markinho.anonymize import AnonOptions, anonymize

    f = tmp_path / "padrao.txt"
    f.write_text(BASE, encoding="utf-8")
    text, rep = anonymize("Contrato de João da Silva, Maria Souza e Empresa X Ltda.",
                          AnonOptions(kinds=[], words="Maria Souza", list_file=str(f)))
    assert "Silva" not in text and "Souza" not in text and "Empresa X" not in text
    assert "EMPRESA 1" in text and not rep.list_error
    # termos da janela sem rótulo não herdam o último rótulo do arquivo
    assert "EMPRESA 2" not in text


def test_lista_padrao_que_sumiu_avisa_e_nao_para(tmp_path):
    from markinho.anonymize import AnonOptions, anonymize
    from markinho.core import ConversionResult, finalize_result
    from markinho.postprocess import OutputOptions

    opts = AnonOptions(kinds=[], words="Maria Souza", list_file=str(tmp_path / "sumiu.txt"))
    text, rep = anonymize("Maria Souza e João da Silva", opts)
    assert "Souza" not in text and "João da Silva" in text
    assert "sumiu.txt" in rep.list_error and "não foi usada" in rep.list_error
    res = ConversionResult(markdown="Maria Souza", source=tmp_path / "x.md", engine="nativo", converter="x")
    finalize_result(res, output=OutputOptions(anon=opts))
    assert any("sumiu.txt" in w for w in res.warnings)


def test_configuracao_guarda_a_lista_padrao(tmp_path):
    from PySide6.QtCore import QSettings

    from markinho.anonymize import AnonOptions
    from markinho.quick import anon_options, save_anon_options

    s = QSettings(str(tmp_path / "s.ini"), QSettings.IniFormat)
    save_anon_options(s, AnonOptions(words="Ana", list_file="C:/listas/cliente.txt"))
    o = anon_options(s)
    assert o.list_file == "C:/listas/cliente.txt" and o.words == "Ana"


def test_relatorio_de_erro_nao_mostra_a_lista(tmp_path):
    from PySide6.QtCore import QSettings

    from markinho import diagnostics

    s = QSettings(str(tmp_path / "s.ini"), QSettings.IniFormat)
    s.setValue("anon/list_file", "/home/pessoa/Cliente Fulano/lista.txt")
    s.setValue("anon/words", "Fulano de Tal")
    text = diagnostics.report_text(s)
    assert "Cliente Fulano" not in text and "Fulano de Tal" not in text


def test_terminal_le_lista_do_bloco_de_notas(tmp_path):
    from markinho.__main__ import cli

    lista = tmp_path / "lista.txt"
    lista.write_bytes("Conceição Ramos\n".encode("cp1252"))
    doc = tmp_path / "doc.md"
    doc.write_text("Assinado por Conceição Ramos.", encoding="utf-8")
    out = tmp_path / "saida.md"
    assert cli([str(doc), "-o", str(out), "--anonimizar-lista", str(lista)]) == 0
    assert "Conceição" not in out.read_text(encoding="utf-8")


# ---------------------------------------------------------------- esquecer
def test_esquecer_so_o_escolhido(tmp_path):
    from PySide6.QtCore import QSettings

    from markinho.gui import forget_remembered

    s = QSettings(str(tmp_path / "s.ini"), QSettings.IniFormat)
    for k, v in {"dir/open": "/a/Processo Fulano", "dir/quick": "/b", "last_dir": "/a", "out_dir": "/c",
                 "anon/words": "Fulano", "anon/list_file": "/l.txt", "theme": "dark", "ui/lang": "pt"}.items():
        s.setValue(k, v)
    assert forget_remembered(s) == 4
    assert not any(s.contains(k) for k in ("dir/open", "dir/quick", "last_dir", "out_dir"))
    assert s.value("anon/words") == "Fulano" and s.value("theme") == "dark"
    assert forget_remembered(s, folders=False, words=True, list_file=True) == 2
    assert not s.contains("anon/words") and not s.contains("anon/list_file") and s.value("ui/lang") == "pt"
    assert forget_remembered(s, folders=True, words=True, list_file=True) == 0


def _win(tmp_path, monkeypatch):
    from PySide6.QtCore import QSettings

    from markinho.gui import MainWindow

    QSettings.setPath(QSettings.IniFormat, QSettings.UserScope, str(tmp_path))
    QSettings.setDefaultFormat(QSettings.IniFormat)
    return MainWindow()


def test_janela_esquecer_pelo_menu_ajuda(tmp_path, monkeypatch):
    from PySide6.QtCore import QTimer
    from PySide6.QtWidgets import QApplication, QCheckBox, QPushButton

    w = _win(tmp_path, monkeypatch)
    try:
        assert any(a.text().startswith("Esquecer pastas") for a in w._help_menu.actions())
        w.settings.setValue("dir/open", "/x")
        w.settings.setValue("anon/words", "Fulano")

        def click():
            dlg = w._forget_dlg
            boxes = dlg.findChildren(QCheckBox)
            assert boxes[0].isChecked() and not boxes[1].isChecked()      # pastas sim; lista só se pedir
            boxes[1].setChecked(True)
            dlg.findChild(QPushButton, "forgetGo").click()

        QTimer.singleShot(50, click)
        n = w.forget_dialog()
        QApplication.processEvents()
        assert n >= 2 and not w.settings.contains("dir/open") and not w.settings.contains("anon/words")
        assert "esqueceu" in w.statusBar().currentMessage()
        QTimer.singleShot(50, lambda: w._forget_dlg.reject())
        assert w.forget_dialog() == 0
    finally:
        w.close()


# ---------------------------------------------------------------- janela de opções
def _anon_dialog(tmp_path, markdown=None):
    from PySide6.QtCore import QSettings

    from markinho.gui_tools import AnonDialog

    s = QSettings(str(tmp_path / "s.ini"), QSettings.IniFormat)
    return s, AnonDialog(None, s, markdown=markdown)


def test_dialogo_escolher_juntar_e_salvar(tmp_path, monkeypatch):
    from PySide6.QtWidgets import QFileDialog, QMessageBox

    padrao = tmp_path / "padrao.txt"
    padrao.write_text(BASE, encoding="utf-8")
    s, dlg = _anon_dialog(tmp_path, markdown="Contrato de João da Silva e Maria Souza.")
    assert not dlg.b_merge.isEnabled() and "nenhuma" in dlg.list_info.text()
    monkeypatch.setattr(QFileDialog, "getOpenFileName", lambda *a, **k: (str(padrao), ""))
    dlg._pick_list()
    assert dlg.list_file == str(padrao) and "padrao.txt" in dlg.list_info.text() and dlg.b_merge.isEnabled()
    dlg._count()
    assert "1" in dlg.found.text()                                  # a lista padrão já conta no que foi achado
    dlg.words.setPlainText("Maria Souza\njoão da silva")
    # salvar: só as entradas novas
    novos = tmp_path / "novos.txt"
    monkeypatch.setattr(QFileDialog, "getSaveFileName", lambda *a, **k: (str(novos), ""))
    assert dlg._save_list() == str(novos)
    assert novos.read_text(encoding="utf-8").strip() == "Maria Souza"
    # juntar à lista padrão (com .bak) e limpar a caixa
    monkeypatch.setattr(QMessageBox, "question", lambda *a, **k: QMessageBox.Yes)
    monkeypatch.setattr(QMessageBox, "information", lambda *a, **k: None)
    assert dlg._merge_list() == 1
    assert "Maria Souza" in padrao.read_text(encoding="utf-8")
    assert (tmp_path / "padrao.txt.bak").read_text(encoding="utf-8") == BASE
    assert dlg.words.toPlainText() == ""
    assert dlg._merge_list() == 0                                   # nada novo
    dlg._accept()
    assert s.value("anon/list_file") == str(padrao)
    dlg._set_list("")
    assert dlg.options().list_file == "" and not dlg.b_nolist.isEnabled()


def test_dialogo_sem_padrao_salva_e_vira_padrao(tmp_path, monkeypatch):
    from PySide6.QtWidgets import QFileDialog, QMessageBox

    s, dlg = _anon_dialog(tmp_path)
    monkeypatch.setattr(QMessageBox, "information", lambda *a, **k: None)
    assert dlg._save_list() == ""                                   # caixa vazia: nada a salvar
    dlg.words.setPlainText("Ana Lima\n[EMPRESA]\nLoja Y")
    nova = tmp_path / "minha_lista.txt"
    monkeypatch.setattr(QFileDialog, "getSaveFileName", lambda *a, **k: (str(nova), ""))
    monkeypatch.setattr(QMessageBox, "question", lambda *a, **k: QMessageBox.Yes)
    assert dlg._save_list() == str(nova)
    assert dlg.list_file == str(nova) and dlg.words.toPlainText() == ""
    assert "Loja Y" in nova.read_text(encoding="utf-8")


def test_dialogo_lista_padrao_que_sumiu(tmp_path):
    s, _ = _anon_dialog(tmp_path)
    s.setValue("anon/list_file", str(tmp_path / "sumiu.txt"))
    from markinho.gui_tools import AnonDialog

    dlg = AnonDialog(None, s)
    assert "não pôde ser aberta" in dlg.list_info.text() and not dlg.b_merge.isEnabled() and dlg.b_nolist.isEnabled()
