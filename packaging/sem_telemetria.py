# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 dontstopbelieve — Markinho
"""Trava da montagem: o programa gerado não pode trazer nada que fale para fora.

Procura, em todos os arquivos do programa montado (bibliotecas, executáveis, código Python), endereços de
serviços de telemetria e rastreamento conhecidos. Se achar algum, a montagem para (código 1) e diz o arquivo.
Achado de 09/12/2026: o ONNX Runtime mandava telemetria para a Microsoft (ver SEGURANCA.md).

Além disso (``capabilities``), lista quais bibliotecas e executáveis do programa **são capazes** de acessar a rede,
pela tabela de importações de cada um, sem executá-los (ideia do REA, github.com/morluto/rea; código nosso): no
Linux, funções como ``connect``/``getaddrinfo``; no Windows, as DLLs de rede (``WS2_32``, ``WINHTTP``, ``WININET``…)
e o registro de eventos do sistema (ETW), que o Windows pode repassar à Microsoft; no macOS, as mesmas funções e o
``CFNetwork``. Cada um precisa estar em ``rede_permitida.txt`` com o motivo; um novo para a montagem.

Uso:  python packaging/sem_telemetria.py <pasta-ou-arquivo> [...]
      python packaging/sem_telemetria.py --inventario <pasta>     (só lista, para revisar)
"""
from __future__ import annotations

import os
import sys
from pathlib import Path

SIGNATURES = (
    b"events.data.microsoft.com", b"OneCollector", b"vortex.data.microsoft.com", b"Microsoft.ML.ONNXRuntime",
    b"google-analytics.com", b"googletagmanager.com", b"api.segment.io", b"ingest.sentry.io", b"posthog.com",
    b"api.mixpanel.com", b"api.amplitude.com", b"scarf.sh", b"datadoghq.com", b"bugsnag.com", b"rollbar.com",
    b"plausible.io", b"telemetry.huggingface",
)
_SUFFIXES = (".so", ".dll", ".pyd", ".dylib", ".exe", ".py", ".pyc", "")
# o que dá a um binário a capacidade de falar com outro computador
ELF_NET = {"connect", "getaddrinfo", "gethostbyname", "gethostbyname_r", "gethostbyname2", "getaddrinfo_a",
           "res_query", "res_search", "res_nquery", "__res_query", "curl_easy_perform", "curl_multi_perform"}
PE_NET_DLLS = {"ws2_32.dll", "wsock32.dll", "winhttp.dll", "wininet.dll", "dnsapi.dll", "urlmon.dll", "webio.dll",
               "iphlpapi.dll", "mswsock.dll", "httpapi.dll", "bcryptprimitives.dll"} - {"bcryptprimitives.dll"}
PE_ETW = {"eventregister", "eventwrite", "eventwritetransfer", "eventwriteex", "tracelogginregister"}
MACHO_NET = {"_connect", "_getaddrinfo", "_gethostbyname", "_CFSocketCreate", "_CFStreamCreatePairWithSocketToHost",
             "_nw_connection_create", "_CFURLCreateWithString"}
_CHUNK = 8 * 1024 * 1024


def _candidates(root: Path):
    if root.is_file():
        yield root
        return
    for d, _dirs, files in os.walk(root):
        for f in files:
            p = Path(d) / f
            if p.suffix.lower() in _SUFFIXES or ".so." in p.name:
                yield p


def _contains(path: Path) -> list[str]:
    """Assinaturas presentes no arquivo (lido em pedaços, com sobreposição para não perder as da emenda)."""
    found: set[str] = set()
    keep = max(len(s) for s in SIGNATURES)
    tail = b""
    try:
        with open(path, "rb") as fh:
            while True:
                chunk = fh.read(_CHUNK)
                if not chunk:
                    break
                buf = tail + chunk
                for s in SIGNATURES:
                    if s in buf:
                        found.add(s.decode())
                tail = buf[-keep:]
    except OSError:
        pass
    return sorted(found)


def scan(*roots: Path) -> dict[str, list[str]]:
    """{arquivo: [assinaturas]} de tudo o que fala (ou pode falar) com serviços de rastreamento."""
    out: dict[str, list[str]] = {}
    for root in roots:
        for p in _candidates(Path(root)):
            hits = _contains(p)
            if hits:
                out[str(p)] = hits
    return out


def _binary(path: Path) -> str | None:
    try:
        with open(path, "rb") as fh:
            head = fh.read(4)
    except OSError:
        return None
    if head == b"\x7fELF":
        return "elf"
    if head[:2] == b"MZ":
        return "pe"
    if head in (b"\xcf\xfa\xed\xfe", b"\xce\xfa\xed\xfe", b"\xca\xfe\xba\xbe"):
        return "macho"
    return None


