# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 dontstopbelieve — Markinho
"""Ferramentas de PDF: pesquisável (OCR), compactar e nome pela ABNT."""
import shutil

import pytest
from PIL import Image, ImageDraw, ImageFont

from markinho import pdftools
from markinho.pdftools import PdfToolError, Reference, abnt_name

needs_tesseract = pytest.mark.skipif(shutil.which("tesseract") is None, reason="sem Tesseract")


def _scan_pdf(path, text="CONTRATO DE LOCACAO RESIDENCIAL", noise=False):
    img = Image.new("RGB", (1650, 2200), "white")
    d = ImageDraw.Draw(img)
    try:
        font = ImageFont.load_default(size=70)
    except TypeError:
        font = ImageFont.load_default()
    d.text((120, 300), text, fill="black", font=font)
    if noise:
        img = Image.blend(img, Image.effect_noise(img.size, 80).convert("RGB"), 0.25)
    img.save(path, resolution=200)
    return path


def test_abnt_modelos():
    ref = Reference(autor="Maria da Silva; João Souza Filho", titulo="Direito digital", subtitulo="uma introdução",
                    ano="2020", edicao="2", local="São Paulo", editora="Atlas")
    assert abnt_name(ref, "enxuto") == "SILVA et al. (2020) - Direito digital"
    assert abnt_name(ref, "medio") == "SILVA, Maria da; SOUZA FILHO, João. Direito digital - uma introdução. 2020"
    assert abnt_name(ref, "completo") == ("SILVA, Maria da; SOUZA FILHO, João. Direito digital - uma introdução. "
                                          "2. ed. São Paulo - Atlas, 2020")


def test_abnt_campos_faltando_e_caracteres_proibidos():
    assert abnt_name(Reference(titulo='Quem? "Nós": a/b'), "medio") == "Quem 'Nós' - a-b. [s.d.]"
    assert abnt_name(Reference(autor="Platão", titulo="A república"), "completo") == (
        "PLATÃO. A república. [S. l.] - [s. n.], [s.d.]")
    assert abnt_name(Reference(autor="SILVA, José", titulo="Obra", ano="1999"), "enxuto") == "SILVA (1999) - Obra"
    many = Reference(autor="A Um; B Dois; C Tres; D Quatro", titulo="Obra", ano="2001")
    assert abnt_name(many, "medio").startswith("UM, A et al.")
    with pytest.raises(PdfToolError):
        abnt_name(Reference(autor="X"), "medio")
    with pytest.raises(PdfToolError):
        abnt_name(Reference(titulo="X"), "gigante")


def test_abnt_nome_longo_cabe_na_nuvem():
    name = abnt_name(Reference(autor="A B", titulo="palavra " * 80, ano="2000"), "medio")
    assert len(name) <= pdftools.MAX_NAME + 1 and name.endswith("…")


def test_renomear_copia_e_nunca_substitui(tmp_path):
    src = tmp_path / "scan_0047.pdf"
    _scan_pdf(src)
    ref = Reference(autor="Ana Lima", titulo="Obra", ano="2010")
    novo = pdftools.rename_by_abnt(src, ref, "enxuto")
    assert src.exists() and novo.name == "LIMA (2010) - Obra.pdf" and novo.exists()       # cópia
    outro = pdftools.rename_by_abnt(src, ref, "enxuto")
    assert outro.name == "LIMA (2010) - Obra (2).pdf"                                      # nada foi substituído
    movido = pdftools.rename_by_abnt(src, Reference(titulo="Outra"), "medio", move=True)
    assert not src.exists() and movido.exists()


def test_compactar_reduz_e_nao_mexe_no_original(tmp_path):
    src = _scan_pdf(tmp_path / "pesado.pdf", noise=True)
    antes = src.read_bytes()
    rep = pdftools.compress(src, level="medio")
    assert rep.smaller and rep.after < rep.before and rep.images == 1
    assert src.read_bytes() == antes and rep.path.name == "pesado_compacto.pdf"
    assert "MB" in rep.summary()
    rep2 = pdftools.compress(src, level="forte", max_mb=0.0001)       # teto impossível: devolve o menor que deu
    assert not rep2.reached and rep2.after <= rep.after + 1000


