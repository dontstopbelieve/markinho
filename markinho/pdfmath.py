# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 dontstopbelieve — Markinho
"""Fórmulas em PDF digital, sem IA: pelas fontes de matemática.

Artigos feitos em LaTeX (e documentos do Word com equações) usam fontes próprias para a matemática
(CMMI, CMSY, Latin Modern Math, Cambria Math…). Cada pedaço da fórmula chega como uma "palavra" com
fonte, tamanho e posição; daí dá para montar o LaTeX:

* fonte de matemática → parte da fórmula; números, parênteses e operadores colados nela também;
* letra menor e mais baixa que a linha → índice (``_{…}``); menor e mais alta → expoente (``^{…}``);
* símbolos viram comandos (``≥`` → ``\\geq``, ``µ`` → ``\\mu``).

O resultado vai entre ``$…$`` no meio do texto. Linhas sem fonte de matemática não mudam (documentos
comuns saem iguais). Frações empilhadas, matrizes e integrais grandes ocupam várias linhas e não são
montadas aqui: para elas, os pacotes IA de layout e Fórmulas.
"""
from __future__ import annotations

import re
import statistics

from .omml import FUNCTIONS, latex_text

# nomes de fontes de matemática (o prefixo "ABCDEF+" do subconjunto é ignorado)
MATH_FONT = re.compile(
    r"(?i)(?:^|\+)(?:CMMI|CMSY|CMEX|CMBSY|CMMIB|MSBM|MSAM|EURM|EURB|EUSM|EUSB|EUFM|EUFB|RSFS|LMMath|"
    r"LatinModernMath|txmi|txsy|txex|rtxmi|rtxsy|pxmi|pxsy|pxex|NewTXMI|NewPXMI|NewTXSY|NewPXSY|"
    r"STIX(?:Two)?Math|XITSMath|Cambria[-_ ]?Math|TeXGyre\w*Math|Asana|MTMI|MTSY|MTEX|esint|stmary)")
# só sinais e números: entram na fórmula quando encostam nela ("(", "0", ")", "=")
_OPERAND = re.compile(r"[\d().,;:\[\]=+\-−<>|/'′!*·×÷±∓≤≥≠≈∼≡→←↔⇒⇔∞]+")
# símbolos que o LaTeX tira da fonte de matemática mas não são fórmula: marcadores de lista e notas
_NOT_MATH = set("•◦∗†‡§¶·–—|∙⋆")


def is_math_font(fontname: str) -> bool:
    return bool(MATH_FONT.search(fontname or ""))


# Fontes de símbolos do TeX cujos desenhos o PDF muitas vezes não traduz (saem “(cid:N)”). N é a posição do desenho na
# fonte, e a disposição delas é fixa (codificação OMX: CMEX, txex, pxex, Latin Modern Math Extension, MathDesign).
_OMX_FONT = re.compile(r"(?i)(?:^|\+)(?:CMEX|txex|pxex|LMMathExtension|MTEX|\w*-Extension)")
_TEX_SYMBOL_FONT = re.compile(r"(?i)(?:^|\+)(?:MSAM|MSBM|XY\w*|LASY|CMSY|CMBSY|txsy\w*|pxsy\w*|stmary|esint)")
_OMX: dict[int, str] = {}
for _start in (0x00, 0x10, 0x12, 0x20, 0x68):        # parênteses, colchetes, chão/teto e chaves de vários tamanhos
    _seq = {0x00: "()[]⌊⌋⌈⌉{}⟨⟩", 0x10: "()", 0x12: "()[]⌊⌋⌈⌉{}⟨⟩", 0x20: "()[]⌊⌋⌈⌉{}⟨⟩", 0x68: "[]⌊⌋⌈⌉{}"}[_start]
    _OMX.update({_start + i: c for i, c in enumerate(_seq)})
