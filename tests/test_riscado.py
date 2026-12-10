# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 dontstopbelieve — Markinho
"""Texto riscado (tachado) e alterações controladas do Word."""
from docx import Document
from docx.oxml import parse_xml

from markinho.converters import html_to_markdown
from markinho.core import convert

_NS = 'xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"'


def test_html_every_strike_form_kept():
    md = html_to_markdown('<p>A <s>a</s> <del>b</del> <strike>c</strike> '
                          '<span style="color:red; text-decoration: line-through">d</span> '
                          '<b style="text-decoration-line:line-through">e</b> fim</p>')
    assert md.strip() == "A ~~a~~ ~~b~~ ~~c~~ ~~d~~ ~~e~~ fim"


def test_html_underline_style_not_strike():
    assert "~~" not in html_to_markdown('<p><span style="text-decoration: underline">x</span></p>')


def test_docx_tracked_insertion_kept_deletion_dropped(tmp_path):
    d = Document()
    p = d.add_paragraph("O prazo é de ")
    p._p.append(parse_xml(f'<w:del {_NS} w:id="1" w:author="A"><w:r><w:delText>30 dias</w:delText></w:r></w:del>'))
    p._p.append(parse_xml(f'<w:ins {_NS} w:id="2" w:author="A"><w:r><w:t>60 dias</w:t></w:r></w:ins>'))
    p.add_run(" corridos.")
    q = d.add_paragraph("Campo: ")
    q._p.append(parse_xml(f'<w:sdt {_NS}><w:sdtContent><w:r><w:t>Maria</w:t></w:r></w:sdtContent></w:sdt>'))
    r = d.add_paragraph("Texto ")
    r.add_run("riscado").font.strike = True
    path = tmp_path / "alteracoes.docx"
    d.save(path)
    md = convert(path, "native", {}).markdown
    assert "O prazo é de 60 dias corridos." in md and "30 dias" not in md
    assert "Campo: Maria" in md
    assert "Texto ~~riscado~~" in md


def _struck_pdf(path):
    """PDF com riscado de verdade (traço no meio), sublinhado (traço embaixo), linha de grade comprida passando
    por um rótulo e texto miúdo riscado (miniatura de figura)."""
    from reportlab.lib.pagesizes import A4
    from reportlab.pdfgen import canvas

    c = canvas.Canvas(str(path), pagesize=A4)
    H = A4[1]
    c.setFont("Helvetica", 11)

    def text(x, y, s):
        c.drawString(x, H - y, s)
        return x + c.stringWidth(s, "Helvetica", 11)

    x = text(72, 100, "O prazo é de ")
    end = text(x, 100, "trinta dias")
    c.setLineWidth(0.6)
    c.line(x, H - 100 + 3.4, end, H - 100 + 3.4)              # risco no meio das letras
    text(end, 100, " sessenta dias corridos.")
    x = text(72, 130, "Texto ")
    end = text(x, 130, "sublinhado")
    c.line(x, H - 130 - 1.5, end, H - 130 - 1.5)               # sublinhado: embaixo
    text(72, 160, "Gráfico 37")
    c.line(40, H - 160 + 3.4, 560, H - 160 + 3.4)              # linha de grade: muito além do rótulo
    c.setFont("Helvetica", 4)
    c.drawString(72, H - 190, "miniatura")
    c.line(72, H - 190 + 1.3, 90, H - 190 + 1.3)
    c.save()
    return path


def test_pdf_struck_words_marked(tmp_path):
    md = convert(_struck_pdf(tmp_path / "riscado.pdf"), "native", {}).markdown
    assert "O prazo é de ~~trinta dias~~ sessenta dias corridos." in md
    assert "~~sublinhado~~" not in md and "Texto sublinhado" in md
    assert "~~Gráfico" not in md and "~~37~~" not in md
    assert "~~miniatura~~" not in md


def test_join_strikes():
    from markinho.pdf import join_strikes

    assert join_strikes("~~a~~ ~~b~~ c ~~d~~") == "~~a b~~ c ~~d~~"
    assert join_strikes("texto ~~~~ cerca") == "texto ~~~~ cerca"      # o que já estava no original fica


# ---------------------------------------------------------------- escolha do que fazer com o riscado
from markinho import riscado  # noqa: E402

DOC = ("<!-- Página 1 -->\n\nO prazo é de ~~trinta dias~~ sessenta dias.\n\n"
       "<!-- Página 2 -->\n\n~~Parágrafo revogado.~~\n\n```\ncódigo ~~não conta~~\n```\n")


