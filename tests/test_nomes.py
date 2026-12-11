# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 dontstopbelieve — Markinho
"""Pacote “Nomes”: nomes sem pista na anonimização (BERT em NumPy, separador de palavras próprio). O modelo de verdade
(90 MB) não vem para o repositório: aqui as contas são conferidas com pesos pequenos e aleatórios."""
import json

import numpy as np
import pytest

from markinho import nomes


# --------------------------------------------------------------------------- separador de palavras
def test_separador_de_palavras_com_posicoes():
    vocab = {"[UNK]": 0, "[CLS]": 1, "[SEP]": 2, "Maria": 3, "Sou": 4, "##za": 5, ",": 6, "veio": 7, "a": 8}
    wp = nomes.WordPiece(vocab)
    text = "Maria Souza, veio  à"
    ids, offs, word_of = wp.pieces(text)
    assert ids == [3, 4, 5, 6, 7, 0]                     # “à” não está no vocabulário → [UNK]
    assert [text[a:b] for a, b in offs] == ["Maria", "Sou", "za", ",", "veio", "à"]
    assert word_of == [0, 1, 1, 2, 3, 4]                 # “Sou” + “##za” são a mesma palavra
    assert nomes.WordPiece.words("a​b\tc") == [(0, 1), (2, 3), (4, 5)]


# --------------------------------------------------------------------------- BERT em NumPy
def _pesos_pequenos(path, hidden=8, heads=2, layers=1, vocab=12, labels=3, seed=0):
    rng = np.random.default_rng(seed)
    w = {}

    def quant(name, n_in, n_out):
        w[name + ".wq"] = rng.integers(-60, 60, (n_in, n_out)).astype(np.int8)
        w[name + ".wz"] = rng.integers(-3, 3, n_out).astype(np.int8)
        w[name + ".ws"] = rng.uniform(0.005, 0.02, n_out).astype(np.float32)
        w[name + ".bias"] = rng.normal(0, 0.1, n_out).astype(np.float32)

    for nm, rows in (("word", vocab), ("position", 64), ("token_type", 2)):
        b = f"bert.embeddings.{nm}_embeddings.weight"
        w[b + ".q"] = rng.integers(0, 255, (rows, hidden)).astype(np.uint8)
        w[b + ".z"] = np.uint8(128)
        w[b + ".s"] = np.float32(0.01)

    def ln(name):
        w[name + ".weight"] = rng.uniform(0.8, 1.2, hidden).astype(np.float32)
        w[name + ".bias"] = rng.normal(0, 0.05, hidden).astype(np.float32)

    ln("bert.embeddings.LayerNorm")
    for i in range(layers):
        L = f"bert.encoder.layer.{i}."
        for p in ("query", "key", "value"):
            quant(L + f"attention.self.{p}", hidden, hidden)
        quant(L + "attention.output.dense", hidden, hidden)
        ln(L + "attention.output.LayerNorm")
        quant(L + "intermediate.dense", hidden, hidden * 4)
        quant(L + "output.dense", hidden * 4, hidden)
        ln(L + "output.LayerNorm")
    quant("classifier", hidden, labels)
    np.savez(path, **w)
    return w


def _referencia(w, ids, heads=2, layers=1):
    """Conta do BERT escrita de outro jeito (laço por cabeça, erf da biblioteca padrão) para conferir a do módulo."""
    import math

    def deq(b):
        return (w[b + ".wq"].astype(np.float64) - w[b + ".wz"]) * w[b + ".ws"]

    def dense(x, b):
        return x @ deq(b) + w[b + ".bias"]

    def ln(x, b):
        m, v = x.mean(-1, keepdims=True), x.var(-1, keepdims=True)
        return (x - m) / np.sqrt(v + 1e-12) * w[b + ".weight"] + w[b + ".bias"]

    def emb(nm, idx):
        b = f"bert.embeddings.{nm}_embeddings.weight"
        return (w[b + ".q"][idx].astype(np.float64) - 128) * 0.01

    n = len(ids)
    x = ln(emb("word", ids) + emb("position", np.arange(n)) + emb("token_type", 0), "bert.embeddings.LayerNorm")
    d = x.shape[1] // heads
    for i in range(layers):
        L = f"bert.encoder.layer.{i}."
        q, k, v = (dense(x, L + f"attention.self.{p}") for p in ("query", "key", "value"))
        ctx = np.zeros_like(x)
        for h in range(heads):
            s = slice(h * d, (h + 1) * d)
            a = q[:, s] @ k[:, s].T / math.sqrt(d)
            a = np.exp(a - a.max(-1, keepdims=True))
            ctx[:, s] = (a / a.sum(-1, keepdims=True)) @ v[:, s]
        x = ln(x + dense(ctx, L + "attention.output.dense"), L + "attention.output.LayerNorm")
        inter = dense(x, L + "intermediate.dense")
        inter = 0.5 * inter * (1 + np.vectorize(math.erf)(inter / math.sqrt(2)))
        x = ln(x + dense(inter, L + "output.dense"), L + "output.LayerNorm")
    return dense(x, "classifier").argmax(-1)


