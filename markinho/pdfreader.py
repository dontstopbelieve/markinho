# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 dontstopbelieve — Markinho
"""Quem lê o PDF por dentro: dois “motores” atrás da mesma porta.

O resto do programa (pdf.py, pdfmath.py, coverage.py, injection.py) pede as páginas a ``open_pdf`` e recebe páginas
do pdfplumber de sempre: ``chars``, ``rects``, ``lines``, ``curves``, ``images``, ``extract_words``, ``find_tables``,
``crop``… O que muda é só quem descobre as letras e os desenhos da página:

* ``pdfminer`` (padrão): o leitor de sempre, escrito em Python.
* ``pdfium``: o PDFium (o mesmo que desenha as páginas no programa, licença BSD/Apache), bem mais rápido. Cada letra
  sai no mesmo formato do pdfminer (caixa pela linha de base e pela descida da fonte, tamanho, cor, matriz), e as
  ferramentas do pdfplumber (palavras, tabelas, recortes) continuam as mesmas.

Escolha: ``MARKINHO_PDF_READER=pdfium`` (experiência; o padrão continua o pdfminer até as medições mostrarem ganho).
"""
from __future__ import annotations

import ctypes
import os
import re
import threading
from pathlib import Path
from typing import Any

READERS = ("pdfminer", "pdfium")


def reader_name(reader: str | None = None) -> str:
    r = (reader or os.environ.get("MARKINHO_PDF_READER") or "pdfminer").strip().lower()
    return r if r in READERS else "pdfminer"


# Leitura reaproveitada: a conversão, a nota de cobertura e o alerta abrem o mesmo PDF; a 2ª e a 3ª vez usam o
# que a 1ª leu. Fica por tarefa (thread: conversões em paralelo não se misturam), só do último documento, com teto
# de letras (PDF enorme não fica na memória; guardadas em colunas compactas, ~130 bytes por letra) e é esquecida no fim de cada conversão (``forget``).
_LOCAL = threading.local()
CACHE_MAX_CHARS = 4_000_000


RECENT_PAGES = 6        # páginas com as letras ainda soltas na memória, por leitura (as mais antigas são soltas)


def _touch(page) -> None:
    """Cada página lida guarda ~2 MB de letras (``_objects``); um PDF de 600 páginas chegava a ~3 GB. As passadas
    (conversão, cobertura, alerta de IA, tarja…) andam página por página: só as últimas ficam na memória, e se uma
    página solta for pedida de novo ela é lida outra vez (ou vem do cache de letras, que tem teto)."""
    from collections import deque

    q = page.pdf.__dict__.setdefault("_markinho_recent", deque())
    if page in q:
        return
    q.append(page)
    while len(q) > RECENT_PAGES:
        q.popleft().flush_cache()


def _doc_key(path, reader: str) -> tuple | None:
    try:
        st = os.stat(path)
    except OSError:
        return None
    return (os.path.abspath(str(path)), st.st_mtime_ns, st.st_size, reader)


def _exato(v):
    t = type(v)
    if t is float:
        return (t, v.hex())
    if t is tuple:
        return (t, repr(v))
    return (t, v)


def _pack_chars(chars: list[dict]):
    """Letras da página em colunas compactas (~130 bytes por letra, contra ~1,4 KB do dicionário solto).
    Coluna com poucos valores diferentes (fonte, cor, tamanho, texto…) guarda só o número do valor; coluna de números
    vira ``array('d')``; tupla de números (matriz) vira uma coluna por posição. Letras com chaves diferentes entre si
    não são empacotadas (voltam ``None``: a página simplesmente não entra no cache)."""
    from array import array

    if not chars:
        return ((), 0, [])
    keys = tuple(chars[0])
    if any(tuple(c) != keys for c in chars):
        return None
    n = len(chars)
    cols = []
    for k in keys:
        vals = [c[k] for c in chars]
        try:
            table, first = {}, []
            idx = []
            for v in vals:                      # chave exata: 1, 1.0 e True (ou 0.0 e -0.0) não se misturam
                i = table.setdefault(_exato(v), len(table))
                if i == len(first):
                    first.append(v)
                idx.append(i)
        except TypeError:                       # valor que não dá para comparar (lista…): fica como está
            cols.append(("raw", k, vals))
            continue
        if len(table) * 4 <= n or len(table) < 256:
            cols.append(("tab", k, first, array("I", idx)))
        elif all(type(v) is float for v in vals):
            cols.append(("num", k, array("d", vals)))
        elif all(type(v) is tuple and len(v) == len(vals[0]) and all(type(x) is float for x in v) for v in vals):
            cols.append(("vec", k, [array("d", (v[j] for v in vals)) for j in range(len(vals[0]))]))
        else:
            cols.append(("raw", k, vals))
    return (keys, n, cols)


