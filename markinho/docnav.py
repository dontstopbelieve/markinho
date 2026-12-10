# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 dontstopbelieve — Markinho
"""Navegar num documento convertido sem entregar tudo à IA (economia de tokens).

O assistente pede primeiro o **sumário** (títulos, páginas e quantos tokens cada parte tem), depois lê só a
**seção** que interessa ou **procura** um trecho. O documento é convertido uma vez e guardado na memória
(enquanto o arquivo não mudar), então as chamadas seguintes são instantâneas e a anonimização é a mesma em
todas — “[PESSOA 1]” é sempre a mesma pessoa.
"""
from __future__ import annotations

import re
import threading
import unicodedata
from collections import OrderedDict
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from .aitools import estimate_tokens
from .outline import headings

CACHE_SIZE = 8                  # documentos guardados na memória
PART_TOKENS = 1500              # documento sem títulos: partes deste tamanho
MAX_SECTIONS = 300              # no sumário
_MARK = re.compile(r"^<!--\s*P[áa]gina\s+(\d+)\s*-->$", re.I)


@dataclass
class Section:
    id: str
    level: int
    title: str
    page: int | None
    start: int                  # primeira linha (inclusive)
    end: int                    # última linha (exclusive), sem as subseções
    tokens: int = 0

    def to_dict(self) -> dict[str, Any]:
        d = {"id": self.id, "level": self.level, "title": self.title, "tokens": self.tokens}
        if self.page:
            d["page"] = self.page
        return d


@dataclass
class NavDoc:
    source: str
    lines: list[str]
    line_pages: list[int | None]
    sections: list[Section]
    pages: int | None = None
    coverage: float | None = None
    anonymized: bool = False
    warnings: list[str] = field(default_factory=list)
    alert: dict[str, Any] | None = None            # injection.InjectionReport.to_dict() (possível manipulação)
    waiting: dict[str, Any] | None = None          # alerta sem decisão do usuário: só isto é entregue

    @property
    def tokens(self) -> int:
        return estimate_tokens("\n".join(self.lines))

    def section(self, sid: str) -> Section:
        for s in self.sections:
            if s.id == sid:
                return s
        raise ValueError(f"Unknown section id {sid!r}. Call document_outline to see the ids (s1, s2…).")

    def span(self, sec: Section, subsections: bool = True) -> tuple[int, int]:
        """Linhas da seção; com as subseções, vai até o próximo título de nível igual ou maior."""
        if not subsections:
            return sec.start, sec.end
        k = self.sections.index(sec)
        for nxt in self.sections[k + 1:]:
            if nxt.level <= sec.level:
                return sec.start, nxt.start
        return sec.start, len(self.lines)

    def text(self, start: int, end: int) -> str:
        return "\n".join(self.lines[start:end]).strip()


# --------------------------------------------------------------------------- #
# Montagem
# --------------------------------------------------------------------------- #
def build(markdown: str, source: str = "", pages: int | None = None, coverage: float | None = None,
          anonymized: bool = False, warnings: list[str] | None = None) -> NavDoc:
    """Separa o Markdown em seções (pelos títulos; sem títulos, em partes) e anota a página de cada linha
    pelas marcas <!-- Página N --> (que não aparecem no texto devolvido)."""
    lines: list[str] = []
    line_pages: list[int | None] = []
    page = None
    for raw in markdown.split("\n"):
        m = _MARK.match(raw.strip())
        if m:
            page = int(m.group(1))
            continue
        lines.append(raw)
        line_pages.append(page)
    text = "\n".join(lines)
    heads = headings(text)
    secs: list[Section] = []
    if heads:
        if heads[0][2] > 0 and "\n".join(lines[:heads[0][2]]).strip():
            secs.append(Section("", 1, "(início)", line_pages[0], 0, heads[0][2]))
        for k, (level, title, line) in enumerate(heads):
            end = heads[k + 1][2] if k + 1 < len(heads) else len(lines)
            secs.append(Section("", level, title, line_pages[line], line, end))
    else:
        secs = _parts(lines, line_pages)
    for n, s in enumerate(secs, 1):
        s.id = f"s{n}"
        s.tokens = estimate_tokens("\n".join(lines[s.start:s.end]))
    known = [p for p in line_pages if p]
    return NavDoc(source, lines, line_pages, secs, pages or (max(known) if known else None), coverage,
                  anonymized, list(warnings or []))


