# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 dontstopbelieve — Markinho
"""Janela “Ferramentas de PDF”."""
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
