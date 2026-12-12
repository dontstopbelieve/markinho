# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 dontstopbelieve — Markinho
"""Imagens e outros ativos extraídos dos documentos.

As imagens ficam guardadas em memória (`AssetSink.files`) e o Markdown aponta para
caminhos relativos como `relatorio_assets/imagem_001.png`. Na hora de salvar, a
pasta é gravada ao lado do `.md`. O modo de saída decide como elas aparecem:

* "folder" – link relativo para a pasta `<nome>_assets/` (padrão);
* "base64" – imagem embutida no próprio Markdown (arquivo único e portátil);
* "none"   – remove as imagens (mantém a descrição como texto, se houver).
"""
from __future__ import annotations

from .i18n import tr

import base64
import html
import mimetypes
import re
from pathlib import Path
from typing import Sequence

IMAGE_MODES = [("folder", tr("Numa pasta ao lado do .md")),
               ("base64", tr("Dentro do próprio .md (arquivo maior)")),
               ("none", tr("Não incluir imagens"))]

_IMG_RE = re.compile(r"!\[([^\]]*)\]\(\s*<?([^)\s>]+)>?(?:\s+\"[^\"]*\")?\s*\)")
_HTML_IMG_RE = re.compile(r"<img\b[^>]*>", re.I)
_ATTR_RE = re.compile(r"""\b(src|alt)\s*=\s*(?:"([^"]*)"|'([^']*)')""", re.I)
_DATA_RE = re.compile(r"^data:(image/[\w.+-]+);base64,(.+)$", re.S)


def safe_stem(stem: str) -> str:
    s = re.sub(r"[^\w.-]+", "_", stem, flags=re.UNICODE).strip("._")
    return s[:60] or "documento"


_IMAGE_EXTS = {".png", ".jpg", ".gif", ".bmp", ".tiff", ".webp", ".svg", ".emf", ".wmf", ".ico"}


class AssetSink:
    """Recebe imagens durante a conversão e devolve a referência Markdown."""

    def __init__(self, stem: str, enabled: bool = True):
        self.folder = f"{safe_stem(stem)}_assets"
        self.files: dict[str, bytes] = {}
        self.enabled = enabled
        self._n = 0
        self.cleaned = {"meta": 0, "svg": 0, "svg_removed": 0}   # o que foi limpo (vira aviso informativo)

    def add(self, data: bytes, ext: str = ".png", alt: str = "") -> str:
        """Guarda a imagem e devolve `![alt](pasta/imagem_NNN.ext)` (ou "" se desligado). Antes, a imagem é limpa:
        foto sem GPS/câmera/data, SVG sem código (``clean_image``)."""
        if not self.enabled or not data:
            return ""
        ext = ext if ext.startswith(".") else "." + ext
        ext = {".jpeg": ".jpg", ".jpe": ".jpg", ".tif": ".tiff"}.get(ext.lower(), ext.lower())
        if ext not in _IMAGE_EXTS:          # nome vindo do documento: nunca gravar .exe, .bat…
            ext = ".png"
        data, what = clean_image(data, ext)
        if what:
            self.cleaned[what] += 1
        if data is None:                    # SVG que não dá para limpar com segurança: fica de fora
            return f"*[{tr('imagem SVG retirada: tinha código ou estava ilegível')}]*"
        if _is_svg(data):
            ext = ".svg"
        # mesma imagem repetida (ex.: logotipo) reaproveita o arquivo
        for name, blob in self.files.items():
            if blob == data:
                return f"![{_alt(alt)}]({name})"
        self._n += 1
        name = f"{self.folder}/imagem_{self._n:03d}{ext}"
        self.files[name] = data
        return f"![{_alt(alt)}]({name})"

    def add_pil(self, img, alt: str = "") -> str:
        import io

        buf = io.BytesIO()
        fmt = "PNG"
        if getattr(img, "mode", "") in ("CMYK",):
            img = img.convert("RGB")
        img.save(buf, fmt)
        return self.add(buf.getvalue(), ".png", alt)


def _alt(text: str) -> str:
    return re.sub(r"[\[\]\n]+", " ", text or "").strip()


# --------------------------------------------------------------------------- #
# Limpeza das imagens (segurança e privacidade)
# --------------------------------------------------------------------------- #
_SVG_NS = "http://www.w3.org/2000/svg"
_XLINK = "http://www.w3.org/1999/xlink"
# elementos que rodam código, embutem outra página ou disparam ações ao abrir o SVG no navegador
_SVG_DROP = {"script", "foreignobject", "iframe", "object", "embed", "handler", "listener", "set", "animate",
             "animatemotion", "animatetransform", "discard"}
MAX_SVG = 20 * 1024 * 1024


def _is_svg(data: bytes) -> bool:
    head = data[:512].lstrip().lower()
    return head.startswith(b"<svg") or (head.startswith(b"<?xml") and b"<svg" in head) or \
        (head.startswith(b"<!--") and b"<svg" in data[:4096].lower())


def clean_svg(data: bytes) -> bytes | None:
    return _clean_svg(data)[0]


