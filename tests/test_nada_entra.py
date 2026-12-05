"""Nada entra no Markinho, só sai: uma IA não consegue mexer nas permissões nem nos arquivos dele."""
import asyncio
import json
import shutil
from pathlib import Path

import pytest

from markinho import mcp_server

ROOT = Path(__file__).resolve().parent.parent


@pytest.fixture
def casa(tmp_path, monkeypatch):
    from markinho import models

    monkeypatch.setattr(mcp_server, "config_path", lambda: tmp_path / "dados" / "mcp.json")
    monkeypatch.setattr(models, "user_data_dir", lambda: tmp_path / "dados")
    for v in ("MARKINHO_MCP_FOLDERS", "MARKINHO_MCP_ALLOW_WRITE", "MARKINHO_MCP_ANONYMIZE"):
        monkeypatch.delenv(v, raising=False)
    docs = tmp_path / "docs"
    docs.mkdir()
    shutil.copy(ROOT / "exemplos" / "relatorio.docx", docs / "relatorio.docx")
    return tmp_path


def _edita(casa, **mudanca):
    f = casa / "dados" / "mcp.json"
    data = json.loads(f.read_text(encoding="utf-8"))
    data.update(mudanca)
    f.write_text(json.dumps(data), encoding="utf-8")


def test_configuracao_mexida_por_fora_nao_vale(casa):
    mcp_server.save_config([str(casa / "docs")], allow_write=False)
    assert mcp_server.allowed_folders() == [(casa / "docs").resolve()]
    assert oct((casa / "dados" / "mcp.key").stat().st_mode)[-3:] == "600"
    _edita(casa, folders=[str(casa / "docs"), "/"], allow_write=True)        # uma IA “se dá” mais acesso
    cfg = mcp_server.load_config()
    assert cfg["folders"] == [] and not cfg["allow_write"] and cfg["tampered"]
    with pytest.raises(mcp_server.AccessDenied, match="changed outside Markinho"):
        mcp_server.check_path(str(casa / "docs" / "relatorio.docx"))
    mcp_server.save_config([str(casa / "docs")], allow_write=False)          # o usuário confere e salva
    assert mcp_server.check_path(str(casa / "docs" / "relatorio.docx"))


def test_sem_chave_ou_sem_selo_nao_vale(casa):
    mcp_server.save_config([str(casa / "docs")], allow_write=True, anonymize=True)
    (casa / "dados" / "mcp.key").unlink()
    cfg = mcp_server.load_config()
    assert cfg["folders"] == [] and cfg["anonymize"] is True                  # mais proteção sempre vale
    (casa / "dados" / "mcp.json").write_text(json.dumps({"folders": [str(casa)]}), encoding="utf-8")
    assert mcp_server.load_config()["tampered"]
    (casa / "dados" / "mcp.json").write_text("[]", encoding="utf-8")
    assert mcp_server.load_config()["folders"] == []
    (casa / "dados" / "mcp.json").unlink()
    assert "tampered" not in mcp_server.load_config()                         # sem arquivo: só nada autorizado


def test_pastas_do_markinho_ficam_fora_mesmo_autorizando_tudo(casa):
    prog = Path(mcp_server.__file__).resolve().parent
    mcp_server.save_config([str(casa), str(prog.parent)], allow_write=True)  # autorizou as pastas de cima
    with pytest.raises(mcp_server.AccessDenied, match="próprio Markinho"):
        mcp_server.check_path(str(casa / "dados" / "mcp.json"))
    with pytest.raises(mcp_server.AccessDenied, match="próprio Markinho"):
        mcp_server.check_path(str(casa / "dados" / "models" / "x.md"), write=True, must_exist=False)
    with pytest.raises(mcp_server.AccessDenied, match="próprio Markinho"):
        mcp_server.check_path(str(Path(mcp_server.__file__)), must_exist=False)
    assert mcp_server.check_path(str(casa / "docs" / "relatorio.docx"))


def test_assistente_nao_grava_na_pasta_do_markinho(casa):
    pytest.importorskip("mcp")
    from mcp.client import Client

    mcp_server.save_config([str(casa)], allow_write=True)

    async def go(tool, args):
        async with Client(mcp_server.build_server()) as c:
            return await c.call_tool(tool, args)
    res = asyncio.run(go("export_markdown", {"markdown": "# x", "output_path": str(casa / "dados" / "a.html"),
                                             "format": "html"}))
    assert res.is_error and not (casa / "dados" / "a.html").exists()
    _edita(casa, allow_write=True, folders=["/"])
    info = asyncio.run(go("markinho_info", {})).structured_content
    assert info["allowed_folders"] == [] and "configuration_problem" in info and "never change" in info["rule"]


def test_textos_para_a_ia_dizem_que_nada_entra(casa):
    from markinho import agent_skill, ai_manual

    for t in (ai_manual.manual_text(), agent_skill.skill_text(), agent_skill.agents_text()):
        assert "nothing goes into it" in t and "MARKINHO_" in t


def test_janela_avisa_e_nao_aproveita_o_que_veio_de_fora(casa):
    pytest.importorskip("PySide6")
    from markinho.gui import McpDialog

    mcp_server.save_config([str(casa / "docs")], allow_write=True)
    _edita(casa, folders=[str(casa / "docs"), "/etc"])
    dlg = McpDialog(None)
    assert dlg.folders.count() == 0 and not dlg.allow_write.isChecked()
    assert not dlg.tamper.isHidden() and "/etc" in dlg.tamper.text()
    dlg.folders.addItem(str(casa / "docs"))
    dlg._save()
    assert dlg.tamper.isHidden() and mcp_server.allowed_folders() == [(casa / "docs").resolve()]
    assert McpDialog(None).folders.count() == 1                               # selado: volta normal
