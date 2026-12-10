# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 dontstopbelieve — Markinho
"""Documentos com controle de versão: alterações controladas e versões guardadas dentro do arquivo.

O resultado mostra sempre **o documento com as alterações aceitas** (o que o Word mostra no modo “Simples”):
o texto incluído entra, o excluído fica de fora. Aqui:

* :func:`rtf_without_deleted` tira do RTF os trechos marcados como excluídos (``{\\deleted …}``) antes do
  AnyDoc ler — sem isso o excluído saía colado no incluído (“DEZ_MILVINTE_MIL”), trocando, por exemplo, o valor de
  um contrato;
* :func:`notes` diz o que a pessoa precisa saber: quantas alterações pendentes havia (Word, OpenDocument), que o
  ``.doc`` antigo tem alterações controladas (o leitor não separa: confira) e que o PDF foi salvo mais de uma vez
  (as versões anteriores continuam dentro do arquivo).
"""
from __future__ import annotations

import re
import struct
import zipfile
from pathlib import Path


# --------------------------------------------------------------------------- #
# RTF: tirar os trechos excluídos
# --------------------------------------------------------------------------- #
_DELETED = re.compile(rb"\{\\deleted(?![a-z])")


def rtf_without_deleted(data: bytes) -> tuple[bytes, int]:
    """O RTF sem os grupos ``{\\deleted …}`` (texto excluído com alterações controladas). Devolve (rtf, quantos)."""
    out = bytearray()
    pos = 0
    n = 0
    for m in _DELETED.finditer(data):
        if m.start() < pos:
            continue
        depth = 0
        i = m.start()
        while i < len(data):
            c = data[i]
            if c == 0x5C:                                   # \ : pula o caractere escapado (\{ \} \\)
                i += 2
                continue
            if c == 0x7B:
                depth += 1
            elif c == 0x7D:
                depth -= 1
                if depth == 0:
                    break
            i += 1
        if depth != 0:                                      # grupo sem fim: deixa como está
            break
        out += data[pos:m.start()]
        pos = i + 1
        n += 1
    out += data[pos:]
    return bytes(out), n


# --------------------------------------------------------------------------- #
# Quantas alterações / versões
# --------------------------------------------------------------------------- #
_W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"


def docx_revisions(path: Path) -> tuple[int, int]:
    """(incluídos, excluídos) pendentes no Word (.docx)."""
    from xml.etree import ElementTree as ET

    from .safety import read_zip_member

    with zipfile.ZipFile(path) as zf:
        root = ET.fromstring(read_zip_member(zf, "word/document.xml"))
    ins = sum(1 for _ in root.iterfind(f".//{_W}ins")) + sum(1 for _ in root.iterfind(f".//{_W}moveTo"))
    dels = sum(1 for _ in root.iterfind(f".//{_W}del")) + sum(1 for _ in root.iterfind(f".//{_W}moveFrom"))
    return ins, dels


def odf_revisions(path: Path) -> int:
    from xml.etree import ElementTree as ET

    from .safety import read_zip_member

    with zipfile.ZipFile(path) as zf:
        root = ET.fromstring(read_zip_member(zf, "content.xml"))
    return sum(1 for _ in root.iterfind(".//{*}changed-region"))


def doc_has_revisions(path: Path) -> bool:
    """O ``.doc`` antigo (Word 97–2003) tem alterações controladas: a tabela de autores de revisão (SttbfRMark,
    par 51 do FibRgFcLcb97) só existe quando há revisões."""
    import olefile

    with olefile.OleFileIO(str(path)) as ole:
        if not ole.exists("WordDocument"):
            return False
        wd = ole.openstream("WordDocument").read(4096)
    pos = 32
    csw = struct.unpack_from("<H", wd, pos)[0]
    pos += 2 + csw * 2
    cslw = struct.unpack_from("<H", wd, pos)[0]
    pos += 2 + cslw * 4
    n = struct.unpack_from("<H", wd, pos)[0]
    if n <= 51 or pos + 2 + 8 * 52 > len(wd):
        return False
    _fc, lcb = struct.unpack_from("<II", wd, pos + 2 + 8 * 51)
    return lcb > 0


def pdf_saves(path: Path) -> int:
    """Quantas vezes o PDF foi salvo por cima (atualização incremental). O PDF “linearizado” (para web) tem uma
    seção a mais de nascença: não conta."""
    with open(path, "rb") as fh:
        data = fh.read(64 * 1024 * 1024)
    n = len(re.findall(rb"startxref\s+\d+\s+%%EOF", data))
    if b"/Linearized" in data[:2048]:
        n -= 1
    return max(n, 1)


def notes(path: Path) -> list[str]:
    """Avisos (só informação) sobre versões e alterações do original. Nunca derruba a conversão."""
    from .i18n import tr

    suffix = Path(path).suffix.lower()
    out: list[str] = []
    try:
        if suffix in (".docx", ".docm"):
            ins, dels = docx_revisions(path)
            if ins or dels:
                out.append(tr("O Word tem alterações controladas pendentes (inclusões: {0}; exclusões: {1}): o "
                              "resultado mostra o texto com as alterações aceitas.").format(ins, dels))
        elif suffix in (".odt", ".ods", ".odp"):
            n = odf_revisions(path)
            if n:
                out.append(tr("O documento tem alterações controladas pendentes ({0}): o resultado mostra o texto "
                              "com as alterações aceitas.").format(n))
        elif suffix == ".doc":
            if doc_has_revisions(path):
                out.append(tr("Este .doc antigo tem alterações controladas e o leitor não separa o que foi incluído "
                              "do que foi excluído: o texto excluído pode aparecer junto. Confira, ou abra no Word, "
                              "aceite ou rejeite as alterações e salve como .docx."))
        elif suffix == ".rtf":
            with open(path, "rb") as fh:
                n = len(_DELETED.findall(fh.read(64 * 1024 * 1024)))
            if n:
                out.append(tr("O RTF tem alterações controladas (trechos excluídos: {0}): o que foi excluído ficou de "
                              "fora e o resultado mostra o texto com as alterações aceitas.").format(n))
        elif suffix == ".pdf":
            n = pdf_saves(path)
            if n > 1:
                out.append(tr("Este PDF guarda {0} versões (foi alterado e salvo por cima): as anteriores continuam "
                              "dentro do arquivo. O resultado mostra a última; se for compartilhar o PDF, as anteriores "
                              "vão junto.").format(n))
    except Exception:  # noqa: BLE001
        return out
    return out
