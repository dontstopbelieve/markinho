"""Callouts: quadros de nota/aviso do Word e caixas de aviso da web viram > [!NOTE] (GitHub e Obsidian)."""
import docx
from docx.enum.style import WD_STYLE_TYPE
from docx.oxml import OxmlElement
from docx.oxml.ns import qn

from markinho import convert
from markinho.callouts import kind_from_name, render, split_label


def test_rotulos_e_nomes():
    assert split_label("Atenção: não desligue") == ("WARNING", "Não desligue")
    assert split_label("**Dica:** use Ctrl+S") == ("TIP", "Use Ctrl+S")
    assert split_label("Note — read this")[0] == "NOTE"
    assert split_label("Resumo: texto") == (None, "Resumo: texto")
    assert kind_from_name("alert alert-danger") == "CAUTION"
    assert kind_from_name("markdown-alert markdown-alert-important") == "IMPORTANT"
    assert kind_from_name("notes-list") is None and kind_from_name("Normal") is None
    assert render("TIP", "a\n\nb") == "> [!TIP]\n> a\n>\n> b"


def test_word_estilo_caixa_e_sombreado(tmp_path):
    d = docx.Document()
    d.add_paragraph("Nota: parágrafo comum fica como está.")
    d.styles.add_style("Aviso", WD_STYLE_TYPE.PARAGRAPH)
    d.add_paragraph("Não apague a pasta.", style="Aviso")
    p = d.add_paragraph("Dica: salve antes de sair.")
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:fill"), "FFF2CC")
    p._p.get_or_add_pPr().append(shd)
    t = d.add_table(rows=1, cols=1)
    t.cell(0, 0).text = "Importante: prazo é dia 10."
    d.save(tmp_path / "c.docx")
    md = convert(tmp_path / "c.docx", "native").markdown
    assert "Nota: parágrafo comum fica como está." in md                 # sem destaque: não vira callout
    assert "> [!WARNING]\n> Não apague a pasta." in md
    assert "> [!TIP]\n> Salve antes de sair." in md
    assert "> [!IMPORTANT]\n> Prazo é dia 10." in md


def test_caixas_de_aviso_da_web(tmp_path):
    (tmp_path / "p.html").write_text(
        "<h1>Guia</h1><div class='admonition warning'><p class='admonition-title'>Warning</p><p>Cuidado com o "
        "cabo.</p></div><div class='alert alert-success'>Pronto.</div><div class='notes-list'>lista</div>",
        encoding="utf-8")
    md = convert(tmp_path / "p.html", "native").markdown
    assert "> [!WARNING]\n> Cuidado com o cabo." in md and "Warning" not in md.replace("[!WARNING]", "")
    assert "> [!TIP]\n> Pronto." in md and "lista" in md and "[!NOTE]" not in md
