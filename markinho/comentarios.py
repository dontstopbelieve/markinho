# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 dontstopbelieve — Markinho
"""Comentários do original (Word, PDF, Excel, PowerPoint, OpenDocument): achar e decidir se entram.

Os motores deixam os comentários de fora (balões do Word, notas do PDF, comentários de célula). Aqui:

* :func:`extract` lê os comentários do arquivo, com autor, página/célula e o trecho comentado;
* :func:`apply` aplica a escolha: ``fora`` (padrão: ficam de fora, só o aviso), ``junto`` (quadro ``> [!NOTE]``
  depois do parágrafo comentado), ``rodape`` (nota de rodapé ``[^c1]``), ``fim`` (seção no fim) ou ``etiqueta``
  (``[comentário de Ana: …]`` logo depois do trecho).

Cuidados: o comentário traz o **nome de quem comentou** (sem os metadados — anonimização — o autor não entra);
comentário é lugar clássico para esconder **ordens para a IA**: o que parece uma ordem nunca entra
(:func:`suspicious`), só o aviso. Decisão separada do riscado: usos diferentes.
"""
from __future__ import annotations

import re
import zipfile
from dataclasses import dataclass
from pathlib import Path

MODES = ("fora", "junto", "rodape", "fim", "etiqueta")
DEFAULT = "fora"
MAX_COMMENTS = 2000


@dataclass
class Comment:
    text: str                  # o comentário
    author: str = ""
    anchor: str = ""           # o trecho comentado (pode ser vazio)
    page: int | None = None    # página (PDF), slide (PowerPoint)
    where: str = ""            # célula (Excel: "Plan1!B3") ou outro lugar
    suspicious: bool = False   # parece dar ordens à IA: nunca entra no texto


def _clean(s: str) -> str:
    return " ".join((s or "").split())


# --------------------------------------------------------------------------- #
# Leitura por formato
# --------------------------------------------------------------------------- #
_W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"


def _docx(path: Path) -> list[Comment]:
    from xml.etree import ElementTree as ET

    from .safety import read_zip_member

    with zipfile.ZipFile(path) as zf:
        names = set(zf.namelist())
        if "word/comments.xml" not in names:
            return []
        croot = ET.fromstring(read_zip_member(zf, "word/comments.xml"))
        droot = ET.fromstring(read_zip_member(zf, "word/document.xml"))
    comments: dict[str, Comment] = {}
    for c in croot.iterfind(f"{_W}comment"):
        cid = c.get(f"{_W}id", "")
        text = _clean(" ".join("".join(t.text or "" for t in p.iterfind(f".//{_W}t")) for p in c.iterfind(f".//{_W}p")))
        if text:
            comments[cid] = Comment(text, _clean(c.get(f"{_W}author", "")))
    # trecho comentado: o texto entre commentRangeStart e commentRangeEnd (ou o parágrafo da marca)
    open_ids: dict[str, list[str]] = {}
    for p in droot.iterfind(f".//{_W}p"):
        para = []
        for el in p.iter():
            tag = el.tag
            if tag == f"{_W}commentRangeStart":
                open_ids[el.get(f"{_W}id", "")] = []
            elif tag == f"{_W}commentRangeEnd":
                cid = el.get(f"{_W}id", "")
                if cid in comments and cid in open_ids:
                    comments[cid].anchor = _clean("".join(open_ids.pop(cid)))
            elif tag == f"{_W}t":
                para.append(el.text or "")
                for buf in open_ids.values():
                    buf.append(el.text or "")
            elif tag == f"{_W}commentReference":
                cid = el.get(f"{_W}id", "")
                if cid in comments and not comments[cid].anchor:
                    comments[cid].anchor = _clean("".join(para))[:200]
    return list(comments.values())


def _xlsx(path: Path) -> list[Comment]:
    from openpyxl import load_workbook

    out = []
    wb = load_workbook(path, read_only=False, data_only=True)
    try:
        for ws in wb.worksheets:
            for row in ws.iter_rows():
                for cell in row:
                    if cell.comment is not None and _clean(cell.comment.text):
                        text = _clean(cell.comment.text)
                        author = _clean(cell.comment.author or "")
                        if author and text.startswith(author + ":"):          # o Excel repete o autor no texto
                            text = text[len(author) + 1:].strip()
                        out.append(Comment(text, author, _clean(str(cell.value or ""))[:200],
                                           where=f"{ws.title}!{cell.coordinate}"))
                        if len(out) >= MAX_COMMENTS:
                            return out
    finally:
        wb.close()
    return out


