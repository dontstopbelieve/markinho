import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
import zipfile
from pathlib import Path

import pytest

from markinho import convert
from markinho.engines import AUTO, ENGINES, pick_engine
from markinho.exporter import available_formats, export, format_backends, FORMATS_BY_ID
from markinho.textfix import FixOptions

MD = "# Título\n\nTexto com **negrito** e *itálico*.\n\n- a\n  - b\n\n| x | y |\n|---|---|\n| 1 | 2 |\n"
has_pandoc = ENGINES["pandoc"].available()[0]


def test_auto_prefers_native(tmp_path):
    f = tmp_path / "a.csv"
    f.write_text("a,b\n1,2\n")
    assert pick_engine(f, AUTO).id == "native"


def test_unavailable_engine_message(tmp_path):
    """Motor não instalado não faz a conversão falhar: usa o automático e avisa (o aviso diz qual faltou)."""
    if not ENGINES["marker"].available()[0]:
        src = Path(__file__).resolve().parent.parent / "exemplos" / "relatorio.pdf"
        r = convert(src, "marker")
        assert r.markdown.strip() and any("Marker" in w for w in r.warnings)
        assert "pip install marker-pdf" in ENGINES["marker"].available()[1] + ENGINES["marker"].install_hint


def test_fix_applied_and_raw_kept(tmp_path):
    f = tmp_path / "t.txt"
    f.write_text("AvaliaÃ§Ã£o", encoding="utf-8")
    r = convert(f, fix=FixOptions())
    assert r.markdown.strip() == "Avaliação" and "Ã" in r.raw_markdown and r.fix_report.total
    assert convert(f).markdown.strip() == "AvaliaÃ§Ã£o"  # sem fix = texto original


def test_pdf_layout(tmp_path):
    pytest.importorskip("reportlab")
    pytest.importorskip("pdfplumber")
    from make_pdf import make_pdf

    full = convert(make_pdf(tmp_path / "r.pdf"), "native").markdown
    assert "Documento Interno" in full and "Página 2" in full              # padrão: o arquivo sai completo
    md = convert(tmp_path / "r.pdf", "native", {"pdf_strip_headers": True}).markdown
    assert "# Relatório Anual de Vendas" in md
    assert "# Seção 2: Resultados" in md and "## Detalhes" in md
    assert "| Nordeste | 250 | 200 |" in md
    assert "Documento Interno" not in md and "Página 2" not in md   # cabeçalho/rodapé removidos
    only2 = convert(tmp_path / "r.pdf", "native", {"pages": "2"}).markdown
    assert "Seção 2" in only2 and "Seção 1" not in only2


@pytest.mark.skipif(not has_pandoc, reason="Pandoc não instalado")
def test_pandoc_engine(tmp_path):
    import docx
    d = docx.Document()
    d.add_heading("Olá", 1)
    d.add_paragraph("mundo")
    d.save(tmp_path / "a.docx")
    r = convert(tmp_path / "a.docx", "pandoc")
    assert r.engine == "pandoc" and "# Olá" in r.markdown


@pytest.mark.parametrize("fid", ["docx", "html", "pdf", "plain"])
def test_native_export(tmp_path, fid):
    fmt = FORMATS_BY_ID[fid]
    target = tmp_path / f"out{fmt.ext}"
    assert export(MD, target, fid, backend="native") == "native"
    assert target.stat().st_size > 40
    if fid == "plain":
        txt = target.read_text(encoding="utf-8")
        assert "Título" in txt and "**" not in txt and "|" not in txt
    if fid == "docx":
        import docx
        d = docx.Document(target)
        styles = [p.style.name for p in d.paragraphs]
        assert "Heading 1" in styles and "List Bullet 2" in styles and len(d.tables) == 1
    if fid == "pdf":
        assert target.read_bytes().startswith(b"%PDF")


@pytest.mark.skipif(not has_pandoc, reason="Pandoc não instalado")
def test_pandoc_export_all(tmp_path):
    for fmt in available_formats():
        if "pandoc" not in format_backends(fmt):
            continue
        target = tmp_path / f"{fmt.id}{fmt.ext}"
        assert export(MD, target, fmt.id, backend="pandoc") == "pandoc"
        assert target.stat().st_size > 0, fmt.id
    with zipfile.ZipFile(tmp_path / "docx.docx") as z:
        assert "Título" in z.read("word/document.xml").decode()


def test_word_pelo_pandoc_traz_as_imagens(tmp_path):
    """As imagens com tamanho saíam como <img src="/tmp/..."> e se perdiam (pasta temporária apagada)."""
    import docx
    from PIL import Image

    from markinho.engines import ENGINES
    from markinho.postprocess import OutputOptions

    if not ENGINES["pandoc"].available()[0]:
        pytest.skip("Pandoc não instalado")
    Image.new("RGB", (20, 20), "red").save(tmp_path / "p.png")
    d = docx.Document()
    d.add_paragraph("com imagem")
    d.add_picture(str(tmp_path / "p.png"))
    d.save(tmp_path / "b.docx")
    r = convert(tmp_path / "b.docx", "pandoc", output=OutputOptions(images="folder"))
    assert len(r.assets) == 1 and "b_assets/imagem_001.png" in r.markdown and "<img" not in r.markdown
    r = convert(tmp_path / "b.docx", "pandoc", output=OutputOptions(images="none"))
    assert "<img" not in r.markdown and "/tmp/" not in r.markdown


