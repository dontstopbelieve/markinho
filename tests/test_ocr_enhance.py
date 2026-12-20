"""Tratamento da imagem antes do OCR: contraste, página torta, página de cabeça para baixo."""
from pathlib import Path

import pytest
from PIL import Image, ImageDraw, ImageFont

from markinho import convert
from markinho.ocr import available_backends, enhance, skew_angle

has_tesseract = "tesseract" in available_backends()
FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"


def _page(lines, size=36, fg=0, bg=255) -> Image.Image:
    font = ImageFont.truetype(FONT, size) if Path(FONT).exists() else ImageFont.load_default()
    im = Image.new("L", (1700, 120 + 70 * len(lines)), bg)
    d = ImageDraw.Draw(im)
    for i, t in enumerate(lines):
        d.text((80, 60 + 70 * i), t, fill=fg, font=font)
    return im


LINES = ["Relatório anual de gestão", "Educação, saúde e habitação",
         "Ações concluídas no período", "Informações para o conselho"]


def test_skew_angle_detects_rotation():
    page = _page(LINES)
    assert skew_angle(page) == 0.0
    tilted = page.rotate(3, resample=Image.BICUBIC, fillcolor=255)
    assert abs(skew_angle(tilted) + 3) <= 0.5      # gira -3° para endireitar


def test_enhance_keeps_size_and_grayscale():
    im = _page(LINES).convert("RGB")
    out = enhance(im)
    assert out.size == im.size and out.mode == "L"


@pytest.mark.skipif(not has_tesseract, reason="Tesseract não instalado")
def test_ocr_tilted_low_contrast_photo(tmp_path):
    # foto "ruim": cinza sobre cinza e 4° torta
    img = _page(LINES, fg=110, bg=170).rotate(4, resample=Image.BICUBIC, fillcolor=170)
    img.convert("RGB").save(tmp_path / "foto.png")
    md = convert(tmp_path / "foto.png", "native", {"image_embed_original": False}).markdown
    assert "Educação, saúde e habitação" in md and "Ações concluídas" in md


@pytest.mark.skipif(not has_tesseract, reason="Tesseract não instalado")
def test_ocr_upside_down_page(tmp_path):
    _page(LINES).rotate(180).save(tmp_path / "invertida.png")
    md = convert(tmp_path / "invertida.png", "native", {"image_embed_original": False}).markdown
    assert "Relatório anual de gestão" in md


@pytest.mark.skipif(not has_tesseract, reason="Tesseract não instalado")
def test_best_models_broken_falls_back(tmp_path, monkeypatch):
    """Pasta de modelos “best” com problema (ex.: caminho mal passado no Windows): usa os normais."""
    from markinho import ocr

    bad = tmp_path / "pasta com espaço" / "tessdata_best"
    bad.mkdir(parents=True)
    for lang in ("por", "eng"):
        (bad / f"{lang}.traineddata").write_bytes(b"isto nao e um modelo")
    monkeypatch.setenv("MARKINHO_TESSDATA_BEST", str(bad))
    ocr.tessdata_best_dir.cache_clear()
    try:
        lines = ocr.ocr_lines(_page(LINES).convert("RGB"), "tesseract", "por+eng", model="best")
    finally:
        ocr.tessdata_best_dir.cache_clear()
    assert "Relatório anual de gestão" in " ".join(ln["text"] for ln in lines)


def test_tessdata_arg_without_windows_quotes(monkeypatch):
    from markinho import ocr

    arg = ocr._tessdata_arg("/dados/pasta com espaço/tessdata_best")
    import shlex

    assert shlex.split(arg) == ["--tessdata-dir", "/dados/pasta com espaço/tessdata_best"]


def test_ocr_um_nucleo_por_tesseract_e_limite_de_tempo(monkeypatch):
    """4 conversões ao mesmo tempo com o Tesseract usando todos os núcleos quase paravam (27/11/2026)."""
    import os

    import pytest

    from markinho import ocr

    pytest.importorskip("pytesseract")
    pytesseract = ocr._pytesseract()
    # o limite vai só para o Tesseract; no programa todo ele quebrava o modelo de fórmulas (04/12/2026)
    assert pytesseract.pytesseract.environ is ocr.TESSERACT_ENV
    assert ocr.TESSERACT_ENV["OMP_THREAD_LIMIT"] == "1" or os.environ.get("OMP_THREAD_LIMIT")
    assert "OMP_THREAD_LIMIT" in dict(ocr.TESSERACT_ENV.items())
    calls = {}

    def lento(*a, **k):
        calls.update(k)
        raise RuntimeError("Tesseract process timeout")

    monkeypatch.setattr(pytesseract, "image_to_data", lento)
    from PIL import Image

    with pytest.raises(ocr.OcrTimeout):
        ocr._tess_data(Image.new("L", (10, 10), 255), "por", "")
    assert calls["timeout"] == ocr.TESS_TIMEOUT