_PDF_KINDS = {"Text", "FreeText", "Highlight", "Underline", "StrikeOut", "Squiggly", "Caret", "Popup_"}


def _pdf(path: Path) -> list[Comment]:
    from .pdf import _pdf_text, _resolve
    from .pdfreader import open_pdf

    out = []
    with open_pdf(path) as pdf:
        for page in pdf.pages:
            for a in getattr(page, "annots", None) or []:
                data = a.get("data") or {}
                kind = _pdf_text(data.get("Subtype"))
                if kind not in _PDF_KINDS:
                    continue
                text = _clean(_pdf_text(data.get("Contents")))
                if not text:
                    continue
                author = _clean(_pdf_text(_resolve(data.get("T"))))
                anchor = ""
                if kind != "Text":            # destaque/sublinhado: o texto marcado
                    try:
                        box = (max(0, a["x0"]), max(0, a["top"]), min(page.width, a["x1"]), min(page.height, a["bottom"]))
                        anchor = _clean(page.crop(box).extract_text() or "")[:200]
                    except Exception:  # noqa: BLE001
                        anchor = ""
                out.append(Comment(text, author, anchor, page=page.page_number))
                if len(out) >= MAX_COMMENTS:
                    return out
    return out


def _pptx(path: Path) -> list[Comment]:
    from xml.etree import ElementTree as ET

    from .safety import read_zip_member

    out = []
    with zipfile.ZipFile(path) as zf:
        authors = {}
        if "ppt/commentAuthors.xml" in zf.namelist():
            for a in ET.fromstring(read_zip_member(zf, "ppt/commentAuthors.xml")).iterfind(".//{*}cmAuthor"):
                authors[a.get("id")] = _clean(a.get("name", ""))
        for name in sorted(n for n in zf.namelist() if re.match(r"ppt/comments/.+\.xml$", n)):
            m = re.search(r"(\d+)\.xml$", name)
            slide = int(m.group(1)) if m else None
            root = ET.fromstring(read_zip_member(zf, name))
            for cm in root.iterfind(".//{*}cm"):
                text = _clean("".join(t.text or "" for t in cm.iterfind(".//{*}text")) or
                              " ".join(t.text or "" for t in cm.iterfind(".//{*}t")))
                if text:
                    out.append(Comment(text, authors.get(cm.get("authorId"), ""), page=slide))
    return out


def _odf_text(el) -> str:
    """Texto do parágrafo sem o que está dentro dos comentários (autor, data e o próprio comentário)."""
    out = [el.text or ""]
    for child in el:
        if not child.tag.endswith("}annotation"):
            out.append(_odf_text(child))
        out.append(child.tail or "")
    return "".join(out)


def _odf(path: Path) -> list[Comment]:
    from xml.etree import ElementTree as ET

    from .safety import read_zip_member

    out = []
    with zipfile.ZipFile(path) as zf:
        if "content.xml" not in zf.namelist():
            return []
        root = ET.fromstring(read_zip_member(zf, "content.xml"))
    for p in root.iterfind(".//{*}p"):
        for ann in list(p.iterfind("{*}annotation")):
            author = _clean("".join(e.text or "" for e in ann.iterfind("{*}creator")))
            text = _clean(" ".join("".join(t.itertext()) for t in ann.iterfind("{*}p")))
            if text:
                out.append(Comment(text, author, _clean(_odf_text(p))[:200]))
    return out


_READERS = {".docx": _docx, ".docm": _docx, ".xlsx": _xlsx, ".xlsm": _xlsx, ".pdf": _pdf, ".pptx": _pptx,
            ".odt": _odf, ".ods": _odf, ".odp": _odf}


def extract(path: Path) -> list[Comment]:
    """Os comentários do arquivo; formato sem leitor ou arquivo estranho: lista vazia (nunca derruba a conversão)."""
    reader = _READERS.get(Path(path).suffix.lower())
    if reader is None:
        return []
    try:
        items = reader(Path(path))[:MAX_COMMENTS]
    except Exception:  # noqa: BLE001
        return []
    for c in items:
        c.suspicious = suspicious(c.text)
    return items


