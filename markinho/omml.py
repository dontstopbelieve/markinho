# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 dontstopbelieve — Markinho
"""Equações do Word e do PowerPoint (Office Math, OMML) → LaTeX.

O Office guarda cada equação como uma árvore (fração, potência, raiz, somatório…), não como texto.
Sem esta tradução, o texto da equação simplesmente sumia do Markdown. Escrito do zero a partir da
especificação ECMA-376 (parte 1, capítulo 22.1); nenhum código de terceiros.

Uso: ``to_latex(elemento_oMath)`` → ``"\\frac{a}{b}"``; ``markdown(elemento)`` já devolve com ``$…$``
(na linha) ou ``$$…$$`` (equação destacada, ``m:oMathPara``).
"""
from __future__ import annotations

import re

M = "{http://schemas.openxmlformats.org/officeDocument/2006/math}"
_W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
_A = "{http://schemas.openxmlformats.org/drawingml/2006/main}"

# --------------------------------------------------------------------------- #
# Caracteres → comandos do LaTeX
# --------------------------------------------------------------------------- #
_GREEK = {
    "α": "alpha", "β": "beta", "γ": "gamma", "δ": "delta", "ε": "varepsilon", "ϵ": "epsilon", "ǫ": "epsilon", "ζ": "zeta",
    "η": "eta", "θ": "theta", "ϑ": "vartheta", "ι": "iota", "κ": "kappa", "λ": "lambda", "μ": "mu", "µ": "mu",
    "ν": "nu", "ξ": "xi", "π": "pi", "ϖ": "varpi", "ρ": "rho", "ϱ": "varrho", "σ": "sigma", "ς": "varsigma",
    "τ": "tau", "υ": "upsilon", "φ": "varphi", "ϕ": "phi", "χ": "chi", "ψ": "psi", "ω": "omega",
    "Γ": "Gamma", "Δ": "Delta", "Θ": "Theta", "Λ": "Lambda", "Ξ": "Xi", "Π": "Pi", "Σ": "Sigma",
    "Υ": "Upsilon", "Φ": "Phi", "Ψ": "Psi", "Ω": "Omega", "∆": "Delta", "\u2126": "Omega",
}
_SYMBOLS = {
    "≤": "leq", "≥": "geq", "≠": "neq", "≈": "approx", "≡": "equiv", "∼": "sim", "≃": "simeq", "≅": "cong",
    "∝": "propto", "±": "pm", "∓": "mp", "×": "times", "÷": "div", "·": "cdot", "⋅": "cdot", "∘": "circ",
    "∞": "infty", "∂": "partial", "∇": "nabla", "∈": "in", "∉": "notin", "∋": "ni", "⊂": "subset",
    "⊃": "supset", "⊆": "subseteq", "⊇": "supseteq", "∪": "cup", "∩": "cap", "∅": "emptyset", "∀": "forall",
    "∃": "exists", "∄": "nexists", "¬": "neg", "∧": "wedge", "∨": "vee", "→": "to", "←": "leftarrow",
    "↔": "leftrightarrow", "⇒": "Rightarrow", "⇐": "Leftarrow", "⇔": "Leftrightarrow", "↦": "mapsto",
    "↑": "uparrow", "↓": "downarrow", "…": "ldots", "⋯": "cdots", "⋮": "vdots", "⋱": "ddots", "ℓ": "ell",
    "ℏ": "hbar", "⊥": "perp", "∥": "parallel", "⊕": "oplus", "⊗": "otimes", "⊙": "odot", "∠": "angle",
    "∖": "setminus", "≪": "ll", "≫": "gg", "⊢": "vdash", "∣": "mid", "⟨": "langle", "⟩": "rangle",
    "⌊": "lfloor", "⌋": "rfloor", "⌈": "lceil", "⌉": "rceil", "√": "surd", "∑": "sum", "∏": "prod",
    "∫": "int", "∮": "oint", "≺": "prec", "≻": "succ", "⪯": "preceq", "⪰": "succeq", "≔": "coloneqq",
    "∎": "blacksquare", "□": "square", "△": "triangle", "★": "star", "†": "dagger", "‡": "ddagger",
    "ℜ": "Re", "ℑ": "Im", "ℵ": "aleph", "℘": "wp", "⊤": "top", "∗": "ast", "≜": "triangleq",
}
_PLAIN = {"−": "-", "′": "'", "″": "''", "‴": "'''", "‖": "\\|", "°": "^{\\circ}", "ℝ": "\\mathbb{R}",
          "ℕ": "\\mathbb{N}", "ℤ": "\\mathbb{Z}", "ℚ": "\\mathbb{Q}", "ℂ": "\\mathbb{C}", "ℙ": "\\mathbb{P}",
          "{": "\\{", "}": "\\}", "%": "\\%", "#": "\\#", "&": "\\&", "$": "\\$", "_": "\\_",
          "\\": "\\backslash ", "~": "\\sim ", "^": "\\hat{}", "\u00a0": " ", "\u2009": "\\,",
          "\u2000": "\\enspace ", "\u2001": "\\quad ", "\u2002": "\\enspace ", "\u2003": "\\quad ",
          "\u2007": "\\,", "\u2008": "\\,", "\u202f": "\\,", "\u3000": "\\quad ",
          "\u2004": "\\;", "\u2005": "\\:", "\u2006": "\\,", "\u200a": "\\,", "\u205f": "\\:",
          "\u200b": "", "\u2061": "", "\u2062": "", "\u2063": ""}