def _parts(lines: list[str], line_pages: list[int | None]) -> list[Section]:
    """Documento sem títulos: partes de ~PART_TOKENS, cortando em linha em branco."""
    out: list[Section] = []
    start, size = 0, 0
    for i, line in enumerate(lines):
        size += estimate_tokens(line) + 1
        if size >= PART_TOKENS and not line.strip():
            out.append(Section("", 1, "", line_pages[start], start, i + 1))
            start, size = i + 1, 0
    if start < len(lines) and "\n".join(lines[start:]).strip():
        out.append(Section("", 1, "", line_pages[start], start, len(lines)))
    for n, s in enumerate(out, 1):
        s.title = f"Parte {n}" + (f" (p. {s.page})" if s.page else "")
    return out


# --------------------------------------------------------------------------- #
# O que o assistente recebe
# --------------------------------------------------------------------------- #
def outline(doc: NavDoc, max_sections: int = MAX_SECTIONS) -> dict[str, Any]:
    if doc.waiting is not None:
        return dict(doc.waiting)
    secs = doc.sections
    shown = secs if len(secs) <= max_sections else [s for s in secs if s.level <= 2][:max_sections]
    out: dict[str, Any] = {"source": doc.source, "tokens_total": doc.tokens, "sections_total": len(secs),
                           "sections": [s.to_dict() for s in shown]}
    if doc.pages:
        out["pages"] = doc.pages
    if doc.coverage is not None:
        out["text_coverage_percent"] = doc.coverage
    if len(shown) < len(secs):
        out["note"] = f"Only {len(shown)} of {len(secs)} sections listed (levels 1-2)."
    if doc.alert:
        out = {"injection_alert": doc.alert, **out}
    out["anonymized"] = doc.anonymized
    if doc.warnings:
        out["warnings"] = doc.warnings
    out["how_to_read"] = ("Read only what you need: read_section(id) for one part, search_document(query) to find "
                          "passages. Each section shows its size in tokens.")
    return out


def read(doc: NavDoc, sid: str, subsections: bool = True, max_tokens: int = 8000, part: int = 1) -> dict[str, Any]:
    """Texto de uma seção, em pedaços de até max_tokens (part = 1, 2…)."""
    if doc.waiting is not None:
        return dict(doc.waiting)
    sec = doc.section(sid)
    start, end = doc.span(sec, subsections)
    text = doc.text(start, end)
    pieces = _split(text, max(200, max_tokens))
    part = min(max(1, part), len(pieces))
    out: dict[str, Any] = {"id": sec.id, "title": sec.title, "part": part, "parts": len(pieces),
                           "tokens": estimate_tokens(pieces[part - 1]), "text": pieces[part - 1]}
    pages = sorted({p for p, line in zip(doc.line_pages[start:end], doc.lines[start:end]) if p and line.strip()})
    if pages:
        out["pages"] = f"{pages[0]}-{pages[-1]}" if len(pages) > 1 else str(pages[0])
    if part < len(pieces):
        out["next"] = f"read_section(id={sec.id!r}, part={part + 1})"
    if doc.alert:                                   # vale em toda leitura: a IA pode pular o sumário
        out["injection_alert"] = doc.alert["warning"]
    return out


def _split(text: str, max_tokens: int) -> list[str]:
    if estimate_tokens(text) <= max_tokens:
        return [text]
    out, cur = [], []
    for para in text.split("\n\n"):
        if cur and estimate_tokens("\n\n".join(cur + [para])) > max_tokens:
            out.append("\n\n".join(cur))
            cur = []
        while estimate_tokens(para) > max_tokens:               # parágrafo enorme (tabela longa): corta em linhas
            cut = para[: max_tokens * 4].rfind("\n")
            cut = cut if cut > 0 else max_tokens * 4
            out.append(para[:cut])
            para = para[cut:].lstrip("\n")
        cur.append(para)
    if cur:
        out.append("\n\n".join(cur))
    return [p for p in out if p.strip()] or [text]


def fold(text: str) -> str:
    """Minúsculas e sem acentos (“Petição” acha “peticao”)."""
    norm = unicodedata.normalize("NFKD", text.casefold())
    return "".join(c for c in norm if not unicodedata.combining(c))


