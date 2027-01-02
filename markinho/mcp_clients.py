# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 dontstopbelieve — Markinho
"""Ligar o servidor MCP do Markinho aos assistentes de IA do computador com um clique.

Cada assistente guarda a lista de servidores MCP num arquivo próprio. Aqui o Markinho acrescenta (ou tira) só a
entrada “markinho”, mantém as outras e guarda uma cópia do arquivo antes (.bak). Locais conferidos em 05/12/2026
na documentação de cada programa.
"""
from __future__ import annotations

import json
import os
import re
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Callable

from .i18n import tr
from .winshell import store_package

NAME = "markinho"


def _home() -> Path:
    return Path.home()


def _appdata() -> Path:
    return Path(os.environ.get("APPDATA") or _home() / "AppData" / "Roaming")


def _config_home() -> Path:
    return Path(os.environ.get("XDG_CONFIG_HOME") or _home() / ".config")


def _claude_desktop() -> Path:
    if sys.platform == "win32":
        return _appdata() / "Claude" / "claude_desktop_config.json"
    if sys.platform == "darwin":
        return _home() / "Library" / "Application Support" / "Claude" / "claude_desktop_config.json"
    return _config_home() / "Claude" / "claude_desktop_config.json"


def _vscode() -> Path:
    if sys.platform == "win32":
        return _appdata() / "Code" / "User" / "mcp.json"
    if sys.platform == "darwin":
        return _home() / "Library" / "Application Support" / "Code" / "User" / "mcp.json"
    return _config_home() / "Code" / "User" / "mcp.json"


def _lmstudio() -> Path:
    # a documentação diz ~/.lmstudio; algumas versões do macOS usam ~/.cache/lm-studio
    main, alt = _home() / ".lmstudio", _home() / ".cache" / "lm-studio"
    return (alt if alt.is_dir() and not main.is_dir() else main) / "mcp.json"


@dataclass(frozen=True)
class Client:
    id: str
    name: str
    path: Callable[[], Path]
    kind: str = "mcpServers"            # "mcpServers" (Claude/Cursor), "vscode" (servers + type) ou "codex" (TOML)

    def found(self) -> bool:
        """O programa parece instalado (a pasta de configuração dele existe)."""
        return self.path().parent.is_dir()


CLIENTS: dict[str, Client] = {c.id: c for c in (
    Client("claude", "Claude Desktop", _claude_desktop),
    Client("cursor", "Cursor", lambda: _home() / ".cursor" / "mcp.json"),
    Client("vscode", "VS Code (Copilot)", _vscode, "vscode"),
    Client("windsurf", "Windsurf", lambda: _home() / ".codeium" / "windsurf" / "mcp_config.json"),
    Client("gemini", "Gemini CLI", lambda: _home() / ".gemini" / "settings.json"),
    Client("codex", "Codex (OpenAI)", lambda: _home() / ".codex" / "config.toml", "codex"),
    Client("lmstudio", "LM Studio", _lmstudio),
)}


def entry() -> dict:
    """{"command", "args"[, "env"]} para iniciar o servidor."""
    from .mcp_server import server_command

    cmd, args = server_command()
    out: dict = {"command": cmd, "args": args}
    if not getattr(sys, "frozen", False):
        out["env"] = {"PYTHONPATH": str(Path(__file__).resolve().parent.parent)}
    return out


def snippet(cid: str) -> str:
    """Texto para colar à mão na configuração do assistente."""
    c = CLIENTS[cid]
    if c.kind == "codex":
        return _toml_table(entry())
    if c.kind == "vscode":
        return json.dumps({"servers": {NAME: {"type": "stdio", **entry()}}}, indent=2, ensure_ascii=False)
    return json.dumps({"mcpServers": {NAME: entry()}}, indent=2, ensure_ascii=False)


def claude_code_command() -> str:
    """Comando para o Claude Code (ele guarda a lista num arquivo que é melhor não editar por fora)."""
    e = entry()
    env = "".join(f" -e {k}={_shell(v)}" for k, v in e.get("env", {}).items())
    return f"claude mcp add --scope user{env} {NAME} -- " + " ".join(_shell(x) for x in [e["command"], *e["args"]])


def _shell(s: str) -> str:
    return f'"{s}"' if re.search(r"[\s'\"&|;<>()$`\\]", s) and sys.platform == "win32" else (
        "'" + s.replace("'", "'\\''") + "'" if re.search(r"[\s'\"&|;<>()$`\\]", s) else s)


