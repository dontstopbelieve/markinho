# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 dontstopbelieve — Markinho
"""Versão da Microsoft Store (MSIX): o manifesto e o que muda no programa. Instalar de verdade só no Windows do GitHub
(packaging/windows/conferir_msix.ps1)."""
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

import pytest

from markinho import agent_skill, mcp_clients, mcp_config, mcp_server, updates, winshell

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "packaging" / "windows"))
import make_msix  # noqa: E402

F = "{http://schemas.microsoft.com/appx/manifest/foundation/windows10}"
UAP = "{http://schemas.microsoft.com/appx/manifest/uap/windows10}"


@pytest.fixture
def loja(monkeypatch, tmp_path):
    monkeypatch.setattr(winshell, "store_package", lambda: "x.Markinho_abc")
    monkeypatch.setattr(mcp_clients, "store_package", lambda: "x.Markinho_abc")
    monkeypatch.setattr(sys, "frozen", True, raising=False)
    monkeypatch.setenv("LOCALAPPDATA", str(tmp_path / "Local"))
    monkeypatch.setenv("APPDATA", str(tmp_path / "Roaming"))
    monkeypatch.setattr(mcp_clients, "_home", lambda: tmp_path)
    return tmp_path


def test_manifesto():
    data = {"name": "a.Markinho", "publisher": "CN=A & B", "publisher_display_name": "A & B"}
    root = ET.fromstring(make_msix.manifest("3.1.2", data).encode("utf-8"))
    ident = root.find(F + "Identity")
    assert ident.attrib == {"Name": "a.Markinho", "Publisher": "CN=A & B", "Version": "3.1.2.0",
                            "ProcessorArchitecture": "x64"}
    types = [t.text for t in root.iter(UAP + "FileType")]
    assert ".pdf" in types and ".md" in types and len(types) == len(set(types))
    apps = {a.get("Executable") for a in root.iter(F + "Application")}
    assert apps == {"Markinho.exe", "markinho-cli.exe"}
    caps = [c.get("Name") for c in root.find(F + "Capabilities")]
    assert caps == ["runFullTrust"]                          # nada de internet, câmera, biblioteca…
    assert set(make_msix.store_data()) >= set(data)
    assert make_msix.msix_version("3.0") == "3.0.0.0"


def test_imagens_e_lista_de_arquivos(tmp_path):
    from PySide6.QtGui import QImage

    app, layout = tmp_path / "app", tmp_path / "layout"
    (app / "sub").mkdir(parents=True)
    (app / "sub" / "ação.txt").write_text("x")
    (app / make_msix.SKIP).mkdir()
    (app / make_msix.SKIP / "[Content_Types].xml").write_text("x")
    make_msix.write_images(layout / "Assets")
    img = QImage(str(layout / "Assets" / "Square44x44Logo.targetsize-256.png"))
    assert img.width() == 256 and img.pixelColor(0, 0).alpha() == 0 and img.pixelColor(128, 20).alpha() == 255
    text = make_msix.mapping(app, layout)
    assert "Content_Types" not in text                       # nome que o MSIX recusa
    assert text.startswith("[Files]\n") and '"sub\\ação.txt"' in text and '"Assets\\StoreLogo.scale-100.png"' in text


def test_sem_menu_do_botao_direito_nem_lembrete(loja, monkeypatch):
    assert not winshell.available()

    class Cfg(dict):
        def value(self, k, d=None, type=None):  # noqa: A002
            return self.get(k, d)

        def setValue(self, k, v):
            self[k] = v

    import datetime as dt

    cfg = Cfg({"updates/first_seen": "2020-01-01"})
    assert not updates.due(cfg, dt.date(2030, 1, 1))
    monkeypatch.setattr(winshell, "store_package", lambda: None)
    assert updates.due(cfg, dt.date(2030, 1, 1))


def test_conector_usa_o_atalho_e_explica_o_que_nao_da(loja):
    exe = str(loja / "Local" / "Microsoft" / "WindowsApps" / make_msix.CLI_ALIAS)
    assert mcp_server.server_command() == (exe, ["--mcp"])
    assert make_msix.CLI_ALIAS in agent_skill.cli_command()[0]
    alvo = loja / "Roaming" / "Claude" / "claude_desktop_config.json"
    with pytest.raises(RuntimeError, match="Copiar configuração"):
        mcp_clients._change("claude", alvo, add=True)        # em AppData: só a versão da loja enxergaria
    assert not alvo.exists()
    assert mcp_clients.install("cursor").is_file()           # fora de AppData: liga normalmente


def test_terminal_explica_sem_mostrar_erro_tecnico(loja, monkeypatch, capsys):
    from markinho.__main__ import main

    alvo = loja / "Roaming" / "Claude" / "claude_desktop_config.json"
    monkeypatch.setitem(mcp_clients.CLIENTS, "claude", mcp_clients.Client("claude", "Claude Desktop", lambda: alvo))
    monkeypatch.setattr(sys, "argv", ["markinho", "--mcp-config", "install-claude"])
    assert main() == 1
    assert "Microsoft Store" in capsys.readouterr().err


def test_dados_do_pacote_ficam_protegidos_do_assistente(loja):
    assert (loja / "Local" / "Packages" / "x.Markinho_abc").resolve() in mcp_config.protected_dirs()


def test_fora_do_windows_nao_e_da_loja():
    if sys.platform != "win32":
        assert winshell.store_package() is None


def test_pacote_da_loja_nao_entra_na_release():
    yml = (ROOT / ".github" / "workflows" / "release.yml").read_text(encoding="utf-8")
    assert "pattern: markinho-*" in yml and "name: loja-microsoft" in yml
    assert "build/loja/*.msix" in yml                        # a pasta release/ só tem o que é publicado
