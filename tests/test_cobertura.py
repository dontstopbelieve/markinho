"""Cobertura do texto: quanto do texto do original aparece no resultado (coverage.py)."""
import json
import zipfile
from pathlib import Path

import pytest

from markinho import coverage
from markinho.coverage import PAGE_NUMBER, REPEATED, ROTATED, ROTATED_MARK, STAMP, Coverage, measure

TEXTO = ("O contratante pagará os honorários combinados em três parcelas mensais iguais, sempre até o quinto dia "
         "útil de cada mês, mediante depósito na conta indicada pela contratada, sem qualquer acréscimo. Atrasos "
         "terão juros de um por cento ao mês e correção monetária pelo índice oficial definido entre as partes.")


def _pagina(corpo: str, n: int) -> str:
    return f"Escritório Exemplo Advocacia\n{corpo}\nPágina {n} de 4"


def test_tudo_presente_da_100():
    cov = measure([TEXTO], TEXTO)
    assert cov.percent == 100.0 and cov.found == cov.words and not cov.missing and not cov.alert


def test_trecho_faltando_aparece_com_a_pagina():
    pages = [TEXTO, TEXTO + " Cláusula penal de dez por cento sobre o valor total do contrato assinado."]
    cov = measure(pages, TEXTO + " " + TEXTO)
    assert cov.percent < 100 and cov.alert
    assert cov.missing_pages == [2]
    assert any("Cláusula penal" in t for _, t in cov.missing)


def test_poucas_palavras_nao_mede():
    assert measure(["Só um título curto"], "Só um título curto") is None


def test_tirados_de_proposito_ficam_fora_da_conta():
    pages = [_pagina(TEXTO, n) for n in range(1, 5)]
    pages[1] += "\nDocumento assinado eletronicamente por Fulano, código verificador 1234567"
    pages[2] += f"\n{ROTATED_MARK}arXiv faixa lateral girada"
    cov = measure(pages, "\n\n".join([TEXTO] * 4))      # o resultado não tem cabeçalho, rodapé nem carimbo
    assert cov.percent == 100.0
    assert set(cov.set_aside) == {REPEATED, PAGE_NUMBER, STAMP, ROTATED}


def test_repetido_que_aparece_no_resultado_conta_normal():
    pages = [_pagina(TEXTO, n) for n in range(1, 5)]
    out = "\n\n".join(f"Escritório Exemplo Advocacia\n{TEXTO}" for _ in range(4))
    cov = measure(pages, out)
    assert REPEATED not in cov.set_aside and cov.percent == 100.0


def test_palavras_coladas_e_hifen_de_fim_de_linha():
    original = TEXTO.replace("honorários combinados", "honorárioscombinados").replace("mensais", "men-\nsais")
    cov = measure([original], TEXTO)
    assert cov.percent == 100.0


def test_imagem_em_base64_e_marcacao_nao_atrapalham():
    out = f"# Título\n\n![x](data:image/png;base64,{'A' * 500})\n\n**{TEXTO}**\n\n| a | b |\n|---|---|"
    assert measure([TEXTO], out).percent == 100.0


def test_pagina_sem_texto_e_listada():
    cov = measure([TEXTO, "", TEXTO], TEXTO + " " + TEXTO)
    assert cov.pages_without_text == [2]


def _zip(path: Path, files: dict[str, str]) -> Path:
    with zipfile.ZipFile(path, "w") as zf:
        for name, data in files.items():
            zf.writestr(name, data)
    return path


W = 'xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"'
A = 'xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main"'
S = 'xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main"'


