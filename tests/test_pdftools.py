# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 dontstopbelieve — Markinho
"""Ferramentas de PDF: pesquisável (OCR), compactar e nome pela ABNT."""
import shutil

import pytest
from PIL import Image, ImageDraw, ImageFont

from markinho import pdftools
from markinho.pdftools import PdfToolError, Reference, abnt_name, abnt_name_info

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
    rep = pdftools.compress(src, level="forte")
    assert rep.path is not None and rep.after < rep.before and rep.images == 1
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


def test_compactar_sem_ganho_nao_cria_copia(tmp_path):
    from pypdf import PdfWriter

    w = PdfWriter()
    w.add_blank_page(595, 842)
    p = tmp_path / "vazio.pdf"
    w.write(p)
    rep = pdftools.compress(p)
    assert rep.path is None and "já estava otimizado" in rep.summary() and "nada foi gravado" in rep.summary()
    assert [f.name for f in tmp_path.iterdir()] == ["vazio.pdf"]            # nenhuma cópia nem sobra temporária


def test_compactar_que_ja_cabe_no_teto_nao_cria_copia(tmp_path):
    src = _scan_pdf(tmp_path / "pequeno.pdf")
    rep = pdftools.compress(src, max_mb=50)
    assert rep.path is None and rep.fits_already and "já cabe em 50 MB" in rep.summary()
    forcada = pdftools.compress(src, max_mb=50, dpi=72, dst=tmp_path / "f.pdf")       # pediu DPI: entrega mesmo assim
    assert forcada.path is not None


def test_mb_conta_um_milhao_de_bytes():
    assert pdftools.MB == 1_000_000


def test_compactar_so_troca_imagem_que_ganha_10_por_cento(tmp_path):
    # imagem já pequena e limpa (quase só branco): recomprimir não ganha 10% → nada muda, nada é gravado
    src = _scan_pdf(tmp_path / "limpo.pdf", noise=False)
    rep = pdftools.compress(src, level="leve")
    assert rep.path is None or rep.images == 0 or rep.after < rep.before * 0.9


def test_compactar_cinza_reduz_pdf_colorido(tmp_path):
    src = tmp_path / "cor.pdf"
    img = Image.effect_noise((1650, 2200), 80).convert("RGB")
    r, g, b = img.split()
    Image.merge("RGB", (r, g.point(lambda v: 255 - v), b)).save(src, resolution=200)
    colorido = pdftools.compress(src, level="leve", dst=tmp_path / "c.pdf")
    cinza = pdftools.compress(src, level="leve", gray=True, dst=tmp_path / "g.pdf")
    assert cinza.after < colorido.after


def test_conferencia_descarta_copia_ruim(tmp_path, monkeypatch):
    src = _scan_pdf(tmp_path / "x.pdf", noise=True)
    calls = {"n": 0}

    def fake(page):
        calls["n"] += 1
        return 1000 if calls["n"] == 1 else 0                 # o original “tem texto”; a cópia “perdeu”
    monkeypatch.setattr(pdftools, "_page_chars", fake)
    with pytest.raises(PdfToolError, match="conferência"):
        pdftools.compress(src, level="forte")
    assert [f.name for f in tmp_path.iterdir()] == ["x.pdf"]          # nada ficou no disco


def _signed_pdf(path):
    from pypdf import PdfReader, PdfWriter
    from pypdf.generic import ArrayObject, DictionaryObject, ByteStringObject, NameObject, NumberObject, TextStringObject

    w = PdfWriter(clone_from=PdfReader(str(_scan_pdf(path))))
    sig = DictionaryObject({NameObject("/Type"): NameObject("/Sig"), NameObject("/Filter"): NameObject("/Adobe.PPKLite"),
                            NameObject("/ByteRange"): ArrayObject([NumberObject(0), NumberObject(10), NumberObject(20),
                                                                   NumberObject(30)]),
                            NameObject("/Contents"): ByteStringObject(b"\x00" * 8)})
    field = DictionaryObject({NameObject("/FT"): NameObject("/Sig"), NameObject("/T"): TextStringObject("Assinatura1"),
                              NameObject("/V"): w._add_object(sig), NameObject("/Subtype"): NameObject("/Widget"),
                              NameObject("/Rect"): ArrayObject([NumberObject(0)] * 4)})
    w._root_object[NameObject("/AcroForm")] = DictionaryObject({
        NameObject("/Fields"): ArrayObject([w._add_object(field)]), NameObject("/SigFlags"): NumberObject(3)})
    w.write(path)
    return path


