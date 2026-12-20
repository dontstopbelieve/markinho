# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 dontstopbelieve — Markinho
"""Descobre a codificação de arquivos de texto (UTF-8/16/32, páginas de código do Windows, japonês, chinês, coreano).

Só usa a biblioteca padrão. Ideia vinda do menu “Codificação” do Notepad++ (nenhum código copiado).
`decode(data)` devolve (texto, nome, seguro): `seguro=False` quer dizer palpite (aviso ao usuário).
"""
from __future__ import annotations

import codecs
import unicodedata

# (codec do Python, nome mostrado, letras esperadas da escrita)
_CANDIDATES: tuple[tuple[str, str, str], ...] = (
    ("cp1251", "Windows-1251 (cirílico)", "CYRILLIC"),
    ("koi8_r", "KOI8-R (cirílico)", "CYRILLIC"),
    ("cp1253", "Windows-1253 (grego)", "GREEK"),
    ("cp1255", "Windows-1255 (hebraico)", "HEBREW"),
    ("cp1256", "Windows-1256 (árabe)", "ARABIC"),
    ("cp874", "Windows-874 (tailandês)", "THAI"),
    ("shift_jis", "Shift-JIS (japonês)", "CJK|HIRAGANA|KATAKANA"),
    ("euc_jp", "EUC-JP (japonês)", "CJK|HIRAGANA|KATAKANA"),
    ("gb18030", "GB18030 (chinês)", "CJK"),
    ("big5", "Big5 (chinês tradicional)", "CJK"),
    ("euc_kr", "EUC-KR (coreano)", "HANGUL|CJK"),
)
_BOMS = ((codecs.BOM_UTF32_LE, "utf-32", "UTF-32"), (codecs.BOM_UTF32_BE, "utf-32", "UTF-32"),
         (codecs.BOM_UTF8, "utf-8-sig", "UTF-8 com marca"), (codecs.BOM_UTF16_LE, "utf-16", "UTF-16"),
         (codecs.BOM_UTF16_BE, "utf-16", "UTF-16"))


def _share(text: str, scripts: str) -> float:
    """Fração das letras que pertencem à escrita esperada."""
    want = tuple(scripts.split("|"))
    letters = hit = 0
    for ch in text[:20000]:
        if ch.isalpha():
            letters += 1
            if unicodedata.name(ch, "").startswith(want):
                hit += 1
    return hit / letters if letters else 0.0


def _nul_layout(data: bytes) -> str | None:
    """UTF-16/32 sem marca: letras latinas deixam bytes zero em posições fixas."""
    head = data[:4000]
    if len(head) < 8 or head.count(0) < len(head) * 0.2:
        return None
    if head[0::4].count(0) + head[1::4].count(0) + head[2::4].count(0) > len(head) * 0.6:
        return "utf-32-be" if head[0:3] == b"\0\0\0" else "utf-32-le"
    if head[0::2].count(0) > len(head) * 0.3 > head[1::2].count(0):
        return "utf-16-be"
    if head[1::2].count(0) > len(head) * 0.3 > head[0::2].count(0):
        return "utf-16-le"
    return None


def decode(data: bytes) -> tuple[str, str, bool]:
    for bom, codec, name in _BOMS:
        if data.startswith(bom):
            try:
                return data.decode(codec), name, True
            except UnicodeDecodeError:
                break
    guess = _nul_layout(data)
    if guess:
        try:
            return data.decode(guess), guess.upper().replace("-LE", "").replace("-BE", "") + " (sem marca)", True
        except UnicodeDecodeError:
            pass
    try:
        text = data.decode("utf-8")
        return text, "ASCII" if data.isascii() else "UTF-8", True
    except UnicodeDecodeError:
        pass
    try:
        west = data.decode("cp1252")
    except UnicodeDecodeError:
        west = None
    if west is not None:
        letters = [c for c in west[:20000] if c.isalpha()]
        accented = sum(1 for c in letters if ord(c) > 127)
        if not letters or accented / len(letters) < 0.2:
            return west, "Windows-1252 (Europa Ocidental)", True
    best: tuple[float, str, str] | None = None
    for codec, name, scripts in _CANDIDATES:
        try:
            txt = data.decode(codec)
        except UnicodeDecodeError:
            continue
        score = _share(txt, scripts)
        if best is None or score > best[0]:
            best = (score, codec, name)
    if best and best[0] >= 0.8:
        return data.decode(best[1]), best[2], False
    if west is not None:
        return west, "Windows-1252 (Europa Ocidental)", False
    return data.decode("latin-1"), "ISO-8859-1", False


def line_ending(data: bytes) -> str | None:
    """Fim de linha do arquivo: "CRLF" (Windows), "CR" (Mac antigo), "misto"; None se for só LF (ou sem quebras)."""
    crlf = data.count(b"\r\n")
    cr = data.count(b"\r") - crlf
    lf = data.count(b"\n") - crlf
    kinds = [n for n, c in (("CRLF", crlf), ("CR", cr), ("LF", lf)) if c]
    if len(kinds) > 1:
        return "misto"
    return kinds[0] if kinds and kinds[0] != "LF" else None
