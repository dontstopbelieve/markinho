# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 dontstopbelieve — Markinho
"""Monta o Tesseract do Markinho a partir do código oficial, sem nada que acesse a rede (Windows, Linux e macOS).

O código do Tesseract e da Leptonica não é alterado: só a montagem é nossa, com as opções de ``versao.json``:
sem libcurl (``DISABLE_CURL``), sem o visualizador de depuração que usa a rede (``GRAPHICS_DISABLED``), sem as
ferramentas de treino e sem libarchive. As bibliotecas de imagem (libpng, libjpeg-turbo, libtiff, libwebp, giflib,
openjpeg, zlib) vêm do vcpkg numa versão fixa. Cada código baixado é conferido pelo commit anotado.

No Linux e no macOS tudo é ligado dentro de um executável só (bibliotecas estáticas): nada de .so/.dylib para
levar junto nem para assinar; no Linux também a libstdc++ vai dentro (roda em distribuições mais antigas).

Para atualizar, siga packaging/tesseract/VERSAO.md.

Uso: python packaging/tesseract/montar.py <pasta-de-trabalho> <pasta-de-saída>
(Windows: Visual Studio e CMake; Linux: gcc, CMake, pkg-config; macOS: Xcode e CMake)
"""
from __future__ import annotations

import json
import os
import platform
import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
WINDOWS = os.name == "nt"
MACOS = sys.platform == "darwin"
ARM = platform.machine().lower() in ("arm64", "aarch64")
MAC_MIN = "11.0"          # macOS mais antigo atendido (o mesmo do app)
TRIPLET = "x64-windows" if WINDOWS else ("arm64" if ARM else "x64") + ("-osx" if MACOS else "-linux") + "-markinho"


def unix_triplet(folder: Path) -> Path:
    """Triplet do vcpkg só nosso: bibliotecas estáticas e, no Mac, a versão mínima do sistema."""
    folder.mkdir(parents=True, exist_ok=True)
    lines = [f"set(VCPKG_TARGET_ARCHITECTURE {'arm64' if ARM else 'x64'})", "set(VCPKG_CRT_LINKAGE dynamic)",
             "set(VCPKG_LIBRARY_LINKAGE static)"]
    if MACOS:
        lines += ["set(VCPKG_CMAKE_SYSTEM_NAME Darwin)", f"set(VCPKG_OSX_ARCHITECTURES {'arm64' if ARM else 'x86_64'})",
                  f"set(VCPKG_OSX_DEPLOYMENT_TARGET {MAC_MIN})"]
    else:
        lines += ["set(VCPKG_CMAKE_SYSTEM_NAME Linux)", "set(VCPKG_C_FLAGS -fPIC)", "set(VCPKG_CXX_FLAGS -fPIC)"]
    (folder / f"{TRIPLET}.cmake").write_text("\n".join(lines) + "\n", encoding="utf-8")
    return folder


def run(cmd: list[str], cwd: Path | None = None) -> None:
    print("+", " ".join(map(str, cmd)), flush=True)
    subprocess.run([str(c) for c in cmd], cwd=cwd, check=True)


def fetch(repo: str, tag: str, commit: str, dest: Path) -> Path:
    """Baixa o código na versão marcada e confere o commit (uma marca trocada de lugar para a montagem)."""
    if not (dest / ".git").is_dir():
        run(["git", "clone", "--depth", "1", "--branch", tag, repo, dest])
    got = subprocess.run(["git", "rev-parse", "HEAD"], cwd=dest, capture_output=True, text=True,
                         check=True).stdout.strip()
    if got != commit:
        raise SystemExit(f"{repo} {tag}: commit {got} não é o anotado em versao.json ({commit})")
    return dest


def overlay_cmake(work: Path) -> list[str]:
    return [f"-DVCPKG_OVERLAY_TRIPLETS={work / 'triplets'}"]


def cmake_flags(opts: dict[str, str]) -> list[str]:
    return [f"-D{k}={v}" for k, v in opts.items()]


