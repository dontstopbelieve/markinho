# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 dontstopbelieve — Markinho
"""Fórmulas em PDF digital pelas fontes de matemática (sem IA). Medido no olmOCR-bench: fórmulas de
artigos 0% → 53,8% (amostra de 30 páginas, 04/12/2026)."""
from __future__ import annotations

from markinho import pdfmath
from markinho.pdf import _math_rows, _set_baseline, _word_rows

BASE = 100.0


def w(text, x0, font="CMR10", size=10.0, dy=0.0, width=None, base=True):
    """Palavra como o pdfplumber entrega; dy > 0 = mais baixa (índice), dy < 0 = mais alta (expoente)."""
    width = width if width is not None else 5.0 * len(text) * size / 10
    word = {"text": text, "x0": x0, "x1": x0 + width, "top": BASE + dy - 0.75 * size, "bottom": BASE + dy + 0.25 * size,
            "size": size, "fontname": "ABCDEF+" + font, "upright": True}
    if base:
        word["base"] = BASE + dy
    return word


def seq(*items, gap=0.0):
    """Palavras em sequência da esquerda para a direita (cada item: (texto, fonte, tamanho, dy) ou palavra)."""
    out, x = [], 50.0
    for it in items:
        if isinstance(it, float):
            x += it
            continue
        text, font, size, dy = (it + ("CMR10", 10.0, 0.0)[len(it) - 1:])[:4] if isinstance(it, tuple) else (it, "CMR10", 10.0, 0.0)
        word = w(text, x, font, size, dy)
        out.append(word)
        x = word["x1"] + gap
    return out


SP = 3.3   # espaço entre palavras


def test_linha_sem_fonte_de_matematica_nao_muda():
    ws = seq("Valor", SP, "de", SP, "R$", SP, "10,00", SP, "(dez)")
    assert pdfmath.line_text(ws) == "Valor de R$ 10,00 (dez)"
    assert not pdfmath.has_math(ws)


def test_indice_e_simbolos():
    ws = seq("Let", SP, ("µ", "CMMI10"), ("r", "CMMI7", 7.0, 1.5), "(", ("t", "CMMI10"), ")", SP, "=", SP, "0", SP,
             ("∀", "CMSY10"), ("r", "CMMI10"), SP, ("≥", "CMSY10"), SP, "0.")
    assert pdfmath.line_text(ws) == r"Let $\mu_{r}(t)= 0 \forall r \geq 0$."


def test_expoente_e_indice_juntos_e_aninhados():
    # λ_i^{(n)}: "(", "n", ")" em cima e "i" embaixo, intercalados
    ws = seq("valor", SP, ("λ", "CMMI10"), ("(", "CMR7", 7.0, -3.5), ("i", "CMMI7", 7.0, 1.5),
             ("n", "CMMI7", 7.0, -3.5), (")", "CMR7", 7.0, -3.5), SP, "final")
    ws[3]["x0"] = ws[2]["x0"]
    ws.sort(key=lambda x: x["x0"])
    assert pdfmath.line_text(ws) == r"valor $\lambda_{i}^{(n)}$ final"
    # b_{i,Δ_n}: índice dentro do índice
    ws = seq("com", SP, "valor", SP, ("b", "CMMI10"), ("i", "CMMI7", 7.0, 1.5), (",", "CMMI7", 7.0, 1.5),
             ("∆", "CMR7", 7.0, 1.5), ("n", "CMMI5", 5.0, 2.6))
    assert pdfmath.line_text(ws) == r"com valor $b_{i,\Delta_{n}}$"


def test_letras_especiais_e_simbolos_da_cmsy():
    ws = seq(("x", "CMMI10"), SP, ("∈", "CMSY10"), SP, ("R", "MSBM10"), ("n", "CMMI7", 7.0, -3.5))
    assert pdfmath.line_text(ws) == r"$x \in \mathbb{R}^{n}$"
    ws = seq(("h", "CMSY10"), ("x,", "CMMI10"), ("y", "CMMI10"), ("i", "CMSY10"), SP, ("A", "CMSY10"))
    assert pdfmath.line_text(ws) == r"$\langle x,y\rangle \mathcal{A}$"
    ws = seq(("g", "EUFM10"), SP, "e", SP, ("v", "CMBX10"), ("=", "CMR10"), ("ǫ", "CMMI10"))
    assert pdfmath.line_text(ws) == r"$\mathfrak{g}$ e $\mathbf{v}=\epsilon$"


