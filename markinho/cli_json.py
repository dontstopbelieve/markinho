# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 dontstopbelieve — Markinho
"""Resposta organizada do terminal para assistentes de IA (`markinho ... --json`).

Com --json, o stdout recebe **só** um objeto JSON no fim (as mensagens para pessoas continuam no stderr). Assim um
assistente (Claude Code, Codex…) sabe, sem adivinhar pelo texto, o que deu certo, onde ficou cada arquivo, que
páginas revisar e o que falhou. Códigos de saída: 0 = tudo certo (pulados contam como certo), 1 = algum arquivo
falhou, 2 = comando mal escrito (opção inválida), 3 = algum arquivo espera a decisão do usuário sobre o alerta
de manipulação da IA (status ``needs_decision``: nada gravado; só o usuário decide). Ideia inspirada no CLI-Anything (HKUDS), sem código dele.

Campos estáveis: ``schema``, ``ok``, ``summary`` e, em cada item de ``files``, ``source``, ``status``
(ok/error/skipped), ``output``, ``engine``, ``review_pages``, ``error``. Os textos de ``warnings`` e ``error``
seguem o idioma do programa: decida pelos campos, não pelo texto.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

SCHEMA = 1


class JsonReport:
    def __init__(self) -> None:
        self.files: list[dict[str, Any]] = []
        self.extra: dict[str, Any] = {}

    def ok(self, source: str, res, output: Path | str | None = None, **extra: Any) -> dict[str, Any]:
        """Arquivo convertido. ``res`` é o ConversionResult; ``extra``: markdown, chunks, images, mapping…"""
        from .aitools import estimate_tokens
        from .report import page_count, speed

        entry: dict[str, Any] = {
            "source": str(source), "status": "ok", "output": str(output) if output is not None else None,
            "engine": res.engine, "converter": res.converter, "seconds": round(res.seconds, 2),
            "title": res.metadata.get("title") or res.title, "pages": res.metadata.get("pages"),
            "chars": len(res.markdown), "tokens_estimate": estimate_tokens(res.markdown),
            "warnings": list(res.warnings), "review_pages": sorted(set(res.review_pages)),
            "fixes": res.fix_report.total if res.fix_report is not None else 0,
        }
        from .report import metrics

        entry.update(metrics(res))       # words, tables, images; pages_text / pages_ocr / pages_blank_removed
        pages = page_count(res)
        if pages:
            entry["pages_converted"] = pages
            entry["pages_per_second"] = round(speed(pages, res.seconds) or 0, 2)
        cov = getattr(res, "coverage", None)
        if cov is not None:
            entry["coverage"] = {"percent": cov.percent, "words": cov.words, "found": cov.found, "unit": cov.unit,
                                 "missing": [{"page": p, "text": t} for p, t in cov.missing],
                                 "set_aside": dict(cov.set_aside), "pages_without_text": list(cov.pages_without_text)}
        inj = getattr(res, "injection", None)
        if inj is not None and inj.alert:
            entry["injection_alert"] = inj.to_dict()
        struck = getattr(res, "struck", None)
        if struck:
            mode = getattr(getattr(res, "output", None), "struck", "manter")
            entry["struck"] = {"count": len(struck), "mode": mode,
                               "probable": sum(1 for it in struck if not it.certain),
                               "items": [{"page": it.page, "text": it.text} for it in struck[:50]]}
        if res.anon_report is not None:
            entry["anonymized"] = {"replaced": dict(res.anon_report.counts),
                                   "still_identifying": dict(res.anon_report.residual)}
        entry.update({k: v for k, v in extra.items() if v is not None})
        self.files.append(entry)
        return entry

    def error(self, source: str, exc: BaseException | str) -> None:
        """Arquivo com erro: ``error`` (texto, como antes) + ``error_code`` (fixo, ver errors.py) e ``hint``."""
        from .errors import UNKNOWN, hint, to_json

        info = to_json(exc) if isinstance(exc, BaseException) else {"code": UNKNOWN, "message": str(exc),
                                                                     "hint": hint(UNKNOWN)}
        self.files.append({"source": str(source), "status": "error", "error": info["message"],
                           "error_code": info["code"], "hint": info["hint"]})

    def pending(self, source: str, res) -> None:
        """Itens amarelos sem decisão (tarja, riscado, comentários, alterações no .doc): nada gravado."""
        from .decisoes import waiting_answer

        self.files.append({"source": str(source), **waiting_answer(res),
                           "review_pages": sorted(set(res.review_pages))})

    def waiting(self, source: str, res) -> None:
        """Alerta de manipulação da IA sem decisão do usuário: nada gravado, nenhum texto entregue."""
        self.files.append({"source": str(source), "status": "needs_decision", "output": None,
                           "review_pages": sorted(set(res.review_pages)),
                           "injection_alert": res.injection.to_dict(),
                           "next_step": "Ask the user. Only the user decides: rerun with --com-alerta manter "
                                        "(keep the passages) or --com-alerta tirar (remove them)."})

    def skipped(self, source: str, reason: str, output: Path | str | None = None) -> None:
        self.files.append({"source": str(source), "status": "skipped", "reason": reason,
                           "output": str(output) if output is not None else None})

    def to_dict(self) -> dict[str, Any]:
        from . import __version__

        summary = {k: sum(1 for f in self.files if f["status"] == k)
                   for k in ("ok", "error", "skipped", "needs_decision")}
        return {"schema": SCHEMA, "markinho": __version__,
                "ok": summary["error"] == 0 and summary["needs_decision"] == 0, "summary": summary,
                "files": self.files, **self.extra}

    def dump(self, stream=None) -> None:
        stream = stream or sys.stdout
        json.dump(self.to_dict(), stream, ensure_ascii=False, indent=2)
        stream.write("\n")


def engines_dict() -> dict[str, Any]:
    """`--engines --json`: motores, OCR e formatos de exportação disponíveis."""
    from . import ocr
    from .engines import ENGINES
    from .exporter import available_formats

    engines = []
    for eng in ENGINES.values():
        ok, why = eng.available()
        engines.append({"id": eng.id, "available": ok, "detail": why, "license": eng.license or None,
                        "extensions": sorted(eng.extensions()) if ok else [],
                        "install": None if ok else eng.install_hint})
    return {"schema": SCHEMA, "engines": engines, "ocr": ocr.describe_status(),
            "export_formats": [f.id for f in available_formats()]}
