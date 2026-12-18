# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 dontstopbelieve — Markinho
"""Proteções contra arquivos maliciosos ou defeituosos (vindos de e-mail, downloads…).

* ZIP-bomba: documentos do Office, OpenDocument, EPUB e ZIP são pacotes compactados; um pacote
  pequeno pode se expandir para dezenas de GB e esgotar a memória. Conferimos o índice do pacote
  antes de abrir e lemos cada parte com limite.
* Páginas gigantes de PDF: a imagem para OCR tem um limite de pixels.
"""
from __future__ import annotations

from .i18n import tr

import math
import re
import zipfile
from pathlib import Path

MAX_TOTAL_UNCOMPRESSED = 2 * 1024 ** 3     # 2 GB somando tudo o que há no pacote
MAX_ENTRY = 512 * 1024 ** 2                # 512 MB por parte
MAX_RATIO = 250                            # expansão suspeita (texto comum fica < 20×)
MAX_ENTRIES = 50_000
MAX_PAGE_PIXELS = 40_000_000               # ~ A3 a 300 dpi; uma A4 a 300 dpi tem 8,7 milhões
MAX_IMAGE_PIXELS = 100_000_000            # imagem solta: 10.000 × 10.000 pontos (uma foto de celular tem ~12 milhões)


class UnsafeFileError(Exception):
    """O arquivo parece malicioso ou grande demais para abrir com segurança."""


def _gb(n: int) -> str:
    return f"{n / 1024 ** 3:.1f} GB"


def check_zip(path: str | Path) -> None:
    """Recusa pacotes compactados que se expandiriam demais. Não faz nada se não for ZIP."""
    path = Path(path)
    try:
        if not zipfile.is_zipfile(path):
            return
        with zipfile.ZipFile(path) as zf:
            infos = zf.infolist()
    except (OSError, zipfile.BadZipFile):
        return                                   # o conversor mostra o erro de leitura normal
    if len(infos) > MAX_ENTRIES:
        raise UnsafeFileError(tr('o pacote tem {0} arquivos internos (suspeito)').format(len(infos)))
    total = 0
    for info in infos:
        total += info.file_size
        if info.file_size > MAX_ENTRY:
            raise UnsafeFileError(tr('uma parte interna teria {0} ao descompactar').format(_gb(info.file_size)))
        if info.compress_size and info.file_size > 10 * 1024 ** 2 \
                and info.file_size / info.compress_size > MAX_RATIO:
            raise UnsafeFileError(tr("compressão anormal (possível “bomba de compressão”)"))
    if total > MAX_TOTAL_UNCOMPRESSED:
        raise UnsafeFileError(tr('o conteúdo descompactado teria {0} (possível “bomba de compressão”)').format(_gb(total)))


def read_zip_member(zf: zipfile.ZipFile, name, limit: int = MAX_ENTRY) -> bytes:
    """Lê uma parte do pacote sem passar de `limit` bytes, mesmo que o índice minta o tamanho."""
    with zf.open(name) as fh:
        data = fh.read(limit + 1)
    if len(data) > limit:
        raise UnsafeFileError(tr("uma parte interna do pacote é grande demais"))
    return data


def open_image_checked(path):
    """Abre uma imagem conferindo o tamanho antes de carregar os pontos: imagem gigante (de propósito ou não) travaria
    o computador. Passou de ``MAX_IMAGE_PIXELS``: erro com mensagem clara (código ``arquivo_recusado_seguranca``)."""
    from PIL import Image

    from .errors import CodedError

    def too_big(w: int | None = None, h: int | None = None) -> CodedError:
        size = tr("{0} × {1} pontos").format(f"{w:,}".replace(",", "."), f"{h:,}".replace(",", ".")) if w else \
            tr("muitos milhões de pontos")
        return CodedError("arquivo_recusado_seguranca", tr(
            "Imagem grande demais para abrir com segurança ({0}). O limite é de 100 milhões de pontos (10.000 × "
            "10.000), para não travar o computador. Diminua a imagem num editor (por exemplo, para a metade da "
            "largura) e converta de novo.").format(size))

    try:
        im = Image.open(path)
    except Image.DecompressionBombError as exc:
        raise too_big() from exc
    w, h = im.size
    if w * h > MAX_IMAGE_PIXELS:
        im.close()
        raise too_big(w, h)
    return im


def safe_resolution(width_pt: float, height_pt: float, wanted: float) -> float:
    """Resolução (dpi) para renderizar uma página sem passar de MAX_PAGE_PIXELS."""
    area = max(width_pt, 1.0) * max(height_pt, 1.0) / (72.0 * 72.0)      # polegadas²
    limit = math.sqrt(MAX_PAGE_PIXELS / area)
    return max(10.0, min(float(wanted), limit))