# letras gregas maiúsculas iguais às latinas: Α → A
_PLAIN.update({g: lat for g, lat in zip("ΑΒΕΖΗΙΚΜΝΟΡΤΧ", "ABEZHIKMNOPTX")})

FUNCTIONS = {"sin", "cos", "tan", "cot", "sec", "csc", "arcsin", "arccos", "arctan", "sinh", "cosh", "tanh",
             "coth", "log", "ln", "lg", "exp", "lim", "max", "min", "sup", "inf", "det", "dim", "ker", "deg",
             "gcd", "arg", "Pr", "hom", "liminf", "limsup"}
_LIMIT_OPS = {"lim", "max", "min", "sup", "inf", "liminf", "limsup", "argmax", "argmin"}

_NARY = {"∑": "sum", "∏": "prod", "∐": "coprod", "∫": "int", "∬": "iint", "∭": "iiint", "∮": "oint",
         "∯": "oiint", "⋃": "bigcup", "⋂": "bigcap", "⋁": "bigvee", "⋀": "bigwedge", "⨁": "bigoplus",
         "⨂": "bigotimes", "⨀": "bigodot", "⨄": "biguplus"}
_ACCENTS = {"\u0302": "hat", "\u0303": "tilde", "\u0304": "bar", "\u0305": "bar", "\u0307": "dot",
            "\u0308": "ddot", "\u20db": "dddot", "\u20d7": "vec", "\u030c": "check", "\u0306": "breve",
            "\u0301": "acute", "\u0300": "grave", "\u20d6": "overleftarrow", "\u20e1": "overleftrightarrow",
            "^": "hat", "~": "tilde", "¯": "bar", "‾": "bar", "→": "vec", "˙": "dot", "¨": "ddot"}
_DELIMS = {"(": "(", ")": ")", "[": "[", "]": "]", "{": "\\{", "}": "\\}", "|": "|", "‖": "\\|",
           "⟨": "\\langle", "⟩": "\\rangle", "〈": "\\langle", "〉": "\\rangle", "⌊": "\\lfloor",
           "⌋": "\\rfloor", "⌈": "\\lceil", "⌉": "\\rceil", "": "."}


_FONTS = {"double-struck": "mathbb", "script": "mathcal", "fraktur": "mathfrak", "sans-serif": "mathsf",
          "monospace": "mathtt"}


