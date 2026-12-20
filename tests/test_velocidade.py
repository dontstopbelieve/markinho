"""Velocidade da conversão (páginas por segundo): janela, terminal, --json e relatório do lote."""
import json
import os
import time
from types import SimpleNamespace

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")


def _res(starts=(), meta=None, seconds=2.0):
    return SimpleNamespace(page_starts=list(starts), metadata=meta or {}, seconds=seconds)


def test_paginas_pelas_marcas_ou_pelo_original():
    from markinho.report import page_count

    assert page_count(_res([(1, "a"), (2, "b"), (2, "c")], {"pages": 9})) == 2   # páginas pedidas, não o arquivo
    assert page_count(_res(meta={"pages": 5})) == 5
    assert page_count(_res(meta={"slides": 7})) == 7
    assert page_count(_res(meta={"sheets": 3})) is None                         # planilha não tem página
    assert page_count(_res(meta={"pages": 0})) is None
    assert page_count(SimpleNamespace()) is None


def test_velocidade_e_texto_no_idioma():
    from markinho import i18n
    from markinho.report import batch_speed_text, decimal, speed, speed_text

    assert speed(10, 4.0) == 2.5 and speed(None, 3) is None and speed(5, 0) is None
    assert decimal(2.5) == "2,5"
    assert speed_text(12, 6.0) == "12 páginas em 6,0 s (2,0 páginas/s)"
    assert speed_text(1, 0.5) == "1 página em 0,5 s (2,0 páginas/s)"       # singular sem “(s)”
    assert speed_text(None, 3.0) == "" and speed_text(3, 0) == ""
    # lote: soma as páginas e usa o tempo de relógio (em paralelo, não soma os tempos)
    assert batch_speed_text([_res(meta={"pages": 4}), _res(meta={"pages": 6}), _res()], 5.0) == \
        "10 páginas em 5,0 s (2,0 páginas/s)"
    try:
        i18n.set_language_for_tests("en")
        assert decimal(2.5) == "2.5"
        assert speed_text(3, 1.5) == "3 pages in 1.5 s (2.0 pages/s)"
    finally:
        i18n.set_language_for_tests("pt")


def test_relatorio_do_lote_tem_paginas_e_velocidade(tmp_path):
    from markinho import report
    from markinho.core import convert
    from markinho.gui import sample_document

    r = convert(sample_document("pt"))
    row = report.row(str(r.source), r)
    assert row["paginas"] >= 1 and row["velocidade"]
    report.to_csv([row], tmp_path / "r.csv")
    head = (tmp_path / "r.csv").read_text(encoding="utf-8-sig").splitlines()[0]
    assert "Páginas por segundo" in head
    assert report.row("x.docx", error="falhou")["velocidade"] == ""


def test_terminal_mostra_e_json_entrega(tmp_path, capsys):
    from markinho.__main__ import cli
    from markinho.gui import sample_document

    src = tmp_path / "c.pdf"
    src.write_bytes(sample_document("pt").read_bytes())
    code = cli([str(src), "-o", str(tmp_path / "c.md"), "--json"])
    out = capsys.readouterr()
    assert code == 0
    data = json.loads(out.out)
    f = data["files"][0]
    assert f["pages_converted"] >= 1 and f["pages_per_second"] > 0
    assert "páginas/s" in out.err


def test_janela_mostra_velocidade_no_fim_do_lote(tmp_path, monkeypatch):
    QtWidgets = pytest.importorskip("PySide6.QtWidgets")
    from PySide6.QtCore import QSettings

    from markinho import gui

    QSettings.setPath(QSettings.IniFormat, QSettings.UserScope, str(tmp_path))
    QSettings.setDefaultFormat(QSettings.IniFormat)
    app = QtWidgets.QApplication.instance()
    w = gui.MainWindow()
    try:
        src = tmp_path / "c.pdf"
        src.write_bytes(gui.sample_document("pt").read_bytes())
        w.add_paths([str(src)])
        w.convert_queue(False)
        end = time.time() + 30
        while (not w.entries or any(e.busy or e.result is None for e in w.entries.values())) and time.time() < end:
            app.processEvents()
            time.sleep(0.02)
        end = time.time() + 2
        while "páginas/s" not in w.statusBar().currentMessage() and time.time() < end:
            app.processEvents()
            time.sleep(0.02)
        assert "páginas/s" in w.statusBar().currentMessage()
        e = next(iter(w.entries.values()))
        item = w.list.item(0)
        assert "páginas/s" in item.toolTip()
        assert e.result is not None
    finally:
        w.close()
        w.deleteLater()
        app.processEvents()


def test_relatorio_traz_palavras_tabelas_e_ilegiveis(tmp_path):
    from markinho import convert, report
    f = tmp_path / "a.md"
    f.write_text("# T\n\numa duas três [não inteligível] quatro\n\n| a | b |\n|---|---|\n| 1 | 2 |\n", encoding="utf-8")
    row = report.row(str(f), convert(f))
    assert row["palavras"] >= 5 and row["tabelas"] == 1 and row["ilegiveis"] == 1
    assert row["paginas_ocr"] == "" and report.row("x.md", error="falhou")["palavras"] == ""
    csv_path = tmp_path / "r.csv"
    report.to_csv([row], csv_path)
    assert "Trechos não inteligíveis" in csv_path.read_text(encoding="utf-8-sig").splitlines()[0]
