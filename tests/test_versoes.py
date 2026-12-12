# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 dontstopbelieve — Markinho
"""Cada versão leva a lista de versões de tudo o que vai dentro; tudo o que a montagem baixa tem commit fixado."""
import importlib.util
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def _load(name):
    if name not in sys.modules:
        spec = importlib.util.spec_from_file_location(name, ROOT / "packaging" / f"{name}.py")
        mod = importlib.util.module_from_spec(spec)
        sys.modules[name] = mod
        spec.loader.exec_module(mod)
    return sys.modules[name]


def test_tudo_que_a_montagem_baixa_tem_commit_fixado():
    bm = _load("baixar_modelos")
    for key, (repo, commit) in bm.FIXOS.items():
        assert re.fullmatch(r"[0-9a-f]{40}", commit), key
    assert "/tessdata_best/e12c65a9" in bm.tessdata_url("best", "por")
    build = (ROOT / "packaging" / "build.py").read_text(encoding="utf-8")
    assert "raw/main" not in build and "model_downloader" not in build
    mapa = (ROOT / "packaging" / "atualizar" / "mapa.json").read_text(encoding="utf-8")
    assert "NÃO FIXADO" not in mapa


def test_lista_de_versoes_da_montagem():
    v = _load("versoes")
    sha = "a" * 64
    texto = v.markdown(version="9.9", system="linux-x64", built="2026-12-12", pandoc="3.9",
                       dists=[("PySide6", "6.10.0", "LGPL-3.0"), ("anydoc", "1.0", "")],
                       sums={"Markinho-Pacote-Nomes-3.zip": sha})
    assert "Markinho 9.9 — linux-x64" in texto and "edição" not in texto
    assert "| Pandoc | 3.9 |" in texto and "Tesseract | 5.5.5" in texto
    assert "docling-layout-heron @ 8f39ad3c0b4c" in texto and "tessdata_fast @ 874164186573" in texto
    assert f"`{sha}`" in texto and "(ainda não publicado)" in texto       # pacote sem SHA publicado aparece assim
    assert "| PySide6 | 6.10.0 | LGPL-3.0 |" in texto and "| anydoc | 1.0 | — |" in texto
    assert "| pacote IA de layout |" in texto and "CodeFormulaV2 @ ecedbe111d15 | pacote Fórmulas |" in texto
    outro = v.markdown(version="9.9", system="windows-x64", built="hoje", pandoc=None, dists=[], sums={})
    assert "| Pandoc | ? |" in outro


def test_notas_da_release_trazem_os_pacotes_atuais():
    from markinho.packs import PACKS, PACKS_PAGE

    notas = _load("versoes").notas()
    assert notas.startswith("## O que vem no Markinho") and "Escolha a edição" not in notas and PACKS_PAGE in notas and "pacotes-1" not in notas
    for pk in PACKS:
        assert f"| {pk.version} | `{pk.file_name()}` |" in notas
    wf = (ROOT / ".github" / "workflows" / "release.yml").read_text(encoding="utf-8")
    assert "body_path: notas/NOTAS.md" in wf and "versoes.py notas" in wf


def test_mapa_tem_os_modelos_dos_pacotes():
    ids = {x["id"] for x in json.loads((ROOT / "packaging" / "atualizar" / "mapa.json").read_text(encoding="utf-8"))["itens"]}
    assert {"modelo:docling-formulas", "modelo:nomes", "modelo:tessdata_best"} <= ids
