# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 dontstopbelieve — Markinho
"""Nomes de pessoas sem pista (“Ontem Maria Souza compareceu…”), para a anonimização. Pacote extra “Nomes”.

Modelo: ``inples-tech/anonimato-ner-ptbr`` (Apache-2.0; BERTimbau, MIT, ajustado com o LeNER-Br, MIT, e textos
sintéticos). Ele vem para o ONNX Runtime, que o Markinho não usa (manda dados para fora ao ser carregado). Na montagem
do pacote, os pesos são tirados do ONNX (int8 + escala por coluna, ``pesos.npz``) e aqui o BERT roda **só com NumPy**,
com o separador de palavras escrito em Python — nada novo no programa, nada que acesse a rede. Os rótulos saem iguais
aos do original em 99,6% dos pedaços de palavra (o resto vem da conta aproximada que o ONNX Runtime faz).

Só a pessoa decide usar: a opção fica na anonimização, e o aviso de conferir o resultado continua valendo.
"""
from __future__ import annotations

import json
import threading
import unicodedata
from pathlib import Path

MODEL_DIRNAME = "nomes/anonimato-ner-ptbr"
MODEL_REPO = "inples-tech/anonimato-ner-ptbr"
MODEL_REVISION = "e55b0a26470a8525387ad9172e1dab24c390e80b"
MODEL_URL = f"https://huggingface.co/{MODEL_REPO}/resolve/{MODEL_REVISION}/"
MODEL_FILES = {   # arquivo → SHA-256 (versão fixa; diferente = recusado)
    "model.onnx": "c5d83274c636d3f589457d8af6c4966cfb583e82589cf90843a4281bfb4bb4fd",
    "tokenizer.json": "bcc8fe4209dffce14189a4319759f834e84c7df0a0bee8bfc6b576d4e2c6d387",
    "LICENSE": None,
}
PACK_FILES = ("pesos.npz", "vocab.json", "LICENSE", "AVISO.txt")
MAX_PIECES = 510                         # o BERT lê até 512 pedaços (com [CLS] e [SEP])
B_PESSOA, I_PESSOA = 1, 2


def model_dir() -> Path:
    from .packs import models_root

    return models_root() / MODEL_DIRNAME


def available() -> bool:
    d = model_dir()
    return all((d / f).is_file() for f in ("pesos.npz", "vocab.json"))


# --------------------------------------------------------------------------- separador de palavras (WordPiece)
class WordPiece:
    """Separador do BERT (normalização sem minúsculas, quebra em espaços e pontuação, WordPiece com “##”), com a
    posição de cada pedaço no texto. Igual ao ``tokenizers`` do original em todas as frases de teste."""

    def __init__(self, vocab: dict[str, int], unk: str = "[UNK]", max_chars: int = 100):
        self.vocab, self.max_chars = vocab, max_chars
        self.unk, self.cls, self.sep = vocab[unk], vocab["[CLS]"], vocab["[SEP]"]

    @staticmethod
    def words(text: str) -> list[tuple[int, int]]:
        out: list[tuple[int, int]] = []
        start = None
        for i, ch in enumerate(text):
            cat = unicodedata.category(ch)
            o = ord(ch)
            if ch in "\t\n\r " or cat == "Zs" or cat in ("Cc", "Cf") or o in (0, 0xFFFD):
                if start is not None:
                    out.append((start, i))
                start = None
            elif cat.startswith("P") or 33 <= o <= 47 or 58 <= o <= 64 or 91 <= o <= 96 or 123 <= o <= 126:
                if start is not None:
                    out.append((start, i))
                out.append((i, i + 1))
                start = None
            elif start is None:
                start = i
        if start is not None:
            out.append((start, len(text)))
        return out

    def pieces(self, text: str) -> tuple[list[int], list[tuple[int, int]], list[int]]:
        """Pedaços (sem [CLS]/[SEP]), a posição de cada um no texto e a palavra a que pertence."""
        ids: list[int] = []
        offs: list[tuple[int, int]] = []
        word_of: list[int] = []
        for w, (a, b) in enumerate(self.words(text)):
            word = text[a:b]
            found: list[tuple[int, int, int]] = []
            s = 0
            while len(word) <= self.max_chars and s < len(word):
                e = len(word)
                while e > s and (("##" if s else "") + word[s:e]) not in self.vocab:
                    e -= 1
                if e == s:
                    found = []
                    break
                found.append((self.vocab[("##" if s else "") + word[s:e]], a + s, a + e))
                s = e
            if not found:
                found = [(self.unk, a, b)]
            ids.extend(p[0] for p in found)
            offs.extend((p[1], p[2]) for p in found)
            word_of.extend([w] * len(found))
        return ids, offs, word_of


