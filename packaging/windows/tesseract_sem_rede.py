# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 dontstopbelieve — Markinho
"""Tesseract do Windows sem nada que acesse a rede (montagem do instalador).

Hoje o Tesseract é montado por nós sem libcurl (packaging/tesseract): aqui fica a conferência. Se um dia a pasta vier
de uma distribuição pronta, como antes: a distribuição do Tesseract para Windows vem compilada com o libcurl, que deixa o programa abrir imagens por endereço
da internet, e traz as ferramentas de treino (glib, pango…). O Markinho só passa arquivos locais, mas a regra é
inegociável: nada que se comunique para fora. Então, na pasta copiada para o instalador:

1. o ``libcurl-*.dll`` é trocado por um nosso, gerado aqui, com as mesmas funções que o ``tesseract.exe`` importa,
   todas sem fazer nada (devolvem 0: “sem conexão”); o Tesseract segue funcionando com arquivos;
2. só ficam o ``tesseract.exe`` e as DLLs que ele realmente carrega (seguindo as importações), mais os dados;
3. o resultado é conferido: nenhuma DLL que sobrar pode importar as bibliotecas de rede do Windows.

Uso:  python packaging/windows/tesseract_sem_rede.py <pasta-do-tesseract> [--cc gcc]
"""
from __future__ import annotations

import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

NET_DLLS = {"ws2_32.dll", "wsock32.dll", "winhttp.dll", "wininet.dll", "dnsapi.dll", "urlmon.dll", "webio.dll",
            "iphlpapi.dll", "mswsock.dll", "httpapi.dll"}
_KEEP_DIRS = {"tessdata", "tessdata_best", "doc"}
# nenhuma exceção: o Tesseract do Markinho é montado sem o visualizador de depuração (GRAPHICS_DISABLED)
ALLOWED: tuple[str, ...] = ()


def imports(path: Path) -> dict[str, list[str]]:
    """{dll (minúsculas): [funções]} que o binário importa (tabela normal e de carga atrasada)."""
    import pefile

    pe = pefile.PE(str(path), fast_load=True)
    pe.parse_data_directories(directories=[pefile.DIRECTORY_ENTRY["IMAGE_DIRECTORY_ENTRY_IMPORT"],
                                           pefile.DIRECTORY_ENTRY["IMAGE_DIRECTORY_ENTRY_DELAY_IMPORT"]])
    out: dict[str, list[str]] = {}
    for attr in ("DIRECTORY_ENTRY_IMPORT", "DIRECTORY_ENTRY_DELAY_IMPORT"):
        for entry in getattr(pe, attr, []) or []:
            names = [i.name.decode("ascii") for i in entry.imports if i.name]
            out.setdefault(entry.dll.decode("ascii", "replace").lower(), []).extend(names)
    pe.close()
    return out


def closure(folder: Path, start: Path) -> set[str]:
    """Nomes (minúsculas) das DLLs da pasta que o executável carrega, direta ou indiretamente."""
    local = {p.name.lower(): p for p in folder.glob("*.dll")}
    seen: set[str] = set()
    todo = [start]
    while todo:
        for dll in imports(todo.pop()):
            if dll in local and dll not in seen:
                seen.add(dll)
                todo.append(local[dll])
    return seen


def stub_source(functions: list[str]) -> str:
    """C de uma DLL com as funções pedidas, todas devolvendo 0 (para o libcurl: “ponteiro nulo” / “sem erro”)."""
    lines = ["/* Gerado por tesseract_sem_rede.py: substitui o libcurl; nenhuma funcao acessa a rede. */"]
    for name in sorted(set(functions)):
        if not name.replace("_", "").isalnum():
            raise ValueError(f"nome de função inesperado: {name!r}")
        lines.append(f"__declspec(dllexport) void *{name}(void) {{ return 0; }}")
    return "\n".join(lines) + "\n"


def build_stub(functions: list[str], dest: Path, cc: str) -> None:
    with tempfile.TemporaryDirectory() as tmp:
        src = Path(tmp) / "curl_vazio.c"
        src.write_text(stub_source(functions), encoding="ascii")
        subprocess.run([cc, "-shared", "-O2", "-s", "-o", str(dest), str(src)], check=True)


def clean(folder: Path, cc: str = "gcc") -> list[str]:
    """Aplica os três passos na pasta do Tesseract; devolve o que foi removido."""
    exe = folder / "tesseract.exe"
    if not exe.is_file():
        raise SystemExit(f"tesseract.exe não encontrado em {folder}")
    keep = closure(folder, exe)
    wanted: dict[str, list[str]] = {}            # funções do libcurl usadas por QUALQUER binário que fica
    for user in [exe] + [folder / d for d in keep]:
        for dll, funcs in imports(user).items():
            if dll.startswith("libcurl"):
                wanted.setdefault(dll, []).extend(funcs)
    for dll, funcs in wanted.items():
        build_stub(funcs, folder / dll, cc)
        print(f"tesseract_sem_rede: {dll} trocado por um sem rede ({len(set(funcs))} funções)")
    keep = closure(folder, exe)                  # o nosso não carrega libssh2, libpsl…: saem
    removed = []
    for p in sorted(folder.iterdir()):
        name = p.name.lower()
        if p.is_dir():
            if name not in _KEEP_DIRS:
                shutil.rmtree(p)
                removed.append(p.name + "/")
        elif p.suffix.lower() in (".exe", ".dll") and p != exe and name not in keep:
            p.unlink()
            removed.append(p.name)
    bad = {dll: sorted(set(imports(folder / dll)) & NET_DLLS) for dll in keep}
    bad = {k: v for k, v in bad.items() if v and not any(k.startswith(a) for a in ALLOWED)}
    exe_net = sorted(set(imports(exe)) & NET_DLLS)
    if exe_net:
        bad["tesseract.exe"] = exe_net
    if bad:
        raise SystemExit(f"tesseract_sem_rede: ainda há acesso à rede: {bad}")
    print(f"tesseract_sem_rede: {len(removed)} arquivos removidos; ficaram tesseract.exe + {len(keep)} DLLs")
    return removed


if __name__ == "__main__":
    args = sys.argv[1:]
    cc = "gcc"
    if "--cc" in args:
        i = args.index("--cc")
        cc = args[i + 1]
        del args[i:i + 2]
    clean(Path(args[0]), cc)