def test_texto_do_word_powerpoint_e_planilha(tmp_path):
    docx = _zip(tmp_path / "a.docx", {"word/document.xml":
                f'<w:document {W}><w:body><w:p><w:r><w:t>Olá </w:t></w:r><w:r><w:t>mundo</w:t></w:r></w:p>'
                f'<w:p><w:r><w:t>Segundo</w:t></w:r></w:p></w:body></w:document>'})
    assert coverage.source_pages(docx) == (["Olá mundo\nSegundo"], "doc")
    pptx = _zip(tmp_path / "b.pptx", {
        "ppt/slides/slide2.xml": f'<p:sld xmlns:p="x" {A}><a:p><a:r><a:t>Dois</a:t></a:r></a:p></p:sld>',
        "ppt/slides/slide10.xml": f'<p:sld xmlns:p="x" {A}><a:p><a:r><a:t>Dez</a:t></a:r></a:p></p:sld>',
        "ppt/slides/slide1.xml": f'<p:sld xmlns:p="x" {A}><a:p><a:r><a:t>Um</a:t></a:r></a:p></p:sld>'})
    assert coverage.source_pages(pptx) == (["Um", "Dois", "Dez"], "slide")
    xlsx = _zip(tmp_path / "c.xlsx", {"xl/sharedStrings.xml":
                f'<sst {S}><si><t>Receita</t></si><si><r><t>Meta </t></r><r><t>anual</t></r></si></sst>'})
    assert coverage.source_pages(xlsx) == (["Receita\nMeta anual"], "sheet")
    assert coverage.source_pages(_zip(tmp_path / "d.xlsx", {"xl/workbook.xml": "<x/>"})) is None
    txt = tmp_path / "e.txt"
    txt.write_text(TEXTO, encoding="utf-8")
    assert coverage.check(txt, TEXTO).percent == 100.0
    assert coverage.source_pages(tmp_path / "f.png") is None
    (tmp_path / "g.docx").write_bytes(b"isto nao e zip")
    assert coverage.source_pages(tmp_path / "g.docx") is None


def test_pdf_real_com_cabecalho_e_rodape(tmp_path):
    pytest.importorskip("reportlab")
    from make_pdf import make_pdf

    from markinho.core import convert

    pdf = make_pdf(tmp_path / "rel.pdf", pages=4)
    res = convert(pdf)
    cov = res.coverage
    assert cov is not None and cov.unit == "page" and cov.percent >= 97
    assert cov.set_aside.get(REPEATED) or cov.set_aside.get(PAGE_NUMBER)
    assert any(w.startswith("ℹ") and "Cobertura do texto" in w for w in res.warnings)
    from markinho.postprocess import OutputOptions

    assert convert(pdf, output=OutputOptions(coverage=False)).coverage is None


def test_aviso_quando_falta_texto_marca_paginas(monkeypatch, tmp_path):
    from markinho import core

    txt = tmp_path / "a.txt"
    txt.write_text(TEXTO, encoding="utf-8")
    falso = Coverage(80.0, 100, 80, "page", [(3, "trecho perdido aqui")])
    monkeypatch.setattr(coverage, "check", lambda path, raw: falso)
    res = core.convert(txt)
    assert 3 in res.review_pages
    assert any(w.startswith("Cobertura do texto: 80,0%") for w in res.warnings)


def test_erro_na_medicao_nao_derruba_a_conversao(monkeypatch, tmp_path):
    from markinho import core

    def quebra(path, raw):
        raise ValueError("arquivo estranho")

    txt = tmp_path / "a.txt"
    txt.write_text(TEXTO, encoding="utf-8")
    monkeypatch.setattr(coverage, "check", quebra)
    assert core.convert(txt).coverage is None


def test_textos_para_a_tela():
    cov = Coverage(98.25, 400, 393, "page", [], {REPEATED: 12})
    assert "98,2" in coverage.summary(cov) or "98,3" in coverage.summary(cov)
    assert "Ferramentas" in coverage.summary(Coverage(50.0, 10, 5, "page", [(1, "a b c")]))
    assert coverage.reason_label(REPEATED) == "cabeçalhos e rodapés repetidos"
    assert coverage.reason_label("outro") == "outro"
    texto = coverage.caveats()
    assert "de propósito" in texto and "Mantenha sempre a conferência do seu documento" in texto
    assert coverage.percent_text(99.5) == "99,5"


def test_relatorio_do_lote_e_json(tmp_path):
    from markinho import report
    from markinho.cli_json import JsonReport
    from markinho.core import convert

    txt = tmp_path / "a.txt"
    txt.write_text(TEXTO, encoding="utf-8")
    res = convert(txt)
    assert report.row(str(txt), res)["cobertura"] == "100,0"
    col = JsonReport()
    entry = col.ok(str(txt), res)
    assert entry["coverage"]["percent"] == 100.0 and entry["coverage"]["missing"] == []
    json.dumps(entry)


def test_janela_da_cobertura():
    from markinho.gui_tools import CoverageDialog

    visto = []
    cov = Coverage(90.0, 100, 90, "page", [(2, "trecho que faltou no fim")], {STAMP: 4}, [5])
    dlg = CoverageDialog(None, cov, "contrato.pdf", visto.append)
    assert dlg.missing.count() == 1 and "Página 2" in dlg.missing.item(0).text()
    dlg._open(dlg.missing.item(0))
    assert visto == [2]
    vazio = CoverageDialog(None, Coverage(100.0, 50, 50, "doc"), "a.docx")
    assert vazio.missing.count() == 1