def test_fracao_pequena_e_acento_e_reticencias():
    num = w("1", 65, "CMR7", 7.0, -4.0)
    den = w("2", 65, "CMR7", 7.0, 2.0)
    ws = [w("então", 20), w("µ", 50, "CMMI10"), w("=", 58), num, den, w("logo", 80)]
    assert pdfmath.line_text(ws) == r"então $\mu= \frac{1}{2}$ logo"
    hat = w("ˆ", 51, "CMR10", 10.0, -2.0, width=3)
    ws = [w("τ", 50, "CMMI10"), hat]
    assert pdfmath.line_text(sorted(ws, key=lambda x: x["x0"])) == r"$\hat{\tau}$"
    ws = seq(("x", "CMMI10"), ("1", "CMR7", 7.0, 1.5), ("·", "CMSY10"), ("·", "CMSY10"), ("·", "CMSY10"),
             ("x", "CMMI10"), ("n", "CMMI7", 7.0, 1.5))
    assert pdfmath.line_text(ws) == r"$x_{1}\cdots x_{n}$"


def test_simbolos_grandes_primos_e_funcoes():
    ws = seq(("(cid:80)", "CMEX10"), ("i=1", "CMMI7", 7.0, 2.0), ("x", "CMMI10"), SP, "e", SP,
             ("f", "CMMI10"), ("′", "CMSY7", 7.0, -3.5), "(", ("x", "CMMI10"), ")", SP, "e", SP, "sin", SP,
             ("θ", "CMMI10"))
    assert pdfmath.line_text(ws) == r"$\sum_{i=1}x$ e $f^{\prime}(x)$ e $\sin \theta$"


def test_nao_vira_formula():
    # marcador de lista e nota de rodapé da fonte CMSY, sinal sozinho, número sozinho
    assert pdfmath.line_text(seq(("•", "CMSY10"), SP, "Item")) == "• Item"
    assert pdfmath.line_text(seq("a", SP, ("−", "CMSY10"), SP, "b")) == "a − b"
    assert pdfmath.line_text(seq(("∗", "CMSY10"), "Autor")) == "∗ Autor"
    assert pdfmath.line_text([]) == ""


def test_sem_linha_de_base_usa_o_meio_da_caixa():
    ws = [w("x", 50, "CMMI10", base=False), w("2", 55, "CMR7", 7.0, -3.5, base=False)]
    assert pdfmath.line_text(ws) == "$x^{2}$"


def test_linhas_da_pagina_com_formula_encaixam_indices():
    """O índice 1,5 pt abaixo da linha virava uma linha separada e sumia do lugar."""
    linha = seq("em", SP, ("γ", "LMMathItalic10"), ("1", "LMRoman7", 7.0, 1.5), "(", ("R", "MSBM10"), ")")
    outra = [dict(x, top=x["top"] + 14, bottom=x["bottom"] + 14, base=x["base"] + 14) for x in seq("fim")]
    rows = _word_rows(linha + outra)
    assert [len(r) for r in rows] == [len(linha), 1]
    assert pdfmath.line_text(rows[0]) == r"em $\gamma_{1}(\mathbb{R})$"
    # sem fonte de matemática: agrupamento de sempre
    assert len(_word_rows(seq("a", SP, "b"))) == 1
    # letra pequena longe de tudo forma linha própria
    solta = w("x", 400, "CMMI7", 7.0, 40)
    assert len(_math_rows(linha + [solta])) == 2