def _clean_svg(data: bytes) -> tuple[bytes | None, bool]:
    """SVG sem código: tira <script>, <foreignObject>, animações que trocam links, atributos on…= e links que não são
    âncora interna ou imagem embutida (javascript:, endereços da internet — abrir o desenho não acessa nada fora).
    O desenho continua igual. Arquivo que não é SVG válido, com DOCTYPE/entidades ou grande demais: ``None``."""
    import xml.etree.ElementTree as ET

    if len(data) > MAX_SVG or b"<!doctype" in data[:4096].lower() or b"<!entity" in data.lower():
        return None, True
    try:
        root = ET.fromstring(data)
    except ET.ParseError:
        return None, True
    if root.tag.rsplit("}", 1)[-1].lower() != "svg":
        return None, True
    changed = False

    def local(tag: str) -> str:
        return tag.rsplit("}", 1)[-1].lower() if isinstance(tag, str) else ""

    def safe_ref(v: str) -> bool:
        v = v.strip().lower()
        return v.startswith("#") or (v.startswith("data:image/") and not v.startswith("data:image/svg"))

    stack = [root]
    while stack:
        el = stack.pop()
        for child in list(el):
            if local(child.tag) in _SVG_DROP:
                el.remove(child)
                changed = True
            else:
                stack.append(child)
        for attr in list(el.attrib):
            name = local(attr)
            val = el.attrib[attr]
            squeezed = val.lower().replace(" ", "")
            if name.startswith("on") or (name in ("href", "src") and not safe_ref(val)) \
                    or "javascript:" in squeezed or "url(http" in squeezed:
                del el.attrib[attr]
                changed = True
        if local(el.tag) == "style" and el.text and ("@import" in el.text.lower() or "url(" in el.text.lower()):
            el.text = ""                                   # estilo que busca algo fora
            changed = True
    ET.register_namespace("", _SVG_NS)
    ET.register_namespace("xlink", _XLINK)
    if not changed:
        return data, False                                 # sem nada perigoso: o arquivo original, intacto
    return b'<?xml version="1.0" encoding="UTF-8"?>\n' + ET.tostring(root, encoding="utf-8"), True


def clean_image(data: bytes, ext: str = "") -> tuple[bytes | None, str]:
    """Imagem pronta para gravar: SVG sem código (``"svg"``; ``None`` se não der) e foto sem GPS/câmera/data/
    comentários, sem recompactar (``"meta"`` quando havia algo para tirar). ``""`` = nada mudou."""
    if ext == ".svg" or _is_svg(data):
        cleaned, changed = _clean_svg(data)
        if cleaned is None:
            return None, "svg_removed"
        return cleaned, ("svg" if changed else "")
    from .anonymize import strip_image_metadata

    out = strip_image_metadata(data)
    return out, ("meta" if out != data else "")


# --------------------------------------------------------------------------- #
# Normalização das imagens produzidas por qualquer motor
# --------------------------------------------------------------------------- #
_IMAGE_MAGIC = (b"\x89PNG", b"\xff\xd8\xff", b"GIF8", b"BM", b"II*\x00", b"MM\x00*", b"RIFF", b"\x00\x00\x01\x00")


def looks_like_image(data: bytes) -> bool:
    """Começo de arquivo de imagem (PNG, JPEG, GIF, BMP, TIFF, WebP, ICO) ou SVG."""
    if data.startswith(_IMAGE_MAGIC):
        return not data.startswith(b"RIFF") or data[8:12] == b"WEBP"
    head = data[:512].lstrip().lower()
    return head.startswith(b"<svg") or (head.startswith(b"<?xml") and b"<svg" in head)


def html_images_to_markdown(md: str) -> str:
    """<img src="arquivo local"> (o Pandoc escreve assim as imagens com tamanho) vira ![alt](arquivo), para o
    Markinho tratar como as outras: copiar para a pasta de imagens, embutir ou tirar. Endereços da web ficam."""
    def repl(m: re.Match) -> str:
        attrs = {a.group(1).lower(): a.group(2) if a.group(2) is not None else a.group(3)
                 for a in _ATTR_RE.finditer(m.group(0))}
        src = (attrs.get("src") or "").strip()
        if not src or re.match(r"^[a-z][a-z0-9+.-]*:(?!\\)", src, re.I) and not src.lower().startswith("data:"):
            return m.group(0)
        alt = (attrs.get("alt") or "").replace("]", "").replace("[", "")
        return f"![{alt}]({src})" if " " not in src else f"![{alt}](<{src}>)"

    return _HTML_IMG_RE.sub(repl, md)