def _char(ch: str) -> str:
    if "\U0001d400" <= ch <= "\U0001d7ff" or ch == "\u210e":
        # letras matemáticas do Unicode (𝑥, 𝐀, 𝛼 — a Cambria Math do Word grava assim): letra comum
        import unicodedata

        plain = unicodedata.normalize("NFKC", ch)
        if plain != ch:
            return _char(plain) if len(plain) == 1 else plain
    if ch in _PLAIN:
        return _PLAIN[ch]
    name = _GREEK.get(ch) or _SYMBOLS.get(ch)
    return f"\\{name} " if name else ch


def latex_text(text: str) -> str:
    """Texto de uma parte da equação, com os símbolos trocados por comandos do LaTeX."""
    return "".join(_char(c) for c in text)


# --------------------------------------------------------------------------- #
# Árvore OMML → LaTeX
# --------------------------------------------------------------------------- #
def _name(el) -> str:
    tag = el.tag if isinstance(el.tag, str) else ""
    return tag.rsplit("}", 1)[-1] if tag.startswith(M) else ""


def _val(el, path: str, default: str | None = None) -> str | None:
    """Atributo m:val de uma propriedade (ex.: ``m:fPr/m:type``)."""
    node = el.find(path.replace("m:", M))
    if node is None:
        return default
    return node.get(M + "val", node.get("val", default if default is not None else ""))


def _on(el, path: str) -> bool:
    """Propriedade liga/desliga do OMML: presente sem valor = ligada."""
    v = _val(el, path)
    return v is not None and v.lower() not in ("0", "off", "false")


def _child(el, name: str):
    return el.find(M + name)


def _group(text: str) -> str:
    """Põe entre chaves quando precisa (x^{2} sim; \\alpha^{2} e x^{2} sem chaves extras na base)."""
    t = text.strip()
    if len(t) == 1 or re.fullmatch(r"\\[A-Za-z]+", t) or (t.startswith("{") and _balanced_outer(t)):
        return t
    return "{" + t + "}"


def _balanced_outer(t: str) -> bool:
    depth = 0
    for i, c in enumerate(t):
        depth += c == "{"
        depth -= c == "}"
        if depth == 0 and i < len(t) - 1:
            return False
    return t.endswith("}")


def _arg(el, name: str) -> str:
    node = _child(el, name)
    return _conv(node).strip() if node is not None else ""


def _run(el) -> str:
    text = "".join(t.text or "" for t in el.iter(M + "t"))
    if not text:
        return ""
    word = text.strip()
    plain = _val(el, "m:rPr/m:sty") == "p"
    # texto comum no meio da equação ("se", "para todo x"): \text{} mantém os espaços e acentos
    if _on(el, "m:rPr/m:nor") or (plain and re.search(r"[A-Za-zÀ-ÖØ-öø-ÿ]{2,}\s+\S", word)) or \
            re.search(r"[À-ÖØ-öø-ÿ]", word):
        return "\\text{" + text.replace("{", "\\{").replace("}", "\\}") + "}"
    if word in FUNCTIONS:
        return f"\\{word} "
    font = _FONTS.get(_val(el, "m:rPr/m:scr", "") or "")
    if font and word:
        return f"\\{font}{{{latex_text(word).strip()}}}"
    style = _val(el, "m:rPr/m:sty", "") or ""
    if style in ("b", "bi") and word:
        return ("\\mathbf{" if style == "b" else "\\boldsymbol{") + latex_text(word).strip() + "}"
    if plain and re.fullmatch(r"[A-Za-z]{2,}", word):
        return "\\mathrm{" + word + "}"
    return latex_text(text)


def _nary(el) -> str:
    pr = _child(el, "naryPr")
    chr_ = _val(pr, "m:chr", "∫") if pr is not None else "∫"
    cmd = "\\" + _NARY[chr_] if chr_ in _NARY else latex_text(chr_ or "∫").strip()
    out = cmd
    if pr is None or not _on(pr, "m:subHide"):
        sub = _arg(el, "sub")
        if sub:
            out += "_{" + sub + "}"
    if pr is None or not _on(pr, "m:supHide"):
        sup = _arg(el, "sup")
        if sup:
            out += "^{" + sup + "}"
    return out + " " + _arg(el, "e")


