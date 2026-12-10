# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 dontstopbelieve — Markinho
"""O Tesseract chamado pelo Docling roda com uma linha de execução e tempo máximo (não trava o lote)."""
import subprocess
import sys

import pytest

from markinho import engines


def test_tame_run_passes_env_and_timeout(monkeypatch):
    seen = {}

    def fake_run(*a, **kw):
        seen.update(kw)
        return "ok"

    monkeypatch.setattr(subprocess, "run", fake_run)
    assert engines._TameSubprocess.run(["tesseract"]) == "ok"
    assert seen["env"]["OMP_THREAD_LIMIT"] == "1"
    assert seen["timeout"] > 0


def test_tame_timeout_becomes_called_process_error():
    tame = engines._TameSubprocess()
    with pytest.raises(subprocess.CalledProcessError):
        tame.run([sys.executable, "-c", "import time; time.sleep(5)"], timeout=0.2)
    assert tame.DEVNULL is subprocess.DEVNULL and tame.CalledProcessError is subprocess.CalledProcessError


def test_tame_docling_module():
    pytest.importorskip("docling")
    assert engines.tame_docling_tesseract()
    from docling.models.stages.ocr import tesseract_ocr_cli_model as mod

    assert isinstance(mod.subprocess, engines._TameSubprocess)
    assert engines.tame_docling_tesseract()  # de novo: não embrulha duas vezes
    assert isinstance(mod.subprocess, engines._TameSubprocess)
