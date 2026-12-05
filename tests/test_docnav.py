"""Navegar no documento sem entregar tudo à IA: sumário, seção, busca, memória e anonimização (docnav.py)."""
import asyncio
import shutil
from pathlib import Path

import pytest

from markinho import docnav

DOC = """# Contrato de Prestação

Preâmbulo curto.

<!-- Página 2 -->

## Cláusula 1 – Objeto

O contratado prestará serviços de consultoria jurídica.

### 1.1 Escopo

Pareceres e petições.

<!-- Página 3 -->

## Cláusula 2 – Pagamento

O pagamento será mensal, até o quinto dia útil.
"""


def test_secoes_paginas_e_marcas_somem():
    doc = docnav.build(DOC, "c.pdf")
    titles = [(s.id, s.level, s.title, s.page) for s in doc.sections]
    assert titles[0] == ("s1", 1, "Contrato de Prestação", None)
    assert ("s3", 3, "1.1 Escopo", 2) in titles and titles[-1][3] == 3
    assert not any("<!--" in x for x in doc.lines) and doc.pages == 3
    out = docnav.outline(doc)
    assert out["sections_total"] == 4 and out["tokens_total"] > 0 and out["pages"] == 3
    assert all(s["tokens"] > 0 for s in out["sections"]) and "read_section" in out["how_to_read"]


def test_ler_secao_com_e_sem_subsecoes():
    doc = docnav.build(DOC)
    com = docnav.read(doc, "s2")
    assert "Pareceres" in com["text"] and "pagamento" not in com["text"].lower() and com["pages"] == "2"
    sem = docnav.read(doc, "s2", subsections=False)
    assert "Pareceres" not in sem["text"]
    with pytest.raises(ValueError, match="document_outline"):
        docnav.read(doc, "s99")


def test_secao_longa_vem_em_partes():
    corpo = "\n\n".join(f"Parágrafo {i} " + "palavra " * 60 for i in range(60))
    doc = docnav.build(f"# Único\n\n{corpo}")
    p1 = docnav.read(doc, "s1", max_tokens=500)
    assert p1["parts"] > 1 and p1["tokens"] <= 520 and "part=2" in p1["next"]
    ult = docnav.read(doc, "s1", max_tokens=500, part=99)
    assert ult["part"] == ult["parts"] and "next" not in ult
    gigante = docnav._split("x" * 10_000, 300)                 # parágrafo sem quebra: corta mesmo assim
    assert len(gigante) > 1


def test_sem_titulos_vira_partes():
    corpo = "\n\n".join("linha de texto corrido " * 40 for _ in range(40))
    doc = docnav.build("<!-- Página 1 -->\n" + corpo)
    assert len(doc.sections) > 1 and doc.sections[0].title == "Parte 1 (p. 1)"
    assert docnav.build("").sections == []


def test_busca_sem_acento_e_com_pagina():
    doc = docnav.build(DOC)
    r = docnav.search(doc, "PETICOES pareceres")
    assert r["total"] == 1 and r["results"][0]["section"] == "s3" and r["results"][0]["page"] == 2
    parcial = docnav.search(doc, "pagamento inexistente")
    assert parcial["results"][0]["matched"] == "1/2"
    assert docnav.search(doc, "zzzz")["results"] == []
    with pytest.raises(ValueError):
        docnav.search(doc, " ")
    longo = docnav.build("# T\n\n" + "a " * 300 + "alvo " + "b " * 300)
    snip = docnav.search(longo, "alvo", context_chars=100)["results"][0]["snippet"]
    assert snip.startswith("…") and snip.endswith("…") and "alvo" in snip


def test_sumario_grande_mostra_niveis_de_cima():
    md = "\n\n".join(f"# T{i}\n\n## S{i}\n\n### X{i}\n\ntexto" for i in range(150))
    out = docnav.outline(docnav.build(md), max_sections=100)
    assert out["sections_total"] == 450 and len(out["sections"]) == 100 and "note" in out


def test_memoria_converte_uma_vez_e_percebe_mudanca(tmp_path):
    f = tmp_path / "a.txt"
    f.write_text("um", encoding="utf-8")
    cache = docnav.Cache(size=1)
    feitas = []

    def make():
        feitas.append(1)
        return docnav.build(f.read_text(encoding="utf-8"))

    cache.get(f, ("auto", False), make)
    cache.get(f, ("auto", False), make)
    assert len(feitas) == 1
    cache.get(f, ("auto", True), make)                         # anonimizado é outra versão
    assert len(feitas) == 2
    f.write_text("dois, mudou", encoding="utf-8")
    cache.get(f, ("auto", True), make)
    assert len(feitas) == 3 and len(cache._data) == 1
    cache.clear()
    assert not cache._data


