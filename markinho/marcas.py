# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 dontstopbelieve — Markinho
"""Marca d'água e anexos dentro do PDF: o que some calado do resultado e a pessoa precisa saber.

* :func:`watermarks` — texto grande, claro e/ou girado por cima da página (“MINUTA”, “CONFIDENCIAL”,
  “RASCUNHO”, “CÓPIA”). O leitor tira esse texto (girado não entra), e o resultado parecia a versão final.
  Escolha: ``aviso`` (padrão: só avisa) ou ``topo`` (uma linha no começo: “> Marca d'água no original: MINUTA”).
* :func:`attachments` — arquivos guardados dentro do PDF (procuração, planilha anexa…). Não eram convertidos nem
  avisados. Escolha: ``fora`` (padrão: só avisa) ou ``converter`` (cada anexo convertido entra no fim, numa seção
  própria; anexos de anexos não). Limites de tamanho e só formatos que o Markinho lê.
"""
from __future__ import annotations

import statistics
from dataclasses import dataclass, field
from pathlib import Path

WM_MODES = ("aviso", "topo")
AT_MODES = ("fora", "converter")
MAX_ATTACHMENT = 50 * 1024 * 1024
MAX_ATTACHMENTS = 20


@dataclass
class Watermark:
    text: str
    pages: list[int] = field(default_factory=list)


@dataclass
class Attachment:
    name: str
    size: int
    data: bytes = b""


def _lightness(color) -> float | None:
    from .tarja import _lightness as lt

    return lt(color)


def _size(c) -> float:
    """Tamanho da letra. Girada, a caixa dela mede a largura da letra (o “I” de 70 pt dava 19): usa o maior lado."""
    size = float(c.get("size") or 0)
    m = c.get("matrix")
    if m and len(m) == 6 and (abs(m[1]) > 0.05 or abs(m[2]) > 0.05):
        size = max(size, float(c.get("x1", 0) - c.get("x0", 0)), float(c.get("bottom", 0) - c.get("top", 0)))
    return size


def _diagonal(c) -> bool:
    """Letra na diagonal (20° a 70°, ou o mesmo do outro lado): rótulo girado 90° na lateral não conta."""
    import math

    m = c.get("matrix")
    if not m or len(m) != 6 or (m[0] == 0 and m[1] == 0):
        return False
    ang = abs(math.degrees(math.atan2(m[1], m[0]))) % 180
    ang = min(ang, 180 - ang)
    return 20 <= ang <= 70


def watermarks(path) -> list[Watermark]:
    """Textos de marca d'água do PDF, com as páginas. Conta: letra girada (na diagonal) ou ≥ 3× o tamanho comum,
    em cor clara ou girada, formando palavra de 3+ letras."""
    from .pdfreader import open_pdf

    found: dict[str, list[int]] = {}
    try:
        with open_pdf(path) as pdf:
            for page in pdf.pages[:200]:
                chars = page.chars
                if not chars:
                    continue
                normal = statistics.median(_size(c) or 10 for c in chars)
                cand = []
                for c in chars:
                    size = _size(c)
                    big = size >= 3 * normal and size >= 24
                    huge_faint = size >= 48 and size >= 4 * normal and (_lightness(c.get("non_stroking_color")) or 0) >= 0.8
                    if (_diagonal(c) and big) or huge_faint:
                        cand.append(c)
                if not cand:
                    continue
                text = " ".join("".join(c["text"] for c in cand).split())
                if sum(ch.isalpha() for ch in text) >= 3 and len(text) <= 80:
                    pages = found.setdefault(text, [])
                    pages.append(page.page_number)
    except Exception:  # noqa: BLE001 - nunca derruba a conversão
        return []
    return [Watermark(t, p) for t, p in found.items()]


def attachments(path) -> list[Attachment]:
    """Arquivos guardados dentro do PDF (anexos do documento e das anotações “clipe”)."""
    try:
        import pypdf

        reader = pypdf.PdfReader(str(path))
        out = []
        for name, blobs in (reader.attachments or {}).items():
            for data in blobs[:1]:
                out.append(Attachment(str(name), len(data), data if len(data) <= MAX_ATTACHMENT else b""))
                if len(out) >= MAX_ATTACHMENTS:
                    return out
        return out
    except Exception:  # noqa: BLE001
        return []


def _safe_name(name: str) -> str:
    import re

    base = Path(name.replace("\\", "/")).name or "anexo"
    return re.sub(r"[^\w.\- ]", "_", base)[:120]


def convert_attachments(items: list[Attachment], engine: str = "auto") -> list[tuple[str, str]]:
    """Converte cada anexo (numa pasta temporária, apagada no fim). Anexo grande, de formato que o Markinho não lê
    ou com erro: entra só o aviso. Anexos de anexos não são abertos."""
    import tempfile

    from .core import convert, supported_extensions
    from .i18n import tr
    from .postprocess import OutputOptions

    exts = set(supported_extensions())
    out: list[tuple[str, str]] = []
    with tempfile.TemporaryDirectory(prefix="markinho_anexo_") as tmp:
        for it in items:
            name = _safe_name(it.name)
            if not it.data:
                out.append((name, tr("_Anexo grande demais para converter ({0} bytes)._").format(it.size)))
                continue
            if Path(name).suffix.lower() not in exts:
                out.append((name, tr("_Formato de anexo que o Markinho não lê._")))
                continue
            p = Path(tmp) / name
            p.write_bytes(it.data)
            try:
                r = convert(p, engine, None, None, OutputOptions(images="none", attachments="fora",
                                                                 coverage=False))
                out.append((name, r.markdown.strip()))
            except Exception as exc:  # noqa: BLE001
                out.append((name, tr("_Não foi possível converter: {0}_").format(exc)))
    return out


def apply(md: str, wms: list[Watermark], wm_mode: str, converted: list[tuple[str, str]] | None) -> str:
    from .i18n import tr

    if wms and wm_mode == "topo":
        line = "> " + tr("Marca d'água no original: {0}").format("; ".join(w.text for w in wms))
        md = line + "\n\n" + md
    if converted:
        parts = [md.rstrip("\n")]
        for name, body in converted:
            parts.append(f"## {tr('Anexo: {0}').format(name)}\n\n{body}")
        md = "\n\n".join(parts) + "\n"
    return md


def summary_wm(wms: list[Watermark]) -> str:
    from .i18n import tr

    if not wms:
        return ""
    w = wms[0]
    pages = ", ".join(str(p) for p in w.pages[:8]) + ("…" if len(w.pages) > 8 else "")
    where = tr("página {0}").format(pages) if len(w.pages) == 1 else tr("páginas {0}").format(pages)
    return tr("Marca d'água no original: “{0}” ({1}) — não aparece no texto").format(w.text, where)


def summary_at(items: list[Attachment]) -> str:
    from .i18n import tr

    if not items:
        return ""
    names = ", ".join(_safe_name(i.name) for i in items[:6]) + ("…" if len(items) > 6 else "")
    from .i18n import plural

    return plural(len(items), tr("O PDF tem 1 anexo guardado dentro dele: {1}"),
                  tr("O PDF tem {0} anexos guardados dentro dele: {1}")).replace("{1}", names)
