"""Testes: gera arquivos de exemplo de cada formato e verifica a conversão."""
import json
import zipfile
from pathlib import Path

import pytest

from markinho import ConversionError, convert, supported_extensions


@pytest.fixture
def tmp(tmp_path: Path) -> Path:
    return tmp_path


def test_supported():
    for ext in (".pdf", ".docx", ".xlsx", ".pptx", ".html", ".csv", ".json", ".zip", ".epub"):
        assert ext in supported_extensions()


def test_csv(tmp):
    f = tmp / "dados.csv"
    f.write_text("nome;idade\nAna;30\nBruno;25\n", encoding="utf-8")
    md = convert(f).markdown
    assert "| nome | idade |" in md and "| Ana | 30 |" in md


def test_json(tmp):
    f = tmp / "a.json"
    f.write_text(json.dumps({"x": [1, 2]}))
    assert "```json" in convert(f).markdown


def test_html(tmp):
    f = tmp / "p.html"
    f.write_text("<html><head><title>T</title><script>x()</script></head>"
                 "<body><h1>Olá</h1><p>Um <b>teste</b></p><ul><li>a</li></ul></body></html>")
    md = convert(f).markdown
    assert "# Olá" in md and "**teste**" in md and "- a" in md and "x()" not in md


def test_docx(tmp):
    import docx
    d = docx.Document()
    d.add_heading("Relatório", 1)
    p = d.add_paragraph("Texto ")
    p.add_run("negrito").bold = True
    d.add_paragraph("item 1", style="List Bullet")
    d.add_paragraph("item 2", style="List Bullet")
    t = d.add_table(rows=2, cols=2)
    t.cell(0, 0).text, t.cell(0, 1).text, t.cell(1, 0).text, t.cell(1, 1).text = "A", "B", "1", "2"
    f = tmp / "r.docx"
    d.save(f)
    md = convert(f).markdown
    assert "# Relatório" in md and "**negrito**" in md
    assert "- item 1\n- item 2" in md and "| A | B |" in md


def test_xlsx(tmp):
    from openpyxl import Workbook
    wb = Workbook()
    ws = wb.active
    ws.title = "Vendas"
    ws.append(["Produto", "Qtd"])
    ws.append(["Café", 10])
    f = tmp / "v.xlsx"
    wb.save(f)
    md = convert(f).markdown
    assert "## Vendas" in md and "| Café | 10 |" in md


def test_pptx(tmp):
    from pptx import Presentation
    prs = Presentation()
    s = prs.slides.add_slide(prs.slide_layouts[1])
    s.shapes.title.text = "Introdução"
    s.placeholders[1].text = "Ponto principal"
    s.notes_slide.notes_text_frame.text = "Falar devagar"
    f = tmp / "s.pptx"
    prs.save(f)
    md = convert(f).markdown
    assert "## Slide 1: Introdução" in md and "Ponto principal" in md and "Falar devagar" in md


