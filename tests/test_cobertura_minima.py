# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 dontstopbelieve — Markinho
"""`--cobertura-minima N`: avisa e sai com código 4 se a cobertura ficar abaixo do mínimo (grava do mesmo jeito)."""
import contextlib
import io
import json

import pytest

from markinho import core
from markinho.coverage import Coverage

TEXTO = ("O contratante pagará os honorários combinados em três parcelas mensais iguais, sempre até o quinto dia "
         "útil de cada mês, mediante depósito na conta indicada pela contratada, sem qualquer acréscimo.")


@pytest.fixture
def doc(tmp_path, monkeypatch):
    import docx
    d = docx.Document()
    d.add_paragraph(TEXTO)
    f = tmp_path / "a.docx"
    d.save(f)
    return f


def _cli(args, monkeypatch=None):
    from markinho.__main__ import cli
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        try:
            code = cli(args)
        except SystemExit as e:
            code = e.code
    return code, out.getvalue(), err.getvalue()


def _com_cobertura(monkeypatch, percent):
    orig = core.convert

    def fake(*a, **k):
        res = orig(*a, **k)
        res.coverage = None if percent is None else Coverage(percent, 100, int(percent), "doc")
        return res
    monkeypatch.setattr("markinho.__main__.convert", fake, raising=False)
    monkeypatch.setattr(core, "convert", fake)


def test_abaixo_do_minimo_sai_4_e_grava(doc, tmp_path, monkeypatch):
    _com_cobertura(monkeypatch, 80.0)
    out = tmp_path / "s.md"
    code, _, err = _cli([str(doc), "-o", str(out), "--cobertura-minima", "90"])
    assert code == 4 and out.exists() and "80.0%" in err


def test_acima_do_minimo_sai_0(doc, tmp_path, monkeypatch):
    _com_cobertura(monkeypatch, 95.0)
    assert _cli([str(doc), "-o", str(tmp_path / "s.md"), "--cobertura-minima", "90"])[0] == 0


def test_nao_medida_nao_falha(doc, tmp_path, monkeypatch):
    _com_cobertura(monkeypatch, None)
    code, _, err = _cli([str(doc), "-o", str(tmp_path / "s.md"), "--cobertura-minima", "90"])
    assert code == 0 and "não medida" in err


def test_json_traz_o_minimo_e_os_abaixo(doc, tmp_path, monkeypatch):
    _com_cobertura(monkeypatch, 50.0)
    code, out, _ = _cli([str(doc), "-o", str(tmp_path / "s.md"), "--cobertura-minima", "90", "--json"])
    d = json.loads(out)
    assert code == 4 and d["ok"] is True
    assert d["coverage_minimum"] == {"minimum": 90.0, "below": [str(doc)]}


def test_valores_invalidos(doc, tmp_path):
    assert _cli([str(doc), "--cobertura-minima", "101"])[0] == 2
    assert _cli([str(doc), "--cobertura-minima", "50", "--no-coverage"])[0] == 2


@pytest.mark.parametrize("lang", ["pt", "en", "es"])
def test_help_funciona_em_todos_os_idiomas(lang):
    """O texto de ajuda passa por formatação do argparse: um '%' solto derrubava o --help."""
    from markinho import i18n
    from markinho.__main__ import build_parser
    try:
        i18n.set_language_for_tests(lang)
        assert "--cobertura-minima" in build_parser().format_help()
    finally:
        i18n.set_language_for_tests("pt")


def test_saida_com_nome_existente_avisa_e_skip_pula(doc, tmp_path):
    out = tmp_path / "s.md"
    assert _cli([str(doc), "-o", str(out)])[0] == 0
    code, _, err = _cli([str(doc), "-o", str(out)])
    assert code == 0 and "já existia" in err
    antes = out.stat().st_mtime_ns
    code, _, err = _cli([str(doc), "-o", str(out), "--se-existir", "skip"])
    assert code == 0 and "pulado" in err and out.stat().st_mtime_ns == antes
