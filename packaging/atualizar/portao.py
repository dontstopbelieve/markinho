# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 dontstopbelieve — Markinho
"""Portão de atualização: testa um candidato (versão nova de fora, ajuste ou treino nosso) e dá o veredito.

Só aprova o que **melhora alguma coisa** (ou corrige segurança) **sem piorar nada**:

1. testes       — a bateria inteira passa;
2. rede         — monitor de rede na bateria e no uso real: zero tentativas;
3. telemetria   — (com --montado) o programa montado passa por sem_telemetria.py;
4. licenca      — pacotes novos ou trocados têm licença permissiva;
5. qualidade    — cada medição configurada roda e é comparada com a nota de referência: nenhuma cai além da
                  tolerância; para aprovar, pelo menos uma sobe além dela (ou o candidato é de segurança);
6. sem_vies     — (treino/ajuste interno, com --treino) nenhum arquivo dos benchmarks entre os dados de treino.

O veredito nunca muda o repositório: o dono decide. Depois do “sim”, ``--aceitar`` guarda as notas novas como
referência e ``travar.py`` trava as versões.

Os benchmarks e os resultados ficam FORA do repositório: o portão lê ``~/.config/markinho/bancada.json``:

    {"tolerancia": 0.002,
     "medicoes": {"odl_padrao": {"comando": "...", "resultado": "/caminho/notas.json"}},   # notas.json: {"geral": 0.86, ...}
     "referencia": {"odl_padrao": {"geral": 0.8623}},
     "pastas_benchmark": ["/caminho/odl/pdfs", "/caminho/olmbench/pdfs"]}

Uso:  python packaging/atualizar/portao.py --candidato "pdfplumber 0.11.11" [--tipo externo|interno|seguranca]
         [--so testes,rede,qualidade] [--montado build/dist-padrao/Markinho] [--treino pasta] [--aceitar]
"""
from __future__ import annotations

import datetime as _dt
import hashlib
import json
import os
import subprocess
import sys
from dataclasses import dataclass, field
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
CONFIG = Path(os.environ.get("MARKINHO_BANCADA", Path.home() / ".config" / "markinho" / "bancada.json"))
RELATORIOS = Path(os.environ.get("MARKINHO_RELATORIOS", Path.home() / ".local" / "share" / "markinho-dev" / "relatorios"))
PERMISSIVAS = ("mit", "bsd", "apache", "psf", "python software foundation", "isc", "zlib", "mpl", "lgpl",
               "unlicense", "public domain", "cdla-permissive", "hpnd", "0bsd", "wtfpl", "cc0")
PROIBIDAS = ("agpl", "gpl-3", "gplv3", "gpl-2", "gplv2", "gnu general public", "sspl", "busl", "commons clause")


@dataclass
class Passo:
    nome: str
    ok: bool
    detalhe: str
    melhora: list[str] = field(default_factory=list)
    notas: dict = field(default_factory=dict)


def _run(cmd: list[str] | str, shell: bool = False, timeout: int = 7200) -> tuple[int, str]:
    env = dict(os.environ, QT_QPA_PLATFORM="offscreen")
    p = subprocess.run(cmd, cwd=ROOT, shell=shell, capture_output=True, text=True, timeout=timeout, env=env)
    return p.returncode, (p.stdout + p.stderr)[-3000:]