def test_bert_numpy_confere_com_a_referencia(tmp_path):
    w = _pesos_pequenos(tmp_path / "p.npz")
    bert = nomes.BertNP(tmp_path / "p.npz", layers=1, heads=2)
    for seed in range(5):
        ids = np.random.default_rng(seed).integers(0, 12, 20)
        assert list(bert.labels(list(ids))) == list(_referencia(w, ids))


# --------------------------------------------------------------------------- nomes por palavra e textos longos
class _FakeBert:
    """Rótulo fixo por pedaço: “Mar”/“lene” → 1, “Vas” → 2 (o modelo marca cada pedaço; vale o da palavra)."""

    def __init__(self, vocab_inv, calls):
        self.inv, self.calls = vocab_inv, calls

    def labels(self, ids):
        self.calls.append(len(ids))
        lab = {"Mar": 1, "##lene": 1, "Vas": 2, "##concelos": 2}
        return np.array([lab.get(self.inv[i], 0) for i in ids])


def _finder(calls):
    vocab = {"[UNK]": 0, "[CLS]": 1, "[SEP]": 2, "Mar": 3, "##lene": 4, "Vas": 5, "##concelos": 6, "veio": 7, ".": 8}
    f = nomes.Finder.__new__(nomes.Finder)
    f.tok = nomes.WordPiece(vocab)
    f.bert = _FakeBert({v: k for k, v in vocab.items()}, calls)
    return f


def test_nome_inteiro_pela_primeira_parte_de_cada_palavra():
    calls = []
    text = "Marlene Vasconcelos veio."
    assert [text[a:b] for a, b in _finder(calls).find(text)] == ["Marlene Vasconcelos"]


def test_texto_longo_lido_em_partes_sem_perder_nomes():
    calls = []
    text = " ".join(["veio"] * 700 + ["Marlene Vasconcelos"] + ["veio"] * 300)
    spans = _finder(calls).find(text)
    assert [text[a:b] for a, b in spans] == ["Marlene Vasconcelos"]
    assert len(calls) == 3 and max(calls) == nomes.MAX_PIECES + 2       # partes de até 510 pedaços


# --------------------------------------------------------------------------- na anonimização
class _FakeFinder:
    def __init__(self, names):
        self.names = names

    def find(self, text, check_cancel=None):
        out = []
        for n, nth in self.names:                       # (nome, qual ocorrência o modelo achou)
            pos = -1
            for _ in range(nth):
                pos = text.find(n, pos + 1)
            out.append((pos, pos + len(n)))
        return sorted(out)


def test_anonimizacao_com_o_pacote(monkeypatch):
    from markinho.anonymize import AnonOptions, anonymize

    text = ("Ontem Marlene Vasconcelos compareceu. A parede era rosa e a Rosa chegou depois. "
            "Marlene Vasconcelos assinou. O réu Jurandir Pimentel negou. Vitória é uma cidade.")
    monkeypatch.setattr(nomes, "finder", lambda: _FakeFinder([("Marlene Vasconcelos", 1), ("Rosa", 1)]))
    out, rep = anonymize(text, AnonOptions())
    assert "Marlene" not in out and "Jurandir" not in out
    assert out.count("[PESSOA 1]") == 2                  # o nome completo some no texto todo, com o mesmo número
    assert "era rosa" in out and "a [PESSOA" in out      # a cor fica; a pessoa “Rosa” sai só onde o modelo achou
    assert "Vitória é uma cidade" in out
    assert rep.counts["nomes"] >= 4
    off, _ = anonymize(text, AnonOptions(kinds=["nomes"]))
    assert "Marlene Vasconcelos compareceu" in off       # opção desligada: o modelo não é usado