def _unpack_chars(packed) -> list[dict]:
    """Volta os dicionários (novos a cada pedido: quem recebe pode mexer à vontade)."""
    keys, n, cols = packed
    if not n:
        return []
    seqs = []
    for col in cols:
        kind = col[0]
        if kind == "tab":
            table, idx = col[2], col[3]
            seqs.append([table[i] for i in idx])
        elif kind == "num":
            seqs.append(col[2].tolist())
        elif kind == "vec":
            seqs.append(list(zip(*[a.tolist() for a in col[2]])))
        else:
            seqs.append(col[2])
    return [dict(zip(keys, row)) for row in zip(*seqs)]


def _cache_get(key, page_number: int):
    c = getattr(_LOCAL, "cache", None)
    if key is None or c is None or c["key"] != key:
        return None
    got = c["pages"].get(page_number)
    if got is None:
        return None
    packed, others = got
    out = dict(others)
    out["char"] = _unpack_chars(packed)
    return out


def _cache_put(key, page_number: int, objects: dict) -> None:
    if key is None:
        return
    c = getattr(_LOCAL, "cache", None)
    if c is None or c["key"] != key:
        c = _LOCAL.cache = {"key": key, "pages": {}, "chars": 0}
    chars = objects.get("char", ())
    n = len(chars)
    if c["chars"] + n > CACHE_MAX_CHARS:
        return
    packed = _pack_chars(list(chars))
    if packed is None:
        return
    c["pages"][page_number] = (packed, {k: v for k, v in objects.items() if k != "char"})
    c["chars"] += n


def forget() -> None:
    """Esquece a leitura guardada desta tarefa (chamado no fim de cada conversão)."""
    _LOCAL.cache = None
    _close_shared()


# Página desenhada pelo PDFium, reaproveitada: tirar as figuras e o alerta desenham as mesmas páginas, e o que
# mais custa é abrir as fotos grandes do PDF (o PDFium guarda a foto aberta na página). Pixels iguais aos de abrir
# de novo (conferido). Teto pela soma dos pixels das fotos das páginas guardadas (as mais antigas saem).
SHARED_MAX_PIXELS = 64_000_000


def _close_shared() -> None:
    sh = getattr(_LOCAL, "shared", None)
    _LOCAL.shared = None
    if not sh:
        return
    for page, _ in sh["pages"].values():
        try:
            page.close()
        except Exception:  # noqa: BLE001
            pass
    try:
        sh["doc"].close()
    except Exception:  # noqa: BLE001
        pass


def _image_pixels(ppage) -> int:
    import pypdfium2.raw as R

    total = 0
    w, h = ctypes.c_uint(), ctypes.c_uint()

    def walk(objs, depth):
        nonlocal total
        for obj in objs:
            typ = R.FPDFPageObj_GetType(obj)
            if typ == R.FPDF_PAGEOBJ_IMAGE and R.FPDFImageObj_GetImagePixelSize(obj, w, h):
                total += w.value * h.value
            elif typ == R.FPDF_PAGEOBJ_FORM and depth < 12:
                walk([R.FPDFFormObj_GetObject(obj, k) for k in range(R.FPDFFormObj_CountObjects(obj))], depth + 1)

    try:
        walk([R.FPDFPage_GetObject(ppage.raw, k) for k in range(R.FPDFPage_CountObjects(ppage.raw))], 0)
    except Exception:  # noqa: BLE001
        pass
    return total


def shared_page(path, n: int):
    """Página ``n`` (a partir de 1) do PDFium, a mesma para todas as partes desta tarefa. None = abra por conta."""
    from collections import OrderedDict

    key = _doc_key(path, "render") if path else None
    if key is None:
        return None
    sh = getattr(_LOCAL, "shared", None)
    if sh is None or sh["key"] != key:
        _close_shared()
        try:
            import pypdfium2 as pdfium

            doc = pdfium.PdfDocument(str(path))
        except Exception:  # noqa: BLE001 - com senha, estragado…: quem pediu abre do seu jeito
            return None
        sh = _LOCAL.shared = {"key": key, "doc": doc, "pages": OrderedDict(), "pixels": 0}
    pages = sh["pages"]
    if n in pages:
        pages.move_to_end(n)
        return pages[n][0]
    try:
        page = sh["doc"][n - 1]
    except Exception:  # noqa: BLE001
        return None
    px = _image_pixels(page)
    pages[n] = (page, px)
    sh["pixels"] += px
    while sh["pixels"] > SHARED_MAX_PIXELS and len(pages) > 1:
        _, (old, opx) = pages.popitem(last=False)
        sh["pixels"] -= opx
        try:
            old.close()
        except Exception:  # noqa: BLE001
            pass
    return page


def render_page(page, resolution: float):
    """O mesmo desenho de ``page.to_image(resolution).original`` do pdfplumber (mesmas opções, mesmos pixels),
    pela página compartilhada."""
    pp = shared_page(getattr(page.pdf, "path", None), page.page_number) if not page.pdf.password else None
    if pp is None:
        return page.to_image(resolution=resolution).original
    return pp.render(scale=resolution / 72, no_smoothtext=True, no_smoothpath=True, no_smoothimage=True,
                     prefer_bgrx=True).to_pil().convert("RGB")


