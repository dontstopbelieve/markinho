# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 dontstopbelieve — Markinho
"""PDF cortado no meio: recupera as páginas inteiras e avisa; PDF sem nada aproveitável continua sendo erro."""
from markinho import convert
from markinho.pdfrecover import recover

from make_pdf import make_pdf


def test_pdf_cortado_recupera_paginas_e_avisa(tmp_path):
    full = make_pdf(tmp_path / "inteiro.pdf", pages=30)
    data = full.read_bytes()
    cortado = tmp_path / "cortado.pdf"
    cortado.write_bytes(data[: len(data) * 3 // 4])
    r = convert(cortado)
    assert r.markdown.strip()
    assert any("incompleto" in w for w in r.warnings)
    assert r.source == cortado
    assert not (tmp_path / "cortado.pdf.tmp").exists()


def test_recover_devolve_so_paginas_inteiras(tmp_path):
    data = make_pdf(tmp_path / "a.pdf", pages=20).read_bytes()
    cortado = tmp_path / "c.pdf"
    cortado.write_bytes(data[: len(data) // 2])
    got = recover(cortado, tmp_path / "rec.pdf")
    assert got is not None and 0 < got[1] < 20


def test_pdf_inteiro_nao_passa_pelo_recuperador(tmp_path):
    r = convert(make_pdf(tmp_path / "ok.pdf", pages=2))
    assert not any("incompleto" in w for w in r.warnings)


def test_lixo_com_cabecalho_pdf_continua_erro(tmp_path):
    f = tmp_path / "lixo.pdf"
    f.write_bytes(b"%PDF-1.4\nnada aproveitavel aqui\n")
    assert recover(f, tmp_path / "x.pdf") is None


def test_recover_ignora_arquivo_que_nao_e_pdf(tmp_path):
    f = tmp_path / "a.pdf"
    f.write_bytes(b"PK\x03\x04 zip")
    assert recover(f, tmp_path / "x.pdf") is None
    assert recover(tmp_path / "nao_existe.pdf", tmp_path / "x.pdf") is None
