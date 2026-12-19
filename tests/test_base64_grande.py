# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 dontstopbelieve — Markinho
"""`--images base64` com imagens pesadas avisa; pouco peso, pasta ou nenhuma imagem não avisam."""
import base64
import os

from markinho import convert
from markinho.postprocess import BIG_BASE64_BYTES, OutputOptions, big_base64_note


def _html(tmp_path, tamanho):
    png = bytes.fromhex("89504e470d0a1a0a") + os.urandom(tamanho)
    f = tmp_path / "d.html"
    f.write_text('<html><body><p>oi</p><img alt="f" src="data:image/png;base64,%s"></body></html>'
                 % base64.b64encode(png).decode(), encoding="utf-8")
    return f


def test_nota_para_arquivos_pesados():
    files = {"a.png": os.urandom(BIG_BASE64_BYTES + 1)}
    assert "somam" in big_base64_note("![x](a.png)\n", files)
    assert big_base64_note("![x](a.png)\n", {"a.png": b"x" * 1000}) is None


def test_base64_pesado_avisa_na_conversao(tmp_path):
    r = convert(_html(tmp_path, BIG_BASE64_BYTES), output=OutputOptions(images="base64"))
    assert any("somam" in w for w in r.warnings)


def test_pasta_ou_leve_nao_avisa(tmp_path):
    pesado = _html(tmp_path, BIG_BASE64_BYTES)
    assert not any("somam" in w for w in convert(pesado, output=OutputOptions(images="folder")).warnings)
    leve = _html(tmp_path / ".", 1000)
    assert not any("somam" in w for w in convert(leve, output=OutputOptions(images="base64")).warnings)