def test_find_with_pages_and_skips_code():
    items = riscado.find(DOC)
    assert [(it.text, it.page) for it in items] == [("trinta dias", 1), ("Parágrafo revogado.", 2)]
    assert riscado.find("sem nada ~~~ cerca") == []


def test_find_pages_from_page_starts():
    md = "Primeira página com ~~velho~~ texto.\n\nSegunda página aqui ~~outro~~ fim."
    items = riscado.find(md, page_starts=[(1, "Primeira página"), (2, "Segunda página")])
    assert [it.page for it in items] == [1, 2]


def test_apply_modes():
    assert riscado.apply(DOC, "manter") == DOC
    out = riscado.apply(DOC, "tirar")
    assert "O prazo é de sessenta dias." in out and "revogado" not in out and "~~não conta~~" in out
    out = riscado.apply(DOC, "etiqueta")
    assert "[riscado no original: trinta dias]" in out
    out = riscado.apply(DOC, "ignorar")
    assert "O prazo é de trinta dias sessenta dias." in out
    out = riscado.apply(DOC, "fim")
    assert out.rstrip().endswith("- página 2: Parágrafo revogado.")
    assert "## Trechos riscados no original" in out and "- página 1: trinta dias" in out
    assert "O prazo é de sessenta dias." in out


def test_apply_per_item_overrides():
    items = riscado.find(DOC)
    out = riscado.apply(DOC, "manter", {items[1].key: "tirar"})
    assert "~~trinta dias~~" in out and "revogado" not in out


def test_summary_says_probable():
    items = riscado.find(DOC, certain=False)
    assert "2 trechos" in riscado.summary(items) and "confira" in riscado.summary(items)
    assert riscado.summary([]) == ""


def test_join_words_keeps_original_tildes():
    from markinho.pdf import _join_words

    ws = [{"text": "a~~~~b", "x0": 0, "x1": 20, "size": 10}, {"text": "velho", "x0": 25, "x1": 50, "size": 10, "strike": True},
          {"text": "texto", "x0": 55, "x1": 80, "size": 10, "strike": True}, {"text": "fim", "x0": 85, "x1": 99, "size": 10}]
    assert _join_words(ws) == "a~~~~b ~~velho texto~~ fim"


# ---------------------------------------------------------------- janela: faixa amarela
def test_janela_faixa_amarela_do_riscado(tmp_path):
    import time

    from PySide6 import QtWidgets
    from PySide6.QtCore import QSettings

    QSettings.setPath(QSettings.IniFormat, QSettings.UserScope, str(tmp_path))
    QSettings.setDefaultFormat(QSettings.IniFormat)
    app = QtWidgets.QApplication.instance() or QtWidgets.QApplication([])
    from markinho.gui import MainWindow

    doc = tmp_path / "contrato.html"
    doc.write_text("<p>O prazo é de <s>trinta dias</s> sessenta dias.</p><p>Cláusula <del>revogada</del> fim.</p>",
                   encoding="utf-8")
    w = MainWindow()
    try:
        w.settings.clear()
        w.act_auto.setChecked(False)
        w.add_paths([str(doc)])
        w.convert_queue()
        end = time.time() + 30
        while time.time() < end and (w.entries[str(doc)].result is None or w.entries[str(doc)].busy):
            app.processEvents()
            time.sleep(0.02)
        e = w.entries[str(doc)]
        w._show_item(w._find(str(doc)))
        app.processEvents()
        p = w.struck_panel
        assert not p.isHidden() and "2 trechos riscados" in p.title.text()
        assert p.buttons["manter"].isChecked() and "~~trinta dias~~" in e.text
        p.buttons["tirar"].click()
        app.processEvents()
        assert "trinta" not in e.text and "sessenta dias" in e.text and p.buttons["tirar"].isChecked()
        p.buttons["fim"].click()
        assert e.text.rstrip().endswith("- revogada") and "## Trechos riscados no original" in e.text
        # um a um: o 1º trecho fica, o 2º sai
        items = e.result.struck
        w._apply_struck(e, "manter", {items[1].key: "tirar"})
        assert "~~trinta dias~~" in e.text and "revogada" not in e.text
        # outra opção de saída nas Configurações: a escolha deste arquivo continua valendo
        w._refix_all()
        assert "~~trinta dias~~" in e.text and "revogada" not in e.text
    finally:
        w.close()
        from PySide6.QtCore import QThreadPool

        QThreadPool.globalInstance().waitForDone(10000)
        from test_pendencias import _drain

        _drain(app, w)