def open_pdf(path: str | Path, reader: str | None = None, **kwargs):
    """Abre o PDF com o pdfplumber; com o leitor PDFium, as páginas tiram letras e desenhos do PDFium."""
    import pdfplumber

    pdf = pdfplumber.open(str(path), **kwargs)
    name = reader_name(reader)
    pdf._markinho_key = _doc_key(path, name)
    if name == "pdfium":
        try:
            import pypdfium2 as pdfium

            doc = pdfium.PdfDocument(str(path))
        except Exception:  # noqa: BLE001 - PDFium não abriu: fica o leitor de sempre
            doc = None
        if doc is None:
            _swap(pdf, _MinerPage)
            return pdf
        pdf._markinho_pdfium = doc
        _swap(pdf, _PdfiumPage)
        close = pdf.close

        def _close() -> None:
            try:
                doc.close()
            finally:
                close()

        pdf.close = _close
    else:
        _swap(pdf, _MinerPage)
    return pdf


def _swap(pdf, cls) -> None:
    """Troca o “motor” só das páginas de verdade do pdfplumber (testes usam páginas de mentira)."""
    from pdfplumber.page import Page

    for page in pdf.pages:
        if type(page) is Page:
            page.__class__ = cls


def _make_page_classes():
    from pdfplumber.page import Page

    class MinerPage(Page):
        """Página do leitor de sempre, reaproveitando a leitura já feita nesta conversão."""

        @property
        def objects(self) -> dict[str, list[dict[str, Any]]]:
            if hasattr(self, "_objects"):
                return self._objects
            key = getattr(self.pdf, "_markinho_key", None)
            got = _cache_get(key, self.page_number)
            if got is None:
                got = self.parse_objects()
                try:
                    _improve(self, got.get("char", []))
                except Exception:  # noqa: BLE001 - melhoria é opcional: fica o que o pdfminer leu
                    pass
                _cache_put(key, self.page_number, got)
            self._objects = got
            _touch(self)
            return got

    class PdfiumPage(Page):
        @property
        def objects(self) -> dict[str, list[dict[str, Any]]]:
            if hasattr(self, "_objects"):
                return self._objects
            key = getattr(self.pdf, "_markinho_key", None)
            got = _cache_get(key, self.page_number)
            if got is None:
                try:
                    got = _objects(self)
                except Exception:  # noqa: BLE001 - página estranha: o leitor de sempre resolve
                    got = self.parse_objects()
                _cache_put(key, self.page_number, got)
            self._objects = got
            _touch(self)
            return got

    return MinerPage, PdfiumPage


# --------------------------------------------------------------------------- #
# O melhor do PDFium dentro do leitor de sempre
# --------------------------------------------------------------------------- #
_RTL = re.compile("[\u0590-\u08ff\ufb1d-\ufdff\ufe70-\ufeff]")
_CID = re.compile(r"\(cid:(\d+)\)")
# fontes de matemática: o “(cid:N)” delas é lido pelas fórmulas (pdfmath: ∑, ∫…), não se troca
_MATH_FONT = re.compile(r"(?i)cmex|cmsy|cmmi|cmbsy|msam|msbm|eufm|eusm|rsfs|LMMath|txsy|pxsy|NewTX|NewPX")


def _improve(page, chars: list[dict]) -> None:
    """Consertos nas letras do pdfminer (o resto fica igual): letra matemática dobrada pelo Word e duas coisas que o
    PDFium faz melhor:

    * ligadura árabe (“لا”) vem com as letras na ordem lógica dentro de uma linha que está na ordem visual: as
      letras dela são viradas para combinar com a linha (como o PDFium entrega);
    * “(cid:N)” ou “�” (fonte que não diz qual é a letra, ou diz errado): se o PDFium souber qual é (pela própria
      fonte embutida, sem marcar erro de tradução), fica a letra dele — “✓” no lugar de “(cid:51)”, “1” no
      lugar de “�” (número de página “3�4” → “314”).
    """
    pending = []
    for c in chars:
        t = c.get("text", "")
        if len(t) == 2 and t[0] == t[1] and 0x1D400 <= ord(t[0]) <= 0x1D7FF:
            c["text"] = t[0]        # Word + Cambria Math: uma letra desenhada vem como duas (“𝜇𝜇L” → “𝜇L”)
        elif len(t) > 1 and _RTL.search(t) and not t.startswith("(cid:"):
            c["text"] = t[::-1]
        elif ((t.startswith("(cid:") and _CID.fullmatch(t)) or t == "\ufffd") \
                and not _MATH_FONT.search(c.get("fontname") or ""):
            pending.append(c)
    if pending and not (page.rotation or 0) % 360:
        _cid_from_pdfium(page, pending)


