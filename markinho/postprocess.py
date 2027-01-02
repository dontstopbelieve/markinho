# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 dontstopbelieve — Markinho
"""Etapas finais: metadados (frontmatter YAML) e perfis de saída (dialetos)."""
from __future__ import annotations

from .i18n import tr

import datetime as dt
import json
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from .assets import IMAGE_MODES, referenced_assets, render_images

PROFILES = [
    ("gfm", tr("GitHub (GFM) — padrão")),
    ("mdformat", tr("Padronizado (mdformat, CommonMark + tabelas)")),
    ("obsidian", tr("Obsidian (frontmatter + imagens ![[...]])")),
    ("llm", tr("Texto para IA (sem imagens nem comentários)")),
]


@dataclass
class OutputOptions:
    """Opções de saída, iguais para qualquer motor."""
    images: str = "folder"            # folder | base64 | none
    frontmatter: bool = False
    profile: str = "gfm"
    describe_images: bool = False     # texto alternativo gerado por IA local (Ollama)
    ollama_model: str = ""
    ollama_url: str = "http://localhost:11434"
    anon: Any = None                  # anonymize.AnonOptions (None = não anonimizar)
    coverage: bool = True             # medir quanto do texto do original está no resultado (coverage.py)
    injection: bool = True            # alerta de texto que tenta dar ordens à IA (injection.py)
    strip_hidden: bool = False        # tirar do resultado o texto escondido e os caracteres invisíveis
    struck: str = "manter"            # texto riscado: manter | tirar | fim | etiqueta | ignorar (riscado.py)
    struck_items: dict[str, str] = field(default_factory=dict)   # escolha por trecho (riscado.item_key → modo)
    comments: str = "fora"            # comentários do original: fora | junto | rodape | fim | etiqueta
    tarja: str = "tirar"              # texto debaixo de tarja preta: tirar (padrão) | manter
    watermark: str = "aviso"          # marca d'água do PDF: aviso (padrão) | topo (linha no começo)
    attachments: str = "fora"         # anexos dentro do PDF: fora (padrão, só avisa) | converter
    extra: dict[str, Any] = field(default_factory=dict)

    LABELS = {"images": IMAGE_MODES, "profile": PROFILES}


# --------------------------------------------------------------------------- #
# Metadados
# --------------------------------------------------------------------------- #
def _iso(value) -> str | None:
    if value is None:
        return None
    if isinstance(value, dt.datetime):
        return value.replace(microsecond=0).isoformat()
    s = str(value).strip()
    m = re.match(r"D:(\d{4})(\d{2})?(\d{2})?(\d{2})?(\d{2})?(\d{2})?", s)   # datas de PDF
    if m:
        parts = [p or "01" for p in m.groups()]
        return f"{parts[0]}-{parts[1]}-{parts[2]}T{m.group(4) or '00'}:{m.group(5) or '00'}:{m.group(6) or '00'}"
    return s or None


def extract_metadata(path: Path) -> dict[str, Any]:
    """Título, autor, assunto, palavras-chave, datas e nº de páginas do arquivo original."""
    meta: dict[str, Any] = {}
    ext = path.suffix.lower()
    try:
        if ext == ".pdf":
            from pypdf import PdfReader

            r = PdfReader(str(path))
            info = r.metadata or {}
            meta = {"title": info.get("/Title"), "author": info.get("/Author"), "subject": info.get("/Subject"),
                    "keywords": info.get("/Keywords"), "created": _iso(info.get("/CreationDate")),
                    "modified": _iso(info.get("/ModDate")), "pages": len(r.pages)}
        elif ext in (".docx", ".pptx", ".xlsx", ".xlsm"):
            from .safety import ooxml_source

            if ext == ".docx":
                import docx

                cp = docx.Document(ooxml_source(path)).core_properties
            elif ext == ".pptx":
                from pptx import Presentation

                prs = Presentation(ooxml_source(path))
                cp = prs.core_properties
                meta["slides"] = len(prs.slides)
            else:
                from openpyxl import load_workbook

                wb = load_workbook(ooxml_source(path), read_only=True)
                cp = wb.properties
                meta["sheets"] = len(wb.sheetnames)
                wb.close()
            meta.update({"title": cp.title, "author": getattr(cp, "author", None) or getattr(cp, "creator", None),
                         "subject": cp.subject, "keywords": cp.keywords,
                         "created": _iso(cp.created), "modified": _iso(cp.modified)})
    except Exception:  # noqa: BLE001  - metadados são um extra: nunca devem quebrar a conversão
        pass
    junk = {"(anonymous)", "(unspecified)", "anonymous", "unspecified", "unknown", "untitled", "none", "-"}
    clean = {k: v for k, v in meta.items()
             if v not in (None, "", []) and not (isinstance(v, str) and v.strip().lower() in junk)}
    if "title" in clean and not useful_title(clean["title"]):
        clean.pop("title")
    if isinstance(clean.get("keywords"), str):
        clean["keywords"] = [k.strip() for k in re.split(r"[;,]", clean["keywords"]) if k.strip()]
    return clean


