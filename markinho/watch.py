# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 dontstopbelieve — Markinho
"""Pasta monitorada: todo arquivo novo que aparecer na pasta é convertido sozinho (enquanto o
Markinho estiver aberto), com as configurações salvas, e o .md vai para a pasta de saída.

Retomar (ligado por padrão): o registro do lote (``batch.Manifest``) fica na pasta de saída. Ao abrir o
Markinho de novo, os arquivos que chegaram enquanto ele estava fechado, os que ficaram pela metade
(queda, computador desligado) e os que deram erro são convertidos; os que já estavam na pasta quando a
monitoração começou pela primeira vez continuam ignorados."""
from __future__ import annotations

import os
from pathlib import Path

from PySide6.QtCore import QFileSystemWatcher, QObject, QRunnable, QThreadPool, QTimer, Signal

IGNORE_EXT = {".md", ".markdown", ".tmp", ".part", ".crdownload", ".partial", ".download"}


MAX_DEPTH = 6       # subpastas dentro de subpastas: até aqui (pasta com link para ela mesma não prende o Markinho)


def _skip_dir(name: str) -> bool:
    """Pastas que o próprio Markinho cria ou que não são documentos de quem usa: ocultas e “<nome>_assets” (imagens)."""
    return name.startswith((".", "~$")) or name.lower().endswith("_assets")


def candidates(folder: Path, recursive: bool = False, skip: Path | None = None) -> dict[str, tuple[int, float]]:
    """{caminho: (tamanho, data)} dos arquivos convertíveis da pasta. Com ``recursive``, também os das subpastas
    (sem seguir links de pasta e sem entrar na pasta de saída ``skip``, para o que o Markinho grava não voltar a ser lido)."""
    from .engines import all_input_extensions

    exts = set(all_input_extensions())
    out: dict[str, tuple[int, float]] = {}
    skip_r = None
    if skip is not None:
        try:
            skip_r = Path(skip).resolve()
        except OSError:
            skip_r = None

    def walk(d: str, depth: int) -> None:
        try:
            with os.scandir(d) as it:
                for e in it:
                    name = e.name
                    if e.is_dir(follow_symlinks=False):
                        if recursive and depth < MAX_DEPTH and not _skip_dir(name):
                            if skip_r is not None:
                                try:
                                    if Path(e.path).resolve() == skip_r:
                                        continue
                                except OSError:
                                    continue
                            walk(e.path, depth + 1)
                        continue
                    if not e.is_file() or name.startswith((".", "~$")):
                        continue
                    ext = os.path.splitext(name)[1].lower()
                    if ext in IGNORE_EXT or ext not in exts:
                        continue
                    st = e.stat()
                    out[e.path] = (st.st_size, st.st_mtime)
        except OSError:
            pass

    walk(str(folder), 0)
    return out


class _Job(QRunnable):
    def __init__(self, watcher: "FolderWatcher", path: str):
        from .quick import SettingsSnapshot

        super().__init__()
        self.w, self.path = watcher, path
        self.snapshot = SettingsSnapshot()      # lida na thread da interface, antes de começar

    def run(self) -> None:
        from .quick import convert_here

        self.w._result.emit(convert_here(self.path, self.snapshot, 0, self.w.out_for(self.path)))


class FolderWatcher(QObject):
    converted = Signal(object)          # quick.QuickResult
    _result = Signal(object)

    def __init__(self, folder: str | Path, out_dir: str | Path | None = None, parent=None, recursive: bool = False):
        super().__init__(parent)
        self.folder = Path(folder)
        self.out_dir = Path(out_dir) if out_dir else None
        self.recursive = recursive
        self._known: dict[str, tuple[int, float]] = {}
        self._pending: dict[str, tuple[int, float]] = {}
        self._fs = QFileSystemWatcher(self)
        self._fs.directoryChanged.connect(lambda _p: self._debounce.start())
        self._debounce = QTimer(self, singleShot=True, interval=1500, timeout=self.scan)
        self._poll = QTimer(self, interval=5000, timeout=self.scan)    # pastas de rede nem sempre avisam
        self._pool = QThreadPool(self)
        self._pool.setMaxThreadCount(1)
        self._result.connect(self.converted.emit)

    def _candidates(self) -> dict[str, tuple[int, float]]:
        return candidates(self.folder, self.recursive, self.out_dir)

    def out_for(self, path: str | Path) -> Path | None:
        """Pasta de saída de um arquivo: a escolhida, com a mesma subpasta do original (cada subpasta sai separada)."""
        if self.out_dir is None:
            return None                           # ao lado do original (já é a própria subpasta)
        try:
            rel = Path(path).parent.relative_to(self.folder)
        except ValueError:
            return self.out_dir
        return self.out_dir / rel

    def _watch_dirs(self) -> None:
        dirs = [str(self.folder)]
        if self.recursive:
            dirs += sorted({str(Path(p).parent) for p in self._known if Path(p).parent != self.folder})
        new = [d for d in dirs if d not in self._fs.directories()]
        if new:
            self._fs.addPaths(new)

    def start(self) -> bool:
        if not self.folder.is_dir():
            return False
        self._known = self._candidates()          # arquivos que já estavam lá não são convertidos
        now = dict(self._known)
        for path in self.catch_up():
            self._known.pop(path, None)           # retomar: pendentes entram na próxima varredura
            self._pending[path] = now.get(path)
        self._watch_dirs()
        self._poll.start()
        return True

    def catch_up(self) -> list[str]:
        """Arquivos a converter ao começar: chegaram com o Markinho fechado, ficaram pela metade ou deram
        erro. Na primeira vez numa pasta, marca os que já estavam lá como ignorados e devolve nada."""
        from . import batch
        from .quick import settings

        if not batch.enabled(settings()):
            return []
        root_out = self.out_dir or self.folder
        groups: dict[Path, list[str]] = {root_out: []}     # a pasta de saída principal sempre tem registro
        for p in self._known:                     # cada pasta de saída tem o seu registro do lote
            groups.setdefault(self.out_for(p) or Path(p).parent, []).append(p)
        try:
            first = not batch.Manifest(root_out).path.exists()   # 1ª vez que esta pasta é monitorada?
        except OSError:
            return []
        todo: list[str] = []
        for out, paths in groups.items():
            try:
                manifest = batch.Manifest(out)
                if first:                         # 1ª vez: o que já estava lá fica ignorado (subpastas incluídas)
                    manifest.ignore({p: self._known[p] for p in paths})
                else:                             # já monitorada: o que chegou com o programa fechado é convertido,
                    todo += [p for p in paths if not manifest.seen(p)]   # inclusive numa subpasta nova
            except OSError:
                continue
        return [] if first else todo

    def stop(self) -> None:
        self._poll.stop()
        self._debounce.stop()
        self._pool.clear()                        # o que ainda esperava na fila não converte depois de desligar
        self._pending.clear()
        if self._fs.directories():
            self._fs.removePaths(self._fs.directories())

    def scan(self) -> None:
        now = self._candidates()
        for path, sig in now.items():
            if self._known.get(path) == sig:
                continue
            if self._pending.get(path) == sig:     # tamanho parou de mudar: terminou de copiar/baixar
                self._pending.pop(path)
                self._known[path] = sig
                self._pool.start(_Job(self, path))
            else:
                self._pending[path] = sig
        for gone in set(self._known) - set(now):
            self._known.pop(gone, None)
        self._watch_dirs()
        if self._pending:
            self._debounce.start()
