"""Instruções universais (AGENTS.md / GEMINI.md) e sumário/seção/busca pelo terminal."""
import json
import shutil
from pathlib import Path

import pytest

from markinho import agent_skill as ag

ROOT = Path(__file__).resolve().parent.parent


def test_texto_tem_o_fluxo_economico_e_marcas():
    t = ag.agents_text()
    assert t.startswith(ag.BEGIN) and t.rstrip().endswith(ag.END)
    assert "--sumario" in t and "--secao" in t and "--buscar" in t and "document_outline" in t
    assert "\n# " not in t                                     # títulos rebaixados: entra em qualquer AGENTS.md
    assert ag.skill_text().startswith("---\nname: markinho") and "--sumario" in ag.skill_text()


def test_grava_atualiza_e_tira_sem_mexer_no_resto(tmp_path):
    f = tmp_path / "AGENTS.md"
    f.write_text("# Meu projeto\n\nUse pytest.\n", encoding="utf-8")
    ag.install_agents(f)
    ag.install_agents(f)                                       # de novo: não duplica
    s = f.read_text(encoding="utf-8")
    assert s.count(ag.BEGIN) == 1 and s.startswith("# Meu projeto") and "Use pytest." in s
    assert (tmp_path / "AGENTS.md.bak").exists()
    ag.uninstall_agents(f)
    assert f.read_text(encoding="utf-8").strip() == "# Meu projeto\n\nUse pytest."
    novo = ag.install_agents(tmp_path / "sub" / "AGENTS.md")
    assert novo.read_text(encoding="utf-8").startswith(ag.BEGIN)
    assert ag.uninstall_agents(tmp_path / "nada.md") == tmp_path / "nada.md"
    assert ag._without_block(f"a\n{ag.BEGIN}\nsem fim") == "a\n"


def test_globais_so_onde_o_assistente_existe(tmp_path, monkeypatch):
    monkeypatch.setattr(Path, "home", lambda: tmp_path)
    assert ag.install_agents_global() == []
    (tmp_path / ".gemini").mkdir()
    done = ag.install_agents_global()
    assert done == [tmp_path / ".gemini" / "GEMINI.md"] and not (tmp_path / ".codex").exists()


def test_terminal_instrucoes(tmp_path, monkeypatch, capsys):
    from markinho.__main__ import cli

    monkeypatch.setattr(Path, "home", lambda: tmp_path)
    assert cli(["--mostrar-instrucoes"]) == 0 and ag.BEGIN in capsys.readouterr().out
    assert cli(["--instalar-instrucoes"]) == 1                 # nenhum assistente encontrado
    assert cli(["--instalar-instrucoes", str(tmp_path / "AGENTS.md")]) == 0
    assert (tmp_path / "AGENTS.md").exists()
    (tmp_path / ".codex").mkdir()
    assert cli(["--instalar-instrucoes"]) == 0 and (tmp_path / ".codex" / "AGENTS.md").exists()


def test_terminal_sumario_secao_busca(tmp_path, capsys):
    from markinho.__main__ import cli

    md = tmp_path / "doc.md"
    md.write_text("# Contrato\n\n<!-- Página 2 -->\n\n## Multa\n\nMulta de dez por cento.\n\n## Foro\n\nComarca de "
                  "Brasília. João da Silva, CPF 529.982.247-25.\n", encoding="utf-8")
    assert cli([str(md), "--sumario"]) == 0
    out = json.loads(capsys.readouterr().out)
    assert [s["title"] for s in out["sections"]] == ["Contrato", "Multa", "Foro"]
    assert cli([str(md), "--secao", "s2"]) == 0
    assert "dez por cento" in json.loads(capsys.readouterr().out)["text"]
    assert cli([str(md), "--buscar", "comarca brasilia"]) == 0
    assert json.loads(capsys.readouterr().out)["results"][0]["section"] == "s3"
    assert cli([str(md), "--secao", "s3", "--anonimizar"]) == 0
    assert "529.982.247-25" not in capsys.readouterr().out
    assert cli([str(md), "--secao", "s99"]) == 1
    with pytest.raises(SystemExit):
        cli([str(md), str(md), "--sumario"])


def test_janela_instrucoes(tmp_path, monkeypatch):
    pytest.importorskip("PySide6")
    from markinho import mcp_server
    from markinho.gui import McpDialog

    monkeypatch.setattr(mcp_server, "config_path", lambda: tmp_path / "mcp.json")
    monkeypatch.setattr(Path, "home", lambda: tmp_path)
    dlg = McpDialog(None)
    dlg._agents_global()
    assert "Nenhum Codex" in dlg.msg.text()
    (tmp_path / ".codex").mkdir()
    dlg._agents_global()
    assert "gravadas" in dlg.msg.text() and (tmp_path / ".codex" / "AGENTS.md").exists()
    monkeypatch.setattr("markinho.gui.QFileDialog.getExistingDirectory", lambda *a, **k: str(tmp_path))
    dlg._agents_folder()
    assert (tmp_path / "AGENTS.md").exists()
    monkeypatch.setattr("markinho.gui.QFileDialog.getExistingDirectory", lambda *a, **k: "")
    dlg._agents_folder()
    dlg._agents_copy()
    assert "copiado" in dlg.msg.text()
