# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 dontstopbelieve — Markinho
"""Relatório do lote: o que foi convertido, avisos e erros, em planilha (CSV) ou página (HTML)."""
from __future__ import annotations

import re

from .i18n import language, plural, tr

import csv
import datetime as dt
import html
from pathlib import Path

COLUMNS = [("arquivo", tr("Arquivo")), ("pasta", tr("Pasta")), ("situacao", tr("Situação")), ("motor", tr("Motor")),
           ("caracteres", tr("Caracteres")), ("imagens", tr("Imagens")), ("segundos", tr("Segundos")),
           ("paginas", tr("Páginas")), ("velocidade", tr("Páginas por segundo")),
           ("cobertura", tr("Cobertura do texto (%)")), ("palavras", tr("Palavras")), ("tabelas", tr("Tabelas")),
           ("paginas_ocr", tr("Páginas por OCR")), ("paginas_texto", tr("Páginas de texto")),
           ("em_branco", tr("Páginas em branco retiradas")), ("ilegiveis", tr("Trechos não inteligíveis")),
           ("revisar", tr("Páginas a revisar")), ("avisos", tr("Avisos")), ("erro", tr("Erro"))]
# situação de cada linha: o código fica em "estado" (não depende do idioma); "situacao" é o texto visível
STATES = {"ok": tr("Convertido"), "aviso": tr("Convertido com avisos"), "erro": tr("Erro"),
          "fila": tr("Na fila"), "convertendo": tr("Convertendo")}


def row(path: str, result=None, error: str = "", queued: bool = False) -> dict:
    p = Path(path)
    r = {"arquivo": p.name, "pasta": str(p.parent), "situacao": "", "motor": "", "caracteres": "",
         "imagens": "", "segundos": "", "paginas": "", "velocidade": "", "cobertura": "", "palavras": "", "tabelas": "",
         "paginas_ocr": "", "paginas_texto": "", "em_branco": "", "ilegiveis": "", "revisar": "", "avisos": "", "erro": error}
    if error:
        r["estado"] = "erro"
    elif result is not None:
        from .core import is_alert

        warn = any(is_alert(w) for w in result.warnings) or bool(result.review_pages)
        r.update(estado="aviso" if warn else "ok", motor=result.converter,
                 caracteres=len(result.markdown), imagens=len(result.assets), segundos=f"{result.seconds:.2f}",
                 revisar=", ".join(map(str, result.review_pages)), avisos=" | ".join(result.warnings))
        pages = page_count(result)
        if pages:
            r["paginas"] = pages
            r["velocidade"] = decimal(speed(pages, result.seconds) or 0)
        m = metrics(result)
        r.update(palavras=m["words"], tabelas=m["tables"], paginas_ocr=m.get("pages_ocr", ""),
                 paginas_texto=m.get("pages_text", ""), em_branco=m.get("pages_blank_removed", ""),
                 ilegiveis=result.markdown.count("[não inteligível]") or "")
        cov = getattr(result, "coverage", None)
        if cov is not None:
            from .coverage import percent_text

            r["cobertura"] = percent_text(cov.percent)
    else:
        r["estado"] = "fila" if queued else "convertendo"
    r["situacao"] = STATES[r["estado"]]
    return r


def needs_check(result) -> bool:
    """O documento convertido pede conferência: aviso de correção de caracteres, alerta ou páginas a revisar."""
    from .core import is_alert

    rep = result.fix_report
    return (rep is not None and bool(rep.warnings())) or any(is_alert(w) for w in result.warnings) \
        or bool(result.review_pages)


def page_count(result) -> int | None:
    """Páginas (ou slides) convertidas: pelas marcas de página do motor; senão, pelo arquivo original.
    Planilhas, Word e HTML não têm páginas fixas: devolve None (a velocidade não se aplica)."""
    starts = getattr(result, "page_starts", None) or []
    if starts:
        return len({p for p, _ in starts})
    meta = getattr(result, "metadata", None) or {}
    n = meta.get("pages") or meta.get("slides")
    return int(n) if isinstance(n, int) and n > 0 else None


_FRONT = re.compile(r"\A---\n.*?\n---\n", re.S)
_IMAGE = re.compile(r"!\[[^\]]*\]\([^)]*\)")
_TABLE_RULE = re.compile(r"^[ \t]*\|?[ \t]*:?-{3,}:?[ \t]*(\|[ \t]*:?-{3,}:?[ \t]*)+\|?[ \t]*$", re.M)   # sem \s: nada de retrocesso longo
_WORD = re.compile(r"[^\W_]+(?:[-'’][^\W_]+)*")