def test_linha_de_base_vem_da_matriz_do_texto():
    word = {"text": "≥", "upright": True, "chars": [{"top": 189.03, "y1": 602.0, "matrix": (1, 0, 0, 1, 72, 601.6)}]}
    _set_baseline(word)
    assert round(word["base"], 2) == 189.43 and "chars" not in word
    vertical = {"text": "x", "upright": False, "chars": [{"top": 1, "y1": 2, "matrix": (0, 1, -1, 0, 0, 0)}]}
    _set_baseline(vertical)
    assert "base" not in vertical


def test_opcao_desliga(monkeypatch):
    from markinho import core

    ws = seq(("x", "CMMI10"), ("2", "CMR7", 7.0, -3.5))
    token = core._OPTIONS.set({"pdf_math": False})
    try:
        from markinho.pdf import _make_seg

        assert _make_seg(ws)["text"] == "x2"          # colado, sem $…$
    finally:
        core._OPTIONS.reset(token)
    from markinho.pdf import _make_seg

    assert _make_seg(ws)["text"] == "$x^{2}$"


# --------------------------------------------------------------------------- #
# COMPLETA: o resultado do Docling ganha as fórmulas do meio do texto
# --------------------------------------------------------------------------- #
class _FakePage:
    def __init__(self, words):
        self._words = words

    def extract_words(self, **_kw):
        return [dict(x, chars=[]) | ({"base": x["base"]} if "base" in x else {}) for x in self._words]


class _FakePdf:
    def __init__(self, pages):
        self.pages = pages

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False


def _doc_with(texts, height=200.0):
    from docling_core.types.doc import DoclingDocument
    from docling_core.types.doc.base import BoundingBox, CoordOrigin, Size
    from docling_core.types.doc.document import ProvenanceItem
    from docling_core.types.doc.labels import DocItemLabel

    doc = DoclingDocument(name="t")
    doc.add_page(page_no=1, size=Size(width=300, height=height))
    for label, text, (l, t, r, b) in texts:
        box = BoundingBox(l=l, t=t, r=r, b=b, coord_origin=CoordOrigin.TOPLEFT).to_bottom_left_origin(height)
        doc.add_text(label=getattr(DocItemLabel, label), text=text,
                     prov=ProvenanceItem(page_no=1, bbox=box, charspan=(0, len(text))))
    return doc


def test_docling_ganha_formulas_no_meio_do_texto(monkeypatch):
    import pdfplumber

    pytest = __import__("pytest")
    pytest.importorskip("docling_core")
    from markinho.pdfmath import enrich_docling, unescape_math

    linha = seq("Seja", SP, ("x", "CMMI10"), ("i", "CMMI7", 7.0, 1.5), SP, ("≥", "CMSY10"), SP, "0", SP, "sempre.")
    # a fórmula destacada sem leitura da IA (sem o pacote Fórmulas) fica abaixo
    destacada = [dict(x, top=x["top"] + 40, bottom=x["bottom"] + 40, base=x["base"] + 40)
                 for x in seq(("y", "CMMI10"), ("2", "CMR7", 7.0, -3.5))]
    monkeypatch.setattr(pdfplumber, "open", lambda *_a, **_k: _FakePdf([_FakePage(linha + destacada)]))
    doc = _doc_with([("TEXT", "Seja x i ≥ 0 sempre.", (40, 80, 200, 104)),
                     ("FORMULA", "", (40, 125, 200, 145)),
                     ("TEXT", "Outro parágrafo sem nada", (40, 160, 200, 170)),
                     ("FORMULA", r"\text{is employed to construct the loss} \\ x^2", (40, 175, 200, 190))])
    assert enrich_docling(doc, "x.pdf") == 3
    md = unescape_math(doc.export_to_markdown())
    assert r"Seja $x_{i} \geq 0$ sempre." in md
    assert "$$y^{2}$$" in md
    assert "x^2" in md and "employed" not in md
    assert "Outro parágrafo sem nada" in md


