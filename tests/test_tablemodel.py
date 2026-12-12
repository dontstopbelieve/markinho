"""Estrutura de tabela pelo modelo SLANet-plus: marcas → grade, texto do PDF nas células, quando desistir."""
import hashlib
from pathlib import Path

import pytest

from markinho import tablemodel as tm

TOKENS = ["<thead>", "<tr>", "<td", ' colspan="2"', ">", "</td>", "<td></td>", "</tr>", "</thead>",
          "<tbody>", "<tr>", "<td", ' rowspan="2"', ">", "</td>", "<td></td>", "<td></td>", "</tr>",
          "<tr>", "<td></td>", "<td></td>", "</tr>", "</tbody>"]
BOXES = [(0, 0, 200, 20), (200, 0, 300, 20), (0, 20, 100, 60), (100, 20, 200, 40), (200, 20, 300, 40),
         (100, 40, 200, 60), (200, 40, 300, 60)]


def _w(text, x0, top, x1=None, bottom=None):
    return {"text": text, "x0": x0, "top": top, "x1": x1 if x1 is not None else x0 + 10,
            "bottom": bottom if bottom is not None else top + 8}


def test_marcas_viram_grade_com_mesclagens():
    st = tm._grid(TOKENS, BOXES)
    assert (st.n_rows, st.n_cols, st.header_rows) == (3, 3, 1)
    assert [(c.row, c.col, c.rowspan, c.colspan) for c in st.cells] == [
        (0, 0, 1, 2), (0, 2, 1, 1), (1, 0, 2, 1), (1, 1, 1, 1), (1, 2, 1, 1), (2, 1, 1, 1), (2, 2, 1, 1)]
    assert tm._grid([], []).n_rows == 0


def test_palavras_na_celula_certa_e_markdown():
    st = tm._grid(TOKENS, BOXES)
    words = [_w("Região", 10, 5), _w("Total", 210, 5), _w("Norte", 10, 30), _w("10", 110, 25),
             _w("20", 210, 25), _w("30", 110, 45), _w("40", 210, 45), _w("fora", 400, 45),
             _w("A", 120, 22), _w("B", 120, 31)]
    rows = tm.to_rows(tm.fill(st, words))
    assert rows[0] == [("Região", 2, 1), ("Total", 1, 1)]
    assert rows[1] == [("Norte", 1, 2), ("10 A B", 1, 1), ("20", 1, 1)]     # mesma linha: da esquerda p/ direita
    assert rows[2] == [("30", 1, 1), ("40 fora", 1, 1)]                       # fora de tudo: a célula mais perto
    md = tm.to_markdown(rows)
    assert "Região" in md and "Norte" in md
    assert tm.fill(tm.Structure(), words).cells == []


def test_desiste_quando_nao_confia(monkeypatch):
    st_ok = lambda: tm._grid(TOKENS, BOXES)  # noqa: E731
    monkeypatch.setattr(tm, "predict", lambda img: st_ok())
    assert tm.read_table(None, []) is None                                     # sem palavras
    dentro = [_w(str(k), b[0] + 5, b[1] + 5) for k, b in enumerate(BOXES)]
    assert tm.read_table(None, dentro)[0][0][0] == "0"
    fora = dentro + [_w("x", 900, 900)] * 3
    assert tm.read_table(None, fora) is None                                   # palavras fora das células
    assert tm.read_table(None, dentro[:2]) is None                             # quase tudo vazio
    monkeypatch.setattr(tm, "predict", lambda img: tm._grid(["<tr>", "<td></td>", "</tr>"], BOXES[:1]))
    assert tm.read_table(None, dentro) is None                                 # uma linha só