_OMX.update({0x0C: "|", 0x0D: "‖", 0x0E: "/", 0x0F: "\\", 0x1E: "/", 0x1F: "\\", 0x2C: "/", 0x2D: "\\",
             0x2E: "/", 0x2F: "\\", 0x30: "(", 0x31: ")", 0x32: "[", 0x33: "]", 0x38: "{", 0x39: "}",
             0x44: "⟨", 0x45: "⟩", 0x46: "⨆", 0x47: "⨆", 0x48: "∮", 0x49: "∮", 0x4A: "⨀", 0x4B: "⨀", 0x4C: "⨁",
             0x4D: "⨁", 0x4E: "⨂", 0x4F: "⨂", 0x60: "∐", 0x61: "∐", 0x78: "↑", 0x79: "↓", 0x7E: "⇑", 0x7F: "⇓"})
_OMX.update({0x50 + i: c for i, c in enumerate("∑∏∫⋃⋂⨄⋀⋁∑∏∫⋃⋂⨄⋀⋁")})
_OMX.update({0x70 + i: "√" for i in range(5)})
# o resto (pedaços do meio e de baixo de parênteses e chaves altos, encaixes da raiz, acentos largos) é desenho:
# sai sem texto, como na tela
_MSAM = {0x03: "□", 0x04: "■"}


def fix_cids(text: str, font: str) -> str:
    """“(cid:N)” de fonte de símbolos do TeX → o símbolo (“(”, “∑”, “√”…) ou nada (pedaço de desenho, ponta de seta do
    xy-pic). Em qualquer outra fonte o texto fica como está: lá “(cid:N)” é sinal de fonte embaralhada (vai ao OCR)."""
    if "(cid:" not in text:
        return text
    if _OMX_FONT.search(font or ""):
        table = _OMX
    elif re.search(r"(?i)(?:^|\+)MSAM", font or ""):
        table = _MSAM
    elif _TEX_SYMBOL_FONT.search(font or ""):
        table = {}
    else:
        return text
    return re.sub(r"\(cid:(\d+)\)", lambda m: table.get(int(m.group(1)), ""), text)


def has_math(words: list[dict]) -> bool:
    return any(is_math_font(w.get("fontname", "")) for w in words)


def _body(ws: list[dict]) -> tuple[float, float]:
    """Tamanho da letra da linha (o mais comum, contando letras) e a altura do meio dela."""
    sizes = [round(w.get("size", 10) or 10, 1) for w in ws for _ in w["text"]]
    body = statistics.median(sizes) if sizes else 10.0
    mains = [w for w in ws if abs((w.get("size", 10) or 10) - body) < 0.6] or ws
    return body, statistics.median(_y(w) for w in mains)


def _y(w: dict) -> float:
    """Altura de referência da palavra: a linha de base (quando o PDF informa) ou o meio da caixa."""
    return w["base"] if "base" in w else (w["top"] + w["bottom"]) / 2


def _rel(w: dict, ref_size: float, ref_y: float) -> str:
    """"sub", "sup" ou "": posição da palavra pequena em relação à linha (ou ao grupo) de referência."""
    off = _y(w) - ref_y
    if off > 0.08 * ref_size:
        return "sub"
    if off < -0.15 * ref_size:
        return "sup"
    return ""


def _small(w: dict, ref_size: float) -> bool:
    return (w.get("size", 10) or 10) < 0.88 * ref_size


# símbolos grandes da fonte CMEX que o PDF não traduz (aparecem como "(cid:N)")
_CMEX = {80: "\\sum ", 88: "\\sum ", 81: "\\prod ", 89: "\\prod ", 82: "\\int ", 90: "\\int ",
         72: "\\oint ", 73: "\\oint ", 83: "\\bigcup ", 91: "\\bigcup ", 84: "\\bigcap ", 92: "\\bigcap "}

_STYLES = [(re.compile(r"(?i)MSBM|BBold|DSRom|bbm"), "mathbb"), (re.compile(r"(?i)EUFM|EUFB"), "mathfrak"),
           (re.compile(r"(?i)RSFS"), "mathscr"),
           (re.compile(r"(?i)(?:^|\+)(?:CMSY|CMBSY|EUSM|EUSB|LMMathSymbols|txsy|pxsy|NewTXSY|NewPXSY)"), "mathcal"),
           (re.compile(r"(?i)(?:^|\+)(?:CMBX|LMRoman\d*-Bold|\w*Bold)"), "mathbf")]

