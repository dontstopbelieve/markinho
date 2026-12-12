# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 dontstopbelieve — Markinho
"""Os documentos do projeto (projeto/) acompanham o código: chaves, erros, contrato e índice."""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DOCS = ROOT / "projeto"


def _doc(name: str) -> str:
    return (DOCS / name).read_text(encoding="utf-8")


def _codigo() -> str:
    return "\n".join(f.read_text(encoding="utf-8") for f in (ROOT / "markinho").glob("*.py"))


def test_indice_aponta_todos_os_documentos():
    indice = _doc("LEIA-ME.md")
    for f in DOCS.glob("*.md"):
        if f.name != "LEIA-ME.md":
            assert f"]({f.name})" in indice, f.name


def test_mapa_de_erros_tem_todos_os_codigos():
    from markinho import errors

    mapa = _doc("MAPA_DE_ERROS.md")
    for code in errors.hints():
        assert f"| `{code}` |" in mapa, code
    citados = set(re.findall(r"^\| `([a-z_]+)` \|", mapa, re.M))
    assert citados <= set(errors.hints()), citados - set(errors.hints())


def test_mapa_das_chaves_tem_todas_as_configuracoes_e_variaveis():
    mapa = _doc("MAPA_DAS_CHAVES.md")
    codigo = _codigo()
    chaves = re.findall(r"\.(?:value|setValue|remove|contains)\(\s*f?[\"']([a-z_]+)(?:/|[\"'])", codigo)
    for grupo in sorted(set(chaves)):
        assert f"`{grupo}/`" in mapa or f"`{grupo}`" in mapa, f"configuração sem registro no mapa: {grupo}"
    for var in sorted(set(re.findall(r"\bMARKINHO_[A-Z_]+[A-Z]\b", codigo))):
        assert f"`{var}`" in mapa, f"variável sem registro no mapa: {var}"


def test_contrato_da_api_acompanha_o_codigo():
    from markinho import cli_json

    contrato = _doc("CONTRATO_API.md")
    assert f"(hoje **{cli_json.SCHEMA}**)" in contrato
    fonte = (ROOT / "markinho" / "mcp_server.py").read_text(encoding="utf-8")
    ferramentas = [re.search(r"\n\s*def ([a-z_]+)\(", fonte[m.end():]).group(1)
                   for m in re.finditer(r"@server\.tool\(", fonte)]
    assert len(ferramentas) >= 9
    for nome in ferramentas:
        assert f"| `{nome}` |" in contrato, f"ferramenta do MCP sem registro no contrato: {nome}"
    for status in ("ok", "error", "skipped", "needs_decision"):
        assert f"`{status}`" in contrato
