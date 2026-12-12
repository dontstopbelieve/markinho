# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 dontstopbelieve — Markinho
"""OCR PP-OCR latino: regra do modo automático, modelos locais e leitura com acentos."""
import pytest

from markinho import ocr


def _lines(n, conf, height, chars=30):
    return [{"text": "x" * chars, "conf": conf, "height": height, "chars": chars} for _ in range(n)]


def test_regra_letra_miuda_em_pagina_limpa():
    assert ocr.prefer_ppocr(_lines(20, 88, 40), 3300)            # limpa e miúda: PP-OCR
    assert not ocr.prefer_ppocr(_lines(20, 88, 110), 3300)       # letra normal: Tesseract
    assert not ocr.prefer_ppocr(_lines(20, 45, 40), 3300)        # papel velho (confiança baixa): Tesseract
    assert not ocr.prefer_ppocr(_lines(2, 90, 40), 3300)         # quase sem texto
    assert not ocr.prefer_ppocr(_lines(20, 90, 40), 0)


def test_sem_modelos_nao_oferece_o_pp_ocr(monkeypatch, tmp_path):
    monkeypatch.setenv("MARKINHO_PPOCR", str(tmp_path / "nada"))
    monkeypatch.setattr(ocr, "_bundle_dirs", lambda: [tmp_path])
    monkeypatch.setenv("XDG_DATA_HOME", str(tmp_path / "usuario"))
    monkeypatch.setattr(ocr, "_has_module", lambda name: name != "rapidocr_onnxruntime")
    assert not ocr.ppocr_ready()
    assert "rapidocr" not in ocr.available_backends()


def test_modelos_achados_na_pasta(monkeypatch, tmp_path):
    d = tmp_path / "ppocr"
    d.mkdir()
    for name in (ocr.PPOCR_REC, ocr.PPOCR_DICT, ocr.PPOCR_DET):
        (d / name).write_bytes(b"x")
    monkeypatch.setenv("MARKINHO_PPOCR", str(d))
    assert ocr.ppocr_dir() == d and ocr._ppocr_det() == d / ocr.PPOCR_DET


def test_automatico_troca_para_pp_ocr_em_letra_miuda(monkeypatch):
    from PIL import Image

    if ocr.tesseract_cmd() is None:
        pytest.skip("sem Tesseract")
    monkeypatch.setattr(ocr, "prefer_ppocr", lambda lines, h: True)
    monkeypatch.setattr(ocr, "ppocr_ready", lambda: True)
    monkeypatch.setattr(ocr, "_tess_data", lambda img, tl, cfg: (
        {"text": ["Texto", "lido"], "conf": [90, 90], "block_num": [1, 1], "par_num": [1, 1], "line_num": [1, 1],
         "left": [0, 60], "top": [0, 0], "width": [50, 40], "height": [10, 10]}, 90.0))
    pp = [{"text": "Texto lido pelo PP-OCR", "x0": 0, "x1": 100, "top": 0, "bottom": 10, "height": 10,
           "conf": 95, "chars": 22}]
    monkeypatch.setattr(ocr, "_rapid_lines", lambda img: pp)
    img = Image.new("RGB", (200, 100), "white")
    assert ocr.ocr_lines(img, "auto", "por+eng", enhance_img=False) == pp
    # escolhendo o Tesseract à mão, não troca
    assert ocr.ocr_lines(img, "tesseract", "por+eng", enhance_img=False)[0]["text"] == "Texto lido"


def test_le_com_acentos_de_verdade():
    if not ocr.ppocr_ready():
        pytest.skip("modelos do PP-OCR não baixados (python packaging/baixar_modelos.py ppocr)")
    from PIL import Image, ImageDraw, ImageFont

    img = Image.new("RGB", (1400, 160), "white")
    try:
        font = ImageFont.truetype("DejaVuSans.ttf", 40)
    except OSError:
        pytest.skip("sem fonte")
    ImageDraw.Draw(img).text((30, 50), "Ação, não, coração, señal, München, élève", fill="black", font=font)
    ocr.refresh()
    text = " ".join(ln["text"] for ln in ocr.ocr_lines(img, "rapidocr", "por+eng"))
    for word in ("Ação", "não", "coração", "señal", "München", "élève"):
        assert word in text, text


# --------------------------------------------------------------------------- #
# markinho/ppocr.py: PP-OCR no OpenCV, sem ONNX Runtime nem RapidOCR
# --------------------------------------------------------------------------- #
def test_ctc_tira_repetidas_e_vazio():
    import numpy as np

    from markinho.ppocr import PPOCR

    eng = PPOCR.__new__(PPOCR)
    eng.chars = ["", "a", "b", " "]
    probs = np.zeros((6, 4), "float32")
    for t, k in enumerate([1, 1, 0, 1, 2, 3]):          # a a _ a b espaço → "aab "
        probs[t, k] = 0.9
    text, score = eng._ctc(probs)
    assert text == "aab " and abs(score - 0.9) < 1e-6
    assert eng._ctc(np.zeros((3, 4), "float32"))[0] == ""


