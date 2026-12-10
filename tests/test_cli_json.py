# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 dontstopbelieve — Markinho
"""--json: um único objeto JSON no stdout para assistentes de IA (o que deu certo, onde ficou, o que revisar,
o que falhou) e códigos de saída fixos."""
import json
import shutil
from pathlib import Path

import pytest

from markinho.__main__ import cli
from markinho.cli_json import SCHEMA, JsonReport, engines_dict

EX = Path(__file__).resolve().parent.parent / "exemplos"


@pytest.fixture
def docs(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    for name in ("relatorio.docx", "clientes.csv"):
        shutil.copy(EX / name, tmp_path / name)
    (tmp_path / "quebrado.pdf").write_bytes(b"")        # PDF vazio: a conversão falha de verdade
    return tmp_path


def _run(capsys, args):
    code = cli(args)
    out = capsys.readouterr().out
    return code, json.loads(out)


def test_pasta_com_um_erro(docs, capsys):
    code, data = _run(capsys, ["relatorio.docx", "clientes.csv", "falta.pdf", "-o", "saida/", "--json"])
    assert code == 1 and data["schema"] == SCHEMA and data["ok"] is False
    assert data["summary"] == {"ok": 2, "error": 1, "skipped": 0, "needs_decision": 0}
    ok = [f for f in data["files"] if f["status"] == "ok"]
    assert all(Path(f["output"]).is_file() for f in ok)
    assert {"engine", "review_pages", "tokens_estimate", "warnings"} <= set(ok[0])
    err = next(f for f in data["files"] if f["status"] == "error")
    assert err["source"] == "falta.pdf" and err["error"]


def test_sem_saida_o_texto_vem_dentro(docs, capsys):
    code, data = _run(capsys, ["relatorio.docx", "--json"])
    f = data["files"][0]
    assert code == 0 and data["ok"] and f["output"] is None
    assert "Relatório" in f["markdown"] and f["chars"] == len(f["markdown"])


def test_pedacos_dentro_do_json(docs, capsys):
    code, data = _run(capsys, ["relatorio.docx", "--chunks", "--json"])
    assert code == 0 and data["files"][0]["chunks"]


def test_pulado_por_ja_existir_e_exportado(docs, capsys):
    cli(["relatorio.docx", "-o", "saida/"])
    capsys.readouterr()
    code, data = _run(capsys, ["relatorio.docx", "-o", "saida/", "--se-existir", "skip", "--json"])
    assert code == 0 and data["files"][0]["status"] == "skipped" and data["files"][0]["reason"] == "exists"
    code, data = _run(capsys, ["relatorio.docx", "-t", "html", "-o", "r.html", "--json"])
    assert code == 0 and data["files"][0]["format"] == "html" and Path("r.html").is_file()


def test_retomar_e_anonimizar(docs, capsys):
    args = ["relatorio.docx", "quebrado.pdf", "-o", "lote/", "--retomar", "--anonimizar"]
    code, data = _run(capsys, args + ["--json"])          # um erro: o registro fica guardado para retomar
    assert code == 1 and "anonymized" in data["files"][0]
    code, data = _run(capsys, args + ["--json"])
    f = data["files"][0]
    assert f["status"] == "skipped" and f["reason"] == "unchanged" and Path(f["output"]).is_file()
    assert data["files"][1]["status"] == "error"


def test_com_e_sem_json_e_o_mesmo_lote(docs, capsys):
    args = ["relatorio.docx", "quebrado.pdf", "-o", "lote/", "--retomar"]
    cli(args)
    capsys.readouterr()
    code, data = _run(capsys, args + ["--json"])
    assert data["files"][0]["status"] == "skipped"


def test_skill_no_json(docs, capsys):
    code, data = _run(capsys, ["relatorio.docx", "--skill", "-o", "s.zip", "--json"])
    assert code == 0 and data["skill"].endswith("s.zip") and Path("s.zip").is_file()


def test_motores_em_json(capsys):
    assert cli(["--engines", "--json"]) == 0
    data = json.loads(capsys.readouterr().out)
    native = next(e for e in data["engines"] if e["id"] == "native")
    assert data["schema"] == SCHEMA and native["available"] and ".pdf" in native["extensions"]
    assert native["install"] is None and "docx" in data["export_formats"]
    assert [e["id"] for e in data["engines"]] == [e["id"] for e in engines_dict()["engines"]]


def test_relatorio_vazio():
    d = JsonReport().to_dict()
    assert d["ok"] is True and d["files"] == [] and d["summary"] == {"ok": 0, "error": 0, "skipped": 0, "needs_decision": 0}


def test_riscado_no_terminal_e_no_json(tmp_path, monkeypatch, capsys):
    monkeypatch.chdir(tmp_path)
    (tmp_path / "minuta.html").write_text("<p>Prazo de <s>trinta</s> sessenta dias.</p>", encoding="utf-8")
    code, data = _run(capsys, ["minuta.html", "-o", "saida.md", "--json", "--riscado", "etiqueta"])
    assert code == 0
    f = data["files"][0]
    assert f["struck"]["count"] == 1 and f["struck"]["mode"] == "etiqueta" and f["struck"]["items"][0]["text"] == "trinta"
    assert "[riscado no original: trinta]" in (tmp_path / "saida.md").read_text(encoding="utf-8")


def test_amarelo_para_sem_decisao_e_segue_com_a_opcao(tmp_path, monkeypatch, capsys):
    monkeypatch.chdir(tmp_path)
    (tmp_path / "minuta.html").write_text("<p>Prazo de <s>trinta</s> sessenta dias.</p>", encoding="utf-8")
    code, data = _run(capsys, ["minuta.html", "-o", "saida.md", "--json"])
    f = data["files"][0]
    assert code == 3 and f["status"] == "needs_decision" and f["pending_decisions"][0]["cli"] == "--riscado"
    assert not (tmp_path / "saida.md").exists()
    code, data = _run(capsys, ["minuta.html", "-o", "saida.md", "--json", "--riscado", "manter"])
    assert code == 0 and "~~trinta~~" in (tmp_path / "saida.md").read_text(encoding="utf-8")
