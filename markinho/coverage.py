# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 dontstopbelieve — Markinho
"""Cobertura do texto: quanto das palavras do arquivo original aparece no resultado.

Só vale quando o original **traz o texto dentro** (PDF digital, Word, PowerPoint, textos das planilhas,
.txt/.md). Escaneados e fotos não têm texto para comparar: lá a conferência é a confiança do OCR.

A conta é por palavras (sem ordem): cada palavra do original “gasta” uma igual no resultado. Linhas que o
Markinho tira **de propósito** (número de página, cabeçalho/rodapé repetido, carimbo do PJe/SEI, faixa lateral
do arXiv) ficam fora da conta quando não aparecem no resultado — e são contadas à parte, para o usuário saber.

Limites (mostrados na janela): a nota não vê ordem trocada, tabela desmontada nem texto que estava dentro de
imagens; fórmulas viram LaTeX e a correção de caracteres troca letras, o que pode baixar a nota sem erro real.
É uma ajuda — quem garante o resultado é a conferência do próprio documento.
"""
from __future__ import annotations

import re
import unicodedata
from collections import Counter
from dataclasses import dataclass, field
from pathlib import Path

ALERT_BELOW = 97.0          # abaixo disto vira aviso (⚠) com as páginas dos trechos que faltaram
MIN_WORDS = 30              # documento com menos palavras que isso: não mede (a porcentagem engana)
MAX_PAGES = 2000
MAX_PASSAGES = 50

_WORD = re.compile(r"\w+")
_HYPHEN = re.compile(r"(\w)-[ \t]*\n[ \t]*(\w)")
_DATA_URI = re.compile(r"data:[\w/+.-]+;base64,[A-Za-z0-9+/=]+")
_PAGE_NUM = re.compile(r"^\s*(?:(?:p[áa]g(?:ina)?|page|p)\.?\s*)?[-–—(]?\s*\d{1,4}\s*[-–—)]?"
                       r"(?:\s*(?:de|of|/)\s*\d{1,4})?\s*$", re.I)
_ARXIV = re.compile(r"arXiv:\d{4}\.\d{4,5}", re.I)

# motivos para uma linha ter sido tirada de propósito
PAGE_NUMBER, REPEATED, STAMP, ROTATED = "page_number", "repeated", "stamp", "rotated"
ROTATED_MARK = "\x00girado\x00"     # linha com o texto girado da página (vertical, de lado)


@dataclass
class Coverage:
    percent: float                        # 0–100, palavras do original encontradas no resultado
    words: int                            # palavras do original que entraram na conta
    found: int
    unit: str = "page"                    # "page" | "slide" | "sheet" | "doc"
    missing: list[tuple[int, str]] = field(default_factory=list)   # (página, trecho) que não apareceu
    set_aside: dict[str, int] = field(default_factory=dict)        # motivo → palavras tiradas de propósito
    pages_without_text: list[int] = field(default_factory=list)    # sem texto no arquivo (escaneadas)

    @property
    def alert(self) -> bool:
        return self.percent < ALERT_BELOW

    @property
    def missing_pages(self) -> list[int]:
        return sorted({p for p, _ in self.missing if p})


# --------------------------------------------------------------------------- #
# Texto do original, por página
# --------------------------------------------------------------------------- #
def _xml_texts(data: bytes, para_tag: str, text_tag: str) -> list[str]:
    import xml.etree.ElementTree as ET

    root = ET.fromstring(data)
    out = []
    for p in root.iterfind(f".//{{*}}{para_tag}"):
        t = "".join(x.text or "" for x in p.iterfind(f".//{{*}}{text_tag}"))
        if t.strip():
            out.append(t)
    return out


def _zip_pages(path: Path, kind: str) -> list[str]:
    import zipfile

    from .safety import read_zip_member

    with zipfile.ZipFile(path) as zf:
        names = zf.namelist()
        if kind == "docx":
            return ["\n".join(_xml_texts(read_zip_member(zf, zf.getinfo("word/document.xml")), "p", "t"))]
        if kind == "pptx":
            slides = sorted((n for n in names if re.fullmatch(r"ppt/slides/slide\d+\.xml", n)),
                            key=lambda n: int(re.search(r"(\d+)\.xml$", n).group(1)))
            return ["\n".join(_xml_texts(read_zip_member(zf, zf.getinfo(n)), "p", "t")) for n in slides]
        if kind == "xlsx" and "xl/sharedStrings.xml" in names:     # só os textos (números mudam de formato)
            return ["\n".join(_xml_texts(read_zip_member(zf, zf.getinfo("xl/sharedStrings.xml")), "si", "t"))]
    return []


def _pdf_pages(path: Path) -> list[str]:
    from .core import check_cancel

    pages = []
    from .pdfreader import open_pdf

    with open_pdf(path) as pdf:
        for i, page in enumerate(pdf.pages):
            if i >= MAX_PAGES:
                break
            check_cancel()
            try:
                upright = page.filter(lambda o: o.get("object_type") != "char" or o.get("upright", True))
                text = upright.extract_text(x_tolerance=1.5) or ""
                turned = page.filter(lambda o: o.get("object_type") == "char" and not o.get("upright", True))
                side = " ".join(w["text"] for w in turned.extract_words(x_tolerance=1.5)) if turned.chars else ""
            except Exception:  # noqa: BLE001 — uma página ruim não derruba a conta
                text, side = "", ""
            pages.append(text + (f"\n{ROTATED_MARK}{side}" if side.strip() else ""))
            page.flush_cache()
    return pages