def _delim(el) -> str:
    pr = _child(el, "dPr")
    beg = _val(pr, "m:begChr", "(") if pr is not None else "("
    end = _val(pr, "m:endChr", ")") if pr is not None else ")"
    sep = _val(pr, "m:sepChr", "|") if pr is not None else "|"
    parts = [_conv(e).strip() for e in el.findall(M + "e")]
    sep_tex = f" {_DELIMS.get(sep, latex_text(sep).strip())} " if len(parts) > 1 else ""
    inner = sep_tex.join(parts)
    left = _DELIMS.get(beg, latex_text(beg).strip())
    right = _DELIMS.get(end, latex_text(end).strip())
    return f"\\left{left} {inner} \\right{right}"


def _func(el) -> str:
    name_el = _child(el, "fName")
    name = _conv(name_el).strip() if name_el is not None else ""
    plain = re.sub(r"\\mathrm\{(\w+)\}", r"\1", name).strip()
    if plain in FUNCTIONS:
        name = f"\\{plain}"
    elif re.fullmatch(r"[A-Za-z]{2,}", plain):
        name = "\\operatorname{" + plain + "}"
    return name + " " + _group(_arg(el, "e")) if _arg(el, "e") else name


def _lim_low(el) -> str:
    base = _arg(el, "e")
    lim = _arg(el, "lim")
    if lim == "⏟":                      # chave por baixo, do jeito que o Pandoc grava
        return "\\underbrace{" + base + "}"
    if base.startswith("\\underbrace{") and _balanced_outer(base[len("\\underbrace"):]):
        return f"{base}_{{{lim}}}"
    plain = re.sub(r"\\(mathrm|operatorname)\{(\w+)\}", r"\2", base).strip().lstrip("\\").strip()
    if plain in _LIMIT_OPS:
        cmd = f"\\{plain}" if plain in FUNCTIONS else "\\operatorname*{" + plain + "}"
        return f"{cmd}_{{{lim}}}"
    return f"\\underset{{{lim}}}{{{base}}}"


def _acc(el) -> str:
    pr = _child(el, "accPr")
    chr_ = _val(pr, "m:chr", "\u0302") if pr is not None else "\u0302"
    cmd = _ACCENTS.get(chr_, "hat")
    return f"\\{cmd}{{{_arg(el, 'e')}}}"


def _bar(el) -> str:
    pos = _val(el, "m:barPr/m:pos", "bot")
    return ("\\overline{" if pos == "top" else "\\underline{") + _arg(el, "e") + "}"


def _group_chr(el) -> str:
    pr = _child(el, "groupChrPr")
    chr_ = _val(pr, "m:chr", "\u23df") if pr is not None else "\u23df"
    pos = _val(pr, "m:pos", "bot") if pr is not None else "bot"
    body = _arg(el, "e")
    if chr_ == "\u23df":
        return "\\underbrace{" + body + "}"
    if chr_ == "\u23de":
        return "\\overbrace{" + body + "}"
    sym = latex_text(chr_).strip()
    return f"\\overset{{{sym}}}{{{body}}}" if pos == "top" else f"\\underset{{{sym}}}{{{body}}}"


def _matrix(el) -> str:
    rows = []
    for mr in el.findall(M + "mr"):
        rows.append(" & ".join(_conv(e).strip() for e in mr.findall(M + "e")))
    return "\\begin{matrix} " + " \\\\ ".join(rows) + " \\end{matrix}"


def _eq_array(el) -> str:
    lines = [_conv(e).strip() for e in el.findall(M + "e")]
    return "\\begin{aligned} " + " \\\\ ".join(lines) + " \\end{aligned}"


def _fraction(el) -> str:
    kind = _val(el, "m:fPr/m:type", "bar")
    num, den = _arg(el, "num"), _arg(el, "den")
    if kind == "lin":
        return f"{_group(num)}/{_group(den)}"
    if kind == "noBar":
        return f"{{{num} \\atop {den}}}"
    return f"\\frac{{{num}}}{{{den}}}"


