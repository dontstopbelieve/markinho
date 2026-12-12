# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 dontstopbelieve — Markinho
"""Críticas e sugestões: os dois caminhos para falar com o Markinho (GitHub ou e-mail).

Os dois levam só a versão e o sistema — nunca conteúdo, nomes de arquivos ou configurações. Nada é
enviado pelo programa: ele só abre o navegador ou o programa de e-mail, e a pessoa decide se envia.
"""
from __future__ import annotations

import platform
import sys
from urllib.parse import quote, urlencode

EMAIL = "markinhoconverter@gmail.com"
REPO = "https://github.com/dontstopbelieve/markinho"
TEMPLATES = {"sugestao": "sugestao.yml", "problema": "problema.yml"}
# endereços longos demais são recusados (GitHub, ~8 mil caracteres) ou cortados (mailto: no Windows/Outlook):
# acima disso o relatório técnico vai pela área de transferência
GITHUB_LIMIT = 7000
MAIL_LIMIT = 1800


def system_name() -> str:
    """Nome curto do sistema (“Windows 11”, “macOS 15.1”, “Ubuntu 24.04 LTS”)."""
    try:
        if sys.platform == "win32":
            ver = sys.getwindowsversion()
            return "Windows 11" if ver.major == 10 and ver.build >= 22000 else f"Windows {platform.release()}"
        if sys.platform == "darwin":
            return f"macOS {platform.mac_ver()[0]}".strip()
        try:
            pretty = platform.freedesktop_os_release().get("PRETTY_NAME", "")
        except OSError:
            pretty = ""
        return pretty or f"{platform.system()} {platform.release()}".strip()
    except Exception:  # noqa: BLE001 — só informativo
        return platform.system() or "?"


def app_info() -> str:
    """“3.0.0 · programa instalado · Windows 11” — o que ajuda a entender o pedido, sem nada pessoal."""
    from . import __version__
    from .edition import label

    return f"{__version__} · {label()} · {system_name()}"


def tech_report(settings=None) -> str:
    """Relatório técnico para ir junto: o mesmo de Ajuda > Gerar relatório de erro, com os nomes dos arquivos
    sempre trocados (arquivo1.pdf…). Sem conteúdo de documentos e sem o nome do usuário do computador."""
    from .diagnostics import report_text

    return report_text(settings, hide_names=True)


def issue_url(kind: str = "sugestao", info: str | None = None, report: str | None = None) -> str:
    """Página “nova issue” do GitHub com o formulário escolhido, a versão e (opcional) o relatório preenchidos."""
    query = {"template": TEMPLATES.get(kind, TEMPLATES["sugestao"]), "versao": info or app_info()}
    if report:
        query["relatorio"] = report
    return f"{REPO}/issues/new?{urlencode(query, quote_via=quote)}"


def mailto_url(subject: str, intro: str, info: str | None = None, report: str | None = None) -> str:
    """Link mailto: com assunto, um começo de mensagem, a versão e (opcional) o relatório no fim."""
    body = f"{intro}\n\n\n—\nMarkinho {info or app_info()}"
    if report:
        body += "\n\n" + report
    return f"mailto:{EMAIL}?subject={quote(subject)}&body={quote(body)}"


def with_report(kind: str, build, report: str | None) -> tuple[str, bool]:
    """Monta o link com o relatório, se couber. Devolve (link, coube). Se não couber, o link sai sem ele e quem
    chamou copia o relatório para a área de transferência. `build(report)` monta o link; `kind`: github/mail."""
    if not report:
        return build(None), True
    url = build(report)
    if len(url) <= (GITHUB_LIMIT if kind == "github" else MAIL_LIMIT):
        return url, True
    return build(None), False
