# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 dontstopbelieve — Markinho
"""Interface gráfica do Markinho (PySide6)."""
from __future__ import annotations

from .i18n import num, plural, tr

import difflib
import html
import os
import re
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from PySide6.QtCore import QEvent, QObject, QPointF, QRunnable, QSettings, QSize, Qt, QThreadPool, QTimer, Signal
from PySide6.QtGui import (QAction, QColor, QFont, QGuiApplication, QIcon, QImage, QKeySequence, QPainter,
                           QPalette, QTextDocument)
from PySide6.QtWidgets import (
    QAbstractItemView, QApplication, QButtonGroup, QCheckBox, QComboBox, QDialog, QDialogButtonBox,
    QDockWidget, QFileDialog, QFormLayout, QGroupBox, QHBoxLayout, QHeaderView, QLabel, QLineEdit,
    QListWidget, QListWidgetItem, QMainWindow, QMenu, QMessageBox, QPlainTextEdit, QProgressBar, QPushButton,
    QRadioButton, QScrollArea, QSpinBox, QSplitter, QStyle, QTableWidget, QTableWidgetItem, QTabWidget,
    QTextBrowser, QToolBar, QVBoxLayout, QWidget,
)

from . import __version__, appearance
from .errors import os_reason
from .assets import IMAGE_MODES, write_assets
from .core import ConversionError, ConversionResult, convert, finalize_result
from .engines import AUTO, ENGINES, all_input_extensions, pandoc_version
from .exporter import FORMATS_BY_ID, available_formats, available_pdf_engines, export, fill_format_combo, format_backends
from .postprocess import PROFILES, OutputOptions
from .textfix import FixOptions, fix_text

ROLE_PATH = Qt.UserRole



def _names_pack_installed() -> bool:
    from . import nomes

    return nomes.available()


@dataclass
class Entry:
    path: str
    result: ConversionResult | None = None
    error: str = ""
    edited: bool = False
    text: str = ""          # texto exibido/salvo (pode ter edições do usuário)
    busy: bool = False
    queued: bool = False    # na fila, aguardando o botão "Converter"
    custom: str = ""        # nome dado pelo usuário (Renomear / F2)
    progress: tuple[int, int] | None = None   # páginas feitas / total (PDF)
    partial: list | None = None               # prévia: [(página, texto provisório)] enquanto converte
    choices: dict | None = None               # decisões para este arquivo: {"tarja": "tirar", "struck": "fim", …}
    struck_items: dict | None = None          # riscado escolhido trecho a trecho: {chave: modo}


def waiting_decision(e) -> bool:
    """O arquivo está pendente: alerta de manipulação da IA sem decisão ou item amarelo (tarja, riscado,
    comentários, alterações no .doc) sem decisão. Nada sai da janela até a pessoa decidir (decisoes.py)."""
    from .decisoes import waiting

    return (e is not None and getattr(e, "result", None) is not None and not getattr(e, "busy", False)
            and not getattr(e, "error", "") and waiting(e.result))


def waiting_red(e) -> bool:
    """Só o alerta vermelho (manipulação da IA) sem decisão."""
    from .injection import needs_decision

    return waiting_decision(e) and needs_decision(e.result)


def is_injection_warning(result, warning: str) -> bool:
    inj = getattr(result, "injection", None)
    return inj is not None and inj.alert and warning == inj.summary()


# --------------------------------------------------------------------------- #
# Conversão em segundo plano
# --------------------------------------------------------------------------- #
class _Signals(QObject):
    done = Signal(str, int, object)    # caminho, geração, ConversionResult
    failed = Signal(str, int, str)     # caminho, geração, mensagem
    progress = Signal(str, int, int, int)   # caminho, geração, feitas, total
    partial = Signal(str, int, int, str)    # caminho, geração, página, texto provisório
    password = Signal(str, int, bool)       # caminho, geração, a senha dada estava errada?


class _ConvertTask(QRunnable):
    def __init__(self, path: str, gen: int, engine: str, opts: dict, fix: FixOptions | None,
                 output: OutputOptions | None = None, fallback: bool = False, password: str | None = None):
        super().__init__()
        self.path, self.gen, self.engine, self.opts, self.fix = path, gen, engine, opts, fix
        self.output, self.fallback, self.password = output, fallback, password
        self.signals = _Signals()
        import threading

        self.cancel = threading.Event()          # “Parar”: interrompe na próxima página

    def run(self) -> None:
        def prog(done, total):
            self.signals.progress.emit(self.path, self.gen, done, total)

        def part(page, text):
            self.signals.partial.emit(self.path, self.gen, page, text)

        try:
            res = convert(self.path, self.engine, self.opts, self.fix, self.output, fallback=self.fallback,
                          progress=prog, cancel=self.cancel, partial=part, password=self.password)
            self.signals.done.emit(self.path, self.gen, res)
        except ConversionError as exc:
            from .core import CANCELLED

            if exc.code == "pdf_com_senha" and Path(self.path).suffix.lower() == ".pdf":
                self.signals.password.emit(self.path, self.gen, self.password is not None)   # a janela pergunta
                return

            from .errors import user_text

            if str(exc) != CANCELLED:
                self._record(f"[{exc.code}] {exc}")
            self.signals.failed.emit(self.path, self.gen, user_text(exc))
        except Exception as exc:  # noqa: BLE001
            import traceback

            self._record(tr('Erro inesperado: {0}').format(exc), traceback.format_exc())
            from .errors import code_of, hint

            self.signals.failed.emit(self.path, self.gen, tr('Erro inesperado: {0}').format(exc) + "\n"
                                     + tr("O que fazer:") + " " + hint(code_of(exc)))

    def _record(self, message: str, tb: str = "") -> None:
        """Guarda o erro com a configuração usada nesta conversão (para o relatório de erro)."""
        from .diagnostics import record_error

        out = self.output
        record_error(self.path, message, tb, {
            "motor": self.engine, "tentar outro motor se falhar": self.fallback,
            "opções do motor": dict(self.opts or {}),
            "correção de caracteres": "ligada" if self.fix is not None else "desligada",
            "imagens": getattr(out, "images", None), "perfil": getattr(out, "profile", None),
            "metadados (frontmatter)": getattr(out, "frontmatter", None),
            "descrever imagens (Ollama)": getattr(out, "describe_images", None)})


# --------------------------------------------------------------------------- #
# Lista de arquivos com arrastar-e-soltar
# --------------------------------------------------------------------------- #
class FileList(QListWidget):
    """Fila de arquivos: aceita arquivos/pastas arrastados de fora e reordenação arrastando
    os próprios itens (a ordem define a numeração dos nomes de saída)."""
    files_dropped = Signal(list)
    order_changed = Signal()

    def __init__(self):
        super().__init__()
        self.setAcceptDrops(True)
        self.setSelectionMode(QAbstractItemView.ExtendedSelection)
        self.setAlternatingRowColors(True)
        self.setDragDropMode(QAbstractItemView.InternalMove)
        self.setDefaultDropAction(Qt.MoveAction)
        self.setContextMenuPolicy(Qt.ActionsContextMenu)

    @staticmethod
    def _external(e) -> bool:
        return e.mimeData().hasUrls() and e.source() is None

    def dragEnterEvent(self, e):
        if self._external(e):
            e.acceptProposedAction()
        else:
            super().dragEnterEvent(e)

    def dragMoveEvent(self, e):
        if self._external(e):
            e.acceptProposedAction()
        else:
            super().dragMoveEvent(e)

    def dropEvent(self, e):
        if self._external(e):
            paths = [u.toLocalFile() for u in e.mimeData().urls() if u.isLocalFile()]
            if paths:
                self.files_dropped.emit(paths)
                e.acceptProposedAction()
            return
        super().dropEvent(e)
        self.order_changed.emit()

    def paintEvent(self, e):
        super().paintEvent(e)
        if self.count() == 0:
            p = QPainter(self.viewport())
            p.setPen(self.palette().placeholderText().color())
            p.drawText(self.viewport().rect(), Qt.AlignCenter | Qt.TextWordWrap,
                       tr("Nenhum arquivo na fila"))


class PreviewBrowser(QTextBrowser):
    """Visualização que encontra as imagens extraídas (guardadas em memória)."""

    PAGE_WIDTH = 860            # largura máxima da “folha”: linhas compridas demais cansam a leitura

    def __init__(self):
        super().__init__()
        self.assets: dict[str, bytes] = {}
        self.document().setDocumentMargin(20)

    def resizeEvent(self, e):
        """Centraliza o texto numa coluna de leitura, como uma folha de papel, quando a janela é larga."""
        extra = max(0, (self.width() - self.PAGE_WIDTH) // 2)
        self.setViewportMargins(extra, 0, extra, 0)
        super().resizeEvent(e)

    def loadResource(self, rtype, url):
        if rtype == QTextDocument.ImageResource:
            data = self.assets.get(url.toString())
            if data:
                img = QImage.fromData(data)
                if not img.isNull() and img.width() > 900:
                    img = img.scaledToWidth(900, Qt.SmoothTransformation)
                return img
        return super().loadResource(rtype, url)


# --------------------------------------------------------------------------- #
# Visualizador do arquivo original / exportado
# --------------------------------------------------------------------------- #
class FileViewer(QWidget):
    """Mostra um arquivo dentro do programa: PDF de verdade (páginas), imagens, HTML e texto;
    DOCX, ODT, PPTX, XLSX, EPUB, RTF… aparecem como prévia convertida."""

    page_changed = Signal(int)          # página do PDF que o usuário está vendo (1, 2…)

    TEXT_EXTS = {".md", ".markdown", ".txt", ".csv", ".tsv", ".json", ".xml", ".rst", ".tex", ".log", ".yaml",
                 ".yml", ".py", ".js", ".ts", ".sql", ".ini", ".toml", ".jsonl", ".typ", ".adoc", ".org", ".wiki",
                 ".textile", ".jira"}
    IMG_EXTS = {".png", ".jpg", ".jpeg", ".gif", ".bmp", ".webp", ".tif", ".tiff"}

    def __init__(self, parent=None):
        from PySide6.QtWidgets import QStackedWidget

        super().__init__(parent)
        self.path: Path | None = None
        lay = QVBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        bar = QHBoxLayout()
        self.title = QLabel(tr("Nenhum arquivo"))
        self.title.setStyleSheet("color: palette(window-text);")
        self.title.setMinimumWidth(40)
        from PySide6.QtWidgets import QSizePolicy

        self.title.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Preferred)   # não força a largura mínima
        self.open_btn = QPushButton(tr("Abrir"))
        self.open_btn.setToolTip(tr("Abrir no aplicativo padrão do computador"))
        self.open_btn.clicked.connect(self._open_external)
        self.folder_btn = QPushButton(tr("Pasta"))
        self.folder_btn.setToolTip(tr("Abrir a pasta do arquivo"))
        self.folder_btn.clicked.connect(self._open_folder)
        self.zoom_out_btn = QPushButton("−")
        self.zoom_in_btn = QPushButton("+")
        self.zoom_label = QLabel("")
        self.fit_btn = QPushButton(tr("Largura"))
        for b, tip in ((self.zoom_out_btn, tr("Afastar (Ctrl + rodinha do mouse)")),
                       (self.zoom_in_btn, tr("Aproximar (Ctrl + rodinha do mouse)")),
                       (self.fit_btn, tr("Ajustar a página à largura"))):
            b.setToolTip(tip)
        for b in (self.zoom_out_btn, self.zoom_in_btn):
            b.setFixedWidth(32)
            b.setStyleSheet("padding: 2px 0px;")       # com o enchimento do tema, o “−”/“+” sumia
        self.zoom_out_btn.clicked.connect(lambda: self.zoom(1 / 1.2))
        self.zoom_in_btn.clicked.connect(lambda: self.zoom(1.2))
        self.fit_btn.clicked.connect(self.fit_width)
        bar.addWidget(self.title, 1)
        for w in (self.zoom_out_btn, self.zoom_label, self.zoom_in_btn, self.fit_btn):
            bar.addWidget(w)
        bar.addWidget(self.open_btn)
        bar.addWidget(self.folder_btn)
        lay.addLayout(bar)
        self.stack = QStackedWidget()
        self.msg = QLabel()
        self.msg.setAlignment(Qt.AlignCenter)
        self.msg.setWordWrap(True)
        self.text = QPlainTextEdit()
        self.text.setReadOnly(True)
        self.html = QTextBrowser()
        self.html.setOpenLinks(False)                # arquivos não confiáveis: links não são abertos
        img_scroll = QScrollArea()
        self.img = QLabel()
        self.img.setAlignment(Qt.AlignCenter)
        img_scroll.setWidget(self.img)
        img_scroll.setWidgetResizable(True)
        self.pdf_view = None
        try:
            from PySide6.QtPdf import QPdfDocument
            from PySide6.QtPdfWidgets import QPdfView

            self.pdf_doc = QPdfDocument(self)
            self.pdf_view = QPdfView(self)
            self.pdf_view.setPageMode(QPdfView.PageMode.MultiPage)
            self.pdf_view.setZoomMode(QPdfView.ZoomMode.FitToWidth)
            self.pdf_view.setDocument(self.pdf_doc)
            self.pdf_view.pageNavigator().currentPageChanged.connect(lambda p: self.page_changed.emit(p + 1))
            self.pdf_view.viewport().installEventFilter(self)       # Ctrl + rodinha = zoom
        except Exception:  # noqa: BLE001  - QtPdf ausente: PDFs aparecem como texto extraído
            self.pdf_doc = None
        for w in (self.msg, self.text, self.html, img_scroll) + ((self.pdf_view,) if self.pdf_view else ()):
            self.stack.addWidget(w)
        self._img_scroll = img_scroll
        lay.addWidget(self.stack, 1)
        self.show_message(tr("Selecione um arquivo."))

    def eventFilter(self, obj, ev):
        from PySide6.QtCore import QEvent

        if ev.type() == QEvent.Wheel and ev.modifiers() & Qt.ControlModifier and self.is_pdf():
            self.zoom(1.1 if ev.angleDelta().y() > 0 else 1 / 1.1)
            return True
        return super().eventFilter(obj, ev)

    def _keep_page(self):
        """Depois do zoom, volta para a página que estava à vista (o zoom mantém a rolagem em pixels)."""
        page = self.current_page()
        if page:
            self.pdf_view.setUpdatesEnabled(False)

            def back():
                self.pdf_view.pageNavigator().jump(page - 1, QPointF(), 0)
                self.pdf_view.setUpdatesEnabled(True)

            QTimer.singleShot(60, back)            # depois de o PDF refazer o layout com o novo zoom

    def zoom(self, factor: float) -> None:
        """Aproxima/afasta o PDF (ou a imagem)."""
        if self.is_pdf():
            self._keep_page()
            from PySide6.QtPdfWidgets import QPdfView

            cur = self.pdf_view.zoomFactor()
            if self.pdf_view.zoomMode() != QPdfView.ZoomMode.Custom:
                # partindo de “ajustar à largura”: estima o fator atual pela largura da página
                doc = self.pdf_doc
                pw = doc.pagePointSize(0).width() if doc and doc.pageCount() else 0
                cur = (self.pdf_view.viewport().width() / (pw * self.logicalDpiX() / 72)) if pw else 1.0
                self.pdf_view.setZoomMode(QPdfView.ZoomMode.Custom)
            self.pdf_view.setZoomFactor(max(0.2, min(cur * factor, 6.0)))
        elif self.stack.currentWidget() is self._img_scroll and self.img.pixmap() is not None:
            self._img_zoom = max(0.1, min(getattr(self, "_img_zoom", 1.0) * factor, 8.0))
            self._show_image()
        self._update_zoom_label()

    def fit_width(self) -> None:
        if self.is_pdf():
            self._keep_page()
            from PySide6.QtPdfWidgets import QPdfView

            self.pdf_view.setZoomMode(QPdfView.ZoomMode.FitToWidth)
        elif self.stack.currentWidget() is self._img_scroll:
            self._img_zoom = None
            self._show_image()
        self._update_zoom_label()

    def _update_zoom_label(self) -> None:
        if self.is_pdf():
            from PySide6.QtPdfWidgets import QPdfView

            custom = self.pdf_view.zoomMode() == QPdfView.ZoomMode.Custom
            self.zoom_label.setText(f"{self.pdf_view.zoomFactor() * 100:.0f}%" if custom else tr("Largura"))
        else:
            z = getattr(self, "_img_zoom", None)
            self.zoom_label.setText(f"{z * 100:.0f}%" if z else "")

    def _show_image(self) -> None:
        pm = getattr(self, "_img_full", None)
        if pm is None:
            return
        z = getattr(self, "_img_zoom", None)
        if z:
            self.img.setPixmap(pm.scaledToWidth(max(20, int(pm.width() * z)), Qt.SmoothTransformation))
        else:
            w = max(200, self._img_scroll.viewport().width() - 10)
            self.img.setPixmap(pm if pm.width() <= w else pm.scaledToWidth(w, Qt.SmoothTransformation))

    def is_pdf(self) -> bool:
        return self.pdf_view is not None and self.stack.currentWidget() is self.pdf_view

    def current_page(self) -> int:
        return self.pdf_view.pageNavigator().currentPage() + 1 if self.is_pdf() else 0

    def go_to_page(self, page: int) -> None:
        """Mostra a página `page` (1, 2…) de um PDF aberto."""
        if self.is_pdf() and page != self.current_page():
            from PySide6.QtCore import QPointF

            self.pdf_view.pageNavigator().jump(max(0, page - 1), QPointF(), 0)

    def show_message(self, text: str) -> None:
        self.msg.setText(text)
        self.stack.setCurrentWidget(self.msg)
        self.open_btn.setEnabled(False)
        self.folder_btn.setEnabled(False)

    def load(self, path: str | Path, note: str = "") -> None:
        p = Path(path)
        self.path = p
        if not p.is_file():
            self.title.setText(html.escape(p.name))
            self.show_message(tr("Documento sem arquivo de origem (escrito no programa)."))
            return
        self.open_btn.setEnabled(True)
        self.folder_btn.setEnabled(True)
        ext = p.suffix.lower()
        label = f"<b>{html.escape(p.name)}</b>"
        try:
            if ext == ".pdf" and self.pdf_doc is not None:
                self.pdf_doc.load(str(p))
                pages = self.pdf_doc.pageCount()
                if pages > 0:
                    self.stack.setCurrentWidget(self.pdf_view)
                    self._update_zoom_label()
                    self.title.setText(plural(pages, tr("{1} · 1 página"), tr("{1} · {0} páginas")).replace("{1}", label))
                    return
                self.title.setText(label)
                self.show_message(tr("Não foi possível abrir este PDF (protegido por senha ou corrompido)."))
                self.open_btn.setEnabled(True)
                return
            if ext in self.IMG_EXTS:
                img = QImage(str(p))
                if not img.isNull():
                    from PySide6.QtGui import QPixmap

                    w = max(200, self._img_scroll.viewport().width() - 10)
                    pm = QPixmap.fromImage(img)
                    self._img_full, self._img_zoom = pm, None
                    self.img.setPixmap(pm if pm.width() <= w else pm.scaledToWidth(w, Qt.SmoothTransformation))
                    self.stack.setCurrentWidget(self._img_scroll)
                    self._update_zoom_label()
                    self.title.setText(f"{label} · {img.width()}×{img.height()} px")
                    return
            if ext in (".html", ".htm", ".xhtml"):
                self.html.setHtml(p.read_text(encoding="utf-8", errors="replace"))
                self.stack.setCurrentWidget(self.html)
                self.title.setText(label)
                return
            if ext in self.TEXT_EXTS:
                data = p.read_bytes()[:3_000_000].decode("utf-8", errors="replace")
                self.text.setPlainText(data)
                self.stack.setCurrentWidget(self.text)
                self.title.setText(label)
                return
            # DOCX, ODT, PPTX, XLSX, EPUB, RTF, DOC…: prévia convertida
            QApplication.setOverrideCursor(Qt.WaitCursor)
            try:
                self.html.setHtml(self._preview_html(p))
            finally:
                QApplication.restoreOverrideCursor()
            self.stack.setCurrentWidget(self.html)
            self.title.setText(tr('{0} · prévia (o aspecto exato aparece no aplicativo padrão)').format(label)
                               + (f" · {html.escape(note)}" if note else ""))
        except Exception as exc:  # noqa: BLE001
            self.title.setText(label)
            self.show_message(tr('Não foi possível mostrar o arquivo aqui: {0}').format(exc))
            self.open_btn.setEnabled(True)

    @staticmethod
    def _preview_html(p: Path) -> str:
        from .engines import ENGINES, PANDOC_READERS, run_pandoc

        ext = p.suffix.lower()
        if ext in PANDOC_READERS and ENGINES["pandoc"].available()[0] and ext not in (".md", ".markdown"):
            try:
                return run_pandoc([str(p), "-f", PANDOC_READERS[ext], "-t", "html5"], timeout=60)
            except Exception:  # noqa: BLE001
                pass
        from .core import convert
        from .exporter import markdown_to_html
        from .postprocess import OutputOptions

        r = convert(p, output=OutputOptions(images="none"))
        return markdown_to_html(r.markdown)

    def _open_external(self) -> None:
        from PySide6.QtCore import QUrl
        from PySide6.QtGui import QDesktopServices

        if self.path and self.path.exists():
            QDesktopServices.openUrl(QUrl.fromLocalFile(str(self.path)))

    def _open_folder(self) -> None:
        from PySide6.QtCore import QUrl
        from PySide6.QtGui import QDesktopServices

        if self.path:
            QDesktopServices.openUrl(QUrl.fromLocalFile(str(self.path.parent)))


class FileViewerDialog(QDialog):
    def __init__(self, parent, path: Path, title: str = tr("Arquivo exportado")):
        super().__init__(parent)
        self.setWindowTitle(f"{title} — {path.name}")
        self.resize(900, 760)
        lay = QVBoxLayout(self)
        v = FileViewer(self)
        lay.addWidget(v)
        bb = QDialogButtonBox(QDialogButtonBox.Close)
        bb.button(QDialogButtonBox.Close).setText(tr("Fechar"))
        bb.rejected.connect(self.reject)
        lay.addWidget(bb)
        QTimer.singleShot(0, lambda: v.load(path))


# --------------------------------------------------------------------------- #
# Painel de configurações (motor + correção de caracteres)
# --------------------------------------------------------------------------- #
class _OllamaSignals(QObject):
    found = Signal(list, str)          # modelos, erro


# opções do PDF que tiram texto de propósito (desligadas por padrão: o arquivo sai completo)
CLEAN_OPTIONS = ("pdf_strip_headers", "pdf_strip_stamps", "pdf_strip_blank")


def migrate_clean_default(settings: QSettings) -> None:
    """Até 05/12/2026 os modos gravavam a limpeza ligada; agora o padrão é o arquivo completo (uma vez só)."""
    if settings.value("migr/arquivo_completo", False, type=bool):
        return
    for key in CLEAN_OPTIONS:
        settings.remove(f"opt/native/{key}")
    settings.setValue("migr/arquivo_completo", True)


class FitScrollArea(QScrollArea):
    """Rolagem só na vertical: a largura mínima acompanha o conteúdo, qualquer que seja a fonte do sistema."""

    MIN_WIDTH = 240

    def setWidget(self, widget: QWidget) -> None:  # noqa: N802 (nome do Qt)
        super().setWidget(widget)
        widget.installEventFilter(self)

    def eventFilter(self, obj, event) -> bool:  # noqa: N802
        if obj is self.widget() and event.type() == QEvent.LayoutRequest:
            self.updateGeometry()               # o conteúdo mudou (seção aberta, outro motor): recalcula
        return super().eventFilter(obj, event)

    def minimumSizeHint(self) -> QSize:  # noqa: N802
        base = super().minimumSizeHint()
        w = self.widget()
        if w is None:
            return base
        need = w.minimumSizeHint().width() + self.verticalScrollBar().sizeHint().width() + 2 * self.frameWidth()
        return QSize(max(self.MIN_WIDTH, need), base.height())


