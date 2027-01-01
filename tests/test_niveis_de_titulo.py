# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 dontstopbelieve — Markinho
"""Títulos sem saltos de nível (h1 → h4 vira h1 → h2)."""
from markinho.outline import headings
from markinho.postprocess import normalize_heading_levels as norm


def _niveis(md: str) -> list[int]:
    return [n for n, _, _ in headings(md)]


def test_salto_de_nivel_e_fechado_e_o_aninhamento_fica():
    md = "# A\n\n#### B\n\n##### C\n\n#### D\n\n## E\n\n### F\n\n###### G\n"
    assert _niveis(norm(md)) == [1, 2, 3, 2, 2, 3, 4]


def test_sem_saltos_nada_muda_nem_um_byte():
    md = "# A\n\n## B\n\n### C\n\n## D\n\ntexto\n"
    assert norm(md) == md
    assert norm("texto sem título\n") == "texto sem título\n"


def test_comeca_em_qualquer_nivel_e_volta_para_cima():
    assert _niveis(norm("### A\n\n#### B\n\n# C\n\n### D\n")) == [3, 4, 1, 2]


def test_codigo_e_frontmatter_ficam_como_estao():
    md = "---\ntitle: x\n# nao-e-titulo\n---\n# A\n\n```\n#### dentro do código\n```\n\n#### B\n"
    out = norm(md)
    assert "#### dentro do código" in out and "# nao-e-titulo" in out
    assert _niveis(out) == [1, 2]


def test_conversao_de_epub_com_h1_h2_h4(tmp_path):
    """O EPUB do Dom Casmurro usa h1, h2, h4 e h5: a saída não pula nível."""
    import zipfile

    from markinho import convert

    f = tmp_path / "l.epub"
    cap = ('<html xmlns="http://www.w3.org/1999/xhtml"><head><title>t</title></head><body>'
           "<h1>LIVRO</h1><h2>PARTE</h2><h4>CAPITULO I</h4><p>Texto do capitulo um.</p><h5>Nota</h5><p>x</p></body></html>")
    with zipfile.ZipFile(f, "w") as z:
        z.writestr("mimetype", "application/epub+zip")
        z.writestr("META-INF/container.xml", '<?xml version="1.0"?><container version="1.0" xmlns="urn:oasis:names:tc:opendocument:xmlns:container">'
                   '<rootfiles><rootfile full-path="c.opf" media-type="application/oebps-package+xml"/></rootfiles></container>')
        z.writestr("c.opf", '<?xml version="1.0"?><package xmlns="http://www.idpf.org/2007/opf" version="3.0" unique-identifier="i">'
                   '<metadata xmlns:dc="http://purl.org/dc/elements/1.1/"><dc:identifier id="i">x</dc:identifier><dc:title>t</dc:title>'
                   '<dc:language>pt</dc:language></metadata><manifest><item id="c" href="c.xhtml" media-type="application/xhtml+xml"/></manifest>'
                   '<spine><itemref idref="c"/></spine></package>')
        z.writestr("c.xhtml", cap)
    niveis = _niveis(convert(f, "native", {}).markdown)
    assert all(b - a <= 1 for a, b in zip(niveis, niveis[1:])), niveis