def absorb_images(md: str, sink: AssetSink, base_dirs: Sequence[Path] = ()) -> str:
    """Transforma imagens embutidas (data URI) e arquivos locais em ativos do `sink`.

    Assim, a saída de Docling, Marker, Pandoc, MarkItDown etc. passa a se comportar
    como a do motor nativo, e o usuário escolhe pasta/base64/nenhuma do mesmo jeito.
    """
    def repl(m: re.Match) -> str:
        alt, src = m.group(1), m.group(2)
        if src in sink.files:
            return m.group(0)
        dm = _DATA_RE.match(src)
        if dm:
            try:
                data = base64.b64decode(dm.group(2))
            except ValueError:
                return m.group(0)
            ext = mimetypes.guess_extension(dm.group(1)) or ".png"
            return sink.add(data, ext, alt) or m.group(0)
        if re.match(r"^[a-z]+://", src, re.I):
            return m.group(0)
        for base in roots:
            p = Path(src) if Path(src).is_absolute() else base / src
            try:
                real = p.resolve()
                # só imagens da pasta do documento (ou da pasta temporária do motor): um link no texto não traz
                # outro arquivo do computador para o resultado (auditoria PYA, 09/12/2026)
                if not any(real.is_relative_to(r) for r in roots):
                    continue
                if real.is_file() and real.stat().st_size < 50_000_000:
                    data = real.read_bytes()
                    if looks_like_image(data):
                        return sink.add(data, real.suffix or ".png", alt) or m.group(0)
            except (OSError, ValueError):
                continue
        return m.group(0)

    roots = []
    for b in base_dirs:
        try:
            roots.append(Path(b).resolve())
        except (OSError, ValueError):
            continue

    return _IMG_RE.sub(repl, md)


def render_images(md: str, files: dict[str, bytes], mode: str) -> str:
    """Aplica o modo de saída às referências de imagem conhecidas."""
    if mode == "folder" or (mode == "base64" and not files):
        return md

    def repl(m: re.Match) -> str:
        alt, src = m.group(1), m.group(2)
        if mode == "none":
            return f"*[Imagem: {alt}]*" if alt and not alt.lower().startswith("imagem") else ""
        if src not in files:
            return m.group(0)
        mime = mimetypes.guess_type(src)[0] or "image/png"
        return f"![{alt}](data:{mime};base64,{base64.b64encode(files[src]).decode()})"

    return _IMG_RE.sub(repl, md)


def referenced_assets(md: str, files: dict[str, bytes]) -> dict[str, bytes]:
    refs = {m.group(2) for m in _IMG_RE.finditer(md)}
    embeds = set(re.findall(r"!\[\[([^\]|]+)", md))          # formato Obsidian ![[arquivo.png]]
    return {k: v for k, v in files.items() if k in refs or Path(k).name in embeds}


def write_assets(md: str, files: dict[str, bytes], target_dir: Path) -> int:
    """Grava as imagens referenciadas por `md` em `target_dir`. Devolve quantas."""
    n = 0
    for rel, data in referenced_assets(md, files).items():
        dest = Path(target_dir) / rel
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_bytes(data)
        n += 1
    return n


def set_alt_texts(md: str, alts: dict[str, str]) -> str:
    """Troca o texto alternativo das imagens (ex.: descrições geradas por IA)."""
    def repl(m: re.Match) -> str:
        src = m.group(2)
        if src in alts and alts[src]:
            return f"![{_alt(alts[src])}]({src})"
        return m.group(0)

    return _IMG_RE.sub(repl, md)


# --------------------------------------------------------------------------- #
# Tabelas com células mescladas -> HTML
# --------------------------------------------------------------------------- #
def html_table(rows: list[list[tuple[str, int, int]]], header: bool = True) -> str:
    """rows: lista de linhas; cada célula = (texto, rowspan, colspan). Células cobertas
    por uma mesclagem não aparecem na lista (como no HTML)."""
    out = ["<table>"]
    for i, row in enumerate(rows):
        tag = "th" if header and i == 0 else "td"
        cells = []
        for text, rs, cs in row:
            attrs = (f' rowspan="{rs}"' if rs > 1 else "") + (f' colspan="{cs}"' if cs > 1 else "")
            body = html.escape((text or "").strip()).replace("\n", "<br>")
            cells.append(f"<{tag}{attrs}>{body}</{tag}>")
        out.append("  <tr>" + "".join(cells) + "</tr>")
    out.append("</table>")
    return "\n".join(out)


def has_merges(rows: list[list[tuple[str, int, int]]]) -> bool:
    return any(rs > 1 or cs > 1 for row in rows for _, rs, cs in row)


def spans_from_grid(grid: list[list[str | None]], merges: list[tuple[int, int, int, int]]) -> list[list[tuple[str, int, int]]]:
    """Monta as linhas com rowspan/colspan a partir de uma grade e de uma lista de
    mesclagens (linha0, col0, linha1, col1), índices base 0 e inclusivos."""
    covered: set[tuple[int, int]] = set()
    origin: dict[tuple[int, int], tuple[int, int]] = {}
    for r0, c0, r1, c1 in merges:
        origin[(r0, c0)] = (r1 - r0 + 1, c1 - c0 + 1)
        for r in range(r0, r1 + 1):
            for c in range(c0, c1 + 1):
                if (r, c) != (r0, c0):
                    covered.add((r, c))
    rows = []
    for r, line in enumerate(grid):
        row = []
        for c, val in enumerate(line):
            if (r, c) in covered:
                continue
            rs, cs = origin.get((r, c), (1, 1))
            row.append(("" if val is None else str(val), rs, cs))
        rows.append(row)
    return rows