_FILE_EXTS = (".indd", ".idml", ".qxp", ".qxd", ".doc", ".docx", ".odt", ".rtf", ".pdf", ".ppt", ".pptx",
              ".xls", ".xlsx", ".ai", ".psd", ".cdr", ".pub", ".tex", ".dvi", ".txt", ".htm", ".html", ".md",
              ".pages", ".key", ".numbers", ".wpd")
# títulos genéricos dos programas (“Document1”, “Untitled-2”, “Sem título 1”, “Microsoft Word - x”); “Documentação da API” não entra
_GENERIC_TITLE = re.compile(r"(?:microsoft (?:word|powerpoint|excel)\b|untitled|sem t[ií]tulo|documento?[ \t]*\d*$"
                            r"|slide[ \t]*\d+$|apresenta[cç][aã]o[ \t]*\d+$|pasta[ \t]*\d+$)")


def useful_title(title: Any) -> str:
    """Título dos metadados só se for um título de verdade — não um nome de arquivo do programa que
    gerou o PDF (“LGPD_revisado 1.indd”, “Microsoft Word - contrato.docx”, “C:\\pasta\\x.doc”)."""
    t = str(title or "").strip()
    low = t.lower()
    if len(t) <= 2 or _GENERIC_TITLE.match(low) or low.endswith(_FILE_EXTS) or "\\" in t or t.startswith(("/", "~/")):
        return ""
    return t


def frontmatter(meta: dict[str, Any], source: Path, converter: str, markdown: str,
                tags: list[str] | None = None, hide_source: bool = False) -> str:
    """`hide_source`: anonimização — não mostra o nome do arquivo de origem nem o usa como título."""
    title = meta.get("title") or first_heading(markdown) or ("Documento" if hide_source else source.stem)
    data: dict[str, Any] = {"title": title}
    for k in ("author", "subject", "keywords", "created", "modified", "pages", "slides", "sheets"):
        if meta.get(k) not in (None, ""):
            data[k] = meta[k]
    data["source"] = ("documento" + source.suffix.lower()) if hide_source else source.name
    data["converter"] = f"Markinho ({converter})"
    data["converted"] = dt.datetime.now().replace(microsecond=0).isoformat()
    if tags:
        data["tags"] = tags
    lines = ["---"]
    for k, v in data.items():
        if isinstance(v, list):
            lines.append(f"{k}:")
            lines += [f"  - {json.dumps(str(i), ensure_ascii=False)}" for i in v]
        elif isinstance(v, (int, float)):
            lines.append(f"{k}: {v}")
        else:
            lines.append(f"{k}: {json.dumps(str(v), ensure_ascii=False)}")   # JSON é YAML válido
    lines.append("---")
    return "\n".join(lines) + "\n\n"


def first_heading(md: str) -> str:
    for line in md.splitlines():
        if line.startswith("# "):
            return line[2:].strip()
    return ""


_FM_KEY = re.compile(r"[\w.-]+:")
_FM_END = re.compile(r"\n---[ \t]*(?:\n|\Z)")