def test_pdf_assinado_e_recusado_a_menos_que_permitido(tmp_path):
    src = _signed_pdf(tmp_path / "assinado.pdf")
    assert pdftools.signature_count(src) == 1
    assert pdftools.signature_count(_scan_pdf(tmp_path / "livre.pdf")) == 0
    with pytest.raises(pdftools.SignedPdfError, match="assinatura digital"):
        pdftools.compress(src, level="forte")
    with pytest.raises(pdftools.SignedPdfError):
        pdftools.make_searchable(src)
    antes = src.read_bytes()
    rep = pdftools.compress(src, level="forte", allow_signed=True, dst=tmp_path / "ok.pdf")
    assert rep.path is not None                                   # gravou, porque a pessoa permitiu
    assert "NÃO a tem" in rep.summary()                              # a cópia avisa que perdeu a assinatura
    padrao = pdftools.compress(src, level="forte", allow_signed=True)         # nome padrão: diz no nome
    assert padrao.path.name == "assinado_compacto_sem-assinatura.pdf"
    livre = pdftools.compress(_scan_pdf(tmp_path / "livre2.pdf", noise=True), level="forte")
    assert livre.path.name == "livre2_compacto.pdf" and "NÃO a tem" not in livre.summary()
    assert src.read_bytes() == antes
    # renomear continua permitido: não altera o conteúdo
    assert pdftools.rename_by_abnt(src, Reference(titulo="Obra"), "enxuto").exists()


def test_campo_de_assinatura_vazio_nao_conta(tmp_path):
    from pypdf import PdfReader, PdfWriter
    from pypdf.generic import ArrayObject, DictionaryObject, NameObject, TextStringObject

    w = PdfWriter(clone_from=PdfReader(str(_scan_pdf(tmp_path / "a.pdf"))))
    campo = DictionaryObject({NameObject("/FT"): NameObject("/Sig"), NameObject("/T"): TextStringObject("vazio")})
    w._root_object[NameObject("/AcroForm")] = DictionaryObject({NameObject("/Fields"): ArrayObject([w._add_object(campo)])})
    w.write(tmp_path / "vazio.pdf")
    assert pdftools.signature_count(tmp_path / "vazio.pdf") == 0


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


def _first_word_box(pdf_path, word="CONTRATO"):
    """Caixa (esq, base, dir, topo), em pontos do espaço da página, da primeira ocorrência de `word` (PDFium)."""
    import pypdfium2 as pdfium

    doc = pdfium.PdfDocument(str(pdf_path))
    tp = doc[0].get_textpage()
    found = tp.search(word).get_next()
    assert found is not None, "texto não encontrado"
    idx, count = found
    boxes = [tp.get_charbox(idx + k) for k in range(count)]
    tp.close()
    doc.close()
    return min(b[0] for b in boxes), min(b[1] for b in boxes), max(b[2] for b in boxes), max(b[3] for b in boxes)


def _near(a, b, tol=14):
    return all(abs(x - y) <= tol for x, y in zip(a, b))


