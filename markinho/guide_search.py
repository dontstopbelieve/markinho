# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 dontstopbelieve — Markinho
"""Busca no Guia do Markinho: a pessoa escreve a dúvida do jeito que falaria (“como escondo o CPF?”) e recebe os
trechos do guia que respondem, do mais provável para o menos. Sem IA e sem internet: palavras sem acento e sem
plural, palavras de ligação ignoradas, sinônimos do dia a dia (“esconder” → anonimizar, “planilha” → Excel) e um
peso maior para palavras raras no guia e para as que aparecem no título do assunto.
"""
from __future__ import annotations

import math
import re
import unicodedata
from dataclasses import dataclass, field

# palavras que não ajudam a achar nada (perguntas, artigos, preposições…), nos três idiomas
_STOP = set("""
a o os as um uma uns umas de do da dos das no na nos nas em por para pra com sem que e ou se ao aos à às
como onde quando qual quais quero queria posso pode consigo consegue fazer faço faz tem ter ser é está
meu minha meus minhas seu sua isso esse essa este esta isto aqui ali lá eu voce você vc mais muito
markinho programa arquivo arquivos documento documentos
the a an of to in on for with without and or if how where when what which can could do does i my your it this
that is are be want need file files document documents
el la los las un una de del en por para con sin y o si como donde cuando cual cuales quiero puedo puede hacer
mi mis su sus esto ese esa este esta es esta
""".split())

# sinônimos do dia a dia → palavras que o guia usa (já sem acento e no singular)
_SYNONYMS = {
    "escond": ["anonimiz"], "ocult": ["anonimiz"], "tapar": ["anonimiz"], "apagar": ["anonimiz"],
    "sigil": ["anonimiz", "privacidad"], "privad": ["anonimiz", "privacidad"], "lgpd": ["anonimiz"],
    "dado": ["anonimiz"], "pessoal": ["anonimiz"], "nome": ["anonimiz", "nome"], "cpf": ["anonimiz", "cpf"],
    "hide": ["anonymiz"], "conceal": ["anonymiz"], "personal": ["anonymiz"], "esconder": ["anonimiz"],
    "planilh": ["excel", "tabela"], "spreadsheet": ["excel", "table"], "hoja": ["excel", "tabla"],
    "escane": ["ocr", "escane"], "digitaliz": ["ocr", "escane"], "foto": ["ocr", "foto"], "imagem": ["ocr"],
    "scan": ["ocr", "scan"], "photo": ["ocr", "photo"], "escanead": ["ocr", "escane"],
    "chatgpt": ["ia"], "claude": ["ia"], "gemini": ["ia"], "gpt": ["ia"], "ai": ["ai", "ia"],
    "word": ["word", "export"], "docx": ["word", "export"], "pdf": ["pdf"],
    "lento": ["rapido", "qualidad"], "demor": ["rapido", "abrir", "problem"], "slow": ["fast", "quality"],
    "erro": ["problem", "relatorio"], "error": ["problem", "report"], "bug": ["problem", "relatorio"],
    "vario": ["vario", "lote", "todo"], "lote": ["vario", "todo"], "monte": ["vario"], "many": ["many", "all"],
    "direito": ["direito", "botao"], "click": ["right-click", "click"], "clique": ["botao", "direito"],
    "pedaco": ["parte", "dividir"], "dividir": ["dividir", "parte"], "split": ["split", "part"],
    "juntar": ["juntar"], "unir": ["juntar", "unir"], "merge": ["merge"],
    "comparar": ["comparar"], "diferenc": ["comparar"], "mudou": ["comparar"], "changed": ["compare"],
    "token": ["token", "ia"], "atualiz": ["atualizaco", "versao"], "update": ["update", "version"],
    "idioma": ["idioma", "ocr"], "lingua": ["idioma"], "language": ["language"], "espanhol": ["idioma"],
    "formula": ["formula"], "equac": ["formula"], "pasta": ["pasta"], "folder": ["folder"],
    "sugest": ["sugesto", "critica"], "critic": ["critica", "sugesto"], "ideia": ["sugesto", "melhoria"],
    "contato": ["e-mail", "critica"], "email": ["e-mail", "critica"], "reclam": ["critica", "sugesto"],
    "feedback": ["feedback", "suggestion"], "suggest": ["suggestion", "feedback"], "contact": ["e-mail", "feedback"],
    "sugerenc": ["sugerencia", "critica"], "correo": ["correo", "critica"],
    "colar": ["colar"], "print": ["colar", "imagem"], "copiar": ["copiar"], "abnt": ["abnt"],
}


