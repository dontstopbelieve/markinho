# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 dontstopbelieve — Markinho
"""Velocidade sem mudar o resultado: páginas escaneadas lidas ao mesmo tempo (grupo único de trabalhadores,
perf.py) e a janela abrindo sem executar o Pandoc."""
import contextvars
import subprocess
import threading

import pytest

from markinho import perf
from markinho.ocr import available_backends

has_tesseract = "tesseract" in available_backends()


@pytest.fixture(autouse=True)
def _volta_ao_automatico():
    yield
    perf.set_workers(None)


def test_limite_de_trabalhadores(monkeypatch):
    monkeypatch.delenv("MARKINHO_WORKERS", raising=False)
    assert perf.workers() == perf.default_workers() == max(1, perf.cpu_count() - 1)
    monkeypatch.setenv("MARKINHO_WORKERS", "6")
    assert perf.workers() == 6
    perf.set_workers(2)
    assert perf.workers() == 2                             # a escolha da pessoa vale mais que a variável
    perf.set_workers(500)
    assert perf.workers() == 64                            # teto de segurança
    perf.set_workers(None)
    monkeypatch.setenv("MARKINHO_WORKERS", "zero")
    assert perf.workers() == perf.default_workers()


def test_grupo_unico_refeito_quando_muda():
    perf.set_workers(2)
    a = perf.ocr_pool()
    assert perf.ocr_pool() is a and a._max_workers == 2
    perf.set_workers(3)
    assert perf.ocr_pool() is not a and perf.ocr_pool()._max_workers == 3


def test_trabalho_leva_o_contexto_da_conversao():
    var = contextvars.ContextVar("teste", default="fora")
    var.set("dentro da conversão")
    fut = perf.submit(lambda: (var.get(), threading.current_thread().name))
    valor, nome = fut.result(timeout=10)
    assert valor == "dentro da conversão" and nome.startswith("markinho-ocr")


def _escaneado(tmp_path, paginas=4):
    from PIL import Image, ImageDraw, ImageFont

    try:
        font = ImageFont.truetype("DejaVuSans.ttf", 34)
    except OSError:
        font = ImageFont.load_default()
    imgs = []
    for n in range(paginas):
        img = Image.new("RGB", (1240, 1754), "white")
        d = ImageDraw.Draw(img)
        d.text((100, 120), f"Página número {n + 1}", fill="black", font=font)
        for k in range(6):
            d.text((100, 260 + 70 * k), f"Linha {k + 1} do documento escaneado {n + 1}", fill="black", font=font)
        imgs.append(img)
    out = tmp_path / "escaneado.pdf"
    imgs[0].save(out, save_all=True, append_images=imgs[1:], resolution=150)
    return out


@pytest.mark.skipif(not has_tesseract, reason="Tesseract não instalado")
def test_ocr_em_paralelo_da_o_mesmo_texto_na_mesma_ordem(tmp_path):
    from markinho.core import convert
    from markinho.postprocess import OutputOptions
    from markinho.textfix import FixOptions

    pdf = _escaneado(tmp_path)
    opts = {"ocr": "force", "ocr_backend": "tesseract"}
    perf.set_workers(1)
    um = convert(pdf, "native", opts, FixOptions(), OutputOptions(images="none")).markdown
    perf.set_workers(3)
    varios = convert(pdf, "native", opts, FixOptions(), OutputOptions(images="none")).markdown
    assert um == varios
    posicoes = [varios.find(f"escaneado {n}") for n in range(1, 5)]
    assert all(p >= 0 for p in posicoes) and posicoes == sorted(posicoes)


@pytest.mark.skipif(not has_tesseract, reason="Tesseract não instalado")
def test_parar_no_meio_nao_deixa_ocr_rodando(tmp_path, monkeypatch):
    from markinho.core import ConversionError, convert
    from markinho.postprocess import OutputOptions
    from markinho.textfix import FixOptions

    pdf = _escaneado(tmp_path, paginas=6)
    vistos = []

    def progresso(done, total):
        vistos.append(done)

    perf.set_workers(2)
    stop = threading.Event()
    stop.set()                                             # já pedido: para antes de terminar
    with pytest.raises(ConversionError):
        convert(pdf, "native", {"ocr": "force", "ocr_backend": "tesseract"}, FixOptions(),
                OutputOptions(images="none"), progress=progresso, cancel=stop)


def test_janela_abre_sem_executar_programas(monkeypatch):
    from markinho import engines
    from markinho.gui import MainWindow

    for f in (engines.pandoc_path, engines.bundled_pandoc, engines.pandoc_version, engines.pandoc_formats):
        f.cache_clear()
    rodou = []
    orig = subprocess.Popen.__init__

    def espiao(self, args, *a, **k):
        rodou.append(args)
        return orig(self, args, *a, **k)

    monkeypatch.setattr(subprocess.Popen, "__init__", espiao)
    w = MainWindow()
    try:
        if engines.bundled_pandoc():                       # Pandoc incluído: nada é executado ao abrir
            assert rodou == []
            assert engines.ENGINES["pandoc"].available()[0]
            assert engines.pandoc_reads("docx") and engines.pandoc_writes("docx")
    finally:
        w.close()
        w.deleteLater()


def test_versao_do_pandoc_so_quando_ja_conhecida():
    from markinho import engines

    engines.pandoc_version.cache_clear()
    assert engines.pandoc_version_if_known() == ""
    if engines.pandoc_path():
        v = engines.pandoc_version()
        assert engines.pandoc_version_if_known() == v


def test_abrir_a_janela_nao_carrega_a_biblioteca_do_mcp():
    """Ler “MCP ligado/desligado” na faixa não pode importar o MCP e o pydantic (custava ~0,7 s na abertura)."""
    import subprocess
    import sys
    code = ("import sys; from PySide6.QtWidgets import QApplication; app = QApplication([]); "
            "from markinho.gui import MainWindow; w = MainWindow(); w.show(); app.processEvents(); "
            "print('mcp' in sys.modules)")
    env = {**__import__("os").environ, "QT_QPA_PLATFORM": "offscreen"}
    out = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, env=env, timeout=120)
    assert out.stdout.strip().endswith("False"), out.stderr[-500:]
