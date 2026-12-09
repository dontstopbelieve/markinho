# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 dontstopbelieve — Markinho
"""Modo híbrido do PDF: o motor nativo converte tudo e pede ajuda a outro motor só nas páginas que a conferência
aponta como difíceis. O ajudante é o **Docling** quando ele está no computador (edição COMPLETA) e o **AnyDoc** nos
outros casos (edição PADRÃO; sem IA).

1. **Conferência por página** (sem IA, frações de segundo): página com tabela — achada pelo nativo ou com cara de
   tabela no original (linhas com 3+ blocos estreitos alinhados) —, com legenda “Tabela N” sem tabela por perto ou
   com a ordem das palavras muito diferente da do papel (duas colunas, fórmulas bagunçadas). Sumário fica de fora.
   Com o AnyDoc, só as páginas com tabela (na ordem e no resto ele não supera o nativo).
2. **Pedido de ajuda**: Docling = as páginas suspeitas juntas numa chamada só (um PDF temporário só com elas);
   AnyDoc = uma página por vez (é rápido: milissegundos).
3. **Conferência da resposta** (“ACK”): a página do ajudante só entra se trouxer as palavras do original pelo menos
   tão bem quanto a do nativo; senão fica a do nativo. O pior caso é ficar igual ao nativo.

O Docling só ajuda com os modelos dele no computador; o AnyDoc roda localmente (o “OCR hospedado” dele nunca é usado):
nada é baixado nem enviado. Medido no opendataloader-bench (200 PDFs, 08/12/2026): nativo 0,860 → com o AnyDoc ~0,878
(PADRÃO) e com o Docling ~0,88–0,90 (COMPLETA).
"""
from __future__ import annotations

import os
import re
import tempfile
import threading
from collections import Counter
from pathlib import Path

MARKER = re.compile(r"<!-- Página (\d+) -->")
MAX_PAGES = 40                       # acima disso, só as primeiras (o resto fica com o nativo) e um aviso
_CAPTION = re.compile(r"(?im)^(?:#+\s*)?(?:table|tabela|tab\.|quadro|tabla)\s+[\dIVXA-Z]+(?:[.:\-]\d+)?[.:]?\s")
_TABLE_MD = re.compile(r"(?m)^\s*\|.*\|\s*$|<table")
_WORD = re.compile(r"\w+", re.U)
_LOCK = threading.Lock()             # o Docling é pesado: um pedido de ajuda por vez no programa todo


def _docling_ready() -> bool:
    from .engines import ENGINES

    eng = ENGINES.get("docling")
    if eng is None or not eng.available()[0]:
        return False
    from .models import docling_artifacts

    return docling_artifacts() is not None            # com os modelos no computador: nunca baixa nada


def helper() -> str | None:
    """Quem ajuda: "docling" (COMPLETA, modelos no computador), "anydoc" (PADRÃO) ou None. MARKINHO_HYBRID=0
    desliga a ajuda."""
    env = os.environ.get("MARKINHO_HYBRID", "").strip().lower()
    if env == "0":
        return None
    if env == "anydoc":                                  # medir a edição PADRÃO num computador com a COMPLETA
        from .engines import ENGINES

        eng = ENGINES.get("anydoc")
        return "anydoc" if eng is not None and eng.available()[0] else None
    if _docling_ready():
        return "docling"
    from .engines import ENGINES

    eng = ENGINES.get("anydoc")
    return "anydoc" if eng is not None and eng.available()[0] else None


def available() -> bool:
    return helper() is not None


HELPER_NAMES = {"docling": "Docling", "anydoc": "AnyDoc"}


def table_like(blocks: list[dict]) -> bool:
    """O original tem cara de tabela: tabela achada pelo nativo, ou 3+ linhas com 3+ blocos lado a lado."""
    if any(b.get("kind") == "table" for b in blocks):
        return True
    lines = [b for b in blocks if b.get("kind") == "line" and "x0" in b]
    if not lines:
        return False
    span = max(b["x1"] for b in lines) - min(b["x0"] for b in lines) or 1
    rows: dict[int, list[dict]] = {}
    for b in lines:
        rows.setdefault(round(b["top"] / 3), []).append(b)
    # células de tabela são estreitas; texto em colunas (notas de rodapé lado a lado) tem blocos largos
    return sum(1 for r in rows.values() if len(r) >= 3 and all(b["x1"] - b["x0"] < span * 0.3 for b in r)) >= 3


def orphan_caption(md: str) -> bool:
    """Legenda “Tabela N” sem tabela por perto (15 linhas antes, 25 depois)."""
    lines = md.splitlines()
    for i, line in enumerate(lines):
        if _CAPTION.match(line) and not _TABLE_MD.search("\n".join(lines[max(0, i - 15):i + 25])):
            return True
    return False