def source_pages(path: str | Path) -> tuple[list[str], str] | None:
    """Texto do original por página (ou slide), e a unidade; None se o formato não traz texto comparável."""
    path = Path(path)
    ext = path.suffix.lower()
    try:
        if ext == ".pdf":
            return _pdf_pages(path), "page"
        if ext in (".docx", ".docm"):
            return _zip_pages(path, "docx"), "doc"
        if ext in (".pptx", ".pptm"):
            return _zip_pages(path, "pptx"), "slide"
        if ext in (".xlsx", ".xlsm"):
            pages = _zip_pages(path, "xlsx")
            return (pages, "sheet") if pages else None
        if ext in (".txt", ".md", ".markdown"):
            return [path.read_text(encoding="utf-8", errors="replace")], "doc"
    except Exception as exc:  # noqa: BLE001
        if type(exc).__name__ == "ConversionError":      # parada pedida pelo usuário
            raise
        return None
    return None


# --------------------------------------------------------------------------- #
# Conta
# --------------------------------------------------------------------------- #
def _norm(text: str) -> str:
    return _HYPHEN.sub(r"\1\2", unicodedata.normalize("NFKC", text))


def _words(text: str) -> list[tuple[str, str]]:
    """(como está no texto, chave para comparar). Letras soltas ficam de fora: pesam pouco e, no PDF, muitas vezes
    são pedaços de texto girado ou de desenhos."""
    return [(m.group(), m.group().casefold()) for m in _WORD.finditer(text.replace(ROTATED_MARK, " "))
            if len(m.group()) > 1]


def _line_key(line: str) -> str:
    return re.sub(r"\d+", "#", " ".join(line.casefold().split()))


def _purpose(lines_by_page: list[list[str]], skip: frozenset = frozenset()) -> dict[tuple[int, int], str]:
    """Linhas que o Markinho tira de propósito: (página, nº da linha) → motivo. Motivos em `skip` contam normal
    (o usuário pediu para manter aquilo no resultado)."""
    from .pdf import _is_stamp

    with_text = sum(1 for ls in lines_by_page if ls)
    seen: Counter[str] = Counter()
    for ls in lines_by_page:
        seen.update({_line_key(x) for x in ls if x.strip()})
    need = max(3, int(with_text * 0.3 + 0.999))
    out = {}
    for p, ls in enumerate(lines_by_page):
        for k, line in enumerate(ls):
            if not line.strip():
                continue
            if line.startswith(ROTATED_MARK):
                out[(p, k)] = ROTATED
            elif _PAGE_NUM.match(line):
                out[(p, k)] = PAGE_NUMBER
            elif _is_stamp(line) or _ARXIV.search(line):
                out[(p, k)] = STAMP
            elif with_text >= 3 and len(line) < 200 and seen[_line_key(line)] >= need:
                out[(p, k)] = REPEATED
    return {pos: why for pos, why in out.items() if why not in skip}


def measure(pages: list[str], result_text: str, unit: str = "page", keep: frozenset = frozenset()) -> Coverage | None:
    """Compara o texto do original (por página) com o resultado. None se houver pouco texto para medir."""
    pages = [_norm(p) for p in pages]
    lines_by_page = [p.splitlines() for p in pages]
    purpose = _purpose(lines_by_page, keep) if unit == "page" else {}
    out_text = _norm(_DATA_URI.sub(" ", result_text))
    out_words = Counter(k for _, k in _words(out_text))
    compact = "".join(k for _, k in _words(out_text))       # sem espaços: acha palavras que o PDF guarda coladas

    def glued(key: str) -> bool:
        return len(key) >= 8 and key in compact

    normal: list[tuple[int, str, str]] = []           # (página, palavra, chave)
    special: list[tuple[str, str]] = []                # (motivo, chave)
    no_text = []
    for p, ls in enumerate(lines_by_page):
        if len("".join(ls).strip()) < 20:
            no_text.append(p + 1)
        for k, line in enumerate(ls):
            why = purpose.get((p, k))
            for w, key in _words(line):
                if why:
                    special.append((why, key))
                else:
                    normal.append((p + 1, w, key))

    found = 0
    missing_runs: list[tuple[int, list[str]]] = []
    run: list[str] = []
    run_page = 0
    for page, w, key in normal:
        if out_words[key] > 0 or glued(key):
            if out_words[key] > 0:
                out_words[key] -= 1
            found += 1
            if run:
                missing_runs.append((run_page, run))
                run = []
        else:
            if not run:
                run_page = page
            run.append(w)
    if run:
        missing_runs.append((run_page, run))

    set_aside: Counter[str] = Counter()
    total = len(normal)
    for why, key in special:                           # tirado de propósito: só conta se apareceu
        if out_words[key] > 0 or glued(key):
            if out_words[key] > 0:
                out_words[key] -= 1
            found += 1
            total += 1
        else:
            set_aside[why] += 1
    if total < MIN_WORDS:
        return None
    passages = [(p, " ".join(ws)) for p, ws in missing_runs if len(ws) >= 3 or len(" ".join(ws)) >= 15]
    no_text = no_text if unit == "page" else []
    return Coverage(round(100.0 * found / total, 1), total, found, unit, passages[:MAX_PASSAGES],
                    dict(set_aside), no_text)


