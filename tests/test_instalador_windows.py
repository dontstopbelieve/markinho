# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 dontstopbelieve — Markinho
"""Confere o roteiro do instalador do Windows (Inno Setup) sem compilar: o Inno só roda no Windows e, no
GitHub, a etapa dele segue mesmo se falhar — então um erro de digitação aqui sumiria em silêncio."""
import re
from pathlib import Path

ISS = (Path(__file__).resolve().parent.parent / "packaging" / "windows" / "markinho.iss").read_text(encoding="utf-8")
LANGS = ("brazilianportuguese", "english", "spanish")


def test_toda_mensagem_existe_nos_tres_idiomas():
    usadas = set(re.findall(r"\{cm:(\w+)", ISS)) | set(re.findall(r"CustomMessage\('(\w+)'\)", ISS))
    assert usadas
    for nome in sorted(usadas):
        for lang in LANGS:
            assert re.search(rf"^{lang}\.{nome}=", ISS, re.M), f"{lang}.{nome} faltando"


def test_tipos_de_documento():
    tipos = set(re.findall(r'^Name: "(\w+)"; Description: "\{cm:Type\w+\}"', ISS, re.M))
    assert {"diaadia", "idiomas", "ciencia", "tudo", "escolher"} <= tipos
    usados = set()
    for linha in re.findall(r"^Name: .*Types: ([^;\n]+)", ISS, re.M):
        linha = re.sub(r"\{#T(Idi|Cien)\}", lambda m: "idiomas " if m.group(1) == "Idi" else "ciencia ", linha)
        usados |= set(linha.split())
    assert usados <= tipos, usados - tipos
    checks = set(re.findall(r"SetupTypeIs\('(\w+)'\)", ISS))
    assert checks and checks <= tipos
    assert "function SetupTypeIs(" in ISS


def test_tipo_de_documento_combina_com_o_programa():
    from markinho.packs import DOC_KINDS

    gravados = set(re.findall(r'ValueName: "doc_kind"; ValueData: "(\w+)"', ISS))
    assert gravados == set(DOC_KINDS)
