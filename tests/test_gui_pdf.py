# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 dontstopbelieve — Markinho
"""Janela “Ferramentas de PDF”."""
from pathlib import Path

import pytest
from PySide6.QtCore import QSettings

from markinho import gui_pdf
from tests.test_pdftools import _scan_pdf


@pytest.fixture
def dlg(tmp_path):
    src = _scan_pdf(tmp_path / "scan.pdf", noise=True)
    d = gui_pdf.PdfToolsDialog(None, QSettings("Markinho", "Markinho"), [str(src)])
    yield d, src
    d.deleteLater()


def test_lista_so_aceita_pdf_sem_repetir(dlg, tmp_path):
    d, src = dlg
    d._add_path(str(src))
    d._add_path(str(tmp_path / "nota.txt"))
    assert d.paths() == [str(src)]


def test_previa_do_nome_acompanha_os_campos(dlg):
    d, _ = dlg
    assert "título" in d.preview.text().lower()                    # sem título: diz o que falta
    d.f_autor.setText("Ana Lima")
    d.f_titulo.setText("Obra")
    d.f_ano.setText("2010")
    assert d.preview.text().endswith("LIMA, Ana. Obra. 2010.pdf")
    d.model.setCurrentIndex(0)
    assert d.preview.text().endswith("LIMA (2010) - Obra.pdf")


def test_renomear_copia_e_depois_move(dlg):
    d, src = dlg
    d.f_titulo.setText("Obra")
    d.f_autor.setText("Ana Lima")
    d.f_ano.setText("2010")
    assert d._rename().startswith("✔") and src.exists()
    d.move.setChecked(True)
    d.f_titulo.setText("Outra")
    assert d._rename().startswith("✔") and not src.exists()
    assert d.paths()[0].endswith("LIMA, Ana. Outra. 2010.pdf")        # a lista acompanha o novo nome


def test_executar_compactar_e_erro_vira_texto(dlg, tmp_path):
    d, src = dlg
    msg = gui_pdf.execute("compactar", str(src), {"level": "forte", "max_mb": None, "dpi": None})
    assert msg.startswith("✔") and "MB" in msg and (tmp_path / "scan_compacto.pdf").exists()
    assert gui_pdf.execute("compactar", str(tmp_path / "x.pdf"), {}).startswith("✘")


def test_compactar_pela_janela_em_segundo_plano(dlg, qtbot=None):
    from PySide6.QtWidgets import QApplication

    d, src = dlg
    d.level.setCurrentIndex(2)
    d._start("compactar")
    assert d._job is not None and not d.b_compress.isEnabled()
    d._job.wait(30000)
    for _ in range(50):                                # entrega os sinais pendentes
        QApplication.processEvents()
    assert "✔" in d.log.toPlainText() and d.b_compress.isEnabled()


def test_sem_arquivo_nao_inicia(dlg, monkeypatch):
    from PySide6.QtWidgets import QMessageBox

    d, _ = dlg
    d.files.clear()
    shown = []
    monkeypatch.setattr(QMessageBox, "information", lambda *a: shown.append(a[2]))
    d._start("compactar")
    assert shown and d._job is None


@pytest.fixture
def dados(tmp_path, monkeypatch):
    from markinho import pdftools

    monkeypatch.setattr(pdftools, "history_path", lambda: tmp_path / "dados" / "hist.json")
    monkeypatch.setattr(pdftools, "profiles_path", lambda: tmp_path / "dados" / "perfis.json")


def test_nome_em_lote_e_desfazer(dlg, tmp_path, dados):
    d, src = dlg
    outro = _scan_pdf(tmp_path / "outro.pdf", noise=True)
    d._add_path(str(outro))
    d.f_titulo.setText("Obra")
    d.f_autor.setText("Ana Lima")
    d.model.setCurrentIndex(0)
    d.move.setChecked(True)
    d.batch.setChecked(True)
    msg = d._rename()
    assert msg.count("✔") == 2 and not src.exists() and not outro.exists()
    assert {Path(p).name for p in d.paths()} == {"LIMA ([s.d.]) - Obra.pdf", "LIMA ([s.d.]) - Obra (2).pdf"}
    assert "voltou a se chamar" in d._undo() and outro.exists() ^ src.exists()


def test_perfil_salvo_e_carregado(dlg, monkeypatch, dados):
    from PySide6.QtWidgets import QInputDialog

    d, _ = dlg
    d.level.setCurrentIndex(2)
    d.use_max.setChecked(True)
    d.max_mb.setValue(3.0)
    d.gray.setChecked(True)
    monkeypatch.setattr(QInputDialog, "getText", staticmethod(lambda *a, **k: ("Tribunal X", True)))
    d._save_profile()
    d.level.setCurrentIndex(0)
    d.use_max.setChecked(False)
    d.gray.setChecked(False)
    d._load_profile()
    assert d.level.currentData() == "forte" and d.use_max.isChecked() and d.max_mb.value() == 3.0 and d.gray.isChecked()
    d._delete_profile()
    assert d.profile.findData("Tribunal X") < 0


def test_execute_sem_ganho_e_com_senha(tmp_path):
    from pypdf import PdfWriter

    w = PdfWriter()
    w.add_blank_page(595, 842)
    p = tmp_path / "v.pdf"
    w.write(p)
    assert gui_pdf.execute("compactar", str(p), {}).startswith("•")            # nada gravado
    w.encrypt("abc")
    q = tmp_path / "s.pdf"
    w.write(q)
    assert "senha" in gui_pdf.execute("compactar", str(q), {})
