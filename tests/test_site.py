# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 dontstopbelieve — Markinho
"""Site do GitHub Pages (docs/): página inicial com selos, faixa de números e mosaico de recursos nos três idiomas,
e as páginas geradas em dia com o gerador (packaging/vitrine/site.py)."""
import importlib.util
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
_spec = importlib.util.spec_from_file_location("vitrine_site", ROOT / "packaging" / "vitrine" / "site.py")
site = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(site)


@pytest.mark.parametrize("lang", ["en", "pt", "es"])
def test_inicial_tem_selos_numeros_e_mosaico(lang):
    h = site.HOME[lang]
    page = site.home_page(lang)
    assert len(h["pills"]) == 3 and page.count('class="pills"') == 1
    assert len(h["stats"]) == 4 and page.count("<li><b>") == 4
    cards = sum(len(c) for _, c in h["bento"])
    assert page.count('class="bcard"') == cards == 12
    assert page.count("<svg") >= cards                      # um ícone por cartão (SVG nosso, sem emoji)
    assert not any(ch in page for ch in "📄🔍📊🛡🤖🔐🚩👁📏🎛⚖")
    assert page.count("<details><summary>" + h["more_label"]) == cards     # texto completo continua na página


@pytest.mark.parametrize("lang", ["en", "pt", "es"])
def test_cartoes_apontam_para_textos_que_existem(lang):
    h = site.HOME[lang]
    for _, cards in h["bento"]:
        for icon, kind, i, short in cards:
            assert icon in site._SVG and short
            assert i < len({"f": h["features"], "u": h["unique"]}[kind])


def test_sem_promessa_de_nada_sai_nos_numeros():
    # regra 2 do projeto: nos textos públicos, nunca “0 uploads”/“nada sai”; só “funciona sem internet”
    for lang in ("en", "pt", "es"):
        txt = " ".join(t for _, t in site.HOME[lang]["stats"]).lower()
        assert "upload" not in txt and "carga" not in txt


@pytest.mark.parametrize("lang", ["en", "pt", "es"])
def test_docs_em_dia_com_o_gerador(lang):
    f = ROOT / "docs" / site.PREFIX[lang] / "index.html"
    assert f.read_text(encoding="utf-8") == site.home_page(lang), "rode: python packaging/vitrine/site.py"
    assert site.CSS == (ROOT / "docs" / "assets" / "site.css").read_text(encoding="utf-8")


@pytest.mark.parametrize("lang", ["en", "pt", "es"])
def test_doacao_botao_no_topo_e_secao_no_corpo(lang):
    from markinho.support import PIX_KEY, PIX_PAYLOAD

    page = site.home_page(lang)
    u = site.UI[lang]
    home = site.rel(lang, lang, None)
    assert f'<a class="btn small ghost" href="{home}#donate">{u["nav_donate"]}</a>' in page   # botão no topo
    assert page.count('id="donate"') == 1                                             # seção no corpo
    assert PIX_KEY in page and PIX_PAYLOAD in page and "apoie-pix.png" in page
    assert (ROOT / "docs" / "img" / "apoie-pix.png").read_bytes() == \
        (ROOT / "markinho" / "resources" / "apoie-pix.png").read_bytes()
    assert "github.com/sponsors" not in page          # o GitHub Sponsors ainda não foi aprovado: sem link morto
    other = site.topic_page(lang, "pdf")
    assert f"{home}#donate" in other and "Pix" not in other      # nas outras páginas só o botão (leva à inicial)


@pytest.mark.parametrize("lang", ["en", "pt", "es"])
def test_pagina_de_comparacao_e_llms_txt(lang):
    page = site.topic_page(lang, "compare")
    for nome in ("Markinho", "Docling", "MarkItDown", "Marker"):
        assert page.count(nome) >= 3
    assert "<table class=\"cmp\">" in page and page.count("<tr>") == 5        # cabeçalho + 4 ferramentas
    assert "nada sai" not in page.lower() and "nothing leaves" not in page.lower()   # regra 2: sem promessa absoluta
    f = ROOT / "docs" / site.PREFIX[lang] / (site.SLUGS["compare"][lang] + ".html")
    assert f.read_text(encoding="utf-8") == page, "rode: python packaging/vitrine/site.py"
    assert site.url(lang, "compare") in (ROOT / "docs" / "sitemap.xml").read_text(encoding="utf-8")


def test_llms_txt_em_dia_e_diz_que_o_nome_nao_e_apelido():
    txt = (ROOT / "docs" / "llms.txt").read_text(encoding="utf-8")
    assert txt == site.llms_txt()
    assert "not a person's nickname" in txt and "MarkItDown" in txt and site.SITE in txt


@pytest.mark.parametrize("lang", ["en", "pt", "es"])
def test_paginas_de_resultados_e_de_ia_local(lang):
    b = site.topic_page(lang, "bench")
    num = (lambda x: x.replace(".", ",")) if lang != "en" else (lambda x: x)
    for n in ("54.2%", "58.7%", "0.863", "0.9185", "99.5%"):           # os mesmos números do README
        assert num(n) in b.replace(" %", "%")
    assert b.count("<tr>") == 9                                            # cabeçalho + 8 categorias
    loc = site.topic_page(lang, "local")
    assert "AnythingLLM" in loc and "Ollama" in loc and "nothing leaves" not in loc.lower() and "nada sai" not in loc.lower()
    for key in ("bench", "local"):
        f = ROOT / "docs" / site.PREFIX[lang] / (site.SLUGS[key][lang] + ".html")
        assert f.read_text(encoding="utf-8") == site.topic_page(lang, key)
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    for row in site.TOPICS["bench"]["en"]["table"]["rows"]:
        assert row[1] in readme and row[2] in readme                       # tabela do site = tabela do README