def test_docling_nao_troca_quando_o_texto_nao_bate(monkeypatch):
    import pdfplumber

    __import__("pytest").importorskip("docling_core")
    from markinho.pdfmath import enrich_docling

    linha = seq("Seja", SP, ("x", "CMMI10"), SP, "zero.")
    monkeypatch.setattr(pdfplumber, "open", lambda *_a, **_k: _FakePdf([_FakePage(linha)]))
    doc = _doc_with([("TEXT", "Texto totalmente diferente", (40, 80, 200, 104))])
    assert enrich_docling(doc, "x.pdf") == 0


def test_unescape_math_e_limpeza_da_formula_da_ia():
    from markinho.pdfmath import _clean_model_formula, unescape_math

    assert unescape_math(r"a\_b e $x\_{1}$") == r"a\_b e $x_{1}$"
    assert _clean_model_formula(r"\text{se}x") == r"\text{se}x"
    assert _clean_model_formula(r"\text{one two three four}") == r"\text{one two three four}"


def test_diferente_e_nao_pertence_com_traco_combinante():
    """Alguns PDFs escrevem ≠ como "=" com um traço por cima (U+0338): LaTeX inválido se ficar assim."""
    ws = seq("Seja", SP, ("x", "CMMI10"), SP, ("\u0338", "CMSY10"), ("=", "CMR10"), SP, "0", SP,
             ("\u0338", "CMSY10"), ("∈", "CMSY10"), SP, ("A", "CMMI10"))
    assert pdfmath.line_text(ws) == r"Seja $x \neq 0 \notin A$"


def test_comparacao_com_o_docling_ignora_simbolos_e_ordem_dos_indices():
    # na CMSY, "h"/"i" são ⟨ ⟩ e "6" é o traço do ≠: o Docling já os decodificou
    assert pdfmath._plain_word({"text": "h", "fontname": "ABC+CMSY10"}) == ""
    assert pdfmath._plain_word({"text": "A", "fontname": "ABC+CMSY10"}) == "A"
    assert pdfmath._plain_word({"text": "x", "fontname": "ABC+CMMI10"}) == "x"
    assert pdfmath._same_text("v1iv1j", "vi1vj1")                    # índice/expoente empilhados
    assert pdfmath._same_text("a" * 200 + "b", "a" * 200 + "c")        # quase igual
    assert not pdfmath._same_text("outrotexto", "maisumtexto")
    assert not pdfmath._same_text("abc", "abcdefgh")


def test_palavras_coladas_por_troca_de_fonte_nao_ganham_espaco():
    from markinho.pdf import _join_words

    ws = [{"text": "the", "x0": 0, "x1": 14, "size": 10}, {"text": "Client", "x0": 16.5, "x1": 40, "size": 10},
          {"text": ",", "x0": 39.999, "x1": 42, "size": 10}, {"text": "and", "x0": 44.5, "x1": 60, "size": 10}]
    assert _join_words(ws) == "the Client, and"


def test_simbolos_do_tex_sem_traducao_viram_o_simbolo():
    """Fontes de símbolos do TeX sem tradução no PDF (“(cid:N)”): parênteses grandes, raiz e somatório viram o
    símbolo; pedaço de desenho e ponta de seta do xy-pic somem; fonte de texto embaralhada fica (vai ao OCR)."""
    from markinho.pdf import _fix_symbol_cids
    from markinho.pdfmath import fix_cids

    assert fix_cids("(cid:16)x(cid:17)", "ABCDEF+CMEX10") == "(x)"
    assert fix_cids("(cid:112)", "txex") == "√" and fix_cids("(cid:88)", "LMMathExtension10-Regular") == "∑"
    assert fix_cids("(cid:62)", "CMEX10") == ""                       # pedaço do meio de uma chave alta
    assert fix_cids("(cid:47)", "XYATIP-Medium") == "" and fix_cids("(cid:3)", "MSAM10") == "□"
    assert fix_cids("(cid:18)(cid:3)", "ABCDEF+Arial") == "(cid:18)(cid:3)"
    words = [{"text": "(cid:62)", "fontname": "CMEX10"}, {"text": "(cid:0)a", "fontname": "CMEX10"},
             {"text": "(cid:7)", "fontname": "Times"}]
    assert [w["text"] for w in _fix_symbol_cids(words)] == ["(a", "(cid:7)"]
