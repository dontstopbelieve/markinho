# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 dontstopbelieve — Markinho
"""Críticas e sugestões: links do GitHub e do e-mail (só versão/sistema, nada de documentos), a janela, o menu
Ajuda e o contato nas boas-vindas."""
from pathlib import Path
from urllib.parse import parse_qs, unquote, urlparse

import yaml

from markinho import feedback

ROOT = Path(__file__).resolve().parent.parent


def test_link_do_github_abre_o_formulario_com_a_versao():
    url = feedback.issue_url("sugestao", "3.0.0 · PADRÃO · Windows 11")
    q = parse_qs(urlparse(url).query)
    assert url.startswith(feedback.REPO + "/issues/new?")
    assert q == {"template": ["sugestao.yml"], "versao": ["3.0.0 · PADRÃO · Windows 11"]}
    assert "problema.yml" in feedback.issue_url("problema", "x")
    assert "sugestao.yml" in feedback.issue_url("outra-coisa", "x")


def test_formularios_existem_e_tem_o_campo_versao():
    for name in feedback.TEMPLATES.values():
        form = yaml.safe_load((ROOT / ".github" / "ISSUE_TEMPLATE" / name).read_text(encoding="utf-8"))
        ids = [b.get("id") for b in form["body"]]
        assert "versao" in ids, name
        assert feedback.EMAIL in yaml.safe_dump(form, allow_unicode=True)
    cfg = (ROOT / ".github" / "ISSUE_TEMPLATE" / "config.yml").read_text(encoding="utf-8")
    assert feedback.EMAIL in cfg


def test_email_tem_assunto_texto_e_versao():
    url = feedback.mailto_url("Markinho — sugestão", "Olá!", "3.0.0 · PADRÃO · Linux")
    assert url.startswith("mailto:markinhoconverter@gmail.com?subject=")
    body = unquote(url.split("&body=", 1)[1])
    assert body.startswith("Olá!") and body.endswith("Markinho 3.0.0 · PADRÃO · Linux")
    assert " " not in url                          # tudo codificado


def test_info_sem_nada_pessoal():
    info = feedback.app_info()
    from markinho import __version__

    assert info.startswith(__version__) and info.count("·") == 2
    assert str(Path.home()) not in info
    assert feedback.system_name()


def test_janela_abre_os_links(monkeypatch):
    from PySide6.QtGui import QDesktopServices, QGuiApplication

    from markinho.gui_tools import FeedbackDialog

    monkeypatch.setattr(QDesktopServices, "openUrl", lambda url: True)
    d = FeedbackDialog(None)
    from PySide6.QtWidgets import QPushButton

    buttons = {b.text(): b for b in d.findChildren(QPushButton)}
    for text in ("💡 Sugerir uma melhoria", "🐞 Relatar um problema", "✉ Escrever e-mail"):
        buttons[text].click()
    assert "sugestao.yml" in d.opened[0] and "problema.yml" in d.opened[1]
    assert d.opened[2].startswith("mailto:" + feedback.EMAIL)
    d.b_copy.click()
    assert QGuiApplication.clipboard().text() == feedback.EMAIL
    d.close()


def test_menu_e_boas_vindas(tmp_path):
    from PySide6.QtWidgets import QLabel

    from markinho.gui import MainWindow

    w = MainWindow()
    try:
        assert any(a.text() == "Críticas e sugestões…" for a in w._help_menu.actions())
        labels = [lab for lab in w.findChildren(QLabel) if lab.objectName() == "feedbackLabel"]
        assert len(labels) >= 2                     # Completo e Simples
        assert all(feedback.EMAIL in lab.text() for lab in labels)
    finally:
        w.close()
        w.deleteLater()
