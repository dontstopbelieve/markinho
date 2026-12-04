# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 dontstopbelieve — Markinho
"""OCR automático: o Tesseract lê só uma faixa da página para decidir; página limpa com letra miúda vai direto
para o PP-OCR (sem ler a página inteira duas vezes). Se o PP-OCR ler pouco, volta ao caminho antigo."""
from PIL import Image

from markinho import ocr


def _palavras(textos, top=500, altura=20):
    n = len(textos)
    return {"text": textos, "conf": [95] * n, "block_num": [1] * n, "par_num": [1] * n,
            "line_num": list(range(n)), "left": [10] * n, "width": [200] * n,
            "top": [top + 30 * k for k in range(n)], "height": [altura] * n}


def test_linhas_com_deslocamento():
    linhas = ocr._lines_from_data(_palavras(["um", "dois", ""]), dy=100)
    assert [ln["text"] for ln in linhas] == ["um", "dois"]
    assert linhas[0]["top"] == 600 and linhas[0]["bottom"] == 620


def _preparar(monkeypatch, pp_linhas):
    chamadas = {"tess": [], "pp": 0}

    def tess(img, lang, cfg):
        chamadas["tess"].append(img.size)
        textos = ["Linha de texto limpo"] * 8
        return _palavras(textos, top=50), 95.0

    def pp(img):
        chamadas["pp"] += 1
        return pp_linhas

    monkeypatch.setattr(ocr, "pick_backend", lambda b: "tesseract")
    monkeypatch.setattr(ocr, "ppocr_ready", lambda: True)
    monkeypatch.setattr(ocr, "_tess_data", tess)
    monkeypatch.setattr(ocr, "_rapid_lines", pp)
    return chamadas


def _pp(n, top=1100):
    return [{"text": "Linha de texto limpo", "x0": 10, "x1": 210, "top": top + 30 * k, "bottom": top + 30 * k + 20,
             "height": 20, "conf": 98.0, "chars": 20} for k in range(n)]


def test_pagina_limpa_vai_direto_para_o_pp_ocr(monkeypatch):
    chamadas = _preparar(monkeypatch, _pp(8))
    img = Image.new("RGB", (2000, 3000), "white")
    linhas = ocr.ocr_lines(img, "auto", "por+eng", enhance_img=False)
    assert linhas == _pp(8) and chamadas["pp"] == 1
    assert chamadas["tess"] == [(2000, int(3000 * 0.65) - int(3000 * 0.35))]   # só a faixa, uma vez


def test_pp_ocr_lendo_pouco_volta_ao_tesseract_sem_repetir(monkeypatch):
    chamadas = _preparar(monkeypatch, _pp(1))                                   # PP-OCR leu quase nada
    img = Image.new("RGB", (2000, 3000), "white")
    linhas = ocr.ocr_lines(img, "auto", "por+eng", enhance_img=False)
    assert chamadas["pp"] == 1                                                  # não roda o PP-OCR de novo
    assert chamadas["tess"][-1] == (2000, 3000) and len(linhas) == 8           # ficou a leitura inteira


def test_so_tesseract_nao_usa_a_amostra(monkeypatch):
    chamadas = _preparar(monkeypatch, _pp(8))
    img = Image.new("RGB", (2000, 3000), "white")
    ocr.ocr_lines(img, "tesseract", "por+eng", enhance_img=False)
    assert chamadas["pp"] == 0 and chamadas["tess"] == [(2000, 3000)]