# acentos que o LaTeX desenha como um sinal solto em cima da letra
_ACCENT_WORDS = {"ˆ": "hat", "^": "hat", "˜": "tilde", "~": "tilde", "¯": "bar", "˙": "dot", "¨": "ddot",
                 "→": "vec", "⃗": "vec", "ˇ": "check", "˘": "breve"}
# letras e sinais de matemática que valem como fórmula mesmo em fonte de texto (o Δ do CMR10, por exemplo)
_MATH_CHARS = set("αβγδεϵζηθϑικλμµνξπϖρϱσςτυφϕχψωΓΔΘΛΞΠΣΥΦΨΩ∆∇∂∞≤≥≠≈≡∼∈∉⊂⊃⊆⊇∪∩∀∃→←↔⇒⇔×±∓∑∏∫")


def _letter_style(font: str) -> str:
    """Letras em fonte especial: ℝ (MSBM) → \\mathbb, 𝒜 (CMSY) → \\mathcal, 𝔤 (EUFM) → \\mathfrak."""
    for rx, cmd in _STYLES:
        if rx.search(font or ""):
            return cmd
    return ""


# na fonte CMSY (codificação OMS), minúsculas são símbolos: "h" é ⟨, "i" é ⟩, "j" é |…
_OMS_LOWER = {"b": "\\lfloor ", "c": "\\rfloor ", "d": "\\lceil ", "e": "\\rceil ", "f": "\\{", "g": "\\}",
              "h": "\\langle ", "i": "\\rangle ", "j": "|", "k": "\\| ", "n": "\\backslash ", "p": "\\surd ",
              "r": "\\nabla ", "x": "\\S ", "y": "\\dagger ", "z": "\\ddagger "}
_OMS_FONT = re.compile(r"(?i)(?:^|\+)(?:CMSY|CMBSY|LMMathSymbols)")


def _token_tex(text: str, font: str = "", script: bool = False) -> str:
    word = text.strip()
    if word in FUNCTIONS:
        return f"\\{word} "
    if _OMS_FONT.search(font or "") and re.fullmatch(r"[a-z]+", word):
        return "".join(_OMS_LOWER.get(c, c) for c in word)
    style = _letter_style(font)
    if style and re.fullmatch(r"[A-Za-z]+", word):
        if style == "mathcal" and not word.isupper():
            return word
        return f"\\{style}{{{word}}}"
    cmex = bool(re.search(r"(?i)cmex|LMMathExtension", font))
    out = []
    for piece in re.split(r"(\(cid:\d+\))", text):
        if piece.startswith("(cid:"):
            out.append(_CMEX.get(int(piece[5:-1]), "") if cmex else "")   # glifo sem tradução: fica de fora
        else:
            piece = piece.replace("−", "-").replace("′", "\x00").replace("···", "⋯").replace("...", "…")
            out.append(latex_text(piece).replace("\x00", "\\prime " if script else "'"))
    return "".join(out)


def _is_core(w: dict) -> bool:
    text = w["text"]
    if set(text) <= _NOT_MATH:
        return False
    if is_math_font(w.get("fontname", "")):
        return True
    return len(text) <= 3 and all(c in _MATH_CHARS for c in text)


def _mark(ws: list[dict], body: float, mid: float) -> list[bool]:
    """Quais palavras são fórmula: a fonte de matemática e o que encosta nela (sinais, índices, funções)."""
    marked = [_is_core(w) for w in ws]
    near = 0.55 * body
    tight = 0.2 * body

    def joinable(i: int, gap: float) -> bool:
        w = ws[i]
        t = w["text"]
        if _OPERAND.fullmatch(t) or t in FUNCTIONS or t in _ACCENT_WORDS:
            return True
        if _small(w, body) and _rel(w, body, mid):
            return True
        # letra colada na fórmula, sem espaço (o x em negrito de f(x)): também faz parte
        return gap <= tight and len(t) <= 2 and t.isalpha()

    changed = True
    while changed:
        changed = False
        for i, w in enumerate(ws):
            if marked[i]:
                continue
            gl = w["x0"] - ws[i - 1]["x1"] if i > 0 else 1e9
            gr = ws[i + 1]["x0"] - w["x1"] if i + 1 < len(ws) else 1e9
            left = i > 0 and marked[i - 1] and gl <= near and joinable(i, gl)
            right = i + 1 < len(ws) and marked[i + 1] and gr <= near and joinable(i, gr)
            if left or right:
                marked[i] = changed = True
    return marked