@needs_tesseract
def test_ocr_nao_refaz_a_imagem_e_o_texto_fica_no_lugar(tmp_path):
    from pypdf import PdfReader

    src = _scan_pdf(tmp_path / "scan.pdf")
    rep = pdftools.make_searchable(src)
    orig = PdfReader(str(src)).pages[0]["/Resources"]["/XObject"]
    novo = PdfReader(str(rep.path)).pages[0]["/Resources"]["/XObject"]
    o = [orig[k].get_object() for k in orig][0]
    n = [novo[k].get_object() for k in novo][0]
    assert o.get_data() == n.get_data() and o["/Filter"] == n["/Filter"]      # a imagem é a mesma, byte a byte
    box = _first_word_box(rep.path)
    assert _near(box, (43, 640, 160, 690), tol=30)                              # onde está a palavra na imagem (≈ 43 pt, topo ≈ 684)


@needs_tesseract
def test_ocr_em_pagina_girada_e_com_recorte(tmp_path):
    from pypdf import PdfReader, PdfWriter
    from pypdf.generic import RectangleObject

    base = _scan_pdf(tmp_path / "base.pdf")
    ref = _first_word_box(pdftools.make_searchable(base, dst=tmp_path / "ref.pdf").path)     # página em pé, sem rotação

    # página com /Rotate 90 que, vista, aparece em pé: a imagem foi gravada girada
    up = Image.new("RGB", (1650, 2200), "white")
    ImageDraw.Draw(up).text((120, 300), "CONTRATO DE LOCACAO RESIDENCIAL", fill="black",
                            font=ImageFont.load_default(size=70))
    up.rotate(90, expand=True).save(tmp_path / "gir.pdf", resolution=200)
    w = PdfWriter(clone_from=PdfReader(str(tmp_path / "gir.pdf")))
    w.pages[0].rotate(90)
    w.write(tmp_path / "gir90.pdf")
    rep = pdftools.make_searchable(tmp_path / "gir90.pdf")
    box = _first_word_box(rep.path)                      # no espaço da página sem rotação: (u_esq, v_base, u_dir, v_topo)
    wu = float(PdfReader(str(tmp_path / "gir90.pdf")).pages[0].mediabox.width)
    # visto (x, y) = (v, wu − u)  ⇒  u = wu − y, v = x
    assert _near(box, (wu - ref[3], ref[0], wu - ref[1], ref[2]), tol=40)

    # recorte: a caixa visível não começa em (0, 0)
    r = PdfReader(str(base)).pages[0]
    w = PdfWriter(clone_from=PdfReader(str(base)))
    w.pages[0].cropbox = RectangleObject([20, 20, float(r.mediabox.width), float(r.mediabox.height)])
    w.write(tmp_path / "corte.pdf")
    rep = pdftools.make_searchable(tmp_path / "corte.pdf")
    assert _near(_first_word_box(rep.path), ref, tol=30)          # o texto continua onde a imagem tem a palavra


# ---------------------------------------------------------------- Camada 2
@pytest.fixture
def dados(tmp_path, monkeypatch):
    """Histórico e perfis num lugar de teste (nunca na pasta de dados da pessoa)."""
    monkeypatch.setattr(pdftools, "history_path", lambda: tmp_path / "dados" / "hist.json")
    monkeypatch.setattr(pdftools, "profiles_path", lambda: tmp_path / "dados" / "perfis.json")
    return tmp_path


def test_nome_acentos_em_nfc_e_nomes_reservados():
    import unicodedata

    solto = unicodedata.normalize("NFD", "Amélia")
    nome = abnt_name(Reference(autor="Ana Lima", titulo=solto, ano="2000"), "enxuto")
    assert unicodedata.is_normalized("NFC", nome) and "Amélia" in nome
    nome, notas = pdftools.abnt_name_info(Reference(titulo="NUL"), "completo")
    assert not notas or "reservado" in " ".join(notas)
    assert pdftools._forbidden("NUL") and pdftools._forbidden("~$tese") and pdftools._forbidden("desktop.ini")
    assert pdftools._forbidden("a_vti_b") and pdftools._forbidden("x.lock") and not pdftools._forbidden("Obra")


