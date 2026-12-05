"""Ligar o Markinho aos assistentes de IA com um clique (mcp_clients.py): mantém o resto, faz cópia, desliga."""
import json
import tomllib

import pytest

from markinho import mcp_clients as mc


@pytest.fixture
def casa(tmp_path, monkeypatch):
    monkeypatch.setattr(mc, "_home", lambda: tmp_path)
    monkeypatch.setenv("APPDATA", str(tmp_path / "AppData"))
    monkeypatch.setenv("XDG_CONFIG_HOME", str(tmp_path / ".config"))
    return tmp_path


@pytest.mark.parametrize("cid", [c for c in mc.CLIENTS if c != "codex"])
def test_liga_e_desliga_json_mantendo_os_outros(casa, cid):
    c = mc.CLIENTS[cid]
    p = c.path()
    assert not c.found() and not mc.is_installed(cid)
    key = "servers" if c.kind == "vscode" else "mcpServers"
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps({key: {"outro": {"command": "x"}}, "tema": "escuro"}), encoding="utf-8")
    assert c.found()
    mc.install(cid)
    data = json.loads(p.read_text(encoding="utf-8"))
    assert data[key]["outro"] == {"command": "x"} and data["tema"] == "escuro"
    assert data[key]["markinho"]["args"][-1] == "--mcp" and mc.is_installed(cid)
    if c.kind == "vscode":
        assert data[key]["markinho"]["type"] == "stdio"
    assert p.with_name(p.name + ".bak").exists()
    mc.install(cid)                                            # de novo: atualiza, não duplica
    mc.uninstall(cid)
    data = json.loads(p.read_text(encoding="utf-8"))
    assert "markinho" not in data[key] and "outro" in data[key] and not mc.is_installed(cid)


def test_codex_toml(casa):
    p = mc.CLIENTS["codex"].path()
    p.parent.mkdir()
    p.write_text('model = "o3"\n\n[mcp_servers.outro]\ncommand = "x"\n\n[mcp_servers.markinho.env]\nA = "1"\n'
                 '\n[perfil]\nnome = "a"\n', encoding="utf-8")
    mc.install("codex")
    data = tomllib.loads(p.read_text(encoding="utf-8"))
    assert data["model"] == "o3" and data["perfil"] == {"nome": "a"} and "outro" in data["mcp_servers"]
    assert data["mcp_servers"]["markinho"]["args"][-1] == "--mcp" and mc.is_installed("codex")
    mc.install("codex")
    assert p.read_text(encoding="utf-8").count("[mcp_servers.markinho]") == 1
    mc.uninstall("codex")
    data = tomllib.loads(p.read_text(encoding="utf-8"))
    assert "markinho" not in data["mcp_servers"] and data["perfil"] == {"nome": "a"}
    assert tomllib.loads(mc.snippet("codex"))["mcp_servers"]["markinho"]["command"]


def test_codex_sem_arquivo_e_caminho_do_windows(casa, monkeypatch):
    monkeypatch.setattr(mc, "entry", lambda: {"command": r"C:\Program Files\Markinho\markinho-cli.exe",
                                              "args": ["--mcp"]})
    mc.install("codex")
    data = tomllib.loads(mc.CLIENTS["codex"].path().read_text(encoding="utf-8"))
    assert data["mcp_servers"]["markinho"]["command"] == r"C:\Program Files\Markinho\markinho-cli.exe"
    assert "Program Files" in mc.claude_code_command()


def test_json_quebrado_nao_e_apagado(casa):
    p = mc.CLIENTS["cursor"].path()
    p.parent.mkdir()
    p.write_text("{quebrado", encoding="utf-8")
    with pytest.raises(RuntimeError, match="JSON"):
        mc.install("cursor")
    assert p.read_text(encoding="utf-8") == "{quebrado" and not mc.is_installed("cursor")
    p.write_text("[1, 2]", encoding="utf-8")
    with pytest.raises(RuntimeError):
        mc.install("cursor")


def test_desligar_sem_arquivo_nao_cria(casa):
    p = mc.uninstall("gemini")
    assert not p.exists()


def test_lmstudio_na_pasta_alternativa(casa):
    (casa / ".cache" / "lm-studio").mkdir(parents=True)
    assert mc.CLIENTS["lmstudio"].path() == casa / ".cache" / "lm-studio" / "mcp.json"
    (casa / ".lmstudio").mkdir()
    assert mc.CLIENTS["lmstudio"].path() == casa / ".lmstudio" / "mcp.json"


def test_trechos_para_colar_e_claude_code():
    assert "mcpServers" in mc.snippet("cursor") and '"servers"' in mc.snippet("vscode")
    cmd = mc.claude_code_command()
    assert cmd.startswith("claude mcp add --scope user") and cmd.endswith("--mcp")
    assert mc._shell("a b").startswith(("'", '"')) and mc._shell("simples") == "simples"


def test_terminal(casa, capsys):
    from markinho.__main__ import cli

    assert cli(["--mcp-config", "list"]) == 0
    assert "Windsurf" in capsys.readouterr().out
    assert cli(["--mcp-config", "install-windsurf"]) == 0
    assert mc.is_installed("windsurf")
    assert cli(["--mcp-config", "uninstall-windsurf"]) == 0 and not mc.is_installed("windsurf")
    assert cli(["--mcp-config", "gemini"]) == 0 and "mcpServers" in capsys.readouterr().out
    assert cli(["--mcp-config", "claude-code"]) == 0 and "claude mcp add" in capsys.readouterr().out
    with pytest.raises(SystemExit):
        cli(["--mcp-config", "install-nada"])


def test_janela_liga_e_desliga(casa, tmp_path, monkeypatch):
    pytest.importorskip("PySide6")
    from markinho import mcp_server
    from markinho.gui import McpDialog

    monkeypatch.setattr(mcp_server, "config_path", lambda: tmp_path / "mcp.json")
    monkeypatch.delenv("MARKINHO_MCP_FOLDERS", raising=False)
    (casa / ".cursor").mkdir()
    dlg = McpDialog(None)
    assert dlg.client.itemData(0) == "cursor"                  # encontrados primeiro
    dlg.client.setCurrentIndex(0)
    avisos = []
    monkeypatch.setattr("markinho.gui.QMessageBox.warning", lambda *a, **k: avisos.append(1))
    dlg._connect(True)                                          # sem pasta autorizada: só avisa
    assert avisos == [1]
    assert not mc.is_installed("cursor")
    dlg.folders.addItem(str(tmp_path))
    dlg._connect(True)
    assert mc.is_installed("cursor") and "ligado" in dlg.client.currentText()
    assert dlg.b_disconnect.isEnabled() and "Feche e abra" in dlg.msg.text()
    dlg._connect(False)
    assert not mc.is_installed("cursor") and not dlg.b_disconnect.isEnabled()
    dlg._copy_client()
    dlg._copy_claude_code()
    assert "Comando copiado" in dlg.msg.text()
    dlg.anonymize.setChecked(True)
    dlg._save()
    assert mcp_server.load_config()["anonymize"] is True
