# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 dontstopbelieve — Markinho
"""PDF cortado no meio (download interrompido, cópia incompleta): salva as páginas que ainda estão inteiras.

Um PDF guarda o índice (páginas, tabela de objetos) no FIM do arquivo; cortado, nenhum leitor consegue abri-lo. Aqui
procuramos os objetos que terminaram direito (``N G obj … endobj``), ficamos com as páginas cujo conteúdo e recursos
(fontes, imagens) estão todos presentes e montamos um índice novo apontando só para elas. O arquivo original não é
tocado: devolvemos o PDF recuperado numa cópia temporária."""
from __future__ import annotations

import re
from pathlib import Path

_OBJ = re.compile(rb"(?<![0-9])(\d{1,7})[ \t\r\n]+(\d{1,5})[ \t\r\n]+obj\b")
_REF = re.compile(rb"(\d{1,7})[ \t\r\n]+\d{1,5}[ \t\r\n]+R\b")
_PAGE = re.compile(rb"/Type\s*/Page(?![A-Za-z])")
_PARENT = re.compile(rb"/Parent\s+\d{1,7}\s+\d{1,5}\s+R")
_MAX_BYTES = 512 * 1024 * 1024


def _objects(data: bytes) -> dict[int, bytes]:
    """Número do objeto → texto dele (do ``obj`` ao ``endobj``), só dos que terminaram."""
    found: dict[int, bytes] = {}
    pos = 0
    while True:
        m = _OBJ.search(data, pos)
        if not m:
            break
        end = data.find(b"endobj", m.end())
        if end < 0:
            break                                   # o último, cortado no meio
        nxt = _OBJ.search(data, m.end())
        if nxt and nxt.start() < end and b"stream" not in data[m.end():nxt.start()]:
            pos = m.end()                           # “obj” solto dentro de outro texto: ignora
            continue
        found[int(m.group(1))] = data[m.start():end + 6]
        pos = end + 6
    return found


def _head(body: bytes) -> bytes:
    """A parte do objeto antes do fluxo binário (onde ficam as referências)."""
    i = body.find(b"stream")
    return body if i < 0 else body[:i]


def _closure(num: int, objs: dict[int, bytes], seen: set[int]) -> bool:
    """O objeto e tudo que ele cita (menos o pai) existem?"""
    stack = [num]
    while stack:
        n = stack.pop()
        if n in seen:
            continue
        body = objs.get(n)
        if body is None:
            return False
        seen.add(n)
        head = _PARENT.sub(b"", _head(body))
        stack.extend(int(r) for r in _REF.findall(head))
    return True


def recover(path: str | Path, dest: Path) -> tuple[Path, int] | None:
    """Grava em ``dest`` um PDF só com as páginas inteiras de ``path``. Devolve (arquivo, nº de páginas) ou None."""
    path = Path(path)
    try:
        if path.stat().st_size > _MAX_BYTES:
            return None
        data = path.read_bytes()
    except OSError:
        return None
    if not data.startswith(b"%PDF"):
        return None
    objs = _objects(data)
    pages = [n for n, body in objs.items() if _PAGE.search(_head(body))]
    keep: list[int] = []
    needed: set[int] = set()
    for n in sorted(pages):
        seen: set[int] = set()
        if b"/Contents" in objs[n] and _closure(n, objs, seen):
            keep.append(n)
            needed |= seen
    if not keep:
        return None
    new_pages = max(objs) + 1
    new_root = new_pages + 1
    out = bytearray(b"%PDF-1.4\n%\xe2\xe3\xcf\xd3\n")
    for n in sorted(needed):
        body = objs[n]
        if n in keep:
            cut = body.find(b"stream")
            head = body if cut < 0 else body[:cut]
            head = _PARENT.sub(b"/Parent %d 0 R" % new_pages, head)
            if b"/Parent" not in head:
                head = head.replace(b"/Type", b"/Parent %d 0 R /Type" % new_pages, 1)
            body = head + (b"" if cut < 0 else body[cut:])
        out += body + b"\n"
    kids = b" ".join(b"%d 0 R" % n for n in keep)
    out += b"%d 0 obj\n<< /Type /Pages /Kids [%s] /Count %d >>\nendobj\n" % (new_pages, kids, len(keep))
    out += b"%d 0 obj\n<< /Type /Catalog /Pages %d 0 R >>\nendobj\n" % (new_root, new_pages)
    out += b"trailer\n<< /Root %d 0 R /Size %d >>\nstartxref\n0\n%%%%EOF\n" % (new_root, new_root + 1)
    dest.write_bytes(bytes(out))
    return dest, len(keep)