def test_ano_incerto_segue_a_nbr():
    assert pdftools._year("1995?") == "[ca. 1995]"
    assert pdftools._year("ca. 1995") == "[ca. 1995]"
    assert pdftools._year("c1995") == "[ca. 1995]"
    assert pdftools._year("199-") == "[199-]" and pdftools._year("19--") == "[19--]"
    assert pdftools._year("1995") == "1995" and pdftools._year("") == "[s.d.]"
    assert "?" not in abnt_name(Reference(autor="A B", titulo="T", ano="1995?"), "medio")


def test_corte_do_nome_nunca_e_silencioso():
    nome, notas = pdftools.abnt_name_info(Reference(autor="A B", titulo="palavra " * 60, ano="2000"), "medio")
    assert nome.endswith("…") and any("encurtado" in n for n in notas)
    # nome curto: sem avisos
    assert pdftools.abnt_name_info(Reference(autor="A B", titulo="Obra", ano="2000"), "medio")[1] == []


def test_limite_de_bytes_e_de_caminho(tmp_path):
    grego = "Ἀριστοτέλους " * 30
    nome, notas = pdftools.abnt_name_info(Reference(titulo=grego), "enxuto", max_chars=400)
    assert len((nome + ".pdf").encode("utf-8")) <= 255 and any("255 bytes" in n for n in notas)
    fundo = tmp_path / ("p" * (150 - len(str(tmp_path)) - 1))        # caminho de 150 caracteres
    nome, notas = pdftools.abnt_name_info(Reference(autor="A B", titulo="titulo " * 30, ano="2000"), "medio", fundo)
    assert len(str(fundo)) + 1 + len(nome) + 4 <= pdftools.WIN_PATH and any("Windows" in n for n in notas)
    absurdo = tmp_path / ("x" * 240)
    with pytest.raises(PdfToolError, match="longo demais"):
        pdftools.abnt_name_info(Reference(titulo="Obra"), "enxuto", absurdo)


def test_renomear_avisa_o_que_encurtou(dados):
    src = _scan_pdf(dados / "a.pdf")
    notas: list[str] = []
    pdftools.rename_by_abnt(src, Reference(autor="A B", titulo="palavra " * 60), "medio", notes=notas)
    assert any("encurtado" in n for n in notas)


def test_desfazer_renomeacao(dados):
    src = _scan_pdf(dados / "scan_0047.pdf")
    novo = pdftools.rename_by_abnt(src, Reference(autor="Ana Lima", titulo="Obra", ano="2010"), "enxuto", move=True)
    assert not src.exists() and novo.exists()
    atual, volta = pdftools.undo_rename()
    assert volta == src and src.exists() and not novo.exists()
    with pytest.raises(PdfToolError, match="Não há renomeação"):
        pdftools.undo_rename()


def test_desfazer_nao_adivinha(dados):
    src = _scan_pdf(dados / "a.pdf")
    novo = pdftools.rename_by_abnt(src, Reference(titulo="Obra"), "enxuto", move=True)
    _scan_pdf(src)                                                     # alguém criou outro arquivo com o nome antigo
    with pytest.raises(PdfToolError, match="Já existe"):
        pdftools.undo_rename()
    assert novo.exists()                                               # nada foi mexido
    novo.unlink()                                                      # o arquivo renomeado sumiu
    with pytest.raises(PdfToolError, match="não está mais"):
        pdftools.undo_rename()


def test_perfis_de_compactacao(dados):
    assert pdftools.load_profiles() == {}
    pdftools.save_profile("Tribunal X", "forte", 10.0, 150, True)
    assert pdftools.load_profiles()["Tribunal X"] == {"nivel": "forte", "teto": 10.0, "dpi": 150, "cinza": True}
    with pytest.raises(PdfToolError):
        pdftools.save_profile("  ", "forte")
    with pytest.raises(PdfToolError):
        pdftools.save_profile("ok", "enorme")
    assert pdftools.delete_profile("Tribunal X") and not pdftools.delete_profile("Tribunal X")