def main(work: Path, out: Path) -> None:
    v = json.loads((HERE / "versao.json").read_text(encoding="utf-8"))
    work.mkdir(parents=True, exist_ok=True)
    inst = work / "instalado"

    # 1. bibliotecas de imagem pelo vcpkg, na versão anotada
    vcpkg = fetch(v["vcpkg"]["repo"], v["vcpkg"]["tag"], v["vcpkg"]["commit"], work / "vcpkg")
    exe = vcpkg / ("vcpkg.exe" if WINDOWS else "vcpkg")
    if not exe.is_file():
        run([vcpkg / ("bootstrap-vcpkg.bat" if WINDOWS else "bootstrap-vcpkg.sh"), "-disableMetrics"])
    os.environ["VCPKG_DISABLE_METRICS"] = "1"          # o vcpkg também não manda estatística
    overlay = [] if WINDOWS else [f"--overlay-triplets={unix_triplet(work / 'triplets')}"]
    run([exe, "install", "--disable-metrics", *overlay, f"--triplet={TRIPLET}",
         f"--x-install-root={work / 'vcpkg_inst'}", *v["bibliotecas_de_imagem"]], cwd=work)
    toolchain = vcpkg / "scripts" / "buildsystems" / "vcpkg.cmake"
    common = [f"-DCMAKE_TOOLCHAIN_FILE={toolchain}", f"-DVCPKG_INSTALLED_DIR={work / 'vcpkg_inst'}",
              f"-DVCPKG_TARGET_TRIPLET={TRIPLET}", f"-DCMAKE_INSTALL_PREFIX={inst}", f"-DCMAKE_PREFIX_PATH={inst}"]
    if WINDOWS:
        common = ["-A", "x64", *common]
    else:
        common += ["-DCMAKE_BUILD_TYPE=Release", "-DCMAKE_POSITION_INDEPENDENT_CODE=ON"] + overlay_cmake(work)
        if MACOS:
            common += [f"-DCMAKE_OSX_DEPLOYMENT_TARGET={MAC_MIN}",
                       f"-DCMAKE_OSX_ARCHITECTURES={'arm64' if ARM else 'x86_64'}"]
        else:
            common += ["-DCMAKE_EXE_LINKER_FLAGS=-static-libstdc++ -static-libgcc"]

    # 2. Leptonica e 3. Tesseract, do código oficial
    for name, opts in (("leptonica", "opcoes_leptonica"), ("tesseract", "opcoes_tesseract")):
        src = fetch(v[name]["repo"], v[name]["tag"], v[name]["commit"], work / name)
        build = work / f"build-{name}"
        flags = dict(v[opts])
        if not WINDOWS:
            flags["BUILD_SHARED_LIBS"] = "OFF"          # um executável só, com tudo dentro
            if name == "tesseract":                     # ajuste da montagem estática (ver o arquivo)
                flags["CMAKE_MODULE_PATH"] = str(HERE / "cmake")
        run(["cmake", "-S", src, "-B", build, *common, *cmake_flags(flags)])
        run(["cmake", "--build", build, "--config", "Release", "--parallel"])
        run(["cmake", "--install", build, "--config", "Release"])

    # 4. só o que o tesseract.exe precisa + dados de configuração + licenças
    if out.exists():
        shutil.rmtree(out)
    out.mkdir(parents=True)
    if WINDOWS:
        shutil.copy2(inst / "bin" / "tesseract.exe", out)
        for folder in (inst / "bin", work / "vcpkg_inst" / TRIPLET / "bin"):
            for dll in folder.glob("*.dll"):
                shutil.copy2(dll, out)
    else:
        shutil.copy2(inst / "bin" / "tesseract", out / "tesseract")
        run(["strip", *(["-x"] if MACOS else []), out / "tesseract"])
        os.chmod(out / "tesseract", 0o755)
    tess_src = work / "tesseract" / "tessdata"
    for sub in ("configs", "tessconfigs"):
        shutil.copytree(tess_src / sub, out / "tessdata" / sub, ignore=shutil.ignore_patterns("Makefile*"))
    lic = out / "doc"
    lic.mkdir()
    shutil.copy2(work / "tesseract" / "LICENSE", lic / "LICENSE-tesseract.txt")
    shutil.copy2(work / "leptonica" / "leptonica-license.txt", lic / "LICENSE-leptonica.txt")
    for share in (work / "vcpkg_inst" / TRIPLET / "share").iterdir():
        c = share / "copyright"
        if c.is_file():
            shutil.copy2(c, lic / f"LICENSE-{share.name}.txt")
    (out / "doc" / "MONTAGEM.json").write_text(json.dumps(v, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"Tesseract do Markinho em {out}: {sorted(p.name for p in out.iterdir())}")


if __name__ == "__main__":
    main(Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve())