def _cid_from_pdfium(page, chars: list[dict]) -> None:
    import pypdfium2.raw as R

    pp = shared_page(getattr(page.pdf, "path", None), page.page_number) if not page.pdf.password else None
    if pp is None:
        return
    tp = pp.get_textpage()
    try:
        mb = page.page_obj.mediabox
        for c in chars:
            # centro da letra no espaço do PDF (o pdfplumber mede a altura a partir de baixo da MediaBox)
            x = (c["x0"] + c["x1"]) / 2
            y = (c["y0"] + c["y1"]) / 2 + float(mb[1])
            i = R.FPDFText_GetCharIndexAtPos(tp.raw, x, y, 1.0, 1.0)
            if i < 0 or R.FPDFText_HasUnicodeMapError(tp.raw, i) == 1 or R.FPDFText_IsGenerated(tp.raw, i) == 1:
                continue
            u = R.FPDFText_GetUnicode(tp.raw, i)
            if 0xD800 <= u <= 0xDBFF:
                lo = R.FPDFText_GetUnicode(tp.raw, i + 1)
                if not 0xDC00 <= lo <= 0xDFFF:
                    continue
                u = 0x10000 + ((u - 0xD800) << 10) + (lo - 0xDC00)
            ch = chr(u) if u > 0x20 else ""
            # nada de código de controle, espaço, área de uso privado ou outro “(cid”
            if not ch or ch.isspace() or 0xE000 <= u <= 0xF8FF or 0xF0000 <= u or u == 0xFFFD:
                continue
            c["text"] = ch
    finally:
        tp.close()


# --------------------------------------------------------------------------- #
# Geometria
# --------------------------------------------------------------------------- #
def _mul(m1, m2):
    """m1 depois m2 (matrizes do PDF: a b c d e f)."""
    a1, b1, c1, d1, e1, f1 = m1
    a2, b2, c2, d2, e2, f2 = m2
    return (a1 * a2 + b1 * c2, a1 * b2 + b1 * d2, c1 * a2 + d1 * c2, c1 * b2 + d1 * d2,
            e1 * a2 + f1 * c2 + e2, e1 * b2 + f1 * d2 + f2)


def _apply(m, x, y):
    a, b, c, d, e, f = m
    return a * x + c * y + e, b * x + d * y + f


def _rect(m, x0, y0, x1, y1):
    pts = [_apply(m, x, y) for x, y in ((x0, y0), (x0, y1), (x1, y0), (x1, y1))]
    xs, ys = [p[0] for p in pts], [p[1] for p in pts]
    return min(xs), min(ys), max(xs), max(ys)


def _page_ctm(page) -> tuple:
    """Mesma conta do pdfminer: espaço do PDF → espaço da página (giro da página e origem da MediaBox)."""
    mb = page.page_obj.mediabox
    x0, y0, x1, y1 = (float(v) for v in mb)
    rot = page.rotation
    if rot == 90:
        return (0, -1, 1, 0, -y0, x1)
    if rot == 180:
        return (-1, 0, 0, -1, x1, y1)
    if rot == 270:
        return (0, 1, -1, 0, y1, -x0)
    return (1, 0, 0, 1, -x0, -y0)


def _finish(page, attr: dict) -> dict:
    """Mesmas contas finais do pdfplumber: y para baixo, origem da MediaBox, doctop."""
    mb_x0, mb_top = page.mediabox[:2]
    attr["top"] = (page.height - attr["y1"]) + mb_top
    attr["bottom"] = (page.height - attr["y0"]) + mb_top
    attr["doctop"] = page.initial_doctop + attr["top"]
    if mb_x0:
        attr["x0"] += mb_x0
        attr["x1"] += mb_x0
    attr["width"] = attr["x1"] - attr["x0"]
    attr["height"] = attr["bottom"] - attr["top"]
    return attr


def _color(r, g, b, a) -> tuple:
    return (round(r.value / 255, 4), round(g.value / 255, 4), round(b.value / 255, 4))