def is_installed(cid: str, path: Path | None = None) -> bool:
    p = path or CLIENTS[cid].path()
    try:
        raw = p.read_text(encoding="utf-8")
    except OSError:
        return False
    if CLIENTS[cid].kind == "codex":
        return bool(_TABLE.search(raw))
    try:
        data = json.loads(raw) if raw.strip() else {}
    except ValueError:
        return False
    return NAME in (data.get("servers" if CLIENTS[cid].kind == "vscode" else "mcpServers") or {})


def install(cid: str, path: Path | None = None) -> Path:
    """Acrescenta (ou atualiza) o Markinho na configuração do assistente."""
    return _change(cid, path, add=True)


def uninstall(cid: str, path: Path | None = None) -> Path:
    """Tira só a entrada do Markinho (o resto fica como estava)."""
    return _change(cid, path, add=False)


def _change(cid: str, path: Path | None, add: bool) -> Path:
    c = CLIENTS[cid]
    p = path or c.path()
    if store_package() and p.is_relative_to(_appdata()):
        raise RuntimeError(tr("Na versão da Microsoft Store, o Windows não deixa o Markinho mudar a configuração deste "
                              "assistente. Use “Copiar configuração” e cole em {0}").format(p))
    raw = ""
    if p.exists():
        raw = p.read_text(encoding="utf-8")
        p.with_name(p.name + ".bak").write_text(raw, encoding="utf-8")
    elif not add:
        return p
    if c.kind == "codex":
        new = _codex_text(raw, add)
    else:
        try:
            data = json.loads(raw) if raw.strip() else {}
        except ValueError as exc:
            raise RuntimeError(tr('O arquivo {0} não é um JSON válido; corrija-o antes.').format(p)) from exc
        if not isinstance(data, dict):
            raise RuntimeError(tr('O arquivo {0} não é um JSON válido; corrija-o antes.').format(p))
        key = "servers" if c.kind == "vscode" else "mcpServers"
        servers = data.setdefault(key, {})
        if add:
            servers[NAME] = {"type": "stdio", **entry()} if c.kind == "vscode" else entry()
        else:
            servers.pop(NAME, None)
        new = json.dumps(data, ensure_ascii=False, indent=2) + "\n"
    p.parent.mkdir(parents=True, exist_ok=True)
    tmp = p.with_name(p.name + ".tmp")
    tmp.write_text(new, encoding="utf-8")
    os.replace(tmp, p)                      # gravação atômica: o arquivo nunca fica pela metade
    return p


# --------------------------------------------------------------------------- #
# Codex: TOML ([mcp_servers.markinho]); sem biblioteca extra, mexendo só na nossa tabela
# --------------------------------------------------------------------------- #
_TABLE = re.compile(r"^\[mcp_servers\.markinho(?:\.[^\]\n]+)?\][ \t]*$", re.M)
_ANY_TABLE = re.compile(r"^\[", re.M)


def _toml_str(s: str) -> str:
    return json.dumps(s, ensure_ascii=False)          # string JSON = string básica válida em TOML


def _toml_table(e: dict) -> str:
    lines = [f"[mcp_servers.{NAME}]", f"command = {_toml_str(e['command'])}",
             "args = [" + ", ".join(_toml_str(a) for a in e["args"]) + "]"]
    if e.get("env"):
        lines.append("env = { " + ", ".join(f"{k} = {_toml_str(v)}" for k, v in e["env"].items()) + " }")
    return "\n".join(lines) + "\n"


def _codex_text(raw: str, add: bool) -> str:
    """Tira as tabelas [mcp_servers.markinho…] que houver e, se for para ligar, põe a nova no fim."""
    out, pos = [], 0
    for m in _TABLE.finditer(raw):
        out.append(raw[pos:m.start()])
        nxt = _ANY_TABLE.search(raw, m.end())
        while nxt and _TABLE.match(raw, nxt.start()):     # sub-tabelas nossas também saem
            nxt = _ANY_TABLE.search(raw, nxt.end())
        pos = nxt.start() if nxt else len(raw)
    out.append(raw[pos:])
    text = "".join(out).rstrip()
    if add:
        text = (text + "\n\n" if text else "") + _toml_table(entry())
    return text + ("\n" if text and not text.endswith("\n") else "")