class SettingsPanel(QWidget):
    engine_changed = Signal()
    reconvert_needed = Signal()       # motor, modo, opções do motor ou descrição de imagens mudaram
    fix_changed = Signal()
    output_changed = Signal()
    theme_changed = Signal(str)
    look_changed = Signal()           # modelo da janela mudou (Central/Clássico)
    look_dialog = Signal()            # abrir “Aparência e acessibilidade…”
    threads_changed = Signal(int)
    reconvert = Signal(bool)          # True = todos, False = selecionados

    def __init__(self, settings: QSettings):
        super().__init__()
        self.settings = settings
        migrate_clean_default(settings)
        self._opt_widgets: dict[str, QWidget] = {}
        lay = QVBoxLayout(self)
        lay.setContentsMargins(8, 8, 8, 8)

        # ---- modo: desempenho × qualidade ----
        from .presets import PRESETS

        mbox = QGroupBox(tr("Principal"))
        mf = QFormLayout(mbox)
        self.mode = QComboBox()
        for pid, pr in PRESETS.items():
            self.mode.addItem(pr.label, pid)
            self.mode.setItemData(self.mode.count() - 1, pr.description, Qt.ToolTipRole)
        self.mode.addItem(tr("Personalizado"), "custom")
        self.mode.setItemData(self.mode.count() - 1, tr("Ajustes feitos à mão no motor e nas opções abaixo."),
                              Qt.ToolTipRole)
        self.mode.setCurrentIndex(max(0, self.mode.findData(self.settings.value("mode", "equilibrado"))))
        self.mode.setToolTip(tr("Rápido: lotes grandes de arquivos digitais. Equilibrado: o melhor para a maioria. "
                             "Máxima qualidade: PDFs difíceis e escaneados (mais lento)."))
        mf.addRow(tr("Velocidade:"), self.mode)
        self.mode_info = QLabel()
        self.mode_info.setWordWrap(True)
        self.mode_info.setProperty("hint", True)
        mf.addRow(self.mode_info)
        import os as _os

        self.threads = QSpinBox()
        self.threads.setRange(1, max(2, (_os.cpu_count() or 2)))
        self.threads.setValue(int(self.settings.value("queue/threads", min(4, _os.cpu_count() or 2))))
        self.threads.setToolTip(tr("Quantos arquivos convertem ao mesmo tempo. Menos = usa menos memória e "
                                "processador; mais = termina lotes mais rápido. A IA de layout sempre usa 1."))
        self.threads.valueChanged.connect(lambda v: (self.settings.setValue("queue/threads", v),
                                                     self.threads_changed.emit(v)))
        lay.addWidget(mbox)

        # ---- opções avançadas (abre e fecha; fica fechado de início) ----
        from PySide6.QtWidgets import QToolButton as _QTB

        self.adv_toggle = _QTB()
        self.adv_toggle.setText(tr("Opções avançadas"))
        self.adv_toggle.setCheckable(True)
        self.adv_toggle.setToolButtonStyle(Qt.ToolButtonTextBesideIcon)
        self.adv_toggle.setStyleSheet("QToolButton { border: none; font-weight: bold; padding: 4px 0; }")
        self.adv_toggle.setToolTip(tr("Motor de conversão, correção de caracteres, formato do Markdown, "
                                   "metadados, descrição de imagens, aparência"))
        lay.addWidget(self.adv_toggle)
        self.advanced = QWidget()
        adv = QVBoxLayout(self.advanced)
        adv.setContentsMargins(0, 0, 0, 0)
        lay.addWidget(self.advanced)
        perf = QGroupBox(tr("Desempenho"))
        pf = QFormLayout(perf)
        from . import perf as _perf

        self.perf_profile = QComboBox()
        for pid, label, tip in (
                ("economico", tr("Econômico"), tr("Usa metade do processador e um arquivo por vez: dá para continuar "
                                                 "usando o computador com folga enquanto converte.")),
                ("equilibrado", tr("Equilibrado (recomendado)"), tr("Usa todo o processador menos um núcleo, que fica "
                                                                   "livre para a janela e os outros programas.")),
                ("maximo", tr("Máximo"), tr("Usa todo o processador: o mais rápido para lotes grandes e escaneados, mas o "
                                            "computador fica mais lento para outras coisas enquanto converte.")),
                ("personalizado", tr("Personalizado"), tr("Você escolhe os números abaixo."))):
            self.perf_profile.addItem(label, pid)
            self.perf_profile.setItemData(self.perf_profile.count() - 1, tip, Qt.ToolTipRole)
        self.perf_profile.setToolTip(tr("Quanto do computador o Markinho pode usar ao converter. Mais = termina "
                                        "antes; menos = sobra mais para outros programas."))
        self.perf_workers = QSpinBox()
        self.perf_workers.setRange(1, max(1, _perf.cpu_count()))
        self.perf_workers.setToolTip(tr("Quantas páginas escaneadas o OCR lê ao mesmo tempo (um núcleo do "
                                        "processador para cada)."))
        self.perf_info = QLabel()
        self.perf_info.setWordWrap(True)
        self.perf_info.setProperty("hint", True)
        pf.addRow(tr("Uso do computador:"), self.perf_profile)
        pf.addRow(tr("Páginas de OCR ao mesmo tempo:"), self.perf_workers)
        pf.addRow(tr("Conversões ao mesmo tempo:"), self.threads)
        pf.addRow(self.perf_info)
        saved = str(self.settings.value("perf/profile", "equilibrado"))
        self.perf_profile.setCurrentIndex(max(0, self.perf_profile.findData(saved)))
        self.perf_workers.setValue(int(self.settings.value("perf/workers", 0) or 0) or _perf.default_workers())
        self.perf_profile.currentIndexChanged.connect(lambda _i: self._perf_changed())
        self.perf_workers.valueChanged.connect(lambda _v: self._perf_changed())
        self._perf_changed(initial=True)
        self.resume = QCheckBox(tr("Retomar lotes interrompidos"))
        self.resume.setChecked(self.settings.value("batch/resume", True, type=bool))
        self.resume.setToolTip(tr("Se o Markinho fechar ou o computador desligar no meio de um lote, ele continua de "
                                  "onde parou: oferece a fila que faltou ao abrir de novo e, no botão direito, na "
                                  "pasta monitorada e no terminal, pula o que já foi convertido e não mudou "
                                  "(confere a impressão digital SHA-256 de cada arquivo)."))
        self.resume.toggled.connect(lambda v: self.settings.setValue("batch/resume", v))
        pf.addRow(self.resume)
        adv.addWidget(perf)

        def _adv(on: bool) -> None:
            self.advanced.setVisible(on)
            self.adv_toggle.setArrowType(Qt.DownArrow if on else Qt.RightArrow)
            self.settings.setValue("ui/advanced", on)
        self.adv_toggle.toggled.connect(_adv)
        self.adv_toggle.setChecked(self.settings.value("ui/advanced", False, type=bool))
        _adv(self.adv_toggle.isChecked())

        # ---- motor ----
        box = QGroupBox(tr("Motor de conversão"))
        self.engine_box = box
        bl = QVBoxLayout(box)
        self.engine = QComboBox()
        self.engine.addItem(tr("Automático (melhor disponível)"), AUTO)
        for eng in ENGINES.values():
            ok, why = eng.available()
            self.engine.addItem(eng.name + ("" if ok else tr("  (não instalado)")), eng.id)
            idx = self.engine.count() - 1
            self.engine.setItemData(idx, eng.description + ("" if ok else tr('\n\nInstalar: {0}').format(eng.install_hint)),
                                    Qt.ToolTipRole)
            if not ok:                      # aparece (para saber que existe), mas não pode ser escolhido
                item = self.engine.model().item(idx)
                if item is not None:
                    item.setEnabled(False)
        bl.addWidget(self.engine)
        self.engine_info = QLabel()
        self.engine_info.setWordWrap(True)
        self.engine_info.setTextInteractionFlags(Qt.TextSelectableByMouse)
        self.engine_info.setProperty("hint", True)
        bl.addWidget(self.engine_info)
        self.opt_form = QFormLayout()
        self.opt_form.setFieldGrowthPolicy(QFormLayout.AllNonFixedFieldsGrow)
        bl.addLayout(self.opt_form)
        adv.addWidget(box)

        # ---- correção de caracteres ----
        self.fix_box = QGroupBox(tr("Correção de caracteres"))
        self.fix_box.setCheckable(True)
        self.fix_box.setToolTip(tr("Corrige caracteres perdidos ou trocados na extração "
                                "(codificação errada, acentos soltos, ligaduras…)."))
        fl_outer = QVBoxLayout(self.fix_box)
        frow = QHBoxLayout()
        self.fix_summary = QLabel()
        self.fix_summary.setProperty("hint", True)
        self.fix_more = _QTB()
        self.fix_more.setText(tr("Escolher quais"))
        self.fix_more.setCheckable(True)
        self.fix_more.setToolButtonStyle(Qt.ToolButtonTextBesideIcon)
        self.fix_more.setArrowType(Qt.RightArrow)
        frow.addWidget(self.fix_summary, 1)
        frow.addWidget(self.fix_more)
        fl_outer.addLayout(frow)
        self.fix_details = QWidget()
        fl = QVBoxLayout(self.fix_details)
        fl.setContentsMargins(0, 0, 0, 0)
        fl_outer.addWidget(self.fix_details)
        self.fix_details.setVisible(False)
        self.fix_more.toggled.connect(lambda on: (self.fix_details.setVisible(on),
                                                  self.fix_more.setArrowType(Qt.DownArrow if on else Qt.RightArrow)))
        self.fix_checks: dict[str, QCheckBox] = {}
        defaults = FixOptions()
        for key in FixOptions.keys():
            label, tip = FixOptions.LABELS[key]
            cb = QCheckBox(label)
            cb.setToolTip(tip)
            cb.setChecked(self.settings.value(f"fix/{key}", getattr(defaults, key), type=bool))
            cb.toggled.connect(self._fix_toggled)
            fl.addWidget(cb)
            self.fix_checks[key] = cb
        row = QHBoxLayout()
        b_all = QPushButton(tr("Todas"))
        b_all.clicked.connect(lambda: self._set_all_fix(True))
        b_none = QPushButton(tr("Nenhuma"))
        b_none.clicked.connect(lambda: self._set_all_fix(False))
        row.addWidget(b_all)
        row.addWidget(b_none)
        row.addStretch()
        fl.addLayout(row)
        self.fix_box.setChecked(self.settings.value("fix/enabled", True, type=bool))
        self.fix_box.toggled.connect(self._fix_toggled)
        for cb in self.fix_checks.values():
            cb.toggled.connect(self._update_fix_summary)
        self._update_fix_summary()
        adv.addWidget(self.fix_box)

        # ---- saída ----
        obox = QGroupBox(tr("Formato e extras"))
        of = QFormLayout(obox)
        of.setFieldGrowthPolicy(QFormLayout.AllNonFixedFieldsGrow)
        self.images = QComboBox()
        for val, lbl in IMAGE_MODES:
            self.images.addItem(lbl, val)
        self.images.setCurrentIndex(max(0, self.images.findData(self.settings.value("out/images", "folder"))))
        self.images.setToolTip(tr("Imagens extraídas dos documentos. A pasta é gravada ao lado do .md ao salvar."))
        mf.addRow(tr("Imagens:"), self.images)
        self.profile = QComboBox()
        for val, lbl in PROFILES:
            self.profile.addItem(lbl, val)
        self.profile.setCurrentIndex(max(0, self.profile.findData(self.settings.value("out/profile", "gfm"))))
        self.profile.setToolTip(tr("Dialeto do Markdown final: cada programa (GitHub, Obsidian, IAs) "
                                "entende o Markdown de um jeito um pouco diferente."))
        of.addRow(tr("Formato do Markdown:"), self.profile)
        self.frontmatter = QCheckBox(tr("Metadados no topo (frontmatter YAML)"))
        self.frontmatter.setToolTip(tr("Título, autor, datas e arquivo de origem em um bloco --- no início do .md."))
        self.frontmatter.setChecked(self.settings.value("out/frontmatter", False, type=bool))
        of.addRow(self.frontmatter)
        arow = QHBoxLayout()
        self.anon = QCheckBox(tr("Anonimizar dados pessoais"))
        self.anon.setToolTip(tr("Troca CPF, CNPJ, e-mails, telefones, nomes da sua lista e outros dados por marcadores "
                             "como [PESSOA 1]; tira autor e datas dos metadados e os dados escondidos das imagens. "
                             "Tudo no seu computador. Revise o resultado: nunca é 100%.\n\n")
                             + __import__("markinho.anonymize", fromlist=["DISCLAIMER"]).DISCLAIMER)
        self.anon.setChecked(self.settings.value("anon/enabled", False, type=bool))
        b_anon = QPushButton(tr("Opções…"))
        b_anon.setToolTip(tr("Escolher o que anonimizar e como"))
        b_anon.clicked.connect(self._anon_dialog)
        arow.addWidget(self.anon, 1)
        arow.addWidget(b_anon)
        mf.addRow(arow)
        from .gui_tools import anon_warning

        self.anon_warn = anon_warning(tr("Revise sempre o arquivo anonimizado antes de usar: o Markinho não se "
                                      "responsabiliza por dados não encontrados ou trocados por engano. Na sua "
                                      "lista, maiúsculas e acentos não importam, mas cada variação do nome "
                                      "precisa ser escrita."))
        self.anon_warn.setVisible(self.anon.isChecked())
        mf.addRow(self.anon_warn)
        self.anon_names_warn = anon_warning(tr("Sem o pacote extra Nomes (Ferramentas › Pacotes extras), nomes que "
                                               "aparecem sem pista, como “Ontem Maria Souza…”, NÃO são trocados."))
        self.anon_names_warn.setVisible(self.anon.isChecked() and not _names_pack_installed())
        mf.addRow(self.anon_names_warn)
        self.anon.toggled.connect(self._anon_toggled)
        self.anon.toggled.connect(self._output_toggled)
        self.coverage = QCheckBox(tr("Medir a cobertura do texto"))
        self.coverage.setToolTip(tr("Mostra quanto das palavras do arquivo original apareceu no resultado e o que "
                                 "faltou (Ferramentas › Cobertura do texto). Vale para PDF digital, Word, "
                                 "PowerPoint e planilhas. Deixa a conversão de PDFs um pouco mais lenta."))
        self.coverage.setChecked(self.settings.value("out/coverage", True, type=bool))
        of.addRow(self.coverage)
        self.alert_ai = QCheckBox(tr("Alerta de manipulação da IA"))
        self.alert_ai.setToolTip(tr("Recomendado: deixe ligado. Avisa quando o documento tenta manipular a IA: "
                                    "procura texto que quem lê não vê (letra branca, oculta ou minúscula), frases que "
                                    "dão ordens à IA e caracteres invisíveis. Com aviso, o arquivo só é salvo depois "
                                    "da sua decisão. Desligado, nada é conferido: use só se você confia nos "
                                    "documentos. Os assistentes de IA (MCP) recebem o aviso sempre."))
        self.alert_ai.setChecked(self.settings.value("out/injection", True, type=bool))
        of.addRow(self.alert_ai)
        self.strip_hidden = QCheckBox(tr("Tirar texto escondido"))
        self.strip_hidden.setToolTip(tr("Com o aviso ligado, o Markinho avisa quando o documento tem texto que quem lê "
                                        "não vê (letra branca, oculta ou minúscula), frases que dão ordens à IA ou "
                                        "caracteres invisíveis. Marque para tirar o texto escondido e os caracteres "
                                        "invisíveis do resultado. Desligado: o arquivo sai completo."))
        self.strip_hidden.setChecked(self.settings.value("out/strip_hidden", False, type=bool))
        of.addRow(self.strip_hidden)
        from .gui_tools import struck_choices

        self.struck = QComboBox()
        for m, label, tip in struck_choices():
            self.struck.addItem(label, m)
            self.struck.setItemData(self.struck.count() - 1, tip, Qt.ToolTipRole)
        self.struck.setToolTip(tr("O que fazer com o texto riscado (tachado) do original. Riscado costuma querer "
                                  "dizer “revogado” ou “removido”. Para cada documento, a faixa amarela deixa "
                                  "trocar ou escolher trecho por trecho."))
        self.struck.setAccessibleName(tr("Texto riscado"))
        self.struck.setCurrentIndex(max(0, self.struck.findData(self.settings.value("out/struck", "manter"))))
        of.addRow(tr("Texto riscado:"), self.struck)
        self.describe = QCheckBox(tr("Descrever imagens com IA local (Ollama)"))
        self.describe.setToolTip(tr("Gera o texto alternativo das imagens com um modelo de visão rodando no "
                                 "seu computador (ex.: ollama pull qwen2.5vl:3b). Não precisa de internet."))
        self.describe.setChecked(self.settings.value("out/describe", False, type=bool))
        of.addRow(self.describe)
        mrow = QHBoxLayout()
        self.ollama_model = QComboBox()
        self.ollama_model.setEditable(True)
        self.ollama_model.setToolTip(tr("Modelo de visão do Ollama. Vazio = o primeiro encontrado."))
        saved_model = self.settings.value("out/ollama_model", "")
        if saved_model:
            self.ollama_model.addItem(saved_model)
        b_ref = QPushButton("↻")
        b_ref.setFixedWidth(32)
        b_ref.setToolTip(tr("Procurar modelos no Ollama"))
        b_ref.clicked.connect(self._refresh_ollama)
        mrow.addWidget(self.ollama_model, 1)
        mrow.addWidget(b_ref)
        self.ollama_refresh_btn = b_ref
        self.ollama_label = QLabel(tr("Modelo:"))
        of.addRow(self.ollama_label, mrow)
        self.ollama_status = QLabel()
        self.ollama_status.setWordWrap(True)
        self.ollama_status.setTextFormat(Qt.RichText)
        self.ollama_status.setOpenExternalLinks(True)
        self.ollama_status.setProperty("hint", True)
        of.addRow(self.ollama_status)
        self._ollama_sig = _OllamaSignals()
        self._ollama_sig.found.connect(self._ollama_found)
        self.describe.toggled.connect(self._describe_toggled)
        self.out_hint = QLabel()
        self.out_hint.setWordWrap(True)
        self.out_hint.setProperty("hint", True)
        of.addRow(self.out_hint)
        # alerta de opções que se anulam (ex.: descrever imagens com um perfil que remove as imagens)
        from PySide6.QtWidgets import QFrame

        self.conflict_box = QFrame()
        self.conflict_box.setStyleSheet("QFrame{background: #fff3cd; border: 1px solid #e0b100; border-radius: 4px;}"
                                        "QLabel{color: #3d2e00; border: none; background: transparent;}")
        cb = QVBoxLayout(self.conflict_box)
        cb.setContentsMargins(8, 6, 8, 6)
        self.conflict_label = QLabel()
        self.conflict_label.setWordWrap(True)
        self.conflict_fix = QPushButton()
        self.conflict_fix.clicked.connect(self._fix_conflict)
        cb.addWidget(self.conflict_label)
        cb.addWidget(self.conflict_fix)
        self.conflict_box.setVisible(False)
        mf.addRow(self.conflict_box)
        for w in (self.images, self.profile):
            w.currentIndexChanged.connect(self._output_toggled)
        self.frontmatter.toggled.connect(self._output_toggled)
        self.describe.toggled.connect(self._output_toggled)
        self.coverage.toggled.connect(self._output_toggled)
        self.strip_hidden.toggled.connect(self._output_toggled)
        self.struck.currentIndexChanged.connect(self._output_toggled)
        self.alert_ai.toggled.connect(self._output_toggled)
        self.ollama_model.currentTextChanged.connect(self._output_toggled)
        for w in (self.ollama_model, self.ollama_refresh_btn, self.ollama_label):
            w.setEnabled(self.describe.isChecked())
        adv.addWidget(obox)

        # ---- aparência ----
        abox = QGroupBox(tr("Aparência"))
        af = QFormLayout(abox)
        from . import appearance as _ap

        self.template = QComboBox()
        for val in _ap.TEMPLATES:
            self.template.addItem(_ap.template_label(val), val)
        self.template.setCurrentIndex(max(0, self.template.findData(_ap.Look.load(self.settings).template)))
        self.template.currentIndexChanged.connect(
            lambda _i: (self.settings.setValue("ui/template", self.template.currentData()), self.look_changed.emit()))
        af.addRow(tr("Modelo da janela:"), self.template)
        self.theme = QComboBox()
        for val in _ap.THEMES:
            self.theme.addItem(_ap.theme_label(val), val)
        self.theme.setCurrentIndex(max(0, self.theme.findData(self.settings.value("theme", "system"))))
        self.theme.currentIndexChanged.connect(
            lambda _i: (self.settings.setValue("theme", self.theme.currentData()),
                        self.theme_changed.emit(self.theme.currentData())))
        af.addRow(tr("Tema:"), self.theme)
        look_btn = QPushButton(tr("Fonte, tamanho e espaço das letras…"))
        look_btn.setToolTip(tr("Aparência e acessibilidade: fonte, tamanho e espaço entre as letras, modelo e tema"))
        look_btn.clicked.connect(self.look_dialog.emit)
        af.addRow(look_btn)
        from .i18n import LANGUAGES

        self.lang = QComboBox()
        for val, lbl in LANGUAGES:
            self.lang.addItem(tr("Automático (idioma do sistema)") if val == "auto" else lbl, val)   # cada idioma no próprio nome
        self.lang.setCurrentIndex(max(0, self.lang.findData(str(self.settings.value("ui/lang", "auto")))))
        self.lang_note = QLabel(tr("Vale ao abrir o Markinho de novo."))
        self.lang_note.setStyleSheet("color:gray")
        self.lang_note.setVisible(False)
        self.lang.currentIndexChanged.connect(
            lambda _i: (self.settings.setValue("ui/lang", self.lang.currentData()), self.lang_note.setVisible(True)))
        af.addRow(tr("Idioma:"), self.lang)
        af.addRow("", self.lang_note)
        adv.addWidget(abox)

        # ---- reconverter ----
        rl = QHBoxLayout()
        b_sel = QPushButton(tr("Reconverter selecionados"))
        b_sel.clicked.connect(lambda: self.reconvert.emit(False))
        b_allc = QPushButton(tr("Reconverter todos"))
        b_allc.clicked.connect(lambda: self.reconvert.emit(True))
        rl.addWidget(b_sel)
        rl.addWidget(b_allc)
        adv.addLayout(rl)
        hint = QLabel(tr("Mudanças no motor valem para os próximos arquivos; use “Reconverter” para "
                      "aplicá-las aos que já estão na lista. Correções, perfil, metadados e o modo das "
                      "imagens são aplicados na hora."))
        hint.setWordWrap(True)
        hint.setProperty("hint", True)
        adv.addWidget(hint)
        lay.addStretch()

        saved = self.settings.value("engine", AUTO)
        if saved in ENGINES and not ENGINES[saved].available()[0]:
            saved = AUTO                    # motor de antes não está disponível aqui: volta ao automático
            self.settings.setValue("engine", AUTO)
        i = self.engine.findData(saved)
        self.engine.setCurrentIndex(max(i, 0))
        self.engine.currentIndexChanged.connect(self._engine_selected)
        self._build_options()
        self._update_out_hint()
        self._update_mode_info()
        self.mode.currentIndexChanged.connect(self._mode_selected)

    # --- motor ---
    def _perf_changed(self, initial: bool = False) -> None:
        """Perfil de uso do computador: ajusta as páginas de OCR e os arquivos ao mesmo tempo."""
        from . import perf as _perf

        profile = self.perf_profile.currentData()
        custom = profile == "personalizado"
        self.perf_workers.setEnabled(custom)
        self.threads.setEnabled(custom)
        if not custom:
            for w, v in ((self.perf_workers, _perf.profile_workers(profile)),
                         (self.threads, _perf.profile_files(profile))):
                w.blockSignals(w is self.perf_workers)
                w.setValue(v)
                w.blockSignals(False)
        if not initial:
            self.settings.setValue("perf/profile", profile)
            self.settings.setValue("perf/workers", self.perf_workers.value())
            self.settings.setValue("queue/threads", self.threads.value())
        n = _perf.apply_settings(self.settings)
        files = plural(self.threads.value(), tr("converte 1 arquivo por vez."),
                       tr("converte {0} arquivos ao mesmo tempo."))
        self.perf_info.setText(tr("Usa até {0} de {1} núcleos para ler páginas escaneadas e {2}")
                               .format(n, _perf.cpu_count(), files))

    def sync_look(self, look) -> None:
        """Deixa as listas de modelo e tema iguais ao que foi escolhido em outro lugar (menu, janela)."""
        for combo, val in ((self.template, look.template), (self.theme, look.theme)):
            combo.blockSignals(True)
            combo.setCurrentIndex(max(0, combo.findData(val)))
            combo.blockSignals(False)

    def engine_id(self) -> str:
        return self.engine.currentData()

    def _engine_selected(self) -> None:
        self.settings.setValue("engine", self.engine_id())
        self._build_options()
        if not getattr(self, "_applying_mode", False):
            self._set_custom()
            self.reconvert_needed.emit()
        self.engine_changed.emit()

    # --- modos ---
    def set_cleaning(self, on: bool) -> None:
        """Tirar (on) ou manter (off, o padrão) cabeçalhos, rodapés, números de página e carimbos do PDF."""
        for key in CLEAN_OPTIONS:
            self.settings.setValue(f"opt/native/{key}", on)
        self.settings.setValue("opt/docling/pdf_strip_headers", on)        # Máxima qualidade (Docling)
        self._set_custom()
        self._build_options()

    def _set_custom(self) -> None:
        if hasattr(self, "mode") and self.mode.currentData() != "custom":
            self.mode.blockSignals(True)
            self.mode.setCurrentIndex(self.mode.findData("custom"))
            self.mode.blockSignals(False)
            self.settings.setValue("mode", "custom")
            self._update_mode_info()

    def _update_mode_info(self) -> None:
        from .presets import PRESETS, resolve

        pid = self.mode.currentData()
        if pid == "custom":
            self.mode_info.setText(tr("Usando as escolhas feitas à mão abaixo."))
            return
        engine, _, _ = resolve(pid)
        text = PRESETS[pid].description
        if pid == "qualidade" and engine != "docling":
            text += tr(" — sem o pacote IA de layout (Docling): usando o motor nativo com o OCR mais preciso nas páginas escaneadas.")
        self.mode_info.setText(text)

    def _mode_selected(self) -> None:
        from .engines import ENGINES
        from .presets import resolve

        pid = self.mode.currentData()
        self.settings.setValue("mode", pid)
        if pid != "custom":
            engine, per_engine, images = resolve(pid)
            for eid, opts in per_engine.items():
                for k, v in opts.items():
                    self.settings.setValue(f"opt/{eid}/{k}", v)
            self._applying_mode = True
            target = engine if engine in ENGINES and pid == "qualidade" else AUTO
            self.engine.setCurrentIndex(max(0, self.engine.findData(target)))
            self._build_options()
            self._applying_mode = False
            if images:
                self.images.setCurrentIndex(max(0, self.images.findData(images)))
        self._update_mode_info()
        self.engine_changed.emit()
        self.reconvert_needed.emit()

    def _build_options(self) -> None:
        while self.opt_form.rowCount():
            self.opt_form.removeRow(0)
        self._opt_widgets.clear()
        eid = self.engine_id()
        if eid == AUTO:
            avail = [e.name for e in ENGINES.values() if e.available()[0]]
            self.engine_info.setText(
                tr("Escolhe sozinho o melhor motor instalado para cada tipo de arquivo (sem IA por padrão, "
                "que é mais rápido). Instalados: ") + ", ".join(avail) + ".")
            return
        eng = ENGINES[eid]
        ok, why = eng.available()
        info = eng.description
        info += tr('\n✔ {0}').format(why) if ok else tr('\n✖ {0}\nInstalar: {1}').format(why, eng.install_hint)
        self.engine_info.setText(info)
        for opt in eng.options:
            key = f"opt/{eid}/{opt.key}"
            if opt.kind == "bool":
                w = QCheckBox(opt.label)
                w.setChecked(self.settings.value(key, opt.default, type=bool))
                w.toggled.connect(lambda v, k=key: (self.settings.setValue(k, v), self._set_custom(),
                                                    self.reconvert_needed.emit()))
                self.opt_form.addRow(w)
            elif opt.kind == "choice":
                w = QComboBox()
                for val, lbl in opt.choices:
                    w.addItem(lbl, val)
                w.setCurrentIndex(max(0, w.findData(self.settings.value(key, opt.default))))
                w.currentIndexChanged.connect(lambda _i, k=key, cw=w: (self.settings.setValue(k, cw.currentData()),
                                                                       self._set_custom(),
                                                                       self.reconvert_needed.emit()))
                self.opt_form.addRow(opt.label + ":", w)
            elif opt.kind == "int":
                w = QSpinBox()
                w.setRange(0, 40)
                w.setSuffix(" %")
                w.setValue(int(self.settings.value(key, opt.default) or 0))
                w.valueChanged.connect(lambda v, k=key: (self.settings.setValue(k, v), self.reconvert_needed.emit()))
                self.opt_form.addRow(opt.label + ":", w)
            else:
                w = QLineEdit(str(self.settings.value(key, opt.default)))
                w.textChanged.connect(lambda v, k=key: (self.settings.setValue(k, v), self.reconvert_needed.emit()))
                self.opt_form.addRow(opt.label + ":", w)
            if opt.help:
                w.setToolTip(opt.help)
            w.setEnabled(ok)
            self._opt_widgets[opt.key] = w

    def _update_fix_summary(self, *_):
        on = sum(cb.isChecked() for cb in self.fix_checks.values())
        self.fix_summary.setText(tr('{0} de {1} correções ligadas').format(on, len(self.fix_checks)))

    def reload_output(self) -> None:
        """Relê as opções de saída salvas (ex.: depois do assistente inicial)."""
        for combo, key, default in ((self.images, "out/images", "folder"), (self.profile, "out/profile", "gfm")):
            combo.setCurrentIndex(max(0, combo.findData(self.settings.value(key, default))))
        self.frontmatter.setChecked(self.settings.value("out/frontmatter", False, type=bool))
        self.anon.setChecked(self.settings.value("anon/enabled", False, type=bool))
        i = self.mode.findData(self.settings.value("mode", "equilibrado"))     # o assistente pode trocar o modo
        if i >= 0 and i != self.mode.currentIndex():
            self.mode.setCurrentIndex(i)

    def engine_options(self, eid: str | None = None) -> dict[str, Any]:
        eid = eid or self.engine_id()
        if eid == AUTO:
            # no modo automático, cada motor usa as opções salvas para ele
            return {}
        from .quick import engine_options

        return engine_options(self.settings, eid)

    # --- correção ---
    def fix_options(self) -> FixOptions | None:
        if not self.fix_box.isChecked():
            return None
        return FixOptions(**{k: cb.isChecked() for k, cb in self.fix_checks.items()})

    def _set_all_fix(self, value: bool) -> None:
        for cb in self.fix_checks.values():
            cb.blockSignals(True)
            cb.setChecked(value)
            cb.blockSignals(False)
        self._fix_toggled()

    # --- saída ---
    def output_options(self) -> OutputOptions:
        from .decisoes import saved_fields
        from .quick import anon_options

        fields = {**saved_fields(self.settings.value), "struck": self.struck.currentData() or "manter"}
        return OutputOptions(images=self.images.currentData(), profile=self.profile.currentData(),
                             frontmatter=self.frontmatter.isChecked(), describe_images=self.describe.isChecked(),
                             ollama_model=self.ollama_model.currentText().strip(),
                             anon=anon_options(self.settings) if self.anon.isChecked() else None,
                             coverage=self.coverage.isChecked(), strip_hidden=self.strip_hidden.isChecked(),
                             injection=self.alert_ai.isChecked(), **fields)

    def _anon_toggled(self, on: bool) -> None:
        """Na primeira vez, a pessoa precisa confirmar que leu o aviso de responsabilidade."""
        import os

        from .anonymize import DISCLAIMER, LIST_HELP

        if on and not self.settings.value("anon/ack", False, type=bool) and os.environ.get("MARKINHO_QUIET") != "1":
            box = QMessageBox(QMessageBox.Warning, "Anonimizar dados pessoais",
                              tr('<b>Antes de usar a anonimização, leia:</b><br><br>⚠ <b>{0}</b><br><br>A anonimização automática nunca é 100%: nomes sem pista (como “Rosa”) só são trocados se estiverem na sua lista ou com o pacote extra Nomes, que também pode errar.<br><br><b>Sua lista:</b> {1}').format(DISCLAIMER, LIST_HELP), parent=self)
            ok = box.addButton(tr("Li e entendi — anonimizar"), QMessageBox.AcceptRole)
            box.addButton(tr("Cancelar"), QMessageBox.RejectRole)
            box.exec()
            if box.clickedButton() is not ok:
                self.anon.blockSignals(True)
                self.anon.setChecked(False)
                self.anon.blockSignals(False)
                self.anon_warn.setVisible(False)
                self.anon_names_warn.setVisible(False)
                return
            self.settings.setValue("anon/ack", True)
        self.anon_warn.setVisible(on)
        self.anon_names_warn.setVisible(on and not _names_pack_installed())

    def _anon_dialog(self) -> None:
        from .gui_tools import AnonDialog

        if AnonDialog(self, self.settings).exec() == QDialog.Accepted:
            if not self.anon.isChecked():
                self.anon.setChecked(True)          # já avisa a mudança
            else:
                self._output_toggled()

    def _output_toggled(self, *_):
        self.settings.setValue("out/images", self.images.currentData())
        self.settings.setValue("out/profile", self.profile.currentData())
        self.settings.setValue("out/frontmatter", self.frontmatter.isChecked())
        self.settings.setValue("anon/enabled", self.anon.isChecked())
        self.settings.setValue("out/describe", self.describe.isChecked())
        self.settings.setValue("out/coverage", self.coverage.isChecked())
        self.settings.setValue("out/strip_hidden", self.strip_hidden.isChecked())
        self.settings.setValue("out/struck", self.struck.currentData() or "manter")
        self.settings.setValue("out/injection", self.alert_ai.isChecked())
        self.settings.setValue("out/ollama_model", self.ollama_model.currentText().strip())
        self._update_out_hint()
        self.output_changed.emit()

    def conflict(self) -> tuple[str, str, str] | None:
        """(mensagem, texto do botão, ação) quando duas opções de saída se anulam."""
        if self.describe.isChecked() and self.profile.currentData() == "llm":
            return (tr("⚠ <b>A descrição das imagens não vai aparecer:</b> o perfil “Texto para IA” remove as "
                    "imagens do resultado."), tr("Usar o perfil GitHub (GFM)"), "profile")
        if self.describe.isChecked() and self.images.currentData() == "none":
            return (tr("⚠ <b>A descrição das imagens não vai aparecer:</b> “Imagens: não incluir” descarta as "
                    "imagens antes de descrevê-las."), tr("Incluir as imagens (pasta ao lado do .md)"), "images")
        return None

    def _fix_conflict(self) -> None:
        c = self.conflict()
        if c and c[2] == "profile":
            self.profile.setCurrentIndex(max(0, self.profile.findData("gfm")))
        elif c and c[2] == "images":
            self.images.setCurrentIndex(max(0, self.images.findData("folder")))

    def _update_out_hint(self):
        notes = []
        if self.profile.currentData() == "llm" and not self.describe.isChecked():
            notes.append(tr("O perfil “Texto para IA” remove imagens e comentários para economizar tokens."))
        self.out_hint.setText(" ".join(notes))
        self.out_hint.setVisible(bool(notes))
        c = self.conflict()
        if hasattr(self, "conflict_box"):
            self.conflict_box.setVisible(c is not None)
            if c:
                self.conflict_label.setText(c[0])
                self.conflict_fix.setText(c[1])

    def _describe_toggled(self, on: bool) -> None:
        for w in (self.ollama_model, self.ollama_refresh_btn, self.ollama_label):
            w.setEnabled(on)
        self.reconvert_needed.emit()              # a descrição acontece durante a conversão
        if on:
            self._refresh_ollama()                 # procura sozinho, sem travar a janela
        else:
            self.ollama_status.clear()

    def _refresh_ollama(self):
        """Procura o Ollama em segundo plano (a janela não congela enquanto espera)."""
        self.ollama_refresh_btn.setEnabled(False)
        self.ollama_status.setText(tr("Procurando o Ollama neste computador…"))
        sig = self._ollama_sig

        class _Find(QRunnable):
            def run(self_inner):
                from .describe import list_models

                try:
                    sig.found.emit(list_models(), "")
                except Exception as exc:  # noqa: BLE001
                    sig.found.emit([], str(exc))

        QThreadPool.globalInstance().start(_Find())

    def _ollama_found(self, models: list, _error: str) -> None:
        from .describe import VISION_HINTS

        self.ollama_refresh_btn.setEnabled(self.describe.isChecked())
        cur = self.ollama_model.currentText()
        vis = [m for m in models if any(h in m.lower() for h in VISION_HINTS)]
        self.ollama_model.blockSignals(True)
        self.ollama_model.clear()
        for m in vis + [m for m in models if m not in vis]:
            self.ollama_model.addItem(m)
        if cur and (cur in models or not models):
            self.ollama_model.setCurrentText(cur)
        self.ollama_model.blockSignals(False)
        how = ("<code>ollama pull qwen2.5vl:3b</code>")
        if not models:
            self.ollama_model.lineEdit().setPlaceholderText(tr("nenhum modelo encontrado"))
            self.ollama_status.setText(
                tr("⚠ <b>O Ollama não foi encontrado neste computador.</b> A descrição de imagens precisa dele — é um programa gratuito que roda a IA aqui mesmo, sem internet. Para usar: 1) instale em <a href='https://ollama.com/download'>ollama.com</a>; 2) abra o Ollama; 3) no Prompt de Comando, baixe um modelo de visão: {0}; 4) clique em ↻. Sem o Ollama, as imagens ficam sem descrição (o resto da conversão funciona normalmente).").format(how))
        elif not vis:
            self.ollama_status.setText(tr('⚠ O Ollama está aberto, mas não há modelo de visão. No Prompt de Comando: {0} e depois clique em ↻.').format(how))
        else:
            self.ollama_status.setText(plural(len(vis), tr("✓ Ollama encontrado: 1 modelo de visão."),
                                              tr("✓ Ollama encontrado: {0} modelos de visão.")))

    def _fix_toggled(self, *_):
        self.settings.setValue("fix/enabled", self.fix_box.isChecked())
        for k, cb in self.fix_checks.items():
            self.settings.setValue(f"fix/{k}", cb.isChecked())
        self.fix_changed.emit()