def test_pasta_e_vocabulario_do_modelo(tmp_path, monkeypatch):
    d = tmp_path / "slanet"
    d.mkdir()
    (d / "encoder.onnx").write_bytes(b"x")
    (d / "decoder.npz").write_bytes(b"x")
    (d / "inference.yml").write_text("PostProcess:\n  character_dict: ['<thead>', '<td>', '<tr>']\n",
                                     encoding="utf-8")
    monkeypatch.setenv("MARKINHO_SLANET", str(d))
    assert tm.model_dir() == d
    assert tm._vocab(d) == ["sos", "<thead>", "<tr>", "<td></td>", "eos"]
    monkeypatch.setenv("MARKINHO_SLANET", str(tmp_path / "nada"))
    monkeypatch.setattr("markinho.models.models_dir", lambda: tmp_path / "vazio")
    monkeypatch.setattr("markinho.ocr._bundle_dirs", lambda: [tmp_path / "vazio"])
    assert tm.model_dir() is None and tm.available() is False


def test_download_confere_cada_arquivo(tmp_path, monkeypatch):
    def fake(url, dest):
        Path(dest).write_bytes(url.rsplit("/", 1)[1].encode())

    monkeypatch.setattr("urllib.request.urlretrieve", fake)
    monkeypatch.setattr(tm, "split", lambda target: None)
    from conftest import baixar_modelos

    bm = baixar_modelos()
    monkeypatch.setattr(tm, "MODEL_FILES", {"inference.onnx": hashlib.sha256(b"inference.onnx").hexdigest()})
    assert (bm.slanet(tmp_path / "m") / "inference.onnx").read_bytes() == b"inference.onnx"
    bm.slanet(tmp_path / "m")                                                  # já está: não baixa de novo
    monkeypatch.setattr(tm, "MODEL_FILES", {"inference.yml": "0" * 64})
    with pytest.raises(RuntimeError):
        bm.slanet(tmp_path / "m")
    assert not (tmp_path / "m" / "inference.yml").exists()
    assert not (tmp_path / "m" / "inference.yml.part").exists()


def _tabela_pdf(target):
    from reportlab.lib.pagesizes import A4
    from reportlab.platypus import SimpleDocTemplate, Table

    data = [["Região", "Receita", "Meta"], ["Norte", "100", "90"], ["Nordeste", "250", "200"],
            ["Sul", "300", "280"]]
    SimpleDocTemplate(str(target), pagesize=A4).build(
        [Table(data, style=[("GRID", (0, 0), (-1, -1), 0.5, "black")])])
    return target


def test_recorta_so_a_tabela(tmp_path):
    pytest.importorskip("reportlab")
    from markinho.pdfreader import open_pdf

    with open_pdf(_tabela_pdf(tmp_path / "t.pdf")) as pdf:
        page = pdf.pages[0]
        box = page.find_tables()[0].bbox
        img, ws = tm.crop_job(page, box, page.extract_words())
    assert img.width < page.width * tm.SCALE and img.height < page.height * tm.SCALE / 2
    assert {w["text"] for w in ws} >= {"Região", "Nordeste", "280"}
    assert all(0 <= w["x0"] <= img.width and 0 <= w["top"] <= img.height for w in ws)


def test_pdf_usa_a_tabela_do_modelo(tmp_path, monkeypatch):
    pytest.importorskip("reportlab")
    from markinho.core import convert

    monkeypatch.setattr(tm, "available", lambda: True)
    monkeypatch.setattr(tm, "read_table", lambda img, ws, *a: [[("Modelo", 2, 1)], [("a", 1, 1), ("b", 1, 1)]])
    md = convert(_tabela_pdf(tmp_path / "t.pdf"), "native", {"tables_html": False}).markdown
    assert "Modelo" in md
    md = convert(tmp_path / "t.pdf", "native", {"pdf_table_model": False}).markdown
    assert "Modelo" not in md and "Nordeste" in md

    def falha(img, ws, *a):
        raise RuntimeError("modelo quebrou")

    monkeypatch.setattr(tm, "read_table", falha)
    assert "Nordeste" in convert(tmp_path / "t.pdf", "native").markdown       # fica a tabela do leitor próprio


