# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 dontstopbelieve
"""Trechos que o OCR não leu com confiança saem como [não inteligível] (nunca inventados)."""
import pytest

from markinho import core, ocr


def _data(palavras):
    """Dados no formato do Tesseract: uma única linha com (texto, confiança)."""
    n = len(palavras)
    return {"text": [w for w, _ in palavras], "conf": [c for _, c in palavras], "block_num": [1] * n,
            "par_num": [1] * n, "line_num": [1] * n, "left": [10 * i for i in range(n)], "width": [8] * n,
            "top": [5] * n, "height": [12] * n}


FRASE = [("A", 90), ("Companhia", 88), ("rcsolvcu", 12), ("xzq", 5), ("acção", 80), ("-", 3)]


def test_desligado_nao_mexe():
    (ln,) = ocr._lines_from_data(_data(FRASE))
    assert ln["text"] == "A Companhia rcsolvcu xzq acção -" and ln["unclear"] == 0


def test_palavra_troca_e_junta_vizinhos():
    (ln,) = ocr._lines_from_data(_data(FRASE), mark="palavra")
    assert ln["text"] == "A Companhia [não inteligível] acção -"       # os dois vizinhos viram um marcador; "-" solto não conta
    assert ln["unclear"] == 1


def test_comentario_mantem_o_texto():
    (ln,) = ocr._lines_from_data(_data(FRASE), mark="comentario")
    assert "rcsolvcu <!-- [não inteligível] -->" in ln["text"] and "xzq <!-- [não inteligível] -->" in ln["text"]
    assert ln["unclear"] == 2


def test_linha_de_leitor_sem_confianca_por_palavra():
    fraca = {"text": "algo ilegível", "conf": 20.0, "chars": 13}
    boa = {"text": "texto bom", "conf": 90.0, "chars": 9}
    assert ocr.mark_line(fraca, "palavra")["text"] == ocr.ILEGIVEL
    assert ocr.mark_line(fraca, "comentario")["text"].startswith("algo ilegível <!--")
    assert ocr.mark_line(boa, "palavra") is boa
    assert ocr.mark_line(fraca, None) is fraca


def test_opcao_lida_do_motor():
    assert ocr.ilegivel_mode() is None
    tok = core._OPTIONS.set({"ocr_ilegivel": "palavra"})
    try:
        assert ocr.ilegivel_mode() == "palavra"
    finally:
        core._OPTIONS.reset(tok)
    tok = core._OPTIONS.set({"ocr_ilegivel": "qualquer"})
    try:
        assert ocr.ilegivel_mode() is None
    finally:
        core._OPTIONS.reset(tok)


def test_perfil_llm_mantem_o_aviso_e_tira_outros_comentarios():
    from markinho.postprocess import apply_profile

    md = "texto xzq <!-- [não inteligível] --> fim <!-- Página 2 -->"
    assert apply_profile(md, "llm") == "texto xzq [não inteligível] fim "




def test_pdf_escaneado_avisa_e_marca(tmp_path, monkeypatch):
    """Ponta a ponta: leitor que devolve uma linha sem confiança → texto com o marcador e aviso com a página."""
    import sys
    from pathlib import Path

    sys.path.insert(0, str(Path(__file__).parent))
    from make_pdf import make_scanned_pdf

    from markinho import convert

    def falso(*a, **k):
        d = _data([("Certidão", 90), ("de", 92), ("Conclusão", 88), ("rcsolvcu", 10), ("xzq", 5)])
        d["width"] = [60] * 5
        d["left"] = [100 + 80 * i for i in range(5)]
        d["top"], d["height"] = [150] * 5, [30] * 5
        return ocr._lines_from_data(d, mark=ocr.ilegivel_mode())

    monkeypatch.setattr(ocr, "_ocr_lines", falso)
    monkeypatch.setattr(ocr, "pick_backend", lambda b="auto": "tesseract")
    pdf = make_scanned_pdf(tmp_path / "s.pdf")
    r = convert(pdf, "native", {"ocr": "force", "ocr_ilegivel": "palavra"})
    assert ocr.ILEGIVEL in r.markdown and "rcsolvcu" not in r.markdown
    assert any("não inteligível" in w and "1" in w for w in r.warnings)
    assert r.review_pages