# Word/Excel/PowerPoint “Strict” (ISO 29500 estrito): mesmas peças, outros endereços de nome (namespaces).
# As bibliotecas só conhecem o formato comum; traduzimos os endereços na memória, sem mexer no arquivo.
_STRICT_NS = [(b"http://purl.oclc.org/ooxml/" + a, b"http://schemas.openxmlformats.org/" + b) for a, b in (
    (b"officeDocument/relationships/extendedProperties", b"officeDocument/2006/relationships/extended-properties"),
    (b"officeDocument/relationships/customProperties", b"officeDocument/2006/relationships/custom-properties"),
    (b"officeDocument/relationships", b"officeDocument/2006/relationships"),
    (b"officeDocument/extendedProperties", b"officeDocument/2006/extended-properties"),
    (b"officeDocument/customProperties", b"officeDocument/2006/custom-properties"),
    (b"officeDocument/", b"officeDocument/2006/"),
    (b"wordprocessingml/main", b"wordprocessingml/2006/main"),
    (b"spreadsheetml/main", b"spreadsheetml/2006/main"),
    (b"presentationml/main", b"presentationml/2006/main"),
    (b"drawingml/", b"drawingml/2006/"),
)]
_STRICT_CACHE: dict = {}


def is_strict_ooxml(path: str | Path) -> bool:
    """Arquivo do Office salvo como “Strict Open XML”."""
    try:
        with zipfile.ZipFile(path) as zf:
            return b"purl.oclc.org/ooxml" in read_zip_member(zf, "_rels/.rels", 1024 * 1024)
    except (OSError, KeyError, zipfile.BadZipFile, UnsafeFileError):
        return False


def ooxml_source(path: str | Path):
    """O caminho de sempre, ou (Strict) uma cópia na memória com os endereços do formato comum.

    Serve para python-docx, openpyxl, python-pptx e zipfile, que aceitam caminho ou arquivo na memória.
    """
    import io

    path = Path(path)
    if not is_strict_ooxml(path):
        return str(path)
    st = path.stat()
    key = (str(path.resolve()), st.st_mtime_ns, st.st_size)
    data = _STRICT_CACHE.get(key)
    if data is None:
        check_zip(path)
        buf = io.BytesIO()
        with zipfile.ZipFile(path) as src, zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as dst:
            for info in src.infolist():
                part = read_zip_member(src, info)
                if info.filename.lower().endswith((".xml", ".rels")):
                    for old, new in _STRICT_NS:
                        part = part.replace(old, new)
                dst.writestr(info.filename, part)
        data = buf.getvalue()
        _STRICT_CACHE.clear()                      # guarda só o último (vários passos leem o mesmo arquivo)
        _STRICT_CACHE[key] = data
    return io.BytesIO(data)


_QUIET = False


def onnx_no_telemetry() -> bool:
    """Desliga os eventos de telemetria do ONNX Runtime (as versões novas trazem um envio para a Microsoft).
    O principal é ORT_DISABLE_TELEMETRY=1, posto em markinho/__init__.py antes de qualquer importação; isto é a
    segunda trava, chamada antes de qualquer modelo rodar (PP-OCR, tabelas, Docling). Sem o pacote, não faz nada."""
    global _QUIET
    import os

    os.environ["ORT_DISABLE_TELEMETRY"] = "1"
    if _QUIET:
        return True
    import importlib.util

    if importlib.util.find_spec("onnxruntime") is None:
        return False
    import onnxruntime as ort

    off = getattr(ort, "disable_telemetry_events", None)
    if off is not None:
        off()
    _QUIET = True
    return True


# --------------------------------------------------------------------------- links disfarçados (golpe do login falso)
_MD_LINK = re.compile(r"\[([^\]\n]{1,300})\]\((https?://[^\s)]{1,2000})\)", re.I)
_DOMAIN_IN_TEXT = re.compile(r"(?:https?://)?((?:[a-z0-9-]{1,63}\.)+[a-z]{2,24})\b", re.I)
_SECOND_LEVEL = {"com", "gov", "org", "net", "edu", "jus", "leg", "mp", "mil", "art", "adv", "eng", "med", "co", "ac"}


def _base_domain(host: str) -> str:
    """Domínio que manda no endereço: banco.com.br, exemplo.org (sem www., sem subdomínios)."""
    parts = [p for p in host.lower().strip(".").split(".") if p]
    if len(parts) >= 3 and len(parts[-1]) == 2 and parts[-2] in _SECOND_LEVEL:
        return ".".join(parts[-3:])
    return ".".join(parts[-2:])


def deceptive_links(md: str, limit: int = 20) -> list[tuple[str, str]]:
    """Links cujo texto mostra um site e cujo endereço leva a outro — o “clique aqui: www.seubanco.com.br” que abre
    uma página falsa de login. Devolve (texto, endereço) de cada um (no máximo ``limit``)."""
    from urllib.parse import urlsplit

    out: list[tuple[str, str]] = []
    for m in _MD_LINK.finditer(md):
        text, url = m.group(1), m.group(2)
        shown = _DOMAIN_IN_TEXT.search(text)
        if not shown or "@" in text:
            continue
        try:
            host = urlsplit(url).hostname or ""
        except ValueError:
            continue
        if host and _base_domain(shown.group(1)) != _base_domain(host):
            out.append((text.strip(), url))
            if len(out) >= limit:
                break
    return out


def refuse_same_file(source: str | Path, target: str | Path) -> None:
    """A saída nunca pode ser o próprio arquivo de entrada (gravar por cima destruiria o original)."""
    from .errors import CodedError

    try:
        same = Path(source).resolve() == Path(target).resolve()
    except OSError:
        same = False
    if same:
        raise CodedError("saida_invalida", tr("A saída seria o próprio arquivo de entrada ({0}). Escolha outro nome ou "
                                              "outra pasta.").format(Path(source).name))
