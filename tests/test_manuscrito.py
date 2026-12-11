# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 dontstopbelieve — Markinho
"""Pacote “Manuscrito”: leitor de letra de mão antiga (CRNN em NumPy) e o achador de linhas sem IA. As contas da
rede são conferidas contra uma versão lenta e óbvia, com pesos pequenos; os pesos de verdade (no repositório,
packaging/modelos/manuscrito) só precisam carregar e bater com o SHA-256 registrado."""
import hashlib
import json
import shutil
from pathlib import Path

import numpy as np
import pytest
from PIL import Image, ImageDraw

from markinho import manuscrito

ROOT = Path(__file__).resolve().parent.parent


# --------------------------------------------------------------------------- contas da rede
def test_convolucao_igual_a_conta_direta():
    rng = np.random.default_rng(1)
    x = rng.normal(size=(2, 5, 7)).astype(np.float32)
    w = rng.normal(size=(3, 2, 3, 3)).astype(np.float32)
    b = rng.normal(size=3).astype(np.float32)
    p = np.pad(x, ((0, 0), (1, 1), (1, 1)))
    ref = np.zeros((3, 5, 7), np.float32)
    for o in range(3):
        for i in range(5):
            for j in range(7):
                ref[o, i, j] = (p[:, i:i + 3, j:j + 3] * w[o]).sum() + b[o]
    assert np.allclose(manuscrito._conv3(x, w, b), ref, atol=1e-4)
    assert manuscrito._pool(np.arange(16, dtype=np.float32).reshape(1, 4, 4), 2, 1).tolist() == \
        [[[4, 5, 6, 7], [12, 13, 14, 15]]]


def test_lstm_igual_a_conta_direta():
    rng = np.random.default_rng(2)
    n, d, t = 3, 4, 5
    x = rng.normal(size=(t, d)).astype(np.float32)
    W, R, B = (rng.normal(size=s).astype(np.float32) for s in ((4 * n, d), (4 * n, n), (8 * n,)))

    def sig(z):
        return 1 / (1 + np.exp(-z))

    h, c, ref = np.zeros(n), np.zeros(n), []
    for k in reversed(range(t)):                       # direção de trás para a frente
        g = W @ x[k] + R @ h + B[:4 * n] + B[4 * n:]
        i, o, f, cc = sig(g[:n]), sig(g[n:2 * n]), sig(g[2 * n:3 * n]), np.tanh(g[3 * n:])
        c = f * c + i * cc
        h = o * np.tanh(c)
        ref.insert(0, h)
    assert np.allclose(manuscrito._lstm(x, W, R, B, True), np.array(ref), atol=1e-5)


def _modelo_pequeno(folder: Path, chars="ab ") -> None:
    rng = np.random.default_rng(3)
    w, cin = {}, 1
    for i, cout in enumerate((2, 2, 2, 2, 2)):
        w[f"c{i}w"] = rng.normal(0, 0.5, (cout, cin, 3, 3))
        w[f"c{i}b"] = rng.normal(0, 0.1, cout)
        cin = cout
    feat, n = 2 * 2, 3                                  # 64 px → 2 linhas depois dos 5 blocos; 2 canais
    for i in range(2):
        din = feat if i == 0 else 2 * n
        w[f"l{i}W"] = rng.normal(0, 0.5, (2, 4 * n, din))
        w[f"l{i}R"] = rng.normal(0, 0.5, (2, 4 * n, n))
        w[f"l{i}B"] = rng.normal(0, 0.1, (2, 8 * n))
    w["fcW"] = rng.normal(0, 1, (2 * n, len(chars) + 1))
    w["fcb"] = rng.normal(0, 0.1, len(chars) + 1)
    folder.mkdir(parents=True, exist_ok=True)
    np.savez(folder / "pesos.npz", **{k: v.astype(np.float16) for k, v in w.items()})
    (folder / "htr_por.json").write_text(json.dumps({"alfabeto": list(chars), "altura": 64, "branco": 0}),
                                         encoding="utf-8")


def test_leitor_junta_repetidos_e_tira_o_vazio(tmp_path):
    _modelo_pequeno(tmp_path)
    rd = manuscrito.Reader(tmp_path)
    img = np.zeros((64, 61), np.float32)
    lg = rd.logits(np.pad(img, ((0, 0), (0, 3))))
    assert lg.shape == (16, 4)                          # largura ÷ 4 passos; 3 letras + o “vazio”
    seq = [0, 1, 1, 0, 1, 2, 2, 3, 0]                   # vazio a a vazio a b b espaço vazio → “aab ”
    rd.logits = lambda _img: np.eye(4)[seq] * 10
    text, conf = rd.read(img)
    assert text == "aab " and 0.99 < conf <= 1
    assert rd.read(np.zeros((64, 4), np.float32)) == ("", 0.0)       # estreita demais: nem tenta


def test_formato_desconhecido_e_recusado(tmp_path):
    _modelo_pequeno(tmp_path)
    (tmp_path / "htr_por.json").write_text(json.dumps({"alfabeto": ["a"], "altura": 48, "branco": 0}))
    with pytest.raises(ValueError):
        manuscrito.Reader(tmp_path)


