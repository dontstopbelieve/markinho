# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 dontstopbelieve — Markinho
"""Monitor de rede do Markinho (só Linux, precisa do ``strace``).

Roda um comando e vigia **todos** os processos e linhas de execução que ele criar, inclusive código nativo
(C/C++) que passa por fora do Python, e programas externos (Pandoc, Tesseract). Anota toda tentativa de falar
com outro computador: conexão TCP/UDP para endereço que não é deste computador, consulta de DNS e pedido
``CONNECT`` a um proxy. Termina com código 1 se houver qualquer tentativa.

Uso:  python tests/monitor_rede.py [--relatorio arquivo.txt] -- comando argumentos...
"""
from __future__ import annotations

import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

_INET = re.compile(r'sa_family=AF_INET6?, (?:sin6?_port)=htons\((\d+)\).*?(?:inet_addr\("([^"]+)"\)|inet_pton\(AF_INET6, "([^"]+)")')
_CONNECT_PROXY = re.compile(r'"CONNECT ([^ "\\]+)')
_EXEC = re.compile(r'^(\d+)\s+execve\("([^"]+)"')
_PID = re.compile(r"^(\d+)\s")
_CHILD = re.compile(r"^(\d+)\s+(?:clone3?|v?fork)\(.*=\s*(\d+)\s*$")


def _local(addr: str) -> bool:
    return addr.startswith("127.") or addr in ("::1", "0.0.0.0", "::") or addr.startswith("::ffff:127.")


def analyze(lines) -> list[str]:
    """Linhas do strace → tentativas de falar para fora (texto legível, uma por tentativa)."""
    prog: dict[str, str] = {}
    found: list[str] = []
    for ln in lines:
        m = _EXEC.match(ln)
        if m and "= 0" in ln.rsplit(")", 1)[-1]:
            prog[m.group(1)] = m.group(2)
        m = _CHILD.match(ln)
        if m and m.group(1) in prog:                 # linha de execução ou processo filho: mesmo programa
            prog.setdefault(m.group(2), prog[m.group(1)])
        pid = (_PID.match(ln) or [None, "?"])[1]
        who = prog.get(pid, f"processo {pid}")
        if "connect(" in ln or "sendto(" in ln or "sendmsg(" in ln:
            m = _INET.search(ln)
            if m:
                port, addr = m.group(1), m.group(2) or m.group(3)
                if not _local(addr):
                    kind = "DNS" if port == "53" else "conexão"
                    found.append(f"{kind} para {addr}:{port} ({who})")
            m = _CONNECT_PROXY.search(ln)
            if m:
                found.append(f"pedido ao proxy para {m.group(1)} ({who})")
    return found


def run(cmd: list[str], report: Path | None = None) -> int:
    if shutil.which("strace") is None:
        print("monitor_rede: instale o strace (apt-get install strace)", file=sys.stderr)
        return 2
    with tempfile.TemporaryDirectory() as tmp:
        log = Path(tmp) / "strace.txt"
        rc = subprocess.call(["strace", "-f", "-qq", "-s", "200", "-e", "trace=execve,clone,clone3,fork,vfork,connect,sendto,sendmsg",
                              "-e", "signal=none", "-o", str(log), *cmd])
        found = analyze(log.read_text(encoding="utf-8", errors="replace").splitlines())
    uniq = sorted(set(found))
    text = ("Nenhuma tentativa de acessar a rede.\n" if not uniq else
            f"{len(found)} tentativa(s) de acessar a rede:\n" + "\n".join(f"  - {u}" for u in uniq) + "\n")
    print(text, end="")
    if report:
        report.write_text(text, encoding="utf-8")
    if uniq:
        return 1
    return rc


if __name__ == "__main__":
    args = sys.argv[1:]
    report = None
    if args[:1] == ["--relatorio"]:
        report, args = Path(args[1]), args[2:]
    if args[:1] == ["--"]:
        args = args[1:]
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    sys.exit(run(args, report))
