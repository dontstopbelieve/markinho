# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 dontstopbelieve — Markinho
"""Instância única: o Windows abre o programa uma vez para cada arquivo selecionado no botão
direito. Em vez de abrir 10 janelas, a primeira instância recebe os arquivos das outras.

Usa um canal local (QLocalServer: "named pipe" no Windows, socket no Linux/macOS), que só aceita
conexões do próprio computador e do mesmo usuário — nada passa pela rede.

O Markinho não recebe ordens de fora: a instância principal cria uma senha aleatória a cada abertura, num
arquivo só do usuário (na pasta de dados do Markinho); mensagem sem essa senha é ignorada. E o canal só aceita
uma lista de arquivos que existem — nenhum outro comando.
"""
from __future__ import annotations

import getpass
import json
import logging
import os
import re
import time
from typing import Callable

from PySide6.QtCore import QObject
from PySide6.QtNetwork import QLocalServer, QLocalSocket


MAX_MESSAGE = 4 * 1024 * 1024        # 4 MB: dá para milhares de caminhos de arquivo
MAX_PATHS = 10000


def channel_name(kind: str) -> str:
    """Nome do canal por usuário (dois usuários no mesmo computador não se misturam)."""
    try:
        user = getpass.getuser()
    except Exception:  # noqa: BLE001
        user = "usuario"
    return "markinho-" + kind + "-" + re.sub(r"[^A-Za-z0-9_.-]", "_", user)


def token_path(name: str):
    from .models import user_data_dir

    return user_data_dir() / f"{name}.senha"


def _new_token(name: str) -> str:
    """Senha nova do canal, gravada só para o usuário. Várias instâncias podem chegar aqui juntas (seleção
    múltipla no botão direito): cada uma usa o seu arquivo temporário, e uma falha ao gravar nunca impede a
    conversão do próprio arquivo — no máximo esta instância não recebe os arquivos das outras."""
    import secrets

    tok = secrets.token_hex(32)
    p = token_path(name)
    tmp = p.with_name(f"{p.name}.{os.getpid()}.{secrets.token_hex(4)}.tmp")
    try:
        p.parent.mkdir(parents=True, exist_ok=True)
        fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        with os.fdopen(fd, "w", encoding="ascii") as f:
            f.write(tok)
        os.replace(tmp, p)
    except OSError as exc:
        logging.getLogger("markinho.single").warning("não deu para gravar a senha do canal: %s", exc)
        try:
            tmp.unlink()
        except OSError:
            pass
    return tok


def _read_token(name: str) -> str:
    try:
        return token_path(name).read_text(encoding="ascii").strip()
    except OSError:
        return ""


def accept_paths(msg, token: str) -> list[str] | None:
    """Arquivos de uma mensagem do canal, ou None se ela não veio do Markinho (sem a senha certa) ou não é só
    uma lista de arquivos existentes."""
    import hmac
    from pathlib import Path

    if not isinstance(msg, dict) or set(msg) - {"paths", "token"} or not token:
        return None
    if not hmac.compare_digest(str(msg.get("token", "")), token):
        return None
    paths = msg.get("paths", [])
    if not isinstance(paths, list) or len(paths) > MAX_PATHS:
        return None
    out = []
    for p in paths:
        if isinstance(p, str) and "\x00" not in p and not p.startswith("-"):
            try:
                if Path(p).exists():
                    out.append(p)
            except OSError:
                pass
    return out