def test_compactar_teto_de_tamanho_e_dpi(tmp_path):
    src = _scan_pdf(tmp_path / "a.pdf", noise=True)
    leve = pdftools.compress(src, level="leve", dst=tmp_path / "leve.pdf")
    teto = pdftools.compress(src, level="leve", max_mb=leve.after / 1_048_576 * 0.5, dst=tmp_path / "teto.pdf")
    assert teto.after < leve.after
    dpi = pdftools.compress(src, level="leve", dpi=72, dst=tmp_path / "dpi.pdf")
    assert dpi.after < leve.after and dpi.dpi == 72


def test_compactar_pdf_sem_imagem_fica_igual(tmp_path):
    from pypdf import PdfWriter

    w = PdfWriter()
    w.add_blank_page(595, 842)
    p = tmp_path / "vazio.pdf"
    w.write(p)
    rep = pdftools.compress(p)
    assert not rep.smaller and rep.path.read_bytes() == p.read_bytes() and "já estava otimizado" in rep.summary()


def test_erros_claros(tmp_path):
    with pytest.raises(PdfToolError):
        pdftools.compress(tmp_path / "nao_existe.pdf")
    (tmp_path / "x.txt").write_text("oi")
    with pytest.raises(PdfToolError):
        pdftools.make_searchable(tmp_path / "x.txt")
    src = _scan_pdf(tmp_path / "b.pdf")
    with pytest.raises(PdfToolError):
        pdftools.compress(src, level="enorme")
    with pytest.raises(PdfToolError):
        pdftools.compress(src, dpi=5)
    with pytest.raises(PdfToolError):
        pdftools.compress(src, max_mb=0)


def test_pdf_com_senha_e_recusado(tmp_path):
    from pypdf import PdfReader, PdfWriter

    w = PdfWriter(clone_from=PdfReader(str(_scan_pdf(tmp_path / "c.pdf"))))
    w.encrypt("segredo")
    p = tmp_path / "senha.pdf"
    w.write(p)
    with pytest.raises(PdfToolError, match="senha"):
        pdftools.compress(p)


@needs_tesseract
def test_pdf_pesquisavel(tmp_path):
    from pypdf import PdfReader

    src = _scan_pdf(tmp_path / "scan.pdf")
    antes = src.read_bytes()
    assert not PdfReader(str(src)).pages[0].extract_text().strip()
    prog = []
    rep = pdftools.make_searchable(src, progress=lambda a, b: prog.append((a, b)))
    assert rep.ocr_pages == 1 and rep.kept_pages == 0 and prog[-1] == (1, 1)
    out = PdfReader(str(rep.path))
    assert "CONTRATO" in out.pages[0].extract_text().upper()
    assert abs(float(out.pages[0].mediabox.width) - float(PdfReader(str(src)).pages[0].mediabox.width)) < 1
    assert src.read_bytes() == antes
    # PDF que já tem texto: a página é copiada sem OCR
    rep2 = pdftools.make_searchable(rep.path, dst=tmp_path / "de_novo.pdf")
    assert rep2.kept_pages == 1 and rep2.ocr_pages == 0


def test_cli_pdf(tmp_path, capsys):
    from markinho.__main__ import cli
    from markinho.pdftools import cli as pdf_cli

    src = _scan_pdf(tmp_path / "d.pdf", noise=True)
    assert pdf_cli(["compactar", str(src), "--nivel", "forte", "-o", str(tmp_path / "saida")]) == 0
    assert (tmp_path / "saida" / "d_compacto.pdf").is_file()
    assert pdf_cli(["nome", str(src), "--titulo", "Obra", "--autor", "Ana Lima", "--ano", "2001", "--so-mostrar"]) == 0
    assert capsys.readouterr().out.strip().endswith("LIMA, Ana. Obra. 2001.pdf")
    assert pdf_cli(["compactar", str(tmp_path / "nao.pdf")]) == 1
    assert "não é um arquivo PDF" in capsys.readouterr().err
    assert cli(["--version"]) == 0