# --------------------------------------------------------------------------- BERT em NumPy
def _erf(x):
    import numpy as np

    s, a = np.sign(x), np.abs(x)
    t = 1 / (1 + 0.3275911 * a)        # Abramowitz-Stegun 7.1.26 (erro < 1,5e-7)
    y = 1 - (((((1.061405429 * t - 1.453152027) * t) + 1.421413741) * t - 0.284496736) * t + 0.254829592) * t \
        * np.exp(-a * a)
    return s * y


class BertNP:
    """BERT de classificação por pedaço. Os pesos ficam em int8 na memória (~90 MB) e cada camada é convertida na
    hora da conta (assim não ocupa 440 MB)."""

    def __init__(self, path: Path, layers: int = 12, heads: int = 12):
        import numpy as np

        with np.load(path) as z:
            self.p = {k: z[k] for k in z.files}
        self.layers, self.heads = layers, heads
        self.emb = {}
        for name in ("word", "position", "token_type"):
            b = f"bert.embeddings.{name}_embeddings.weight"
            self.emb[name] = (self.p[b + ".q"], np.float32(self.p[b + ".z"]), np.float32(self.p[b + ".s"]))

    def _rows(self, name: str, idx):
        import numpy as np

        q, z, s = self.emb[name]
        return (q[idx].astype(np.float32) - z) * s

    def _ln(self, x, b: str):
        m = x.mean(-1, keepdims=True)
        v = ((x - m) ** 2).mean(-1, keepdims=True)
        return (x - m) / (v + 1e-12) ** 0.5 * self.p[b + ".weight"] + self.p[b + ".bias"]

    def _dense(self, x, b: str):
        import numpy as np

        w = (self.p[b + ".wq"].astype(np.float32) - self.p[b + ".wz"].astype(np.float32)) * self.p[b + ".ws"]
        return x @ w + self.p[b + ".bias"]

    def labels(self, ids: list[int]):
        import numpy as np

        n = len(ids)
        x = self._rows("word", np.asarray(ids)) + self._rows("position", np.arange(n)) + self._rows("token_type", 0)
        x = self._ln(x, "bert.embeddings.LayerNorm")
        h = self.heads
        d = x.shape[1] // h
        for i in range(self.layers):
            L = f"bert.encoder.layer.{i}."
            q, k, v = (self._dense(x, L + f"attention.self.{p}").reshape(n, h, d).transpose(1, 0, 2)
                       for p in ("query", "key", "value"))
            a = q @ k.transpose(0, 2, 1) / d ** 0.5
            a = np.exp(a - a.max(-1, keepdims=True))
            a /= a.sum(-1, keepdims=True)
            ctx = (a @ v).transpose(1, 0, 2).reshape(n, h * d)
            x = self._ln(x + self._dense(ctx, L + "attention.output.dense"), L + "attention.output.LayerNorm")
            inter = self._dense(x, L + "intermediate.dense")
            inter = 0.5 * inter * (1 + _erf(inter / 2 ** 0.5))
            x = self._ln(x + self._dense(inter, L + "output.dense"), L + "output.LayerNorm")
        return self._dense(x, "classifier").argmax(-1)


# --------------------------------------------------------------------------- busca de nomes
class Finder:
    def __init__(self, folder: Path):
        vocab = json.loads((folder / "vocab.json").read_text(encoding="utf-8"))
        self.tok = WordPiece(vocab)
        self.bert = BertNP(folder / "pesos.npz")

    def find(self, text: str, check_cancel=None) -> list[tuple[int, int]]:
        """Trechos (início, fim) do texto que o modelo marcou como pessoa. Lê em partes de até 510 pedaços, com
        sobra entre uma parte e outra (o nome não fica partido)."""
        return self._find_one(text, check_cancel)

    def _find_one(self, text: str, check_cancel) -> list[tuple[int, int]]:
        ids, offs, word_of = self.tok.pieces(text)
        labels = [0] * len(ids)
        start = 0
        while start < len(ids):                      # partes de 510 pedaços, 64 em comum com a anterior
            if check_cancel is not None:
                check_cancel()
            got = self.bert.labels([self.tok.cls] + ids[start:start + MAX_PIECES] + [self.tok.sep])[1:-1]
            first = 0 if start == 0 else 32          # no trecho em comum, cada parte fica com a metade em que vê mais
            for j in range(first, len(got)):
                labels[start + j] = int(got[j])
            if start + MAX_PIECES >= len(ids):
                break
            start += MAX_PIECES - 64
        words: list[list[int]] = []                 # por palavra: [início, fim, rótulo do 1º pedaço]
        for k, (a, b) in enumerate(offs):
            if k and word_of[k] == word_of[k - 1]:
                words[-1][1] = b
            else:
                words.append([a, b, labels[k]])
        out: list[list[int]] = []
        inside = False
        for a, b, lab in words:
            if lab == I_PESSOA and inside and not text[out[-1][1]:a].strip():
                out[-1][1] = b                       # continua o mesmo nome
            elif lab in (B_PESSOA, I_PESSOA):
                out.append([a, b])
            inside = lab in (B_PESSOA, I_PESSOA)
        return [(a, b) for a, b in out]


