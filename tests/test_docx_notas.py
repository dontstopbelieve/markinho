# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 dontstopbelieve — Markinho
"""Word: notas de rodapé e de fim entram no resultado do leitor nativo ([^N] no texto e a nota no fim).
Réplica escrita no teste (nunca documento real de terceiros)."""
import zipfile

from markinho.core import convert
from markinho.postprocess import OutputOptions


def _notas_docx(out):
    from docx import Document

    d = Document(); d.add_paragraph("Texto principal com referência"); d.add_paragraph("Segundo parágrafo com outra nota")
    d.save(out)
    W = 'xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"'
    foot = f'''<?xml version="1.0" encoding="UTF-8" standalone="yes"?><w:footnotes {W}>
    <w:footnote w:type="separator" w:id="-1"><w:p><w:r><w:separator/></w:r></w:p></w:footnote>
    <w:footnote w:type="continuationSeparator" w:id="0"><w:p><w:r><w:continuationSeparator/></w:r></w:p></w:footnote>
    <w:footnote w:id="1"><w:p><w:r><w:footnoteRef/></w:r><w:r><w:t xml:space="preserve"> Conforme o artigo 5º da Constituição.</w:t></w:r></w:p></w:footnote>
    </w:footnotes>'''
    endn = f'''<?xml version="1.0" encoding="UTF-8" standalone="yes"?><w:endnotes {W}>
    <w:endnote w:type="separator" w:id="-1"><w:p><w:r><w:separator/></w:r></w:p></w:endnote>
    <w:endnote w:type="continuationSeparator" w:id="0"><w:p><w:r><w:continuationSeparator/></w:r></w:p></w:endnote>
    <w:endnote w:id="1"><w:p><w:r><w:endnoteRef/></w:r><w:r><w:t xml:space="preserve"> Fonte: pesquisa de campo de 2024.</w:t></w:r></w:p></w:endnote>
    </w:endnotes>'''
    zin = zipfile.ZipFile(out); items = {n: zin.read(n) for n in zin.namelist()}; zin.close()
    doc = items["word/document.xml"].decode()
    doc = doc.replace("Texto principal com referência</w:t></w:r>", 'Texto principal com referência</w:t></w:r><w:r><w:rPr><w:rStyle w:val="FootnoteReference"/></w:rPr><w:footnoteReference w:id="1"/></w:r>', 1)
    doc = doc.replace("Segundo parágrafo com outra nota</w:t></w:r>", 'Segundo parágrafo com outra nota</w:t></w:r><w:r><w:endnoteReference w:id="1"/></w:r>', 1)
    items["word/document.xml"] = doc.encode()
    items["word/footnotes.xml"] = foot.encode(); items["word/endnotes.xml"] = endn.encode()
    rels = items["word/_rels/document.xml.rels"].decode().replace("</Relationships>",
     '<Relationship Id="rIdFn" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/footnotes" Target="footnotes.xml"/>'
     '<Relationship Id="rIdEn" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/endnotes" Target="endnotes.xml"/></Relationships>')
    items["word/_rels/document.xml.rels"] = rels.encode()
    ct = items["[Content_Types].xml"].decode().replace("</Types>",
     '<Override PartName="/word/footnotes.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.footnotes+xml"/>'
     '<Override PartName="/word/endnotes.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.endnotes+xml"/></Types>')
    items["[Content_Types].xml"] = ct.encode()
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        for n, b in items.items(): z.writestr(n, b)
    return out


def test_notas_de_rodape_e_de_fim(tmp_path):
    md = convert(_notas_docx(tmp_path / "notas.docx"), "native").markdown
    assert "Texto principal com referência[^1]" in md and "outra nota[^fim-1]" in md
    assert "[^1]: Conforme o artigo 5º da Constituição." in md
    assert "[^fim-1]: Fonte: pesquisa de campo de 2024." in md
    assert md.index("[^1]:") > md.index("Segundo parágrafo")              # as notas ficam no fim
    assert "separator" not in md.lower()


def test_notas_passam_pelo_mdformat(tmp_path):
    md = convert(_notas_docx(tmp_path / "notas.docx"), "native", output=OutputOptions(profile="mdformat")).markdown
    assert "\\[^1" not in md and "[^1]: Conforme" in md and "referência[^1]" in md


def test_documento_sem_notas_nao_muda(tmp_path):
    from docx import Document

    d = Document()
    d.add_paragraph("Só texto.")
    d.save(tmp_path / "s.docx")
    assert "[^" not in convert(tmp_path / "s.docx", "native").markdown