# --------------------------------------------------------------------------- #
# Nomes dos arquivos de saída (padrão + prévia)
# --------------------------------------------------------------------------- #
class NamingWidget(QGroupBox):
    """Padrão de nome dos arquivos gerados, com prévia ao vivo."""

    def __init__(self, settings: QSettings, contexts: list, show_ext: bool = True, ext: str = ".md"):
        from .naming import CONFLICTS, EXTENSIONS, PRESETS, TOKENS

        super().__init__(tr("Nomes dos arquivos"))
        self.settings, self.contexts, self.fixed_ext, self.target_dir = settings, contexts, ext, None
        form = QFormLayout(self)
        form.setFieldGrowthPolicy(QFormLayout.AllNonFixedFieldsGrow)
        row = QHBoxLayout()
        self.template = QLineEdit(settings.value("naming/template", "{nome}"))
        self.template.setToolTip(tr("Marcadores: ") + "  ".join("{" + t + "}" for t in TOKENS))
        self.presets = QComboBox()
        self.presets.addItem(tr("Modelos…"), "")
        for tpl, lbl in PRESETS:
            self.presets.addItem(f"{lbl}  —  {tpl}", tpl)
        self.presets.currentIndexChanged.connect(self._preset)
        row.addWidget(self.template, 1)
        row.addWidget(self.presets)
        form.addRow(tr("Padrão:"), row)
        tokens = QLabel(tr("{nome} nome original · {n} número na ordem da lista · {titulo} título do documento · "
                        "{data} data de hoje · {original} nome com extensão · {pasta} pasta de origem · "
                        "{motor} motor usado"))
        tokens.setWordWrap(True)
        tokens.setProperty("hint", True)
        form.addRow(tokens)
        nums = QHBoxLayout()
        self.start = QSpinBox()
        self.start.setRange(0, 999999)
        self.start.setValue(int(settings.value("naming/start", 1)))
        self.digits = QSpinBox()
        self.digits.setRange(1, 9)
        self.digits.setValue(int(settings.value("naming/digits", 3)))
        nums.addWidget(QLabel(tr("Começar em")))
        nums.addWidget(self.start)
        nums.addWidget(QLabel(tr("Dígitos")))
        nums.addWidget(self.digits)
        nums.addStretch()
        form.addRow(tr("Numeração {n}:"), nums)
        self.ext = QComboBox()
        for e in EXTENSIONS:
            self.ext.addItem(e, e)
        self.ext.setCurrentIndex(max(0, self.ext.findData(settings.value("naming/ext", ".md"))))
        self.ext_label = QLabel(tr("Extensão:"))
        form.addRow(self.ext_label, self.ext)
        self.ext.setVisible(show_ext)
        self.ext_label.setVisible(show_ext)
        self.safe = QCheckBox(tr("Nomes seguros: sem acentos nem espaços, em minúsculas (bom para indexação e servidores)"))
        self.safe.setChecked(settings.value("naming/safe", False, type=bool))
        form.addRow(self.safe)
        self.conflict = QComboBox()
        for val, lbl in CONFLICTS:
            self.conflict.addItem(lbl, val)
        self.conflict.setCurrentIndex(max(0, self.conflict.findData(settings.value("naming/conflict", "suffix"))))
        form.addRow(tr("Se já existir:"), self.conflict)
        self.error = QLabel()
        self.error.setStyleSheet("color: #c0392b;")
        form.addRow(self.error)
        self.preview = QListWidget()
        self.preview.setMinimumHeight(110)
        self.preview.setSelectionMode(QAbstractItemView.NoSelection)
        form.addRow(tr("Prévia:"), self.preview)
        for w in (self.template,):
            w.textChanged.connect(self.refresh)
        for w in (self.start, self.digits):
            w.valueChanged.connect(self.refresh)
        for w in (self.ext, self.conflict):
            w.currentIndexChanged.connect(self.refresh)
        self.safe.toggled.connect(self.refresh)
        self.refresh()

    def _preset(self):
        tpl = self.presets.currentData()
        if tpl:
            self.template.setText(tpl)
        self.presets.blockSignals(True)
        self.presets.setCurrentIndex(0)
        self.presets.blockSignals(False)

    def options(self):
        from .naming import NamingOptions

        return NamingOptions(self.template.text().strip() or "{nome}", self.ext.currentData() if self.ext.isVisible()
                             else self.fixed_ext, self.start.value(), self.digits.value(), self.safe.isChecked(),
                             self.conflict.currentData())

    def current_ext(self) -> str:
        return self.ext.currentData() if self.ext.isVisible() else self.fixed_ext

    def set_target(self, folder: str | None, ext: str | None = None):
        self.target_dir = Path(folder) if folder else None
        if ext:
            self.fixed_ext = ext
        self.refresh()

    def refresh(self, *_):
        from .naming import plan, validate

        err = validate(self.template.text())
        self.error.setText(f"⚠ {err}" if err else "")
        self.error.setVisible(bool(err))
        self.preview.clear()
        planned = plan(self.contexts, self.options(), self.target_dir, self.current_ext())
        marks = {"skip": tr("  (já existe: será pulado)"), "overwrite": tr("  (já existe: será substituído)")}
        for ctx, p in list(zip(self.contexts, planned))[:50]:
            self.preview.addItem(f"{ctx.original or ctx.stem}  →  {p.name}{marks.get(p.action, '')}")
        if len(self.contexts) > 50:
            self.preview.addItem(tr('… e mais {0}').format(len(self.contexts) - 50))

    def save(self):
        o = self.options()
        for k, v in (("template", o.template), ("start", o.start), ("digits", o.digits), ("safe", o.safe),
                     ("conflict", o.conflict)):
            self.settings.setValue(f"naming/{k}", v)
        if self.ext.isVisible():
            self.settings.setValue("naming/ext", o.ext)


def saved_naming(settings: QSettings):
    from .naming import NamingOptions

    return NamingOptions(settings.value("naming/template", "{nome}"), settings.value("naming/ext", ".md"),
                         int(settings.value("naming/start", 1)), int(settings.value("naming/digits", 3)),
                         settings.value("naming/safe", False, type=bool), settings.value("naming/conflict", "suffix"))


class SaveAllDialog(QDialog):
    """Salvar um .md para cada documento numa pasta, com padrão de nomes."""

    def __init__(self, parent, settings: QSettings, contexts: list):
        super().__init__(parent)
        self.setWindowTitle(tr("Salvar todos como Markdown"))
        self.resize(640, 560)
        lay = QVBoxLayout(self)
        row = QHBoxLayout()
        self.folder = QLineEdit(recall_dir(settings, "save"))
        b = QPushButton(tr("Escolher…"))
        b.clicked.connect(self._pick)
        row.addWidget(QLabel(tr("Pasta de destino:")))
        row.addWidget(self.folder, 1)
        row.addWidget(b)
        lay.addLayout(row)
        self.naming = NamingWidget(settings, contexts, show_ext=True)
        self.naming.set_target(self.folder.text())
        self.folder.textChanged.connect(lambda t: self.naming.set_target(t))
        lay.addWidget(self.naming)
        note = QLabel(tr("As imagens de cada documento vão para a pasta <i>&lt;nome&gt;_assets</i>, acompanhando o "
                      "novo nome, e os links dentro do .md são corrigidos."))
        note.setWordWrap(True)
        note.setProperty("hint", True)
        lay.addWidget(note)
        bb = QDialogButtonBox(QDialogButtonBox.Save | QDialogButtonBox.Cancel)
        bb.button(QDialogButtonBox.Save).setText(tr("Salvar"))
        bb.button(QDialogButtonBox.Cancel).setText(tr("Cancelar"))
        bb.accepted.connect(self._accept)
        bb.rejected.connect(self.reject)
        lay.addWidget(bb)
        self.settings = settings

    def _pick(self):
        f = QFileDialog.getExistingDirectory(self, tr("Pasta de destino"), self.folder.text() or recall_dir(self.settings))
        if f:
            self.folder.setText(f)

    def _accept(self):
        from .naming import validate

        if err := validate(self.naming.template.text()):
            QMessageBox.warning(self, tr("Nomes"), err)
            return
        if not self.folder.text().strip():
            return
        self.naming.save()
        self.settings.setValue("out_dir", self.folder.text())
        remember_dir(self.settings, self.folder.text(), "save")
        self.accept()


# --------------------------------------------------------------------------- #
# Diálogo de exportação (Markdown -> outros formatos)
# --------------------------------------------------------------------------- #
class ExportDialog(QDialog):
    def __init__(self, parent, settings: QSettings, n_current: int, n_all: int, contexts: list | None = None):
        super().__init__(parent)
        self.setWindowTitle(tr("Exportar Markdown para outro formato"))
        self.contexts = contexts or []
        self.settings = settings
        lay = QVBoxLayout(self)
        form = QFormLayout()

        self.fmt = QComboBox()
        fill_format_combo(self.fmt, lambda f: f"{f.label}   [{' / '.join('Pandoc' if b == 'pandoc' else tr('Nativo') for b in format_backends(f))}]")
        self.fmt.setCurrentIndex(max(0, self.fmt.findData(settings.value("export/fmt", "docx"))))
        form.addRow(tr("Formato:"), self.fmt)

        self.backend = QComboBox()
        form.addRow(tr("Exportador:"), self.backend)

        self.title = QLineEdit()
        self.title.setPlaceholderText(tr("(opcional) título do documento"))
        form.addRow(tr("Título:"), self.title)

        self.template = QComboBox()
        self.template.addItem(tr("Padrão"), "")
        self.template.addItem(tr("ABNT (trabalhos acadêmicos)"), "abnt")
        self.template.setItemData(1, tr("Times New Roman 12, margens 3/2 cm, espaçamento 1,5, recuo de parágrafo, "
                                     "citações longas recuadas, seções numeradas e número de página."),
                                  Qt.ToolTipRole)
        self.template.setCurrentIndex(max(0, self.template.findData(settings.value("export/template", ""))))
        self.template_label = QLabel(tr("Modelo do Word:"))
        form.addRow(self.template_label, self.template)
        self.toc = QCheckBox(tr("Incluir sumário"))
        self.numbers = QCheckBox(tr("Numerar seções"))
        form.addRow(self.toc)
        form.addRow(self.numbers)
        self.template.currentIndexChanged.connect(
            lambda _i: (self.numbers.setChecked(True) if self.template.currentData() == "abnt" else None,
                        self._update_visibility()))

        ref_row = QHBoxLayout()
        self.ref = QLineEdit(settings.value("export/ref", ""))
        self.ref.setPlaceholderText(tr("modelo .docx/.odt/.pptx com seus estilos (opcional)"))
        b = QPushButton("…")
        b.setFixedWidth(32)
        b.clicked.connect(self._pick_ref)
        ref_row.addWidget(self.ref)
        ref_row.addWidget(b)
        self.ref_label = QLabel(tr("Modelo de estilos:"))
        form.addRow(self.ref_label, ref_row)

        self.pdf_engine = QComboBox()
        for e in available_pdf_engines():
            self.pdf_engine.addItem(e, e)
        self.pdf_label = QLabel(tr("Motor de PDF:"))
        form.addRow(self.pdf_label, self.pdf_engine)
        lay.addLayout(form)

        # opções dos pedaços para RAG
        from .chunker import STRATEGIES

        self.chunk_box = QGroupBox(tr("Pedaços para RAG / IA"))
        cf = QFormLayout(self.chunk_box)
        self.chunk_by = QComboBox()
        for val, lbl in STRATEGIES:
            self.chunk_by.addItem(lbl, val)
        self.chunk_by.setCurrentIndex(max(0, self.chunk_by.findData(settings.value("export/chunk_by", "title"))))
        self.chunk_by.setToolTip(tr("“Por página” precisa das marcas de página (opção do motor Nativo para PDF); "
                                 "sem elas, divide por título."))
        cf.addRow(tr("Dividir:"), self.chunk_by)
        self.chunk_size = QSpinBox()
        self.chunk_size.setRange(200, 20000)
        self.chunk_size.setSingleStep(100)
        self.chunk_size.setSuffix(tr(" caracteres"))
        self.chunk_size.setValue(int(settings.value("export/chunk_size", 1500)))
        self.chunk_size.setToolTip(tr("Tamanho máximo de cada pedaço. 1500 caracteres ≈ 375 tokens."))
        cf.addRow(tr("Tamanho máximo:"), self.chunk_size)
        self.chunk_overlap = QSpinBox()
        self.chunk_overlap.setRange(0, 5000)
        self.chunk_overlap.setSingleStep(50)
        self.chunk_overlap.setSuffix(tr(" caracteres"))
        self.chunk_overlap.setValue(int(settings.value("export/chunk_overlap", 150)))
        self.chunk_overlap.setToolTip(tr("Quanto do fim de um pedaço é repetido no início do seguinte, "
                                      "quando um texto longo é dividido."))
        cf.addRow(tr("Sobreposição:"), self.chunk_overlap)
        self.chunk_headings = QCheckBox(tr("Repetir o caminho de títulos em cada pedaço"))
        self.chunk_headings.setChecked(settings.value("export/chunk_headings", True, type=bool))
        cf.addRow(self.chunk_headings)
        lay.addWidget(self.chunk_box)

        scope = QGroupBox(tr("O que exportar"))
        sl = QVBoxLayout(scope)
        self.scope = QButtonGroup(self)
        for i, (txt, enabled) in enumerate([
            (tr("Documento atual"), n_current > 0),
            (tr('Todos os documentos — um arquivo para cada ({0})').format(n_all), n_all > 0),
            (tr('Todos juntos em um único arquivo ({0})').format(n_all), n_all > 1),
        ]):
            rb = QRadioButton(txt)
            rb.setEnabled(enabled)
            self.scope.addButton(rb, i)
            sl.addWidget(rb)
        first = next((b for b in self.scope.buttons() if b.isEnabled()), None)
        if first:
            first.setChecked(True)
        lay.addWidget(scope)
        self.naming = NamingWidget(settings, self.contexts, show_ext=False)
        lay.addWidget(self.naming)
        self.scope.idToggled.connect(lambda *_: self._update_visibility())

        self.note = QLabel()
        self.note.setWordWrap(True)
        self.note.setProperty("hint", True)
        lay.addWidget(self.note)

        bb = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        bb.button(QDialogButtonBox.Ok).setText(tr("Exportar…"))
        bb.accepted.connect(self.accept)
        bb.rejected.connect(self.reject)
        lay.addWidget(bb)
        self.fmt.currentIndexChanged.connect(self._fmt_changed)
        self.backend.currentIndexChanged.connect(self._update_visibility)
        self._fmt_changed()

    def _pick_ref(self):
        f, _ = QFileDialog.getOpenFileName(self, tr("Modelo de estilos"), recall_dir(self.settings, "ref"),
                                           tr("Documentos (*.docx *.odt *.pptx)"))
        if f:
            remember_dir(self.settings, f, "ref")
        if f:
            self.ref.setText(f)

    def _fmt_changed(self):
        fid = self.fmt.currentData()
        self.backend.blockSignals(True)
        self.backend.clear()
        for b in format_backends(FORMATS_BY_ID[fid]):
            self.backend.addItem(tr("Pandoc") if b == "pandoc" else tr("Nativo (sem Pandoc)"), b)
        self.backend.blockSignals(False)
        self._update_visibility()

    def _update_visibility(self):
        fid = self.fmt.currentData()
        be = self.backend.currentData()
        pandoc = be == "pandoc"
        self.ref.setEnabled(fid in ("docx", "odt", "pptx") and (pandoc or fid == "docx"))
        self.ref_label.setEnabled(self.ref.isEnabled())
        show_pdf = fid == "pdf" and pandoc
        self.pdf_engine.setVisible(show_pdf)
        self.pdf_label.setVisible(show_pdf)
        is_docx = fid == "docx"
        self.template.setVisible(is_docx)
        self.template_label.setVisible(is_docx)
        abnt = is_docx and self.template.currentData() == "abnt"
        self.numbers.setEnabled(pandoc or abnt)
        is_chunks = fid.startswith("chunks_")
        is_tables = fid in ("xlsx", "csv", "tables_json")
        if hasattr(self, "naming"):
            self.naming.setVisible(self.scope.checkedId() == 1)
            self.naming.set_target(None, FORMATS_BY_ID[fid].ext)
        self.chunk_box.setVisible(is_chunks)
        self.title.setEnabled(not is_chunks and not is_tables)
        self.toc.setEnabled(not is_chunks and not is_tables)
        if is_chunks or is_tables:
            self.numbers.setEnabled(False)
        notes = {
            ("chunks_jsonl", "native"): tr("Um pedaço por linha (JSON Lines), com títulos, página e origem — "
                                        "pronto para bancos vetoriais (LangChain, LlamaIndex, Chroma…)."),
            ("chunks_json", "native"): tr("Um único JSON com os metadados do documento e a lista de pedaços."),
            ("pdf", "native"): tr("PDF gerado pelo motor de texto do Qt — não precisa de LaTeX."),
            ("pptx", "pandoc"): tr("Cada título de nível 1/2 vira um slide."),
            ("xlsx", "native"): tr("Só as tabelas do documento: uma aba por tabela e uma aba “Índice” com o título e a "
                                "página de cada uma. Números viram números (dá para somar); células mescladas continuam "
                                "mescladas."),
            ("csv", "native"): tr("Só as tabelas do documento, separadas por “;” (abre direto no Excel). Com várias "
                               "tabelas, elas vêm uma depois da outra, cada uma com o seu título."),
            ("tables_json", "native"): tr("Só as tabelas do documento em JSON (cabeçalho, linhas, página e células "
                                       "mescladas): bom para alimentar IA ou programa, que leem JSON melhor que "
                                       "tabela em Markdown."),
        }
        self.note.setText(notes.get((fid, be), ""))

    def values(self) -> tuple[str, str, dict, int]:
        fid = self.fmt.currentData()
        self.settings.setValue("export/fmt", fid)
        self.settings.setValue("export/ref", self.ref.text())
        opts = {"title": self.title.text().strip(), "toc": self.toc.isChecked(),
                "number_sections": self.numbers.isChecked() and self.numbers.isEnabled(),
                "pdf_engine": self.pdf_engine.currentData() or ""}
        if self.ref.isEnabled() and self.ref.text().strip():
            opts["reference_doc"] = self.ref.text().strip()
        if fid == "docx" and self.template.currentData():
            opts["template"] = self.template.currentData()
        self.settings.setValue("export/template", self.template.currentData() or "")
        if self.scope.checkedId() == 1:
            self.naming.save()
        if fid.startswith("chunks_"):
            opts.update(chunk_by=self.chunk_by.currentData(), chunk_size=self.chunk_size.value(),
                        chunk_overlap=self.chunk_overlap.value(), chunk_headings=self.chunk_headings.isChecked())
            for k in ("chunk_by", "chunk_size", "chunk_overlap", "chunk_headings"):
                self.settings.setValue(f"export/{k}", opts[k])
        return fid, self.backend.currentData(), opts, self.scope.checkedId()


# --------------------------------------------------------------------------- #
# Diálogo "Motores"
# --------------------------------------------------------------------------- #
class EnginesDialog(QDialog):
    """Lista os motores e deixa escolher qual usar (botão “Usar”)."""

    def __init__(self, parent):
        super().__init__(parent)
        from . import ocr
        from .models import models_dir, status

        self.setWindowTitle(tr("Motores de conversão"))
        self.resize(900, 560)
        self.main = parent
        lay = QVBoxLayout(self)
        how = QLabel(tr("<b>Escolha o motor:</b> clique em <b>Usar</b> na linha desejada. <b>Automático</b> escolhe "
                     "sozinho o melhor para cada tipo de arquivo (recomendado). A escolha também fica no painel "
                     "Configurações › Motor de conversão."))
        how.setWordWrap(True)
        lay.addWidget(how)
        rows = [(AUTO, tr("Automático (recomendado)"), tr("Escolhe o melhor motor instalado para cada arquivo."), True, "")]
        for eng in ENGINES.values():
            ok, why = eng.available()
            desc = eng.description.split(". ")[0].rstrip(".") + "."
            rows.append((eng.id, eng.name, desc, ok, "" if ok else why))
        t = QTableWidget(len(rows), 4)
        t.setHorizontalHeaderLabels(["", tr("Motor"), tr("O que faz"), tr("Licença / situação")])
        t.verticalHeader().setVisible(False)
        self.use_btns: dict[str, QPushButton] = {}
        for r, (eid, name, desc, ok, why) in enumerate(rows):
            if ok:
                b = QPushButton(tr("Usar"))
                b.clicked.connect(lambda _c=False, e=eid: self._use(e))
                t.setCellWidget(r, 0, b)
                self.use_btns[eid] = b
            name_it = QTableWidgetItem(name)
            f = name_it.font()
            f.setBold(True)
            name_it.setFont(f)
            t.setItem(r, 1, name_it)
            d = QTableWidgetItem(desc)
            if eid != AUTO and ok:
                d.setToolTip(tr("Formatos de entrada: ") + " ".join(sorted(ENGINES[eid].extensions())))
            t.setItem(r, 2, d)
            lic = "" if eid == AUTO else (ENGINES[eid].license or "—")
            t.setItem(r, 3, QTableWidgetItem(lic if ok else f"{lic} — {why}"))
        t.resizeColumnsToContents()
        hh = t.horizontalHeader()
        hh.setSectionResizeMode(2, QHeaderView.Stretch)          # descrição ocupa o espaço que sobra
        hh.setSectionResizeMode(3, QHeaderView.Interactive)
        t.setColumnWidth(3, 230)
        t.setWordWrap(True)
        t.resizeRowsToContents()
        t.setEditTriggers(QAbstractItemView.NoEditTriggers)
        t.setSelectionMode(QAbstractItemView.NoSelection)
        lay.addWidget(t)
        self._refresh_use()
        pdfs = available_pdf_engines()
        lines = [f"<b>OCR</b>: {html.escape(ocr.describe_status())}",
                 tr("<b>Exportação</b>: {0} formatos. Pandoc: {1}.").format(len(available_formats()), pandoc_version() or tr("não incluído"))
                 + (tr(' Motores de PDF: {0}.').format(', '.join(pdfs)) if pdfs else "")]
        ai = [w for w in ("docling", "marker") if ENGINES[w].available()[0]]
        if ai:
            st = status()
            lines.append(tr('<b>Modelos de IA</b> (pasta: {0}): ').format(html.escape(str(models_dir())))
                         + "; ".join(f"{w.capitalize()} — {html.escape(st[w])}" for w in ai) + ".")
        extra = QLabel("<br>".join(lines))
        extra.setWordWrap(True)
        extra.setTextInteractionFlags(Qt.TextSelectableByMouse)
        lay.addWidget(extra)
        self.msg = QLabel()
        self.msg.setWordWrap(True)
        lay.addWidget(self.msg)
        bb = QDialogButtonBox(QDialogButtonBox.Close)
        bb.button(QDialogButtonBox.Close).setText(tr("Fechar"))
        bb.rejected.connect(self.reject)
        lay.addWidget(bb)

    def _current_engine(self) -> str:
        panel = getattr(self.main, "panel", None)
        return panel.engine_id() if panel is not None else AUTO

    def _refresh_use(self) -> None:
        cur = self._current_engine()
        for eid, b in self.use_btns.items():
            b.setText(tr("✓ Em uso") if eid == cur else tr("Usar"))
            f = b.font()
            f.setBold(eid == cur)                 # destacado em negrito (desativado ficaria cinza e ilegível)
            b.setFont(f)

    def _use(self, eid: str) -> None:
        panel = getattr(self.main, "panel", None)
        if panel is None or eid == self._current_engine():
            return
        panel.engine.setCurrentIndex(max(0, panel.engine.findData(eid)))
        self._refresh_use()
        name = tr("Automático") if eid == AUTO else ENGINES[eid].name
        self.msg.setText(tr('Motor escolhido: <b>{0}</b>. Vale para as próximas conversões; use “Reconverter” para aplicar aos arquivos já convertidos.').format(html.escape(name)))

# --------------------------------------------------------------------------- #
# Diálogo "Assistentes de IA" (servidor MCP local)
# --------------------------------------------------------------------------- #
class McpDialog(QDialog):
    def __init__(self, parent):
        super().__init__(parent)
        from . import mcp_server as ms

        self.ms = ms
        self.setWindowTitle(tr("Assistentes de IA (MCP)"))
        self.resize(720, 560)
        lay = QVBoxLayout(self)
        intro = QLabel(
            tr("Deixe assistentes de IA como <b>Claude Desktop</b>, <b>Cursor</b> e <b>VS Code</b> converterem "
            "documentos usando o Markinho instalado. <b>Tudo roda no seu computador</b>: o assistente pede a "
            "conversão e o Markinho devolve o Markdown. Em documentos longos, o assistente vê primeiro o sumário e "
            "lê só as partes que precisa — gasta bem menos tokens.<br><br>"
            "Por segurança, o assistente <b>só lê arquivos dentro das pastas abaixo</b>."))
        intro.setWordWrap(True)
        lay.addWidget(intro)

        box = QGroupBox(tr("Pastas autorizadas"))
        bl = QVBoxLayout(box)
        self.folders = QListWidget()
        raw, sealed = ms.read_config_file()                    # o que o usuário gravou (sem as variáveis)
        cfg = raw if sealed else {"anonymize": raw.get("anonymize") is True}
        for f in cfg.get("folders", []) if isinstance(cfg.get("folders"), list) else []:
            self.folders.addItem(str(f))
        self.tamper = QLabel()
        self.tamper.setWordWrap(True)
        self.tamper.setVisible(not sealed)
        if not sealed:                                         # nada mexido por fora vale sem o usuário conferir
            listed = raw.get("folders") if isinstance(raw.get("folders"), list) else []
            self.tamper.setText(tr("<b>⚠ A configuração não tem o selo do Markinho</b> (versão antiga do programa "
                                   "ou arquivo alterado fora dele, talvez por uma IA). Por segurança, o assistente "
                                   "está sem nenhuma pasta. Adicione só as pastas que você mesmo escolheu e clique "
                                   "em Salvar.") + ("<br>" + tr("O arquivo pedia: {0}").format(
                html.escape(", ".join(map(str, listed)))) if listed else ""))
        bl.addWidget(self.tamper)
        bl.addWidget(self.folders)
        row = QHBoxLayout()
        b_add = QPushButton(tr("Adicionar pasta…"))
        b_add.clicked.connect(self._add)
        b_rem = QPushButton(tr("Remover"))
        b_rem.clicked.connect(lambda: [self.folders.takeItem(self.folders.row(i)) for i in self.folders.selectedItems()])
        row.addWidget(b_add)
        row.addWidget(b_rem)
        row.addStretch()
        bl.addLayout(row)
        self.allow_write = QCheckBox(tr("Permitir que o assistente salve arquivos nessas pastas (.md, DOCX, PDF…)"))
        self.allow_write.setToolTip(tr("Sem isso, o assistente só lê e converte. Arquivos existentes nunca são "
                                    "substituídos sem um pedido explícito."))
        self.allow_write.setChecked(bool(cfg.get("allow_write")))
        bl.addWidget(self.allow_write)
        self.anonymize = QCheckBox(tr("Sempre anonimizar o que o assistente lê (CPF, nomes, e-mails, telefones…)"))
        self.anonymize.setToolTip(tr("O Markinho troca os dados pessoais por [PESSOA 1], [CPF 1]… antes de entregar o "
                                     "texto. O assistente não consegue desligar isso. Bom para assistentes online, "
                                     "que enviam o que leem para a empresa deles. Confira o resultado: nenhuma "
                                     "anonimização automática é perfeita."))
        self.anonymize.setChecked(bool(cfg.get("anonymize")))
        bl.addWidget(self.anonymize)
        lay.addWidget(box)

        cbox = QGroupBox(tr("Conectar a um assistente"))
        cl = QVBoxLayout(cbox)
        from . import mcp_clients

        self.mc = mcp_clients
        row = QHBoxLayout()
        self.client = QComboBox()
        self.client.currentIndexChanged.connect(self._client_changed)
        row.addWidget(self.client, 1)
        self.b_connect = QPushButton(tr("Ligar"))
        self.b_connect.clicked.connect(lambda: self._connect(True))
        self.b_disconnect = QPushButton(tr("Desligar"))
        self.b_disconnect.clicked.connect(lambda: self._connect(False))
        b_copy = QPushButton(tr("Copiar configuração"))
        b_copy.setToolTip(tr("Para colar à mão, se preferir (ou num assistente que não está na lista)."))
        b_copy.clicked.connect(self._copy_client)
        for b in (self.b_connect, self.b_disconnect, b_copy):
            row.addWidget(b)
        cl.addLayout(row)
        self.client_info = QLabel()
        self.client_info.setWordWrap(True)
        self.client_info.setTextInteractionFlags(Qt.TextSelectableByMouse)
        self.client_info.setProperty("hint", True)
        cl.addWidget(self.client_info)
        row2 = QHBoxLayout()
        b_cc = QPushButton(tr("Copiar comando do Claude Code"))
        b_cc.setToolTip(tr("Cole o comando no terminal: o próprio Claude Code grava a configuração."))
        b_cc.clicked.connect(self._copy_claude_code)
        b_skill = QPushButton(tr("Instalar skill no Claude Code (usar o Markinho pelo terminal)"))
        b_skill.setToolTip(tr("Ensina o Claude Code (e outros assistentes que leem skills) a chamar o Markinho "
                              "sozinho: converter, extrair tabelas, gerar pedaços para IA, anonimizar. Não precisa "
                              "configurar servidor."))
        b_skill.clicked.connect(self._install_skill)
        row2.addWidget(b_cc)
        row2.addWidget(b_skill)
        cl.addLayout(row2)
        b_agents = QPushButton(tr("Instruções para outros assistentes (AGENTS.md)"))
        b_agents.setToolTip(tr("Texto que ensina qualquer assistente de terminal (Codex, Gemini CLI, Copilot, Aider…) "
                               "a usar o Markinho e a ler documentos longos por partes, gastando menos tokens."))
        menu = QMenu(b_agents)
        menu.addAction(tr("Gravar no Codex e no Gemini CLI deste computador"), self._agents_global)
        menu.addAction(tr("Salvar AGENTS.md numa pasta de projeto…"), self._agents_folder)
        menu.addAction(tr("Copiar o texto"), self._agents_copy)
        b_agents.setMenu(menu)
        cl.addWidget(b_agents)
        b_manual = QPushButton(tr("Copiar manual para a IA (ela explica como ligar)"))
        b_manual.setToolTip(tr("Texto que explica à IA como o Markinho funciona e como se conectar a ele. Cole na "
                               "conversa: ela diz exatamente o que fazer no seu assistente, e quem faz a mudança é "
                               "sempre você. Serve para qualquer assistente, mesmo os que não estão na lista ou mudaram "
                               "de versão."))
        b_manual.clicked.connect(self._copy_manual)
        cl.addWidget(b_manual)
        self._fill_clients()
        lay.addWidget(cbox)

        self.msg = QLabel()
        self.msg.setWordWrap(True)
        lay.addWidget(self.msg)
        bb = QDialogButtonBox(QDialogButtonBox.Save | QDialogButtonBox.Close)
        bb.button(QDialogButtonBox.Save).setText(tr("Salvar"))
        bb.button(QDialogButtonBox.Close).setText(tr("Fechar"))
        bb.accepted.connect(self._save_and_close)
        bb.rejected.connect(self.reject)
        lay.addWidget(bb)
        try:
            import mcp  # noqa: F401
        except ImportError:
            self.msg.setText(tr("⚠ O pacote do MCP não está instalado (pip install mcp). A configuração é salva, "
                             "mas o servidor não vai iniciar."))

    def _install_skill(self) -> None:
        from .agent_skill import install

        try:
            path = install()
        except OSError as exc:
            self.msg.setText(tr("Não foi possível salvar:\n{0}").format(os_reason(exc)))
            return
        self.msg.setText(tr("✔ Skill instalada em {0}. <b>Abra o Claude Code de novo</b> e peça, por exemplo: "
                            "“converta o relatorio.pdf com o Markinho e extraia as tabelas”.").format(html.escape(str(path))))

    def _add(self):
        f = QFileDialog.getExistingDirectory(self, tr("Pasta que o assistente pode usar"),
                                             recall_dir(QSettings("Markinho", "Markinho")))
        if f:
            remember_dir(QSettings("Markinho", "Markinho"), f)
        if f and not self.folders.findItems(f, Qt.MatchExactly):
            if Path(f).resolve() == Path.home().resolve() or len(Path(f).resolve().parts) <= 1:
                if QMessageBox.question(self, tr("Pasta ampla"), tr("Autorizar a pasta inteira do usuário (ou a raiz) dá "
                                        "ao assistente acesso a todos os seus arquivos. Continuar?")) != QMessageBox.Yes:
                    return
            self.folders.addItem(f)

    def _save(self) -> list[str]:
        folders = [self.folders.item(i).text() for i in range(self.folders.count())]
        self.ms.save_config(folders, self.allow_write.isChecked(), self.anonymize.isChecked())
        self.tamper.setVisible(False)
        return folders

    def _save_and_close(self):
        self._save()
        self.accept()

    def _fill_clients(self) -> None:
        """Assistentes encontrados neste computador primeiro."""
        current = self.client.currentData()
        self.client.blockSignals(True)
        self.client.clear()
        for c in sorted(self.mc.CLIENTS.values(), key=lambda c: not c.found()):
            if self.mc.is_installed(c.id):
                label = tr("{0} — ligado").format(c.name)
            elif c.found():
                label = tr("{0} — encontrado neste computador").format(c.name)
            else:
                label = tr("{0} — não encontrado").format(c.name)
            self.client.addItem(label, c.id)
        self.client.setCurrentIndex(max(0, self.client.findData(current)))
        self.client.blockSignals(False)
        self._client_changed()

    def _client_changed(self, *_) -> None:
        cid = self.client.currentData()
        if not cid:
            return
        c = self.mc.CLIENTS[cid]
        on = self.mc.is_installed(cid)
        self.b_disconnect.setEnabled(on)
        self.b_connect.setText(tr("Atualizar") if on else tr("Ligar"))
        self.client_info.setText(tr("Arquivo de configuração: <code>{0}</code>").format(html.escape(str(c.path()))))

    def _connect(self, on: bool) -> None:
        cid = self.client.currentData()
        name = self.mc.CLIENTS[cid].name
        if on and not self._save():
            QMessageBox.warning(self, tr("Assistentes de IA"), tr("Adicione ao menos uma pasta autorizada antes."))
            return
        try:
            path = self.mc.install(cid) if on else self.mc.uninstall(cid)
        except Exception as exc:  # noqa: BLE001
            QMessageBox.critical(self, name, str(exc) + "\n\n" + tr(
                "Outro jeito: clique em “Copiar manual para a IA” e cole na conversa com o assistente (ele explica os "
                "passos para a versão dele), ou use “Copiar configuração” e cole no arquivo dele."))
            return
        self._fill_clients()
        if on:
            self.msg.setText(tr("✔ Markinho ligado no <b>{0}</b> ({1}). <b>Feche e abra o {0}</b> para ativar. Peça, "
                                "por exemplo: “Liste os documentos que o Markinho pode ler”.").format(
                html.escape(name), html.escape(str(path))) + "<br>" + tr(
                "Se depois de reaberto ele não enxergar o Markinho, clique em “Copiar manual para a IA” e cole na "
                "conversa: ele explica os passos para a versão dele."))
        else:
            self.msg.setText(tr("Markinho desligado do {0}. Os outros servidores dele ficaram como estavam.").format(
                html.escape(name)))

    def _copy_client(self) -> None:
        self._save()
        QGuiApplication.clipboard().setText(self.mc.snippet(self.client.currentData()))
        self.msg.setText(tr("✔ Configuração copiada para a área de transferência."))

    def _agents_global(self) -> None:
        from .agent_skill import install_agents_global

        try:
            done = install_agents_global()
        except OSError as exc:
            self.msg.setText(tr("Não foi possível salvar:\n{0}").format(os_reason(exc)))
            return
        if not done:
            self.msg.setText(tr("Nenhum Codex ou Gemini CLI encontrado neste computador. Use “Salvar AGENTS.md numa "
                                "pasta de projeto…” ou “Copiar o texto”."))
            return
        self.msg.setText(tr("✔ Instruções gravadas em: {0}. Abra o assistente de novo.").format(
            html.escape(", ".join(map(str, done)))))

    def _agents_folder(self) -> None:
        from .agent_skill import install_agents

        f = QFileDialog.getExistingDirectory(self, tr("Pasta do projeto (onde o assistente trabalha)"),
                                             recall_dir(QSettings("Markinho", "Markinho")))
        if not f:
            return
        try:
            path = install_agents(Path(f) / "AGENTS.md")
        except OSError as exc:
            self.msg.setText(tr("Não foi possível salvar:\n{0}").format(os_reason(exc)))
            return
        self.msg.setText(tr("✔ Instruções gravadas em {0} (o resto do arquivo, se havia, ficou como estava).").format(
            html.escape(str(path))))

    def _agents_copy(self) -> None:
        from .agent_skill import agents_text

        QGuiApplication.clipboard().setText(agents_text())
        self.msg.setText(tr("✔ Texto copiado. Cole no arquivo de instruções do assistente (AGENTS.md, GEMINI.md, "
                            ".github/copilot-instructions.md…)."))

    def _copy_manual(self) -> None:
        from .ai_manual import manual_text

        self._save()
        QGuiApplication.clipboard().setText(manual_text())
        self.msg.setText(tr("✔ Manual copiado. Cole na conversa com a IA e pergunte: “Como ligo o Markinho aqui?”. "
                            "Ela explica os passos; quem faz a mudança é você."))

    def _copy_claude_code(self) -> None:
        self._save()
        QGuiApplication.clipboard().setText(self.mc.claude_code_command())
        self.msg.setText(tr("✔ Comando copiado. Cole no terminal e abra o Claude Code de novo."))