def _elf_caps(path: Path) -> set[str]:
    from elftools.elf.elffile import ELFFile

    caps: set[str] = set()
    with open(path, "rb") as fh:
        elf = ELFFile(fh)
        sec = elf.get_section_by_name(".dynsym")
        if sec is None:
            return caps
        for sym in sec.iter_symbols():
            if sym["st_shndx"] == "SHN_UNDEF" and sym.name.split("@")[0] in ELF_NET:
                caps.add("rede:" + sym.name.split("@")[0])
    return caps


def _pe_caps(path: Path) -> set[str]:
    import pefile

    caps: set[str] = set()
    pe = pefile.PE(str(path), fast_load=True)
    pe.parse_data_directories(directories=[pefile.DIRECTORY_ENTRY["IMAGE_DIRECTORY_ENTRY_IMPORT"],
                                           pefile.DIRECTORY_ENTRY["IMAGE_DIRECTORY_ENTRY_DELAY_IMPORT"]])
    for attr in ("DIRECTORY_ENTRY_IMPORT", "DIRECTORY_ENTRY_DELAY_IMPORT"):
        for entry in getattr(pe, attr, []) or []:
            dll = entry.dll.decode("ascii", "replace").lower()
            if dll in PE_NET_DLLS:
                caps.add("rede:" + dll)
            for imp in entry.imports:
                name = (imp.name or b"").decode("ascii", "replace").lower()
                if name.startswith("traceloggingregister") or name in PE_ETW:
                    caps.add("eventos-windows:" + name)
    pe.close()
    return caps


def _macho_caps(path: Path) -> set[str]:
    import subprocess

    out = subprocess.run(["nm", "-u", str(path)], capture_output=True, text=True).stdout
    caps = {"rede:" + s.strip() for s in out.splitlines() if s.strip() in MACHO_NET}
    return caps


def capabilities(root: Path) -> dict[str, set[str]]:
    """{arquivo (relativo): {capacidades}} dos binários capazes de acessar a rede ou o registro de eventos."""
    out: dict[str, set[str]] = {}
    root = Path(root)
    for p in _candidates(root):
        kind = _binary(p)
        if kind is None:
            continue
        try:
            caps = {"elf": _elf_caps, "pe": _pe_caps, "macho": _macho_caps}[kind](p)
        except Exception as exc:  # noqa: BLE001  - arquivo que não dá para ler: entra como dúvida, não passa calado
            caps = {f"ilegivel:{exc.__class__.__name__}"}
        if caps:
            out[str(p.relative_to(root)) if root.is_dir() else p.name] = caps
    return out


def allowed(path: Path) -> list[tuple[str, str]]:
    """(padrão de nome de arquivo, motivo) de rede_permitida.txt."""
    rules = []
    for line in Path(path).read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if line and not line.startswith("#"):
            pat, _, why = line.partition("|")
            rules.append((pat.strip(), why.strip()))
    return rules


def unexplained(caps: dict[str, set[str]], rules: list[tuple[str, str]]) -> dict[str, set[str]]:
    """Binários com acesso à rede que não estão em rede_permitida.txt (comparado só pelo nome do arquivo)."""
    import fnmatch

    return {f: c for f, c in caps.items()
            if not any(fnmatch.fnmatch(Path(f).name.lower(), pat.lower()) for pat, _ in rules)}


def main(argv: list[str]) -> int:
    if argv[:1] == ["--inventario"]:
        for f, c in sorted(capabilities(Path(argv[1])).items()):
            print(f"{f}: {', '.join(sorted(c))}")
        return 0
    rc = 0
    rules = allowed(Path(__file__).with_name("rede_permitida.txt"))
    for root in map(Path, argv):
        bad = unexplained(capabilities(root), rules)
        if bad:
            rc = 1
            print("sem_telemetria: binário capaz de acessar a rede sem motivo registrado em rede_permitida.txt:")
            for f, c in sorted(bad.items()):
                print(f"  {f}: {', '.join(sorted(c))}")
    found = scan(*map(Path, argv))
    if not found:
        print("sem_telemetria: nenhum endereço de telemetria no programa.")
        return rc
    print("sem_telemetria: o programa traz código que fala para fora — montagem interrompida:")
    for f, sigs in sorted(found.items()):
        print(f"  {f}: {', '.join(sigs)}")
    return 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