def strip_frontmatter(md: str) -> str:
    """Tira o cabeçalho YAML (``---`` … ``---``). Só se for mesmo um cabeçalho: a 1ª linha é “chave:” e o fecho é uma
    linha só com ``---``. Texto que começa com uma linha horizontal (slides separados por ``---``) fica como está."""
    if md.startswith("---\n"):
        end = _FM_END.search(md, 3)
        if end is not None and _FM_KEY.match(md[4:end.start() + 1]):
            return md[end.end():].lstrip("\n")
    return md


# --------------------------------------------------------------------------- #
# Perfis
# --------------------------------------------------------------------------- #
# fórmulas em LaTeX: $$ em linha própria até o próximo $$; $x$ na linha (sem espaço logo depois do 1º $ nem
# antes do 2º, e sem número logo depois: "R$10 e R$20" não vira fórmula). Sem ".*?": nada de retrocesso longo.
_MATH_BLOCK = re.compile(r"^\$\$[ \t]*\n(?:(?!\$\$)[^\n]*\n)*?\$\$[ \t]*$"
                         r"|^\$\$(?:[^$\n]|\$(?!\$))+\$\$[ \t]*$", re.M)
_MATH_INLINE = re.compile(r"(?<![\\$])\$(?![\s$])[^$\n]{1,2000}(?<![\s\\])\$(?!\d)")


_HEAD_LINE = re.compile(r"^(#{1,6})([ \t]+\S.*)$")
_FENCE_LINE = re.compile(r"^[ \t]{0,3}(```|~~~)")


def normalize_heading_levels(md: str) -> str:
    """Títulos sem saltos de nível: um título só desce um nível de cada vez (h1 → h4 vira h1 → h2), como pedem leitores
    de tela, sumários e quem separa o texto por títulos. A ordem e o aninhamento do original ficam; só some o buraco
    (EPUB do Dom Casmurro usa h1, h2, h4, h5). Ignora blocos de código e o frontmatter."""
    lines = md.split("\n")
    start = 0
    if lines and lines[0].strip() == "---":
        for k in range(1, min(len(lines), 200)):
            if lines[k].strip() == "---":
                start = k + 1
                break
    stack: list[tuple[int, int]] = []            # (nível no original, nível novo) dos títulos que ainda estão abertos
    in_code = False
    changed = False
    for i in range(start, len(lines)):
        line = lines[i]
        if _FENCE_LINE.match(line):
            in_code = not in_code
            continue
        if in_code:
            continue
        m = _HEAD_LINE.match(line.rstrip())
        if not m:
            continue
        old = len(m.group(1))
        while stack and stack[-1][0] >= old:
            stack.pop()
        new = stack[-1][1] + 1 if stack else old
        new = min(new, old, 6)
        stack.append((old, new))
        if new != old:
            lines[i] = "#" * new + m.group(2)
            changed = True
    return "\n".join(lines) if changed else md


class _Guardado(list):
    """Lista do que foi guardado, com a “senha” dos marcadores desta chamada."""
    token = ""


def _senha(text: str) -> str:
    """Senha curta que não aparece no texto: um “MKMATHK0N0X” escrito pelo autor nunca é confundido com um marcador nosso."""
    n = 0
    while f"K{n:x}" in text:
        n += 1
    return f"K{n:x}"


def protect_math(md: str) -> tuple[str, list[str]]:
    """Troca as fórmulas por marcadores que nenhum formatador mexe (o mdformat escaparia \\ e _)."""
    saved = _Guardado()
    saved.token = _senha(md)

    def keep(m):
        saved.append(m.group(0))
        return f"MKMATH{saved.token}N{len(saved) - 1}X"

    md = _MATH_BLOCK.sub(keep, md)
    return _MATH_INLINE.sub(keep, md), saved


def _restore(md: str, word: str, token: str, saved: list[str]) -> str:
    return re.sub(rf"{word}{re.escape(token)}N(\d+)X",
                  lambda m: saved[int(m.group(1))] if int(m.group(1)) < len(saved) else m.group(0), md)


def restore_math(md: str, saved: list[str]) -> str:
    return _restore(md, "MKMATH", getattr(saved, "token", ""), saved) if saved else md


_NOTE_REF = re.compile(r"\[\^[\w.-]{1,40}\]")