def _attach_accents(ws: list[dict]) -> list[dict]:
    """O "ˆ" solto em cima do τ vira \\hat{\\tau}: some como palavra e fica marcado na letra de baixo."""
    out = [dict(w) for w in ws]
    keep = []
    for i, w in enumerate(out):
        cmd = _ACCENT_WORDS.get(w["text"])
        if cmd and len(out) > 1:
            cx = (w["x0"] + w["x1"]) / 2
            cands = [o for j, o in enumerate(out) if j != i and o["text"] not in _ACCENT_WORDS
                     and o["x0"] - 1 <= cx <= o["x1"] + 1 and o["top"] >= w["top"] - 1]
            if cands:
                base = min(cands, key=lambda o: abs((o["x0"] + o["x1"]) / 2 - cx))
                base["accent"] = cmd
                continue
        keep.append(w)
    return keep


def _group_metrics(ws: list[dict]) -> tuple[float, float]:
    sizes = sorted(w.get("size", 10) or 10 for w in ws)
    size = sizes[len(sizes) - 1 - (len(sizes) - 1) // 2]      # mediana puxando para o maior
    mains = [w for w in ws if abs((w.get("size", 10) or 10) - size) < 0.6] or ws
    return size, statistics.median(_y(w) for w in mains)


def _inline_fraction(run: list[dict], prev: dict | None, body: float, mid: float) -> str:
    """Fração pequena no meio do texto (½): numerador acima, denominador abaixo, um sobre o outro, e sem
    letra colada antes (senão é índice e expoente da letra)."""
    ups = [x for x in run if _y(x) < mid - 0.15 * body]
    downs = [x for x in run if _y(x) > mid + 0.08 * body]
    if not ups or not downs or len(ups) + len(downs) != len(run):
        return ""
    if prev is not None and run[0]["x0"] - prev["x1"] < 0.12 * body and not _OPERAND.fullmatch(prev["text"]):
        return ""
    u0, u1 = min(x["x0"] for x in ups), max(x["x1"] for x in ups)
    d0, d1 = min(x["x0"] for x in downs), max(x["x1"] for x in downs)
    overlap = min(u1, d1) - max(u0, d0)
    if overlap < 0.5 * min(u1 - u0, d1 - d0):
        return ""
    num = _span_tex(ups, *_group_metrics(ups))
    den = _span_tex(downs, *_group_metrics(downs))
    return f"\\frac{{{num}}}{{{den}}}"


def _span_tex(ws: list[dict], body: float, mid: float) -> str:
    """LaTeX de um trecho de fórmula. As palavras pequenas logo depois de uma letra formam o índice e o
    expoente dela (separados pela altura); cada grupo é montado do mesmo jeito, então índices de índices
    (b_{i,\\Delta_{n}}) e índice com expoente juntos (\\lambda_{i}^{(n)}) saem certos."""
    out = ""
    prev = None
    i = 0
    while i < len(ws):
        w = ws[i]
        if _small(w, body) and _rel(w, body, mid):
            j = i
            while j < len(ws) and _small(ws[j], body):
                j += 1
            run = ws[i:j]
            frac = _inline_fraction(run, prev, body, mid)
            if frac:
                out += (" " if out and not out.endswith((" ", "{", "(")) else "") + frac
                prev = run[-1]
                i = j
                continue
            subs = [x for x in run if (_rel(x, body, mid) or ("sub" if _y(x) >= mid else "sup")) == "sub"]
            sups = [x for x in run if x not in subs]
            for kind, group in (("_", subs), ("^", sups)):
                if group:
                    gsize, gmid = _group_metrics(group)
                    inner = _span_tex(group, gsize, gmid).replace("'", "\\prime ")
                    out += f"{kind}{{{inner}}}"
            prev = run[-1]
            i = j
            continue
        tex = _token_tex(w["text"], w.get("fontname", ""))
        if w.get("accent"):
            tex = f"\\{w['accent']}{{{tex.strip()}}}"
        gap = (w["x0"] - prev["x1"]) if prev is not None else 0
        out += (" " if out and gap > 0.18 * body and not out.endswith((" ", "{")) else "") + tex
        prev = w
        i += 1
    out = re.sub(r"[ ]{2,}", " ", out).strip()
    out = re.sub(r"\\cdot\s*\\cdot\s*\\cdot ?", r"\\cdots ", out)
    out = re.sub(r"([({\[]) ", r"\1", out)
    # "≠" e "∉" escritos como traço combinante + "=" / "∈" (U+0338): comando do LaTeX; traço solto sai
    out = re.sub("\u0338\\s*=", r"\\neq ", out)
    out = re.sub("\u0338\\s*\\\\in\\b", r"\\notin", out).replace("\u0338", "")
    out = re.sub(r"[ ]{2,}", " ", out)
    return re.sub(r" ([_^}),.;=+\-])", r"\1", out).strip()


def line_text(ws: list[dict]) -> str:
    """Texto da linha com as fórmulas em ``$…$``; sem fonte de matemática, igual ao de sempre."""
    if not ws or not has_math(ws):
        return " ".join(w["text"] for w in ws)
    ws = _attach_accents(ws)
    body, mid = _body(ws)
    marked = _mark(ws, body, mid)
    parts: list[str] = []
    i = 0
    while i < len(ws):
        if not marked[i]:
            parts.append(ws[i]["text"])
            i += 1
            continue
        j = i
        while j + 1 < len(ws) and marked[j + 1]:
            j += 1
        span = ws[i:j + 1]
        tex = _span_tex(span, body, mid)
        # sem nenhuma letra, número ou símbolo de matemática (só "−", "·"): fica texto comum
        if not tex or not any(_is_core(w) for w in span) \
                or not re.search(r"[A-Za-z0-9\\]", tex) or re.fullmatch(r"\\(?:cdot|ast|star|circ|mid)\s*", tex):
            parts.extend(w["text"] for w in span)
        else:
            # pontuação final da frase fica fora da fórmula
            trail = ""
            m = re.search(r"[.,;:]+$", tex)
            if m and not tex.endswith("\\."):
                trail, tex = m.group(0), tex[:m.start()].rstrip()
            parts.append(f"${tex}${trail}" if tex else trail)
        i = j + 1
    return " ".join(p for p in parts if p)


# --------------------------------------------------------------------------- #
# Docling (pacote IA de layout): as fórmulas no meio do texto no resultado dele
# --------------------------------------------------------------------------- #
_TEXT_LABELS = {"text", "paragraph", "list_item", "caption", "footnote", "section_header", "title"}
_LEAKED_TEXT = re.compile(r"\\text\s*\{[^{}]*\}")


def _plain(s: str) -> str:
    return re.sub(r"[^0-9A-Za-zÀ-ÿ]", "", s).lower()


_SYMBOL_FONT = re.compile(r"(?i)(?:^|\+)(?:CMSY|CMBSY|CMEX|MSAM|LMMathSymbols|LMMathExtension|txsy|pxsy|txex|pxex)")


def _plain_word(w: dict) -> str:
    """Texto da palavra para comparar com o do Docling: nas fontes de símbolos, letras minúsculas e números são
    símbolos (⟨ vem como "h", ≠ como "6", ‖ como "k") e o Docling já os decodificou; ficam de fora."""
    if _SYMBOL_FONT.search(w.get("fontname", "")):
        return re.sub(r"[^A-Z]", "", w["text"])
    return w["text"]


def _same_text(docling: str, ours: str) -> bool:
    """Mesmo parágrafo? Igual; as mesmas letras em outra ordem (índice e expoente empilhados: o Docling lê v¹ᵢ como
    "1i", nós como "i1"); ou quase igual (até 2% das letras diferentes, por símbolos que cada um lê de um jeito)."""
    if docling == ours or sorted(docling) == sorted(ours):
        return True
    if abs(len(docling) - len(ours)) > max(2, len(ours) // 50):
        return False
    import difflib

    return difflib.SequenceMatcher(None, docling, ours, autojunk=False).ratio() >= 0.98


def _region_lines(words: list[dict]) -> list[list[dict]]:
    from .pdf import _word_rows

    return _word_rows(words)


def _clean_model_formula(tex: str) -> str:
    """Tira frases que a IA de fórmulas puxou do texto em volta (\\text{is employed to construct…})."""
    def drop(m):
        inner = m.group(0)
        return "" if len(re.findall(r"[A-Za-zÀ-ÿ]{2,}", inner)) >= 4 else inner

    out = _LEAKED_TEXT.sub(drop, tex)
    out = re.sub(r"^\s*(?:\\\\|&|\s)+|(?:\\\\|&|\s)+$", "", out)
    return out if out.strip() else tex


def enrich_docling(doc, pdf_path) -> int:
    """Refaz, pelas fontes de matemática do PDF, o texto dos parágrafos do Docling que têm fórmulas no meio
    (o Docling os deixa como texto comum) e preenche as fórmulas destacadas que a IA não leu. Só troca quando
    o texto refeito bate com o do Docling (mesmas letras). Devolve quantos trechos mudaram."""
    from .pdf import WORD_GAP, _set_baseline

    changed = 0
    cache: dict[int, list[dict]] = {}
    from .pdfreader import open_pdf

    with open_pdf(pdf_path) as pdf:
        def page_words(no: int) -> list[dict]:
            if no not in cache:
                page = pdf.pages[no - 1]
                ws = page.extract_words(extra_attrs=["size", "fontname", "upright"], keep_blank_chars=False,
                                        return_chars=True, **WORD_GAP)
                for w in ws:
                    _set_baseline(w)
                cache[no] = ws if has_math(ws) else []
            return cache[no]

        for item, _level in doc.iterate_items():
            label = str(getattr(getattr(item, "label", None), "value", getattr(item, "label", "")))
            if label not in _TEXT_LABELS and label != "formula":
                continue
            if label == "formula" and getattr(item, "text", "").strip():
                cleaned = _clean_model_formula(item.text)
                if cleaned != item.text:
                    item.text = cleaned
                    changed += 1
                continue
            prov = (getattr(item, "prov", None) or [None])[0]
            if prov is None or not 1 <= prov.page_no <= len(pdf.pages):
                continue
            words = page_words(prov.page_no)
            if not words:
                continue
            height = doc.pages[prov.page_no].size.height
            box = prov.bbox.to_top_left_origin(height)
            inside = [w for w in words
                      if box.l - 1 <= (w["x0"] + w["x1"]) / 2 <= box.r + 1
                      and box.t - 1 <= (w["top"] + w["bottom"]) / 2 <= box.b + 1]
            if not inside or not has_math(inside):
                continue
            rows = _region_lines(inside)
            if label == "formula":
                tex = " ".join(_span_tex(r, *_body(r)) for r in rows).strip()
                if re.search(r"[A-Za-z0-9\\]", tex):
                    item.text = tex
                    item.orig = item.orig or tex
                    changed += 1
                continue
            plain_ours = _plain(" ".join(_plain_word(w) for r in rows for w in r))
            if not plain_ours or not _same_text(_plain(item.text), plain_ours):
                continue                       # região não bate com o texto do Docling: não mexe
            new = " ".join(line_text(r) for r in rows)
            new = re.sub(r"([a-zà-ÿ])- ([a-zà-ÿ])", r"\1\2", new)     # palavra quebrada no fim da linha
            if "$" in new and new != item.text:
                item.text = new
                changed += 1
    return changed


def unescape_math(md: str) -> str:
    """O Docling escapa "_" no texto todo; dentro das fórmulas ``$…$`` o "\\_" estraga o LaTeX."""
    from .postprocess import _MATH_INLINE

    return _MATH_INLINE.sub(lambda m: m.group(0).replace("\\_", "_"), md)