def forward(name: str, paths: list[str], timeout_ms: int = 1500) -> bool:
    """Envia `paths` para a instância que já está aberta. True = entregue (esta pode fechar)."""
    token = _read_token(name)
    if not token:
        return False
    sock = QLocalSocket()
    sock.connectToServer(name)
    if not sock.waitForConnected(timeout_ms):
        return False
    paths = [os.path.abspath(p) for p in paths]       # quem recebe pode estar noutra pasta
    sock.write((json.dumps({"paths": paths, "token": token}) + "\n").encode("utf-8"))
    ok = sock.waitForBytesWritten(timeout_ms)
    reply = b""                                       # só vale como entregue se o Markinho confirmar
    deadline = time.monotonic() + timeout_ms / 1000
    while ok and b"\n" not in reply and time.monotonic() < deadline:
        if sock.bytesAvailable() or sock.waitForReadyRead(100):
            reply += bytes(sock.readAll())
        elif sock.state() != QLocalSocket.ConnectedState:
            break
    ok = ok and reply.startswith(b"ok")
    sock.disconnectFromServer()
    if sock.state() != QLocalSocket.UnconnectedState:
        sock.waitForDisconnected(timeout_ms)
    return ok


class Listener(QObject):
    """Recebe os arquivos enviados por outras instâncias e chama `on_paths(lista)`."""

    def __init__(self, name: str, on_paths: Callable[[list[str]], None]):
        super().__init__()
        self.name, self.on_paths = name, on_paths
        self.server = QLocalServer(self)
        self.server.setSocketOptions(QLocalServer.UserAccessOption)
        self.server.newConnection.connect(self._accept)

        self.token = ""

    def listen(self) -> bool:
        ok = self.server.listen(self.name)
        if not ok:                          # canal "esquecido" por uma instância que fechou sem limpar
            QLocalServer.removeServer(self.name)
            ok = self.server.listen(self.name)
        if ok:
            self.token = _new_token(self.name)
        return ok

    def _accept(self) -> None:
        """Lê cada conexão inteira na hora e a encerra (sem deixar conexões pendentes: uma conexão
        “pendurada” derrubava o programa quando o Markinho fechava)."""
        while self.server.hasPendingConnections():
            sock = self.server.nextPendingConnection()
            buf = bytearray()
            deadline = time.monotonic() + 1.0
            while b"\n" not in buf and len(buf) <= MAX_MESSAGE and time.monotonic() < deadline:
                if sock.bytesAvailable() or sock.waitForReadyRead(200):
                    buf.extend(bytes(sock.readAll()))
                elif sock.state() != QLocalSocket.ConnectedState:
                    buf.extend(bytes(sock.readAll()))
                    break
            line = bytes(buf).split(b"\n", 1)[0]
            paths = None
            if line and len(buf) <= MAX_MESSAGE:
                try:
                    paths = accept_paths(json.loads(line.decode("utf-8")), self.token)
                except ValueError:
                    paths = None
            sock.write(b"no\n" if paths is None else b"ok\n")
            sock.waitForBytesWritten(200)
            sock.abort()
            sock.deleteLater()
            if paths is None:
                logging.getLogger("markinho.single").warning("mensagem recusada: não veio do Markinho")
                continue
            self.on_paths(paths)

def claim(kind: str, paths: list[str], on_paths: Callable[[list[str]], None]) -> Listener | None:
    """Torna esta a instância principal (devolve o Listener) ou entrega `paths` à que já existe
    (devolve None: esta instância deve fechar).

    Várias instâncias abertas ao mesmo tempo (seleção múltipla) disputam o canal: quem não
    consegue escutar tenta entregar de novo por alguns instantes."""
    name = channel_name(kind)
    log = logging.getLogger("markinho.single")
    if os.environ.get("MARKINHO_DEBUG") == "1" and not logging.getLogger().handlers:
        logging.basicConfig(level=logging.DEBUG, format="%(name)s: %(message)s")
    for attempt in range(6):
        if forward(name, paths, 400 if attempt else 800):
            log.debug("pid %s: %d arquivo(s) entregue(s) à instância aberta", os.getpid(), len(paths))
            return None
        listener = Listener(name, on_paths)
        if listener.server.listen(name):
            listener.token = _new_token(name)
            log.debug("pid %s: instância principal (%s)", os.getpid(), name)
            return listener
        time.sleep(0.15)
    listener = Listener(name, on_paths)
    listener.listen()       # se nem assim conseguir, segue sozinha (sem receber de outras)
    return listener