def test_from_result_leva_cobertura_e_aviso():
    from markinho.anonymize import AnonReport
    from markinho.core import ConversionResult
    from markinho.coverage import Coverage

    r = ConversionResult(source=Path("c.pdf"), markdown=DOC, converter="x")
    r.metadata = {"pages": 7}
    r.coverage = Coverage(99.0, 100, 99)
    rep = AnonReport()
    rep.residual["idade"] = 1
    r.anon_report = rep
    doc = docnav.from_result(r, "c.pdf")
    out = docnav.outline(doc)
    assert out["pages"] == 7 and out["text_coverage_percent"] == 99.0 and out["anonymized"] is True
    assert out["warnings"]


# --------------------------------------------------------------------------- #
# Pelo protocolo MCP
# --------------------------------------------------------------------------- #
pytest.importorskip("mcp")
from mcp.client import Client  # noqa: E402

from markinho import mcp_server  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
PESSOAL = ("# Petição Inicial\n\n## Das partes\n\nJoão da Silva, CPF 529.982.247-25, e-mail joao@exemplo.com.br, "
           "residente na cidade.\n\n## Dos fatos\n\nO autor contratou o serviço em março e não recebeu.\n")


@pytest.fixture
def pasta(tmp_path, monkeypatch):
    allowed = tmp_path / "ok"
    allowed.mkdir()
    shutil.copy(ROOT / "exemplos" / "relatorio.docx", allowed / "relatorio.docx")
    (allowed / "peticao.md").write_text(PESSOAL, encoding="utf-8")
    monkeypatch.setattr(mcp_server, "config_path", lambda: tmp_path / "mcp.json")
    for v in ("MARKINHO_MCP_FOLDERS", "MARKINHO_MCP_ALLOW_WRITE", "MARKINHO_MCP_ANONYMIZE"):
        monkeypatch.delenv(v, raising=False)
    mcp_server.save_config([str(allowed)], allow_write=False)
    docnav.CACHE.clear()
    return allowed


def call(tool, args):
    async def go():
        async with Client(mcp_server.build_server()) as c:
            return await c.call_tool(tool, args)
    return asyncio.run(go())


def test_ferramentas_economicas_pelo_mcp(pasta):
    out = call("document_outline", {"path": "relatorio.docx"}).structured_content
    assert out["sections"] and out["source"] == "relatorio.docx" and out["anonymized"] is False
    sid = out["sections"][0]["id"]
    sec = call("read_section", {"path": "relatorio.docx", "section": sid}).structured_content
    assert sec["text"] and sec["id"] == sid
    achou = call("search_document", {"path": "relatorio.docx", "query": "Relatório"}).structured_content
    assert achou["total"] >= 1
    negado = call("document_outline", {"path": "/etc/passwd"})
    assert negado.is_error


def test_anonimizar_a_pedido_e_sempre(pasta):
    claro = call("read_section", {"path": "peticao.md", "section": "s2"}).structured_content["text"]
    assert "529.982.247-25" in claro
    pedido = call("read_section", {"path": "peticao.md", "section": "s2", "anonymize": True}).structured_content
    assert "529.982.247-25" not in pedido["text"] and "joao@exemplo" not in pedido["text"]
    mcp_server.save_config([str(pasta)], allow_write=False, anonymize=True)      # “sempre anonimizar”
    docnav.CACHE.clear()
    forcado = call("read_section", {"path": "peticao.md", "section": "s2", "anonymize": False}).structured_content
    assert "529.982.247-25" not in forcado["text"]
    inteiro = "".join(c.text for c in call("convert_document", {"path": "peticao.md"}).content)
    assert "529.982.247-25" not in inteiro
    assert call("document_outline", {"path": "peticao.md"}).structured_content["anonymized"] is True
    assert mcp_server.load_config()["anonymize"] is True


def test_anonimizar_pela_variavel(pasta, monkeypatch):
    monkeypatch.setenv("MARKINHO_MCP_ANONYMIZE", "1")
    assert mcp_server.anon_options() is not None
    monkeypatch.delenv("MARKINHO_MCP_ANONYMIZE")
    assert mcp_server.anon_options() is None and mcp_server.anon_options(True).save_mapping is False
