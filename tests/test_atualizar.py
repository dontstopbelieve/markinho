# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 dontstopbelieve — Markinho
"""Mapa de atualização (packaging/atualizar): portão, trava de versões e busca — sem internet."""
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "packaging" / "atualizar"))

import portao  # noqa: E402
import travar  # noqa: E402
import verificar  # noqa: E402


def test_mapa_tem_tudo_que_importa():
    mapa = json.loads((ROOT / "packaging" / "atualizar" / "mapa.json").read_text(encoding="utf-8"))
    ids = {i["id"] for i in mapa["itens"]}
    for essencial in ("pypi:opencv-python-headless", "pypi:docling", "programa:tesseract", "modelo:ppocr-rec",
                      "modelo:slanet", "interno:ocr-auto", "interno:tabelas-modelo"):
        assert essencial in ids
    assert all(set(i["portoes"]) <= set(mapa["portoes"]) for i in mapa["itens"])
    reqs = (ROOT / "requirements-padrao.txt").read_text(encoding="utf-8")
    for linha in reqs.splitlines():                     # todo pacote de que o programa depende está no mapa
        nome = linha.split("#")[0].split(">")[0].split("=")[0].split("<")[0].strip()
        if nome and not nome.startswith("-"):
            assert any(i.get("pacote", "").lower() == nome.lower() for i in mapa["itens"]), nome


def test_restricoes_travam_e_nao_trazem_proibidos():
    locked = verificar.travadas()
    assert locked and all("==" not in v for v in locked.values())
    assert not (set(locked) & travar.PROIBIDOS)
    assert not any(n.startswith(travar.PROIBIDOS_PREFIXO) for n in locked)
    for nome in ("pyside6", "opencv-python-headless", "pdfplumber"):
        assert nome in locked


def test_versoes_comparadas_como_numeros():
    assert verificar._key("6.12.10") > verificar._key("6.12.9")
    assert verificar._key("v2.0") > verificar._key("1.99.9")


def _cfg(tmp_path, notas, referencia, tol=0.002):
    res = tmp_path / "notas.json"
    script = tmp_path / "medir.py"
    script.write_text(f"import json; json.dump({notas!r}, open({str(res)!r}, 'w'))", encoding="utf-8")
    return {"tolerancia": tol, "referencia": {"odl": referencia},
            "medicoes": {"odl": {"comando": f'"{sys.executable}" "{script}"', "resultado": str(res)}}}


def test_portao_aprova_so_o_que_melhora_sem_piorar(tmp_path):
    sobe = portao.passo_qualidade(_cfg(tmp_path, {"geral": 0.87, "tabelas": 0.75}, {"geral": 0.86, "tabelas": 0.75}))
    assert sobe.ok and sobe.melhora and portao.veredito([sobe], "externo").startswith("APROVADO")
    igual = portao.passo_qualidade(_cfg(tmp_path, {"geral": 0.8601}, {"geral": 0.86}))
    assert igual.ok and portao.veredito([igual], "externo").startswith("SEM GANHO")
    assert portao.veredito([igual], "seguranca").startswith("APROVADO")          # correção de segurança sem piora
    cai = portao.passo_qualidade(_cfg(tmp_path, {"geral": 0.90, "tabelas": 0.70}, {"geral": 0.86, "tabelas": 0.75}))
    assert not cai.ok and "PIOROU" in cai.detalhe and portao.veredito([cai], "externo") == "REPROVADO"


def test_portao_sem_medicoes_nao_aprova():
    assert not portao.passo_qualidade({}).ok


def test_portao_proibe_treinar_nos_benchmarks(tmp_path):
    bench = tmp_path / "bench"
    treino = tmp_path / "treino"
    bench.mkdir()
    treino.mkdir()
    (bench / "a.pdf").write_bytes(b"pdf do benchmark")
    (treino / "outro_nome.pdf").write_bytes(b"pdf do benchmark")            # mesmo conteúdo, nome trocado
    (treino / "nosso.pdf").write_bytes(b"pdf nosso")
    cfg = {"pastas_benchmark": [str(bench)]}
    assert not portao.passo_sem_vies(treino, cfg).ok
    (treino / "outro_nome.pdf").unlink()
    assert portao.passo_sem_vies(treino, cfg).ok
    assert not portao.passo_sem_vies(treino, {}).ok                           # sem prova, não passa


def test_licencas(monkeypatch):
    class D:
        def __init__(self, name, ver, lic):
            self.metadata = {"Name": name, "License": lic}
            self.metadata = type("M", (), {"get": lambda s, k, d=None: {"Name": name, "License": lic}.get(k, d),
                                           "get_all": lambda s, k: [], "__getitem__": lambda s, k: name})()
            self.version = ver

    monkeypatch.setattr("importlib.metadata.distributions",
                        lambda: [D("pdfplumber", "99.0", "MIT"), D("coisa-nova", "1.0", "GNU AGPL v3")])
    p = portao.passo_licenca()
    assert not p.ok and "coisa-nova" in p.detalhe
    monkeypatch.setattr("importlib.metadata.distributions", lambda: [D("pdfplumber", "99.0", "MIT")])
    assert portao.passo_licenca().ok


@pytest.mark.parametrize("repo", ["PaddlePaddle/latin_PP-OCRv5_mobile_rec_onnx", "PaddlePaddle/SLANet_plus_onnx"])
def test_modelos_fixados_sao_achados_no_codigo(repo, monkeypatch):
    monkeypatch.setattr(verificar, "_get_json", lambda url: {"sha": "0" * 40, "lastModified": "2026-01-01"})
    r = verificar.hf({"repo": repo})
    assert r["atual"] != "NÃO FIXADO" and r["muda"]