def passo_testes() -> Passo:
    rc, out = _run([sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider"])
    last = [ln for ln in out.splitlines() if "passed" in ln or "failed" in ln][-1:] or ["?"]
    return Passo("testes", rc == 0, last[0])


def passo_rede() -> Passo:
    mon = [sys.executable, "tests/monitor_rede.py", "--"]
    rc1, out1 = _run(mon + [sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider"])
    rc2, out2 = _run(mon + [sys.executable, "tests/cenario_uso.py"])
    tent = [ln for ln in (out1 + out2).splitlines() if "tentativa" in ln.lower()]
    return Passo("rede", rc1 == 0 and rc2 == 0, "; ".join(tent) or "monitor sem resposta")


def passo_telemetria(montado: Path) -> Passo:
    rc, out = _run([sys.executable, "packaging/sem_telemetria.py", str(montado)])
    return Passo("telemetria", rc == 0, out.strip().splitlines()[-1] if out.strip() else "?")


def _licenca(dist) -> str:
    meta = dist.metadata
    text = " ".join(filter(None, [meta.get("License-Expression"), meta.get("License")]
                           + [c for c in meta.get_all("Classifier") or [] if c.startswith("License")]))
    return text.lower()[:300]


def passo_licenca() -> Passo:
    """Pacotes instalados que não estão (ou estão em outra versão) em restricoes.txt: licença permissiva?"""
    from importlib.metadata import distributions

    sys.path.insert(0, str(HERE))
    from travar import _norm
    from verificar import travadas

    locked = travadas()
    novos, ruins = [], []
    for d in distributions():
        name = _norm(d.metadata["Name"] or "")
        if name and locked and locked.get(name) != d.version:
            lic = _licenca(d)
            novos.append(f"{name} {d.version}")
            if any(b in lic for b in PROIBIDAS) or not any(g in lic for g in PERMISSIVAS):
                ruins.append(f"{name} {d.version} ({lic[:60] or 'sem licença declarada'})")
    detalhe = f"{len(novos)} novos/trocados" + (f"; a conferir: {ruins}" if ruins else "")
    return Passo("licenca", not ruins, detalhe)


def passo_qualidade(cfg: dict) -> Passo:
    tol = float(cfg.get("tolerancia", 0.002))
    ref = cfg.get("referencia", {})
    piores, melhoras, notas, falhas = [], [], {}, []
    for nome, med in cfg.get("medicoes", {}).items():
        rc, out = _run(med["comando"], shell=True, timeout=int(med.get("limite_s", 7200)))
        if rc != 0:
            falhas.append(f"{nome}: comando falhou")
            continue
        got = json.loads(Path(med["resultado"]).read_text(encoding="utf-8"))
        notas[nome] = got
        for k, v in got.items():
            base = ref.get(nome, {}).get(k)
            if base is None:
                continue
            if v < base - tol:
                piores.append(f"{nome}.{k}: {base:.4f} → {v:.4f}")
            elif v > base + tol:
                melhoras.append(f"{nome}.{k}: {base:.4f} → {v:.4f}")
    if not cfg.get("medicoes"):
        return Passo("qualidade", False, f"sem medições configuradas em {CONFIG}")
    ok = not piores and not falhas
    det = "; ".join(falhas + [f"PIOROU {p}" for p in piores] + [f"melhorou {m}" for m in melhoras]) or "igual"
    return Passo("qualidade", ok, det, melhoras, notas)


def _hashes(pasta: Path) -> dict[str, str]:
    out = {}
    for p in Path(pasta).rglob("*"):
        if p.is_file():
            out[hashlib.sha256(p.read_bytes()).hexdigest()] = str(p)
    return out


def passo_sem_vies(treino: Path, cfg: dict) -> Passo:
    """Regra do projeto: nunca treinar nos benchmarks. Compara o conteúdo (SHA-256), não o nome."""
    bench: dict[str, str] = {}
    for pasta in cfg.get("pastas_benchmark", []):
        bench.update(_hashes(Path(pasta)))
    if not bench:
        return Passo("sem_vies", False, f"sem pastas_benchmark em {CONFIG}: não dá para provar")
    dup = [bench[h] for h in _hashes(treino) if h in bench]
    return Passo("sem_vies", not dup, f"{len(dup)} arquivo(s) de benchmark no treino: {dup[:5]}" if dup else
                 "nenhum arquivo dos benchmarks nos dados de treino")


def veredito(passos: list[Passo], tipo: str) -> str:
    if any(not p.ok for p in passos):
        return "REPROVADO"
    if tipo != "seguranca" and not any(p.melhora for p in passos) and any(p.nome == "qualidade" for p in passos):
        return "SEM GANHO (não piora, mas também não melhora: não recomendado)"
    return "APROVADO PELO PORTÃO — aguarda a aprovação do dono"


def main(argv: list[str]) -> int:
    def arg(name, default=None):
        return argv[argv.index(name) + 1] if name in argv else default

    candidato = arg("--candidato", "sem nome")
    tipo = arg("--tipo", "externo")
    cfg = json.loads(CONFIG.read_text(encoding="utf-8")) if CONFIG.is_file() else {}
    so = set(arg("--so", "testes,rede,licenca,qualidade").split(","))
    passos: list[Passo] = []
    if "testes" in so:
        passos.append(passo_testes())
    if "rede" in so:
        passos.append(passo_rede())
    if arg("--montado"):
        passos.append(passo_telemetria(Path(arg("--montado"))))
    if "licenca" in so:
        passos.append(passo_licenca())
    if "qualidade" in so:
        passos.append(passo_qualidade(cfg))
    if arg("--treino"):
        passos.append(passo_sem_vies(Path(arg("--treino")), cfg))
    v = veredito(passos, tipo)
    hoje = _dt.datetime.now().strftime("%Y-%m-%d %H:%M")
    rel = [f"# Portão — {candidato}", "", f"{hoje} · tipo: {tipo}", "", f"**Veredito: {v}**", "",
           "| Passo | Resultado | Detalhe |", "|---|---|---|"]
    rel += [f"| {p.nome} | {'ok' if p.ok else 'FALHOU'} | {p.detalhe} |" for p in passos]
    text = "\n".join(rel) + "\n"
    RELATORIOS.mkdir(parents=True, exist_ok=True)
    slug = "".join(c if c.isalnum() else "-" for c in candidato.lower())[:50]
    (RELATORIOS / f"{_dt.date.today()}-{slug}.md").write_text(text, encoding="utf-8")
    print(text)
    if "--aceitar" in argv:
        if not v.startswith("APROVADO"):
            print("portão: --aceitar recusado: o candidato não foi aprovado")
            return 1
        for p in passos:
            for nome, notas in p.notas.items():
                cfg.setdefault("referencia", {})[nome] = notas
        CONFIG.parent.mkdir(parents=True, exist_ok=True)
        CONFIG.write_text(json.dumps(cfg, indent=2, ensure_ascii=False), encoding="utf-8")
        print(f"portão: notas novas guardadas como referência em {CONFIG}; agora rode travar.py e faça o commit")
    return 0 if v.startswith("APROVADO") else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
