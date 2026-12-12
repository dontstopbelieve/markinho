# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 dontstopbelieve — Markinho
"""Lista de versões de tudo o que vai dentro de cada versão do Markinho (só na montagem; não vai no programa como
código, só o VERSOES.md gerado).

Cada instalador leva ``VERSOES.md`` (pasta do programa) e a release recebe uma cópia por sistema
(``<arquivo>-versoes.md``): programas embutidos, modelos de IA (repositório e commit fixados), pacotes extras atuais
(versão e SHA-256) e bibliotecas Python. As notas da release (``python packaging/versoes.py notas``) mostram os
pacotes desta versão e apontam para essas listas.
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
if str(ROOT / "packaging") not in sys.path:
    sys.path.insert(0, str(ROOT / "packaging"))
import os  # noqa: E402

os.environ["MARKINHO_LANG"] = "pt"          # listas e notas da release sempre em português

_COMMIT = re.compile(r"/(?:resolve|raw)/([0-9a-f]{40})/")


def _hf(url: str) -> str:
    """repo@commit de um endereço do Hugging Face fixado por commit."""
    m = re.search(r"huggingface\.co/([^/]+/[^/]+)/resolve/([0-9a-f]{40})/", url)
    return f"{m.group(1)} @ {m.group(2)[:12]}" if m else url


def modelos() -> list[tuple[str, str, str]]:
    """(modelo, de onde vem e versão fixada, onde fica) de cada modelo: embutido ou em pacote extra."""
    import baixar_modelos as bm
    from markinho import ocr, tablemodel

    out = [(f"PP-OCR ({nome})", _hf(url), "embutido") for nome, (url, _sha) in sorted(ocr.PPOCR_FILES.items())
           if nome.endswith(".onnx")]
    out.append(("SLANet-plus (tabelas)", _hf(tablemodel.MODEL_URL), "embutido"))
    for kind, onde in (("fast", "embutido (português e inglês) e pacote Idiomas"), ("best", "embutido e pacote Idiomas")):
        repo, commit = bm.FIXOS[f"tessdata_{kind}"]
        out.append((f"Idiomas do Tesseract ({kind})", f"{repo} @ {commit[:12]}", onde))
    for key, onde in (("docling-layout", "pacote IA de layout"), ("docling-tabelas", "pacote IA de layout"),
                      ("docling-formulas", "pacote Fórmulas")):
        repo, commit = bm.FIXOS[key]
        out.append((f"Docling ({key.split('-', 1)[1]})", f"{repo} @ {commit[:12]}", onde))
    return out


def pacotes(sums: dict[str, str]) -> list[tuple[str, str, str, str]]:
    """(pacote, versão, arquivo, SHA-256) dos pacotes atuais desta versão do programa."""
    from markinho.packs import PACKS

    return [(pk.name, pk.version, pk.file_name(), sums.get(pk.file_name(), "(ainda não publicado)")) for pk in PACKS]


def programas(pandoc: str | None) -> list[tuple[str, str]]:
    data = json.loads((ROOT / "packaging" / "tesseract" / "versao.json").read_text(encoding="utf-8"))
    out = [("Python", sys.version.split()[0])]
    for nome in ("tesseract", "leptonica"):
        item = data[nome]
        out.append((nome.capitalize(), f"{item['tag']} (commit {item['commit'][:12]}, {item['licenca']})"))
    out.append(("Pandoc", pandoc or "?"))
    return out


def markdown(*, version: str, system: str, built: str, pandoc: str | None,
             dists: list[tuple[str, str, str]], sums: dict[str, str]) -> str:
    """Texto do VERSOES.md."""
    lines = [f"# Markinho {version} — {system}", "",
             f"Montado em {built}. Tudo abaixo vai dentro desta versão; nada é baixado depois.", "",
             "## Programas embutidos", "", "| Programa | Versão |", "|---|---|"]
    lines += [f"| {a} | {b} |" for a, b in programas(pandoc)]
    lines += ["", "## Modelos de IA (versão fixada por commit)", "", "| Modelo | Origem @ commit | Onde |",
              "|---|---|---|"]
    lines += [f"| {a} | {b} | {c} |" for a, b, c in modelos()]
    lines += ["", "## Pacotes extras atuais desta versão", "",
              "Instalados à parte (Ferramentas › Pacotes extras). Ao abrir, o Markinho avisa se o seu pacote for mais "
              "antigo que estes.", "", "| Pacote | Versão | Arquivo | SHA-256 |", "|---|---|---|---|"]
    lines += [f"| {a} | {b} | `{c}` | `{d}` |" for a, b, c, d in pacotes(sums)]
    lines += ["", "## Bibliotecas Python", "", "| Biblioteca | Versão | Licença |", "|---|---|---|"]
    lines += [f"| {n} | {v} | {lic or '—'} |" for n, v, lic in sorted(dists, key=lambda d: d[0].lower())]
    return "\n".join(lines) + "\n"


def notas() -> str:
    """Parte das notas da release com os pacotes desta versão e onde ver as versões de tudo."""
    from markinho.packs import PACKS, PACKS_PAGE

    fixo = (ROOT / "packaging" / "notas_release.md").read_text(encoding="utf-8").rstrip() + "\n\n"
    lines = ["## Versões desta release", "",
             "Cada arquivo `…-versoes.md` desta página lista a versão exata de tudo o que vai dentro do instalador "
             "daquele sistema: programas (Tesseract, Pandoc), modelos de IA (fixados por commit), pacotes extras e "
             "bibliotecas. A mesma lista fica na pasta do programa (`VERSOES.md`).", "",
             f"**Pacotes extras atuais** ([página de pacotes]({PACKS_PAGE})). Para atualizar o programa, instale por "
             "cima: configurações e pacotes são mantidos. Se um pacote seu for mais antigo, o Markinho avisa ao abrir.",
             "", "| Pacote | Versão | Arquivo |", "|---|---|---|"]
    lines += [f"| {pk.name} | {pk.version} | `{pk.file_name()}` |" for pk in PACKS]
    return fixo + "\n".join(lines) + "\n"


if __name__ == "__main__":
    if sys.argv[1:] == ["notas"]:
        sys.stdout.write(notas())
        raise SystemExit(0)
    print(__doc__, file=sys.stderr)
    raise SystemExit(2)
