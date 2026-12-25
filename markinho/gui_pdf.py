# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 dontstopbelieve — Markinho
"""Janela “Ferramentas de PDF”: deixar pesquisável (OCR), compactar e dar nome pela ABNT NBR 6023.
A lógica está em pdftools.py; aqui só a tela. O original nunca é alterado nem substituído."""
from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import QSettings, Qt, QThread, Signal
from PySide6.QtWidgets import (
    QCheckBox, QComboBox, QDialog, QDoubleSpinBox, QFileDialog, QFormLayout, QHBoxLayout, QLabel, QLineEdit,
    QListWidget, QMessageBox, QPlainTextEdit, QProgressBar, QPushButton, QSpinBox, QTabWidget, QVBoxLayout, QWidget,
)

from . import pdftools
from .i18n import tr
from .pdftools import PdfToolError, Reference

LEVEL_LABELS = {"leve": tr("Leve (melhor qualidade)"), "medio": tr("Médio"), "forte": tr("Forte (menor arquivo)")}
MODEL_LABELS = {"enxuto": tr("Enxuto: SOBRENOME (ano) - Título"),
                "medio": tr("Médio: SOBRENOME, Nome. Título. ano"),
                "completo": tr("Completo: com edição, local e editora")}


def execute(kind: str, path: str, params: dict, cancelled=None) -> str:
    """Faz uma tarefa num arquivo e devolve o texto para o registro da janela. Erros viram texto (não derrubam o lote)."""
    name = Path(path).name
    try:
        if kind == "pesquisavel":
            rep = pdftools.make_searchable(path, lang=params.get("lang", "auto"), cancelled=cancelled)
        elif kind == "compactar":
            rep = pdftools.compress(path, level=params.get("level", "medio"), max_mb=params.get("max_mb"),
                                    dpi=params.get("dpi"))
        else:
            raise PdfToolError(tr("Tarefa desconhecida."))
        return f"✔ {name} → {rep.path.name}\n   {rep.summary()}"
    except PdfToolError as exc:
        return f"✘ {name}: {exc}"
    except Exception as exc:  # noqa: BLE001 — nada de erro técnico solto na tela
        return f"✘ {name}: {exc}"


class _Job(QThread):
    line = Signal(str)

    def __init__(self, kind: str, files: list[str], params: dict):
        super().__init__()
        self.kind, self.files, self.params = kind, files, params
        self._stop = False

    def stop(self) -> None:
        self._stop = True

    def run(self) -> None:
        for f in self.files:
            if self._stop:
                self.line.emit(tr("Interrompido por você."))
                break
            self.line.emit(execute(self.kind, f, self.params, cancelled=lambda: self._stop))


