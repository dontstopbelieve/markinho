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
    for text in ("Sugerir uma melhoria", "Relatar um problema", "Escrever e-mail"):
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


def test_relatorio_vai_no_link_quando_cabe():
    url, fits = feedback.with_report("github", lambda r: feedback.issue_url("problema", "v", r), "erro curto")
    assert fits and parse_qs(urlparse(url).query)["relatorio"] == ["erro curto"]
    url, fits = feedback.with_report("github", lambda r: feedback.issue_url("problema", "v", r), "x" * 9000)
    assert not fits and "relatorio" not in url
    url, fits = feedback.with_report("mail", lambda r: feedback.mailto_url("a", "b", "v", r), None)
    assert fits and "relatorio" not in url


def test_relatorio_tecnico_sem_nomes_nem_conteudo(tmp_path):
    from markinho import diagnostics

    secret = tmp_path / "Contrato do Fulano.pdf"
    secret.write_text("conteúdo secreto")
    diagnostics.record_error(str(secret), f"Falhou ao ler {secret.name}")
    try:
        assert diagnostics.has_errors()
        rep = feedback.tech_report()
        assert "Fulano" not in rep and "conteúdo secreto" not in rep and "arquivo1.pdf" in rep
    finally:
        diagnostics._ERRORS.clear()
    assert not diagnostics.has_errors()


def test_janela_marca_o_relatorio_quando_houve_erro(monkeypatch):
    from PySide6.QtGui import QDesktopServices, QGuiApplication
    from PySide6.QtWidgets import QPushButton

    from markinho import diagnostics
    from markinho.gui_tools import FeedbackDialog

    monkeypatch.setattr(QDesktopServices, "openUrl", lambda url: True)
    d = FeedbackDialog(None)
    assert not d.with_report.isChecked()           # sem erro: não vai nada além da versão
    d.close()
    diagnostics.record_error("(programa)", "ValueError: teste")
    try:
        d = FeedbackDialog(None)
        assert d.with_report.isChecked()
        buttons = {b.text(): b for b in d.findChildren(QPushButton)}
        buttons["Relatar um problema"].click()
        assert "relatorio=" in d.opened[-1] and "ValueError" in unquote(d.opened[-1])
        monkeypatch.setattr(feedback, "MAIL_LIMIT", 10)    # não cabe: vai para a área de transferência
        buttons["Escrever e-mail"].click()
        assert "ValueError" not in unquote(d.opened[-1])
        assert "ValueError" in QGuiApplication.clipboard().text()
        assert not d.status.isHidden() and "Ctrl+V" in d.status.text()
        d.close()
    finally:
        diagnostics._ERRORS.clear()


def test_pedidos_de_codigo_fechados_com_seguranca():
    """Pull request de fora é fechado com resposta educada; o pedido nunca é baixado nem executado."""
    import yaml

    text = (ROOT / ".github" / "workflows" / "pedidos-de-codigo.yml").read_text(encoding="utf-8")
    wf = yaml.safe_load(text)
    assert list(wf[True]) == ["pull_request_target"] and wf["permissions"] == {"pull-requests": "write"}
    job = wf["jobs"]["fechar"]
    assert "repository_owner" in job["if"]                       # os pedidos do dono não são fechados
    assert all("uses" not in step for step in job["steps"])      # sem checkout e sem ação de terceiros
    run = "".join(step.get("run", "") for step in job["steps"])
    assert "${{" not in run and "pull_request.title" not in text and "pull_request.body" not in text
    assert "markinhoconverter@gmail.com" in run and "CONTRIBUTING.md" in run