def test_cli_perfil_desfazer_e_senha(dados, capsys, monkeypatch):
    from markinho.pdftools import cli as pdf_cli

    assert pdf_cli(["compactar", "--salvar-perfil", "p1", "--nivel", "forte", "--teto", "0.5"]) == 0
    assert pdf_cli(["perfis"]) == 0 and "p1: --nivel forte --teto 0.5" in capsys.readouterr().out
    src = _scan_pdf(dados / "a.pdf", noise=True)
    assert pdf_cli(["compactar", str(src), "--perfil", "p1", "-o", str(dados / "o.pdf")]) == 0
    assert (dados / "o.pdf").exists()
    assert pdf_cli(["compactar", str(src), "--perfil", "nao_existe"]) == 1
    assert "Não há perfil" in capsys.readouterr().err
    assert pdf_cli(["compactar"]) == 1                                  # sem arquivo e sem --salvar-perfil
    assert pdf_cli(["nome", str(src), "--titulo", "Obra", "--mover"]) == 0
    assert pdf_cli(["desfazer"]) == 0 and src.exists()


def _protegido(path, senha="segredo", noise=True):
    from pypdf import PdfReader, PdfWriter

    w = PdfWriter(clone_from=PdfReader(str(_scan_pdf(path, noise=noise))))
    w.encrypt(senha)
    w.write(path)
    return path


def test_pdf_com_senha_pede_senha_e_nao_tira_a_protecao(tmp_path):
    from pypdf import PdfReader

    src = _protegido(tmp_path / "s.pdf")
    with pytest.raises(PdfToolError, match="Digite a senha"):
        pdftools.compress(src, level="forte")
    with pytest.raises(PdfToolError, match="incorreta"):
        pdftools.compress(src, level="forte", password="errada")
    rep = pdftools.compress(src, level="forte", password="segredo")
    assert rep.path is not None and PdfReader(str(rep.path)).is_encrypted           # continua protegido
    assert PdfReader(str(rep.path)).decrypt("segredo")
    assert not PdfReader(str(rep.path)).decrypt("errada")


@needs_tesseract
def test_ocr_de_pdf_com_senha(tmp_path):
    from pypdf import PdfReader

    src = _protegido(tmp_path / "s.pdf", noise=False)
    rep = pdftools.make_searchable(src, password="segredo")
    assert PdfReader(str(rep.path)).is_encrypted
    import pypdfium2 as pdfium
    doc = pdfium.PdfDocument(str(rep.path), password="segredo")
    assert doc[0].get_textpage().count_chars() >= 25                  # ganhou texto, e continua protegido


def test_aviso_de_pdfa(tmp_path):
    from pypdf import PdfReader, PdfWriter
    from pypdf.generic import DecodedStreamObject, NameObject

    w = PdfWriter(clone_from=PdfReader(str(_scan_pdf(tmp_path / "a.pdf", noise=True))))
    meta = DecodedStreamObject()
    meta.set_data(b'<x:xmpmeta><rdf:Description><pdfaid:part>1</pdfaid:part></rdf:Description></x:xmpmeta>')
    meta.update({NameObject("/Type"): NameObject("/Metadata"), NameObject("/Subtype"): NameObject("/XML")})
    w._root_object[NameObject("/Metadata")] = w._add_object(meta)
    w.write(tmp_path / "pdfa.pdf")
    assert pdftools.is_pdfa(tmp_path / "pdfa.pdf") and not pdftools.is_pdfa(tmp_path / "a.pdf")
    rep = pdftools.compress(tmp_path / "pdfa.pdf", level="forte")
    assert "PDF/A" in rep.summary()


def test_pouco_espaco_em_disco_recusa_antes(tmp_path, monkeypatch):
    src = _scan_pdf(tmp_path / "a.pdf", noise=True)
    monkeypatch.setattr(shutil, "disk_usage", lambda p: type("U", (), {"free": 10})())
    with pytest.raises(PdfToolError, match="espaço livre"):
        pdftools.compress(src, level="forte")
    assert [f.name for f in tmp_path.iterdir()] == ["a.pdf"]