# --------------------------------------------------------------------------- #
# Letras
# --------------------------------------------------------------------------- #
def _chars(page, ppage, ctm, order: dict | None = None) -> list[dict]:
    import pypdfium2.raw as R

    tp = ppage.get_textpage()
    n = R.FPDFText_CountChars(tp)
    buf = ctypes.create_string_buffer(256)
    flags = ctypes.c_int()
    fonts: dict[int, tuple[str, float, list]] = {}
    ox, oy = ctypes.c_double(), ctypes.c_double()
    rc = R.FS_RECTF()
    m = R.FS_MATRIX()
    cr, cg, cb, ca = (ctypes.c_uint() for _ in range(4))
    desc = ctypes.c_float()
    miner = _miner_fonts(page)                 # nome completo, descida e larguras das fontes, como o pdfminer lê

    # 1) letras do PDFium; as que nascem da mesma figura (ligadura “ﬁ” → “f” + “i”) voltam a ser uma só
    raw: list[dict] = []
    objinfo: dict[int, tuple] = {}
    for i in range(n):
        if R.FPDFText_IsGenerated(tp, i) == 1:         # espaço/quebra que o PDFium inventa: o pdfminer não tem
            continue
        u = R.FPDFText_GetUnicode(tp, i)
        unmapped = R.FPDFText_HasUnicodeMapError(tp, i) == 1
        if not unmapped and (u in (0x0A, 0x0D) or u == 0):
            continue
        # letra que o PDFium não soube traduzir (a fonte não diz qual é): ele devolve o código cru, que vira lixo
        # disfarçado (“7KHUH” no lugar de “There”). Fica como no pdfminer: a letra da tabela da fonte, se houver,
        # senão “(cid:N)” — honesto, e a correção de caracteres e as fórmulas sabem lidar.
        code = u if unmapped else None
        if code is not None:
            pass
        elif 0xDC00 <= u <= 0xDFFF:                    # 2ª metade de um par (já juntada à 1ª) ou metade solta
            continue
        elif 0xD800 <= u <= 0xDBFF:                      # letra fora do básico em duas metades (UTF-16): junta
            lo = R.FPDFText_GetUnicode(tp, i + 1) if i + 1 < n else 0
            if not 0xDC00 <= lo <= 0xDFFF:
                continue
            u = 0x10000 + ((u - 0xD800) << 10) + (lo - 0xDC00)
        # 0x02: hífen de fim de linha; outros códigos de controle: letra sem tradução (quase sempre o espaço)
        if code is not None:
            text = f"(cid:{code})"
        else:
            text = "-" if u == 0x02 else (" " if u < 0x20 else chr(u))
        obj = R.FPDFText_GetTextObject(tp, i)
        addr = ctypes.cast(obj, ctypes.c_void_p).value or 0
        R.FPDFText_GetCharOrigin(tp, i, ox, oy)
        last = raw[-1] if raw else None
        if (code is None and last is not None and last.get("code") is None and last["addr"] == addr
                and last["ox"] == ox.value and last["oy"] == oy.value):
            last["text"] += text
            continue
        info = objinfo.get(addr)
        if info is None:                               # igual para o trecho todo: pergunta uma vez só
            R.FPDFText_GetMatrix(tp, i, m)
            R.FPDFText_GetFillColor(tp, i, cr, cg, cb, ca)
            fill, alpha = _color(cr, cg, cb, ca), round(ca.value / 255, 4)
            R.FPDFText_GetStrokeColor(tp, i, cr, cg, cb, ca)
            info = objinfo[addr] = ((m.a, m.b, m.c, m.d), R.FPDFText_GetFontSize(tp, i), fill, alpha,
                                    _color(cr, cg, cb, ca), R.FPDFTextObj_GetTextRenderMode(obj) if obj else 0)
        raw.append({"i": i, "text": text, "obj": obj, "addr": addr, "ox": ox.value, "oy": oy.value, "info": info,
                    "code": code})

    # 2) caixa de cada letra igual à do pdfminer
    out: list[dict] = []
    for r in raw:
        obj = r["obj"]
        key = r["addr"]
        fi = fonts.get(key)
        if fi is None:
            font = R.FPDFTextObj_GetFont(obj) if obj else None
            name, d, cands = "", 0.0, []
            if font:
                if R.FPDFFont_GetBaseFontName(font, buf, 256):
                    name = buf.value.decode("utf-8", "replace")
                else:
                    R.FPDFText_GetFontInfo(tp, r["i"], buf, 256, flags)
                    name = buf.value.decode("utf-8", "replace")
                if R.FPDFFont_GetDescent(font, 1.0, ctypes.byref(desc)):
                    d = desc.value
                cands = miner.get(name.split("+")[-1], [])
                if not cands and not R.FPDFFont_GetIsEmbedded(font):
                    std = _std14_descent(name)          # fontes padrão sem arquivo: tabela AFM, como o pdfminer
                    if std is not None:
                        d = std
            fi = fonts[key] = (name, d, cands)
        name, d, cands = fi
        w = None
        if cands:                       # a mesma fonte vista pelo pdfminer: nome completo e descida
            name, d = cands[0][0], cands[0][1]
            if r["code"] is not None and len(cands) == 1:
                r["text"], w = _undefined(cands[0][2], r["code"])
            elif len(cands) == 1:       # largura oficial só sem dúvida de qual cópia (subset) da fonte é
                w = _advance(cands[0][2], r["text"])
        mtx, size, fill, alpha, stroke, mode = r["info"]
        # Igual ao pdfminer: matriz do texto (Tm × CTM, sem o tamanho da fonte) + tamanho da fonte (Tf).
        # Caixa no espaço do texto: do avanço 0 ao avanço da letra, da descida da fonte até descida + tamanho.
        a, b, c, dd = mtx
        sx = (a * a + b * b) ** 0.5 or 1.0
        if w is not None:                               # largura oficial da letra (a mesma do pdfminer)
            adv = w * size
        else:                                           # sem a largura: caixa “solta” do PDFium no sentido do texto
            R.FPDFText_GetLooseCharBox(tp, r["i"], rc)
            adv = ((rc.right - rc.left) if abs(a) >= abs(b) else (rc.top - rc.bottom)) / sx
        full = _mul((a, b, c, dd, r["ox"], r["oy"]), ctm)
        x0, y0, x1, y1 = _rect(full, 0.0, d * size, adv, d * size + size)
        fa, fb, fc, fd = full[:4]
        attr = {"object_type": "char", "page_number": page.page_number, "text": r["text"], "fontname": name,
                "adv": adv, "upright": fa * fd > 0 and fb * fc <= 0, "x0": x0, "y0": y0, "x1": x1, "y1": y1,
                "matrix": full, "non_stroking_color": fill, "stroking_color": stroke,
                "mcid": None, "tag": None, "render_mode": mode, "fill_alpha": alpha,
                "seq": order.get(key, -1) if order else -1}
        attr["size"] = round(y1 - y0, 4)            # sem ruído de arredondamento: palavras não se partem
        out.append(_finish(page, attr))
    return out