def suspicious(text: str) -> bool:
    """O comentário parece dar ordens à IA (mesmo verificador do alerta de texto escondido)."""
    from .injection import scan_text

    try:
        return bool(scan_text(text))
    except Exception:  # noqa: BLE001
        return False


# --------------------------------------------------------------------------- #
# Aplicar a escolha
# --------------------------------------------------------------------------- #
def _who(c: Comment, with_author: bool) -> str:
    from .i18n import tr

    return tr("Comentário de {0}").format(c.author) if (with_author and c.author) else tr("Comentário")


def _place(c: Comment) -> str:
    from .i18n import tr

    if c.where:
        return c.where
    return tr("página {0}").format(c.page) if c.page else ""


def _find_paragraph(md: str, anchor: str) -> int | None:
    """Fim do parágrafo que contém o trecho comentado (posição no Markdown), ou None."""
    if not anchor:
        return None
    key = anchor[:60]
    pos = md.find(key)
    if pos < 0:
        words = anchor.split()[:6]
        if len(words) < 2:
            return None
        pat = re.compile(r"\W+".join(re.escape(w) for w in words))
        m = pat.search(md)
        if not m:
            return None
        pos = m.start()
    end = md.find("\n\n", pos)
    return len(md) if end < 0 else end


def apply(md: str, comments: list[Comment], mode: str = DEFAULT, with_author: bool = True) -> str:
    """Coloca os comentários no texto conforme a escolha. Os que parecem dar ordens à IA nunca entram."""
    from .i18n import tr

    mode = mode if mode in MODES else DEFAULT
    items = [c for c in comments if not c.suspicious]
    if mode == "fora" or not items:
        return md
    if mode == "fim":
        lines = []
        for c in items:
            place = _place(c)
            about = " " + tr("(sobre: “{0}”)").format(c.anchor[:80]) if c.anchor else ""
            lines.append(f"- {place + ' — ' if place else ''}{_who(c, with_author)}: {c.text}{about}")
        return md.rstrip("\n") + f"\n\n## {tr('Comentários do original')}\n\n" + "\n".join(lines) + "\n"
    inserts: list[tuple[int, str]] = []
    tail: list[str] = []
    notes: list[str] = []
    for n, c in enumerate(items, 1):
        end = _find_paragraph(md, c.anchor)
        if mode == "junto":
            block = f"\n\n> [!NOTE]\n> **{_who(c, with_author)}:** {c.text}"
            if end is None:
                tail.append(block)
            else:
                inserts.append((end, block))
        elif mode == "etiqueta":
            tag = f" [{_who(c, with_author).lower() if not (with_author and c.author) else _who(c, with_author)}: {c.text}]"
            if end is None:
                tail.append("\n\n" + tag.strip())
            else:
                inserts.append((end, tag))
        else:                                       # rodape
            ref = f"[^c{n}]"
            notes.append(f"[^c{n}]: {_who(c, with_author)}: {c.text}")
            if end is None:
                tail.append("\n\n" + ref)
            else:
                inserts.append((end, ref))
    for pos, s in sorted(inserts, key=lambda t: t[0], reverse=True):
        md = md[:pos] + s + md[pos:]
    md = md.rstrip("\n") + "".join(tail)
    if notes:
        md += "\n\n" + "\n".join(notes)
    return md + "\n"


def summary(comments: list[Comment]) -> str:
    from .i18n import tr

    n = len(comments)
    if not n:
        return ""
    msg = tr("1 comentário no original") if n == 1 else tr("{0} comentários no original").format(n)
    bad = sum(1 for c in comments if c.suspicious)
    if bad:
        msg += " " + (tr("(1 parece dar ordens à IA e nunca entra no texto)") if bad == 1 else
                      tr("({0} parecem dar ordens à IA e nunca entram no texto)").format(bad))
    return msg


def mode_label(mode: str) -> str:
    from .i18n import tr

    return {"fora": tr("ficaram de fora do texto"),
            "junto": tr("junto do trecho comentado, em quadro de nota"),
            "rodape": tr("como notas de rodapé"),
            "fim": tr("todos no fim, com a página ou célula"),
            "etiqueta": tr("como etiqueta [comentário de …] no texto")}.get(mode, tr("ficaram de fora do texto"))