def test_pdf(tmp):
    # PDF mínimo com texto, escrito à mão
    content = b"BT /F1 24 Tf 72 720 Td (Ola PDF) Tj ET"
    objs = [b"<< /Type /Catalog /Pages 2 0 R >>",
            b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
            b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Contents 4 0 R "
            b"/Resources << /Font << /F1 5 0 R >> >> >>",
            b"<< /Length %d >>\nstream\n" % len(content) + content + b"\nendstream",
            b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>"]
    out, offs = b"%PDF-1.4\n", []
    for i, o in enumerate(objs, 1):
        offs.append(len(out))
        out += b"%d 0 obj\n" % i + o + b"\nendobj\n"
    xref = len(out)
    out += b"xref\n0 %d\n0000000000 65535 f \n" % (len(objs) + 1)
    out += b"".join(b"%010d 00000 n \n" % o for o in offs)
    out += b"trailer << /Size %d /Root 1 0 R >>\nstartxref\n%d\n%%%%EOF" % (len(objs) + 1, xref)
    f = tmp / "t.pdf"
    f.write_bytes(out)
    assert "Ola PDF" in convert(f).markdown


def test_zip(tmp):
    f = tmp / "pacote.zip"
    with zipfile.ZipFile(f, "w") as z:
        z.writestr("a.csv", "x,y\n1,2\n")
        z.writestr("b.txt", "olá")
    md = convert(f).markdown
    assert "## a.csv" in md and "| 1 | 2 |" in md and "olá" in md


def test_unsupported(tmp):
    f = tmp / "x.qwerty"
    f.write_text("?")
    with pytest.raises(ConversionError):
        convert(f)


def test_foto_heic_do_iphone():
    """HEIC/HEIF (fotos do iPhone) pelo pi-heif: vira imagem + texto do OCR."""
    pytest.importorskip("pi_heif")
    from markinho.ocr import pick_backend

    r = convert(Path(__file__).parent / "fixtures" / "foto.heic", "auto")
    assert r.engine == "native" and "foto_assets/imagem_001.png" in r.markdown and r.assets
    if pick_backend():
        assert "4821" in r.markdown


def test_heic_sem_pi_heif_explica_o_que_falta(monkeypatch):
    import builtins

    from markinho import pdf

    real = builtins.__import__

    def fake(name, *a, **k):
        if name == "pi_heif":
            raise ImportError(name)
        return real(name, *a, **k)

    monkeypatch.setattr(builtins, "__import__", fake)
    with pytest.raises(RuntimeError, match="pi-heif"):
        pdf.heif_opener()


def test_docx_titulo_e_titulo1_nao_ficam_no_mesmo_nivel(tmp_path):
    import docx
    from markinho.converters import convert_docx
    d = docx.Document()
    d.add_heading("Relatório", 0)
    d.add_heading("Seção", 1)
    d.add_heading("Subseção", 2)
    f = tmp_path / "a.docx"
    d.save(f)
    linhas = [ln for ln in convert_docx(f).splitlines() if ln.startswith("#")]
    assert linhas == ["# Relatório", "## Seção", "### Subseção"]


def test_docx_sem_titulo_mantem_os_niveis(tmp_path):
    import docx
    from markinho.converters import convert_docx
    d = docx.Document()
    d.add_heading("Seção", 1)
    f = tmp_path / "a.docx"
    d.save(f)
    assert "# Seção" in convert_docx(f).splitlines()


def test_docx_marcadores_e_numeracao_ficam_em_listas_separadas(tmp_path):
    import docx
    from markinho.converters import convert_docx
    d = docx.Document()
    d.add_paragraph("um", style="List Bullet")
    d.add_paragraph("passo", style="List Number")
    f = tmp_path / "a.docx"
    d.save(f)
    assert "- um\n\n1. passo" in convert_docx(f)


def test_xlsx_formula_sem_resultado_avisa(tmp_path):
    import openpyxl
    from markinho import convert
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.append(["a", "b"])
    ws.append([1, "=A2+1"])          # o openpyxl não calcula: a célula fica sem resultado guardado
    f = tmp_path / "p.xlsx"
    wb.save(f)
    r = convert(f)
    assert any("fórmula" in w for w in r.warnings)


def test_csv_enorme_avisa_e_pequeno_nao(tmp_path):
    from markinho.converters import BIG_TABLE_ROWS
    grande = tmp_path / "g.csv"
    grande.write_text("a,b\n" + "\n".join(f"{i},x" for i in range(BIG_TABLE_ROWS)), encoding="utf-8")
    r = convert(grande)
    assert any("Tabela grande" in w for w in r.warnings)
    pequeno = tmp_path / "p.csv"
    pequeno.write_text("a,b\n1,x\n", encoding="utf-8")
    assert not any("Tabela grande" in w for w in convert(pequeno).warnings)


def test_xlsx_enorme_avisa(tmp_path):
    import openpyxl
    from markinho.converters import BIG_TABLE_ROWS
    wb = openpyxl.Workbook()
    ws = wb.active
    for i in range(BIG_TABLE_ROWS + 1):
        ws.append([i, "x"])
    f = tmp_path / "g.xlsx"
    wb.save(f)
    assert any("Tabela grande" in w for w in convert(f).warnings)


def test_fold_igual_ao_calculo_antigo():
    import unicodedata
    from markinho.textfix import fold
    for s in ("Petição ÀÉÎ ñ", "plain ascii 123", "e\u0301 ǅ ﬁ 한국어", ""):
        n = unicodedata.normalize("NFKD", s.casefold())
        assert fold(s) == "".join(c for c in n if not unicodedata.combining(c))


def test_html_aninhamento_profundo_vira_texto_sem_travar(tmp_path):
    import time
    from markinho.converters import MAX_HTML_DEPTH
    n = 50_000
    f = tmp_path / "fundo.html"
    f.write_text("<html><body><h1>Título</h1>" + "<div>" * n + "texto <b>fundo</b> aqui" + "</div>" * n
                 + "<p>fim</p></body></html>", encoding="utf-8")
    t = time.time()
    r = convert(f)
    assert time.time() - t < 20
    assert r.converter.startswith("Nativo")
    assert "# Título" in r.markdown and "texto fundo aqui" in r.markdown and "fim" in r.markdown
    assert any(str(MAX_HTML_DEPTH) in w for w in r.warnings)


def test_html_normal_nao_avisa_de_aninhamento(tmp_path):
    f = tmp_path / "ok.html"
    f.write_text("<html><body>" + "<div>" * 50 + "<p>oi</p>" + "</div>" * 50 + "</body></html>", encoding="utf-8")
    assert not any("níveis" in w for w in convert(f).warnings)