def _undefined(font, code: int) -> tuple[str, float | None]:
    """Letra sem tradução no PDFium: o que o pdfminer diria (tabela da fonte ou “(cid:N)”) e a largura oficial."""
    try:
        text = font.to_unichr(code)
    except Exception:  # noqa: BLE001 - sem tradução também no pdfminer
        text = f"(cid:{code})"
    try:
        w = None if font.is_vertical() else float(font.char_width(code))
    except Exception:  # noqa: BLE001
        w = None
    return text, (w if w and w > 0 else None)


def _advance(font, text: str) -> float | None:
    """Largura oficial da letra (em “em”, como o pdfminer), achada pelo código da letra na tabela da fonte. Se a
    letra tiver vários códigos possíveis com larguras diferentes, não chuta (devolve None)."""
    rev = getattr(font, "_markinho_rev", None)
    if rev is None:
        rev = {}
        try:
            um = getattr(font, "unicode_map", None)
            for cid, u in (getattr(um, "cid2unichr", None) or {}).items():
                rev.setdefault(u, []).append(cid)
            for cid, u in (getattr(font, "cid2unicode", None) or {}).items():
                lst = rev.setdefault(u, [])
                if cid not in lst:
                    lst.append(cid)
        except Exception:  # noqa: BLE001
            rev = {}
        try:
            font._markinho_rev = rev
        except Exception:  # noqa: BLE001
            pass
    cids = rev.get(text)
    if not cids:
        return None
    widths = getattr(font, "widths", None) or {}
    cid_font = hasattr(font, "cidcoding")
    found: set[float] = set()
    for cid in cids:
        if cid not in widths and not cid_font:          # fonte simples sem a largura desse código: ignora
            continue
        try:
            w = float(font.char_width(cid))
        except Exception:  # noqa: BLE001
            continue
        if w > 0:
            found.add(round(w, 6))
    return found.pop() if len(found) == 1 else None


# --------------------------------------------------------------------------- #
# Desenhos (retângulos, linhas, curvas) e imagens
# --------------------------------------------------------------------------- #
def _walk(objs, parent, sink, depth=0):
    import pypdfium2.raw as R

    for obj in objs:
        mt = R.FS_MATRIX()
        if not R.FPDFPageObj_GetMatrix(obj, mt):
            mt.a, mt.b, mt.c, mt.d, mt.e, mt.f = 1, 0, 0, 1, 0, 0
        typ = R.FPDFPageObj_GetType(obj)
        if typ == R.FPDF_PAGEOBJ_FORM:
            m = _mul((mt.a, mt.b, mt.c, mt.d, mt.e, mt.f), parent)
            if depth < 12:
                kids = [R.FPDFFormObj_GetObject(obj, k) for k in range(R.FPDFFormObj_CountObjects(obj))]
                _walk(kids, m, sink, depth + 1)
        else:
            sink(obj, typ, (mt.a, mt.b, mt.c, mt.d, mt.e, mt.f), parent)


