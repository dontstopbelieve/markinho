# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 dontstopbelieve — Markinho
"""Preparo adaptativo da imagem: perfil da página, variantes, escolha pela evidência do próprio OCR."""
import pytest
from PIL import Image, ImageDraw

from markinho import ocr, preparo


def _pagina(contraste=255):
    img = Image.new("L", (400, 300), 255 if contraste == 255 else 200)
    d = ImageDraw.Draw(img)
    for y in range(20, 280, 30):
        d.text((20, y), "Companhia de Navegação", fill=0 if contraste == 255 else 150)
    return img


def _data(palavras):
    return {"text": [w for w, _ in palavras], "conf": [c for _, c in palavras]}


def test_perfil_distingue_contraste():
    forte, fraco = preparo.perfil(_pagina()), preparo.perfil(_pagina(contraste=0))
    assert forte["contraste"] > fraco["contraste"] and forte["nitidez"] > 0


def test_ordem_depende_do_perfil():
    assert preparo.ordem({"nitidez": 500, "contraste": 200, "fundo": 5})[0] == "binaria"
    assert preparo.ordem({"nitidez": 500, "contraste": 60, "fundo": 5})[0] == "fundo"
    assert "nitidez" in preparo.ordem({"nitidez": 10, "contraste": 200, "fundo": 5})
    assert len(preparo.ordem({"nitidez": 10, "contraste": 60, "fundo": 90})) == preparo.MAX_TESTES


@pytest.mark.parametrize("nome", preparo.VARIANTES)
def test_variantes_mantem_o_tamanho(nome):
    img = _pagina()
    out = preparo.preparar(img, nome)
    assert out.size == img.size and out.mode == "L"


def test_variante_desconhecida():
    with pytest.raises(ValueError):
        preparo.preparar(_pagina(), "inventada")


def test_evidencia_conta_so_o_que_o_leitor_leu_bem():
    assert preparo.evidencia(_data([("Companhia", 90), ("xzq", 10), ("-", 95)])) == 9 - 1.5
    assert preparo.evidencia(_data([("ruim", 45)])) == 0


def test_escolher_fica_com_a_variante_de_mais_evidencia():
    base = _data([("Companhia", 50), ("rcsolvcu", 20)])
    boa = _data([("Companhia", 90), ("resolveu", 85)])
    pior = _data([("Cornpanhia", 50)])
    lidas = {"fundo": (pior, 40.0), "clahe": (boa, 88.0), "binaria": (pior, 30.0), "nitidez": (pior, 30.0)}
    ordem_lida = []

    def ler(im):
        ordem_lida.append(1)
        return lidas["clahe"] if len(ordem_lida) == 2 else lidas["fundo"]

    d, c, nome, antes = preparo.escolher(_pagina(contraste=0), base, 40.0, ler)
    assert d is boa and c == 88.0 and nome == "clahe"            # página de pouco contraste: testa fundo, clahe, binaria
    assert antes == 40.0 and len(ordem_lida) == preparo.MAX_TESTES


def test_escolher_mantem_original_sem_ganho_claro():
    base = _data([("Companhia", 70), ("resolveu", 70)])
    d, c, nome, _ = preparo.escolher(_pagina(), base, 70.0, lambda im: (_data([("Companhia", 70)]), 70.0))
    assert d is base and nome == "original" and c == 70.0


def test_escolher_nao_testa_pagina_confiante():
    base = _data([("Companhia", 95)])
    chamadas = []
    d, _, nome, _ = preparo.escolher(_pagina(), base, 95.0, lambda im: chamadas.append(1))
    assert nome == "original" and not chamadas


def test_opcoes_ligam_o_adaptativo(monkeypatch):
    from markinho import core

    assert not ocr.adaptativo()
    tok = core._OPTIONS.set({"ocr_adaptativo": True})
    try:
        assert ocr.adaptativo()
    finally:
        core._OPTIONS.reset(tok)
    tok = core._OPTIONS.set({"ocr_ilegivel": "reler"})
    try:
        assert ocr.adaptativo() and ocr.ilegivel_mode() == "palavra"
    finally:
        core._OPTIONS.reset(tok)


def test_preset_qualidade_nao_liga_o_adaptativo_sem_prova():
    """Medido em 13/12/2026 (olmOCR-bench, escaneados antigos): a escolha automática não superou a leitura original."""
    from markinho.presets import PRESETS

    assert "ocr_adaptativo" not in PRESETS["qualidade"].engine_options["native"]
