# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 dontstopbelieve — Markinho
"""Configurações › Desempenho › Uso do computador: Econômico, Equilibrado, Máximo ou Personalizado — páginas de
OCR e arquivos ao mesmo tempo; vale para a janela, o botão direito (perfil salvo) e o terminal (--nucleos)."""
import pytest

from markinho import perf
from markinho.quick import SettingsSnapshot


@pytest.fixture(autouse=True)
def _limpa():
    from PySide6.QtCore import QSettings

    s = QSettings("Markinho", "Markinho")
    for k in ("perf/profile", "perf/workers", "queue/threads"):
        s.remove(k)
    yield
    for k in ("perf/profile", "perf/workers", "queue/threads"):
        s.remove(k)
    perf.set_workers(None)


def test_perfis(monkeypatch):
    monkeypatch.setattr(perf, "cpu_count", lambda: 8)
    assert perf.profile_workers("economico") == 4 and perf.profile_files("economico") == 1
    assert perf.profile_workers("equilibrado") == 7 and perf.profile_files("equilibrado") == 4
    assert perf.profile_workers("maximo") == 8 and perf.profile_files("maximo") == 8
    assert perf.profile_workers("personalizado", 3) == 3 and perf.profile_files("personalizado", 2) == 2
    assert perf.profile_workers("personalizado") == 7                # sem número: como o equilibrado


def test_perfil_salvo_vale_fora_da_janela(monkeypatch):
    from PySide6.QtCore import QSettings

    monkeypatch.setattr(perf, "cpu_count", lambda: 8)
    monkeypatch.delenv("MARKINHO_WORKERS", raising=False)
    s = QSettings("Markinho", "Markinho")
    s.setValue("perf/profile", "maximo")
    assert perf.apply_settings(SettingsSnapshot(s)) == 8 and perf.workers() == 8
    s.setValue("perf/profile", "equilibrado")
    perf.apply_settings(SettingsSnapshot(s))
    assert perf.workers() == 7                                         # volta ao automático
    s.setValue("perf/profile", "invalido")
    assert perf.apply_settings(s) == 7


def test_janela_ajusta_os_numeros(monkeypatch):
    from markinho.gui import MainWindow

    w = MainWindow()
    try:
        p = w.panel
        assert p.perf_profile.currentData() == "equilibrado" and not p.threads.isEnabled()
        p.perf_profile.setCurrentIndex(p.perf_profile.findData("economico"))
        assert p.threads.value() == 1 and w.pool.maxThreadCount() == 1
        assert perf.workers() == perf.profile_workers("economico")
        assert w.settings.value("perf/profile") == "economico"
        p.perf_profile.setCurrentIndex(p.perf_profile.findData("personalizado"))
        assert p.perf_workers.isEnabled() and p.threads.isEnabled()
        p.perf_workers.setValue(1)
        assert perf.workers() == 1 and "núcleos" in p.perf_info.text()
    finally:
        w.close()
        w.deleteLater()


def test_terminal_nucleos(tmp_path, monkeypatch):
    import shutil
    from pathlib import Path

    from markinho.__main__ import cli

    monkeypatch.chdir(tmp_path)
    shutil.copy(Path(__file__).resolve().parent.parent / "exemplos" / "relatorio.docx", tmp_path / "r.docx")
    assert cli(["r.docx", "-o", "r.md", "--nucleos", "2"]) == 0
    assert perf.workers() == 2