def test_img_html_vira_markdown_so_quando_local():
    from markinho.assets import html_images_to_markdown as h

    assert h('<img src="https://x.com/a.png">') == '<img src="https://x.com/a.png">'      # web: fica
    assert h('<img alt="Logo" src="/tmp/a.png" style="width:3in" />') == "![Logo](/tmp/a.png)"
    assert h("<img src='m/b c.png'>") == "![](<m/b c.png>)"


@pytest.mark.skipif(not has_pandoc, reason="Pandoc não instalado")
def test_docx_exportado_sai_em_a4_e_pt_br(tmp_path):
    """Word aberto em computador de outro país usaria Carta e corretor em inglês se o arquivo não dissesse."""
    import docx
    out = tmp_path / "a.docx"
    export(MD, out, "docx", backend="pandoc")
    d = docx.Document(str(out))
    larguras = [round(s.page_width.mm) for s in d.sections if s.page_width]
    assert larguras == [210]
    with zipfile.ZipFile(out) as z:
        assert 'w:val="pt-BR"' in z.read("word/styles.xml").decode()
        assert z.read("word/document.xml").decode().count("<w:sectPr") == 1


def test_pdf_nativo_leva_as_imagens_e_cabe_na_pagina(tmp_path):
    """Sem a pasta-base o Qt trocava toda imagem por um ícone quebrado de 16×16; imagem grande estourava a página."""
    import pypdf
    from PIL import Image
    Image.new("RGB", (3000, 2000), (200, 40, 40)).save(tmp_path / "grande.png")
    Image.new("RGB", (300, 200), (40, 40, 200)).save(tmp_path / "pequena.png")
    md = "# Fotos\n\n![g](grande.png)\n\ntexto\n\n![p](pequena.png)\n"
    out = tmp_path / "a.pdf"
    export(md, out, "pdf", backend="native", base_dir=tmp_path)
    r = pypdf.PdfReader(str(out))
    tam = sorted(im.image.size for p in r.pages for im in p.images)
    assert tam == [(300, 200), (3000, 2000)]
    pagina_w = float(r.pages[0].mediabox.width)
    assert pagina_w < 700 and len(r.pages) <= 2              # a foto grande foi encolhida na página, não ocupa dezenas


def test_docx_nativo_leva_as_imagens_e_cabe_na_pagina(tmp_path):
    """Antes o motor nativo trocava toda imagem por “[imagem: …]”."""
    import base64
    import io

    import docx
    from PIL import Image
    Image.new("RGB", (3000, 2000), (200, 40, 40)).save(tmp_path / "grande.png")
    buf = io.BytesIO()
    Image.new("RGB", (40, 30), (0, 0, 255)).save(buf, "PNG")
    uri = "data:image/png;base64," + base64.b64encode(buf.getvalue()).decode()
    md = (f"# Fotos\n\n![Foto grande](grande.png)\n\n![embutida]({uri})\n\n![web](https://x.com/a.png)\n\n"
          "![fora](../fora.png)\n")
    out = tmp_path / "a.docx"
    export(md, out, "docx", backend="native", base_dir=tmp_path)
    d = docx.Document(str(out))
    pics = d.inline_shapes
    assert len(pics) == 2
    sec = d.sections[-1]
    assert pics[0].width <= sec.page_width - sec.left_margin - sec.right_margin
    assert pics[0].height <= sec.page_height - sec.top_margin - sec.bottom_margin
    texto = "\n".join(p.text for p in d.paragraphs)
    assert "[imagem: fora]" in texto and "[imagem: Foto grande]" not in texto
    assert 'descr="Foto grande"' in d.element.xml


def test_mais_formatos_agrupa_os_de_nicho():
    from PySide6.QtWidgets import QComboBox

    from markinho.exporter import MORE_FORMATS, available_formats, fill_format_combo, grouped_formats

    comuns, mais = grouped_formats()
    assert {f.id for f in comuns} | {f.id for f in mais} == {f.id for f in available_formats()}
    assert all(f.id in MORE_FORMATS for f in mais) and not any(f.id in MORE_FORMATS for f in comuns)
    cb = QComboBox()
    fill_format_combo(cb)
    ids = [cb.itemData(i) for i in range(cb.count())]
    assert [i for i in ids if i] == [f.id for f in comuns] + [f.id for f in mais]
    if mais:
        sep = ids.index("")
        assert not cb.model().item(sep).isEnabled() and ids[sep + 1] == mais[0].id