def kept(opts: dict | None) -> frozenset:
    """O que fica no resultado (limpezas do PDF desligadas, o padrão): isso conta como texto normal na nota."""
    opts = opts or {}
    out = set()
    if not opts.get("pdf_strip_headers", False):
        out |= {PAGE_NUMBER, REPEATED}
    if not opts.get("pdf_strip_stamps", False):
        out |= {STAMP, ROTATED}
    return frozenset(out)


def check(path: str | Path, result_text: str, opts: dict | None = None) -> Coverage | None:
    src = source_pages(path)
    if not src or not any(p.strip() for p in src[0]):
        return None
    spec = str((opts or {}).get("pages", "") or "").strip()
    if spec and src[1] == "page":            # só parte das páginas foi convertida: a nota vale só para elas
        from .pdf import parse_pages

        idx = parse_pages(spec, len(src[0]))
        if idx and len(idx) < len(src[0]):
            cov = measure([src[0][i] for i in idx], result_text, src[1], kept(opts))
            if cov is not None:                 # volta a numeração para a do arquivo original
                cov.missing = [(idx[p - 1] + 1 if 0 < p <= len(idx) else p, t) for p, t in cov.missing]
                cov.pages_without_text = [idx[p - 1] + 1 for p in cov.pages_without_text if 0 < p <= len(idx)]
            return cov
    return measure(src[0], result_text, src[1], kept(opts))


# --------------------------------------------------------------------------- #
# Textos para a tela
# --------------------------------------------------------------------------- #
def summary(cov: Coverage) -> str:
    from .i18n import tr

    pct = percent_text(cov.percent)
    if cov.alert:
        from .i18n import plural

        return plural(len(cov.missing),
                      tr("Cobertura do texto: {1}% das palavras do original estão no resultado — 1 trecho não "
                         "apareceu. Confira em Ferramentas › Cobertura do texto."),
                      tr("Cobertura do texto: {1}% das palavras do original estão no resultado — {0} trechos não "
                         "apareceram. Confira em Ferramentas › Cobertura do texto.")).replace("{1}", pct)
    return tr("Cobertura do texto: {0}% das palavras do original estão no resultado.").format(pct)


def percent_text(value: float) -> str:
    """98.7 → “98,7” (português, espanhol) ou “98.7” (inglês)."""
    from .i18n import language

    s = f"{value:.1f}"
    return s.replace(".", ",") if language() in ("pt", "es") else s


def reason_label(why: str) -> str:
    from .i18n import tr

    return {PAGE_NUMBER: tr("números de página"), REPEATED: tr("cabeçalhos e rodapés repetidos"),
            STAMP: tr("carimbos e assinaturas eletrônicas (PJe, SEI…) e faixas laterais"),
            ROTATED: tr("texto girado ou na vertical (faixas laterais, carimbos de lado)")}.get(why, why)


def caveats() -> str:
    """Explicação que acompanha a nota (o que a nota não vê e por que pode variar)."""
    from .i18n import tr

    return tr(
        "<b>Como ler esta nota.</b> Ela compara as palavras que estão dentro do arquivo original com as do "
        "resultado. É uma ajuda, não uma garantia.<br><br>"
        "<b>Por padrão o arquivo sai completo.</b> Se você ligar a limpeza (botão <b>Tirar repetidos e converter "
        "de novo</b> ou, em Configurações › Motor, “remover cabeçalhos/rodapés repetidos” e “remover carimbos de "
        "assinatura eletrônica”), o Markinho tira de propósito números de página, cabeçalhos e rodapés que se "
        "repetem, carimbos e assinaturas eletrônicas do PJe/SEI, códigos de verificação e a faixa lateral de "
        "artigos do arXiv. Aí eles ficam fora da conta e são mostrados à parte: tirar é escolha sua e não "
        "mexe na nota. Para tê-los de volta, use "
        "<b>Manter tudo e converter de novo</b>.<br><br>"
        "<b>O que baixa a nota sem erro real:</b> fórmulas convertidas em LaTeX, a correção de caracteres e "
        "palavras que o original guarda quebradas ou coladas.<br><br>"
        "<b>O que a nota não vê:</b> parágrafos ou colunas fora de ordem, tabelas desmontadas, texto que estava "
        "dentro de imagens, gráficos e páginas escaneadas (para essas, veja o aviso de confiança do OCR).<br><br>"
        "<b>Mantenha sempre a conferência do seu documento</b>, principalmente nos trechos importantes: use "
        "<b>Ver original ao lado</b> e compare antes de usar ou compartilhar o resultado.")