class PdfToolsDialog(QDialog):
    def __init__(self, parent, settings: QSettings, files: list[str] | None = None):
        super().__init__(parent)
        self.settings = settings
        self.setWindowTitle(tr("Ferramentas de PDF"))
        self.resize(720, 640)
        self._job: _Job | None = None
        lay = QVBoxLayout(self)
        hint = QLabel(tr("Cada ferramenta grava um arquivo novo ao lado do original (…_pesquisavel.pdf, …_compacto.pdf). "
                         "O original não é alterado nem substituído. Tudo roda no seu computador. "
                         "PDFs com assinatura digital: o arquivo novo perde a assinatura; o original continua válido."))
        hint.setWordWrap(True)
        lay.addWidget(hint)

        self.files = QListWidget()
        self.files.setMaximumHeight(110)
        lay.addWidget(self.files)
        row = QHBoxLayout()
        b_add = QPushButton(tr("Adicionar PDFs…"))
        b_add.clicked.connect(self._add)
        b_rm = QPushButton(tr("Remover"))
        b_rm.clicked.connect(self._remove)
        row.addWidget(b_add)
        row.addWidget(b_rm)
        row.addStretch(1)
        lay.addLayout(row)

        self.tabs = QTabWidget()
        lay.addWidget(self.tabs)
        self._tab_searchable()
        self._tab_compress()
        self._tab_name()

        self.progress = QProgressBar()
        self.progress.setRange(0, 1)
        self.progress.setTextVisible(False)
        lay.addWidget(self.progress)
        self.log = QPlainTextEdit()
        self.log.setReadOnly(True)
        lay.addWidget(self.log, 1)
        bottom = QHBoxLayout()
        self.b_stop = QPushButton(tr("Interromper"))
        self.b_stop.setEnabled(False)
        self.b_stop.clicked.connect(self._stop)
        b_close = QPushButton(tr("Fechar"))
        b_close.clicked.connect(self.accept)
        bottom.addStretch(1)
        bottom.addWidget(self.b_stop)
        bottom.addWidget(b_close)
        lay.addLayout(bottom)
        for f in files or []:
            self._add_path(f)

    # ---- abas ----
    def _tab_searchable(self) -> None:
        from . import ocr

        w = QWidget()
        lay = QVBoxLayout(w)
        note = QLabel(tr("Para PDF escaneado (só imagem): grava uma cópia com o texto reconhecido, que dá para buscar e "
                         "copiar. Páginas que já têm texto ficam iguais. Não corrige erros do OCR: confira o resultado."))
        note.setWordWrap(True)
        lay.addWidget(note)
        form = QFormLayout()
        self.lang = QComboBox()
        self.lang.addItem(tr("Automático (português + inglês)"), "auto")
        for code in ocr.tesseract_languages():
            self.lang.addItem(code, code)
        form.addRow(tr("Idioma do OCR:"), self.lang)
        lay.addLayout(form)
        self.b_search = QPushButton(tr("Deixar pesquisável"))
        self.b_search.clicked.connect(lambda: self._start("pesquisavel"))
        lay.addWidget(self.b_search)
        lay.addStretch(1)
        self.tabs.addTab(w, tr("PDF pesquisável"))

    def _tab_compress(self) -> None:
        w = QWidget()
        lay = QVBoxLayout(w)
        note = QLabel(tr("Reduz o tamanho do arquivo diminuindo e recomprimindo as imagens. O texto não muda. "
                         "Com teto de tamanho, o programa aumenta a compressão até caber (ou diz que não deu)."))
        note.setWordWrap(True)
        lay.addWidget(note)
        form = QFormLayout()
        self.level = QComboBox()
        for k, label in LEVEL_LABELS.items():
            self.level.addItem(label, k)
        self.level.setCurrentIndex(1)
        form.addRow(tr("Compressão:"), self.level)
        self.use_max = QCheckBox(tr("Teto de tamanho (MB):"))
        self.max_mb = QDoubleSpinBox()
        self.max_mb.setRange(0.1, 2000.0)
        self.max_mb.setDecimals(1)
        self.max_mb.setValue(5.0)
        self.max_mb.setEnabled(False)
        self.use_max.toggled.connect(self.max_mb.setEnabled)
        form.addRow(self.use_max, self.max_mb)
        self.use_dpi = QCheckBox(tr("Uniformizar a resolução das imagens (DPI):"))
        self.dpi = QSpinBox()
        self.dpi.setRange(30, 1200)
        self.dpi.setValue(150)
        self.dpi.setEnabled(False)
        self.use_dpi.toggled.connect(self.dpi.setEnabled)
        form.addRow(self.use_dpi, self.dpi)
        lay.addLayout(form)
        self.b_compress = QPushButton(tr("Compactar"))
        self.b_compress.clicked.connect(lambda: self._start("compactar"))
        lay.addWidget(self.b_compress)
        lay.addStretch(1)
        self.tabs.addTab(w, tr("Compactar"))

    def _tab_name(self) -> None:
        w = QWidget()
        lay = QVBoxLayout(w)
        note = QLabel(tr("Preencha os dados da obra; o nome do arquivo sai na lógica da ABNT NBR 6023, sem os caracteres "
                         "que a nuvem e o Windows recusam. Vale para o PDF selecionado na lista (ou o primeiro)."))
        note.setWordWrap(True)
        lay.addWidget(note)
        form = QFormLayout()
        self.f_autor = QLineEdit()
        self.f_autor.setPlaceholderText(tr("Maria da Silva; João Souza (separe os autores com “;”)"))
        self.f_titulo = QLineEdit()
        self.f_sub = QLineEdit()
        self.f_ano = QLineEdit()
        self.f_ano.setMaxLength(12)
        self.f_ed = QLineEdit()
        self.f_local = QLineEdit()
        self.f_editora = QLineEdit()
        self.model = QComboBox()
        for k, label in MODEL_LABELS.items():
            self.model.addItem(label, k)
        self.model.setCurrentIndex(1)
        for label, edit in ((tr("Autor(es):"), self.f_autor), (tr("Título:"), self.f_titulo),
                            (tr("Subtítulo:"), self.f_sub), (tr("Ano:"), self.f_ano), (tr("Edição:"), self.f_ed),
                            (tr("Local:"), self.f_local), (tr("Editora:"), self.f_editora)):
            form.addRow(label, edit)
            edit.textChanged.connect(self._preview)
        form.addRow(tr("Modelo:"), self.model)
        self.model.currentIndexChanged.connect(self._preview)
        lay.addLayout(form)
        self.preview = QLabel("")
        self.preview.setWordWrap(True)
        self.preview.setTextInteractionFlags(Qt.TextSelectableByMouse)
        lay.addWidget(self.preview)
        self.move = QCheckBox(tr("Renomear o próprio arquivo (sem marcar, grava uma cópia com o novo nome)"))
        lay.addWidget(self.move)
        self.b_name = QPushButton(tr("Dar o nome"))
        self.b_name.clicked.connect(self._rename)
        lay.addWidget(self.b_name)
        lay.addStretch(1)
        self.tabs.addTab(w, tr("Nome pela ABNT"))
        self._preview()

    # ---- lista ----
    def _add_path(self, path: str) -> None:
        if path and path not in self.paths() and path.lower().endswith(".pdf"):
            self.files.addItem(path)

    def paths(self) -> list[str]:
        return [self.files.item(i).text() for i in range(self.files.count())]

    def _add(self) -> None:
        from .gui import recall_dir, remember_dir

        names, _ = QFileDialog.getOpenFileNames(self, tr("Escolher PDFs"), recall_dir(self.settings, "pdf"),
                                                tr("PDF (*.pdf)"))
        for n in names:
            self._add_path(n)
        if names:
            remember_dir(self.settings, names[0], "pdf")

    def _remove(self) -> None:
        for it in self.files.selectedItems():
            self.files.takeItem(self.files.row(it))

    # ---- ações ----
    def _busy(self, on: bool) -> None:
        for b in (self.b_search, self.b_compress, self.b_name):
            b.setEnabled(not on)
        self.b_stop.setEnabled(on)
        self.progress.setRange(0, 0 if on else 1)

    def _start(self, kind: str) -> None:
        files = self.paths()
        if not files:
            QMessageBox.information(self, tr("Ferramentas de PDF"), tr("Adicione pelo menos um PDF à lista."))
            return
        params = {"lang": self.lang.currentData(), "level": self.level.currentData(),
                  "max_mb": self.max_mb.value() if self.use_max.isChecked() else None,
                  "dpi": self.dpi.value() if self.use_dpi.isChecked() else None}
        self._job = _Job(kind, files, params)
        self._job.line.connect(self.log.appendPlainText)
        self._job.finished.connect(lambda: self._busy(False))
        self._busy(True)
        self._job.start()

    def _stop(self) -> None:
        if self._job:
            self._job.stop()

    def reference(self) -> Reference:
        return Reference(self.f_autor.text(), self.f_titulo.text(), self.f_ano.text(), self.f_sub.text(),
                         self.f_ed.text(), self.f_local.text(), self.f_editora.text())

    def _preview(self) -> None:
        try:
            self.preview.setText(tr("Nome do arquivo: {0}").format(
                pdftools.abnt_name(self.reference(), self.model.currentData()) + ".pdf"))
        except PdfToolError as exc:
            self.preview.setText(str(exc))

    def _target(self) -> str | None:
        item = self.files.currentItem() or (self.files.item(0) if self.files.count() else None)
        return item.text() if item else None

    def _rename(self) -> str:
        """Dá o nome ao PDF selecionado. Devolve o texto mostrado (os testes conferem)."""
        src = self._target()
        if not src:
            msg = tr("Adicione pelo menos um PDF à lista.")
            QMessageBox.information(self, tr("Ferramentas de PDF"), msg)
            return msg
        try:
            new = pdftools.rename_by_abnt(src, self.reference(), self.model.currentData(), move=self.move.isChecked())
        except (PdfToolError, OSError) as exc:
            msg = f"✘ {Path(src).name}: {exc}"
        else:
            msg = f"✔ {Path(src).name} → {new.name}"
            if self.move.isChecked():                      # o arquivo mudou de nome: a lista acompanha
                row = self.paths().index(src)
                self.files.item(row).setText(str(new))
        self.log.appendPlainText(msg)
        return msg

    def done(self, r: int) -> None:
        if self._job and self._job.isRunning():
            self._job.stop()
            self._job.wait(5000)
        super().done(r)
