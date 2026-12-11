# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 dontstopbelieve — Markinho
"""Confere o Tesseract do Markinho no Linux e no macOS antes de ele entrar no instalador (como o
packaging/windows/tesseract_sem_rede.py faz no Windows):

1. nenhuma função de rede pedida ao sistema (socket, connect, getaddrinfo…): o executável não abre conexão;
2. só depende das bibliotecas básicas do sistema (nada de libcurl, libarchive, .so/.dylib de fora);
3. lê de verdade uma imagem com acentos (“Contrato de teste … ação”).

Uso: python packaging/tesseract/sem_rede_unix.py <pasta-do-tesseract>   (sai com erro se algo falhar)
"""
from __future__ import annotations

import re
import subprocess
import sys
import tempfile
from pathlib import Path

NETWORK = {"socket", "connect", "getaddrinfo", "gethostbyname", "gethostbyname_r", "gethostbyaddr", "bind", "listen",
           "accept", "accept4", "sendto", "recvfrom", "sendmsg", "recvmsg", "inet_pton", "inet_aton", "getnameinfo",
           "curl_easy_init", "archive_read_new"}
LINUX_OK = re.compile(r"^(?:libc|libm|libpthread|libdl|librt|ld-linux[\w.-]*|linux-vdso)\.so")
MAC_OK = re.compile(r"^/usr/lib/(?:libSystem|libc\+\+|libc\+\+abi|libz|libobjc)[\w.]*\.dylib$|^/System/Library/Frameworks/")


def imported_symbols(exe: Path) -> set[str]:
    cmd = ["nm", "-u", str(exe)] if sys.platform == "darwin" else ["nm", "-D", "--undefined-only", str(exe)]
    out = subprocess.run(cmd, capture_output=True, text=True, check=True).stdout
    names = set()
    for line in out.splitlines():
        name = line.split()[-1] if line.split() else ""
        name = name.split("@")[0].lstrip("_") if sys.platform == "darwin" else name.split("@")[0]
        if name:
            names.add(name)
    return names


def libraries(exe: Path) -> list[str]:
    if sys.platform == "darwin":
        out = subprocess.run(["otool", "-L", str(exe)], capture_output=True, text=True, check=True).stdout
        return [ln.strip().split(" (")[0] for ln in out.splitlines()[1:] if ln.strip()]
    out = subprocess.run(["readelf", "-d", str(exe)], capture_output=True, text=True, check=True).stdout
    return re.findall(r"\(NEEDED\)\s+Shared library: \[([^\]]+)\]", out)


def ocr_ok(folder: Path) -> str:
    from PIL import Image, ImageDraw, ImageFont

    im = Image.new("RGB", (1100, 160), "white")
    font = None
    for f in ("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", "/System/Library/Fonts/Supplemental/Arial.ttf",
              "/Library/Fonts/Arial Unicode.ttf", "/System/Library/Fonts/Helvetica.ttc"):
        if Path(f).is_file():
            font = ImageFont.truetype(f, 56)           # fonte com “ç” e “ã”
            break
    if font is None:
        font = ImageFont.load_default(size=56)
    ImageDraw.Draw(im).text((20, 40), "Contrato de teste: ação", fill="black", font=font)
    with tempfile.TemporaryDirectory() as tmp:
        png = Path(tmp) / "ocr.png"
        im.save(png)
        r = subprocess.run([str(folder / "tesseract"), str(png), "stdout", "--tessdata-dir", str(folder / "tessdata"),
                            "-l", "por"], capture_output=True, text=True, timeout=120,
                           env={"OMP_THREAD_LIMIT": "1", "PATH": "/usr/bin:/bin"})
    return r.stdout.strip()


def main(folder: Path) -> int:
    exe = folder / "tesseract"
    bad = sorted(imported_symbols(exe) & NETWORK)
    libs = libraries(exe)
    other = [x for x in libs if not (MAC_OK if sys.platform == "darwin" else LINUX_OK).search(x)]
    text = ocr_ok(folder) if (folder / "tessdata" / "por.traineddata").is_file() else "(sem por.traineddata)"
    print("bibliotecas:", libs)
    print("funções de rede pedidas ao sistema:", bad or "nenhuma")
    print("OCR:", text)
    if "Contrato" in text and "ação" not in text:
        print("aviso: o acento não saiu certo nesta imagem de teste (confira a fonte usada)")
    ok = not bad and not other and "Contrato" in text
    if other:
        print("bibliotecas fora do sistema:", other)
    if not ok:
        print("REPROVADO: o Tesseract não pode entrar no instalador assim")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main(Path(sys.argv[1]).resolve()))
