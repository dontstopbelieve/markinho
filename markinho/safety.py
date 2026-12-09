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
import zipfile
from pathlib import Path

MAX_TOTAL_UNCOMPRESSED = 2 * 1024 ** 3     # 2 GB somando tudo o que há no pacote
MAX_ENTRY = 512 * 1024 ** 2                # 512 MB por parte
MAX_RATIO = 250                            # expansão suspeita (texto comum fica < 20×)
MAX_ENTRIES = 50_000
MAX_PAGE_PIXELS = 40_000_000               # ~ A3 a 300 dpi; uma A4 a 300 dpi tem 8,7 milhões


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