# --------------------------------------------------------------------------- #
# Sobre: créditos e licenças
# --------------------------------------------------------------------------- #
class AboutDialog(QDialog):
    def __init__(self, parent, tab: int = 0):
        from .credits import DISCLAIMER, INSPIRED_BY, included_here, license_files
        from .edition import label as edition_label

        super().__init__(parent)
        self.setWindowTitle(tr("Sobre o Markinho"))
        self.resize(820, 640)
        lay = QVBoxLayout(self)
        tabs = QTabWidget()
        lay.addWidget(tabs)

        # --- Sobre ---
        about = QTextBrowser()
        about.setOpenExternalLinks(True)
        ip = icon_path()
        logo = f'<img src="{ip.as_uri()}" width="96" height="96">' if ip else ""
        engines = ", ".join(e.name for e in ENGINES.values() if e.available()[0])
        about.setHtml(
            tr('<table><tr><td>{0}</td><td style="padding-left:16px"><h1 style="margin:0">Markinho</h1><h3 style="margin:2px 0 8px 0;color:gray">Conversor Markdown</h3>Versão {1} ({2})</td></tr></table><p>Converte documentos <b>para Markdown</b> (PDF, Word, Excel, PowerPoint, OpenDocument, HTML, EPUB, imagens com OCR, Office antigo…) e Markdown <b>para outros formatos</b>. <b>Tudo roda no seu computador</b>: não precisa acessar nada fora dele (funciona sem internet).</p><p><b>Motores disponíveis:</b> {3}<br><b>Formatos de exportação:</b> {4}</p><p><a href="https://github.com/dontstopbelieve/markinho">github.com/dontstopbelieve/markinho</a></p><p><b>Software livre e gratuito</b>, sob a licença GNU AGPL-3.0, fornecido “como está”, sem garantia de qualquer tipo. Projeto pessoal, sem garantia de atualizações ou suporte. Copyright © 2026 dontstopbelieve.</p><p>Feito com a ajuda de muitos projetos de código aberto — veja a aba <b>Créditos</b>. Obrigado a todos os desenvolvedores e desenvolvedoras!</p><p style="color:gray;font-size:small">{5}</p>').format(logo, __version__, html.escape(edition_label()), html.escape(engines), len(available_formats()), html.escape(DISCLAIMER)))
        tabs.addTab(about, tr("Sobre"))

        # --- Créditos ---
        cred = QTextBrowser()
        cred.setOpenExternalLinks(True)
        rows = []
        for c, here in included_here():
            mark = "✔" if here else "—"
            rows.append(f'<tr><td>{mark}</td><td><a href="{c.url}">{html.escape(c.name)}</a></td>'
                        f"<td>{html.escape(c.author)}</td><td>{html.escape(c.license)}</td>"
                        f"<td>{html.escape(c.role)}</td></tr>")
        insp = "".join(f'<tr><td><a href="{c.url}">{html.escape(c.name)}</a></td><td>{html.escape(c.author)}</td>'
                       f"<td>{html.escape(c.role)}</td></tr>" for c in INSPIRED_BY)
        cred.setHtml(
            tr("<h3>Agradecimentos</h3><p>O Markinho usa o trabalho destas pessoas e projetos.</p>"
            "<h4>Componentes incluídos</h4>"
            "<p style='color:gray'>✔ = presente nesta instalação. Usados conforme suas licenças (textos na aba "
            "<b>Licenças</b>).</p>"
            "<table cellspacing='0' cellpadding='4' border='1' style='border-collapse:collapse'>"
            "<tr><th></th><th>Projeto</th><th>Autores</th><th>Licença</th><th>Para quê</th></tr>")
            + "".join(rows) + tr("</table>"
            "<h4>Projetos que inspiraram ideias</h4>"
            "<p style='color:gray'>Ideias e funcionalidades que estudamos; o código do Markinho foi escrito do zero, "
            "sem copiar código destes projetos.</p>"
            "<table cellspacing='0' cellpadding='4' border='1' style='border-collapse:collapse'>"
            "<tr><th>Projeto</th><th>Autores</th><th>Ideia</th></tr>") + insp + "</table>"
            f'<p style="color:gray;font-size:small">{html.escape(DISCLAIMER)}</p>')
        tabs.addTab(cred, tr("Créditos"))

        # --- Licenças (textos completos) ---
        lic = QWidget()
        ll = QHBoxLayout(lic)
        self._files = license_files()
        self._list = QListWidget()
        for comp, rel, _text in self._files:
            self._list.addItem(f"{comp} — {Path(rel).name}")
        self._text = QPlainTextEdit()
        self._text.setReadOnly(True)
        self._list.currentRowChanged.connect(
            lambda i: self._text.setPlainText(self._files[i][2] if 0 <= i < len(self._files) else ""))
        split = QSplitter()
        split.addWidget(self._list)
        split.addWidget(self._text)
        split.setSizes([260, 540])
        ll.addWidget(split)
        if self._files:
            self._list.setCurrentRow(0)
        tabs.addTab(lic, tr('Licenças ({0})').format(len(self._files)))
        tabs.setCurrentIndex(tab)

        bb = QDialogButtonBox(QDialogButtonBox.Close)
        bb.button(QDialogButtonBox.Close).setText(tr("Fechar"))
        b_sup = bb.addButton(tr("Gostou? Apoie o Markinho"), QDialogButtonBox.ActionRole)
        b_sup.clicked.connect(lambda: __import__("markinho.gui_tools", fromlist=["SupportDialog"])
                              .SupportDialog(self).exec())
        bb.rejected.connect(self.reject)
        lay.addWidget(bb)