def test_pagina_com_ocr_lento_e_pulada(tmp_path, monkeypatch):
    import pytest

    pytest.importorskip("reportlab")
    from reportlab.pdfgen.canvas import Canvas

    from markinho import ocr, pdf
    from markinho.core import convert

    target = tmp_path / "escaneado.pdf"
    c = Canvas(str(target))
    c.rect(100, 100, 200, 200, fill=1)        # página sem texto: vai para o OCR
    c.save()

    def lento(*a, **k):
        raise ocr.OcrTimeout("O OCR demorou mais de 180 s numa página e foi interrompido.")

    monkeypatch.setattr(pdf, "_ocr_page_blocks", lento)
    monkeypatch.setattr(ocr, "pick_backend", lambda *a, **k: "tesseract")
    res = convert(target, "native", {"ocr": "force"})
    assert any("demorou mais de" in w for w in res.warnings)


def test_limite_de_nucleos_nao_vaza_para_o_programa(monkeypatch):
    """Carregar o OCR não pode pôr OMP_THREAD_LIMIT no programa: o PyTorch lia e as fórmulas saíam vazias."""
    import subprocess
    import sys

    monkeypatch.delenv("OMP_THREAD_LIMIT", raising=False)
    code = ("import os, markinho.ocr as o; o._pytesseract(); "
            "print(os.environ.get('OMP_THREAD_LIMIT'), o.TESSERACT_ENV['OMP_THREAD_LIMIT'], "
            "o.TESSERACT_ENV['PATH'] == os.environ['PATH'], len(o.TESSERACT_ENV) == len(os.environ) + 1)")
    out = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, check=True).stdout.split()
    assert out == ["None", "1", "True", "True"]


def test_limite_escolhido_pela_pessoa_e_respeitado(monkeypatch):
    from markinho import ocr

    monkeypatch.setenv("OMP_THREAD_LIMIT", "3")
    assert ocr.TESSERACT_ENV["OMP_THREAD_LIMIT"] == "3"
    assert list(ocr.TESSERACT_ENV).count("OMP_THREAD_LIMIT") == 1


def test_small_text_scale_and_upscale():
    from markinho.ocr import scale_data, small_text_scale, upscale

    data = {"text": ["palavra"] * 10, "height": [12] * 10, "conf": [90] * 10,
            "left": [10] * 10, "top": [20] * 10, "width": [40] * 10}
    assert small_text_scale(data) == 2.0                           # 12 px → amplia (até 2×)
    assert small_text_scale({**data, "height": [26] * 10}) == 1.0   # tamanho bom: não mexe
    assert small_text_scale({**data, "text": ["a"] * 10}) == 1.0    # poucas palavras de verdade: não decide
    big = upscale(Image.new("L", (100, 50), 255), 1.5)
    assert big.size == (150, 75)                                   # mesma proporção (sem distorcer)
    back = scale_data({**data, "left": [30] * 10}, 0.5)
    assert back["left"][0] == 15 and back["height"][0] == 6 and back["text"] == data["text"]


@pytest.mark.skipif(not has_tesseract, reason="Tesseract não instalado")
def test_low_resolution_page_reads_at_least_as_well(monkeypatch):
    """Página em baixa resolução (letra de 10 px): a releitura ampliada não pode ler pior."""
    import difflib

    from markinho import ocr

    lines = ["O requerente solicita a revisão do processo número 1234,",
             "conforme documentos anexos e certidões do cartório local."] * 4
    page = _page(lines, size=10)
    gold = " ".join(lines)

    def score(flag):
        monkeypatch.setenv("MARKINHO_OCR_UPSCALE", flag)
        got = ocr.ocr_lines(page, "tesseract", "por")
        return difflib.SequenceMatcher(None, gold, " ".join(x["text"] for x in sorted(
            got, key=lambda x: (x["top"], x["x0"])))).ratio()

    assert score("1") >= score("0") - 0.005


def test_skew_angle_vai_ate_10_graus_com_precisao_de_um_quarto():
    page = _page(LINES)
    for graus in (1.5, -1.5, 7, -8):
        torta = page.rotate(graus, resample=Image.BICUBIC, fillcolor=255)
        assert abs(skew_angle(torta) + graus) <= 0.5, graus
    skew_angle(page.rotate(25, resample=Image.BICUBIC, fillcolor=255))      # além do limite: não dá erro


@pytest.mark.skipif(not has_tesseract, reason="Tesseract não instalado")
def test_ocr_de_pagina_inclinada_7_graus_150dpi(tmp_path):
    img = _page(LINES, size=26).rotate(7, resample=Image.BICUBIC, fillcolor=255)
    img.convert("RGB").save(tmp_path / "torta.png")
    md = convert(tmp_path / "torta.png", "native", {"image_embed_original": False}).markdown
    for palavra in ("Relatório", "Educação", "habitação", "Ações", "Informações"):
        assert palavra in md
