# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 dontstopbelieve — Markinho
"""Busca atualizações de tudo o que está no mapa (mapa.json) e diz o que mudou. Ferramenta de desenvolvimento:
acessa a internet (PyPI, Hugging Face, GitHub) e nunca vai no programa.

Compara a versão travada (restricoes.txt, versao.json, revisões fixadas no código, SHAs das ações) com a mais nova
publicada. Não troca nada: cada versão nova vira um candidato que precisa passar pelo portão (portao.py).

Uso:  python packaging/atualizar/verificar.py [--saida relatorio.md] [--so pypi|hf|git|actions]
"""
from __future__ import annotations

import json
import re
import subprocess
import sys
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
_VER = re.compile(r"^v?(\d+(?:\.\d+)*)$")


def _get_json(url: str):
    req = urllib.request.Request(url, headers={"User-Agent": "markinho-verificar"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.loads(r.read().decode("utf-8"))


def _key(v: str):
    return tuple(int(x) for x in re.findall(r"\d+", v)[:6])


def travadas() -> dict[str, str]:
    """{pacote (minúsculas, - no lugar de _): versão} de restricoes.txt."""
    out = {}
    p = HERE / "restricoes.txt"
    if p.is_file():
        for line in p.read_text(encoding="utf-8").splitlines():
            m = re.match(r"^([A-Za-z0-9_.\-]+)==([^\s;#]+)", line.strip())
            if m:
                out[m.group(1).lower().replace("_", "-")] = m.group(2)
    return out


def pypi(item: dict, locked: dict[str, str]) -> dict:
    name = item["pacote"]
    data = _get_json(f"https://pypi.org/pypi/{name}/json")
    latest = data["info"]["version"]
    atual = locked.get(name.lower().replace("_", "-"))
    return {"atual": atual or "NÃO TRAVADO", "nova": latest,
            "muda": atual is None or _key(latest) > _key(atual),
            "notas": data["info"].get("project_urls") or {}}


def _git_tags(repo: str) -> list[tuple[str, str]]:
    out = subprocess.run(["git", "ls-remote", "--tags", repo], capture_output=True, text=True, timeout=120).stdout
    tags = {}
    for line in out.splitlines():
        sha, ref = line.split("\t")
        name = ref.rsplit("/", 1)[-1]
        peeled = name.endswith("^{}")
        name = name.removesuffix("^{}")
        if _VER.match(name) and (peeled or name not in tags):
            tags[name] = sha
    return sorted(tags.items(), key=lambda kv: _key(kv[0]))


def _git_head(repo: str) -> str:
    out = subprocess.run(["git", "ls-remote", repo, "HEAD"], capture_output=True, text=True, timeout=120).stdout
    return out.split("\t")[0] if out else "?"


def git(item: dict) -> dict:
    repo = item["repo"]
    pinned = None
    vj = ROOT / "packaging" / "tesseract" / "versao.json"
    if vj.is_file():
        for comp in json.loads(vj.read_text(encoding="utf-8")).values():
            if isinstance(comp, dict) and comp.get("repo") == repo:
                pinned = comp["tag"]
    tags = _git_tags(repo)
    if not tags:                                   # repositório sem versões marcadas (tessdata): compara o commit
        return {"atual": "NÃO FIXADO" if "NÃO" in item.get("fixado_em", "") else item.get("fixado_em"),
                "nova": _git_head(repo)[:12], "muda": True, "notas": {}}
    latest = tags[-1][0]
    return {"atual": pinned or "NÃO FIXADO", "nova": latest, "muda": pinned is None or _key(latest) > _key(pinned),
            "notas": {"releases": repo + "/releases"}}


def hf(item: dict) -> dict:
    repo = item["repo"]
    info = _get_json(f"https://huggingface.co/api/models/{repo}")
    found = set()
    for f in list((ROOT / "markinho").glob("*.py")) + [ROOT / "packaging" / "build.py"]:
        found |= set(re.findall(re.escape(repo.split("/")[-1]) + r"/resolve/([0-9a-f]{40})",
                                f.read_text(encoding="utf-8")))
    atual = ", ".join(sorted(x[:12] for x in found)) or "NÃO FIXADO"
    return {"atual": atual, "nova": f"{info.get('sha', '?')[:12]} ({str(info.get('lastModified', ''))[:10]})",
            "muda": not found or info.get("sha") not in found, "notas": {"modelo": f"https://huggingface.co/{repo}"}}


def actions() -> list[dict]:
    rows = []
    uses = set()
    for wf in (ROOT / ".github" / "workflows").glob("*.yml"):
        uses |= set(re.findall(r"uses:\s*([\w.-]+/[\w.-]+)@([0-9a-f]{40})\s*#\s*(v[\d.]+)", wf.read_text()))
    for repo, sha, tag in sorted(uses):
        tags = _git_tags(f"https://github.com/{repo}")
        latest = tags[-1][0] if tags else "?"
        rows.append({"id": f"actions:{repo}", "atual": tag, "nova": latest,
                     "muda": bool(tags) and _key(latest) > _key(tag), "notas": {}})
    return rows


def main(argv: list[str]) -> int:
    out_path = Path(argv[argv.index("--saida") + 1]) if "--saida" in argv else None
    only = argv[argv.index("--so") + 1] if "--so" in argv else None
    mapa = json.loads((HERE / "mapa.json").read_text(encoding="utf-8"))
    locked = travadas()
    rows = []
    for item in mapa["itens"]:
        kind = item["tipo"]
        if only and kind != only:
            continue
        try:
            if kind == "pypi":
                r = pypi(item, locked)
            elif kind == "git":
                r = git(item)
            elif kind == "hf":
                r = hf(item)
            else:
                continue
        except Exception as exc:  # noqa: BLE001  - um item com problema não derruba o relatório
            r = {"atual": "?", "nova": f"erro: {exc.__class__.__name__}", "muda": False, "notas": {}}
        rows.append({"id": item["id"], **r, "portoes": item.get("portoes", []), "risco": item.get("risco", "")})
    if not only or only == "actions":
        rows += [{**r, "portoes": ["testes"], "risco": "atualizar só pelo SHA da versão marcada"} for r in actions()]
    lines = ["# Atualizações disponíveis", "",
             "Cada linha marcada é um **candidato**: só entra depois de passar pelo portão "
             "(`python packaging/atualizar/portao.py`) e da aprovação do dono.", "",
             "| | Item | Usamos | Mais nova | Portões | Atenção |", "|---|---|---|---|---|---|"]
    for r in sorted(rows, key=lambda r: (not r["muda"], r["id"])):
        flag = "⬆" if r["muda"] else ""
        if "NÃO" in str(r["atual"]):
            flag = "⚠"
        lines.append(f"| {flag} | {r['id']} | {r['atual']} | {r['nova']} | {', '.join(r['portoes'])} | {r['risco']} |")
    internos = [i for i in mapa["itens"] if i["tipo"] == "interno"]
    lines += ["", "## Nossas ferramentas (ajuste/treino)", "",
              "Não têm “versão nova” de fora: melhoram por ajuste ou treino nosso, sempre pelo portão "
              "(com o portão `sem_vies`: nada dos benchmarks no treino).", ""]
    lines += [f"- **{i['id']}** — {i['onde']}: {i['o_que_ajusta']} ({i['risco']})" for i in internos]
    text = "\n".join(lines) + "\n"
    if out_path:
        out_path.write_text(text, encoding="utf-8")
    print(text)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