def is_toc(blocks: list[dict]) -> bool:
    """Página de sumário (“3. Capítulo ....... 26”): o nativo já faz lista, melhor que a tabela que a IA faria."""
    from .pdf import _TOC_RE

    lines = [b.get("text", "").strip() for b in blocks if b.get("kind") == "line"]
    if any(_TOC_RE.match(t) for t in lines):
        return True                               # título “Sumário” / “Table of contents” na página
    return sum(1 for t in lines if re.search(r"(?:\.{3,}|…{2,}|\s{2,})\s*\d{1,4}$", t)) >= 5   # “Capítulo .... 26”


ORDER_LIMIT = 0.85


def order_agreement(blocks: list[dict], md: str) -> float:
    """Quanto da ordem “linha a linha” das palavras da página (de cima para baixo, da esquerda para a direita, como
    estão no papel) sobrevive no resultado. Baixo = colunas reordenadas ou trechos bagunçados — onde a IA de layout
    costuma acertar mais (duas colunas, fórmulas com símbolos trocados)."""
    import difflib

    lines = sorted((b for b in blocks if b.get("kind") == "line" and "x0" in b),
                   key=lambda b: (round(b["top"] / 3), b["x0"]))
    a = [w.lower() for b in lines for w in _WORD.findall(b.get("text", ""))]
    if len(a) < 30:
        return 1.0
    b = [w.lower() for w in _WORD.findall(md)]
    sm = difflib.SequenceMatcher(None, a, b, autojunk=False)
    return sum(m.size for m in sm.get_matching_blocks()) / len(a)


def suspects(pages: list[tuple[int, list[dict]]], page_md: dict[int, str], who: str = "docling") -> list[int]:
    """Páginas (a partir de 1) que a conferência aponta como difíceis. Para o AnyDoc, só as de tabela."""
    out = []
    for n, blocks in pages:
        num = n + 1
        if is_toc(blocks):
            continue
        md = page_md.get(num, "")
        if table_like(blocks) or orphan_caption(md) or (who == "docling" and order_agreement(blocks, md) < ORDER_LIMIT):
            out.append(num)
    return out


def split_pages(parts: list[str]) -> tuple[list[str], dict[int, list[str]], list[int]]:
    """Separa o resultado do nativo (com as marcas de página) em: o que vem antes da 1ª página, as partes de cada
    página e a ordem das páginas."""
    head: list[str] = []
    by_page: dict[int, list[str]] = {}
    order: list[int] = []
    cur = None
    for p in parts:
        m = MARKER.fullmatch(p.strip())
        if m:
            cur = int(m.group(1))
            order.append(cur)
            by_page[cur] = []
            continue
        (by_page[cur] if cur is not None else head).append(p)
    return head, by_page, order


def _words(text: str) -> Counter:
    return Counter(w.lower() for w in _WORD.findall(text))


def coverage(original: Counter, md: str) -> float:
    """Fração das palavras do original que aparecem no resultado (contando repetições)."""
    total = sum(original.values())
    return sum((original & _words(md)).values()) / total if total else 1.0


SCAN_WORDS = 20          # menos palavras que isso no original = página escaneada
SCAN_AGREEMENT = 0.9     # na escaneada, o ajudante precisa trazer 90% das palavras que o OCR do nativo leu


def accept(original: Counter, native_md: str, docling_md: str) -> bool:
    """A página do Docling entra se trouxer as palavras do original pelo menos tão bem quanto a do nativo."""
    if not docling_md.strip():
        return False
    if sum(original.values()) < SCAN_WORDS:   # escaneada (o original não tem texto): confere com o OCR do nativo
        reference = _words(native_md)
        return sum(reference.values()) < SCAN_WORDS or coverage(reference, docling_md) >= SCAN_AGREEMENT
    return coverage(original, docling_md) >= coverage(original, native_md) - 0.02


def without_dropped(md: str, dropped: list[str]) -> str:
    """Tira da página do ajudante as linhas que o nativo tirou de propósito (cabeçalho, rodapé, nº de página,
    carimbo): uma linha sai se todas as palavras dela estão entre as tiradas. Tabelas ficam."""
    gone = _words(" ".join(dropped))
    if not gone:
        return md
    out = []
    for ln in md.splitlines():
        w = _words(ln)
        if w and not ln.lstrip().startswith("|") and not (w - gone):
            continue
        out.append(ln)
    return "\n".join(out).strip()


def original_words(path: Path, pages: list[int]) -> dict[int, Counter]:
    from .pdfreader import open_pdf

    out: dict[int, Counter] = {}
    with open_pdf(path) as pdf:
        for num in pages:
            try:
                out[num] = _words(" ".join(w["text"] for w in pdf.pages[num - 1].extract_words()))
            except Exception:  # noqa: BLE001
                out[num] = Counter()
    return out