# --------------------------------------------------------------------------- achar as linhas
def _pagina(n_linhas=6, inclinacao=0.0, verso=False):
    img = Image.new("L", (1200, 900), 235)
    d = ImageDraw.Draw(img)
    rng = np.random.default_rng(4)
    if verso:                                           # tinta do verso: clara, espelhada, entre as linhas
        for k in range(n_linhas):
            y = 150 + k * 100
            for x in range(160, 1000, 30):
                d.ellipse((x, y, x + 18, y + 10), fill=205)
    for k in range(n_linhas):
        y0 = 100 + k * 100
        for x in range(150, 1050, 26):                  # “letras”: traços escuros de altura variada
            y = y0 + inclinacao * (x - 150)
            h = int(rng.integers(14, 30))
            d.rectangle((x, y, x + 14, y + h), fill=30)
    return np.asarray(img)


@pytest.mark.parametrize("inclinacao", [0.0, 0.04])
def test_acha_as_linhas_de_cima_para_baixo(inclinacao):
    lines = manuscrito.find_lines(_pagina(6, inclinacao))
    assert len(lines) == 6
    centros = [float(yy[600]) for _x0, _x1, yy, _u, _d in lines]
    assert centros == sorted(centros)
    for k, c in enumerate(centros):                    # cada linha no lugar certo, acompanhando a inclinação
        assert abs(c - (100 + k * 100 + inclinacao * 450 + 18)) < 20
    img = manuscrito.line_image(_pagina(6, inclinacao), lines[0])
    assert img.shape[0] == manuscrito.HEIGHT and img.max() <= 1 and img.min() >= 0


def test_tinta_do_verso_nao_vira_linha():
    assert len(manuscrito.find_lines(_pagina(6, verso=True))) == 6


def test_pagina_dupla_le_a_esquerda_antes_da_direita():
    esq, dir_ = _pagina(5)[:, 100:1100], _pagina(5)[:, 100:1100]
    dupla = np.hstack([esq, np.full((900, 200), 235, np.uint8), dir_])
    lines = manuscrito.find_lines(dupla)
    assert len(lines) == 10
    assert all(ln[1] < 1100 for ln in lines[:5]) and all(ln[0] > 1100 for ln in lines[5:])


def test_pagina_em_branco_nao_tem_linhas():
    assert manuscrito.find_lines(np.full((500, 400), 240, np.uint8)) == []


def test_page_lines_no_formato_do_ocr_e_descarta_inseguras(tmp_path, monkeypatch):
    class Falso:
        def __init__(self):
            self.n = 0

        def read(self, _img):
            self.n += 1
            return ("linha boa", 0.9) if self.n % 2 else ("mancha", 0.3)

    monkeypatch.setattr(manuscrito, "reader", lambda: Falso())
    out = manuscrito.page_lines(Image.fromarray(_pagina(4)))
    assert [ln["text"] for ln in out] == ["linha boa", "linha boa"]
    assert set(out[0]) == {"text", "x0", "x1", "top", "bottom", "height", "conf", "chars"}
    assert out[0]["top"] < out[1]["top"] and out[0]["conf"] == pytest.approx(90)


# --------------------------------------------------------------------------- pacote e OCR
def test_pesos_do_repositorio_conferem_e_carregam():
    src = ROOT / manuscrito.SOURCE_DIR
    for name, sha in manuscrito.SOURCE_SHA256.items():
        assert hashlib.sha256((src / name).read_bytes()).hexdigest() == sha, name
    assert set(manuscrito.PACK_FILES) <= {p.name for p in src.iterdir()}
    assert "CC BY 4.0" in (src / "AVISO.txt").read_text(encoding="utf-8")
    rd = manuscrito.Reader(src)
    assert rd.logits(np.zeros((64, 40), np.float32)).shape == (10, len(rd.chars) + 1)


def test_ocr_usa_o_manuscrito_so_quando_escolhido(tmp_path, monkeypatch):
    from markinho import ocr, packs

    monkeypatch.setattr(packs, "models_root", lambda: tmp_path)
    monkeypatch.setattr(manuscrito, "_READER", None)
    assert "manuscrito" not in ocr.available_backends()
    shutil.copytree(ROOT / manuscrito.SOURCE_DIR, tmp_path / manuscrito.MODEL_DIRNAME)
    monkeypatch.setattr(ocr, "_opencv_ok", lambda: True)
    assert manuscrito.available() and "manuscrito" in ocr.available_backends()
    assert ocr.pick_backend("auto") != "manuscrito"
    monkeypatch.setattr(manuscrito, "page_lines", lambda img: [{"text": "lido", "size": img.size}])
    assert ocr.ocr_lines(Image.new("RGB", (50, 40), "white"), backend="manuscrito") == \
        [{"text": "lido", "size": (50, 40)}]
    assert packs.PACKS_BY_ID["manuscrito"].units == (manuscrito.MODEL_DIRNAME,)


def test_montagem_recusa_operacao_estranha(tmp_path):
    onnx = pytest.importorskip("onnx")
    from onnx import TensorProto, helper

    g = helper.make_graph([helper.make_node("Softmax", ["x"], ["y"])], "g",
                          [helper.make_tensor_value_info("x", TensorProto.FLOAT, [1])],
                          [helper.make_tensor_value_info("y", TensorProto.FLOAT, [1])])
    onnx.save(helper.make_model(g), tmp_path / "m.onnx")
    (tmp_path / "m.json").write_text("{}")
    with pytest.raises(ValueError, match="Softmax"):
        manuscrito.convert(tmp_path / "m.onnx", tmp_path / "m.json", tmp_path / "saida")