_FINDER: list[Finder] = []
_LOCK = threading.Lock()


def finder() -> Finder | None:
    """O modelo carregado (uma vez por execução), ou None se o pacote “Nomes” não está instalado."""
    if not available():
        return None
    with _LOCK:
        if not _FINDER:
            _FINDER.append(Finder(model_dir()))
        return _FINDER[0]


# --------------------------------------------------------------------------- montagem do pacote (só no build)
def download(target: Path) -> Path:
    """Baixa o modelo na versão fixa e confere cada arquivo (só na montagem do pacote, nunca no programa)."""
    import hashlib
    import os
    import urllib.request

    target.mkdir(parents=True, exist_ok=True)
    for name, sha in MODEL_FILES.items():
        dest = target / name
        if dest.is_file() and (sha is None or hashlib.sha256(dest.read_bytes()).hexdigest() == sha):
            continue
        part = target / (name + ".part")
        urllib.request.urlretrieve(MODEL_URL + name, part)
        if sha is not None and hashlib.sha256(part.read_bytes()).hexdigest() != sha:
            part.unlink()
            raise RuntimeError(f"{MODEL_REPO}: {name} não confere (SHA-256)")
        os.replace(part, dest)
    return target


def convert(src: Path, out: Path) -> Path:
    """Tira os pesos do ONNX (int8 + escala por coluna) para ``pesos.npz`` e o vocabulário para ``vocab.json``.
    Usa o pacote ``onnx`` (Apache-2.0), que só a montagem precisa."""
    import numpy as np
    import onnx
    from onnx import numpy_helper

    g = onnx.load(str(src / "model.onnx")).graph
    init = {i.name: numpy_helper.to_array(i) for i in g.initializer}
    users: dict[str, list] = {}
    for n in g.node:
        for i in n.input:
            users.setdefault(i, []).append(n)

    def bias_after(name: str, depth: int = 5) -> str | None:
        for u in users.get(name, []):
            if u.op_type == "Add":
                b = [i for i in u.input if i in init and i.endswith(".bias")]
                if b:
                    return b[0]
            if depth and (r := bias_after(u.output[0], depth - 1)):
                return r
        return None

    w: dict[str, np.ndarray] = {}
    for n in g.node:
        if n.op_type == "MatMulInteger":
            base = n.input[1][: -len("_quantized")]
            bias = bias_after(n.output[0])
            if not bias:
                raise RuntimeError(f"peso sem viés: {base}")
            key = bias[: -len(".bias")]
            w[key + ".wq"] = init[base + "_quantized"].astype(np.int8)
            w[key + ".wz"] = init[base + "_zero_point"].astype(np.int8)
            w[key + ".ws"] = init[base + "_scale"].astype(np.float32)
    for k, v in init.items():
        if k.endswith((".weight", ".bias")) and "LayerNorm" in k or k.endswith(".bias"):
            w[k] = v.astype(np.float32)
        elif k.endswith("_quantized") and "embeddings" in k:
            b = k[: -len("_quantized")]
            w[b + ".q"] = v                       # uint8 com zero point uint8
            w[b + ".z"] = init[b + "_zero_point"]
            w[b + ".s"] = init[b + "_scale"].astype(np.float32)
    if "classifier.wq" not in w:
        raise RuntimeError("classificador não encontrado")
    out.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(out / "pesos.npz", **w)
    vocab = json.loads((src / "tokenizer.json").read_text(encoding="utf-8"))["model"]["vocab"]
    (out / "vocab.json").write_text(json.dumps(vocab, ensure_ascii=False), encoding="utf-8")
    (out / "LICENSE").write_bytes((src / "LICENSE").read_bytes())
    (out / "AVISO.txt").write_text(
        f"Modelo {MODEL_REPO} (revisão {MODEL_REVISION}), licença Apache-2.0 (arquivo LICENSE).\n"
        "Base: BERTimbau (neuralmind/bert-base-portuguese-cased, MIT; Souza, Nogueira e Lotufo, 2020).\n"
        "Dados de ajuste: LeNER-Br (MIT; Luz de Araujo et al., 2018) e textos sintéticos do projeto Anonimato.\n"
        "Modificação feita pelo Markinho: os pesos foram copiados do arquivo ONNX para o formato NumPy (.npz),\n"
        "sem novo treino, para rodar sem o ONNX Runtime.\n", encoding="utf-8")
    return out
