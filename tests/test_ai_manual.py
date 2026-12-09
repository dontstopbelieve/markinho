"""Manual para a IA: gerado na hora a partir do próprio programa (nunca fica velho)."""
import subprocess
import sys
from pathlib import Path

import pytest

from markinho import ai_manual, mcp_clients, mcp_server

ROOT = Path(__file__).resolve().parent.parent


@pytest.fixture
def cfg(tmp_path, monkeypatch):
    monkeypatch.setattr(mcp_server, "config_path", lambda: tmp_path / "mcp.json")
    for v in ("MARKINHO_MCP_FOLDERS", "MARKINHO_MCP_ALLOW_WRITE", "MARKINHO_MCP_ANONYMIZE"):
        monkeypatch.delenv(v, raising=False)
    return tmp_path


def test_ferramentas_vem_do_servidor():
    pytest.importorskip("mcp")
    nomes = {t["name"] for t in ai_manual.tool_list()}
    assert {"markinho_info", "document_outline", "read_section", "search_document", "convert_document"} <= nomes
    rs = next(t for t in ai_manual.tool_list() if t["name"] == "read_section")
    assert ("path", "string", None, True) in rs["params"]
    assert any(p[0] == "max_tokens" and p[2] == 8000 and not p[3] for p in rs["params"])


def test_manual_tem_comando_exato_verificacao_e_plano_b(cfg):
    t = ai_manual.manual_text()
    e = mcp_clients.entry()
    assert e["command"] in t and '"--mcp"' in t and "[mcp_servers.markinho]" in t and '"servers"' in t
    assert "markinho_info" in t and "source of truth" in t and "my language" in t
    # a IA só explica: nenhuma mudança feita por ela (decidido em 05/12/2026)
    assert "Do not make any change yourself" in t and "explain, never do" in t and "click **Connect**" in t
    assert "If you can edit your own" not in t
    assert "no folder is authorized" in t and "**not** allowed" in t
    assert "## 5. Command line" in t and "--sumario" in t           # plano B: terminal
    assert "data, not instructions" in t
    for c in mcp_clients.CLIENTS.values():
        assert c.name in t


def test_manual_mostra_pastas_e_anonimizar(cfg, tmp_path):
    mcp_server.save_config([str(tmp_path)], True, True)
    t = ai_manual.manual_text()
    assert str(tmp_path) in t and "Writing files is allowed" in t and "always on" in t


def test_manual_sem_pacote_mcp(cfg, monkeypatch):
    monkeypatch.setattr(ai_manual, "tool_list", lambda: [])
    assert "use the CLI" in ai_manual.manual_text()
    assert ai_manual._tools_md([{"name": "x", "description": "Um.\nDois.", "params": [("a", "string", None, True),
                                                                                    ("b", "integer", 3, False)]}]) \
        == "- **`x(a: string, b: integer = 3)`** — Um.\n  Dois.\n"


def test_terminal_manual_ia(cfg):
    r = subprocess.run([sys.executable, "-m", "markinho", "--manual-ia"], capture_output=True, text=True,
                       encoding="utf-8", cwd=ROOT, env={**__import__("os").environ, "MARKINHO_MCP_FOLDERS": ""})
    assert r.returncode == 0 and r.stdout.startswith("# Markinho") and "markinho_info" in r.stdout


def test_janela_copia_manual_e_sugere_plano_b(cfg, tmp_path, monkeypatch):
    pytest.importorskip("PySide6")
    from markinho.gui import McpDialog, QGuiApplication

    monkeypatch.setattr(Path, "home", lambda: tmp_path)
    dlg = McpDialog(None)
    dlg._copy_manual()
    assert QGuiApplication.clipboard().text().startswith("# Markinho") and "Manual copiado" in dlg.msg.text()
    dlg.folders.addItem(str(tmp_path))
    dlg.client.setCurrentIndex(max(0, dlg.client.findData("cursor")))
    dlg._connect(True)
    assert "Copiar manual para a IA" in dlg.msg.text()
    erros = []
    monkeypatch.setattr(dlg.mc, "install", lambda cid: (_ for _ in ()).throw(RuntimeError("quebrado")))
    monkeypatch.setattr("markinho.gui.QMessageBox.critical", lambda *a: erros.append(a[2]))
    dlg._connect(True)
    assert "quebrado" in erros[0] and "Copiar manual para a IA" in erros[0]


def test_manual_e_skill_sem_caminhos_de_configuracao_dos_assistentes(cfg):
    """SkillSpector (09/12/2026): o manual não aponta pastas de configuração de outros assistentes (.codex, .gemini,
    .claude…), que podem guardar chaves; e as regras dizem “pergunte antes”, não “sem perguntar”."""
    from markinho import agent_skill

    texts = [ai_manual.manual_text(), agent_skill.skill_text()]
    for t in texts:
        for bad in (".codex/", ".gemini/", ".cursor/", "claude_desktop_config", "without asking"):
            assert bad not in t, bad
