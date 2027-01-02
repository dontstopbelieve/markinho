# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 dontstopbelieve — Markinho
"""Configuração do servidor MCP (pastas autorizadas, selo, pastas protegidas), sem carregar a biblioteca do MCP.

Fica à parte de ``mcp_server`` para a janela poder ler “MCP ligado/desligado” sem importar o MCP (e o pydantic) à toa:
isso custava cerca de 0,6 a 0,9 s na abertura. ``mcp_server`` continua exportando os mesmos nomes."""
from __future__ import annotations

import contextlib
import json
import os
import sys
from pathlib import Path
from typing import Any

# --------------------------------------------------------------------------- #
# Configuração (pastas autorizadas)
# --------------------------------------------------------------------------- #
def config_path() -> Path:
    from .selo import data_dir

    return data_dir() / "mcp.json"


_SEAL = "selo"
_PERMS = ("folders", "allow_write", "anonymize")


def _sealed_body(cfg: dict[str, Any]) -> str:
    return json.dumps({k: cfg.get(k) for k in _PERMS}, ensure_ascii=False, sort_keys=True)


def read_config_file() -> tuple[dict[str, Any], bool]:
    """(o que está no arquivo, selo confere). Arquivo ausente conta como selado (nada autorizado)."""
    from . import selo

    try:
        raw = json.loads(config_path().read_text(encoding="utf-8"))
    except FileNotFoundError:
        return {}, True
    except (OSError, ValueError):
        return {}, False
    if not isinstance(raw, dict):
        return {}, False
    return raw, selo.verify(selo.key(), _sealed_body(raw), raw.get(_SEAL))


def _env_on(name: str) -> bool:
    return os.environ.get(name, "").strip().lower() in ("1", "true", "yes", "sim")


def load_config() -> dict[str, Any]:
    """Permissões em vigor. Só valem as que a janela do Markinho gravou (selo); as variáveis de ambiente só
    restringem. Arquivo mexido por fora → nenhuma pasta, sem gravar ("tampered": True)."""
    cfg: dict[str, Any] = {"folders": [], "allow_write": False, "anonymize": False}
    raw, ok = read_config_file()
    if ok:
        folders = raw.get("folders")
        cfg["folders"] = [str(f) for f in folders] if isinstance(folders, list) else []
        cfg["allow_write"] = raw.get("allow_write") is True
        cfg["anonymize"] = raw.get("anonymize") is True
    else:
        cfg["anonymize"] = raw.get("anonymize") is True     # pedir mais proteção sempre vale
        if config_path().exists():
            cfg["tampered"] = True
    env = os.environ.get("MARKINHO_MCP_FOLDERS")
    if env is not None:                                      # só as que já estão dentro das autorizadas
        cfg["folders"] = [f for f in env.split(os.pathsep) if f.strip() and _inside_any(f, cfg["folders"])]
    if os.environ.get("MARKINHO_MCP_ALLOW_WRITE", "").strip().lower() in ("0", "false", "no", "nao", "não"):
        cfg["allow_write"] = False
    if _env_on("MARKINHO_MCP_ANONYMIZE"):
        cfg["anonymize"] = True
    return cfg


def _inside_any(path: str, folders: list[str]) -> bool:
    try:
        p = Path(path).expanduser().resolve()
        return any(p == (f := Path(x).expanduser().resolve()) or p.is_relative_to(f) for x in folders)
    except OSError:
        return False


def save_config(folders: list[str], allow_write: bool, anonymize: bool = False) -> Path:
    """Grava as permissões com o selo. Só a janela do Markinho chama isto (é o usuário quem decide)."""

    p = config_path()
    from . import selo

    key = selo.key(create=True)
    cfg = {"folders": list(folders), "allow_write": bool(allow_write), "anonymize": bool(anonymize)}
    cfg[_SEAL] = selo.sign(key, _sealed_body(cfg))
    tmp = p.with_name(p.name + ".tmp")
    tmp.write_text(json.dumps(cfg, ensure_ascii=False, indent=2), encoding="utf-8")
    os.replace(tmp, p)
    return p


def protected_dirs() -> list[Path]:
    """Pastas (e os arquivos de permissão) do próprio Markinho: o assistente nunca lê nem grava nelas."""
    from . import selo
    from .models import models_dir, user_data_dir

    out = [user_data_dir(), models_dir(), Path(__file__).resolve().parent, config_path(), selo.key_path(),
           selo.data_dir() / "alertas.json"]
    if getattr(sys, "frozen", False):
        out.append(Path(sys.executable).resolve().parent)
        from .winshell import store_package

        if family := store_package():        # versão da loja: é aqui que o Windows guarda mesmo os dados do programa
            out.append(Path(os.environ.get("LOCALAPPDATA") or Path.home() / "AppData" / "Local") / "Packages" / family)
    with contextlib.suppress(Exception):
        from PySide6.QtCore import QSettings

        f = Path(QSettings("Markinho", "Markinho").fileName())
        if f.is_absolute() and f.parent.name:
            out.append(f.parent)
    res = []
    for d in out:
        with contextlib.suppress(OSError):
            res.append(d.expanduser().resolve())
    return res


def anon_options(requested: bool = False):
    """Anonimização do que o assistente recebe: se o usuário mandou “sempre anonimizar”, o assistente não
    consegue desligar (o pedido dele só pode ligar). Nunca grava a tabela de correspondência."""
    if not (requested or load_config().get("anonymize")):
        return None
    from .anonymize import AnonOptions

    return AnonOptions(save_mapping=False)


def allowed_folders() -> list[Path]:
    out = []
    for f in load_config()["folders"]:
        try:
            p = Path(f).expanduser().resolve()
        except OSError:
            continue
        if p.is_dir():
            out.append(p)
    return out
