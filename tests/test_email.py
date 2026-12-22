# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 dontstopbelieve — Markinho
"""E-mail (.eml): cabeçalhos com acento, corpo em HTML sem script, anexos só listados (nunca abertos)."""
from markinho.core import convert

EML = """From: =?utf-8?q?Jo=C3=A3o_Silva?= <joao@exemplo.org>
To: Maria <maria@exemplo.org>
Subject: =?utf-8?q?Relat=C3=B3rio_de_dezembro?=
Date: Mon, 21 Dec 2026 10:00:00 -0300
MIME-Version: 1.0
Content-Type: multipart/mixed; boundary="B"

--B
Content-Type: multipart/alternative; boundary="A"

--A
Content-Type: text/plain; charset=utf-8

Texto simples.
--A
Content-Type: text/html; charset=utf-8

<html><body><h2>Resumo</h2><p>Ol&aacute; <b>Maria</b>.</p><script>alert(1)</script></body></html>
--A--
--B
Content-Type: application/pdf; name="rel.pdf"
Content-Disposition: attachment; filename="rel.pdf"
Content-Transfer-Encoding: base64

JVBERi0xLjQK
--B--
"""


def test_eml_vira_markdown_e_lista_anexos(tmp_path):
    f = tmp_path / "m.eml"
    f.write_text(EML, encoding="utf-8")
    res = convert(f)
    md = res.markdown
    assert md.startswith("# Relatório de dezembro")
    assert "João Silva" in md and "**Para:**" in md
    assert "## Resumo" in md and "**Maria**" in md and "alert(1)" not in md      # HTML entra, script não
    assert "- rel.pdf (application/pdf)" in md
    assert any("anexo" in str(w) for w in res.warnings)


def test_eml_so_texto_e_cabecalho_ruim(tmp_path):
    f = tmp_path / "t.eml"
    f.write_text("Subject: Oi\nContent-Type: text/plain\n\nSó texto.\n", encoding="utf-8")
    md = convert(f).markdown
    assert md.startswith("# Oi") and "Só texto." in md and "Anexos" not in md
    g = tmp_path / "v.eml"
    g.write_bytes(b"")
    assert convert(g).markdown.startswith("# v")