def test_sem_o_pacote_nada_muda(monkeypatch, tmp_path):
    from markinho import packs
    from markinho.anonymize import AnonOptions, anonymize

    monkeypatch.setattr(packs, "models_root", lambda: tmp_path)
    assert not nomes.available() and nomes.finder() is None
    assert anonymize("Ontem Marlene Vasconcelos veio.", AnonOptions())[0] == "Ontem Marlene Vasconcelos veio."


# --------------------------------------------------------------------------- pacote extra
def test_pacote_nomes_gera_instala_e_tira(monkeypatch, tmp_path):
    from markinho import packs

    pk = packs.PACKS_BY_ID["nomes"]
    assert packs.available(pk) and set(pk.editions) == {"padrao", "completa"} and pk.name
    src = tmp_path / "src" / "nomes" / "anonimato-ner-ptbr"
    src.mkdir(parents=True)
    _pesos_pequenos(src / "pesos.npz")
    (src / "vocab.json").write_text(json.dumps({"[UNK]": 0, "[CLS]": 1, "[SEP]": 2}), encoding="utf-8")
    (src / "LICENSE").write_text("Apache-2.0", encoding="utf-8")
    (src / "AVISO.txt").write_text("aviso", encoding="utf-8")
    z = packs.build_pack(pk, tmp_path / "src", tmp_path / "zip")
    monkeypatch.setattr(packs, "models_root", lambda: tmp_path / "user")
    assert not nomes.available()
    assert packs.install_from_zip(z).id == "nomes" and nomes.available() and packs.installed(pk)
    assert packs.uninstall(pk) and not nomes.available()


def test_conversao_do_onnx_quando_o_pacote_onnx_existe(tmp_path):
    onnx = pytest.importorskip("onnx")
    from onnx import TensorProto, helper, numpy_helper

    rng = np.random.default_rng(1)
    inits = [numpy_helper.from_array(rng.integers(-5, 5, (4, 3)).astype(np.int8), "W_quantized"),
             numpy_helper.from_array(np.zeros(3, np.int8), "W_zero_point"),
             numpy_helper.from_array(np.full(3, 0.1, np.float32), "W_scale"),
             numpy_helper.from_array(np.zeros(3, np.float32), "classifier.bias"),
             numpy_helper.from_array(np.zeros((2, 4), np.uint8), "bert.embeddings.word_embeddings.weight_quantized"),
             numpy_helper.from_array(np.uint8(128), "bert.embeddings.word_embeddings.weight_zero_point"),
             numpy_helper.from_array(np.float32(0.01), "bert.embeddings.word_embeddings.weight_scale")]
    nodes = [helper.make_node("MatMulInteger", ["x_q", "W_quantized", "x_z", "W_zero_point"], ["m"]),
             helper.make_node("Cast", ["m"], ["mc"], to=TensorProto.FLOAT),
             helper.make_node("Add", ["classifier.bias", "mc"], ["out"])]
    g = helper.make_graph(nodes, "t", [helper.make_tensor_value_info("x_q", TensorProto.UINT8, [1, 4])],
                          [helper.make_tensor_value_info("out", TensorProto.FLOAT, [1, 3])], inits)
    onnx.save(helper.make_model(g), tmp_path / "model.onnx")
    (tmp_path / "tokenizer.json").write_text(json.dumps({"model": {"vocab": {"[UNK]": 0}}}), encoding="utf-8")
    (tmp_path / "LICENSE").write_text("Apache-2.0", encoding="utf-8")
    out = nomes.convert(tmp_path, tmp_path / "out")
    z = np.load(out / "pesos.npz")
    assert z["classifier.wq"].shape == (4, 3) and z["bert.embeddings.word_embeddings.weight.q"].dtype == np.uint8
    assert {p.name for p in out.iterdir()} == set(nomes.PACK_FILES)