def _graphics(page, ppage, ctm, order: dict | None = None) -> dict[str, list[dict]]:
    import pypdfium2.raw as R

    out: dict[str, list[dict]] = {}
    cr, cg, cb, ca = (ctypes.c_uint() for _ in range(4))
    if order is None:
        order = {}
    fm, st = ctypes.c_int(), ctypes.c_int()
    px, py = ctypes.c_float(), ctypes.c_float()
    lw = ctypes.c_float()

    def add(kind: str, attr: dict) -> None:
        out.setdefault(kind, []).append(_finish(page, attr))

    def sink(obj, typ, mt, parent):
        # ordem no conteúdo da página (quem vem depois fica por cima): o alerta de texto atrás de imagem usa
        seq = len(order)
        order[ctypes.cast(obj, ctypes.c_void_p).value] = seq
        if typ == R.FPDF_PAGEOBJ_PATH:
            # pontos do caminho já vêm com a matriz do objeto; falta a do formulário e a da página
            full = _mul(parent, ctm)
            R.FPDFPath_GetDrawMode(obj, fm, st)
            fill, stroke = fm.value != 0, bool(st.value)
            if not fill and not stroke:
                return
            R.FPDFPageObj_GetFillColor(obj, cr, cg, cb, ca)
            ncol = _color(cr, cg, cb, ca)
            R.FPDFPageObj_GetStrokeColor(obj, cr, cg, cb, ca)
            scol = _color(cr, cg, cb, ca)
            width = lw.value if R.FPDFPageObj_GetStrokeWidth(obj, ctypes.byref(lw)) else 1.0
            subs: list[list[tuple[str, tuple[float, float]]]] = []
            for k in range(R.FPDFPath_CountSegments(obj)):
                seg = R.FPDFPath_GetPathSegment(obj, k)
                R.FPDFPathSegment_GetPoint(seg, px, py)
                x, y = _apply(mt, px.value, py.value)
                x, y = _apply(full, x, y)
                t = R.FPDFPathSegment_GetType(seg)
                op = {R.FPDF_SEGMENT_MOVETO: "m", R.FPDF_SEGMENT_LINETO: "l",
                      R.FPDF_SEGMENT_BEZIERTO: "c"}.get(t, "l")
                if op == "m" or not subs:
                    subs.append([])
                subs[-1].append((op, (x, y)))
                if R.FPDFPathSegment_GetClose(seg):
                    subs[-1].append(("h", subs[-1][0][1]))
            for sp in subs:
                closed = sp[-1][0] == "h"
                body = [s for s in sp if s[0] != "h"]
                # o PDFium repete o 1º ponto antes de fechar (o “re” do PDF): igual ao pdfminer, sem a repetição
                while closed and len(body) > 2 and _same(body[-1][1], body[0][1]):
                    body.pop()
                pts = [p for _, p in body]
                if len(pts) < 2:
                    continue
                ops = "".join(o for o, _ in body) + ("h" if closed else "")
                sp = body + ([("h", body[0][1])] if closed else [])
                xs, ys = [p[0] for p in pts], [p[1] for p in pts]
                kind = "curve"
                if ops in ("ml", "mlh"):
                    kind = "line"
                elif ops in ("mlllh", "mllll") and _is_rect(pts):
                    kind = "rect"
                H = page.height
                mb_top = page.mediabox[1]
                attr = {"object_type": kind, "page_number": page.page_number,
                        "x0": min(xs), "y0": min(ys), "x1": max(xs), "y1": max(ys),
                        "pts": [(x, H - y + mb_top) for x, y in pts],
                        "path": [(o,) if o == "h" else (o, (x, H - y + mb_top)) for o, (x, y) in sp],
                        "fill": fill, "stroke": stroke, "evenodd": fm.value == 1, "linewidth": width,
                        "non_stroking_color": ncol, "stroking_color": scol, "dash": None, "mcid": None, "tag": None}
                add(kind, attr)
        elif typ == R.FPDF_PAGEOBJ_IMAGE:
            full = _mul(_mul(mt, parent), ctm)
            x0, y0, x1, y1 = _rect(full, 0, 0, 1, 1)
            w, h = ctypes.c_uint(), ctypes.c_uint()
            try:
                R.FPDFImageObj_GetImagePixelSize(obj, w, h)
                src = (w.value, h.value)
            except Exception:  # noqa: BLE001
                src = (0, 0)
            add("image", {"object_type": "image", "page_number": page.page_number, "x0": x0, "y0": y0,
                          "x1": x1, "y1": y1, "srcsize": src, "name": "", "stream": None, "mcid": None, "tag": None,
                          "imagemask": None, "colorspace": [], "bits": None, "seq": seq,
                          "opaque": not R.FPDFPageObj_HasTransparency(obj)})

    top = [R.FPDFPage_GetObject(ppage.raw, k) for k in range(R.FPDFPage_CountObjects(ppage.raw))]
    _walk(top, (1, 0, 0, 1, 0, 0), sink)
    return out


def _miner_fonts(page) -> dict[str, list[tuple[str, float, Any]]]:
    """Fontes da página lidas pelo pdfminer (só o dicionário da fonte, sem interpretar a página): nome completo
    (“ABCDEF+Times-Roman”) e descida. Assim a caixa de cada letra sai igual à do leitor de sempre."""
    out: dict[str, list[tuple[str, float, Any]]] = {}
    try:
        from pdfminer.pdftypes import PDFObjRef, resolve1
    except Exception:  # noqa: BLE001
        return out
    rsrc = getattr(page.pdf, "rsrcmgr", None)
    if rsrc is None:
        return out

    def scan(res, depth: int) -> None:
        res = resolve1(res) or {}
        if not isinstance(res, dict):
            return
        fonts = resolve1(res.get("Font")) or {}
        if isinstance(fonts, dict):
            for spec in fonts.values():
                try:
                    objid = spec.objid if isinstance(spec, PDFObjRef) else None
                    f = rsrc.get_font(objid, resolve1(spec))
                    name = f.fontname
                    if isinstance(name, bytes):
                        name = name.decode("latin-1", "replace")
                    name = str(name)
                    item = (name, float(f.get_descent()), f)
                    lst = out.setdefault(name.split("+")[-1], [])
                    if all(x[0] != name for x in lst):  # o mesmo nome pode ter várias cópias parciais (subsets)
                        lst.append(item)
                except Exception:  # noqa: BLE001 - fonte estranha: fica a do PDFium
                    continue
        if depth < 3:
            xo = resolve1(res.get("XObject")) or {}
            if isinstance(xo, dict):
                for x in xo.values():
                    x = resolve1(x)
                    attrs = getattr(x, "attrs", None)
                    if attrs and str(getattr(resolve1(attrs.get("Subtype")), "name", "")).endswith("Form") and "Resources" in attrs:
                        scan(attrs["Resources"], depth + 1)

    try:
        scan(page.page_obj.resources, 0)
    except Exception:  # noqa: BLE001
        pass
    return out