def search(doc: NavDoc, query: str, max_results: int = 10, context_chars: int = 300) -> dict[str, Any]:
    """Parágrafos que têm as palavras procuradas (todas; se nenhum tiver todas, os que têm mais)."""
    if doc.waiting is not None:
        return dict(doc.waiting)
    terms = [t for t in fold(query).split() if len(t) > 1][:12]
    if not terms:
        raise ValueError("Empty query.")
    owner = [""] * len(doc.lines)                          # seção dona de cada linha
    for s in doc.sections:
        for i in range(s.start, s.end):
            owner[i] = s.id
    hits = []
    i = 0
    while i < len(doc.lines):                              # parágrafos: linhas até a próxima em branco
        if not doc.lines[i].strip():
            i += 1
            continue
        j = i
        while j < len(doc.lines) and doc.lines[j].strip():
            j += 1
        para = " ".join(x.strip() for x in doc.lines[i:j])
        low = fold(para)
        score = sum(1 for t in terms if t in low)
        if score:
            hits.append((score, i, para, low))
        i = j
    best = max((h[0] for h in hits), default=0)
    if best == len(terms):
        hits = [h for h in hits if h[0] == best]
    hits.sort(key=lambda h: (-h[0], h[1]))
    results = []
    for score, line, para, low in hits[:max(1, max_results)]:
        pos = min((low.find(t) for t in terms if t in low), default=0)
        a = max(0, pos - context_chars // 3)
        snippet = ("…" if a else "") + para[a:a + context_chars].strip() + ("…" if a + context_chars < len(para) else "")
        sec = doc.section(owner[line]) if owner[line] else None
        r: dict[str, Any] = {"section": owner[line], "snippet": snippet, "matched": f"{score}/{len(terms)}"}
        if sec:
            r["section_title"] = sec.title
        if doc.line_pages[line]:
            r["page"] = doc.line_pages[line]
        results.append(r)
    out = {"query": query, "total": len(hits), "results": results,
           "tip": "Open a result with read_section(section)." if results else "No passage found; try other words."}
    if doc.alert:
        out["injection_alert"] = doc.alert["warning"]
    return out


# --------------------------------------------------------------------------- #
# Memória: converte uma vez por arquivo (enquanto ele não mudar)
# --------------------------------------------------------------------------- #
class Cache:
    def __init__(self, size: int = CACHE_SIZE):
        self.size = size
        self._data: OrderedDict[tuple, NavDoc] = OrderedDict()
        self._lock = threading.Lock()

    def get(self, path: Path, key: tuple, make) -> NavDoc:
        st = path.stat()
        full = (str(path), st.st_mtime_ns, st.st_size, *key)
        with self._lock:
            if full in self._data:
                self._data.move_to_end(full)
                return self._data[full]
        doc = make()
        if doc.waiting is not None:              # esperando a decisão: na próxima vez, confere de novo
            return doc
        with self._lock:
            self._data[full] = doc
            while len(self._data) > self.size:
                self._data.popitem(last=False)
        return doc

    def clear(self) -> None:
        with self._lock:
            self._data.clear()


CACHE = Cache()


def from_result(result, source: str) -> NavDoc:
    """NavDoc a partir de um ConversionResult (convertido com pdf_page_markers e images="none")."""
    from .injection import needs_decision, waiting_answer

    if needs_decision(result):                   # nada do texto sai até o usuário decidir
        doc = build("", source, None, None, False, [])
        doc.waiting = waiting_answer(result.injection)
        return doc
    from .decisoes import pending
    from .decisoes import waiting_answer as yellow_answer

    if pending(result):                          # tarja, riscado, comentários…: também esperam a decisão
        doc = build("", source, None, None, False, [])
        doc.waiting = yellow_answer(result)
        return doc
    cov = getattr(result, "coverage", None)
    pages = (result.metadata or {}).get("pages") if getattr(result, "metadata", None) else None
    warn = []
    rep = getattr(result, "anon_report", None)
    if rep is not None and rep.residual:
        warn.append(rep.residual_summary())
    doc = build(result.markdown, source, pages if isinstance(pages, int) else None,
                cov.percent if cov is not None else None, rep is not None, warn)
    inj = getattr(result, "injection", None)
    doc.alert = inj.to_dict() if inj is not None and inj.alert else None
    return doc