@pytest.mark.skipif(not tm.available(), reason="modelo SLANet-plus não instalado")
def test_modelo_de_verdade(tmp_path):
    pytest.importorskip("reportlab")
    from markinho.pdfreader import open_pdf

    with open_pdf(_tabela_pdf(tmp_path / "t.pdf")) as pdf:
        page = pdf.pages[0]
        img, ws = tm.crop_job(page, page.find_tables()[0].bbox, page.extract_words())
    rows = tm.read_table(img, ws)
    assert rows and len(rows) == 4 and [c[0] for c in rows[2]] == ["Nordeste", "250", "200"]


def test_desiste_se_parte_linha_de_texto_ou_inventa_linhas(monkeypatch):
    monkeypatch.setattr(tm, "predict", lambda img: tm._grid(TOKENS, BOXES))
    dentro = [_w(str(k), b[0] + 5, b[1] + 5) for k, b in enumerate(BOXES)]
    assert tm.read_table(None, dentro, native_rows=3) is not None
    assert tm.read_table(None, dentro, native_rows=1) is None                  # 3 linhas onde o leitor achou 1
    # duas palavras com o mesmo topo, uma na linha 0 e outra na linha 1 da tabela: texto partido
    partido = dentro + [_w("cima", 210, 12, bottom=20), _w("baixo", 110, 12, bottom=40)]
    assert tm.read_table(None, partido) is None


def test_decodificador_proprio_para_no_fim():
    """O laço de leitura (atenção + GRU) em NumPy: para na marca de fim e devolve chances e posições."""
    import numpy as np

    rng = np.random.default_rng(0)
    shapes = {"linear_0_w_0": (4, 6), "linear_1_w_0": (5, 6), "linear_1_b_0": (6,), "linear_2_w_0": (6, 1),
              "Transpose_3": (4 + 3, 15), "gru_cell_0_b_0": (15,), "Transpose_5": (5, 15), "gru_cell_0_b_1": (15,),
              "linear_3_w_0": (5, 5), "linear_3_b_0": (5,), "linear_4_w_0": (5, 3), "linear_4_b_0": (3,),
              "linear_5_w_0": (5, 5), "linear_5_b_0": (5,), "linear_6_w_0": (5, 8), "linear_6_b_0": (8,)}
    w = {k: rng.standard_normal(v).astype("float32") for k, v in shapes.items()}
    w["linear_4_b_0"] = np.array([0, 0, 50], "float32")          # a marca 2 (fim) sempre vence
    logits, locs = tm._decode(rng.standard_normal((1, 7, 4)).astype("float32"), w, eos=2)
    assert logits.shape == (1, 3) and locs.shape == (1, 8) and 0 <= locs.min() and locs.max() <= 1
    w["linear_4_b_0"] = np.array([50, 0, 0], "float32")          # nunca chega ao fim: para no limite
    assert len(tm._decode(rng.standard_normal((1, 7, 4)).astype("float32"), w, eos=2)[0]) == tm.MAX_STEPS


def test_grade_simples_das_mesclagens():
    assert tm.flat_rows([[("a", 2, 1)], [("b", 1, 1), ("c", 1, 1), ("d", 1, 1)]]) == [
        ["a", "", ""], ["b", "c", "d"]]


def test_desiste_se_juntar_colunas(monkeypatch):
    monkeypatch.setattr(tm, "predict", lambda img: tm._grid(TOKENS, BOXES))
    dentro = [_w(str(k), b[0] + 5, b[1] + 5) for k, b in enumerate(BOXES)]
    assert tm.read_table(None, dentro, native_cols=4) is None                 # o leitor próprio achou mais colunas
    # duas palavras na mesma linha, dentro da célula larga (0..200), com um vão de 150 px: colunas grudadas
    grudadas = dentro[1:] + [_w("Receita", 5, 5), _w("Meta", 170, 5)]
    assert tm.read_table(None, grudadas) is None
