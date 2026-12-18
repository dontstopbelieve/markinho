# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 dontstopbelieve — Markinho
"""PDF protegido por senha: `convert(password=)`, `--senha` no terminal e o pedido de senha na janela."""
import contextlib
import io
import os
import time

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

TEXTO = "Cláusula primeira: o contratante pagará os honorários combinados em três parcelas mensais iguais."


@pytest.fixture
def pdf_com_senha(tmp_path):
    from reportlab.lib.pagesizes import A4
    from reportlab.pdfgen import canvas
    from pypdf import PdfReader, PdfWriter
    plain = tmp_path / "plain.pdf"
    c = canvas.Canvas(str(plain), pagesize=A4)
    c.drawString(72, 780, TEXTO)
    c.save()
    w = PdfWriter(clone_from=PdfReader(str(plain)))
    w.encrypt("segredo")
    f = tmp_path / "protegido.pdf"
    with open(f, "wb") as fh:
        w.write(fh)
    return f


def test_senha_certa_converte_e_errada_recusa(pdf_com_senha):
    from markinho import convert
    from markinho.core import ConversionError
    r = convert(pdf_com_senha, password="segredo")
    assert "honorários" in r.markdown and r.source == pdf_com_senha
    with pytest.raises(ConversionError) as e:
        convert(pdf_com_senha, password="errada")
    assert e.value.code == "pdf_com_senha"
    with pytest.raises(ConversionError):
        convert(pdf_com_senha)                                  # sem senha: erro de sempre


def test_senha_num_pdf_sem_protecao_segue_normal(tmp_path):
    from reportlab.pdfgen import canvas
    from markinho import convert
    f = tmp_path / "a.pdf"
    c = canvas.Canvas(str(f))
    c.drawString(72, 780, TEXTO)
    c.save()
    assert "honorários" in convert(f, password="qualquer").markdown


def test_terminal_com_senha(pdf_com_senha, tmp_path):
    from markinho.__main__ import cli
    err = io.StringIO()
    with contextlib.redirect_stderr(err):
        assert cli([str(pdf_com_senha), "-o", str(tmp_path / "s.md"), "--senha", "segredo"]) == 0
        assert cli([str(pdf_com_senha), "-o", str(tmp_path / "t.md"), "--senha", "errada"]) == 1
    assert "honorários" in (tmp_path / "s.md").read_text(encoding="utf-8")


def test_janela_pede_a_senha(pdf_com_senha, tmp_path, monkeypatch):
    pytest.importorskip("PySide6.QtWidgets")
    from PySide6 import QtWidgets
    from PySide6.QtCore import QSettings

    from markinho.gui import MainWindow
    QSettings.setPath(QSettings.IniFormat, QSettings.UserScope, str(tmp_path))
    QSettings.setDefaultFormat(QSettings.IniFormat)
    perguntas = []

    def fake(parent, titulo, texto, *a, **k):
        perguntas.append(texto)
        return ("segredo", True)

    monkeypatch.setattr(QtWidgets.QInputDialog, "getText", staticmethod(fake))
    app = QtWidgets.QApplication.instance()
    w = MainWindow()
    try:
        w.add_paths([str(pdf_com_senha)])
        w.convert_queue(False)                       # no modo Completo a fila espera o botão Converter
        fim = time.time() + 30
        while time.time() < fim and not any(e.result is not None for e in w.entries.values()):
            app.processEvents()
            time.sleep(0.02)
        e = next(iter(w.entries.values()))
        assert e.result is not None and "honorários" in e.result.markdown and not e.error
        assert len(perguntas) == 1
    finally:
        w.close()
