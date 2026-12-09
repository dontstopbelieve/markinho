# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 dontstopbelieve — Markinho
"""Trava as versões: grava em restricoes.txt a versão exata de cada pacote (e de tudo o que ele puxa) que está
instalada AGORA — rode só num ambiente que acabou de passar pelo portão (portao.py).

Os instaladores e os testes no GitHub instalam com ``-c packaging/atualizar/restricoes.txt``: nenhuma versão nova
entra sozinha (foi assim que o ONNX Runtime 1.29, com telemetria, entrou em 09/12/2026). Uma restrição só vale para
o pacote que for instalado; pacotes de um sistema só (ex.: bibliotecas da NVIDIA) não atrapalham os outros.

Uso:  python packaging/atualizar/travar.py
"""
from __future__ import annotations

import re
import sys
from importlib.metadata import PackageNotFoundError, distribution
from pathlib import Path

from packaging.requirements import Requirement

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
ARQUIVOS = ("requirements-padrao.txt", "requirements-completa.txt", "requirements-dev.txt")
# nunca travar (nem instalar): o que foi tirado do Markinho por falar com fora
PROIBIDOS = {"onnxruntime", "onnxruntime-gpu", "magika", "markitdown", "rapidocr", "rapidocr-onnxruntime", "easyocr",
             "opentelemetry-sdk", "sentry-sdk", "posthog", "segment-analytics-python", "mixpanel"}
PROIBIDOS_PREFIXO = ("opentelemetry-exporter",)        # o MCP exige só a interface do OpenTelemetry, que sem isto não envia


def _norm(name: str) -> str:
    return re.sub(r"[-_.]+", "-", name).lower()


def raizes() -> list[Requirement]:
    out = []
    for arq in ARQUIVOS:
        for line in (ROOT / arq).read_text(encoding="utf-8").splitlines():
            line = line.split("#", 1)[0].strip()
            if line and not line.startswith("-"):
                out.append(Requirement(line))
    return out


def fechamento() -> dict[str, str]:
    """{pacote: versão instalada} de tudo o que as raízes puxam, com os extras pedidos."""
    seen: dict[str, str] = {}
    todo = [(r.name, frozenset(r.extras)) for r in raizes()]
    done = set()
    while todo:
        name, extras = todo.pop()
        key = (_norm(name), extras)
        if key in done:
            continue
        done.add(key)
        try:
            dist = distribution(name)
        except PackageNotFoundError:
            continue
        seen[_norm(dist.metadata["Name"])] = dist.version
        for req in dist.requires or []:
            r = Requirement(req)
            envs = [{"extra": ""}] + [{"extra": e} for e in extras]
            if r.marker is None or any(r.marker.evaluate(env) for env in envs):
                todo.append((r.name, frozenset(r.extras)))
    return seen


def main() -> int:
    pins = fechamento()
    bad = sorted(n for n in pins if n in PROIBIDOS or n.startswith(PROIBIDOS_PREFIXO))
    if bad:
        print(f"travar: pacotes proibidos instalados e puxados por alguém: {bad} — resolva antes de travar")
        return 1
    lines = ["# Versões aprovadas pelo portão (packaging/atualizar). Gerado por travar.py; não edite à mão.",
             "# Instalar sempre com: pip install -c packaging/atualizar/restricoes.txt -r requirements-<edição>.txt"]
    lines += [f"{name}=={ver}" for name, ver in sorted(pins.items())]
    (HERE / "restricoes.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"travar: {len(pins)} pacotes travados em restricoes.txt")
    return 0


if __name__ == "__main__":
    sys.exit(main())