# --------------------------------------------------------------------------- #
# Janela principal
# --------------------------------------------------------------------------- #
class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle(tr('Markinho {0} — Conversor Markdown').format(__version__))
        self.resize(1320, 800)
        self.settings = QSettings("Markinho", "Markinho")
        self.pool = QThreadPool.globalInstance()
        self.heavy_pool = QThreadPool(self)
        self.heavy_pool.setMaxThreadCount(1)   # modelos de IA: um arquivo por vez
        import os as _os

        self.pool = QThreadPool(self)          # conversões leves: limite definido pelo usuário
        self.pool.setMaxThreadCount(int(self.settings.value("queue/threads", min(4, _os.cpu_count() or 2))))
        self.entries: dict[str, Entry] = {}
        from . import diagnostics      # o relatório de erro resume os documentos abertos (sem o conteúdo)

        diagnostics.set_documents(lambda: [(k, x.result, x.error) for k, x in list(self.entries.items())])
        self._image_mode: dict[str, str] = {}   # “Ler esta imagem como…” escolhido por arquivo
        self.gen: dict[str, int] = {}
        self._tasks: dict[str, _ConvertTask] = {}
        self._passwords: dict[str, str] = {}       # senha de PDF dada nesta sessão (só na memória, some ao fechar)
        self._loading = False
        self._build_ui()
        self._update_buttons()

    DEFAULT_MODE = "simple"          # modo da primeira abertura (os testes antigos usam o Completo)
    _no_popup = False                # testes: sem o popup modal de decisões (o conftest liga)
    DEFAULT_AUTO_CONVERT = True        # “Converter ao adicionar” na primeira vez

    # ---------------- construção da interface ----------------
    def _build_ui(self) -> None:
        st = self.style()
        tb = QToolBar("Principal")
        tb.setMovable(False)
        tb.setToolButtonStyle(Qt.ToolButtonTextBesideIcon)
        self.addToolBar(tb)

        def action(text, icon, slot, shortcut=None, tip=""):
            a = QAction(st.standardIcon(icon), text, self)
            a.triggered.connect(slot)
            if shortcut:
                a.setShortcut(shortcut)
            if tip:
                a.setToolTip(tip)
            tb.addAction(a)
            return a

        self.act_add = action(tr("Adicionar"), QStyle.SP_FileIcon, self.add_files_dialog, QKeySequence.Open,
                              tip=tr("Adicionar arquivos à fila (Ctrl+O) — também dá para arrastá-los para a janela. "
                                  "A setinha ao lado tem: adicionar uma pasta inteira e criar um novo documento."))
        self.act_folder = QAction(st.standardIcon(QStyle.SP_DirIcon), tr("Adicionar pasta…"), self)
        self.act_folder.triggered.connect(self.add_folder_dialog)
        self.act_new = QAction(draw_icon("write"), tr("Novo documento (em branco)"), self)
        self.act_new.setShortcut(QKeySequence.New)
        self.act_new.setToolTip(tr("Escrever ou colar Markdown para exportar a outro formato"))
        self.act_new.triggered.connect(self.new_document)
        self.addAction(self.act_new)
        from PySide6.QtWidgets import QMenu as _QMenu, QToolButton as _QToolButton

        add_menu = _QMenu(self)
        from . import icons as _icons

        add_menu.addAction(_icons.icon("file-plus"), tr("Adicionar arquivos…"), self.add_files_dialog)
        add_menu.addAction(self.act_folder)
        add_menu.addAction(self.act_new)
        add_btn_tb = tb.widgetForAction(self.act_add)
        if isinstance(add_btn_tb, _QToolButton):
            add_btn_tb.setMenu(add_menu)
            add_btn_tb.setPopupMode(_QToolButton.MenuButtonPopup)
        self.act_paste = action(tr("Colar"), QStyle.SP_DialogOpenButton, self.paste_as_markdown, tr("Ctrl+Shift+V"),
                                tip=tr("Colar e converter (Ctrl+Shift+V): texto de uma página da web, do Word ou de um "
                                    "e-mail vira Markdown; uma imagem copiada passa pelo OCR"))
        tb.addSeparator()
        self.act_convert = action(tr("Converter"), QStyle.SP_MediaPlay, lambda: self.convert_queue(False), "F5",
                                  tip=tr("Converter os arquivos da fila (F5). Com um arquivo já convertido (✔) "
                                      "selecionado, converte de novo — útil depois de mudar o modo ou as opções."))
        conv_sel = QAction(tr("Converter selecionados"), self)
        conv_sel.setShortcut("Shift+F5")
        conv_sel.triggered.connect(lambda: self.convert_queue(True))
        self.addAction(conv_sel)
        self.act_cancel = action(tr("Parar"), QStyle.SP_MediaStop, self.cancel_conversions, "Esc",
                                 tip=tr("Parar as conversões (Esc): as que estão em andamento param na próxima página "
                                     "e voltam para a fila"))
        self._pages: dict[str, str] = {}          # páginas pedidas para cada PDF (só desta conversão; não vão para as configurações)
        self._pages_fields: list[QLineEdit] = []
        self._pages_complete = self.new_pages_field()
        self.act_auto = QCheckBox(tr("Converter ao adicionar"))
        # ligado por padrão: o arquivo converte assim que entra (como no modo Simples); dá para desligar
        self.act_auto.setChecked(self.settings.value("queue/auto", self.DEFAULT_AUTO_CONVERT, type=bool))
        self.act_auto.setToolTip(tr("Ligado: converte assim que o arquivo entra. Desligado: acumula na fila e "
                                 "converte quando você clicar em “Converter” (F5)."))
        self.act_auto.toggled.connect(lambda v: self.settings.setValue("queue/auto", v))
        tb.addSeparator()

        def menu_action(text, icon, slot, shortcut=None, tip=""):
            a = QAction(st.standardIcon(icon), text, self)    # fica nos menus (a barra já está cheia)
            a.triggered.connect(slot)
            if shortcut:
                a.setShortcut(shortcut)
            if tip:
                a.setToolTip(tip)
            self.addAction(a)
            return a

        self.act_remove = menu_action(tr("Remover da lista"), QStyle.SP_TrashIcon, self.remove_selected,
                                      QKeySequence.Delete)
        self.act_clear = menu_action(tr("Limpar a lista"), QStyle.SP_DialogResetButton, self.clear_all)
        self.act_copy = action(tr("Copiar"), QStyle.SP_DialogApplyButton, self.copy_current, tr("Ctrl+Shift+C"),
                               tip=tr("Copiar o Markdown do documento aberto (Ctrl+Shift+C); com um trecho "
                                      "selecionado, copia só o trecho"))
        self.act_copy.setIcon(draw_icon("copy"))
        self.act_ai = action(tr("Para IA"), QStyle.SP_MessageBoxQuestion, self.copy_for_ai, tr("Ctrl+Alt+C"),
                             tip=tr("Copiar para IA: texto enxuto, contagem de tokens e divisão em partes para "
                                 "ChatGPT, Claude, Gemini… Com um trecho selecionado, só o trecho."))
        self.act_ai.setIcon(draw_icon("ai"))
        self.act_save = action(tr("Salvar .md"), QStyle.SP_DialogSaveButton, self.save_current, QKeySequence.Save,
                               tip=tr("Salvar o documento aberto como .md (Ctrl+S)"))
        self.act_save_all = action(tr("Salvar todos"), QStyle.SP_DriveHDIcon, self.save_all, tr("Ctrl+Shift+S"),
                                   tip=tr("Salvar um .md para cada documento numa pasta"))
        self.act_merge = menu_action(tr("Juntar todos em um .md…"), QStyle.SP_FileDialogDetailedView,
                                     self.save_merged, tip=tr("Juntar todos em um único .md"))
        tb.addSeparator()
        self.act_export = action(tr("Exportar…"), QStyle.SP_ArrowRight, self.export_dialog, tr("Ctrl+E"),
                                 tip=tr("Converter o Markdown para Word, PDF, HTML, ODT, EPUB, LaTeX… (Ctrl+E)"))
        self.act_export.setIcon(draw_icon("export"))
        self.act_convert.setIcon(draw_icon("convert"))
        from . import icons as _ic

        for a, name in ((self.act_add, "file-plus"), (self.act_folder, "folder-plus"), (self.act_new, "file-pen-line"),
                        (self.act_paste, "clipboard-paste"), (self.act_cancel, "square"), (self.act_copy, "copy"),
                        (self.act_ai, "bot"), (self.act_save_all, "save-all"), (self.act_export, "file-output"),
                        (self.act_remove, "trash-2"), (self.act_clear, "list-x"), (self.act_merge, "files")):
            a.setIcon(_ic.icon(name))
        self._icon_names = {self.act_convert: "play", self.act_save: "save"}
        self._toolbar = tb
        # botões principais em destaque (azul; amarelo no alto contraste): “Converter” e, depois, “Salvar”
        for a in (self.act_convert, self.act_save):
            w_ = tb.widgetForAction(a)
            if w_ is not None:
                w_.setObjectName("primaryButton")
        self._style_primary(appearance.Look.load(self.settings).theme)
        self._secondary = [self.act_paste, self.act_cancel, self.act_copy, self.act_ai, self.act_save_all]
        from PySide6.QtWidgets import QMenu

        tools = QMenu(self)
        tools.addAction(st.standardIcon(QStyle.SP_ComputerIcon), tr("Motores de conversão…"),
                        lambda: EnginesDialog(self).exec())
        a_mcp = tools.addAction(st.standardIcon(QStyle.SP_DriveNetIcon), tr("Assistentes de IA (MCP)…"),
                                self.open_mcp)
        a_mcp.setToolTip(tr("Deixar Claude Desktop, Cursor ou VS Code converterem arquivos pelo Markinho"))
        tools.addSeparator()
        extra = [(tr("Pasta monitorada…"), self.watch_dialog), (tr("Dividir por títulos…"), self.split_current),
                 (tr("Exportar como skill para IA…"), self.skill_export),
                 (tr("Relatório do lote…"), self.batch_report),
                 (tr("Cobertura do texto…"), self.coverage_current)]
        tools.addAction(self.act_merge)
        for text, slot in extra:
            tools.addAction(text, slot)
        from . import winshell

        self.act_shell = QAction(tr("Botão direito do Windows (menu Markinho)"), self, checkable=True)
        self.act_shell.setToolTip(tr("Liga/desliga o menu “Markinho” ao clicar com o botão direito nos arquivos. "
                                  "Funciona também na versão ZIP, sem senha de administrador."))
        self.act_shell.setVisible(winshell.available())
        if winshell.available():
            self.act_shell.setChecked(winshell.is_registered())
        self.act_shell.toggled.connect(self._toggle_shell)
        tools.addAction(self.act_shell)
        tools.addAction(tr("Assistente inicial…"), self.first_run)
        tools.addSeparator()
        tools.addAction(st.standardIcon(QStyle.SP_MessageBoxInformation), tr("Sobre o Markinho"), self.about)
        # barra de menus: Ajuda > Sobre (no macOS, “Sobre” vai para o menu do app)
        help_menu = self.menuBar().addMenu(tr("Ajuda"))
        self._help_menu = help_menu
        a_guide = help_menu.addAction(tr("Guia do Markinho (como usar)"), self.guide)
        a_guide.setShortcut(QKeySequence.HelpContents)          # F1
        help_menu.addSeparator()
        a_about = help_menu.addAction(tr("Sobre o Markinho"), self.about)
        a_about.setMenuRole(QAction.AboutRole)
        help_menu.addAction(tr("Créditos"), lambda: self.about(1))
        help_menu.addAction(tr("Licenças de terceiros"), lambda: self.about(2))
        help_menu.addSeparator()
        help_menu.addAction(tr("Privacidade e relatório de erro"), self.privacy)
        help_menu.addAction(tr("Esquecer pastas e listas guardadas…"), self.forget_dialog)
        help_menu.addAction(tr("Gerar relatório de erro…"), self.error_report)
        help_menu.addAction(tr("Críticas e sugestões…"), self.feedback)
        help_menu.addAction(tr("Página do projeto"), self.open_project_page)
        help_menu.addAction(tr("Procurar atualizações…"), self.check_updates)
        help_menu.addSeparator()
        help_menu.addAction(tr("Apoie o Markinho…"), self.support)
        edit_menu = self.menuBar().addMenu(tr("Editar"))
        edit_menu.addAction(self.act_paste)
        edit_menu.addAction(self.act_copy)
        edit_menu.addAction(self.act_ai)
        edit_menu.addSeparator()
        edit_menu.addAction(self.act_remove)
        edit_menu.addAction(self.act_clear)
        self.menuBar().insertMenu(help_menu.menuAction(), edit_menu)
        tool_menu = self.menuBar().addMenu(tr("Ferramentas"))
        tool_menu.addAction(tr("Motores de conversão…"), lambda: EnginesDialog(self).exec())
        tool_menu.addAction(tr("Assistentes de IA (MCP)…"), self.open_mcp)
        tool_menu.addAction(tr("Pacotes extras…"), self.open_packs)
        tool_menu.addSeparator()
        tool_menu.addAction(tr("Anonimizar um arquivo Markdown…"), self.anonymize_file)
        tool_menu.addAction(tr("Comparar duas versões…"), self.compare_versions)
        tool_menu.addAction(tr("Ferramentas de PDF…"), self.open_pdf_tools)
        for text, slot in extra:
            tool_menu.addAction(text, slot)
        tool_menu.addSeparator()
        tool_menu.addAction(self.act_shell)
        tool_menu.addAction(tr("Assistente inicial…"), self.first_run)
        self.menuBar().insertMenu(help_menu.menuAction(), tool_menu)
        # menus Arquivo e Exibir (Arquivo é o primeiro, como em todo programa)
        file_menu = QMenu(tr("Arquivo"), self)
        a_addf = QAction(_icons.icon("file-plus"), tr("Adicionar arquivos…"), self)
        a_addf.triggered.connect(self.add_files_dialog)
        file_menu.addAction(a_addf)
        file_menu.addAction(self.act_folder)
        file_menu.addAction(self.act_new)
        file_menu.addAction(self.act_paste)
        file_menu.addSeparator()
        file_menu.addAction(self.act_convert)
        file_menu.addAction(conv_sel)
        file_menu.addAction(self.act_cancel)
        file_menu.addSeparator()
        file_menu.addAction(self.act_save)
        file_menu.addAction(self.act_save_all)
        file_menu.addAction(self.act_merge)
        file_menu.addAction(self.act_export)
        file_menu.addSeparator()
        a_quit = QAction(tr("Sair"), self)
        a_quit.setShortcut(QKeySequence.Quit)
        a_quit.triggered.connect(self.close)
        a_quit.setMenuRole(QAction.QuitRole)
        file_menu.addAction(a_quit)
        self.menuBar().insertMenu(edit_menu.menuAction(), file_menu)
        self._view_menu = QMenu(tr("Exibir"), self)
        self.menuBar().insertMenu(tool_menu.menuAction(), self._view_menu)

        # ---- esquerda: arquivos ----
        self.list = FileList()
        self.list.files_dropped.connect(self.add_paths)
        self.list.order_changed.connect(lambda: self.statusBar().showMessage(
            tr("Ordem alterada — ela define a numeração dos nomes de saída."), 4000))
        for text, slot, key in ((tr("Converter selecionados"), lambda: self.convert_queue(True), None),
                                (tr("Converter de novo"), lambda: self.reconvert(False), None),
                                (tr("Renomear saída…"), self.rename_selected, "F2"),
                                (tr("Remover da lista"), self.remove_selected, None)):
            a = QAction(text, self.list)
            a.triggered.connect(slot)
            if key:
                a.setShortcut(key)
                a.setShortcutContext(Qt.WidgetWithChildrenShortcut)
            self.list.addAction(a)
        # imagens: “Ler esta imagem como…” (tabela, código, texto) — reconverte com essa escolha
        sep = QAction(self.list)
        sep.setSeparator(True)
        self.list.addAction(sep)
        for text, mode in ((tr("Ler esta imagem como tabela"), "table"), (tr("Ler esta imagem como código"), "code"),
                           (tr("Ler esta imagem como texto corrido"), "text"), (tr("Ler esta imagem automaticamente"), "auto")):
            a = QAction(text, self.list)
            a.triggered.connect(lambda _c=False, m=mode: self.read_image_as(m))
            self.list.addAction(a)
        self.list.itemDoubleClicked.connect(lambda _it: self.rename_selected())
        self.list.currentItemChanged.connect(self._show_item)
        self.list.itemSelectionChanged.connect(self._update_buttons)
        left = QWidget()
        lv = QVBoxLayout(left)
        lv.setContentsMargins(6, 6, 6, 6)
        head = QLabel(tr("<b>Arquivos</b> (arraste para reordenar · F2 renomeia)"))
        head.setWordWrap(True)                 # sem isso a coluna não encolhia
        lv.addWidget(head)
        self.only_check = QCheckBox(tr("Só os que pedem conferência ({0})").format(0))
        self.only_check.setToolTip(tr("Mostra só os documentos com erro, aviso ou páginas a revisar, para você não abrir um por um."))
        self.only_check.setEnabled(False)
        self.only_check.toggled.connect(lambda _c: self._apply_check_filter())
        lv.addWidget(self.only_check)
        lv.addWidget(self.list, 1)
        lv.addWidget(self.act_auto)
        lv.addWidget(self._pages_complete)
        fmt = QLabel(tr('Lê {0} tipos de arquivo: PDF, Word, Excel, PowerPoint, páginas da web, e-books, fotos e escaneados…').format(len(all_input_extensions())))
        fmt.setWordWrap(True)
        fmt.setProperty("hint", True)
        lv.addWidget(fmt)

        # ---- centro: abas ----
        mono = QFont("Consolas" if sys.platform == "win32" else "Menlo" if sys.platform == "darwin" else "Monospace")
        mono.setStyleHint(QFont.Monospace)
        self.editor = QPlainTextEdit()
        self.editor.setFont(mono)
        self.editor.setPlaceholderText(tr("Para começar: arraste documentos para a janela ou clique em “Adicionar”. "
                                       "Depois clique em “Converter” — o texto aparece aqui, pronto para "
                                       "salvar, copiar ou exportar (você pode editá-lo antes)."))
        self.editor.textChanged.connect(self._editor_changed)
        self.editor.setAcceptDrops(False)       # arquivos soltos aqui vão para a fila, não para o texto
        self.preview = PreviewBrowser()
        self.preview.setOpenExternalLinks(True)
        self.fixes = QTextBrowser()
        self.fixes.setOpenLinks(False)
        self.fixes.anchorClicked.connect(self._fix_link)
        self.tabs = QTabWidget()
        self.tabs.addTab(self.editor, tr("Markdown"))
        self.tabs.addTab(self.preview, tr("Visualização"))
        self.tabs.addTab(self.fixes, tr("Correções"))
        self.tabs.currentChanged.connect(lambda _: self._refresh_views())
        zoom_box = QWidget()
        zl = QHBoxLayout(zoom_box)
        zl.setContentsMargins(0, 0, 4, 0)
        for text, step, tip in (("A−", -1, tr("Diminuir o texto (Ctrl −)")), ("A+", 1, tr("Aumentar o texto (Ctrl +)"))):
            b = QPushButton(text)
            b.setObjectName("zoomBtn")
            b.setFixedWidth(34)
            b.setToolTip(tip + tr(" — também com Ctrl + rodinha do mouse"))
            b.clicked.connect(lambda _c=False, st=step: self.text_zoom(st))
            zl.addWidget(b)
        self.tabs.setCornerWidget(zoom_box, Qt.TopRightCorner)
        for keys, step in ((("Ctrl++", "Ctrl+="), 1), (("Ctrl+-",), -1), (("Ctrl+0",), 0)):
            for k in keys:
                a = QAction(self)
                a.setShortcut(k)
                a.triggered.connect(lambda _c=False, st=step: self.text_zoom(st))
                self.addAction(a)
        self._base_pt = {id(w): w.font().pointSizeF() for w in (self.editor, self.preview)}
        self._scale_at_build = appearance.Look.load(self.settings).scale if QApplication.instance() and \
            QApplication.instance().property("markinho_template") else 100
        # temporizadores presos à janela: se ela fechar antes, o Qt os cancela (sem erro de objeto apagado)
        QTimer.singleShot(0, self, lambda: self.text_zoom(None))     # aplica o tamanho guardado
        # avisos da abertura: só com a janela na tela (nunca por trás nem depois de fechada)
        QTimer.singleShot(300, self, lambda: self.isVisible() and self.offer_resume())     # lote que não terminou
        QTimer.singleShot(2500, self, lambda: self.isVisible() and self.remind_updates())  # a cada 2 meses
        QTimer.singleShot(3000, self, lambda: self.isVisible() and self.remind_old_packs())

        center = QWidget()
        cv = QVBoxLayout(center)
        cv.setContentsMargins(6, 6, 6, 6)
        top = QHBoxLayout()
        self.info = QLabel(tr("Nenhum arquivo selecionado"))
        self.info.setStyleSheet("color: palette(window-text);")
        self.info.setWordWrap(True)
        self.compare_btn = QPushButton(tr("Ver original ao lado"))
        self.compare_btn.setCheckable(True)
        self.compare_btn.setShortcut("Ctrl+D")
        self.compare_btn.setToolTip(tr("Mostra o arquivo original ao lado do texto convertido, para conferir (Ctrl+D). "
                                    "Em PDFs, as páginas acompanham a leitura: role o texto e o PDF vai junto "
                                    "(e vice-versa). Não é uma comparação palavra por palavra."))
        self.compare_btn.toggled.connect(self._toggle_compare)
        self.space_btn = QPushButton(tr("Mais espaço"))
        self.space_btn.setCheckable(True)
        self.space_btn.setToolTip(tr("Esconde a lista de arquivos e o painel de configurações enquanto confere"))
        self.space_btn.toggled.connect(self._toggle_space)
        self.space_btn.setVisible(False)
        self.follow_cb = QCheckBox(tr("Rolar junto"))
        self.follow_cb.setToolTip(tr("Ligado: rolar o texto leva o PDF à página do trecho que está no topo, e vice-versa. "
                                  "Ao ligar, os dois lados se alinham na hora (pela página, não pela posição da "
                                  "barra), mesmo que estejam desencontrados."))
        self.follow_cb.setChecked(self.settings.value("ui/follow", True, type=bool))
        self.follow_cb.toggled.connect(self._toggle_follow)
        self.follow_cb.setVisible(False)
        top.addWidget(self.info, 1)
        top.addWidget(self.follow_cb)
        top.addWidget(self.space_btn)
        top.addWidget(self.compare_btn)
        cv.addLayout(top)
        self.review = QLabel()
        self.review.setWordWrap(True)
        self.review.setTextFormat(Qt.RichText)
        self.review.setObjectName("reviewBar")        # amarela só com algo a revisar; neutra se for só informação
        self.review.linkActivated.connect(self._go_review_page)
        self.review.setVisible(False)
        from .gui_tools import InjectionPanel

        self.alert_panel = InjectionPanel(self.decide_injection, lambda p: self._go_review_page(f"page:{p}"),
                                          on_ignore=self.ignore_alert, on_find=self.show_alert)
        cv.addWidget(self.alert_panel)
        from .gui_tools import StruckPanel

        self.struck_panel = StruckPanel(self.choose_struck, self.review_struck)
        cv.addWidget(self.struck_panel)
        cv.addWidget(self.review)
        # faixa “configurações mudaram: converter de novo?”
        from PySide6.QtWidgets import QFrame

        self.settings_bar = QFrame()
        self.settings_bar.setStyleSheet("QFrame{background: #dbeafe; border: 1px solid #7aa7e8; border-radius: 4px;}"
                                        "QLabel{color: #10243f; border: none; background: transparent;}")
        sb = QHBoxLayout(self.settings_bar)
        sb.setContentsMargins(8, 4, 8, 4)
        self.settings_bar_label = QLabel()
        self.settings_bar_label.setWordWrap(True)
        sb.addWidget(self.settings_bar_label, 1)
        self.btn_redo_one = QPushButton(tr("Converter de novo este arquivo"))
        self.btn_redo_one.clicked.connect(self._redo_current)
        self.btn_redo_all = QPushButton(tr("Todos"))
        self.btn_redo_all.clicked.connect(lambda: (self.settings_bar.setVisible(False), self.reconvert(True)))
        later = QPushButton(tr("Agora não"))
        later.clicked.connect(lambda: self.settings_bar.setVisible(False))
        for b in (self.btn_redo_one, self.btn_redo_all, later):
            sb.addWidget(b)
        self.settings_bar.setVisible(False)
        cv.addWidget(self.settings_bar)
        self.original = FileViewer()
        self.original.setMinimumWidth(220)
        self.tabs.setMinimumWidth(220)
        self.original.setVisible(False)
        self.original.page_changed.connect(self._sync_from_original)
        self._sync_timer = QTimer(self, singleShot=True, interval=120, timeout=self._sync_to_original)
        for w in (self.editor, self.preview):
            w.verticalScrollBar().valueChanged.connect(lambda _v: self._sync_timer.start())
        self.compare_split = QSplitter()
        self.compare_split.addWidget(self.original)
        self.compare_split.addWidget(self.tabs)
        self.compare_split.setStretchFactor(0, 1)
        self.compare_split.setStretchFactor(1, 1)
        # ---- sumário (títulos clicáveis) à esquerda do texto ----
        self.outline = QListWidget()
        self.outline.setToolTip(tr("Sumário: clique num título para ir até ele no texto"))
        self.outline.itemClicked.connect(self._go_heading)
        self.outline.setMinimumWidth(120)
        ow = QWidget()
        ol = QVBoxLayout(ow)
        ol.setContentsMargins(0, 0, 0, 0)
        ol.addWidget(QLabel("<b>" + tr("Sumário") + "</b>"))
        ol.addWidget(self.outline, 1)
        self.outline_box = ow
        self.outline_split = QSplitter()
        self.outline_split.addWidget(ow)
        self.outline_split.addWidget(self.compare_split)
        self.outline_split.setStretchFactor(1, 1)
        self.outline_split.setSizes([200, 800])
        self.outline_split.setCollapsible(1, False)
        self._outline_timer = QTimer(self, singleShot=True, interval=400, timeout=self._refresh_outline)
        self.editor.textChanged.connect(lambda: self._outline_timer.start())
        ow.setVisible(False)
        cv.addWidget(self.outline_split, 1)

        split = QSplitter()
        split.addWidget(left)
        # ---- tela de boas-vindas (lista vazia) e barra de etapas ----
        from PySide6.QtWidgets import QStackedWidget

        welcome = QWidget()
        welcome.setObjectName("welcome")
        wl = QVBoxLayout(welcome)
        wl.addStretch(1)
        ip = icon_path()
        if ip:
            logo = QLabel()
            from PySide6.QtGui import QPixmap

            logo.setPixmap(QPixmap(str(ip)).scaled(96, 96, Qt.KeepAspectRatio, Qt.SmoothTransformation))
            logo.setAlignment(Qt.AlignCenter)
            wl.addWidget(logo)
        wt = QLabel(tr("<h2>Arraste seus documentos para cá</h2>"
                    "<p>PDF, Word, Excel, PowerPoint, páginas da web, e-books, fotos e escaneados.<br>"
                    "O Markinho transforma em texto limpo, pronto para salvar, copiar para a IA ou exportar.</p>"))
        wt.setAlignment(Qt.AlignCenter)
        wt.setWordWrap(True)
        wl.addWidget(wt)
        brow = QHBoxLayout()
        brow.addStretch(1)
        b_pick = QPushButton(tr("Escolher arquivos…"))
        b_pick.setProperty("primary", True)
        b_pick.setProperty("pickBig", True)
        b_pick.clicked.connect(self.add_files_dialog)
        brow.addWidget(b_pick)
        b_folder = QPushButton(tr("Uma pasta inteira…"))
        b_folder.clicked.connect(self.add_folder_dialog)
        brow.addWidget(b_folder)
        b_write = QPushButton(tr("Novo documento"))
        b_write.clicked.connect(self.new_document)
        brow.addWidget(b_write)
        brow.addStretch(1)
        wl.addLayout(brow)
        erow = QHBoxLayout()
        erow.addStretch(1)
        b_example = QPushButton(tr("Experimente com um exemplo"))
        b_example.setObjectName("tryExample")
        from . import icons as _icons_ex

        b_example.setIcon(_icons_ex.icon("lightbulb"))
        b_example.setFlat(True)
        b_example.setCursor(Qt.PointingHandCursor)
        b_example.setToolTip(tr("Abre um contrato fictício para você ver como o Markinho funciona, sem usar um "
                                "documento seu."))
        b_example.clicked.connect(self.open_sample)
        erow.addWidget(b_example)
        erow.addStretch(1)
        wl.addLayout(erow)
        tips = QLabel(tr("Dicas: <b>Ctrl+Shift+V</b> cola e converte um texto ou imagem copiados · no Windows, clique "
                      "com o botão direito num arquivo › <b>Markinho</b> · <b>F1</b> abre o Guia, com busca"))
        tips.setAlignment(Qt.AlignCenter)
        tips.setWordWrap(True)
        tips.setProperty("hint", True)
        tips.setContentsMargins(0, 18, 0, 0)
        wl.addWidget(tips)
        wl.addWidget(self._feedback_label())
        wl.addStretch(2)
        welcome.setObjectName("dropZone")          # a mesma moldura da área de soltar do modo Simples
        self.center_stack = QStackedWidget()
        self.center_stack.addWidget(welcome)
        self.center_stack.addWidget(center)
        from .gui_simple import fit_to_page

        fit_to_page(self.center_stack)
        self.steps = QLabel()
        self.steps.setTextFormat(Qt.RichText)
        self.steps.setAlignment(Qt.AlignCenter)
        self.steps.setStyleSheet("padding: 4px;")
        self.steps.setTextInteractionFlags(Qt.LinksAccessibleByMouse | Qt.LinksAccessibleByKeyboard)
        self.steps.linkActivated.connect(self._step_clicked)     # a etapa atual é um botão: faz o que ela diz
        from .gui_central import CentralParts

        self.central = CentralParts(self)          # peças do modelo Central (escondidas no Clássico)
        cv.insertWidget(1, self.central.card)
        cwrap = QWidget()
        cwl = QVBoxLayout(cwrap)
        cwl.setContentsMargins(6, 6, 6, 0)
        cwl.addWidget(self.steps)
        cwl.addWidget(self.central.top)
        cwl.addWidget(self.center_stack, 1)
        cwl.addWidget(self.central.lot)
        split.addWidget(cwrap)
        split.setStretchFactor(1, 1)
        split.setSizes([290, 700])
        left.setMinimumWidth(120)
        split.setCollapsible(0, True)
        for sp in (split, self.compare_split):           # divisórias visíveis e fáceis de arrastar
            line = "#3d4046" if _ic.is_dark() else "#d0d4da"
            sp.setHandleWidth(7)
            sp.setStyleSheet(f"QSplitter::handle {{ background: {line}; margin: 0 3px; }}"
                             "QSplitter::handle:hover { background: palette(highlight); }")
        self._main_split, self._left = split, left
        self.setCentralWidget(split)

        # ---- direita: configurações ----
        self.panel = SettingsPanel(self.settings)
        self.panel.fix_changed.connect(self._refix_all)
        self.panel.output_changed.connect(self._refix_all)
        self.panel.theme_changed.connect(lambda _t: self.reload_look())
        self.panel.look_changed.connect(self.reload_look)
        self.panel.look_dialog.connect(self.open_appearance)
        self.panel.threads_changed.connect(self.pool.setMaxThreadCount)
        self.pool.setMaxThreadCount(self.panel.threads.value())     # segue o “Uso do computador”
        self.panel.reconvert.connect(self.reconvert)
        self.panel.reconvert_needed.connect(self._settings_changed)
        scroll = FitScrollArea()                 # a coluna nunca fica mais estreita que o painel (nada cortado)
        scroll.setWidget(self.panel)
        scroll.setWidgetResizable(True)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)   # o painel acompanha a largura da coluna
        for combo in self.panel.findChildren(QComboBox):             # listas encolhem em vez de alargar o painel
            combo.setSizeAdjustPolicy(QComboBox.AdjustToMinimumContentsLengthWithIcon)
            combo.setMinimumContentsLength(8)
        for form in self.panel.findChildren(QFormLayout):            # coluna estreita: o rótulo sobe para cima do campo
            form.setRowWrapPolicy(QFormLayout.WrapLongRows)
        dock = QDockWidget(tr("Configurações"), self)
        self._dock = dock
        dock.setWidget(scroll)
        dock.setFeatures(QDockWidget.DockWidgetMovable | QDockWidget.DockWidgetClosable)
        self.addDockWidget(Qt.RightDockWidgetArea, dock)
        view_toggle = dock.toggleViewAction()
        view_toggle.setText(tr("Painel de configurações"))
        view_toggle.setShortcut("F9")
        vm = self._view_menu
        vm.addAction(view_toggle)
        a_cmp = QAction(tr("Ver original ao lado"), self, checkable=True)
        a_cmp.toggled.connect(self.compare_btn.setChecked)
        self.compare_btn.toggled.connect(a_cmp.setChecked)
        vm.addAction(a_cmp)
        self.act_outline = QAction(tr("Sumário"), self, checkable=True)
        self.act_outline.setShortcut("Ctrl+Shift+O")
        self.act_outline.setToolTip(tr("Mostra os títulos do documento; clique para ir até eles"))
        self.act_outline.setChecked(self.settings.value("ui/outline", True, type=bool))
        self.act_outline.toggled.connect(lambda v: (self.settings.setValue("ui/outline", v), self._refresh_outline()))
        vm.addAction(self.act_outline)
        vm.addSeparator()
        for text, step, key in ((tr("Aumentar o texto"), 1, "Ctrl++"), (tr("Diminuir o texto"), -1, "Ctrl+-"),
                                (tr("Tamanho normal do texto"), 0, "Ctrl+0")):
            a_z = QAction(text, self)
            a_z.triggered.connect(lambda _c=False, st_=step: self.text_zoom(st_))
            a_z.setShortcut(key)
            a_z.setShortcutContext(Qt.WidgetShortcut)      # o atalho de verdade já existe na janela
            vm.addAction(a_z)
        vm.addSeparator()
        self._look_menu = self._build_look_menu()
        vm.addMenu(self._look_menu)
        vm.addSeparator()
        for mode, text, key in (("simple", tr("Modo simples"), "Ctrl+1"), ("complete", tr("Modo completo"), "Ctrl+2")):
            a_m = QAction(text, self)
            a_m.setShortcut(key)
            a_m.triggered.connect(lambda _c=False, m=mode: self.set_mode(m))
            self.addAction(a_m)                       # funciona mesmo com a barra de menus escondida (Simples)
            vm.addAction(a_m)
        # painel aberto/fechado é lembrado; em telas pequenas começa fechado (o texto fica com o espaço)
        saved_panel = self.settings.value("ui/panel", None)
        if saved_panel is None:
            scr = QGuiApplication.primaryScreen()
            small = scr is not None and scr.availableGeometry().width() < 1280
            dock.setVisible(not small)
        else:
            dock.setVisible(saved_panel in (True, "true", "1"))
        # método (não lambda): o Qt desliga sozinho quando a janela some, sem erro ao fechar
        dock.visibilityChanged.connect(self._panel_visibility)

        self.progress = QProgressBar()
        self.progress.setMaximumWidth(200)
        self.progress.setVisible(False)
        self.statusBar().addPermanentWidget(self.progress)
        self.watch_label = QLabel()
        self.watch_label.setStyleSheet("color: palette(window-text);")
        self.statusBar().addPermanentWidget(self.watch_label)
        self.offline_label = QLabel(tr("Offline — não precisa acessar nada fora do seu computador"))
        self.offline_label.setStyleSheet("padding: 0 8px;")
        self.offline_label.setVisible(False)          # o selo fica só no cabeçalho (um só, como um carimbo)
        self.offline_label.setToolTip(tr("Toda a conversão, o OCR, a anonimização e a exportação são feitos aqui, no "
                                      "seu computador, sem precisar acessar a internet. Detalhes em Ajuda > "
                                      "Privacidade."))
        self.statusBar().addPermanentWidget(self.offline_label)
        self.statusBar().showMessage(tr("Pronto"))
        self.setAcceptDrops(True)               # soltar arquivos em qualquer lugar da janela
        self._watcher = None
        self._start_watch()
        self._build_modes()

    # ---------------- arrastar e soltar na janela ----------------
    def dragEnterEvent(self, e):
        if e.mimeData().hasUrls():
            e.acceptProposedAction()

    def dragMoveEvent(self, e):
        if e.mimeData().hasUrls():
            e.acceptProposedAction()

    def dropEvent(self, e):
        paths = [u.toLocalFile() for u in e.mimeData().urls() if u.isLocalFile()]
        if paths:
            self.add_paths(paths)
            e.acceptProposedAction()

    # ---------------- adicionar arquivos ----------------
    def add_files_dialog(self) -> None:
        exts = " ".join(f"*{e}" for e in all_input_extensions())
        files, _ = QFileDialog.getOpenFileNames(
            self, tr("Escolher arquivos"), recall_dir(self.settings, "open"),
            tr('Documentos suportados ({0});;Todos os arquivos (*)').format(exts))
        if files:
            remember_dir(self.settings, files[0], "open")
            self.add_paths(files)

    def forget_dialog(self) -> int:
        """Ajuda › Esquecer pastas e listas guardadas: a pessoa escolhe o que apagar."""
        from PySide6.QtWidgets import QCheckBox, QDialogButtonBox

        dlg = QDialog(self)
        dlg.setWindowTitle(tr("Esquecer pastas e listas guardadas"))
        lay = QVBoxLayout(dlg)
        intro = QLabel(tr("O Markinho não guarda a lista de arquivos abertos nem os nomes dos documentos. Ele lembra "
                          "só o que está abaixo, no seu computador. Escolha o que esquecer:"))
        intro.setWordWrap(True)
        lay.addWidget(intro)
        c_dirs = QCheckBox(tr("Últimas pastas usadas (abrir, salvar, exportar, comparar, botão direito…) e a pasta "
                              "de saída"))
        c_dirs.setChecked(True)
        c_words = QCheckBox(tr("Sua lista de nomes para anonimizar (o que está escrito na caixa)"))
        c_list = QCheckBox(tr("A lista padrão escolhida (só deixa de usar; o arquivo .txt não é apagado)"))
        for c in (c_dirs, c_words, c_list):
            lay.addWidget(c)
        note = QLabel(tr("Modo, idioma, tema e as outras configurações continuam como estão. A pasta monitorada e as "
                         "pastas liberadas para assistentes de IA são desligadas nas janelas delas. O próprio Windows "
                         "pode lembrar os últimos arquivos nas janelas de abrir e salvar; isso fica fora do Markinho."))
        note.setWordWrap(True)
        note.setProperty("hint", True)
        lay.addWidget(note)
        bb = QDialogButtonBox(QDialogButtonBox.Cancel)
        go = bb.addButton(tr("Esquecer"), QDialogButtonBox.AcceptRole)
        go.setObjectName("forgetGo")
        bb.accepted.connect(dlg.accept)
        bb.rejected.connect(dlg.reject)
        lay.addWidget(bb)
        self._forget_dlg = dlg                     # para os testes
        if dlg.exec() != QDialog.Accepted:
            return 0
        n = forget_remembered(self.settings, c_dirs.isChecked(), c_words.isChecked(), c_list.isChecked())
        self.statusBar().showMessage(tr("Pronto: o Markinho esqueceu o que você escolheu.") if n
                                     else tr("Não havia nada guardado para esquecer."), 6000)
        return n

    def open_sample(self) -> None:
        """“Experimente com um exemplo”: abre um contrato fictício para ver o Markinho funcionando sem arriscar um
        documento de verdade."""
        try:
            path = sample_copy()
        except OSError:
            path = None
        if path is None:
            self.statusBar().showMessage(tr("O documento de exemplo não foi encontrado."), 5000)
            return
        key = str(path.resolve())
        if key in self.entries:                   # já aberto: só mostra de novo
            for i in range(self.list.count()):
                if self.list.item(i).data(ROLE_PATH) == key:
                    self.list.setCurrentRow(i)
        else:
            self.add_paths([str(path)])
        e = self.entries.get(key)
        if e is not None and not e.busy and e.result is None and not e.error:
            self._start(key)                      # o exemplo converte sempre, mesmo sem “Converter ao adicionar”
        self._sample_key = key
        self.statusBar().showMessage(self._sample_hint(), 15000)

    def _sample_hint(self) -> str:
        if getattr(self, "mode", "complete") == "simple":
            return tr("Contrato de exemplo, com dados fictícios: experimente Salvar, Copiar ou Copiar para IA. "
                      "Para esconder CPF e nomes, marque “Esconder dados pessoais” na tela inicial.")
        return tr("Contrato de exemplo, com dados fictícios: confira com “Ver original ao lado” e experimente "
                  "“Anonimizar dados pessoais” nas Configurações.")

    def add_folder_dialog(self) -> None:
        folder = QFileDialog.getExistingDirectory(self, tr("Escolher pasta"), recall_dir(self.settings, "open"))
        if folder:
            remember_dir(self.settings, folder, "open")
            self.add_paths([folder])

    def add_paths(self, paths: list[str]) -> None:
        exts = set(all_input_extensions())
        files: list[Path] = []
        for p in map(Path, paths):
            if p.is_dir():
                files += sorted(f for f in p.rglob("*") if f.is_file() and f.suffix.lower() in exts)
            elif p.is_file():
                files.append(p)
        added = 0
        spec = self._pages_spec()
        for f in files:
            key = str(f.resolve())
            if key in self.entries:
                continue
            if spec and key.lower().endswith(".pdf"):
                self._pages[key] = spec
            self.entries[key] = Entry(key, queued=True)
            item = QListWidgetItem(f.name)
            item.setData(ROLE_PATH, key)
            self.list.addItem(item)
            if self.act_auto.isChecked() or getattr(self, "mode", "complete") == "simple":
                self._start(key)                  # no modo Simples a conversão começa sozinha
            else:
                self._decorate(item)
            added += 1
        if added and spec:
            self._clear_pages_field()
        if added and self.list.currentItem() is None:
            self.list.setCurrentRow(self.list.count() - added)
        if not added and paths:
            self.statusBar().showMessage(tr("Nenhum arquivo novo compatível encontrado."), 4000)
        self._update_progress()
        self._update_buttons()

    def new_document(self) -> None:
        n = 1
        while f"<novo {n}>" in self.entries:
            n += 1
        key = f"<novo {n}>"
        md = tr("# Novo documento\n\nEscreva ou cole seu Markdown aqui e use **Exportar…**.\n")
        res = ConversionResult(Path(tr('novo_{0}.md').format(n)), md, tr("Editor"), raw_markdown=md, engine="editor")
        self.entries[key] = Entry(key, res, text=md, busy=False, edited=True)
        item = QListWidgetItem(tr('Novo documento {0}.md').format(n))
        item.setData(ROLE_PATH, key)
        self.list.addItem(item)
        self._decorate(item)
        self.list.setCurrentItem(item)
        self.tabs.setCurrentIndex(0)
        self.editor.setFocus()

    def new_pages_field(self) -> QLineEdit:
        """Campo “Páginas (opcional)”: o do modo Completo e o do Simples são irmãos (o texto vale nos dois)."""
        f = QLineEdit()
        f.setPlaceholderText(tr("Páginas (opcional)"))
        f.setToolTip(tr("Só para esta conversão, em PDF: por exemplo 1-3,5. Vazio = todas as páginas. Vale para os "
                        "arquivos que você adicionar ou converter agora e volta a ficar vazio depois."))
        f.setFixedWidth(150)
        f.setClearButtonEnabled(True)
        f.textChanged.connect(lambda text, me=f: [o.setText(text) for o in self._pages_fields
                                                  if o is not me and o.text() != text])
        self._pages_fields.append(f)
        return f

    def _pages_spec(self) -> str:
        """O que está no campo de páginas, se for um intervalo válido (“1-3,5”); senão avisa e devolve vazio."""
        text = next((f.text().strip() for f in self._pages_fields if f.text().strip()), "")
        if text and not re.fullmatch(r"\d+(-\d*)?(\s*,\s*\d+(-\d*)?)*", text.replace(" ", "")):
            self.statusBar().showMessage(tr("Páginas inválidas: escreva algo como 1-3,5 (ou deixe vazio)."), 5000)
            return ""
        return text.replace(" ", "")

    def _clear_pages_field(self) -> None:
        for f in self._pages_fields:
            f.clear()

    def _assign_pages(self, keys: list[str]) -> None:
        """Passa o que está no campo às conversões que vão começar e esvazia o campo."""
        spec = self._pages_spec()
        if not spec:
            return
        for k in keys:
            if k.lower().endswith(".pdf"):
                self._pages[k] = spec
        self._clear_pages_field()

    def _start(self, path: str) -> None:
        entry = self.entries[path]
        entry.busy, entry.error, entry.queued = True, "", False
        entry.partial = []
        self.gen[path] = self.gen.get(path, 0) + 1
        eid = self.panel.engine_id()
        opts = self.panel.engine_options()
        if eid != AUTO and not ENGINES[eid].supports(Path(path)):
            eid = AUTO      # o motor escolhido não lê este formato (ex.: Docling e .doc): usa o melhor disponível
        if eid == AUTO:
            from .engines import pick_engine
            try:
                chosen = pick_engine(Path(path))
                eid, opts = chosen.id, self.panel.engine_options(chosen.id)
            except RuntimeError:
                pass
        if path in self._image_mode:            # “Ler esta imagem como…”
            eid, opts = "native", {**self.panel.engine_options("native"), "image_mode": self._image_mode[path]}
        spec = self._pages.get(path, "")
        if spec and eid in ENGINES and any(o.key == "pages" for o in ENGINES[eid].options):
            opts = {**opts, "pages": spec}
        task = _ConvertTask(path, self.gen[path], eid, opts, self.panel.fix_options(), self.panel.output_options(),
                            fallback=self.panel.engine_id() == AUTO, password=self._passwords.get(path))
        task.setAutoDelete(False)
        task.signals.password.connect(self._on_password)
        task.signals.done.connect(self._on_done)
        task.signals.failed.connect(self._on_failed)
        task.signals.progress.connect(self._on_progress)
        task.signals.partial.connect(self._on_partial)
        self._tasks[path] = task
        heavy = eid in ENGINES and ENGINES[eid].heavy
        (self.heavy_pool if heavy else self.pool).start(task)
        item = self._find(path)
        if item:
            self._decorate(item)
        self._update_progress()

    def convert_queue(self, selected_only: bool = False) -> None:
        """Converte os arquivos da fila (e tenta de novo os que deram erro), na ordem da lista."""
        items = self.list.selectedItems() if selected_only else [self.list.item(i) for i in range(self.list.count())]
        items.sort(key=self.list.row)
        keys = [it.data(ROLE_PATH) for it in items
                if (e := self.entries.get(it.data(ROLE_PATH))) is not None and not e.busy
                and (e.queued or e.error or (selected_only and e.result is None))]
        if not keys:
            # nada na fila: converte de novo os arquivos selecionados que já foram convertidos
            done = [it for it in (self.list.selectedItems() or ([self.list.currentItem()] if self.list.currentItem()
                                                                  else []))
                    if not it.data(ROLE_PATH).startswith("<") and self.entries[it.data(ROLE_PATH)].result is not None]
            if done:
                self.reconvert(False)
                self.statusBar().showMessage(plural(len(done), tr("Convertendo de novo 1 arquivo…"),
                                                    tr("Convertendo de novo {0} arquivos…")), 3000)
                return
            self.statusBar().showMessage(tr("Nada na fila para converter. Adicione arquivos ou selecione um já "
                                         "convertido para converter de novo."), 4000)
            return
        self._assign_pages(keys)
        for k in keys:
            self._start(k)
        self.statusBar().showMessage(plural(len(keys), tr("Convertendo 1 arquivo…"), tr("Convertendo {0} arquivos…")))

    def cancel_conversions(self) -> None:
        """Tira da fila do processador as conversões que ainda não começaram; elas voltam a aguardar.
        As que já estão em andamento terminam, mas o resultado é descartado."""
        n = 0
        for path, e in self.entries.items():
            if not e.busy:
                continue
            task = self._tasks.pop(path, None)
            if task is not None and not (self.pool.tryTake(task) or self.heavy_pool.tryTake(task)):
                task.cancel.set()                         # em andamento: para na próxima página
            self.gen[path] = self.gen.get(path, 0) + 1      # ignora um resultado que ainda chegue
            e.busy, e.queued, e.progress = False, e.result is None, None
            item = self._find(path)
            if item:
                self._decorate(item)
            n += 1
        self._update_progress()
        self._update_buttons()
        if n:
            self.statusBar().showMessage(plural(n, tr("1 conversão cancelada."), tr("{0} conversões canceladas.")), 4000)

    def rename_selected(self) -> None:
        from PySide6.QtWidgets import QInputDialog

        item = self.list.currentItem()
        if item is None:
            return
        e = self.entries[item.data(ROLE_PATH)]
        current = e.custom or self._stem(e)
        text, ok = QInputDialog.getText(self, tr("Renomear saída"),
                                        tr("Nome do arquivo de saída (sem extensão).\n"
                                        "Deixe vazio para voltar ao nome original:"), text=current)
        if ok:
            e.custom = "" if text.strip() in ("", self._stem(e)) else text.strip()
            self._decorate(item)

    def read_image_as(self, mode: str) -> None:
        """Reconverte as imagens selecionadas dizendo ao OCR o que elas contêm."""
        from .converters import IMAGE_EXTS

        keys = [it.data(ROLE_PATH) for it in self.list.selectedItems()
                if Path(it.data(ROLE_PATH)).suffix.lower() in IMAGE_EXTS]
        if not keys:
            self.statusBar().showMessage(tr("Selecione uma imagem (foto ou print) na lista."), 4000)
            return
        for k in keys:
            self._image_mode[k] = mode
            if not self.entries[k].busy:
                self.entries[k].edited = False
                self._start(k)

    def reconvert(self, all_items: bool) -> None:
        items = [self.list.item(i) for i in range(self.list.count())] if all_items else self.list.selectedItems()
        keys = [it.data(ROLE_PATH) for it in items if not it.data(ROLE_PATH).startswith("<")
                and not self.entries[it.data(ROLE_PATH)].busy]
        edited = [k for k in keys if self.entries[k].edited]
        if edited and QMessageBox.question(
                self, tr("Reconverter"),
                plural(len(edited), tr("1 documento foi editado. Reconverter descarta as edições. Continuar?"),
                       tr("{0} documentos foram editados. Reconverter descarta as edições. Continuar?"))) \
                != QMessageBox.Yes:
            return
        self._assign_pages(keys)
        for k in keys:
            self.entries[k].edited = False
            self._start(k)
        if not keys:
            self.statusBar().showMessage(tr("Selecione arquivos para reconverter."), 3000)
        else:
            self._show_item(self.list.currentItem())

    # ---------------- resultados ----------------
    def _find(self, path: str) -> QListWidgetItem | None:
        for i in range(self.list.count()):
            if self.list.item(i).data(ROLE_PATH) == path:
                return self.list.item(i)
        return None

    def _decorate(self, item: QListWidgetItem) -> None:
        e = self.entries[item.data(ROLE_PATH)]
        from . import icons as _ic

        if e.queued and not e.busy:
            item.setIcon(_ic.icon("clock", _ic.muted_color()))
            item.setToolTip(tr('{0}\n\nNa fila — clique em “Converter” (F5)').format(e.path))
        elif e.busy:
            item.setIcon(_ic.icon("refresh-cw"))
            prog = tr(' — página {0} de {1}').format(e.progress[0], e.progress[1]) if e.progress and e.progress[1] > 1 else ""
            item.setToolTip(tr('{0}\n\nConvertendo{1}… (Esc para parar)').format(e.path, prog))
        elif e.error:
            item.setIcon(_ic.icon("circle-x", _ic.semantic("error")))
            item.setToolTip(f"{e.path}\n\n{e.error}")
        elif waiting_red(e):
            item.setIcon(_ic.icon("triangle-alert", _ic.semantic("error")))
            item.setToolTip(tr("{0}\n\n⛔ Esperando sua decisão: possível tentativa de manipular a IA. "
                               "A conversão só continua se você autorizar.").format(e.path))
        elif waiting_decision(e):
            from .decisoes import describe

            item.setIcon(_ic.icon("triangle-alert", _ic.semantic("warn")))
            item.setToolTip(tr("{0}\n\nPendente: decida antes de salvar ou copiar.\n{1}").format(
                e.path, "\n".join(describe(e.result))))
        else:
            rep = e.result.fix_report
            from .report import needs_check

            warn = needs_check(e.result)
            item.setIcon(_ic.icon("triangle-alert", _ic.semantic("warn")) if warn
                         else _ic.icon("circle-check", _ic.semantic("ok")))
            secs = f"{e.result.seconds:.2f}".replace(".", ",")
            tip = tr("{0}\n\n{1} • {2} caracteres • {3} s").format(e.path, e.result.converter, num_br(len(e.text)), secs)
            from .report import page_count, speed_text

            spd = speed_text(page_count(e.result), e.result.seconds)
            if spd:
                tip += "\n" + spd
            if rep is not None:
                tip += plural(rep.total, tr("\n1 correção de caracteres"), tr("\n{0} correções de caracteres"))
                if warn:
                    tip += "\n⚠ " + "\n⚠ ".join(rep.warnings())
            from .report import metrics

            m = metrics(e.result)
            tip += "\n" + plural(m["words"], tr("1 palavra"), tr("{0} palavras"))
            if m["tables"]:
                tip += " · " + plural(m["tables"], tr("1 tabela"), tr("{0} tabelas"))
            if m.get("pages_ocr"):
                tip += "\n" + plural(m["pages_ocr"], tr("1 página lida por OCR (era imagem)"),
                                      tr("{0} páginas lidas por OCR (eram imagens)"))
            if e.result.assets:
                tip += plural(len(e.result.assets), tr("\n1 imagem extraída"), tr("\n{0} imagens extraídas"))
            if e.result.anon_report is not None:
                tip += tr('\nAnonimizado — {0}').format(e.result.anon_report.summary())
                if e.result.anon_report.residual:
                    tip += "\n⚠ " + e.result.anon_report.residual_summary()
            for w in e.result.warnings:
                tip += f"\n⚠ {w}"
            if e.edited:
                tip += "\n✎ editado"
            item.setToolTip(tip)
        if e.path.startswith("<"):
            name = item.data(Qt.UserRole + 1) or item.text().lstrip("✎ ")
            item.setData(Qt.UserRole + 1, name)
        else:
            name = Path(e.path).name
        if e.custom:
            name = f"{e.custom}   ← {name}"
            item.setToolTip(item.toolTip() + tr('\n\nNome de saída: {0}').format(e.custom))
        if e.busy and e.progress and e.progress[1] > 1:
            name += f"   ({e.progress[0]}/{e.progress[1]})"
        elif waiting_red(e):
            name += "   ⛔ " + tr("decida aqui")
        elif waiting_decision(e):
            from .decisoes import pending

            name += "   ⏳ " + tr("pendente: {0}").format(len(pending(e.result)))
        elif e.result is not None and not e.busy and e.result.review_pages:
            name += "   ⚠"
        item.setText(("✎ " if e.edited and e.result and e.result.engine != "editor" else "") + name)

    def _on_done(self, path: str, gen: int, result: ConversionResult) -> None:
        if path not in self.entries or gen != self.gen.get(path):
            return
        self._tasks.pop(path, None)
        e = self.entries[path]
        e.result, e.error, e.busy, e.edited, e.text = result, "", False, False, result.markdown
        if not hasattr(self, "_batch_results"):
            self._batch_results = []
        self._batch_results.append(result)       # velocidade do lote (páginas por segundo)
        e.progress = None
        e.partial = None
        from .report import page_count
        from .support import count_conversion

        milestone = count_conversion(self.settings, page_count(result) or 1)
        if milestone:
            self._support_due = milestone          # mostra quando terminar o que está convertendo
        from .decisoes import confirm, not_asked, waiting

        confirm(result, not_asked(lambda k, d: self.settings.value(k, d, type=bool)))
        self._after_update(path)
        # pendente e é o documento aberto, sem outros convertendo: o popup aparece já (no lote, só no fim)
        cur = self._current()
        if (waiting(result) and cur is e and not any(x.busy for x in self.entries.values())
                and not getattr(self, "_no_popup", False)):
            QTimer.singleShot(0, self, lambda p=path: self.open_decisions(p))

    PARTIAL_HEADER = ("<!-- PRÉVIA: texto provisório das páginas já lidas. Títulos, tabelas e o texto final "
                      "aparecem quando a conversão terminar. -->")

    def _on_partial(self, path: str, gen: int, page: int, text: str) -> None:
        e = self.entries.get(path)
        if e is None or gen != self.gen.get(path) or not e.busy:
            return
        if e.partial is None:
            e.partial = []
        e.partial.append((page, text))
        item = self.list.currentItem()
        if item is not None and item.data(ROLE_PATH) == path:
            from PySide6.QtGui import QTextCursor

            self._loading = True
            if self.editor.document().isEmpty():
                self.editor.setPlainText(self.PARTIAL_HEADER)
            cur = self.editor.textCursor()
            cur.movePosition(QTextCursor.End)
            cur.insertText(f"\n\n<!-- página {page} -->\n\n{text}")
            self._loading = False

    def _on_progress(self, path: str, gen: int, done: int, total: int) -> None:
        e = self.entries.get(path)
        if e is None or gen != self.gen.get(path) or not e.busy:
            return
        e.progress = (done, total)
        item = self._find(path)
        if item is not None:
            self._decorate(item)
            if item is self.list.currentItem() and total > 1:
                self.info.setText(tr('Convertendo {0}… página {1} de {2} (Esc para parar)').format(html.escape(Path(path).name), done, total))

    def _on_password(self, path: str, gen: int, wrong: bool) -> None:
        """PDF protegido: pede a senha (de novo, se a anterior estava errada); sem senha, mostra o erro de sempre."""
        if path not in self.entries or gen != self.gen.get(path):
            return
        self._passwords.pop(path, None)
        from PySide6.QtWidgets import QInputDialog, QLineEdit

        label = tr("Este PDF é protegido por senha.") if not wrong else tr("Senha incorreta. Tente de novo.")
        pwd, ok = QInputDialog.getText(self, tr("PDF protegido"), f"{label}\n{Path(path).name}",
                                       QLineEdit.Password)
        if ok and pwd:
            self._passwords[path] = pwd
            self._start(path)
            return
        from .errors import CodedError, user_text

        self._on_failed(path, gen, user_text(CodedError("pdf_com_senha", tr("PDF protegido por senha."))))

    def _on_failed(self, path: str, gen: int, message: str) -> None:
        if path not in self.entries or gen != self.gen.get(path):
            return
        self._tasks.pop(path, None)
        e = self.entries[path]
        e.error, e.busy, e.progress = message, False, None
        e.partial = None
        self._after_update(path)

    def _after_update(self, path: str) -> None:
        item = self._find(path)
        if item is not None:
            self._decorate(item)
            if item is self.list.currentItem():
                self._show_item(item)
        self._update_progress()
        self._update_buttons()
        self._apply_check_filter()

    @staticmethod
    def _needs_check(e) -> bool:
        """Erro, decisão pendente ou aviso: o documento precisa de um olhar. Na fila ou convertendo: ainda não."""
        if e.busy or e.queued:
            return False
        if e.error:
            return True
        if e.result is None:
            return False
        from .report import needs_check

        return waiting_red(e) or waiting_decision(e) or needs_check(e.result)

    def _apply_check_filter(self) -> None:
        """“Só os que pedem conferência”: esconde os documentos sem aviso (o número no texto é de todos)."""
        only = self.only_check.isChecked()
        n = 0
        for i in range(self.list.count()):
            it = self.list.item(i)
            need = self._needs_check(self.entries[it.data(ROLE_PATH)])
            n += need
            it.setHidden(only and not need)
        self.only_check.setText(tr("Só os que pedem conferência ({0})").format(n))
        self.only_check.setEnabled(bool(n) or only)

    def _save_pending(self) -> None:
        """Retomar: guarda a fila que ainda não foi convertida (some quando tudo termina)."""
        if not getattr(self, "_resume_checked", False):
            return                                    # ainda não ofereceu retomar o lote anterior
        pending = [k for k, e in self.entries.items()
                   if not k.startswith("<") and e.result is None and not e.error and (e.queued or e.busy)]
        if pending:
            self.settings.setValue("batch/pending", pending)
        else:
            self.settings.remove("batch/pending")

    def offer_resume(self) -> None:
        """Ao abrir: o último lote não terminou (fechou no meio, travou, faltou energia)? Oferece continuar."""
        from . import batch

        pending = self.settings.value("batch/pending", []) or []
        if isinstance(pending, str):
            pending = [pending]
        pending = [p for p in pending if Path(p).is_file()]
        self._resume_checked = True
        self.settings.remove("batch/pending")
        if not pending or not batch.enabled(self.settings):
            return
        ask = QMessageBox.question(self, tr("Retomar o lote"),
                                   plural(len(pending),
                                          tr("O último lote não terminou: 1 arquivo ainda não tinha sido convertido.\n\n"
                                             "Colocar de volta na fila e continuar?"),
                                          tr("O último lote não terminou: {0} arquivos ainda não tinham sido "
                                             "convertidos.\n\nColocar de volta na fila e continuar?")))
        if ask == QMessageBox.Yes:
            self.add_paths(pending)
            if not self.act_auto.isChecked():
                self.convert_queue(False)

    def _update_progress(self) -> None:
        self._save_pending()
        if getattr(self, "mode", "complete") == "simple" and hasattr(self, "simple"):
            self.simple.refresh()
        self._update_steps()
        if hasattr(self, "act_cancel"):
            self.act_cancel.setEnabled(any(x.busy for x in self.entries.values()))
        total = len(self.entries)
        pending = sum(1 for e in self.entries.values() if e.busy)
        queued = sum(1 for e in self.entries.values() if e.queued and not e.busy)
        if queued and not pending:
            self.progress.setVisible(False)
            done = sum(1 for e in self.entries.values() if e.result is not None and not e.busy)
            self.statusBar().showMessage(plural(queued, tr("1 arquivo na fila — clique em “Converter”"),
                                                tr("{0} arquivos na fila — clique em “Converter”"))
                                         + (plural(done, tr(" • 1 pronto"), tr(" • {0} prontos")) if done else ""))
            return
        if not pending and getattr(self, "_support_due", None):
            due, self._support_due = self._support_due, None
            QTimer.singleShot(1200, self, lambda: self.support(due))
        if pending:
            if not getattr(self, "_batch_running", False):
                import time

                self._batch_t0 = time.monotonic()
                self._batch_results = []
                self._batch_speed = ""
            self._batch_running = True
        elif getattr(self, "_batch_running", False):
            self._batch_running = False
            self._batch_speed = self._speed_of_batch()
            QTimer.singleShot(300, self, self._batch_finished)
        if pending:
            self.progress.setVisible(True)
            self.progress.setRange(0, max(total, 1))
            self.progress.setValue(total - pending)
            self.statusBar().showMessage(plural(pending, tr("Convertendo… (falta 1)"), tr("Convertendo… (faltam {0})")))
        else:
            self.progress.setVisible(False)
            errors = sum(1 for e in self.entries.values() if e.error)
            fixes = sum(e.result.fix_report.total for e in self.entries.values()
                        if e.result and e.result.fix_report)
            waiting = sum(1 for e in self.entries.values() if waiting_decision(e))
            ready = total - errors - waiting
            msg = tr("1 documento pronto") if ready == 1 else tr("{0} documentos prontos").format(num(ready))
            if waiting:
                msg += tr(', {0} esperando sua decisão (alerta de manipulação da IA)').format(waiting)
            if errors:
                msg += tr(', {0} com erro').format(errors)
            if fixes:
                msg += plural(fixes, tr(" • 1 caractere corrigido"), tr(" • {0} caracteres corrigidos"))
            anon = sum(e.result.anon_report.total for e in self.entries.values()
                       if e.result and e.result.anon_report)
            if any(e.result and e.result.anon_report is not None for e in self.entries.values()):
                msg += plural(anon, tr(" • anonimizado: 1 dado trocado — revise o arquivo antes de qualquer uso (o Markinho não se responsabiliza por falhas)"),
                              tr(" • anonimizado: {0} dados trocados — revise o arquivo antes de qualquer uso (o Markinho não se responsabiliza por falhas)"))
            if getattr(self, "_batch_speed", ""):
                msg += " • " + self._batch_speed
            if total == 1 and getattr(self, "_sample_key", None) in self.entries and not errors:
                msg += " • " + self._sample_hint()      # só o exemplo aberto: a dica continua à vista
            self.statusBar().showMessage(msg if total else tr("Pronto"))

    def _speed_of_batch(self) -> str:
        """“12 páginas em 6,1 s (2,0 páginas/s)” do lote que acabou: páginas ÷ tempo de relógio (em paralelo
        conta uma vez). Vazio se não houve páginas (Word, planilha…) ou se não deu para medir."""
        import time

        from .report import batch_speed_text

        t0 = getattr(self, "_batch_t0", None)
        results = getattr(self, "_batch_results", [])
        self._batch_results = []
        if t0 is None or not results:
            return ""
        return batch_speed_text(results, time.monotonic() - t0)

    def _batch_finished(self) -> None:
        """Lote terminou: se algum arquivo espera a decisão do alerta de IA, mostra quem ficou pronto e quem
        depende do usuário (com um arquivo só, a faixa vermelha basta)."""
        if any(x.busy for x in self.entries.values()):
            return
        waiting = [k for k, x in self.entries.items() if waiting_decision(x)]
        if not waiting or len(self.entries) < 2:
            return
        from .gui_tools import batch_alert_message

        def name(k):
            return Path(k).name if not k.startswith("<") else tr("Documento novo (não salvo)")

        ok = [name(k) for k, x in self.entries.items() if x.result is not None and not x.error and k not in waiting]
        errors = [name(k) for k, x in self.entries.items() if x.error]
        red = [name(k) for k in waiting if waiting_red(self.entries[k])]
        yellow = [name(k) for k in waiting if not waiting_red(self.entries[k])]
        box = QMessageBox(QMessageBox.Warning, tr("Markinho"), batch_alert_message(ok, red, errors, yellow),
                          parent=self)
        go = box.addButton(tr("Decidir agora"), QMessageBox.AcceptRole)
        box.addButton(tr("Depois"), QMessageBox.RejectRole)
        box.setDefaultButton(go)

        def done(_r=None):
            if box.clickedButton() is go and (item := self._find(waiting[0])) is not None:
                self.list.setCurrentItem(item)
                self._show_item(item)
                if not self._no_popup:
                    QTimer.singleShot(0, self, lambda p=waiting[0]: self.open_decisions(p))
        box.finished.connect(done)
        self._batch_box = box
        box.open()

    # ---------------- correção de caracteres ----------------
    def _refix_all(self) -> None:
        fix = self.panel.fix_options()
        out = self.panel.output_options()
        for path, e in self.entries.items():
            if e.result is None or e.busy or e.result.engine == "editor":
                continue
            finalize_result(e.result, fix, self._out_for(e, out))
            if not e.edited:
                e.text = e.result.markdown
            item = self._find(path)
            if item:
                self._decorate(item)
        self._show_item(self.list.currentItem())
        self._update_progress()

    def _fix_link(self, url) -> None:
        if url.toString() == "#aplicar":
            fix = self.panel.fix_options() or FixOptions()
            text, rep = fix_text(self.editor.toPlainText(), fix)
            self.editor.setPlainText(text)
            self.statusBar().showMessage(plural(rep.total, tr("1 correção aplicada ao texto editado."),
                                                tr("{0} correções aplicadas ao texto editado.")), 5000)
            self._refresh_views()

    # ---------------- exibição ----------------
    def _current(self) -> Entry | None:
        item = self.list.currentItem()
        return self.entries.get(item.data(ROLE_PATH)) if item else None

    def _toggle_compare(self, on: bool) -> None:
        self.original.setVisible(on)
        self.space_btn.setVisible(on)
        self.follow_cb.setVisible(on)
        self.settings.setValue("compare", on)
        if on:
            self._load_original()
            # tela estreita (ex.: notebook 1366): abre já com mais espaço; “Mostrar painéis” volta
            if self.centralWidget().width() < 1000 and not self.space_btn.isChecked():
                self.space_btn.setChecked(True)
            QTimer.singleShot(0, self._split_half)       # depois de a janela se ajustar
            QTimer.singleShot(200, self._sync_to_original)
        elif self.space_btn.isChecked():
            self.space_btn.setChecked(False)

    def text_zoom(self, step: int | None) -> None:
        """Aumenta/diminui o texto do Markdown e da visualização (step None = só aplicar o guardado,
        0 = voltar ao normal)."""
        level = int(self.settings.value("ui/text_zoom", 0))
        if step == 0:
            level = 0
        elif step:
            level = max(-4, min(level + step, 12))
        self.settings.setValue("ui/text_zoom", level)
        for w in (self.editor, self.preview):
            f = w.font()
            f.setPointSizeF(max(6.0, self._base_pt[id(w)] * (1.1 ** level)))
            w.setFont(f)
        if step is not None:
            self.statusBar().showMessage(tr('Tamanho do texto: {0:.0f}%').format(100 * 1.1 ** level), 2000)

    def _toggle_follow(self, on: bool) -> None:
        self.settings.setValue("ui/follow", on)
        if on:
            self._syncing = False
            self._sync_to_original()          # alinha na hora: o PDF vai para a página do texto à vista
            self.statusBar().showMessage(tr("Rolar junto ligado: o original foi alinhado à página do texto."), 3000)

    def _split_half(self) -> None:
        w = max(self.compare_split.width(), 400)
        self.compare_split.setSizes([w // 2, w - w // 2])

    def _toggle_space(self, on: bool) -> None:
        self._left.setVisible(not on)
        if hasattr(self, "_dock"):
            self._dock.setVisible(not on)
        self.space_btn.setText(tr("Mostrar painéis") if on else tr("Mais espaço"))
        QTimer.singleShot(0, self._split_half)

    # ---------------- leitura acompanhada (texto ↔ páginas do original) ----------------
    def _sync_widgets(self):
        w = self.tabs.currentWidget()
        return w if w in (self.editor, self.preview) else None

    def _page_positions(self, widget):
        from .pagesync import page_positions

        e = self._current()
        if e is None or e.result is None or not e.result.page_starts:
            return []
        text = widget.toPlainText()
        key = (id(e), id(widget), len(text), hash(text[:200]))
        if getattr(self, "_pos_cache_key", None) != key:
            self._pos_cache_key = key
            self._pos_cache = page_positions(e.result.page_starts, text)
        return self._pos_cache

    def _sync_to_original(self) -> None:
        """Texto rolou: leva o original à página do trecho que está no topo."""
        if getattr(self, "_syncing", False) or not self.original.isVisible() or not self.original.is_pdf() \
                or not self.follow_cb.isChecked():
            return
        widget = self._sync_widgets()
        if widget is None:
            return
        from PySide6.QtCore import QPoint

        from .pagesync import page_at

        page = page_at(self._page_positions(widget), widget.cursorForPosition(QPoint(4, widget.fontMetrics().height())).position())
        if page:
            self._syncing = True
            self.original.go_to_page(page)
            QTimer.singleShot(250, self, lambda: setattr(self, "_syncing", False))

    def _sync_from_original(self, page: int) -> None:
        """PDF rolou: leva o texto ao começo da página que está à vista."""
        if getattr(self, "_syncing", False) or not self.follow_cb.isChecked():
            return
        widget = self._sync_widgets()
        if widget is None:
            return
        from .pagesync import page_at, position_of

        positions = self._page_positions(widget)
        from PySide6.QtCore import QPoint

        if page_at(positions, widget.cursorForPosition(QPoint(4, widget.fontMetrics().height())).position()) == page:
            return
        pos = position_of(positions, page)
        if pos is None:
            return
        self._syncing = True
        scroll_text_to(widget, pos)
        QTimer.singleShot(250, self, lambda: setattr(self, "_syncing", False))

    def _load_original(self) -> None:
        if not self.original.isVisible():
            return
        e = self._current()
        if e is None:
            self.original.show_message(tr("Selecione um arquivo da lista."))
        else:
            self.original.load(e.path if not e.path.startswith("<") else "")

    def _show_item(self, item: QListWidgetItem | None, *_):
        if hasattr(self, "central"):
            self.central.schedule()
        self._load_original()
        self.editor.setExtraSelections([])     # marca amarela de um alerta não passa para outro documento
        self._loading = True
        e = self.entries.get(item.data(ROLE_PATH)) if item else None
        if e is None:
            self.editor.clear()
            self.info.setText(tr("Nenhum arquivo selecionado"))
            self.info.setToolTip("")
        elif e.queued and not e.busy:
            self.editor.clear()
            self.info.setText(tr('Na fila: <b>{0}</b>. Clique em <b>Converter</b> (F5) quando terminar de adicionar arquivos.').format(html.escape(Path(e.path).name)))
        elif e.busy:
            self.editor.clear()
            if e.partial:                        # prévia das páginas já lidas
                self.editor.setPlainText(self.PARTIAL_HEADER + "".join(
                    f"\n\n<!-- página {p} -->\n\n{t}" for p, t in e.partial))
            self.info.setText(tr('Convertendo {0}… (prévia: o texto final aparece ao terminar)').format(Path(e.path).name))
        elif e.error:
            self.editor.clear()
            self.info.setText("<span style='color:#c0392b'>⚠ " + html.escape(e.error).replace("\n", "<br>") + "</span>")
        else:
            self.editor.setPlainText(e.text)
            if e.result.engine != "editor" and self.tabs.currentWidget() is self.fixes:
                self.tabs.setCurrentWidget(self.preview)
            where = Path(e.path).name if not e.path.startswith("<") else tr("Documento novo (não salvo)")
            self.info.setText(f"<b>{html.escape(where)}</b>  •  {html.escape(e.result.converter)}  •  "
                              + tr("{0} caracteres").format(num_br(len(e.text))) + (tr("  •  ✎ editado") if e.edited else ""))
            self.info.setToolTip(e.path if not e.path.startswith("<") else "")
        self.editor.setReadOnly(e is None or e.busy or e.queued or bool(e.error))
        self._update_review(e)
        self._loading = False
        self._refresh_views()
        self._update_buttons()

    def _refresh_outline(self) -> None:
        """Sumário com os títulos do texto; só aparece se ligado e se houver ao menos 2 títulos."""
        from .outline import headings

        heads = headings(self.editor.toPlainText())
        self.outline.clear()
        for level, title, line in heads:
            it = QListWidgetItem(("    " * (level - 1)) + title)
            it.setData(Qt.UserRole, line)
            it.setToolTip(title)
            if level == 1:
                f = it.font()
                f.setBold(True)
                it.setFont(f)
            self.outline.addItem(it)
        show = hasattr(self, "act_outline") and self.act_outline.isChecked() and len(heads) >= 2
        self.outline_box.setVisible(show)

    def _go_heading(self, item) -> None:
        line = item.data(Qt.UserRole)
        title = item.toolTip()
        if self.tabs.currentWidget() is self.preview:
            from PySide6.QtGui import QTextCursor

            self.preview.moveCursor(QTextCursor.Start)
            self.preview.find(title)
            return
        from PySide6.QtGui import QTextCursor

        block = self.editor.document().findBlockByNumber(int(line))
        cur = QTextCursor(block)
        self.editor.setTextCursor(cur)
        self.editor.verticalScrollBar().setValue(int(line))      # QPlainTextEdit rola em linhas
        self.editor.setFocus()

    def _editor_changed(self) -> None:
        if self._loading:
            return
        e = self._current()
        if e is not None and e.result is not None:
            e.text = self.editor.toPlainText()
            if not e.edited:
                e.edited = True
                self._decorate(self.list.currentItem())
            if e.result.engine == "editor":
                e.result.markdown = e.result.raw_markdown = e.text
            self._preview_timer()

    def _preview_timer(self):
        if not hasattr(self, "_ptimer"):
            self._ptimer = QTimer(self)
            self._ptimer.setSingleShot(True)
            self._ptimer.timeout.connect(self._refresh_views)
        self._ptimer.start(400)

    def _render_preview(self, view) -> None:
        """Texto formatado do documento atual (com as imagens em memória) — Completo e Simples."""
        e = self._current()
        view.assets = e.result.assets if e is not None and e.result is not None else {}
        text = self.editor.toPlainText()
        if "```" in text or "~~~" in text:          # código: colorido (Pygments)
            from .exporter import markdown_to_html

            dark = view.palette().color(QPalette.Base).lightness() < 128
            view.setHtml(markdown_to_html(text, highlight=True, dark=dark))
        else:
            view.setMarkdown(text)

    def _refresh_views(self) -> None:
        w = self.tabs.currentWidget()
        if getattr(self, "mode", "complete") == "simple" and hasattr(self, "simple"):
            self.simple.refresh()
        if w is self.preview:
            self._render_preview(self.preview)
        elif w is self.fixes:
            self.fixes.setHtml(self._fixes_html())

    def _fixes_html(self) -> str:
        e = self._current()
        css = ("<style>body{font-family:sans-serif} .del{background:#ffd7d5;color:#000;text-decoration:line-through}"
               ".ins{background:#ccf0d4;color:#000} td{vertical-align:top;padding:2px 8px;font-family:monospace;"
               "font-size:12px} .warn{color:#b9770e}</style>")
        if e is None or e.result is None:
            return css + tr("<p>Selecione um documento convertido.</p>")
        if e.result.engine == "editor":
            return css + (tr("<p>Documento escrito à mão.</p><p><a href='#aplicar'>Aplicar correção de "
                          "caracteres ao texto</a></p>"))
        rep = e.result.fix_report
        if rep is None:
            return css + (tr("<p>A correção de caracteres está <b>desligada</b>. Ative-a no painel "
                          "<i>Configurações</i> para ver e aplicar correções.</p>"))
        out = [css]
        if e.edited:
            out.append(tr("<p class='warn'>✎ O texto foi editado — as correções abaixo se referem ao texto "
                       "original convertido. <a href='#aplicar'>Aplicar correção ao texto editado</a></p>"))
        from .exporter import markdown_to_html
        out.append(markdown_to_html(rep.to_markdown()))
        # linhas alteradas (antes x depois)
        before = e.result.raw_markdown.splitlines()
        after = e.result.markdown.splitlines()
        rows = []
        sm = difflib.SequenceMatcher(None, before, after, autojunk=False)
        for tag, i1, i2, j1, j2 in sm.get_opcodes():
            if tag == "equal":
                continue
            for a, b in zip(before[i1:i2] + [""] * max(0, (j2 - j1) - (i2 - i1)),
                            after[j1:j2] + [""] * max(0, (i2 - i1) - (j2 - j1))):
                rows.append((i1 + 1, _inline_diff(a, b)))
                if len(rows) >= 300:
                    break
        if rows:
            out.append(tr("<h3>Linhas alteradas ({0})</h3>").format(f"{len(rows)}{'+' if len(rows) >= 300 else ''}")
                       + "<table cellspacing='0'>")
            for n, (a, b) in rows:
                out.append(f"<tr><td style='color:gray'>{n}</td><td>{a}</td></tr>"
                           f"<tr><td></td><td>{b}</td></tr><tr><td colspan=2><hr></td></tr>")
            out.append("</table>")
        return "".join(out)

    def _update_buttons(self) -> None:
        e = self._current()
        has_cur = e is not None and e.result is not None and not e.busy and not e.error and not waiting_decision(e)
        any_done = bool(self._done_entries())
        self.act_copy.setEnabled(has_cur)
        self.act_ai.setEnabled(has_cur)
        self.act_save.setEnabled(has_cur)
        self.act_save_all.setEnabled(any_done)
        self.act_merge.setEnabled(any_done)
        self.act_export.setEnabled(any_done)
        self.act_remove.setEnabled(bool(self.list.selectedItems()))
        self.act_clear.setEnabled(self.list.count() > 0)
        entries = list(self.entries.values())
        sel_done = any(not it.data(ROLE_PATH).startswith("<") and (x := self.entries.get(it.data(ROLE_PATH)))
                       and x.result is not None and not x.busy for it in self.list.selectedItems())
        self.act_convert.setEnabled(any((x.queued or x.error) and not x.busy for x in entries) or sel_done)
        self.act_cancel.setEnabled(any(x.busy for x in entries))
        # destaque azul no próximo passo: “Converter” se há fila; senão “Salvar”
        pending = any(x.queued and not x.busy for x in entries)
        self._update_steps(pending)
        self._set_primary(self.act_convert, pending)
        self._set_primary(self.act_save, not pending and self.act_save.isEnabled())
        if hasattr(self, "central"):
            self.central.schedule()

    def _update_steps(self, pending: bool | None = None) -> None:
        """Barra ① Adicionar → ② Converter → ③ Salvar e tela de boas-vindas com a lista vazia."""
        if not hasattr(self, "steps"):
            return
        entries = list(self.entries.values())
        if pending is None:
            pending = any(x.queued and not x.busy for x in entries)
        busy = any(x.busy for x in entries)
        done = any(x.result is not None and not x.busy for x in entries)
        step = 1 if not entries else 2 if (pending or busy or not done) else 3
        names = [tr("① Adicionar documentos"), tr("② Converter") + (tr(" (em andamento…)") if busy else ""),
                 tr("③ Salvar, copiar ou exportar")]
        # o que fazer agora, escrito; na etapa atual, o nome vira botão (clique = faz a etapa)
        hint = {1: tr("Solte arquivos na janela ou clique aqui para escolher"),
                2: tr("Os arquivos estão na fila: clique aqui para converter (ou aperte F5)") if not busy
                else tr("Aguarde: convertendo…"),
                3: tr("Pronto: clique aqui para salvar, ou use Copiar / Exportar na barra de cima")}[step]
        actions = {1: "add", 2: "convert", 3: "save"}
        from . import icons as _ic

        accent = ("#ffff00" if appearance.Look.load(self.settings).theme == "contrast"
                  else "#6ea8ff" if _ic.is_dark() else "#1565c0")
        parts = []
        for k, n in enumerate(names, 1):
            if k == step:
                box = f"<span style='color:{accent};font-weight:600;'>{n}</span>"
                if not (k == 2 and busy):
                    box = f"<a href='{actions[k]}' style='color:{accent};text-decoration:underline;'>{box}</a>"
                parts.append(box)
            elif k < step:
                parts.append(f"<span style='color:{_ic.semantic('ok')}'>✓ {n}</span>")
            else:
                parts.append(f"<span style='color:{_ic.muted_color()}'>{n}</span>")
        self.steps.setText("&nbsp;&nbsp;→&nbsp;&nbsp;".join(parts)
                           + f"<br><span style='color:palette(window-text);font-size:12px;'>{hint}</span>")
        self.steps.setToolTip(hint)
        self.center_stack.setCurrentIndex(0 if not entries else 1)

    def _step_clicked(self, what: str) -> None:
        """Clique na etapa atual da barra ① → ② → ③."""
        if what == "add":
            self.add_files_dialog()
        elif what == "convert":
            self.convert_queue(False)
        elif what == "save":
            done = self._done_entries()
            (self.save_all if len(done) > 1 else self.save_current)()

    def _style_primary(self, theme: str) -> None:
        bg, fg, hover = appearance.primary_colors(theme)
        self._primary_fg = fg
        self._toolbar.setStyleSheet(
            f"QToolButton#primaryButton:enabled {{ background: {bg}; color: {fg}; border-radius: 6px;"
            f" padding: 3px 10px; font-weight: 600; }}"
            f"QToolButton#primaryButton:enabled:hover {{ background: {hover}; }}")
        from . import icons

        for act, name in self._icon_names.items():
            w_ = self._toolbar.widgetForAction(act)
            on = w_ is not None and w_.objectName() == "primaryButton"
            act.setIcon(icons.icon(name, fg) if on else icons.icon(name))

    def _set_primary(self, act, on: bool) -> None:
        w_ = self._toolbar.widgetForAction(act) if hasattr(self, "_toolbar") else None
        if w_ is None or (w_.objectName() == "primaryButton") == on:
            return
        w_.setObjectName("primaryButton" if on else "")
        name = getattr(self, "_icon_names", {}).get(act)
        if name:                                  # no botão de destaque o ícone tem a cor do texto dele
            from . import icons

            act.setIcon(icons.icon(name, getattr(self, "_primary_fg", "#ffffff")) if on else icons.icon(name))
        w_.style().unpolish(w_)
        w_.style().polish(w_)

    def resizeEvent(self, ev) -> None:
        """Janela estreita: botões secundários só com ícone (nenhum botão some atrás do “»”)."""
        super().resizeEvent(ev)
        if hasattr(self, "_toolbar"):
            narrow = self.width() < 1250
            for act in self._secondary:
                w_ = self._toolbar.widgetForAction(act)
                if w_ is not None:
                    w_.setToolButtonStyle(Qt.ToolButtonIconOnly if narrow else Qt.ToolButtonTextBesideIcon)

    def _done_entries(self) -> list[Entry]:
        out = []
        for i in range(self.list.count()):
            e = self.entries[self.list.item(i).data(ROLE_PATH)]
            if e.result is not None and not e.busy and not e.error and not waiting_decision(e):
                out.append(e)
        return out

    # ---------------- ações ----------------
    def remove_selected(self) -> None:
        for item in self.list.selectedItems():
            key = item.data(ROLE_PATH)
            self.entries.pop(key, None)
            self.gen.pop(key, None)
            self.list.takeItem(self.list.row(item))
        self._show_item(self.list.currentItem())
        self._update_progress()

    def clear_all(self) -> None:
        self.list.clear()
        self.entries.clear()
        self.gen.clear()
        self._show_item(None)
        self._update_progress()

    def _selected_text(self) -> str:
        """Trecho selecionado no Markdown ou na Visualização ("" se nada estiver selecionado)."""
        for w in (self.editor, getattr(self, "preview", None)):
            try:
                if w is not None and (w is self.editor or w.isVisible()) and w.textCursor().hasSelection():
                    return w.textCursor().selectedText().replace("\u2029", "\n").replace("\u2028", "\n")
            except AttributeError:
                continue
        return ""

    def _blocked(self, e=None) -> bool:
        """Documento pendente (alerta vermelho ou item amarelo sem decisão): nada sai da janela até a pessoa
        decidir. Abre o popup; decidido tudo, a ação continua."""
        e = e if e is not None else self._current()
        if e is None or not waiting_decision(e):
            return False
        if not getattr(self, "_no_popup", False):
            self.open_decisions(e.path)
        if waiting_red(e):
            self.statusBar().showMessage(tr("Decida antes sobre o alerta de manipulação da IA (faixa vermelha): "
                                            "a conversão deste arquivo só continua com a sua autorização."), 6000)
            return True
        if waiting_decision(e):
            self.statusBar().showMessage(tr("Documento pendente: decida os itens do aviso antes de salvar ou "
                                            "copiar."), 6000)
            return True
        return False

    # ---------------- decisões pendentes (popup) ----------------
    def _current_modes(self, e) -> dict[str, str]:
        from .decisoes import modes_of

        return modes_of(self._out_for(e, e.result.output or self.panel.output_options()))

    def open_decisions(self, path: str) -> bool:
        """O popup com tudo o que o documento pede. Devolve True se ficou tudo decidido."""
        e = self.entries.get(path)
        if e is None or e.result is None or not waiting_decision(e) or getattr(self, "_decisions_open", False):
            return False
        from .decisoes import TABLE, confirm, pending
        from .gui_tools import DecisionDialog

        self._decisions_open = True
        try:
            dlg = DecisionDialog(e.result, self._current_modes(e), self, red=waiting_red(e),
                                 on_review_struck=lambda parent: self.review_struck())
            if not dlg.exec():
                return False
            red = dlg.red()
            if red is not None:
                self.decide_injection(red)
            chosen = dlg.choices()
            e.choices = {**(e.choices or {}), **{k: v for k, v in chosen.items() if TABLE[k].field}}
            for kind in dlg.remember():                  # “usar sempre esta escolha”
                self.settings.setValue(f"out/ask_{kind}", False)
                if TABLE[kind].field:
                    self.settings.setValue(f"out/{TABLE[kind].field}", chosen[kind])
                if kind == "struck":
                    self.panel.struck.setCurrentIndex(max(0, self.panel.struck.findData(chosen[kind])))
            confirm(e.result, [k for k in pending(e.result) if k in chosen])
            if not e.edited:
                finalize_result(e.result, e.result.fix, self._out_for(e, e.result.output or self.panel.output_options()))
                e.text = e.result.markdown
            self._after_update(e.path)
            self._show_item(self.list.currentItem())
            ok = not waiting_decision(e)
            if ok:
                self.statusBar().showMessage(tr("Decidido: o documento está liberado para salvar e copiar."), 6000)
            return ok
        finally:
            self._decisions_open = False

    def _alert_entry(self):
        e = self._current()
        if e is None or e.result is None or e.busy or e.error or e.result.injection is None:
            return None
        return e

    # ---------------- texto riscado ----------------
    @staticmethod
    def _out_for(e, out):
        """As opções de saída com as escolhas feitas para este arquivo (popup, faixa do riscado)."""
        import dataclasses

        from .decisoes import fields_for

        if e is None:
            return out
        out = dataclasses.replace(out, **fields_for(e.choices))
        if e.struck_items is not None:
            out = dataclasses.replace(out, struck_items=dict(e.struck_items))
        return out

    def _struck_choice(self, e) -> tuple[str, dict]:
        out = self._out_for(e, getattr(getattr(e, "result", None), "output", None) or self.panel.output_options())
        return out.struck, dict(out.struck_items or {})

    def _apply_struck(self, e, mode: str, per_item: dict) -> None:
        if e.edited:
            self.statusBar().showMessage(tr("O texto foi editado: a escolha do riscado vale ao converter de novo."), 6000)
            return
        e.choices = {**(e.choices or {}), "struck": mode}
        e.struck_items = dict(per_item)
        from .decisoes import confirm

        confirm(e.result, ["struck"])                 # escolher na faixa é decidir
        finalize_result(e.result, e.result.fix, self._out_for(e, e.result.output or self.panel.output_options()))
        e.text = e.result.markdown
        self._after_update(e.path)
        self._show_item(self.list.currentItem())

    def choose_struck(self, mode: str) -> None:
        e = self._current()
        if e is None or e.result is None or e.busy:
            return
        from .riscado import mode_label

        self._apply_struck(e, mode, {})
        self.statusBar().showMessage(tr("Trechos riscados: {0}.").format(mode_label(mode)), 5000)

    def review_struck(self) -> None:
        e = self._current()
        if e is None or e.result is None or e.busy or not e.result.struck:
            return
        from .gui_tools import StruckReviewDialog

        mode, per_item = self._struck_choice(e)
        items = list(e.result.struck)
        dlg = StruckReviewDialog(items, mode, per_item, on_find=self._find_struck, parent=self)
        if dlg.exec():
            self._apply_struck(e, mode, dlg.choices())

    def _find_struck(self, it) -> None:
        """Marca o trecho riscado no texto (no Simples, na Visualização)."""
        e = self._current()
        if e is None:
            return
        pos = e.text.find(it.text)
        if pos < 0:
            if it.page:
                self.open_original_at(it.page)
            return
        if self.mode == "simple":
            self._mark_in_preview(self.simple.preview, it.text)
        else:
            self.tabs.setCurrentWidget(self.editor)
            self._mark_in_editor(pos, pos + len(it.text))

    def decide_injection(self, choice: str) -> None:
        """Tirar os trechos suspeitos (os não ignorados), ignorar todos os alertas ou rever os alertas do
        documento aberto (a decisão fica lembrada para este arquivo)."""
        from .injection import decide, remaining, remember_decision, review, strip

        e = self._alert_entry()
        if e is None:
            return
        remember = not e.path.startswith("<")
        if choice == "review":
            if e.edited:                       # texto mexido: só volta a perguntar, sem refazer o texto
                e.result.injection_decision = None
                e.result.injection_ignored = set()
                from .injection import forget_decision

                if remember and Path(e.result.source).is_file():
                    forget_decision(Path(e.result.source))
            else:
                review(e.result, forget=remember)
                e.text = e.result.markdown
            self._after_update(e.path)
            self.statusBar().showMessage(tr("Alertas de volta: decida de novo."), 5000)
            return
        if e.edited:                           # o usuário já mexeu no texto: aplica sobre o que está na tela
            e.result.injection_decision = choice
            if choice == "strip":
                e.text = strip(e.text, remaining(e.result.injection, e.result.injection_ignored))
            src = e.result.source
            if remember and src and Path(src).is_file():
                remember_decision(Path(src), choice, e.result.injection_ignored)
        else:
            decide(e.result, choice, remember=remember)
            e.text = e.result.markdown
        self._after_update(e.path)
        self.statusBar().showMessage(tr("Trechos suspeitos tirados. A conversão continua.") if choice == "strip"
                                     else tr("Alertas ignorados com a sua autorização. A conversão continua."), 5000)

    ALERT_MARK = "#ffe066"         # amarelo do trecho marcado (texto escuro por cima, nos dois temas)

    def show_alert(self, f) -> bool:
        """Marca no texto o trecho de um alerta e rola até ele (no Simples, na Visualização). Se o trecho não
        aparece igual no texto (disfarçado, em base64), vai para a página dele e avisa."""
        from .injection import locate

        e = self._alert_entry()
        if e is None:
            return False
        span = locate(e.text, f)
        if self.mode == "simple":
            ok = span is not None and self._mark_in_preview(self.simple.preview, e.text[span[0]:span[1]])
        elif span is not None:
            self.tabs.setCurrentWidget(self.editor)
            ok = self._mark_in_editor(*span)
        else:
            ok = False
        if ok:
            self.statusBar().showMessage(tr("Trecho do alerta marcado em amarelo no texto."), 6000)
            return True
        if f.page:
            self.open_original_at(f.page)
        self.statusBar().showMessage(
            tr("Este trecho não aparece igual no texto (está disfarçado ou codificado): veja na página {0} do "
               "original.").format(f.page) if f.page else
            tr("Este trecho não aparece igual no texto (está disfarçado ou codificado)."), 8000)
        return False

    def _mark_in_editor(self, start: int, end: int) -> bool:
        from PySide6.QtGui import QColor, QTextCharFormat, QTextCursor
        from PySide6.QtWidgets import QTextEdit

        doc = self.editor.document()
        if end > doc.characterCount():
            return False
        cur = QTextCursor(doc)
        cur.setPosition(start)
        cur.setPosition(end, QTextCursor.KeepAnchor)
        sel = QTextEdit.ExtraSelection()
        fmt = QTextCharFormat()
        fmt.setBackground(QColor(self.ALERT_MARK))
        fmt.setForeground(QColor("#1a1a1a"))
        sel.format, sel.cursor = fmt, cur
        self.editor.setExtraSelections([sel])
        show = QTextCursor(doc)
        show.setPosition(start)
        self.editor.setTextCursor(show)
        self.editor.centerCursor()
        return True

    def _mark_in_preview(self, browser, source: str) -> bool:
        """Na Visualização o texto já está formatado: procura as mesmas palavras, sem os sinais do Markdown."""
        import re as _re

        from PySide6.QtCore import QRegularExpression
        from PySide6.QtGui import QColor, QTextCharFormat
        from PySide6.QtWidgets import QTextEdit

        words = _re.findall(r"\w+", source)[:40]
        if not words:
            return False
        rx = QRegularExpression(r"\W+".join(_re.escape(w) for w in words),
                                QRegularExpression.CaseInsensitiveOption | QRegularExpression.UseUnicodePropertiesOption)
        cur = browser.document().find(rx)
        if cur.isNull():
            return False
        sel = QTextEdit.ExtraSelection()
        fmt = QTextCharFormat()
        fmt.setBackground(QColor(self.ALERT_MARK))
        fmt.setForeground(QColor("#1a1a1a"))
        sel.format, sel.cursor = fmt, cur
        browser.setExtraSelections([sel])
        browser.setTextCursor(cur)
        browser.ensureCursorVisible()
        return True

    def open_original_at(self, page: int) -> None:
        """Abre o original ao lado, na página pedida (no Simples, passa para o Completo)."""
        if self.mode == "simple":
            self.set_mode("complete")
        self._go_review_page(f"page:{page}")

    def ignore_alert(self, key: str) -> None:
        """“Ignorar este alerta”: o trecho fica; ignorados todos, a conversão continua."""
        from .injection import ignore_alert, needs_decision

        e = self._alert_entry()
        if e is None:
            return
        if e.edited:
            ign = e.result.injection_ignored
            from .injection import alert_groups, finding_key, pending_groups

            for g in alert_groups(e.result.injection):
                if finding_key(g[0]) == key:
                    ign.update(finding_key(f) for f in g)
            if not pending_groups(e.result) and e.result.injection_decision is None:
                self.decide_injection("keep")
                return
        else:
            ignore_alert(e.result, key, remember=not e.path.startswith("<"))
            e.text = e.result.markdown
        self._after_update(e.path)
        self.statusBar().showMessage(tr("Alerta ignorado: o trecho fica.") if needs_decision(e.result)
                                     else tr("Todos os alertas ignorados. A conversão continua."), 5000)

    def copy_current(self) -> None:
        if self._blocked():
            return
        part = self._selected_text()
        QGuiApplication.clipboard().setText(part or self.editor.toPlainText())
        self.statusBar().showMessage(tr("Trecho selecionado copiado.") if part
                                     else tr("Markdown copiado para a área de transferência."), 3000)

    @staticmethod
    def _stem(e: Entry) -> str:
        return e.result.source.stem if e.result else Path(e.path).stem

    def _src_dir(self, e: Entry) -> str:
        return str(Path(e.path).parent) if not e.path.startswith("<") else str(Path.home())

    def _context(self, e: Entry):
        from .naming import NameContext

        title = (e.result.metadata.get("title") if e.result else "") or (e.result.title if e.result else "")
        src = e.result.source if e.result else Path(e.path)
        return NameContext.from_result(src, title=title, engine=e.result.engine if e.result else "", custom=e.custom)

    def _contexts(self, entries: list[Entry]) -> list:
        return [self._context(e) for e in entries]

    def _source_clash(self, target) -> str:
        """Mensagem se `target` for um dos arquivos de entrada da fila (gravar por cima destruiria o original)."""
        from .errors import CodedError
        from .safety import refuse_same_file

        for e in self.entries.values():
            if e.path.startswith("<"):
                continue
            try:
                refuse_same_file(e.path, target)
            except CodedError as exc:
                return str(exc)
        return ""

    def save_current(self) -> None:
        from .naming import render

        e = self._current()
        if e is None or e.result is None or self._blocked(e):
            return
        opts = saved_naming(self.settings)
        row = max(0, self.list.row(self.list.currentItem()))     # {n} = posição na lista
        start = Path(recall_dir(self.settings, "save", self._src_dir(e))) / (render(self._context(e), row, opts) + opts.ext)
        target, _ = QFileDialog.getSaveFileName(self, tr("Salvar Markdown"), str(start),
                                                tr("Markdown (*.md *.markdown);;Texto (*.txt);;Todos (*)"))
        if target and (clash := self._source_clash(target)):
            QMessageBox.warning(self, tr("Salvar Markdown"), clash)
            return
        if target:
            if self._write(Path(target), e.text, e.result.assets, anon_report=e.result.anon_report):
                remember_dir(self.settings, target, "save")
                self.settings.setValue("out_dir", str(Path(target).parent))
                self.statusBar().showMessage(tr('Salvo em {0}').format(target), 5000)

    def save_all(self) -> None:
        from .naming import plan

        entries = self._done_entries()
        dlg = SaveAllDialog(self, self.settings, self._contexts(entries))
        if dlg.exec() != QDialog.Accepted:
            return
        folder = Path(dlg.folder.text())
        folder.mkdir(parents=True, exist_ok=True)
        planned = plan(self._contexts(entries), dlg.naming.options(), folder)
        from . import batch

        manifest = batch.Manifest(folder) if batch.enabled(self.settings) else None
        written = skipped = 0
        for e, p in zip(entries, planned):
            src = Path(e.path)
            sha = batch.file_hash(src) if manifest is not None and src.is_file() else ""
            reserved = manifest.output_name(src, "janela") if sha else None
            target = folder / reserved if reserved else p.path   # salvando de novo: mesmo arquivo, sem _2
            if p.action == "skip" and not reserved:
                skipped += 1
                continue
            if self._source_clash(target):                  # nunca por cima de um original
                skipped += 1
                continue
            if sha:
                manifest.start(src, sha, "janela", target.name)
            if self._write(target, e.text, e.result.assets, anon_report=e.result.anon_report):
                written += 1
                if sha:
                    manifest.finish(src, True)
        if manifest is not None:
            manifest.close()                       # terminou: não fica registro nenhum
        msg = plural(written, tr("1 arquivo salvo em:\n{1}"), tr("{0} arquivos salvos em:\n{1}")).replace("{1}", str(folder))
        if skipped:
            msg += plural(skipped, tr("\n\n1 pulado porque já existia."), tr("\n\n{0} pulados porque já existiam."))
        QMessageBox.information(self, tr("Markinho"), msg)

    @staticmethod
    def _all_assets(entries: list[Entry]) -> dict[str, bytes]:
        files: dict[str, bytes] = {}
        for e in entries:
            if e.result:
                files.update(e.result.assets)
        return files

    def _merged_text(self, entries: list[Entry]) -> str:
        return "\n\n---\n\n".join(
            f"<!-- Fonte: {self._stem(e)} -->\n\n{e.text.strip()}" for e in entries) + "\n"

    def save_merged(self) -> None:
        entries = self._done_entries()
        start = Path(recall_dir(self.settings, "save")) / "documentos.md"
        target, _ = QFileDialog.getSaveFileName(self, tr("Salvar Markdown combinado"), str(start), tr("Markdown (*.md)"))
        if target:
            remember_dir(self.settings, target, "save")
        if target and self._write(Path(target), self._merged_text(entries), self._all_assets(entries), rename=False):
            self.statusBar().showMessage(tr("{0} documentos combinados em {1}").format(num(len(entries)), target), 5000)

    def export_dialog(self) -> None:
        cur = self._current()
        n_cur = 1 if cur is not None and cur.result is not None and not cur.busy and not cur.error \
            and not waiting_decision(cur) else 0
        entries = self._done_entries()
        dlg = ExportDialog(self, self.settings, n_cur, len(entries), self._contexts(entries))
        if dlg.exec() != QDialog.Accepted:
            return
        fid, backend, opts, scope = dlg.values()
        fmt = FORMATS_BY_ID[fid]
        out_dir = recall_dir(self.settings, "export")
        jobs: list[tuple[str, Path, str | None, dict, dict]] = []   # (markdown, destino, pasta base, imagens, extras)
        if scope == 1:
            folder = QFileDialog.getExistingDirectory(self, tr("Pasta de destino"), out_dir)
            if not folder:
                return
            remember_dir(self.settings, folder, "export")
            from .naming import plan

            dlg.naming.set_target(folder, fmt.ext)
            for e, p in zip(entries, plan(self._contexts(entries), dlg.naming.options(), Path(folder), fmt.ext)):
                if p.action == "skip":
                    continue
                jobs.append((e.text, p.path, self._src_dir(e), e.result.assets,
                             {"source": e.result.source.name, "metadata": e.result.metadata}))
        else:
            if scope == 0:
                md, stem, base, files = cur.text, self._stem(cur), self._src_dir(cur), cur.result.assets
            else:
                md, stem, base, files = self._merged_text(entries), "documentos", None, self._all_assets(entries)
            start = str(Path(out_dir) / (stem + fmt.ext))
            target, _ = QFileDialog.getSaveFileName(self, tr('Exportar como {0}').format(fmt.label), start, f"{fmt.label} (*{fmt.ext})")
            if not target:
                return
            if not target.lower().endswith(fmt.ext):
                target += fmt.ext
            remember_dir(self.settings, target, "export")
            extra = ({"source": cur.result.source.name, "metadata": cur.result.metadata} if scope == 0
                     else {"source": "documentos"})
            jobs.append((md, Path(target), base, files, extra))

        QApplication.setOverrideCursor(Qt.WaitCursor)
        errors, used = [], ""
        import tempfile

        try:
            for md, target, base, files, extra in jobs:
                try:
                    if clash := self._source_clash(target):
                        raise RuntimeError(clash)
                    with tempfile.TemporaryDirectory(prefix="markinho_exp_") as tmp:
                        # as imagens extraídas ficam em memória: grava numa pasta temporária para o exportador
                        if files and write_assets(md, files, Path(tmp)):
                            base = tmp
                        partial = target.with_name(f".~{target.stem}{target.suffix}")   # nunca fica pela metade
                        try:
                            used = export(md, partial, fid, {**opts, **extra}, backend, base_dir=base)
                            os.replace(partial, target)
                        finally:
                            partial.unlink(missing_ok=True)
                except Exception as exc:  # noqa: BLE001
                    errors.append(f"{target.name}: {exc}")
        finally:
            QApplication.restoreOverrideCursor()
        ok = len(jobs) - len(errors)
        if errors:
            QMessageBox.warning(self, tr("Exportar"), plural(ok, tr("1 exportado, {1} com erro:\n\n"), tr("{0} exportados, {1} com erro:\n\n")).replace("{1}", str(len(errors))) + "\n".join(errors[:10]))
        else:
            via = "Pandoc" if used == "pandoc" else tr("exportador nativo")
            self.statusBar().showMessage(plural(ok, tr("1 arquivo exportado como {1} via {2} → {3}"),
                                                tr("{0} arquivos exportados como {1} via {2} → {3}"))
                                         .replace("{1}", fmt.label).replace("{2}", via)
                                         .replace("{3}", str(jobs[0][1] if ok == 1 else jobs[0][1].parent)), 8000)
            if ok >= 1:
                box = QMessageBox(self)
                box.setWindowTitle(tr("Exportado"))
                box.setText(plural(ok, tr("1 arquivo exportado como {1}."), tr("{0} arquivos exportados como {1}."))
                            .replace("{1}", fmt.label))
                b_here = box.addButton(tr("Ver aqui"), QMessageBox.AcceptRole)
                b_app = box.addButton(tr("Abrir no aplicativo padrão"), QMessageBox.ActionRole)
                box.addButton(tr("Fechar"), QMessageBox.RejectRole)
                box.exec()
                first = jobs[0][1]
                if box.clickedButton() is b_here:
                    FileViewerDialog(self, first).exec()
                elif box.clickedButton() is b_app:
                    from PySide6.QtCore import QUrl
                    from PySide6.QtGui import QDesktopServices

                    QDesktopServices.openUrl(QUrl.fromLocalFile(str(first)))

    def _write(self, path: Path, text: str, assets: dict[str, bytes] | None = None, rename: bool = True,
               anon_report=None) -> bool:
        from .naming import rename_assets

        try:
            if assets and rename:
                # a pasta de imagens acompanha o nome do arquivo: <nome>_assets/
                text, assets = rename_assets(text, assets, path.stem)
            from .batch import atomic_write

            atomic_write(path, text)          # nunca fica um arquivo pela metade
            if assets:
                write_assets(text, assets, path.parent)
            if anon_report is not None:
                from .quick import anon_options

                if anon_options(self.settings).save_mapping:
                    from .anonymize import write_mapping

                    write_mapping(path, anon_report)      # “<nome>.correspondencia.csv”, ao lado
            return True
        except OSError as exc:
            QMessageBox.critical(self, tr("Erro ao salvar"), tr('Não foi possível salvar {0}:\n{1}').format(path, os_reason(exc)))
            return False

    # ---------------- configurações mudaram ----------------
    def _converted_files(self) -> list[str]:
        return [k for k, e in self.entries.items() if not k.startswith("<") and e.result is not None and not e.busy]

    def _settings_changed(self) -> None:
        """Motor, modo ou opções mudaram: oferece converter de novo os arquivos já convertidos."""
        done = self._converted_files()
        if not done:
            return
        self.settings_bar_label.setText(tr("<b>As configurações de conversão mudaram.</b> Os arquivos já convertidos "
                                        "continuam com as configurações anteriores. Converter de novo?"))
        self.btn_redo_all.setText(tr('Todos ({0})').format(len(done)))
        self.btn_redo_all.setVisible(len(done) > 1)
        cur = self._current()
        self.btn_redo_one.setVisible(cur is not None and cur.path in done)
        self.settings_bar.setVisible(True)

    def _redo_current(self) -> None:
        item = self.list.currentItem()
        self.settings_bar.setVisible(False)
        if item is None:
            return
        self.list.clearSelection()
        item.setSelected(True)
        self.reconvert(False)

    # ---------------- colar e converter ----------------
    def paste_as_markdown(self) -> None:
        from PySide6.QtCore import QBuffer, QIODevice

        from .paste import clipboard_to_markdown

        mime = QGuiApplication.clipboard().mimeData()
        html_text = mime.html() if mime is not None and mime.hasHtml() else None
        text = mime.text() if mime is not None and mime.hasText() else None
        png = None
        if mime is not None and mime.hasImage() and not html_text and not (text or "").strip():
            img = QGuiApplication.clipboard().image()
            if not img.isNull():
                buf = QBuffer()
                buf.open(QIODevice.WriteOnly)
                img.save(buf, "PNG")
                png = bytes(buf.data())
        QApplication.setOverrideCursor(Qt.WaitCursor)
        try:
            md, origin = clipboard_to_markdown(html_text, text, png)
        except Exception as exc:  # noqa: BLE001
            QApplication.restoreOverrideCursor()
            QMessageBox.warning(self, tr("Colar"), tr('Não foi possível converter o conteúdo colado:\n{0}').format(exc))
            return
        QApplication.restoreOverrideCursor()
        if not md.strip():
            self.statusBar().showMessage(tr("A área de transferência está vazia (copie um texto ou imagem antes)."), 5000)
            return
        n = 1
        while f"<colado {n}>" in self.entries:
            n += 1
        key = f"<colado {n}>"
        res = ConversionResult(Path(tr('colado_{0}.md').format(n)), md, tr('Colado ({0})').format(origin), raw_markdown=md, engine="editor")
        self.entries[key] = Entry(key, res, text=md, busy=False)
        item = QListWidgetItem(tr('Colado {0}.md').format(n))
        item.setData(ROLE_PATH, key)
        self.list.addItem(item)
        self._decorate(item)
        self.list.setCurrentItem(item)
        self.tabs.setCurrentIndex(0)
        self.statusBar().showMessage(tr('Conteúdo colado convertido ({0}).').format(origin), 4000)

    def copy_for_ai(self) -> None:
        from .gui_tools import AiCopyDialog

        e = self._current()
        if e is None or e.result is None or self._blocked(e):
            return
        part = self._selected_text()          # com um trecho selecionado, só ele
        text = part or e.text
        struck = getattr(e.result, "struck", None)
        if struck and "~~" in text:
            # para a IA, o riscado vai com etiqueta (muitas IAs ignoram ~~ e leem como texto valendo); o arquivo
            # salvo continua com a escolha da pessoa
            from .riscado import apply

            text = apply(text, "manter", {it.key: "etiqueta" for it in struck})
        AiCopyDialog(self, text, self.settings, selection=bool(part)).exec()

    # ---------------- dividir, relatório, pasta monitorada ----------------
    def split_current(self) -> None:
        from .gui_tools import SplitDialog

        e = self._current()
        if e is None or e.result is None:
            QMessageBox.information(self, tr("Dividir por títulos"), tr("Selecione um documento já convertido."))
            return
        start = str(Path(self._src_dir(e)) / tr('{0}_partes').format(self._stem(e)))
        SplitDialog(self, e.text, e.result.assets, self.settings, start).exec()

    def coverage_current(self) -> None:
        from .gui_tools import CoverageDialog

        e = self._current()
        if e is None or e.result is None:
            QMessageBox.information(self, tr("Cobertura do texto"), tr("Selecione um documento já convertido."))
            return
        cov = e.result.coverage
        if cov is None:
            QMessageBox.information(self, tr("Cobertura do texto"), tr(
                "Não há cobertura medida para este documento. Ela só existe quando o original traz o texto "
                "dentro (PDF digital, Word, PowerPoint, planilhas) e a opção “Medir a cobertura do texto” está "
                "ligada. Em escaneados e fotos, confira o aviso de confiança do OCR e use Ver original ao lado."))
            return
        CoverageDialog(self, cov, Path(e.path).name, lambda p: self._go_review_page(f"page:{p}"),
                       set_cleaning=lambda on: self._set_cleaning(e.path, on)).exec()

    def _set_cleaning(self, path: str, on: bool) -> None:
        """Botões da cobertura: tirar ou manter cabeçalhos/rodapés/carimbos e converter este documento de novo."""
        self.panel.set_cleaning(on)
        item = self._find(path)
        if item is not None:
            self.list.setCurrentItem(item)
            self.reconvert(False)
        self.statusBar().showMessage(
            tr("Cabeçalhos, rodapés, números de página e carimbos repetidos agora saem do resultado "
               "(Configurações › Motor).") if on else
            tr("Cabeçalhos, rodapés, números de página e carimbos agora ficam no resultado (Configurações › Motor)."),
            6000)

    def guide(self) -> None:
        from .gui_tools import GuideDialog

        GuideDialog(self).exec()

    def open_packs(self) -> None:
        from .gui_tools import PacksDialog

        PacksDialog(self).exec()

    def skill_export(self) -> None:
        from .gui_tools import SkillDialog

        def doc(e) -> tuple[str, str]:
            return (e.result.metadata.get("title") or e.result.title or self._stem(e), e.text)

        entries = self._done_entries()
        cur = self._current()
        current = doc(cur) if cur is not None and cur in entries else None
        if current is None and not entries:
            QMessageBox.information(self, tr("Exportar como skill para IA"), tr("Adicione e converta arquivos primeiro."))
            return
        start = self._src_dir(cur if current else entries[0])
        SkillDialog(self, current, [doc(e) for e in entries], self.settings, start).exec()

    def batch_report(self) -> None:
        from . import report

        rows = []
        for i in range(self.list.count()):
            e = self.entries[self.list.item(i).data(ROLE_PATH)]
            if e.path.startswith("<"):
                continue
            rows.append(report.row(e.path, e.result if not e.busy else None, e.error, e.queued))
        if not rows:
            QMessageBox.information(self, tr("Relatório do lote"), tr("Adicione e converta arquivos primeiro."))
            return
        target, flt = QFileDialog.getSaveFileName(
            self, tr("Salvar relatório do lote"), str(Path(recall_dir(self.settings, "save")) / "relatorio-markinho.csv"),
            tr("Planilha (*.csv);;Página (*.html)"))
        if not target:
            return
        path = Path(target)
        remember_dir(self.settings, path, "save")
        try:
            if path.suffix.lower() in (".html", ".htm") or "html" in flt:
                report.to_html(rows, path.with_suffix(".html"))
            else:
                report.to_csv(rows, path.with_suffix(".csv"))
        except OSError as exc:
            QMessageBox.critical(self, tr("Relatório do lote"), tr('Não foi possível salvar:\n{0}').format(os_reason(exc)))
            return
        self.statusBar().showMessage(report.summary(rows) + tr(" Relatório salvo."), 6000)

    def watch_dialog(self) -> None:
        from .gui_tools import WatchDialog

        if WatchDialog(self, self.settings).exec() == QDialog.Accepted:
            self._start_watch()

    def _start_watch(self) -> None:
        if self._watcher is not None:
            self._watcher.stop()
            self._watcher.deleteLater()
            self._watcher = None
        self.watch_label.clear()
        if not self.settings.value("watch/enabled", False, type=bool):
            return
        from .watch import FolderWatcher

        folder = self.settings.value("watch/folder", "")
        out = None if self.settings.value("watch/same", True, type=bool) else self.settings.value("watch/out", "")
        w = FolderWatcher(folder, out or None, self, recursive=self.settings.value("watch/sub", False, type=bool))
        if not w.start():
            self.watch_label.setText(tr("Pasta monitorada não encontrada"))
            return
        w.converted.connect(self._on_watch_result)
        self._watcher = w
        self.watch_label.setText(tr('Monitorando: {0}').format(Path(folder).name))
        self.watch_label.setToolTip(tr('Pasta monitorada: {0}\nArquivos novos são convertidos sozinhos.').format(folder))

    def _on_watch_result(self, r) -> None:
        if getattr(r, "waiting", False):          # pendente: não grava; traz o arquivo para o usuário decidir
            if self._find(str(r.source)) is None:
                self.add_paths([str(r.source)])
            if r.red:
                msg = tr("Pasta monitorada: {0} não foi gravado — possível tentativa de manipular "
                         "a IA. Decida na faixa vermelha.").format(r.source.name)
            else:
                msg = tr("Pasta monitorada: {0} não foi gravado — o original tem itens que pedem a sua escolha "
                         "({1}).").format(r.source.name, r.alert)
            self.statusBar().showMessage(msg, 10000)
            return
        if r.error:
            from .diagnostics import record_error

            record_error(str(r.source), r.error)
            self.statusBar().showMessage(tr('Pasta monitorada: erro em {0}: {1}').format(r.source.name, r.error), 8000)
        elif r.output:
            self.statusBar().showMessage(tr('Pasta monitorada: {0} → {1}').format(r.source.name, r.output.name), 6000)

    # ---------------- modo simples, assistente, relatório de erro ----------------
    def _toggle_shell(self, on: bool) -> None:
        from . import winshell

        try:
            if on:
                winshell.register()
                QMessageBox.information(self, tr("Botão direito do Windows"),
                                        tr("Pronto. Clique com o botão direito num PDF, Word, Excel ou imagem > Markinho.\n\n"
                                        "No Windows 11, o menu fica em “Mostrar mais opções”. Se você mover a pasta do "
                                        "Markinho de lugar, ligue esta opção de novo."))
            else:
                winshell.unregister()
                self.statusBar().showMessage(tr("Menu “Markinho” removido do botão direito."), 4000)
        except Exception as exc:  # noqa: BLE001
            QMessageBox.warning(self, tr("Botão direito do Windows"), tr('Não foi possível alterar o menu:\n{0}').format(exc))

    def first_run(self) -> None:
        from .gui_tools import FirstRunDialog

        if FirstRunDialog(self, self.settings).exec() == QDialog.Accepted:
            self.panel.reload_output()
            self.set_mode(str(self.settings.value("ui/mode", "simple")))
            self.suggest_packs(str(self.settings.value("ui/doc_kind", "dia_a_dia")))

    def suggest_packs(self, kind: str) -> None:
        """Depois do assistente: se o tipo de documento pede um pacote extra que falta, avisa e oferece abrir
        Ferramentas › Pacotes extras."""
        from .gui_tools import pack_advice

        advice = pack_advice(kind)
        if not advice:
            return
        box = QMessageBox(self)
        box.setWindowTitle(tr("Pacotes extras recomendados"))
        box.setTextFormat(Qt.RichText)
        box.setText(tr("Para esse tipo de documento, o Markinho funciona melhor com:") + "<br><br>" + advice
                    + "<br><br>" + tr("Os pacotes são baixados uma vez e depois funcionam sem internet. Dá para "
                                      "instalar quando quiser em Ferramentas › Pacotes extras."))
        b_open = box.addButton(tr("Abrir Pacotes extras"), QMessageBox.AcceptRole)
        box.addButton(tr("Agora não"), QMessageBox.RejectRole)
        box.exec()
        if box.clickedButton() is b_open:
            self.open_packs()

    def open_pdf_tools(self) -> None:
        """Pesquisável (OCR), compactar e nome pela ABNT: gravam arquivos novos, nunca mexem no original."""
        from .gui_pdf import PdfToolsDialog

        paths = [str(it.data(ROLE_PATH)) for it in self.list.selectedItems() if it.data(ROLE_PATH)]
        PdfToolsDialog(self, self.settings, [p for p in paths if p.lower().endswith(".pdf")]).exec()

    def anonymize_file(self) -> None:
        """Anonimiza um .md já salvo (ou o documento aberto, se for o caso) e salva uma cópia."""
        from .gui_tools import AnonDialog

        e = self._current()
        if e is not None and e.text and QMessageBox.question(
                self, tr("Anonimizar"), tr('Anonimizar o documento aberto ({0})?\n\n“Não” escolhe outro arquivo Markdown.').format(Path(e.path).name)) == QMessageBox.Yes:
            AnonDialog(self, self.settings, e.text, Path(e.path)).exec()
            return
        path, _ = QFileDialog.getOpenFileName(self, tr("Anonimizar um arquivo Markdown"),
                                              recall_dir(self.settings, "anon"), tr("Markdown (*.md *.markdown *.txt)"))
        if not path:
            return
        remember_dir(self.settings, path, "anon")
        try:
            text = Path(path).read_text(encoding="utf-8", errors="replace")
        except OSError as exc:
            QMessageBox.warning(self, tr("Anonimizar"), tr('Não foi possível ler o arquivo: {0}').format(os_reason(exc)))
            return
        AnonDialog(self, self.settings, text, Path(path)).exec()

    def compare_versions(self) -> None:
        from .gui_tools import CompareDialog

        e = self._current()
        cur_path = e.path if e is not None and e.text and not e.path.startswith("<") else ""
        CompareDialog(self, self.settings, cur_path, e.text if cur_path else "").exec()

    def support(self, milestone: int | None = None) -> None:
        from .gui_tools import SupportDialog

        if milestone and any(e.busy for e in self.entries.values()):
            self._support_due = milestone          # nunca no meio de uma conversão
            return
        SupportDialog(self, milestone if isinstance(milestone, int) else None, self.settings).exec()

    def privacy(self) -> None:
        from .privacy import text

        dlg = QDialog(self)
        dlg.setWindowTitle(tr("Privacidade e relatório de erro"))
        dlg.resize(640, 600)
        lay = QVBoxLayout(dlg)
        view = QTextBrowser()
        view.setMarkdown(text())
        lay.addWidget(view)
        bb = QDialogButtonBox(QDialogButtonBox.Close)
        bb.rejected.connect(dlg.reject)
        lay.addWidget(bb)
        dlg.exec()

    def error_report(self) -> None:
        from .gui_tools import ErrorReportDialog

        ErrorReportDialog(self, self.settings).exec()

    # ---------------- páginas a revisar ----------------
    def _update_review(self, e) -> None:
        ready = e is not None and e.result is not None and not e.busy and not e.error
        self.alert_panel.show_for(e.result if ready else None)
        mode, per_item = self._struck_choice(e) if ready else ("manter", {})
        self.struck_panel.show_for(e.result if ready and not waiting_red(e) else None, mode, per_item)
        if not ready or not (e.result.review_pages or e.result.warnings):
            self.review.setVisible(False)
            return
        parts = []
        if e.result.review_pages:
            links = ", ".join(f"<a href='page:{p}'>{p}</a>" for p in e.result.review_pages[:30])
            more = "…" if len(e.result.review_pages) > 30 else ""
            parts.append((tr("⚠ <b>Revise a página</b> {0}{1} — clique para ver no original.")
                          if len(e.result.review_pages) == 1 else
                          tr("⚠ <b>Revise as páginas</b> {0}{1} — clique para ver no original.")).format(links, more))
        shown = [w for w in e.result.warnings if not is_injection_warning(e.result, w)][:4]
        for w in shown:
            parts.append("• " + html.escape(w))
        self.review.setText("<br>".join(parts))
        self.set_review_tone(review_tone(e.result.review_pages, shown))
        self.review.setVisible(bool(parts))           # só o alerta de IA: ele já está na faixa vermelha

    def set_review_tone(self, tone: str) -> None:
        if self.review.property("tone") != tone:
            self.review.setProperty("tone", tone)
            self.review.style().unpolish(self.review)
            self.review.style().polish(self.review)

    def _go_review_page(self, link: str) -> None:
        if not link.startswith("page:"):
            return
        page = int(link.split(":", 1)[1])
        if not self.compare_btn.isChecked():
            self.compare_btn.setChecked(True)
        QTimer.singleShot(150, self, lambda: self.original.go_to_page(page))

    def about(self, tab: int = 0) -> None:
        AboutDialog(self, tab).exec()

    # ---------------- modos Simples e Completo ----------------
    def _build_modes(self) -> None:
        from PySide6.QtWidgets import QStackedWidget

        from .gui_simple import ModeHeader, SimpleView, fit_to_page

        self.header = ModeHeader(self.set_mode, self._help_menu, icon_path())
        hb = QToolBar(tr("Modo"))
        hb.setObjectName("headerBar")
        hb.setMovable(False)
        hb.setFloatable(False)
        hb.toggleViewAction().setVisible(False)
        hb.addWidget(self.header)
        self.insertToolBar(self._toolbar, hb)
        self.insertToolBarBreak(self._toolbar)
        self._header_bar = hb
        self.header.set_look_menu(self._look_menu)
        rb = QToolBar(tr("Menu lateral"))
        rb.setObjectName("railBar")
        rb.setMovable(False)
        rb.setFloatable(False)
        rb.toggleViewAction().setVisible(False)
        rb.addWidget(self.central.rail)
        self.addToolBar(Qt.LeftToolBarArea, rb)
        self._rail_bar = rb
        for act in self._toolbar.actions():           # atalhos valem mesmo com a barra escondida (Central)
            if not act.isSeparator() and act.shortcut() and act not in self.actions():
                self.addAction(act)
        self._template = appearance.Look.load(self.settings).template
        self.simple = SimpleView(self)
        self.root_stack = QStackedWidget()
        self.takeCentralWidget()
        self.root_stack.addWidget(self._main_split)
        self.root_stack.addWidget(self.simple)
        fit_to_page(self.root_stack)
        self.setCentralWidget(self.root_stack)
        self._list_home = (self._left.layout(), self._left.layout().indexOf(self.list))
        mode = self.settings.value("ui/mode", None)
        self.mode = "complete"
        self.set_mode(str(mode) if mode in ("simple", "complete") else self.DEFAULT_MODE)   # 1ª vez: Simples
        self.apply_template(self._template)

    def set_mode(self, mode: str) -> None:
        """Simples (só o essencial) ou Completo (tudo). Lembra o último; a fila e os textos são os mesmos."""
        mode = "simple" if mode == "simple" else "complete"
        self.header.set_mode(mode)
        if mode == self.mode and self.root_stack.currentWidget() is (self.simple if mode == "simple" else self._main_split):
            return
        self.settings.setValue("ui/mode", mode)
        simple = mode == "simple"
        if simple:
            self._dock_was = not self._dock.isHidden()   # isVisible() dá falso antes de a janela aparecer
        self.mode = mode
        self.menuBar().setVisible(menu_bar_visible(simple))
        self.apply_template(self._template)
        self.offline_label.setVisible(False)            # o selo já está no cabeçalho
        if simple:
            self._dock.setVisible(False)
            self.simple.list_slot.addWidget(self.list)
            self.root_stack.setCurrentWidget(self.simple)
            self.simple.refresh()
        else:
            lay, idx = self._list_home
            lay.insertWidget(idx, self.list, 1)
            self.root_stack.setCurrentWidget(self._main_split)
            self._dock.setVisible(getattr(self, "_dock_was", self.settings.value("ui/panel", True) in (True, "true", "1")))
            self._show_item(self.list.currentItem())
        self.list.setVisible(True)

    # ---------------- aparência: modelo Central/Clássico, tema, fonte, tamanho, espaçamento ----------------
    def apply_template(self, template: str) -> None:
        """Central: menu lateral, faixa do alto, cartão e rodapé do lote. Clássico: barra de ferramentas e etapas."""
        self._template = template if template in appearance.TEMPLATES else "central"
        central = self._template == "central"
        complete = getattr(self, "mode", "complete") != "simple"
        self._rail_bar.setVisible(central and complete)
        self._toolbar.setVisible(complete and not central)
        self.steps.setVisible(not central)
        for w in (self.central.top, self.central.card, self.central.lot):
            w.setVisible(central)
        if central:
            self.central.refresh()

    def _build_look_menu(self):
        """Menu “Aparência” (cabeçalho e Exibir): troca de modelo e de tema num clique, letras maiores/menores."""
        from PySide6.QtGui import QActionGroup
        from PySide6.QtWidgets import QMenu

        menu = QMenu(tr("Aparência"), self)
        menu.setToolTipsVisible(True)
        self._look_actions: dict[tuple[str, str], QAction] = {}
        for title, field_, keys, label in ((tr("Modelo da janela"), "template", appearance.TEMPLATES,
                                            appearance.template_label),
                                           (tr("Tema"), "theme", appearance.THEMES, appearance.theme_label)):
            menu.addSection(title)
            group = QActionGroup(menu)
            group.setExclusive(True)
            for key in keys:
                a = QAction(label(key), menu, checkable=True)
                a.triggered.connect(lambda _c=False, f=field_, k=key: self.set_look(**{f: k}))
                group.addAction(a)
                menu.addAction(a)
                self._look_actions[(field_, key)] = a
        menu.addSection(tr("Letras"))
        for text, step, key in ((tr("Letras maiores"), 10, "Ctrl+Alt+="), (tr("Letras menores"), -10, "Ctrl+Alt+-")):
            a = QAction(text, menu)
            a.setShortcut(key)
            a.triggered.connect(lambda _c=False, st=step: self.set_look(scale_step=st))
            menu.addAction(a)
            self.addAction(a)
        menu.addSeparator()
        more = QAction(tr("Aparência e acessibilidade…"), menu)
        more.setToolTip(tr("Fonte, tamanho e espaço entre as letras, modelo e tema"))
        more.triggered.connect(self.open_appearance)
        menu.addAction(more)
        self._sync_look_menu()
        return menu

    def _sync_look_menu(self) -> None:
        look = appearance.Look.load(self.settings)
        for (field_, key), a in getattr(self, "_look_actions", {}).items():
            a.setChecked(getattr(look, field_) == key)

    def set_look(self, template: str | None = None, theme: str | None = None, scale_step: int = 0) -> None:
        look = appearance.Look.load(self.settings)
        if template:
            look.template = template
        if theme:
            look.theme = theme
        if scale_step:
            look.scale = max(appearance.SCALE_MIN, min(appearance.SCALE_MAX, look.scale + scale_step))
            self.statusBar().showMessage(tr("Tamanho das letras: {0}%").format(look.scale), 2000)
        look.save(self.settings)
        self.apply_look(look)

    def _panel_visibility(self, visible: bool) -> None:
        """Lembra se o painel ficou aberto (só no modo Completo, com a janela na tela) e reacomoda o centro."""
        if self.isVisible() and getattr(self, "mode", "complete") == "complete":
            self.settings.setValue("ui/panel", visible)
        self.central.schedule()

    def reload_look(self) -> None:
        self.apply_look(appearance.Look.load(self.settings))

    def apply_look(self, look) -> None:
        """Aplica na hora (sem reabrir) e deixa menus e painel de acordo."""
        appearance.apply(look)
        if hasattr(self, "_toolbar"):
            self._style_primary(look.theme)
        self.apply_template(look.template)
        self._sync_look_menu()
        if hasattr(self.panel, "sync_look"):
            self.panel.sync_look(look)
        base = getattr(self, "_base_pt_raw", None)
        if base is None:                                   # tamanho do texto do documento antes da escala
            scale0 = getattr(self, "_scale_at_build", 100) or 100
            base = self._base_pt_raw = {k: v * 100 / scale0 for k, v in self._base_pt.items()}
        self._base_pt = {k: v * look.scale / 100 for k, v in base.items()}
        self.text_zoom(None)
        self._update_steps()
        self.central.schedule()

    def open_appearance(self) -> None:
        from .gui_central import AppearanceDialog

        AppearanceDialog(self, self.settings, self.apply_look).exec()

    def open_mcp(self) -> None:
        McpDialog(self).exec()
        self.central.forget_mcp()
        self.central.schedule()

    def go_next_alert(self) -> None:
        """Seleciona o próximo arquivo que espera a decisão sobre o alerta de IA."""
        n = self.list.count()
        start = self.list.currentRow()
        for step in range(1, n + 1):
            i = (start + step) % n
            if waiting_decision(self.entries.get(self.list.item(i).data(ROLE_PATH))):
                self.list.setCurrentRow(i)
                self.alert_panel.setFocus()
                return
        self.statusBar().showMessage(tr("Nenhum arquivo esperando decisão."), 3000)

    def open_in_complete(self, review: bool = False) -> None:
        """Link dos avisos do Simples: vai para o Completo e, se houver páginas a revisar, mostra o original."""
        self.set_mode("complete")
        e = self._current()
        if review and e is not None and e.result is not None and e.result.review_pages:
            self._go_review_page(f"page:{e.result.review_pages[0]}")

    def quick_export(self, fid: str, template: str | None = None) -> None:
        """Exportar do modo Simples: um formato, o documento atual, sem janela de opções."""
        from PySide6.QtCore import QUrl
        from PySide6.QtGui import QDesktopServices

        e = self._current()
        if e is None or e.result is None or e.busy or e.error or self._blocked(e):
            return
        fmt = FORMATS_BY_ID[fid]
        start = Path(recall_dir(self.settings, "export")) / (self._stem(e) + fmt.ext)
        target, _ = QFileDialog.getSaveFileName(self, tr("Exportar como {0}").format(fmt.label), str(start),
                                                f"{fmt.label} (*{fmt.ext})")
        if not target:
            return
        target = Path(target)
        if target.suffix.lower() != fmt.ext:
            target = target.with_suffix(fmt.ext)
        remember_dir(self.settings, str(target), "export")
        opts = {"source": Path(e.path).name, "metadata": e.result.metadata}
        if template:
            opts["template"] = template
        import tempfile

        QApplication.setOverrideCursor(Qt.WaitCursor)
        try:
            with tempfile.TemporaryDirectory(prefix="markinho_exp_") as tmp:
                base = tmp if e.result.assets and write_assets(e.text, e.result.assets, Path(tmp)) else str(Path(e.path).parent)
                partial = target.with_name(f".~{target.stem}{target.suffix}")
                try:
                    export(e.text, partial, fid, opts, "auto", base_dir=base)
                    os.replace(partial, target)
                finally:
                    partial.unlink(missing_ok=True)
        except Exception as exc:  # noqa: BLE001
            QApplication.restoreOverrideCursor()
            QMessageBox.warning(self, tr("Exportar"), tr("Não foi possível exportar:\n{0}").format(exc))
            return
        QApplication.restoreOverrideCursor()
        box = QMessageBox(self)
        box.setWindowTitle(tr("Exportado"))
        box.setText(tr("{0} foi salvo em {1}").format(target.name, target.parent))
        b_open = box.addButton(tr("Abrir arquivo"), QMessageBox.AcceptRole)
        b_dir = box.addButton(tr("Abrir pasta"), QMessageBox.ActionRole)
        box.addButton(tr("Fechar"), QMessageBox.RejectRole)
        box.exec()
        if box.clickedButton() is b_open:
            QDesktopServices.openUrl(QUrl.fromLocalFile(str(target)))
        elif box.clickedButton() is b_dir:
            QDesktopServices.openUrl(QUrl.fromLocalFile(str(target.parent)))

    def check_updates(self) -> None:
        from .gui_tools import UpdateDialog

        UpdateDialog(self, self.settings).exec()

    def remind_updates(self) -> None:
        """Lembrete sem internet: aparece a cada ~2 meses, nunca por cima de outra janela nem no meio de um lote."""
        from . import updates

        if QApplication.activeModalWidget() is not None or any(e.busy for e in self.entries.values()):
            return
        if updates.due(self.settings):
            from .gui_tools import UpdateDialog

            UpdateDialog(self, self.settings, reminder=True).exec()

    def remind_old_packs(self) -> None:
        """Depois de atualizar o programa: avisa uma vez (por versão) dos pacotes instalados mais antigos que os que
        esta versão traz. Sem internet: a lista de versões atuais vem dentro do próprio programa."""
        from . import __version__
        from .packs import outdated_packs

        if QApplication.activeModalWidget() is not None or self.settings.value("packs/checked") == __version__:
            return
        old = outdated_packs()
        self.settings.setValue("packs/checked", __version__)
        if not old:
            return
        names = "".join(f"<li>{html.escape(pk.name)}</li>" for pk in old)
        box = QMessageBox(QMessageBox.Information, tr("Pacotes extras"),
                          tr("Esta versão do Markinho traz uma versão nova destes pacotes que você já tem:"
                             "<ul>{0}</ul>Os que estão instalados continuam funcionando. Para usar a versão nova, "
                             "baixe o .zip na página de pacotes e instale em Ferramentas › Pacotes extras.").format(names),
                          QMessageBox.Ok, self)
        box.setTextFormat(Qt.RichText)
        box.open()

    def feedback(self) -> None:
        from .gui_tools import FeedbackDialog

        FeedbackDialog(self, self.settings).exec()

    def _feedback_label(self) -> QLabel:
        """Linha das boas-vindas com o contato (o link abre a janela Críticas e sugestões)."""
        from .feedback import EMAIL

        lab = QLabel(tr("Críticas e sugestões: <a href=\"#\">{0}</a> — conte o que pode melhorar").format(EMAIL))
        lab.setObjectName("feedbackLabel")
        lab.setAlignment(Qt.AlignCenter)
        lab.setWordWrap(True)
        lab.setTextFormat(Qt.RichText)
        lab.linkActivated.connect(lambda _link: self.feedback())
        return lab

    def open_project_page(self) -> None:
        from PySide6.QtCore import QUrl
        from PySide6.QtGui import QDesktopServices

        QDesktopServices.openUrl(QUrl("https://github.com/dontstopbelieve/markinho"))


def _inline_diff(a: str, b: str) -> tuple[str, str]:
    """Destaca, caractere a caractere, o que mudou entre duas linhas."""
    sm = difflib.SequenceMatcher(None, a, b, autojunk=False)
    ra, rb = [], []
    for tag, i1, i2, j1, j2 in sm.get_opcodes():
        sa, sb = html.escape(a[i1:i2]), html.escape(b[j1:j2])
        if tag == "equal":
            ra.append(sa)
            rb.append(sb)
        else:
            if sa:
                ra.append(f"<span class='del'>{_visible(a[i1:i2])}</span>")
            if sb:
                rb.append(f"<span class='ins'>{_visible(b[j1:j2])}</span>")
    return "− " + "".join(ra), "+ " + "".join(rb)


def _visible(s: str) -> str:
    import unicodedata

    out = []
    for c in s:
        if unicodedata.category(c) in ("Cf", "Cc") or (unicodedata.category(c) == "Zs" and c != " "):
            out.append(f"⟨U+{ord(c):04X}⟩")
        elif unicodedata.combining(c):
            out.append(f"◌{c}")
        else:
            out.append(html.escape(c))
    return "".join(out)


def num_br(n: int) -> str:
    """1023 → “1.023” em português, “1,023” em inglês (ver i18n.num)."""
    return num(n)


def draw_icon(kind: str) -> QIcon:
    """Ícones simples desenhados no próprio programa (iguais em todos os sistemas)."""
    from PySide6.QtCore import QPointF, QRectF
    from PySide6.QtGui import QBrush, QPainter, QPainterPath, QPen, QPixmap

    pm = QPixmap(64, 64)
    pm.fill(Qt.transparent)
    p = QPainter(pm)
    p.setRenderHint(QPainter.Antialiasing)
    blue, green, dark = QColor("#1565C0"), QColor("#1DBF4E"), QColor("#37474F")
    if kind == "convert":                       # círculo azul com “play”
        p.setPen(Qt.NoPen)
        p.setBrush(blue)
        p.drawEllipse(QRectF(4, 4, 56, 56))
        tri = QPainterPath(QPointF(25, 18))
        tri.lineTo(46, 32)
        tri.lineTo(25, 46)
        tri.closeSubpath()
        p.setBrush(Qt.white)
        p.drawPath(tri)
    elif kind == "export":                      # folha com seta saindo
        p.setPen(QPen(dark, 5, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
        p.setBrush(Qt.NoBrush)
        p.drawPolyline([QPointF(30, 10), QPointF(12, 10), QPointF(12, 54), QPointF(46, 54), QPointF(46, 36)])
        p.setPen(QPen(green, 6, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
        p.drawLine(QPointF(28, 36), QPointF(54, 10))
        p.drawPolyline([QPointF(38, 10), QPointF(54, 10), QPointF(54, 26)])
    elif kind == "copy":                        # duas folhas
        p.setPen(QPen(dark, 5, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
        p.setBrush(Qt.white)
        p.drawRoundedRect(QRectF(8, 8, 32, 38), 5, 5)
        p.drawRoundedRect(QRectF(24, 20, 32, 38), 5, 5)
    elif kind == "ai":                          # brilho (estrela de 4 pontas) — “IA”
        def star(cx, cy, r):
            path = QPainterPath(QPointF(cx, cy - r))
            for x, y in ((cx + r * .22, cy - r * .22), (cx + r, cy), (cx + r * .22, cy + r * .22), (cx, cy + r),
                         (cx - r * .22, cy + r * .22), (cx - r, cy), (cx - r * .22, cy - r * .22)):
                path.lineTo(x, y)
            path.closeSubpath()
            return path
        p.setPen(Qt.NoPen)
        p.setBrush(QBrush(QColor("#7E57C2")))
        p.drawPath(star(28, 34, 24))
        p.setBrush(QBrush(QColor("#FFB300")))
        p.drawPath(star(50, 13, 10))
    elif kind == "write":                       # folha com lápis
        p.setPen(QPen(dark, 5, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
        p.drawPolyline([QPointF(34, 54), QPointF(10, 54), QPointF(10, 10), QPointF(40, 10), QPointF(40, 22)])
        p.setPen(QPen(blue, 8, Qt.SolidLine, Qt.RoundCap))
        p.drawLine(QPointF(30, 48), QPointF(54, 24))
    p.end()
    return QIcon(pm)


def icon_path() -> Path | None:
    p = Path(__file__).resolve().parent / "resources" / "markinho.png"
    return p if p.is_file() else None


# Documento de exemplo (contrato fictício, com CPF, e-mail, telefone e uma tabela) no idioma da janela.
SAMPLE_NAMES = {"pt": "contrato_de_exemplo.pdf", "en": "sample_agreement.pdf", "es": "contrato_de_ejemplo.pdf"}


def sample_document(lang: str | None = None) -> Path | None:
    """PDF de exemplo que vem com o programa (somente leitura); português se faltar o do idioma."""
    from .i18n import language

    base = Path(__file__).resolve().parent / "resources" / "exemplos"
    for code in (lang or language(), "pt"):
        p = base / f"exemplo_{code}.pdf"
        if p.is_file():
            return p
    return None


def sample_copy(lang: str | None = None, folder: Path | None = None) -> Path | None:
    """Copia o exemplo para uma pasta temporária gravável (a do programa pode ser só leitura) e devolve a cópia."""
    import shutil
    import tempfile

    src = sample_document(lang)
    if src is None:
        return None
    code = src.stem.rsplit("_", 1)[-1]
    out = folder or Path(tempfile.gettempdir()) / "Markinho-exemplo"
    out.mkdir(parents=True, exist_ok=True)
    dst = out / SAMPLE_NAMES.get(code, SAMPLE_NAMES["pt"])
    shutil.copyfile(src, dst)
    return dst


def recall_dir(settings, kind: str = "", fallback: str | None = None) -> str:
    """Pasta onde a janela de abrir/salvar deve começar: a última usada nesse tipo de janela ou,
    se não houver, a última pasta usada em qualquer janela do Markinho."""
    for key in ((f"dir/{kind}",) if kind else ()) + ("last_dir",):
        v = settings.value(key, "")
        if v and Path(v).is_dir():
            return str(v)
    return fallback if fallback and Path(fallback).is_dir() else str(Path.home())


def forget_remembered(settings, folders: bool = True, words: bool = False, list_file: bool = False) -> int:
    """Esquece o que o Markinho lembra entre uma vez e outra: as últimas pastas usadas (e a pasta de saída), a
    lista de nomes da anonimização e a lista padrão escolhida (o arquivo .txt não é apagado). Configurações como
    modo, idioma e tema ficam. Devolve quantos itens foram esquecidos."""
    keys: list[str] = []
    if folders:
        keys += [k for k in settings.allKeys() if k.startswith("dir/")] + ["last_dir", "out_dir"]
    if words:
        keys.append("anon/words")
    if list_file:
        keys.append("anon/list_file")
    n = 0
    for k in keys:
        if settings.contains(k):
            settings.remove(k)
            n += 1
    settings.sync()
    return n


def remember_dir(settings, path: str | Path, kind: str = "") -> None:
    """Guarda a pasta usada (de um arquivo ou de uma pasta) para as próximas janelas."""
    if not path:
        return
    p = Path(path)
    folder = p if p.is_dir() else p.parent
    if kind:
        settings.setValue(f"dir/{kind}", str(folder))
    settings.setValue("last_dir", str(folder))


def scroll_text_to(widget, pos: int) -> None:
    """Rola uma caixa de texto até a posição `pos` ficar no topo. No QPlainTextEdit a barra conta
    linhas; no QTextBrowser/QTextEdit, pixels."""
    from PySide6.QtGui import QTextCursor

    cur = QTextCursor(widget.document())
    cur.setPosition(max(0, min(pos, widget.document().characterCount() - 1)))
    bar = widget.verticalScrollBar()
    if isinstance(widget, QPlainTextEdit):
        layout = cur.block().layout()
        line = layout.lineForTextPosition(cur.positionInBlock()).lineNumber() if layout is not None else 0
        bar.setValue(cur.block().firstLineNumber() + max(line, 0))
    else:
        bar.setValue(bar.value() + widget.cursorRect(cur).top())


def install_translations(app) -> None:
    """Botões e janelas padrão do Qt (Fechar, Cancelar, Abrir/Salvar arquivo…) em português."""
    from PySide6.QtCore import QLibraryInfo, QLocale, QTranslator

    if getattr(app, "_markinho_tr", None):
        return
    app._markinho_tr = []
    folder = QLibraryInfo.path(QLibraryInfo.TranslationsPath)
    for name in ("qtbase", "qt"):
        tr = QTranslator(app)
        if tr.load(QLocale("pt_BR"), name, "_", folder):
            app.installTranslator(tr)
            app._markinho_tr.append(tr)


def menu_bar_visible(simple: bool, platform: str | None = None) -> bool:
    """No Mac a barra de menus fica sempre (ela é do sistema, no alto da tela; sem ela o programa parece quebrado);
    no Windows e no Linux o modo Simples a esconde para ficar só o essencial."""
    import sys

    return not simple or (platform or sys.platform) == "darwin"


def review_tone(review_pages, warnings) -> str:
    """Cor da faixa de avisos: "warn" (amarela) se há página a revisar ou aviso de verdade; "info" (neutra) se só há
    informação (avisos que começam com ℹ, como “Cobertura do texto: 100%”)."""
    from .core import INFO

    return "warn" if review_pages or any(not w.startswith(INFO) for w in warnings) else "info"


def apply_theme(theme: str | None = None) -> None:
    """Aplica a aparência guardada (modelo, fonte, tamanho, espaçamento), com o tema ``theme`` se for dado."""
    settings = QSettings("Markinho", "Markinho")
    look = appearance.Look.load(settings)
    if theme in appearance.THEMES:
        look.theme = theme
    appearance.apply(look)


def main(listener=None, early: dict | None = None, splash=None, claimed: bool = False) -> int:
    """`claimed`: a instância única já foi garantida antes de carregar este módulo (__main__.start_gui), com
    `early` guardando o que chegou enquanto carregava; `splash` é a telinha “Abrindo o Markinho…”."""
    from .models import setup_environment

    setup_environment()
    app = QApplication.instance() or QApplication(sys.argv)
    app.setApplicationName("Markinho")
    app.setOrganizationName("Markinho")
    app.setStyle("Fusion")
    ip = icon_path()
    if ip:
        app.setWindowIcon(QIcon(str(ip)))
    paths = [a for a in sys.argv[1:] if not a.startswith("-")]
    pending: list[str] = []
    holder: dict[str, MainWindow] = {}

    def receive(new: list[str]) -> None:
        """Arquivos vindos de outra instância (botão direito com vários arquivos selecionados)."""
        win = holder.get("win")
        if win is None:
            pending.extend(new)
            return
        if new:
            win.add_paths(new)
        win.showNormal()
        win.raise_()
        win.activateWindow()

    if claimed:
        if early is not None:
            pending.extend(early.get("pending", []))
            early["cb"] = receive            # o que chegar daqui em diante vai direto para a janela
    elif os.environ.get("MARKINHO_MULTI") != "1":      # MARKINHO_MULTI=1 permite várias janelas
        from .single import claim

        listener = claim("gui", paths, receive)
        if listener is None:        # o Markinho já estava aberto: os arquivos foram para a fila dele
            return 0
    from .diagnostics import install as install_diagnostics

    install_diagnostics()
    install_translations(app)
    settings = QSettings("Markinho", "Markinho")
    apply_theme(settings.value("theme", "system"))
    if not settings.value("ui/first_run_done", False, type=bool) and os.environ.get("MARKINHO_SKIP_WELCOME") != "1":
        from .gui_tools import FirstRunDialog

        if splash is not None:
            splash.close()
            splash = None
        ran_wizard = FirstRunDialog(None, settings).exec() == QDialog.Accepted   # antes da janela: o painel já
    else:                                                                          # abre com as escolhas
        ran_wizard = False
    win = MainWindow()
    holder["win"] = win
    if ran_wizard:                     # pacote extra recomendado para o tipo de documento: avisa com a janela aberta
        QTimer.singleShot(800, win, lambda: win.suggest_packs(str(settings.value("ui/doc_kind", "dia_a_dia"))))
    win._single = listener
    win.show()
    if splash is not None:
        splash.finish(win)
    if paths or pending:
        win.add_paths(paths + pending)
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