def docling_pages(path: Path, pages: list[int]) -> dict[int, str]:
    """Converte só as páginas pedidas com o Docling (um PDF temporário só com elas, numa chamada só)."""
    from pypdf import PdfReader, PdfWriter

    from .engines import ENGINES, docling_layers

    eng = ENGINES["docling"]
    opts = {"ocr": True, "tables": True, "table_accurate": True}
    with tempfile.TemporaryDirectory(prefix="markinho-hibrido-") as tmp:
        sub = Path(tmp) / "paginas.pdf"
        reader = PdfReader(str(path))
        writer = PdfWriter()
        for num in pages:
            writer.add_page(reader.pages[num - 1])
        with open(sub, "wb") as fh:
            writer.write(fh)
        with _LOCK:
            doc = eng._converter(opts).convert(str(sub)).document
        math = False
        try:
            from .pdfmath import enrich_docling

            math = enrich_docling(doc, sub) > 0
        except Exception:  # noqa: BLE001
            math = False
        out: dict[int, str] = {}
        for i, num in enumerate(pages, 1):
            try:
                md = doc.export_to_markdown(page_no=i, **docling_layers({}))
            except Exception:  # noqa: BLE001
                md = ""
            if math:
                from .pdfmath import unescape_math

                md = unescape_math(md)
            out[num] = md.replace("<!-- image -->", "").strip()
    return out


def anydoc_pages(path: Path, pages: list[int]) -> dict[int, str]:
    """Converte cada página pedida com o AnyDoc (um PDF temporário de uma página por vez; local, sem rede)."""
    from pypdf import PdfReader, PdfWriter

    from .anydoc_engine import convert as anydoc_convert

    out: dict[int, str] = {}
    reader = PdfReader(str(path))
    with tempfile.TemporaryDirectory(prefix="markinho-hibrido-") as tmp:
        for num in pages:
            sub = Path(tmp) / f"p{num}.pdf"
            writer = PdfWriter()
            writer.add_page(reader.pages[num - 1])
            with open(sub, "wb") as fh:
                writer.write(fh)
            try:
                out[num] = anydoc_convert(sub, {"tables_html": True}).strip()
            except Exception:  # noqa: BLE001  - página escaneada, protegida…: fica a do nativo
                out[num] = ""
    return out


def improve(path: Path, pages: list[tuple[int, list[dict]]], parts: list[str], keep_markers: bool,
            starts: list | None = None, dropped: dict[int, list[str]] | None = None) -> list[str]:
    """Troca as páginas difíceis pela versão do Docling (quando ela passa na conferência). Devolve as partes do
    resultado; sem as marcas de página se o usuário não as pediu. `dropped`: linhas que o nativo tirou de propósito
    em cada página (a partir de 0); saem também da página do ajudante."""
    from .core import check_cancel, warn
    from .i18n import tr

    improve.replaced_headings = False
    head, by_page, order = split_pages(parts)
    page_md = {n: "\n\n".join(by_page.get(n, [])) for n in order}
    who = helper() or "docling"
    wanted = suspects(pages, page_md, who)
    if len(wanted) > MAX_PAGES:
        warn(tr("Muitas páginas difíceis: a ajuda de outro motor foi usada só nas {0} primeiras. Para o documento "
                "inteiro, use o modo Máxima qualidade.").format(MAX_PAGES), info=True)
        wanted = wanted[:MAX_PAGES]
    done: list[int] = []
    if wanted:
        check_cancel()
        try:
            helped = docling_pages(path, wanted) if who == "docling" else anydoc_pages(path, wanted)
            originals = original_words(path, wanted)
        except Exception:  # noqa: BLE001  - a ajuda falhou: fica tudo como o nativo fez
            helped, originals = {}, {}
        for num in wanted:
            new = without_dropped(helped.get(num, ""), (dropped or {}).get(num - 1, []))
            if num in by_page and accept(originals.get(num, Counter()), page_md.get(num, ""), new):
                images = [p for p in by_page[num] if p.lstrip().startswith("![")]   # imagens extraídas pelo nativo
                by_page[num] = [new] + images
                done.append(num)
                if starts is not None:
                    first = next((ln for ln in new.splitlines() if ln.strip()), "")
                    starts[:] = [(pg, (first if pg == num else t)) for pg, t in starts]
    if done:
        from .pdf import _pages_text

        warn(tr("Página(s) {0} refeita(s) com o motor {1}: tabelas e estrutura mais precisas.")
             .format(_pages_text(done), HELPER_NAMES.get(who, who)), info=True)
    if done and any(ln.lstrip().startswith("#") for n in done for p in by_page[n] for ln in p.splitlines()):
        improve.replaced_headings = True     # a página refeita trouxe títulos: sem o título de reserva (nome do arquivo)
    out = list(head)
    for n in order:
        if keep_markers:
            out.append(f"<!-- Página {n} -->")
        out.extend(by_page.get(n, []))
    return out
