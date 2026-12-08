# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 dontstopbelieve — Markinho
"""Quanto do computador o Markinho usa ao mesmo tempo.

O OCR de páginas escaneadas roda num **grupo único de trabalhadores** para o programa inteiro: várias conversões
ao mesmo tempo dividem os mesmos núcleos, em vez de multiplicar o uso. O padrão deixa um núcleo livre para a
janela e para o resto do computador. ``MARKINHO_WORKERS`` (ou ``set_workers``) muda o limite.
"""
from __future__ import annotations

import os
import threading
from concurrent.futures import ThreadPoolExecutor

_LOCK = threading.Lock()
_POOL: ThreadPoolExecutor | None = None
_POOL_SIZE = 0
_CHOSEN: int | None = None          # escolhido pela pessoa (None = automático)


def cpu_count() -> int:
    return max(1, os.cpu_count() or 1)


def default_workers() -> int:
    """Automático: todos os núcleos menos um (no mínimo 1)."""
    return max(1, cpu_count() - 1)


def workers() -> int:
    """Quantas páginas de OCR ao mesmo tempo: escolha da pessoa > MARKINHO_WORKERS > automático."""
    if _CHOSEN:
        return _CHOSEN
    env = os.environ.get("MARKINHO_WORKERS", "").strip()
    if env.isdigit() and int(env) > 0:
        return min(int(env), 64)
    return default_workers()


def set_workers(n: int | None) -> None:
    """Muda o limite (None ou 0 = automático). Vale para as próximas páginas; as em andamento terminam."""
    global _CHOSEN
    _CHOSEN = max(1, min(int(n), 64)) if n else None


def ocr_pool() -> ThreadPoolExecutor:
    """O grupo único de trabalhadores do OCR (refeito se o limite mudou)."""
    global _POOL, _POOL_SIZE
    size = workers()
    with _LOCK:
        if _POOL is None or _POOL_SIZE != size:
            old = _POOL
            _POOL = ThreadPoolExecutor(max_workers=size, thread_name_prefix="markinho-ocr")
            _POOL_SIZE = size
            if old is not None:
                old.shutdown(wait=False)          # o que já estava nele termina normalmente
        return _POOL


def submit(fn, *args):
    """Manda um trabalho ao grupo levando o contexto da conversão (opções, avisos, parar)."""
    import contextvars

    ctx = contextvars.copy_context()
    return ocr_pool().submit(ctx.run, fn, *args)


# ---- “Uso do computador” (Configurações › Desempenho) ----
PROFILES = ("economico", "equilibrado", "maximo", "personalizado")


def profile_workers(profile: str, custom: int | None = None) -> int:
    """Páginas de OCR ao mesmo tempo para cada perfil."""
    n = cpu_count()
    if profile == "economico":
        return max(1, n // 2)
    if profile == "maximo":
        return n
    if profile == "personalizado" and custom:
        return max(1, min(int(custom), 64))
    return default_workers()                          # equilibrado (padrão)


def profile_files(profile: str, custom: int | None = None) -> int:
    """Arquivos convertidos ao mesmo tempo na janela para cada perfil."""
    n = cpu_count()
    if profile == "economico":
        return 1
    if profile == "maximo":
        return n
    if profile == "personalizado" and custom:
        return max(1, min(int(custom), 64))
    return min(4, n)                                  # equilibrado (padrão)


def apply_settings(settings) -> int:
    """Aplica o perfil salvo (QSettings ou quick.SettingsSnapshot). Devolve as páginas de OCR ao mesmo tempo."""
    profile = str(settings.value("perf/profile", "equilibrado") or "equilibrado")
    if profile not in PROFILES:
        profile = "equilibrado"
    try:
        custom = int(settings.value("perf/workers", 0) or 0)
    except (TypeError, ValueError):
        custom = 0
    n = profile_workers(profile, custom)
    set_workers(None if profile == "equilibrado" else n)
    return n


# --------------------------------------------------------------------------- #
# Placa de vídeo: só detectar e contar (sem executar programas nem carregar a IA)
# --------------------------------------------------------------------------- #
_VENDORS = {"0x10de": "nvidia", "0x1002": "amd", "0x8086": "intel"}


def _linux_gpus(root: str = "/") -> list[tuple[str, str]]:
    """(fabricante, nome) das placas pelo que o Linux publica em arquivos (/sys e /proc)."""
    import glob

    out = []
    for vendor_file in sorted(glob.glob(os.path.join(root, "sys/class/drm/card[0-9]*/device/vendor"))):
        try:
            vendor = _VENDORS.get(open(vendor_file, encoding="ascii").read().strip().lower())
        except OSError:
            continue
        if vendor and all(v != vendor for v, _ in out):
            out.append((vendor, ""))
    for info in sorted(glob.glob(os.path.join(root, "proc/driver/nvidia/gpus/*/information"))):
        try:
            for line in open(info, encoding="utf-8", errors="replace"):
                if line.lower().startswith("model:"):
                    out = [(v, n) for v, n in out if v != "nvidia"] + [("nvidia", line.split(":", 1)[1].strip())]
                    break
        except OSError:
            continue
    return out


def _windows_gpus() -> list[tuple[str, str]]:
    """(fabricante, nome) das placas pelo registro do Windows (só leitura)."""
    import sys

    if not sys.platform.startswith("win"):
        return []
    try:
        import winreg
    except ImportError:
        return []
    base = r"SYSTEM\CurrentControlSet\Control\Class\{4d36e968-e325-11ce-bfc1-08002be10318}"
    out = []
    for i in range(10):
        try:
            with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, rf"{base}\{i:04d}") as key:
                name = str(winreg.QueryValueEx(key, "DriverDesc")[0])
        except OSError:
            continue
        low = name.lower()
        vendor = ("nvidia" if "nvidia" in low else "amd" if ("amd" in low or "radeon" in low)
                  else "intel" if "intel" in low else "")
        if vendor and (vendor, name) not in out:
            out.append((vendor, name))
    return out