def metrics(result) -> dict:
    """Números do resultado: palavras, tabelas, imagens e, quando o motor informa, como as páginas foram lidas."""
    md = getattr(result, "markdown", "") or ""
    from .postprocess import strip_comments        # sem regex com ".*?": com milhares de "<!--" abertos travava

    body = strip_comments(_FRONT.sub("", md, count=1))
    body = re.sub(r"data:[\w/+.-]+;base64,[A-Za-z0-9+/=]+", " ", body)
    words = len(_WORD.findall(_IMAGE.sub(" ", body)))
    tables = len(_TABLE_RULE.findall(body)) + len(re.findall(r"<table\b", body, re.I))
    images = len(getattr(result, "assets", None) or {}) or len(_IMAGE.findall(body))
    out = {"words": words, "tables": tables, "images": images}
    for k in ("pages_text", "pages_ocr", "pages_blank_removed"):
        v = (getattr(result, "stats", None) or {}).get(k)
        if v:
            out[k] = v
    return out


def speed(pages: int | None, seconds: float) -> float | None:
    """Páginas por segundo (None sem páginas ou sem tempo medido)."""
    if not pages or seconds <= 0:
        return None
    return pages / seconds


def decimal(x: float, places: int = 1) -> str:
    """Número com a vírgula do idioma: 2,5 (português, espanhol) ou 2.5 (inglês)."""
    s = f"{x:.{places}f}"
    return s if language() == "en" else s.replace(".", ",")


def speed_text(pages: int | None, seconds: float) -> str:
    """“12 páginas em 6,1 s (2,0 páginas/s)”; vazio quando não se aplica."""
    v = speed(pages, seconds)
    if v is None:
        return ""
    if pages == 1:
        return tr("1 página em {0} s ({1} páginas/s)").format(decimal(seconds), decimal(v))
    return tr("{0} páginas em {1} s ({2} páginas/s)").format(pages, decimal(seconds), decimal(v))


def batch_speed_text(results, seconds: float) -> str:
    """Velocidade do lote: soma das páginas ÷ tempo de relógio do lote (conversões em paralelo contam uma vez)."""
    pages = sum(page_count(r) or 0 for r in results)
    return speed_text(pages, seconds)


def summary(rows: list[dict]) -> str:
    ok = sum(r.get("estado") in ("ok", "aviso") for r in rows)
    warn = sum(r.get("estado") == "aviso" for r in rows)
    bad = sum(r.get("estado") == "erro" for r in rows)
    files = plural(len(rows), tr("1 arquivo"), tr("{0} arquivos"))
    done = plural(ok, tr("1 convertido"), tr("{0} convertidos"))
    return tr("{0}: {1} ({2} com avisos), {3} com erro.").format(files, done, warn, bad)


def _safe_cell(v):
    """Nome de arquivo ou aviso que começa com = + - @ vira fórmula ao abrir no Excel: um apóstrofo na frente impede."""
    if isinstance(v, str) and v[:1] in ("=", "+", "-", "@", "\t", "\r"):
        return "'" + v
    return v


def to_csv(rows: list[dict], path: Path) -> None:
    """CSV com “;” e BOM: abre direto no Excel em português."""
    with open(path, "w", newline="", encoding="utf-8-sig") as fh:
        w = csv.writer(fh, delimiter=";")
        w.writerow([label for _, label in COLUMNS])
        for r in rows:
            w.writerow([_safe_cell(r.get(k, "")) for k, _ in COLUMNS])


def to_html(rows: list[dict], path: Path) -> None:
    head = "".join(f"<th>{html.escape(label)}</th>" for _, label in COLUMNS)
    body = []
    for r in rows:
        cls = {"erro": "erro", "aviso": "aviso"}.get(r.get("estado", ""), "")
        body.append(f'<tr class="{cls}">' + "".join(f"<td>{html.escape(str(r.get(k, '')))}</td>"
                                                   for k, _ in COLUMNS) + "</tr>")
    when = dt.datetime.now().strftime("%d/%m/%Y %H:%M")
    path.write_text(
        f"<!DOCTYPE html><html lang='{'pt-BR' if language() == 'pt' else language()}'><head><meta charset='utf-8'>"
        f"<title>{tr('Relatório do lote')} — Markinho</title>"
        "<style>body{font-family:system-ui,sans-serif;margin:2em}table{border-collapse:collapse;font-size:13px}"
        "th,td{border:1px solid #ccc;padding:4px 8px;text-align:left;vertical-align:top}th{background:#f0f2f0}"
        "tr.erro td{background:#fde8e8}tr.aviso td{background:#fff7d6}</style></head><body>"
        f"<h1>{tr('Relatório do lote')}</h1><p>Markinho — {when}. {html.escape(summary(rows))}</p>"
        f"<table><thead><tr>{head}</tr></thead><tbody>{''.join(body)}</tbody></table></body></html>",
        encoding="utf-8")
