# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 dontstopbelieve — Markinho
"""Defeitos achados na revisão de código de 02/01/2027 (cada teste falha sem a correção)."""
import shutil
import time
from pathlib import Path

import pytest

EX = Path(__file__).resolve().parent.parent / "exemplos"


def test_comentario_no_meio_da_linha_nao_cola_a_linha_seguinte():
    from markinho.postprocess import apply_profile, strip_comments

    assert strip_comments("## Título <!-- x -->\nParágrafo") == "## Título \nParágrafo"
    assert strip_comments("- item <!-- c -->\n- outro") == "- item \n- outro"
    assert strip_comments("antes\n<!-- p. 3 -->\ndepois") == "antes\ndepois"        # comentário sozinho: a linha some
    assert apply_profile("a <!-- x -->\nb", "llm") == "a \nb"


def test_marcador_escrito_pelo_autor_nao_quebra_nem_e_trocado():
    from markinho.postprocess import mdformat_text, protect_math, restore_math

    texto = "Fórmula $x^2$ e a palavra MKMATH7X e MKMATHK0N0X e MKNOTE9X e nota[^1].\n\n[^1]: rodapé\n"
    guardado_md, saved = protect_math(texto)
    assert restore_math(guardado_md, saved) == texto
    out = mdformat_text(texto)                                   # antes: IndexError
    assert "MKMATH7X" in out and "MKMATHK0N0X" in out and "MKNOTE9X" in out and "$x^2$" in out


def test_csv_do_relatorio_nao_vira_formula(tmp_path):
    import csv

    from markinho import report

    rows = [{"arquivo": "=HYPERLINK(\"http://x\").pdf", "pasta": "/p", "avisos": "@SUM(1+1)", "erro": "-2+3", "estado": "ok",
             "situacao": "Convertido", "caracteres": 10}]
    out = tmp_path / "r.csv"
    report.to_csv(rows, out)
    with open(out, newline="", encoding="utf-8-sig") as fh:
        linhas = list(csv.reader(fh, delimiter=";"))
    cab, dados = linhas[0], linhas[1]
    for coluna in ("Arquivo", "Avisos", "Erro"):
        assert dados[cab.index(coluna)][0] == "'"
    assert dados[cab.index("Caracteres")] == "10" and dados[cab.index("Pasta")] == "/p"


def test_relatorio_nao_trava_com_milhares_de_comentarios_abertos():
    from types import SimpleNamespace as NS

    from markinho import report

    md = "<!-- x " * 20000 + "\n" * 5000 + "palavra outra\n"
    t = time.time()
    m = report.metrics(NS(markdown=md, assets={}, metadata={}))
    assert time.time() - t < 5 and m["words"] >= 0


def test_titulo_dos_metadados_so_descarta_o_generico():
    from markinho.postprocess import useful_title

    for bom in ("Documentação da API", "Documento de requisitos", "Relatório 2023/2024", "Documentary sobre o mar"):
        assert useful_title(bom) == bom
    for ruim in ("Document1", "Documento 2", "document", "Untitled-3", "Sem título 1", "Microsoft Word - x", "Slide 1",
                 r"C:\pasta\x", "/home/x/y"):
        assert useful_title(ruim) == "", ruim


def test_linha_horizontal_no_inicio_nao_e_cabecalho():
    from markinho.postprocess import strip_frontmatter

    slides = "---\n\n# Slide 1\ntexto\n\n---\n\n# Slide 2\n"
    assert strip_frontmatter(slides) == slides
    assert strip_frontmatter("---\ntitle: X\nauthor: Y\n---\n\n# A\n") == "# A\n"
    assert strip_frontmatter("---\ntitle: X\n----\nmais\n---\ncorpo") == "corpo"
    assert strip_frontmatter("---\ntitle: X\n---texto\n") == "---\ntitle: X\n---texto\n"       # o fecho é só “---”


def test_perfis_de_saida_estao_traduzidos():
    from markinho import i18n
    from markinho.postprocess import PROFILES

    i18n.set_language_for_tests("en")
    try:
        nomes = [i18n.tr(label) for _, label in PROFILES]
    finally:
        i18n.set_language_for_tests("pt")
    assert all("Padronizado" not in n and "Texto para IA" not in n for n in nomes)


def _espera(app, w, got, n, limite=40):
    fim = time.time() + limite
    while len(got) < n and time.time() < fim:
        w.scan()
        app.processEvents()
        time.sleep(0.2)


def test_subpasta_nova_criada_com_o_programa_fechado_e_convertida(tmp_path, monkeypatch):
    from PySide6.QtCore import QCoreApplication

    from markinho.watch import FolderWatcher

    app = QCoreApplication.instance() or QCoreApplication([])
    monkeypatch.setenv("XDG_CONFIG_HOME", str(tmp_path / "cfg"))
    inbox, out = tmp_path / "entrada", tmp_path / "saida"
    inbox.mkdir()
    (inbox / "velha").mkdir()
    shutil.copy(EX / "relatorio.docx", inbox / "velha" / "antigo.docx")
    w = FolderWatcher(inbox, out, recursive=True)
    assert w.start()                                              # 1ª vez: o que já estava lá é ignorado
    w.stop()
    (inbox / "clientes").mkdir()                                  # chegou com o Markinho fechado
    shutil.copy(EX / "relatorio.docx", inbox / "clientes" / "novo.docx")
    w2 = FolderWatcher(inbox, out, recursive=True)
    got = []
    w2.converted.connect(got.append)
    assert w2.start()
    _espera(app, w2, got, 1)
    w2.stop()
    assert [r.source.name for r in got] == ["novo.docx"]
    assert (out / "clientes" / "novo.md").is_file() and not (out / "velha" / "antigo.md").exists()


def test_desligar_a_monitoracao_esvazia_a_fila(tmp_path, monkeypatch):
    from PySide6.QtCore import QCoreApplication

    from markinho.watch import FolderWatcher

    QCoreApplication.instance() or QCoreApplication([])
    monkeypatch.setenv("XDG_CONFIG_HOME", str(tmp_path / "cfg"))
    (tmp_path / "e").mkdir()
    w = FolderWatcher(tmp_path / "e", tmp_path / "s")
    assert w.start()
    w._pending["/x/a.docx"] = (1, 1.0)
    w.stop()
    assert not w._pending


@pytest.mark.parametrize("modo", ["recursivo", "plano"])
def test_start_varre_a_pasta_uma_vez(tmp_path, monkeypatch, modo):
    from PySide6.QtCore import QCoreApplication

    from markinho import watch
    from markinho.watch import FolderWatcher

    QCoreApplication.instance() or QCoreApplication([])
    monkeypatch.setenv("XDG_CONFIG_HOME", str(tmp_path / "cfg"))
    inbox = tmp_path / "e"
    inbox.mkdir()
    for i in range(5):
        shutil.copy(EX / "relatorio.docx", inbox / f"{i}.docx")
    w = FolderWatcher(inbox, tmp_path / "s", recursive=(modo == "recursivo"))
    assert w.start()
    w.stop()
    w2 = FolderWatcher(inbox, tmp_path / "s", recursive=(modo == "recursivo"))
    chamadas = []
    orig = watch.candidates
    monkeypatch.setattr(watch, "candidates", lambda *a, **k: chamadas.append(1) or orig(*a, **k))
    for i in range(5, 9):
        shutil.copy(EX / "relatorio.docx", inbox / f"{i}.docx")
    assert w2.start()
    w2.stop()
    assert len(chamadas) == 1                                   # antes: uma varredura por arquivo pendente
