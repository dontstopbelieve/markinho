# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 dontstopbelieve — Markinho
"""Críticas e sugestões: os dois caminhos para falar com o Markinho (GitHub ou e-mail).

Os dois levam só a versão, a edição e o sistema — nunca conteúdo, nomes de arquivos ou configurações. Nada é
enviado pelo programa: ele só abre o navegador ou o programa de e-mail, e a pessoa decide se envia.
"""
from __future__ import annotations

import platform
import sys
from urllib.parse import quote, urlencode

EMAIL = "markinhoconverter@gmail.com"
REPO = "https://github.com/dontstopbelieve/markinho"
TEMPLATES = {"sugestao": "sugestao.yml", "problema": "problema.yml"}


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
    """“3.0.0 · PADRÃO · Windows 11” — o que ajuda a entender o pedido, sem nada pessoal."""
    from . import __version__
    from .edition import label

    return f"{__version__} · {label()} · {system_name()}"


def issue_url(kind: str = "sugestao", info: str | None = None) -> str:
    """Página “nova issue” do GitHub com o formulário escolhido e a versão já preenchida."""
    query = {"template": TEMPLATES.get(kind, TEMPLATES["sugestao"]), "versao": info or app_info()}
    return f"{REPO}/issues/new?{urlencode(query, quote_via=quote)}"


def mailto_url(subject: str, intro: str, info: str | None = None) -> str:
    """Link mailto: com assunto e um começo de mensagem (a versão no fim)."""
    body = f"{intro}\n\n\n—\nMarkinho {info or app_info()}"
    return f"mailto:{EMAIL}?subject={quote(subject)}&body={quote(body)}"
