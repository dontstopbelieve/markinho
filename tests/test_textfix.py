from markinho.textfix import FixOptions, fix_text


def fx(s, **kw):
    return fix_text(s, FixOptions(**kw) if kw else None)


def test_mojibake():
    t, r = fx("RelatÃ³rio de AvaliaÃ§Ã£o â€” ok")
    assert t == "Relatório de Avaliação — ok" and r.counts["mojibake"] >= 1


def test_latex_accents():
    t, _ = fx("Educa¸c˜ao b´asica e informa¸c˜oes s˜ao p´ublicas")
    assert t == "Educação básica e informações são públicas"


def test_apostrophe_not_touched():
    t, _ = fx("it´s and don´t")
    assert t == "it´s and don´t"


def test_nfd_to_nfc():
    t, r = fx("Café")
    assert t == "Café" and len(t) == 4 and r.counts["accents"] == 1


def test_ligatures_and_invisibles():
    t, _ = fx("ﬁm do ﬂuxo­ pa​lavra﻿")
    assert t == "fim do fluxo palavra"


def test_hyphenation_keeps_compounds():
    t, _ = fx("hifeni-\nzada e Norte-\nAmericano")
    assert t == "hifenizada e Norte-\nAmericano"


def test_entities_and_spaces():
    t, _ = fx("R$ 10 &amp; taxas &#233; &lt;b&gt;")
    assert t == "R$ 10 & taxas é &lt;b&gt;"


def test_cid_and_lost_chars_reported():
    t, r = fx("a(cid:12)b �")
    assert t == "ab �" and r.cid_removed == 1 and r.lost_chars == 1 and len(r.warnings()) == 2


def test_code_blocks_preserved():
    src = "```\nhifeni-\nzada &amp; (cid:1)\n```\n"
    assert fx(src)[0] == src


def test_options_can_disable():
    t, r = fx("ﬁm &amp;", ligatures=False, html_entities=False)
    assert t == "ﬁm &amp;" and r.total == 0


def test_quotes_off_by_default():
    assert fx("“olá”")[0] == "“olá”"
    assert fix_text("“olá”", FixOptions(quotes=True))[0] == '"olá"'


def test_ajudantes_comuns():
    """Funções que vários módulos usam (antes copiadas em cada um)."""
    from markinho.postprocess import first_heading
    from markinho.tarja import lightness
    from markinho.textfix import fold

    assert fold("Petição ÇÃO Straße") == "peticao cao strasse"
    assert first_heading("texto\n# Título\n## outro") == "Título" and first_heading("sem título") == ""
    assert lightness(None) is None and lightness(0) == 0.0 and lightness((1, 1, 1)) > 0.99
    assert lightness((0, 0, 0, 1)) < 0.01


def test_arabe_e_hebraico_na_ordem_de_leitura():
    """PDF em árabe/hebraico: o leitor junta as letras pela posição (ordem da tela); volta à ordem de leitura."""
    from markinho.textfix import has_rtl, visual_to_logical as v

    assert v("ابحرم") == "مرحبا" and v("םולש") == "שלום"
    assert v("نمPython و R ةغلب") == "بلغة R و Pythonمن"           # trecho latino mantém a ordem dele
    assert v("ةنس 2024 يف (ادج)") == "(جدا) في 2024 سنة"            # números e parênteses
    assert v("Hello ابحرم world") == "Hello مرحبا world"             # palavra árabe no meio de texto latino
    assert v("Texto comum, sem nada (2024)") == "Texto comum, sem nada (2024)"
    assert has_rtl("abc مرحبا") and not has_rtl("ação ℵ")


def test_tabela_da_direita_para_a_esquerda():
    from markinho.pdf import _rtl_rows

    rows = [["ناونع", "مسا"], ["2024", "ميرم"]]                   # na ordem da tela
    assert _rtl_rows(rows) == [["اسم", "عنوان"], ["مريم", "2024"]]   # colunas começam pela direita
    assert _rtl_rows([["Nome", "Ano"], ["Ana", "2024"]]) == [["Nome", "Ano"], ["Ana", "2024"]]
    assert _rtl_rows([["اسم", "عنوان"]], convert=False) == [["عنوان", "اسم"]]


def test_pagina_com_fonte_sem_traducao_vai_para_o_ocr():
    """Texto do PDF que é só “(cid:N)” / código de controle: não serve; poucas letras assim não mudam nada."""
    from markinho.pdf import unreadable_text

    assert unreadable_text(["(cid:18)(cid:3)(cid:7)", "(cid:2)(cid:7)(cid:10)" * 5, "\x07\x0c\x08" * 4])
    assert not unreadable_text(["Texto normal de um relatório com uma fórmula (cid:112) no meio."])
    assert not unreadable_text(["(cid:1)(cid:2)"])                     # pouco texto: a regra de sempre decide
    assert not unreadable_text(["Linha boa " * 10, "�" * 5])


def test_carimbo_de_repositorio_e_carimbo_lateral_no_ocr():
    from markinho.pdf import _is_lateral_stamp, _is_stamp, _word_key

    assert _is_stamp("This content downloaded from 100.001.008.051 on February 01, 2017 07:49:40 AM")
    assert _is_stamp("Downloaded from jstnar.iut.ac.ir at 12:42 IRDT on Sunday June 28th 2020")
    assert not _is_stamp("The data was downloaded from the repository and cleaned.")   # frase comum fica
    lateral = {_word_key(t) for t in "Downloaded from ijiepm.iust.ac.ir at 5:10 IRST".split()}
    assert _is_lateral_stamp({"kind": "line", "text": "Downloaded from ijiepm.iust.ac.ir at 5:10"}, lateral)
    assert not _is_lateral_stamp({"kind": "line", "text": "Resultados do estudo de campo"}, lateral)