def _torch_build() -> str | None:
    """Versão do PyTorch instalado, sem carregá-lo ("2.5.1+cpu"), ou None."""
    try:
        from importlib.metadata import version

        return version("torch")
    except Exception:  # noqa: BLE001
        return None


def gpu_info() -> dict:
    """Placa de vídeo e se o Markinho a usa. {"vendor", "name", "used"}: used = True / False / None (não dá para
    saber sem carregar a IA). Só lê arquivos e o registro — nunca executa programas."""
    import platform
    import sys

    if sys.platform == "darwin" and platform.machine() == "arm64":
        torch = _torch_build()
        return {"vendor": "apple", "name": "", "used": None if torch else False}
    gpus = _windows_gpus() if sys.platform.startswith("win") else _linux_gpus()
    best = next((g for g in gpus if g[0] == "nvidia"), None) or next((g for g in gpus if g[0] == "amd"), None) \
        or (gpus[0] if gpus else None)
    if best is None:
        return {"vendor": None, "name": "", "used": False}
    torch = _torch_build()
    if torch is None or "+cpu" in torch or best[0] != "nvidia":
        used = False                 # instalador com IA só para processador, ou placa que o PyTorch não usa
    else:
        used = None
    return {"vendor": best[0], "name": best[1], "used": used}


def gpu_text(info: dict | None = None) -> str:
    """Frase para a janela e o relatório de erro."""
    from .i18n import tr

    info = gpu_info() if info is None else info
    names = {"nvidia": "NVIDIA", "amd": "AMD", "intel": "Intel", "apple": tr("chip Apple")}
    vendor = info.get("vendor")
    if not vendor:
        return tr("Placa de vídeo: nenhuma encontrada (o Markinho usa só o processador).")
    label = info.get("name") or names.get(vendor, vendor)
    if vendor == "apple":
        return (tr("Placa de vídeo: {0} — a IA de layout (edição COMPLETA) pode usar a parte gráfica do chip.")
                .format(label) if info.get("used") is not False else
                tr("Placa de vídeo: {0} — sem uso nesta edição (a PADRÃO não usa IA).").format(label))
    if info.get("used") is None:
        return tr("Placa de vídeo: {0} — pode ser usada pela IA de layout desta instalação.").format(label)
    return tr("Placa de vídeo: {0} — não usada; esta instalação usa só o processador.").format(label)


def ai_threads() -> int:
    """Núcleos para a IA de layout (Docling/PyTorch): o mesmo limite do “Uso do computador” — no Econômico a IA também
    deixa o computador livre; no Máximo usa tudo."""
    return workers()