def _fold(text: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFKD", text.lower()) if not unicodedata.combining(c))


def _stem(word: str) -> str:
    """Raiz simples: tira plural e terminações comuns (anonimizar/anonimização/anonimizado → anonimiz)."""
    for suf in ("acoes", "acao", "coes", "cao", "mente", "ando", "endo", "indo", "ados", "adas", "ado", "ada",
                "idos", "idas", "ido", "ida", "ar", "er", "ir", "es", "s"):
        if len(word) > len(suf) + 3 and word.endswith(suf):
            return word[: -len(suf)]
    if len(word) > 6 and word[-1] in "oa":                # “anonimizo”, “escondo” → anonimiz, escond
        return word[:-1]
    return word


def terms(text: str, expand: bool = False) -> list[str]:
    words = re.findall(r"[a-z0-9][a-z0-9+-]*", _fold(text))
    out: list[str] = []
    for w in words:
        if w in _STOP or len(w) < 2:
            continue
        s = _stem(w)
        out.append(s)
        if expand:
            for key, extra in _SYNONYMS.items():
                if s.startswith(key) or w.startswith(key):
                    out.extend(extra)
    return out


@dataclass
class Passage:
    section: str                 # título do assunto
    anchor: str                  # âncora do assunto (para rolar o guia até ele)
    text: str                    # o trecho (parágrafo ou item de lista), sem marcas de Markdown
    words: list[str] = field(default_factory=list)
    title_words: set[str] = field(default_factory=set)


def _plain(md: str) -> str:
    md = re.sub(r"`([^`]*)`", r"\1", md)
    md = re.sub(r"\*\*([^*]+)\*\*", r"\1", md)
    md = re.sub(r"^\s*[-*\d.]+\s+", "", md)
    return re.sub(r"\s+", " ", md).strip()


def build_index(md: str, sections: list[tuple[str, str]]) -> list[Passage]:
    """Corta o guia em trechos (cada parágrafo ou item de lista, com o assunto a que pertence)."""
    anchors = dict(sections)
    out: list[Passage] = []
    title, anchor = "", ""
    block: list[str] = []

    def flush():
        text = _plain(" ".join(block))
        if text and anchor:
            out.append(Passage(title, anchor, text, terms(text), set(terms(title))))
        block.clear()

    for line in md.splitlines():
        h = re.match(r"^## (.+)$", line)
        if h:
            flush()
            title = h.group(1).strip()
            anchor = anchors.get(title, "")
            continue
        if line.startswith("# "):
            continue
        if not line.strip() or re.match(r"^\s*(?:[-*]|\d+\.)\s", line):
            flush()
        if line.strip():
            block.append(line.strip())
    flush()
    return out


def search(index: list[Passage], query: str, limit: int = 6) -> list[tuple[float, Passage]]:
    """Trechos que melhor respondem à pergunta (maior nota primeiro). Lista vazia = nada encontrado."""
    q = terms(query, expand=True)
    if not q or not index:
        return []
    n = len(index)

    def df(t: str) -> int:
        return sum(1 for p in index if any(w.startswith(t) for w in p.words))

    weights = {t: math.log(1 + n / (1 + df(t))) for t in set(q)}
    scored = []
    for p in index:
        score = 0.0
        for t, wgt in weights.items():
            hits = sum(1 for w in p.words if w.startswith(t))
            if hits:
                score += wgt * (1 + math.log(hits))
            if any(w.startswith(t) for w in p.title_words):
                score += wgt * 1.5                 # a palavra está no nome do assunto: muito provável
        if score > 0:
            scored.append((score / (1 + len(p.words) / 80), p))
    scored.sort(key=lambda sp: sp[0], reverse=True)
    best = scored[0][0] if scored else 0
    return [sp for sp in scored[:limit] if sp[0] >= best * 0.25]


def snippet(text: str, query: str, size: int = 140) -> str:
    """Pedaço do trecho em volta da primeira palavra da pergunta encontrada."""
    folded = _fold(text)
    pos = -1
    for t in terms(query, expand=True):
        pos = folded.find(t)
        if pos >= 0:
            break
    start = max(0, pos - size // 3) if pos >= 0 else 0
    piece = text[start:start + size]
    return ("…" if start else "") + piece + ("…" if start + size < len(text) else "")


def first_hit(text: str, query: str) -> str:
    """Palavra do trecho que corresponde à pergunta (para destacar no guia)."""
    for t in terms(query, expand=True):
        m = re.search(r"\b\w*" + re.escape(t) + r"\w*", _fold(text))
        if m:
            return text[m.start():m.end()]
    return ""