def _masked_sizes(page) -> set[tuple[int, int]]:
    """Tamanhos (em pixels) das imagens da página que têm máscara ou transparência (SMask, Mask, ImageMask). O
    PDFium não conta isso ao perguntar se o objeto é transparente; o dicionário da imagem conta (sem interpretar
    a página)."""
    out: set[tuple[int, int]] = set()
    try:
        from pdfminer.pdftypes import resolve1
    except Exception:  # noqa: BLE001
        return out

    def scan(res, depth: int) -> None:
        res = resolve1(res) or {}
        xo = resolve1(res.get("XObject")) if isinstance(res, dict) else None
        if not isinstance(xo, dict):
            return
        for x in xo.values():
            attrs = getattr(resolve1(x), "attrs", None) or {}
            sub = str(getattr(resolve1(attrs.get("Subtype")), "name", ""))
            if sub.endswith("Image") and any(k in attrs for k in ("SMask", "Mask", "ImageMask", "IM")):
                try:
                    out.add((int(resolve1(attrs.get("Width"))), int(resolve1(attrs.get("Height")))))
                except Exception:  # noqa: BLE001
                    continue
            elif sub.endswith("Form") and "Resources" in attrs and depth < 3:
                scan(attrs["Resources"], depth + 1)

    try:
        scan(page.page_obj.resources, 0)
    except Exception:  # noqa: BLE001
        pass
    return out


def _same(p, q) -> bool:
    return abs(p[0] - q[0]) < 1e-3 and abs(p[1] - q[1]) < 1e-3


_STD14: dict[str, float] | None = None


def _std14_descent(name: str) -> float | None:
    """Descida das 14 fontes padrão pela mesma tabela do pdfminer (para as caixas saírem iguais)."""
    global _STD14
    if _STD14 is None:
        try:
            from pdfminer.fontmetrics import FONT_METRICS

            _STD14 = {k: v[0].get("Descent", 0) / 1000 for k, v in FONT_METRICS.items()}
        except Exception:  # noqa: BLE001
            _STD14 = {}
    return _STD14.get(name.split("+")[-1])


def _is_rect(pts) -> bool:
    p = pts[:4]
    if len(p) < 4:
        return False
    xs = {round(x, 3) for x, _ in p}
    ys = {round(y, 3) for _, y in p}
    return len(xs) == 2 and len(ys) == 2


def _objects(page) -> dict[str, list[dict]]:
    doc = page.pdf._markinho_pdfium
    ppage = doc[page.page_number - 1]
    ctm = _page_ctm(page)
    objs: dict[str, list[dict]] = {}
    order: dict[int, int] = {}
    graphics = _graphics(page, ppage, ctm, order)
    chars = _chars(page, ppage, ctm, order)
    if chars:
        objs["char"] = chars
    objs.update(graphics)
    return objs


_MinerPage, _PdfiumPage = _make_page_classes()


def stream_items(page) -> list[tuple] | None:
    """Letras e imagens na ordem em que a página as desenha, sem o pdfminer interpretar a página de novo:
    (tipo "c"/"i", x0, y0, x1, y1, tamanho, texto, opaca). Só no leitor PDFium; None = use o caminho de sempre."""
    if not isinstance(page, _PdfiumPage):
        return None
    objs = page.objects
    chars, images = objs.get("char", []), objs.get("image", [])
    if any("seq" not in o for o in chars) or any("seq" not in o for o in images):
        return None                                     # o PDFium falhou nesta página e o pdfminer leu
    items = [(o["seq"], 1, k, ("c", o["x0"], o["y0"], o["x1"], o["y1"], o.get("size", 0.0), o["text"], True))
             for k, o in enumerate(chars)]
    masked = _masked_sizes(page) if images else set()
    items += [(o["seq"], 0, k, ("i", o["x0"], o["y0"], o["x1"], o["y1"], 0.0, "",
                                o["opaque"] and tuple(o["srcsize"]) not in masked))
              for k, o in enumerate(images)]
    return [it[3] for it in sorted(items)]