def _conv(el) -> str:
    name = _name(el)
    if name in ("", "oMath", "e", "num", "den", "sub", "sup", "deg", "lim", "fName", "box", "phant") or \
            name.endswith("Pr"):
        if name.endswith("Pr"):
            return ""
        if not name:        # parte de outro formato no meio da equação (ex.: w:r): só o texto
            if el.tag == _W + "r" or el.tag == _A + "r":
                text = "".join(t.text or "" for t in el.iter() if t.tag in (_W + "t", _A + "t"))
                return "\\text{" + text + "}" if text.strip() else ""
            return "".join(_conv(c) for c in el)
        return "".join(_conv(c) for c in el)
    if name == "r":
        return _run(el)
    if name == "f":
        return _fraction(el)
    if name == "sSup":
        return f"{_group(_arg(el, 'e'))}^{{{_arg(el, 'sup')}}}"
    if name == "sSub":
        return f"{_group(_arg(el, 'e'))}_{{{_arg(el, 'sub')}}}"
    if name == "sSubSup":
        return f"{_group(_arg(el, 'e'))}_{{{_arg(el, 'sub')}}}^{{{_arg(el, 'sup')}}}"
    if name == "sPre":
        return f"{{}}_{{{_arg(el, 'sub')}}}^{{{_arg(el, 'sup')}}}{_group(_arg(el, 'e'))}"
    if name == "rad":
        deg = _arg(el, "deg")
        hide = _on(el, "m:radPr/m:degHide")
        return (f"\\sqrt[{deg}]" if deg and not hide else "\\sqrt") + "{" + _arg(el, "e") + "}"
    if name == "nary":
        return _nary(el)
    if name == "d":
        return _delim(el)
    if name == "func":
        return _func(el)
    if name == "limLow":
        return _lim_low(el)
    if name == "limUpp":
        base, lim = _arg(el, "e"), _arg(el, "lim")
        if lim == "⏞":
            return "\\overbrace{" + base + "}"
        if base.startswith("\\overbrace{") and _balanced_outer(base[len("\\overbrace"):]):
            return f"{base}^{{{lim}}}"
        return f"\\overset{{{lim}}}{{{base}}}"
    if name == "acc":
        return _acc(el)
    if name == "bar":
        return _bar(el)
    if name == "groupChr":
        return _group_chr(el)
    if name == "borderBox":
        return "\\boxed{" + _arg(el, "e") + "}"
    if name == "m":
        return _matrix(el)
    if name == "eqArr":
        return _eq_array(el)
    if name == "oMathPara":
        return " \\\\ ".join(_conv(c).strip() for c in el.findall(M + "oMath"))
    return "".join(_conv(c) for c in el)


_TEXT = re.compile(r"\\text\{(?:[^{}\\]|\\.)*\}")


def _tidy(tex: str) -> str:
    # os trechos \text{...} ficam como estão (os espaços dentro deles contam)
    saved: list[str] = []

    def keep(m):
        saved.append(m.group(0))
        return f"\x00{len(saved) - 1}\x00"

    tex = _TEXT.sub(keep, tex)
    tex = re.sub(r"[ \t]+", " ", tex).strip()
    tex = re.sub(r" ([_^}),.;=+\-])", r"\1", tex)       # "\alpha _" → "\alpha_" (sem mudar o sentido)
    tex = re.sub(r"\\left\( ", r"\\left(", tex).replace("{ ", "{")
    return re.sub("\x00(\\d+)\x00", lambda m: saved[int(m.group(1))], tex)


def to_latex(el) -> str:
    """LaTeX de um ``m:oMath`` ou ``m:oMathPara`` (sem os cifrões)."""
    return _tidy(_conv(el))


def is_display(el) -> bool:
    return _name(el) == "oMathPara"


def markdown(el) -> str:
    """Equação pronta para o Markdown: ``$…$`` na linha, ``$$…$$`` destacada (vazia → "")."""
    tex = to_latex(el)
    if not tex:
        return ""
    return f"\n\n$$\n{tex}\n$$\n\n" if is_display(el) else f"${tex}$"