def test_cantos_e_ordem_de_leitura():
    import numpy as np

    from markinho.ppocr import _order, _reading_order

    box = _order(np.array([[10, 20], [0, 0], [10, 0], [0, 20]], "float32"))
    assert box.tolist() == [[0, 0], [10, 0], [10, 20], [0, 20]]
    a = np.array([[100, 5], [150, 5], [150, 15], [100, 15]], "float32")      # direita, mesma linha
    b = np.array([[0, 8], [50, 8], [50, 18], [0, 18]], "float32")            # esquerda, 3 px abaixo
    c = np.array([[0, 60], [50, 60], [50, 70], [0, 70]], "float32")          # linha de baixo
    assert [x[0][0] for x in _reading_order([c, a, b])] == [0, 100, 0]


def test_parametros_do_detector_vem_do_modelo(tmp_path):
    from markinho.ppocr import PPOCR

    conf = tmp_path / "det.yml"
    conf.write_text("PostProcess:\n  thresh: 0.2\n  box_thresh: 0.45\n  unclip_ratio: 1.4\n  max_candidates: 3000\n"
                    "PreProcess:\n  transform_ops:\n  - DecodeImage: null\n  - NormalizeImage:\n"
                    "      mean: [0.485, 0.456, 0.406]\n      std: [0.229, 0.224, 0.225]\n", encoding="utf-8")
    eng = PPOCR.__new__(PPOCR)
    eng.mean, eng.std = (0.5,) * 3, (0.5,) * 3
    eng.thresh, eng.box_thresh, eng.unclip, eng.max_cand = 0.3, 0.5, 1.6, 1000
    eng._read_conf(conf)
    assert (eng.thresh, eng.box_thresh, eng.unclip, eng.max_cand) == (0.2, 0.45, 1.4, 3000)
    assert eng.mean == (0.485, 0.456, 0.406)


def test_download_confere_os_modelos(tmp_path, monkeypatch):
    import hashlib

    def fake(url, dest):
        from pathlib import Path

        Path(dest).write_bytes(b"PostProcess:\n  character_dict: [a, b]\n" if url.endswith(".yml") else b"modelo")

    yml = hashlib.sha256(b"PostProcess:\n  character_dict: [a, b]\n").hexdigest()
    onnx = hashlib.sha256(b"modelo").hexdigest()
    monkeypatch.setattr("urllib.request.urlretrieve", fake)
    monkeypatch.setattr(ocr, "PPOCR_FILES", {"rec.onnx": ("u/inference.onnx", onnx), "rec.yml": ("u/inference.yml", yml)})
    from conftest import baixar_modelos

    bm = baixar_modelos()
    out = bm.ppocr(tmp_path / "pp")
    assert (out / ocr.PPOCR_DICT).read_text(encoding="utf-8") == "a\nb"
    monkeypatch.setattr(ocr, "PPOCR_FILES", {"det.onnx": ("u/inference.onnx", "0" * 64)})
    with pytest.raises(RuntimeError):
        bm.ppocr(tmp_path / "pp")
    assert not (tmp_path / "pp" / "det.onnx").exists()


def test_detector_antigo_ainda_funciona(monkeypatch, tmp_path):
    d = tmp_path / "ppocr"
    d.mkdir()
    for name in (ocr.PPOCR_REC, ocr.PPOCR_DICT, ocr.PPOCR_DET_OLD):
        (d / name).write_bytes(b"x")
    monkeypatch.setenv("MARKINHO_PPOCR", str(d))
    assert ocr._ppocr_det() == d / ocr.PPOCR_DET_OLD


def test_sem_opencv_5_nao_oferece(monkeypatch):
    import cv2

    monkeypatch.setattr(cv2, "__version__", "4.10.0")
    assert ocr._opencv_ok() is False


def test_variaveis_de_pasta_so_valem_no_codigo_fonte(monkeypatch, tmp_path):
    """No programa instalado (frozen) as pastas de modelos vindas de fora são ignoradas."""
    import sys

    from markinho import ocr

    monkeypatch.setenv("MARKINHO_PPOCR", str(tmp_path))
    assert ocr.dev_env("MARKINHO_PPOCR") == str(tmp_path)
    monkeypatch.setattr(sys, "frozen", True, raising=False)
    assert ocr.dev_env("MARKINHO_PPOCR") is None