def mdformat_text(md: str) -> str:
    try:
        import mdformat
    except ImportError:
        return md
    md, saved = protect_math(md)
    notes = _Guardado()                       # notas de rodapé [^1] / [^1]: … (o mdformat escaparia os colchetes)
    notes.token = _senha(md)

    def keep_note(m):
        notes.append(m.group(0))
        return f"MKNOTE{notes.token}N{len(notes) - 1}X"

    md = _NOTE_REF.sub(keep_note, md)
    try:
        out = mdformat.text(md, extensions={"gfm"}, options={"wrap": "keep", "number": False})
    except Exception:  # noqa: BLE001  - plugin gfm ausente ou erro de parse: tenta sem
        try:
            out = mdformat.text(md, options={"wrap": "keep"})
        except Exception:  # noqa: BLE001
            out = md
    out = _restore(out, "MKNOTE", notes.token, notes) if notes else out
    return restore_math(out, saved)


def strip_comments(md: str) -> str:
    """Remove <!-- … --> sem regex com retrocesso (com milhares de "<!--" abertos, o regex
    `<!--.*?-->` levava segundos ou minutos)."""
    out, pos = [], 0
    while True:
        start = md.find("<!--", pos)
        if start < 0:
            out.append(md[pos:])
            return "".join(out)
        out.append(md[pos:start])
        end = md.find("-->", start + 4)
        if end < 0:                       # comentário sem fim: o resto é comentário
            return "".join(out)
        pos = end + 3
        if md.startswith("\n", pos) and (start == 0 or md[start - 1] == "\n"):
            pos += 1                      # comentário numa linha só dele: some a linha; no meio de um texto, a quebra fica


_IMG_RE = re.compile(r"!\[([^\]]*)\]\(([^)\s]+)\)")


def apply_profile(md: str, profile: str) -> str:
    if profile == "mdformat":
        return mdformat_text(md)
    if profile == "obsidian":
        # imagens locais no formato de "embed" do Obsidian, que acha o arquivo em qualquer pasta do cofre
        return _IMG_RE.sub(lambda m: f"![[{Path(m.group(2)).name}]]" if not m.group(2).startswith(("http", "data:"))
                           else m.group(0), md)
    if profile == "llm":
        md = md.replace("<!-- [não inteligível] -->", "[não inteligível]")      # o aviso vale para quem lê; os outros comentários saem
        md = strip_comments(md)                                   # comentários (marcas de página etc.)
        md = re.sub(r"\n{3,}", "\n\n", md)
        return md
    return md


BIG_BASE64_BYTES = 25 * 1024 * 1024      # imagens que, embutidas, deixam o Markdown com dezenas de MB


_DATA_IMG = re.compile(r"data:image/[\w.+-]+;base64,([A-Za-z0-9+/=]+)")


def big_base64_note(md: str, files: dict[str, bytes]) -> str | None:
    """Aviso (ou None) para imagens que, embutidas no Markdown, o deixam com dezenas de MB."""
    total = sum(len(v) for v in referenced_assets(md, files).values())
    total += sum(len(m) * 3 // 4 for m in _DATA_IMG.findall(md))          # imagens que já vieram embutidas
    if total < BIG_BASE64_BYTES:
        return None
    return (tr("As imagens somam {0} MB e vão dentro do próprio Markdown (≈ {1} MB com a codificação): o arquivo fica "
            "pesado de abrir e de mandar para uma IA. Para um arquivo menor, use a pasta de imagens.")
            .format(round(total / 1_048_576), round(total * 4 / 3 / 1_048_576)))


def finalize(raw: str, out: OutputOptions, files: dict[str, bytes], meta: dict[str, Any],
             source: Path, converter: str, hide_source: bool = False) -> str:
    """Texto final: imagens no modo escolhido, perfil e frontmatter."""
    mode = "none" if out.profile == "llm" else out.images
    md = render_images(raw, files, mode)
    md = normalize_heading_levels(md)
    md = apply_profile(md, out.profile)
    if out.frontmatter or out.profile == "obsidian":
        md = frontmatter(meta, source, converter, md, ["markinho"] if out.profile == "obsidian" else None,
                         hide_source) \
            + strip_frontmatter(md)
    md = re.sub(r"\n{3,}", "\n\n", md)
    return md.strip() + "\n"
