# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 dontstopbelieve — Markinho
"""Janelas das ferramentas: Copiar para IA, Exportar como skill, Dividir por títulos, Pasta monitorada,
Relatório de erro e Primeira abertura."""
from __future__ import annotations

from .i18n import num, plural, tr

import html
from pathlib import Path

from PySide6.QtCore import QSettings, Qt, QTimer
from PySide6.QtGui import QGuiApplication
from PySide6.QtWidgets import (
    QButtonGroup, QCheckBox, QComboBox, QDialog, QDialogButtonBox, QFileDialog, QFormLayout, QFrame, QGroupBox,
    QHBoxLayout, QLabel, QLineEdit, QListWidget, QListWidgetItem, QMessageBox, QPlainTextEdit, QPushButton,
    QRadioButton, QSpinBox, QVBoxLayout,
)


WARN_STYLE = ("QLabel{background: #fff3cd; color: #3d2e00; border: 1px solid #e0b100; border-radius: 4px; "
              "padding: 6px;}")


def anon_warning(text: str | None = None) -> QLabel:
    """Quadro amarelo com o aviso de responsabilidade da anonimização (sempre visível, não é dica)."""
    from .anonymize import DISCLAIMER

    lb = QLabel("⚠ <b>" + (text or DISCLAIMER) + "</b>")
    lb.setWordWrap(True)
    lb.setStyleSheet(WARN_STYLE)
    return lb


def _hint(text: str) -> QLabel:
    lb = QLabel(text)
    lb.setWordWrap(True)
    lb.setProperty("hint", "small")
    return lb


# --------------------------------------------------------------------------- #
# Copiar para IA
# --------------------------------------------------------------------------- #
class AiCopyDialog(QDialog):
    """Texto enxuto para colar no ChatGPT, Claude, Gemini…, com tokens e divisão em partes."""

    def __init__(self, parent, markdown: str, settings: QSettings, selection: bool = False):
        from .aitools import LIMITS, estimate_tokens, prepare

        super().__init__(parent)
        self.setWindowTitle(tr("Copiar para IA"))
        self.resize(580, 480)
        self.settings = settings
        self.text = prepare(markdown)
        lay = QVBoxLayout(self)
        tokens = estimate_tokens(self.text)
        lay.addWidget(QLabel(tr("<b>Copiar o texto para colar no ChatGPT, Claude, Gemini…</b>")))
        if selection:                       # deixa claro que é só o pedaço marcado, não o documento todo
            lay.addWidget(anon_warning(tr("Só o trecho que você selecionou (não o documento inteiro). Para copiar "
                                          "tudo, feche, clique no texto sem selecionar nada e abra de novo.")))
        lay.addWidget(_hint(tr("O Markinho <b>não usa IA nem gasta tokens</b> aqui: ele só prepara o texto (tira "
                            "imagens, comentários e marcas de página) e copia para a área de transferência. "
                            "O Markinho não envia nada para a internet.")))
        size = QLabel(tr('Tamanho do texto: <b>{0} caracteres ≈ {1} tokens</b>').format(num(len(self.text)), num(tokens)))
        lay.addWidget(size)
        lay.addWidget(_hint(tr("“Tokens” são a medida de tamanho que os assistentes de IA usam. Cada assistente tem um "
                            "limite por mensagem; se o texto passar do limite, divida em partes e cole uma por vez. "
                            "A contagem é uma estimativa.")))
        row = QHBoxLayout()
        row.addWidget(QLabel(tr("Se for grande demais, dividir em partes de até:")))
        self.limit = QComboBox()
        for label, val in LIMITS:
            self.limit.addItem(label, val)
        self.limit.addItem(tr("Outro valor…"), -1)
        self.custom = QSpinBox()
        self.custom.setRange(1_000, 2_000_000)
        self.custom.setSingleStep(1_000)
        self.custom.setSuffix(tr(" tokens"))
        self.custom.setValue(int(settings.value("ai/custom", 50_000)))
        saved = int(settings.value("ai/limit", 0))
        i = self.limit.findData(saved)
        self.limit.setCurrentIndex(i if i >= 0 else self.limit.count() - 1)
        row.addWidget(self.limit, 1)
        row.addWidget(self.custom)
        lay.addLayout(row)
        self.parts_list = QListWidget()
        lay.addWidget(self.parts_list, 1)
        self.status = _hint("")
        lay.addWidget(self.status)
        bb = QDialogButtonBox(QDialogButtonBox.Close)
        bb.button(QDialogButtonBox.Close).setText(tr("Fechar"))
        self.copy_btn = bb.addButton(tr("Copiar parte selecionada"), QDialogButtonBox.ActionRole)
        self.copy_btn.clicked.connect(self._copy_selected)
        bb.rejected.connect(self.reject)
        lay.addWidget(bb)
        self.limit.currentIndexChanged.connect(self._refresh)
        self.custom.valueChanged.connect(self._refresh)
        self.parts_list.itemDoubleClicked.connect(lambda _i: self._copy_selected())
        self._refresh()

    def _max_tokens(self) -> int:
        v = self.limit.currentData()
        return self.custom.value() if v == -1 else int(v)

    def _refresh(self) -> None:
        from .aitools import estimate_tokens, split_for_ai

        self.custom.setVisible(self.limit.currentData() == -1)
        self.settings.setValue("ai/limit", self.limit.currentData())
        self.settings.setValue("ai/custom", self.custom.value())
        self.parts = split_for_ai(self.text, self._max_tokens())
        self.parts_list.clear()
        for k, p in enumerate(self.parts, 1):
            label = tr("Texto inteiro") if len(self.parts) == 1 else tr('Parte {0} de {1}').format(k, len(self.parts))
            it = QListWidgetItem(tr('{0} — ≈ {1} tokens').format(label, num(estimate_tokens(p))))
            it.setData(Qt.UserRole, k - 1)
            self.parts_list.addItem(it)
        self.parts_list.setCurrentRow(0)
        self.copy_btn.setText(tr("Copiar texto") if len(self.parts) == 1 else tr("Copiar parte selecionada"))
        if len(self.parts) == 1:
            limit = self._max_tokens()
            self.status.setText(tr("O texto cabe inteiro numa mensagem: não precisa dividir.") if limit else
                                tr("Texto inteiro, sem divisão."))
        else:
            self.status.setText(tr('O texto foi dividido em {0} partes. Cole em ordem, uma por mensagem; cada parte avisa o assistente para esperar a última antes de responder. Duplo clique copia.').format(len(self.parts)))

    def _copy_selected(self) -> None:
        it = self.parts_list.currentItem()
        k = it.data(Qt.UserRole) if it else 0
        QGuiApplication.clipboard().setText(self.parts[k])
        what = tr("Texto copiado") if len(self.parts) == 1 else tr("Parte {0} copiada").format(k + 1)
        self.status.setText(tr("✓ {0}. Cole no assistente com Ctrl+V.").format(what))
        if k + 1 < len(self.parts):
            self.parts_list.setCurrentRow(k + 1)


# --------------------------------------------------------------------------- #
# Exportar como skill para IA
# --------------------------------------------------------------------------- #
class SkillDialog(QDialog):
    """Pacote “skill” (SKILL.md + capítulos) para assistentes consultarem o documento sob demanda."""

    DEST_FOLDER, DEST_ZIP, DEST_CLAUDE = 0, 1, 2

    def __init__(self, parent, current: tuple[str, str] | None, all_docs: list[tuple[str, str]],
                 settings: QSettings, start_dir: str):
        super().__init__(parent)
        self.setWindowTitle(tr("Exportar como skill para IA"))
        self.resize(640, 560)
        self.current, self.all_docs, self.settings = current, all_docs, settings
        self.pack = None
        self._name_edited = self._desc_edited = False
        lay = QVBoxLayout(self)
        lay.addWidget(QLabel(tr("<b>Transformar o documento numa skill que o assistente de IA consulta quando precisa</b>")))
        lay.addWidget(_hint(tr("Cria um índice (SKILL.md) e um arquivo por capítulo. O assistente (Claude Code, "
                               "Claude.ai, Codex, Copilot…) lê o índice e abre só o capítulo de que precisa, em vez de "
                               "carregar o documento inteiro — gasta bem menos tokens e responde pelo texto real. "
                               "Feito aqui, sem IA e sem internet: os capítulos vêm dos títulos do documento.")))
        lay.addWidget(_hint(tr("O Markinho só cria os arquivos aqui. Se você usar a skill num assistente on-line "
                               "(Claude.ai, por exemplo), o texto dos capítulos vai para esse serviço — em documentos "
                               "sigilosos, anonimize antes.")))
        form = QFormLayout()
        self.scope = QComboBox()
        if current is not None:
            self.scope.addItem(tr("Documento atual"), "current")
        if len(all_docs) > 1:
            self.scope.addItem(tr("Todos os documentos convertidos ({0}) numa skill só").format(len(all_docs)), "all")
        form.addRow(tr("O que exportar"), self.scope)
        self.name = QLineEdit()
        self.name.setToolTip(tr("Letras minúsculas sem acento, números e hífens. Vira o comando no assistente (ex.: /manual-do-produto)."))
        self.name.textEdited.connect(lambda _t: setattr(self, "_name_edited", True))
        form.addRow(tr("Nome da skill:"), self.name)
        self.desc = QPlainTextEdit()
        self.desc.setFixedHeight(70)
        self.desc.setToolTip(tr("O assistente lê esta frase para decidir quando usar a skill: diga do que o documento trata."))
        self.desc.textChanged.connect(self._desc_changed)
        form.addRow(tr("Descrição:"), self.desc)
        lay.addLayout(form)
        self.preview = _hint("")
        lay.addWidget(self.preview)
        box = QGroupBox(tr("Onde salvar"))
        bl = QVBoxLayout(box)
        self.dest = QButtonGroup(self)
        opts = [(self.DEST_FOLDER, tr("Numa pasta (para copiar para a pasta de skills do seu assistente)")),
                (self.DEST_ZIP, tr("Arquivo .zip (para enviar nas configurações do Claude.ai, na parte de Skills)")),
                (self.DEST_CLAUDE, tr("Instalar direto no Claude Code deste computador ({0})").format(
                    self._claude_dir_label()))]
        for val, text in opts:
            rb = QRadioButton(text)
            self.dest.addButton(rb, val)
            bl.addWidget(rb)
        saved = int(settings.value("skill/dest", self.DEST_FOLDER) or 0)
        (self.dest.button(saved) or self.dest.button(self.DEST_FOLDER)).setChecked(True)
        row = QHBoxLayout()
        self.folder = QLineEdit(start_dir)
        b = QPushButton("…")
        b.setFixedWidth(32)
        b.clicked.connect(self._pick)
        row.addWidget(self.folder)
        row.addWidget(b)
        bl.addLayout(row)
        lay.addWidget(box)
        self.dest.idToggled.connect(lambda _i, _on: self._dest_changed())
        bb = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        self.ok = bb.button(QDialogButtonBox.Ok)
        self.ok.setText(tr("Criar skill"))
        bb.accepted.connect(self._save)
        bb.rejected.connect(self.reject)
        lay.addWidget(bb)
        self.scope.currentIndexChanged.connect(lambda _i: self._rebuild(reset=True))
        self._dest_changed()
        self._rebuild(reset=True)

    @staticmethod
    def _claude_dir_label() -> str:
        from .skillpack import claude_code_dir

        p = claude_code_dir()
        try:
            return "~/" + p.relative_to(Path.home()).as_posix()
        except ValueError:
            return str(p)

    def _docs(self) -> list[tuple[str, str]]:
        if self.scope.currentData() == "current" and self.current is not None:
            return [self.current]
        return self.all_docs

    def _desc_changed(self) -> None:
        if not getattr(self, "_filling", False):
            self._desc_edited = True

    def _rebuild(self, reset: bool = False) -> None:
        from .skillpack import build_skill, summary

        if reset:
            self._name_edited = self._desc_edited = False
        try:
            self.pack = build_skill(self._docs(), self.name.text() if self._name_edited else "",
                                    description=self.desc.toPlainText() if self._desc_edited else "")
        except ValueError as exc:
            self.pack = None
            self.preview.setText(str(exc))
            self.ok.setEnabled(False)
            return
        self.ok.setEnabled(True)
        if not self._name_edited:
            self.name.setText(self.pack.name)
        if not self._desc_edited:
            self._filling = True
            self.desc.setPlainText(self.pack.description)
            self._filling = False
        self.preview.setText(summary(self.pack))

    def _dest_changed(self) -> None:
        self.folder.setEnabled(self.dest.checkedId() != self.DEST_CLAUDE)

    def _pick(self) -> None:
        d = QFileDialog.getExistingDirectory(self, tr("Pasta de destino"), self.folder.text())
        if d:
            from .gui import remember_dir

            remember_dir(self.settings, d, "save")
            self.folder.setText(d)

    def target(self) -> Path:
        """Pasta da skill (ou arquivo .zip) que será gravado."""
        from .skillpack import claude_code_dir, skill_name

        name = skill_name(self.name.text())
        dest = self.dest.checkedId()
        if dest == self.DEST_CLAUDE:
            return claude_code_dir() / name
        if dest == self.DEST_ZIP:
            return Path(self.folder.text()) / f"{name}.zip"
        return Path(self.folder.text()) / name

    def _save(self) -> None:
        from .skillpack import to_zip, write_folder

        self._rebuild()                       # pega o nome e a descrição como estão agora
        if self.pack is None:
            return
        target = self.target()
        if target.exists():
            ask = QMessageBox.question(self, tr("Exportar como skill para IA"),
                                       tr("{0} já existe. Substituir os arquivos da skill?").format(target))
            if ask != QMessageBox.Yes:
                return
        try:
            target.parent.mkdir(parents=True, exist_ok=True)
            if self.dest.checkedId() == self.DEST_ZIP:
                target.write_bytes(to_zip(self.pack))
            else:
                write_folder(self.pack, target.parent, replace=True)
        except OSError as exc:
            QMessageBox.critical(self, tr("Exportar como skill para IA"), tr("Não foi possível salvar:\n{0}").format(exc))
            return
        self.settings.setValue("skill/dest", self.dest.checkedId())
        how = {self.DEST_FOLDER: tr("Copie a pasta para a pasta de skills do seu assistente (no Claude Code: "
                                    "~/.claude/skills; em outros: veja a documentação dele)."),
               self.DEST_ZIP: tr("No Claude.ai, envie o .zip nas configurações, na parte de Skills."),
               self.DEST_CLAUDE: tr("Abra o Claude Code de novo e peça, por exemplo: “/{0} do que trata o capítulo 2?”").format(
                   self.pack.name)}[self.dest.checkedId()]
        QMessageBox.information(self, tr("Exportar como skill para IA"),
                                tr("Skill criada em:\n{0}\n\n{1}").format(target, how))
        self.accept()


# --------------------------------------------------------------------------- #
# Atualizações (sem internet: só lembra e abre a página se a pessoa clicar)
# --------------------------------------------------------------------------- #
class UpdateDialog(QDialog):
    """Ajuda > Procurar atualizações… e o lembrete a cada 2 meses."""

    def __init__(self, parent, settings: QSettings, reminder: bool = False):
        from . import __version__
        from .edition import label
        from .updates import RELEASES_URL, build_date

        super().__init__(parent)
        self.settings = settings
        self.setWindowTitle(tr("Atualizações do Markinho"))
        self.resize(520, 300)
        lay = QVBoxLayout(self)
        built = build_date()
        from .i18n import language

        when = (built.strftime("%d/%m/%Y") if language() in ("pt", "es") else built.isoformat()) if built else ""
        version = tr("Versão instalada: <b>{0}</b> · edição {1}").format(__version__, label())
        if when:
            version += tr(" · de {0}").format(when)
        head = tr("<h3>Hora de conferir se há uma versão nova</h3>") if reminder else tr("<h3>Procurar atualizações</h3>")
        lay.addWidget(QLabel(head + version))
        lay.addWidget(_hint(tr("Por cuidado com a sua privacidade, o Markinho <b>não acessa a internet sozinho</b> — por isso ele "
                               "não sabe sozinho se saiu uma versão nova (com correções e melhorias). Confira de vez em "
                               "quando a página de versões do projeto no GitHub; para atualizar, baixe o instalador da "
                               "mesma edição e instale por cima: as suas configurações são mantidas.")))
        link = QLabel(f"<a href='{RELEASES_URL}'>{RELEASES_URL}</a>")
        link.setTextInteractionFlags(Qt.TextBrowserInteraction)
        link.linkActivated.connect(lambda _u: self.open_page())
        lay.addWidget(link)
        self.remind = QCheckBox(tr("Lembrar a cada 2 meses"))
        self.remind.setChecked(not settings.value("updates/never", False, type=bool))
        lay.addWidget(self.remind)
        bb = QDialogButtonBox()
        b_open = bb.addButton(tr("Abrir a página de versões"), QDialogButtonBox.AcceptRole)
        b_open.clicked.connect(self.open_page)
        bb.addButton(tr("Lembrar depois") if reminder else tr("Fechar"), QDialogButtonBox.RejectRole)
        bb.rejected.connect(self.reject)
        lay.addWidget(bb)
        self.finished.connect(lambda _r: self._save())

    def _save(self) -> None:
        from .updates import snooze

        self.settings.setValue("updates/never", not self.remind.isChecked())
        snooze(self.settings)                     # o próximo lembrete conta a partir de hoje

    def open_page(self) -> None:
        from PySide6.QtCore import QUrl
        from PySide6.QtGui import QDesktopServices

        from .updates import RELEASES_URL

        QDesktopServices.openUrl(QUrl(RELEASES_URL))     # só quando a pessoa clica
        self.accept()


# --------------------------------------------------------------------------- #
# Guia (Ajuda > Guia do Markinho, F1)
# --------------------------------------------------------------------------- #
def guide_markdown(lang: str | None = None) -> str:
    """Texto do guia no idioma da interface (português se faltar o arquivo do idioma)."""
    from .i18n import language

    lang = lang or language()
    base = Path(__file__).resolve().parent / "resources" / "guia"
    for name in (f"guia_{lang}.md", "guia_pt.md"):
        f = base / name
        if f.is_file():
            return f.read_text(encoding="utf-8")
    return ""


def guide_sections(md: str) -> list[tuple[str, str]]:
    """(título, âncora) de cada assunto do guia (os “## …”)."""
    import re
    import unicodedata

    out = []
    for m in re.finditer(r"^## (.+)$", md, re.M):
        title = m.group(1).strip()
        slug = unicodedata.normalize("NFKD", title).encode("ascii", "ignore").decode().lower()
        out.append((title, re.sub(r"[^a-z0-9]+", "-", slug).strip("-")))
    return out


class GuideDialog(QDialog):
    """Guia com exemplos simples: assuntos à esquerda, texto à direita. Funciona sem internet."""

    def __init__(self, parent=None, lang: str | None = None):
        import html
        import re

        import markdown as md_lib
        from PySide6.QtWidgets import QSplitter, QTextBrowser

        super().__init__(parent)
        self.setWindowTitle(tr("Guia do Markinho"))
        self.resize(980, 700)
        text = guide_markdown(lang)
        self.sections = guide_sections(text)
        body = md_lib.markdown(text, extensions=["tables"])
        # cada assunto ganha uma âncora para a lista da esquerda levar até ele
        slugs = iter(a for _t, a in self.sections)
        body = re.sub(r"<h2>", lambda m: f'<h2><a name="{html.escape(next(slugs, ""))}"></a>', body)
        from .guide_search import build_index

        self.index = build_index(text, self.sections)
        lay = QVBoxLayout(self)
        # busca: a pessoa escreve a dúvida como falaria; a lista da esquerda passa a mostrar os trechos que respondem
        self.search = QLineEdit()
        self.search.setPlaceholderText(tr("Pergunte ou digite uma palavra — ex.: como escondo o CPF? · passar "
                                          "para planilha · documento escaneado"))
        self.search.setClearButtonEnabled(True)
        self._typing = QTimer(self, singleShot=True, interval=250, timeout=self._do_search)
        self.search.textChanged.connect(lambda _t: self._typing.start())
        self.search.returnPressed.connect(self._do_search)
        lay.addWidget(self.search)
        split = QSplitter()
        self.topics = QListWidget()
        self.topics.setWordWrap(True)                     # títulos longos quebram a linha em vez de cortar
        self.topics.setMinimumWidth(240)
        self.topics.currentRowChanged.connect(self._go)
        self._show_topics()
        self.view = QTextBrowser()
        self.view.setOpenExternalLinks(False)
        self.view.document().setDefaultStyleSheet("h1{font-size:20px} h2{font-size:17px;margin-top:18px} "
                                                  "code{background:palette(alternate-base)} p,li{line-height:140%}")
        self.view.setHtml(body)
        split.addWidget(self.topics)
        split.addWidget(self.view)
        split.setStretchFactor(1, 1)
        split.setSizes([260, 720])
        lay.addWidget(split, 1)
        bb = QDialogButtonBox(QDialogButtonBox.Close)
        bb.rejected.connect(self.reject)
        lay.addWidget(bb)

    def _show_topics(self) -> None:
        """Lista normal: os assuntos do guia."""
        self.results = None
        self.topics.blockSignals(True)
        self.topics.clear()
        for title, _anchor in self.sections:
            self.topics.addItem(title)
        self.topics.blockSignals(False)

    def _do_search(self) -> None:
        from .guide_search import search, snippet

        query = self.search.text().strip()
        if not query:
            self._show_topics()
            return
        self.results = [(p, query) for _score, p in search(self.index, query)]
        self.topics.blockSignals(True)
        self.topics.clear()
        if not self.results:
            item = QListWidgetItem(tr("Nada encontrado. Tente outras palavras (ex.: “anonimizar”, “Excel”, "
                                      "“escaneado”) ou escolha um assunto apagando a busca."))
            item.setFlags(Qt.NoItemFlags)
            self.topics.addItem(item)
        for p, q in self.results:
            self.topics.addItem(f"▸ {p.section}\n{snippet(p.text, q, 110)}")
        self.topics.blockSignals(False)
        if self.results:
            self.topics.setCurrentRow(0)                    # já mostra a melhor resposta

    def _go(self, row: int) -> None:
        if self.results:                                    # resultado da busca: vai ao trecho e destaca a palavra
            if 0 <= row < len(self.results):
                self._show_passage(*self.results[row])
            return
        if 0 <= row < len(self.sections):
            self.view.scrollToAnchor(self.sections[row][1])

    def _show_passage(self, passage, query: str) -> None:
        from PySide6.QtGui import QTextCursor

        from .guide_search import first_hit

        doc = self.view.document()
        start = doc.find(passage.text[:60])                 # o próprio trecho, quando dá para achar inteiro
        if start.isNull():
            start = doc.find(passage.section)
        word = first_hit(passage.text, query)
        found = doc.find(word, start.selectionStart()) if word and not start.isNull() else start
        cur = found if not found.isNull() else start
        if cur.isNull():
            self.view.scrollToAnchor(passage.anchor)
            return
        self.view.scrollToAnchor(passage.anchor)
        self.view.setTextCursor(QTextCursor(cur))           # seleção = destaque da palavra encontrada
        self.view.ensureCursorVisible()


# --------------------------------------------------------------------------- #
# Pacotes extras (modelos opcionais)
# --------------------------------------------------------------------------- #
class PacksDialog(QDialog):
    """Ferramentas > Pacotes extras: o que cada um faz, para quem serve e instalar a partir do .zip."""

    def __init__(self, parent):
        from . import __version__
        from .packs import PACKS, available

        super().__init__(parent)
        self.setWindowTitle(tr("Pacotes extras"))
        self.resize(640, 640)
        self.version = __version__
        lay = QVBoxLayout(self)
        lay.addWidget(QLabel(tr("<h3>Pacotes extras</h3>")))
        lay.addWidget(_hint(tr("Recursos de IA que poucas pessoas usam vêm à parte, para o instalador ficar menor. "
                               "Instale só se precisar: <b>baixe o arquivo .zip uma vez</b> na página de versões "
                               "(pelo navegador) e escolha “Instalar de um arquivo…”. Depois ele fica no "
                               "computador e funciona sem internet. O Markinho não baixa nada sozinho.")))
        self.status: dict[str, QLabel] = {}
        self.remove_btn: dict[str, QPushButton] = {}
        for pk in PACKS:
            box = QGroupBox(tr("{0} (~{1} MB)").format(pk.name, num(pk.size_mb)))
            bl = QVBoxLayout(box)
            st = QLabel()
            self.status[pk.id] = st
            bl.addWidget(st)
            for text in (pk.what, pk.who, pk.skip):
                bl.addWidget(_hint(text))
            if not available(pk):
                bl.addWidget(anon_warning(pk.need))
            row = QHBoxLayout()
            b_inst = QPushButton(tr("Instalar de um arquivo…"))
            b_inst.setEnabled(available(pk))
            b_inst.clicked.connect(lambda _c=False, p=pk: self.install(p))
            b_get = QPushButton(tr("Abrir a página de download"))
            b_get.clicked.connect(lambda _c=False, p=pk: self.open_page(p))
            b_rm = QPushButton(tr("Remover"))
            b_rm.clicked.connect(lambda _c=False, p=pk: self.remove(p))
            self.remove_btn[pk.id] = b_rm
            row.addWidget(b_inst)
            row.addWidget(b_get)
            row.addStretch(1)
            row.addWidget(b_rm)
            bl.addLayout(row)
            lay.addWidget(box)
        lay.addStretch(1)
        bb = QDialogButtonBox(QDialogButtonBox.Close)
        bb.rejected.connect(self.reject)
        lay.addWidget(bb)
        self.refresh()

    def refresh(self) -> None:
        from .packs import PACKS, installed, outdated, removable, version_text

        for pk in PACKS:
            text = html.escape(version_text(pk))
            if outdated(pk):
                text = "⚠ " + text
            elif installed(pk):
                text = "✔ <b>" + text + "</b>"
            self.status[pk.id].setText(text)
            self.remove_btn[pk.id].setEnabled(removable(pk))

    def open_page(self, pk) -> None:
        from PySide6.QtCore import QUrl
        from PySide6.QtGui import QDesktopServices

        from .packs import PACKS_PAGE

        QDesktopServices.openUrl(QUrl(PACKS_PAGE))     # o navegador baixa, não o Markinho

    def install(self, pk, path: str | None = None) -> bool:
        from PySide6.QtWidgets import QApplication, QProgressDialog

        from .packs import PackError, install_from_zip

        if path is None:
            path, _f = QFileDialog.getOpenFileName(self, tr("Escolha o arquivo do pacote"), str(Path.home()),
                                                   tr("Pacote do Markinho (*.zip)"))
            if not path:
                return False
        from .packs import is_official

        try:
            official = is_official(path)
        except PackError as exc:
            QMessageBox.warning(self, tr("Pacotes extras"), tr("Não foi possível instalar: {0}").format(exc))
            return False
        if not official and QMessageBox.question(
                self, tr("Pacotes extras"),
                tr("Este arquivo não é um dos pacotes publicados pelo Markinho: o conteúdo não confere com o oficial. "
                   "Ele pode ter sido feito por outra pessoa ou por um programa. Instalar mesmo assim?\n\nSó "
                   "continue se você mesmo baixou das Releases do Markinho."),
                QMessageBox.Yes | QMessageBox.No, QMessageBox.No) != QMessageBox.Yes:
            return False
        prog = QProgressDialog(tr("Conferindo e instalando o pacote…"), "", 0, 1000, self)
        prog.setCancelButton(None)
        prog.setWindowModality(Qt.WindowModal)
        prog.setMinimumDuration(0)
        last = [-1]

        def step(done: int, total: int) -> None:
            v = int(done * 1000 / max(total, 1))
            if v != last[0]:
                last[0] = v
                prog.setValue(v)
                QApplication.processEvents()

        try:
            got = install_from_zip(path, step)
        except (PackError, OSError) as exc:
            prog.close()
            QMessageBox.warning(self, tr("Pacotes extras"), tr("Não foi possível instalar: {0}").format(exc))
            return False
        prog.close()
        self.refresh()
        msg = tr("Pacote “{0}” instalado. Ele fica no computador e funciona sem internet.").format(got.name)
        if got.id != pk.id:
            msg += "\n" + tr("(O arquivo escolhido era de outro pacote.)")
        QMessageBox.information(self, tr("Pacotes extras"), msg)
        return True

    def remove(self, pk) -> None:
        from .packs import uninstall

        if QMessageBox.question(self, tr("Pacotes extras"),
                                tr("Remover o pacote “{0}”? Para usá-lo de novo, será preciso instalar o .zip "
                                   "outra vez.").format(pk.name)) != QMessageBox.Yes:
            return
        uninstall(pk)
        self.refresh()


# --------------------------------------------------------------------------- #
# Dividir por títulos
# --------------------------------------------------------------------------- #
class SplitDialog(QDialog):
    def __init__(self, parent, markdown: str, assets: dict[str, bytes], settings: QSettings, start_dir: str):
        super().__init__(parent)
        self.setWindowTitle(tr("Dividir por títulos"))
        self.md, self.assets, self.settings = markdown, assets, settings
        lay = QVBoxLayout(self)
        lay.addWidget(_hint(tr("Cria um arquivo .md para cada capítulo ou seção, numerados na ordem "
                            "(01_Introdução.md, 02_…). Útil para Obsidian, documentação e IA.")))
        form = QFormLayout()
        self.level = QComboBox()
        self.level.addItem(tr("Títulos de nível 1 (# Capítulo)"), 1)
        self.level.addItem(tr("Títulos de nível 1 e 2 (## Seção)"), 2)
        self.level.addItem(tr("Títulos de nível 1 a 3"), 3)
        form.addRow(tr("Cortar em:"), self.level)
        row = QHBoxLayout()
        self.folder = QLineEdit(start_dir)
        b = QPushButton("…")
        b.setFixedWidth(32)
        b.clicked.connect(self._pick)
        row.addWidget(self.folder)
        row.addWidget(b)
        form.addRow(tr("Pasta:"), row)
        lay.addLayout(form)
        self.preview = _hint("")
        lay.addWidget(self.preview)
        bb = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        bb.button(QDialogButtonBox.Ok).setText(tr("Dividir e salvar"))
        bb.accepted.connect(self._save)
        bb.rejected.connect(self.reject)
        lay.addWidget(bb)
        self.level.currentIndexChanged.connect(self._update)
        self._update()

    def _pick(self) -> None:
        d = QFileDialog.getExistingDirectory(self, tr("Pasta para os arquivos"), self.folder.text())
        if d:
            from .gui import remember_dir

            remember_dir(self.settings, d, "save")
            self.folder.setText(d)

    def _update(self) -> None:
        from .splitter import split_by_headings

        self.parts = split_by_headings(self.md, self.level.currentData())
        names = ", ".join(t for t, _ in self.parts[:6]) + ("…" if len(self.parts) > 6 else "")
        self.preview.setText(plural(len(self.parts), tr("1 arquivo: {1}"), tr("{0} arquivos: {1}")).replace("{1}", names))

    def _save(self) -> None:
        from .assets import write_assets
        from .naming import clean

        folder = Path(self.folder.text())
        try:
            folder.mkdir(parents=True, exist_ok=True)
            digits = max(2, len(str(len(self.parts))))
            written = 0
            for k, (title, text) in enumerate(self.parts, 1):
                name = f"{k:0{digits}d}_{clean(title) or 'parte'}.md"
                target = folder / name
                n = 2
                while target.exists():
                    target = folder / f"{Path(name).stem}_{n}.md"
                    n += 1
                target.write_text(text, encoding="utf-8")
                if self.assets:
                    write_assets(text, self.assets, folder)        # só as imagens usadas nesta parte
                written += 1
        except OSError as exc:
            QMessageBox.critical(self, tr("Dividir por títulos"), tr('Não foi possível salvar:\n{0}').format(exc))
            return
        QMessageBox.information(self, tr("Dividir por títulos"),
                                plural(written, tr("1 arquivo salvo em:\n{1}"), tr("{0} arquivos salvos em:\n{1}"))
                                .replace("{1}", str(folder)))
        self.accept()


# --------------------------------------------------------------------------- #
# Pasta monitorada
# --------------------------------------------------------------------------- #
class WatchDialog(QDialog):
    def __init__(self, parent, settings: QSettings):
        super().__init__(parent)
        self.setWindowTitle(tr("Pasta monitorada"))
        self.settings = settings
        lay = QVBoxLayout(self)
        lay.addWidget(_hint(tr("Enquanto o Markinho estiver aberto, todo arquivo novo que aparecer na pasta "
                            "(baixado, escaneado, copiado…) é convertido sozinho com as configurações atuais. "
                            "Os arquivos que já estavam lá não são convertidos.")))
        self.enabled = QCheckBox(tr("Monitorar a pasta"))
        self.enabled.setChecked(settings.value("watch/enabled", False, type=bool))
        lay.addWidget(self.enabled)
        form = QFormLayout()
        self.folder = self._row(form, tr("Pasta:"), settings.value("watch/folder", str(Path.home() / "Downloads")))
        self.same = QCheckBox(tr("Salvar o .md na mesma pasta"))
        self.same.setChecked(settings.value("watch/same", True, type=bool))
        form.addRow(self.same)
        self.out = self._row(form, tr("Salvar em:"), settings.value("watch/out", str(Path.home() / "Documents" / "Markinho")))
        self.same.toggled.connect(lambda v: self.out.setEnabled(not v))
        self.out.setEnabled(not self.same.isChecked())
        lay.addLayout(form)
        bb = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        bb.accepted.connect(self._ok)
        bb.rejected.connect(self.reject)
        lay.addWidget(bb)

    def _row(self, form, label, value) -> QLineEdit:
        row = QHBoxLayout()
        edit = QLineEdit(value)
        b = QPushButton("…")
        b.setFixedWidth(32)
        b.clicked.connect(lambda: (d := QFileDialog.getExistingDirectory(self, label, edit.text())) and edit.setText(d))
        row.addWidget(edit)
        row.addWidget(b)
        form.addRow(label, row)
        return edit

    def _ok(self) -> None:
        if self.enabled.isChecked() and not Path(self.folder.text()).is_dir():
            QMessageBox.warning(self, tr("Pasta monitorada"), tr("A pasta escolhida não existe."))
            return
        s = self.settings
        s.setValue("watch/enabled", self.enabled.isChecked())
        s.setValue("watch/folder", self.folder.text())
        s.setValue("watch/same", self.same.isChecked())
        s.setValue("watch/out", self.out.text())
        self.accept()


# --------------------------------------------------------------------------- #
# Relatório de erro
# --------------------------------------------------------------------------- #
class ErrorReportDialog(QDialog):
    def __init__(self, parent, settings: QSettings):
        from .diagnostics import report_text

        super().__init__(parent)
        self.setWindowTitle(tr("Relatório de erro"))
        self.resize(720, 560)
        lay = QVBoxLayout(self)
        lay.addWidget(_hint(tr("<b>O que este relatório contém:</b> versão e edição do Markinho; sistema, processador, "
                            "memória, idioma e tela; motores disponíveis; recursos ligados (MCP, pacotes extras, decisões "
                            "de alerta lembradas); suas configurações (sem pastas); um resumo de cada documento aberto "
                            "(motor, tempo, quantidade de avisos, cobertura do texto, correções, anonimização e o alerta "
                            "de manipulação da IA — tipos, quantidade e a sua decisão); e os erros desde que o programa "
                            "foi aberto — nome, tipo e tamanho do arquivo, a mensagem, detalhes técnicos e a "
                            "configuração usada naquela conversão. <b>Não contém o conteúdo dos documentos nem os "
                            "trechos dos alertas</b>, e o nome do seu usuário do computador é omitido.<br>"
                            "<b>Nada é enviado:</b> você confere, salva e decide se manda ao suporte. "
                            "Veja Ajuda > Privacidade.")))
        self.settings = settings
        self.hide = QCheckBox(tr("Esconder os nomes dos arquivos (trocar por arquivo1.pdf, arquivo2.docx…)"))
        self.hide.toggled.connect(lambda v: self.text.setPlainText(report_text(self.settings, hide_names=v)))
        lay.addWidget(self.hide)
        self.text = QPlainTextEdit(report_text(settings))
        self.text.setReadOnly(True)
        lay.addWidget(self.text, 1)
        bb = QDialogButtonBox(QDialogButtonBox.Close)
        save = bb.addButton(tr("Salvar…"), QDialogButtonBox.ActionRole)
        copy = bb.addButton(tr("Copiar"), QDialogButtonBox.ActionRole)
        save.clicked.connect(self._save)
        copy.clicked.connect(lambda: QGuiApplication.clipboard().setText(self.text.toPlainText()))
        bb.rejected.connect(self.reject)
        lay.addWidget(bb)

    def _save(self) -> None:
        import datetime as dt

        from .gui import recall_dir, remember_dir

        s = QSettings("Markinho", "Markinho")
        f, _ = QFileDialog.getSaveFileName(self, tr("Salvar relatório"),
                                           str(Path(recall_dir(s, "save")) / f"markinho-relatorio-{dt.date.today()}.txt"),
                                           tr("Texto (*.txt)"))
        if f:
            remember_dir(s, f, "save")
            Path(f).write_text(self.text.toPlainText(), encoding="utf-8")


# --------------------------------------------------------------------------- #
# Primeira abertura
# --------------------------------------------------------------------------- #
PURPOSES = [
    ("ia", tr("Usar com IA (ChatGPT, Claude, Gemini, RAG)"),
     {"out/profile": "llm", "out/images": "none", "out/frontmatter": False}),
    ("obsidian", tr("Notas no Obsidian"),
     {"out/profile": "obsidian", "out/images": "folder", "out/frontmatter": True}),
    ("docs", tr("Documentação, sites ou GitHub"),
     {"out/profile": "gfm", "out/images": "folder", "out/frontmatter": False}),
    ("outro", tr("Outro / ainda não sei"), {"out/profile": "gfm", "out/images": "folder", "out/frontmatter": False}),
]


def DOC_KIND_LABELS() -> list[tuple[str, str]]:  # noqa: N802 — lista traduzida na hora (idioma da janela)
    return [("dia_a_dia", tr("Documentos do dia a dia: contratos, processos, relatórios, planilhas")),
            ("idiomas", tr("Escaneados em espanhol, francês, alemão, russo, chinês ou árabe")),
            ("cientificos", tr("Artigos científicos, teses, apostilas de exatas (com fórmulas)")),
            ("tudo", tr("Um pouco de tudo"))]


def pack_advice(kind: str) -> str:
    """Texto do que falta instalar para esse tipo de documento (vazio = nada a fazer)."""
    from . import packs

    lines = []
    for pk, st in packs.suggestions(kind):
        if st == "falta":
            lines.append(tr("• <b>{0}</b> (~{1} MB): {2}").format(pk.name, pk.size_mb, pk.what))
        elif st == "edicao":
            lines.append(tr("• <b>{0}</b>: precisa da edição <b>COMPLETA</b> do Markinho (a IA de layout). "
                            "Instale-a por cima desta; as configurações continuam.").format(pk.name))
    return "<br>".join(lines)


class FirstRunDialog(QDialog):
    def __init__(self, parent, settings: QSettings):
        super().__init__(parent)
        self.setWindowTitle(tr("Bem-vindo ao Markinho"))
        self.settings = settings
        lay = QVBoxLayout(self)
        lay.addWidget(QLabel(tr("<h3>Para que você vai usar o Markinho?</h3>")))
        lay.addWidget(_hint(tr("Isso só ajusta as opções iniciais. Dá para mudar depois no painel Configurações "
                            "ou em Ferramentas > Assistente inicial.")))
        box = QGroupBox()
        bl = QVBoxLayout(box)
        self.group = QButtonGroup(self)
        current = settings.value("ui/purpose", "outro")
        for k, (pid, label, _) in enumerate(PURPOSES):
            rb = QRadioButton(label)
            rb.setChecked(pid == current)
            self.group.addButton(rb, k)
            bl.addWidget(rb)
        if self.group.checkedId() < 0:
            self.group.button(len(PURPOSES) - 1).setChecked(True)
        lay.addWidget(box)
        lay.addWidget(QLabel(tr("<b>Que tipo de documento você mais vai converter?</b>")))
        kbox = QGroupBox()
        kl = QVBoxLayout(kbox)
        self.kinds = QButtonGroup(self)
        kind_now = str(settings.value("ui/doc_kind", "dia_a_dia"))
        for k, (kid, label) in enumerate(DOC_KIND_LABELS()):
            rb = QRadioButton(label)
            rb.setChecked(kid == kind_now)
            self.kinds.addButton(rb, k)
            kl.addWidget(rb)
        if self.kinds.checkedId() < 0:
            self.kinds.button(0).setChecked(True)
        lay.addWidget(kbox)
        self.simple = QCheckBox(tr("Começar no modo simples (dá para trocar a qualquer momento no alto da janela)"))
        self.simple.setChecked(str(settings.value("ui/mode", "simple")) == "simple")
        lay.addWidget(self.simple)
        from . import winshell

        self.shell = QCheckBox(tr("Adicionar o menu “Markinho” ao botão direito do Windows"))
        self.shell.setToolTip(tr("Converter arquivos clicando com o botão direito neles (no Windows 11: “Mostrar mais "
                              "opções”). Pode ser desligado em Ferramentas."))
        self.shell.setVisible(winshell.available())
        self.shell.setChecked(winshell.available() and not winshell.is_registered())
        lay.addWidget(self.shell)
        lay.addWidget(_hint(tr("Como usar: arraste arquivos para a janela e clique em Converter (F5). No Windows, "
                            "também dá para clicar com o botão direito num arquivo > Markinho > Converter para "
                            "Markdown aqui.")))
        from .feedback import EMAIL

        lay.addWidget(_hint(tr("Críticas e sugestões: {0} ou Ajuda > Críticas e sugestões…").format(EMAIL)))
        bb = QDialogButtonBox(QDialogButtonBox.Ok)
        bb.button(QDialogButtonBox.Ok).setText(tr("Começar"))
        bb.accepted.connect(self._ok)
        lay.addWidget(bb)

    def _ok(self) -> None:
        pid, _, values = PURPOSES[max(0, self.group.checkedId())]
        for k, v in values.items():
            self.settings.setValue(k, v)
        self.settings.setValue("ui/purpose", pid)
        kind = DOC_KIND_LABELS()[max(0, self.kinds.checkedId())][0]
        self.settings.setValue("ui/doc_kind", kind)
        from . import packs

        if kind in ("cientificos", "tudo") and packs.docling_available():
            self.settings.setValue("mode", "qualidade")      # IA de layout + fórmulas (COMPLETA)
        self.settings.setValue("ui/mode", "simple" if self.simple.isChecked() else "complete")
        self.settings.setValue("ui/first_run_done", True)
        if self.shell.isVisible() and self.shell.isChecked():
            try:
                from . import winshell

                winshell.register()
            except Exception:  # noqa: BLE001 — opcional: dá para ligar depois em Ferramentas
                pass
        self.accept()


# --------------------------------------------------------------------------- #
# Botão direito: andamento, escolha do formato e alerta de concluído
# --------------------------------------------------------------------------- #
class ProgressPopup(QDialog):
    """Janelinha com a porcentagem da tarefa. O usuário pode ocultá-la (e escolher não vê-la mais)."""

    def __init__(self, settings: QSettings, stop=None):
        from PySide6.QtCore import QTimer
        from PySide6.QtWidgets import QProgressBar

        super().__init__(None, Qt.Window | Qt.WindowStaysOnTopHint | Qt.WindowTitleHint | Qt.WindowCloseButtonHint)
        self.setWindowTitle(tr("Markinho — convertendo"))
        self.settings, self._stop = settings, stop
        self.setMinimumWidth(380)
        lay = QVBoxLayout(self)
        self.label = QLabel(tr("Preparando…"))
        self.label.setWordWrap(True)
        lay.addWidget(self.label)
        self.bar = QProgressBar()
        self.bar.setRange(0, 100)
        self.bar.setFormat("%p%")
        lay.addWidget(self.bar)
        self.show_next = QCheckBox(tr("Mostrar esta janela nas próximas conversões"))
        self.show_next.setChecked(settings.value("quick/show_progress", True, type=bool))
        self.show_next.toggled.connect(lambda v: settings.setValue("quick/show_progress", v))
        lay.addWidget(self.show_next)
        row = QHBoxLayout()
        row.addWidget(_hint(tr("Ao terminar, aparece um aviso.")), 1)
        hide = QPushButton(tr("Ocultar"))
        hide.setToolTip(tr("Continua convertendo sem esta janela"))
        hide.clicked.connect(self.hide)
        stop_btn = QPushButton(tr("Parar"))
        stop_btn.clicked.connect(self._on_stop)
        row.addWidget(hide)
        row.addWidget(stop_btn)
        lay.addLayout(row)
        self._timer = QTimer(self, singleShot=True, interval=300, timeout=self._maybe_show)
        self._closed = False

    def start(self, total: int) -> None:
        self.set_total(total)
        if self.settings.value("quick/show_progress", True, type=bool):
            self._timer.start()             # tarefas muito rápidas nem mostram a janela

    def _maybe_show(self) -> None:
        if not self._closed:
            self.show()
            self.raise_()

    def set_total(self, total: int) -> None:
        self._total = max(1, total)

    def set_file(self, name: str, done: int, total: int) -> None:
        self._total = max(1, total)
        self.label.setText(tr('Convertendo <b>{0}</b>').format(name) + (f"  ({done + 1} de {total})" if total > 1 else ""))
        self.set_progress(done, total, 0.0)

    def set_progress(self, done: int, total: int, fraction: float) -> None:
        total = max(1, total)
        self.bar.setValue(int(round(100 * min(1.0, (done + max(0.0, min(fraction, 1.0))) / total))))

    def _on_stop(self) -> None:
        if self._stop:
            self._stop()
        self.label.setText(tr("Parando… (termina a página atual)"))

    def closeEvent(self, e):           # fechar no X = ocultar; a conversão continua
        e.ignore()
        self.hide()

    def close(self) -> bool:
        self._closed = True
        self._timer.stop()
        self.hide()
        return True


class ExportChoiceDialog(QDialog):
    """Escolher o formato para converter um .md (Word, PDF, HTML…)."""

    def __init__(self, parent, settings: QSettings):
        from .exporter import available_formats

        super().__init__(parent)
        self.setWindowTitle(tr("Converter Markdown para…"))
        self.settings = settings
        lay = QVBoxLayout(self)
        form = QFormLayout()
        self.fmt = QComboBox()
        for f in available_formats():
            if not f.id.startswith("chunks_"):
                self.fmt.addItem(f.label, f.id)
        self.fmt.setCurrentIndex(max(0, self.fmt.findData(settings.value("export/fmt", "docx"))))
        form.addRow(tr("Formato:"), self.fmt)
        self.abnt = QCheckBox(tr("Word no padrão ABNT (trabalhos acadêmicos)"))
        self.abnt.setChecked(settings.value("export/template", "") == "abnt")
        form.addRow(self.abnt)
        lay.addLayout(form)
        bb = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        bb.button(QDialogButtonBox.Ok).setText(tr("Continuar"))
        bb.accepted.connect(self.accept)
        bb.rejected.connect(self.reject)
        lay.addWidget(bb)
        self.fmt.currentIndexChanged.connect(lambda _i: self.abnt.setVisible(self.fmt.currentData() == "docx"))
        self.abnt.setVisible(self.fmt.currentData() == "docx")

    def values(self) -> tuple[str, dict, str]:
        from .exporter import FORMATS_BY_ID

        fid = self.fmt.currentData()
        self.settings.setValue("export/fmt", fid)
        opts: dict = {}
        if fid == "docx":
            self.settings.setValue("export/template", "abnt" if self.abnt.isChecked() else "")
            if self.abnt.isChecked():
                opts.update(template="abnt", number_sections=True)
        return fid, opts, FORMATS_BY_ID[fid].ext


class DoneDialog(QDialog):
    """Alerta de concluído, com atalhos para abrir o arquivo ou a pasta."""

    def __init__(self, results: list, stopped: bool = False, skipped: int = 0):
        from PySide6.QtCore import QUrl
        from PySide6.QtGui import QDesktopServices
        from PySide6.QtWidgets import QStyle

        from .quick import summary

        super().__init__(None, Qt.Window | Qt.WindowStaysOnTopHint | Qt.WindowTitleHint | Qt.WindowCloseButtonHint)
        title, text = summary(results) if results else (tr("Markinho"), tr("Nenhum arquivo convertido."))
        if stopped:
            title = tr("Markinho: conversão interrompida")
            text += plural(skipped, tr(" 1 arquivo não foi convertido."), tr(" {0} arquivos não foram convertidos.")) \
                if skipped > 0 else ""
        self.setWindowTitle(title.replace("Markinho: ", "Markinho — "))
        lay = QVBoxLayout(self)
        head = QHBoxLayout()
        bad = [r for r in results if r.error]
        waiting = [r for r in results if getattr(r, "waiting", False)]
        icon = QLabel()
        icon.setPixmap(self.style().standardIcon(
            QStyle.SP_MessageBoxWarning if (bad or stopped or waiting) else QStyle.SP_DialogApplyButton).pixmap(40, 40))
        head.addWidget(icon)
        msg = QLabel(f"<b>{title.replace('Markinho: ', '').capitalize()}</b><br>{text}")
        msg.setWordWrap(True)
        head.addWidget(msg, 1)
        lay.addLayout(head)
        try:
            from .quick import settings as _settings

            if results and _settings().value("anon/enabled", False, type=bool):
                lay.addWidget(anon_warning(tr("Os arquivos foram anonimizados. ") + __import__(
                    "markinho.anonymize", fromlist=["DISCLAIMER"]).DISCLAIMER))
        except Exception:  # noqa: BLE001
            pass
        if bad:
            det = QPlainTextEdit("\n".join(f"• {r.source.name}: {r.error}" for r in bad))
            det.setReadOnly(True)
            det.setMaximumHeight(140)
            lay.addWidget(det)
            lay.addWidget(_hint(tr("Dica: use “Abrir no Markinho” para ver os detalhes e testar outro motor.")))
        ok = [r for r in results if r.output and not r.error and not getattr(r, "waiting", False)]
        if ok and (waiting or bad) and len(results) > 1:
            lay.addWidget(QLabel("<b>" + html.escape(tr("✓ Prontos ({0}):").format(num(len(ok)))) + "</b>"))
            okl = QPlainTextEdit("\n".join(f"• {r.source.name} → {r.output.name}" for r in ok))
            okl.setReadOnly(True)
            okl.setMaximumHeight(110)
            lay.addWidget(okl)
        self.waiting = waiting
        if waiting:
            box = QFrame()
            box.setObjectName("injectionPanel")
            from .gui_tools import InjectionPanel as _P

            box.setStyleSheet(_P.STYLE)
            bl = QVBoxLayout(box)
            head_w = QLabel("<b>" + html.escape(tr(
                "⛔ Esperando sua decisão ({0}) — possível tentativa de manipular a IA. Estes arquivos não foram "
                "gravados: a conversão só continua se você autorizar.").format(num(len(waiting)))) + "</b>")
            head_w.setWordWrap(True)
            bl.addWidget(head_w)
            names = QLabel(html.escape("\n".join(f"• {r.source.name}" for r in waiting[:12])
                                       + ("\n…" if len(waiting) > 12 else "")).replace("\n", "<br>"))
            names.setWordWrap(True)
            bl.addWidget(names)
            note = QLabel("<i>" + html.escape(tr("O Markinho não garante pegar todas as tentativas e também pode dar "
                                                 "alarme falso: confira o trecho e decida.")) + "</i>")
            note.setWordWrap(True)
            bl.addWidget(note)
            lay.addWidget(box)
        bb = QDialogButtonBox(QDialogButtonBox.Ok)
        if waiting:
            b = bb.addButton(tr("Abrir no Markinho para decidir"), QDialogButtonBox.ActionRole)
            b.clicked.connect(lambda: (self.open_waiting(), self.accept()))
        if len(ok) == 1 and ok[0].output.is_file():
            b = bb.addButton(tr("Abrir arquivo"), QDialogButtonBox.ActionRole)
            b.clicked.connect(lambda: (QDesktopServices.openUrl(QUrl.fromLocalFile(str(ok[0].output))), self.accept()))
        if ok:
            folder = ok[0].output.parent
            b = bb.addButton(tr("Abrir pasta"), QDialogButtonBox.ActionRole)
            b.clicked.connect(lambda: (QDesktopServices.openUrl(QUrl.fromLocalFile(str(folder))), self.accept()))
        bb.accepted.connect(self.accept)
        lay.addWidget(bb)
        self.setMinimumWidth(420)

    def open_waiting(self) -> bool:
        """Abre a janela do Markinho com os arquivos que esperam a decisão (outro processo, como um clique)."""
        from PySide6.QtCore import QProcess

        from .quick import gui_command

        cmd = gui_command([str(r.source) for r in self.waiting])
        return bool(QProcess.startDetached(cmd[0], cmd[1:]))


# --------------------------------------------------------------------------- #
# Anonimizar
# --------------------------------------------------------------------------- #
def _write_atomic(path: Path, text: str) -> None:
    """Grava em arquivo temporário ao lado e troca de uma vez (uma queda no meio não deixa a lista pela metade)."""
    import os

    tmp = path.with_name(path.name + ".tmp")
    tmp.write_text(text, encoding="utf-8")
    os.replace(tmp, path)


class AnonDialog(QDialog):
    """O que anonimizar e como. Com `markdown`, mostra quanto foi encontrado e permite salvar uma cópia
    anonimizada (Ferramentas > Anonimizar um arquivo Markdown…)."""

    def __init__(self, parent, settings: QSettings, markdown: str | None = None, source: Path | None = None):
        from .anonymize import DISCLAIMER, KINDS, LIST_HELP, MODES
        from .quick import anon_options

        super().__init__(parent)
        self.settings, self.markdown, self.source = settings, markdown, source
        self.setWindowTitle(tr("Anonimizar dados pessoais") + (f" — {source.name}" if source else ""))
        self.resize(680, 640)
        o = anon_options(settings)
        lay = QVBoxLayout(self)
        lay.addWidget(_hint(tr("Troca dados pessoais do <b>Markdown convertido</b> (o arquivo original não muda). "
                            "Tudo é feito no seu computador, sem internet: por regras e, se você instalar o pacote "
                            "extra Nomes, também por um modelo de IA que roda no próprio computador. "
                            "<b>Revise sempre o resultado:</b> a anonimização automática nunca é 100% "
                            "(sem o pacote Nomes, nomes sem pista, como “Rosa”, só saem pela sua lista).")))
        lay.addWidget(anon_warning(DISCLAIMER))
        from PySide6.QtWidgets import QFrame, QGridLayout, QScrollArea, QWidget

        body = QWidget()
        blay = QVBoxLayout(body)
        blay.setContentsMargins(0, 0, 0, 0)
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.NoFrame)
        scroll.setWidget(body)
        lay.addWidget(scroll, 1)
        kinds = QGroupBox(tr("O que procurar no texto"))
        kl = QGridLayout(kinds)
        self.kind_boxes: dict[str, QCheckBox] = {}
        half = (len(KINDS) + 1) // 2
        for i, (kid, label, _, _) in enumerate(KINDS):
            cb = QCheckBox(label.split(" (")[0])
            cb.setToolTip(label)
            cb.setChecked(kid in o.kinds)
            if kid == "nomes_ia":
                from . import nomes

                if not nomes.available():               # sem o pacote, a opção não faz nada: diz como ter
                    cb.setEnabled(False)
                    cb.setText(tr("Nomes sem pista: instale o pacote Nomes"))
                    cb.setToolTip(tr("Ferramentas › Pacotes extras › Nomes. Sem ele, a anonimização acha nomes só "
                                     "com pista (Sr., réu, paciente…) e os da sua lista."))
            self.kind_boxes[kid] = cb
            kl.addWidget(cb, i % half, i // half)
        blay.addWidget(kinds)
        words = QGroupBox(tr("Sua lista: nomes, empresas, lugares… (um por linha)"))
        wl = QVBoxLayout(words)
        # lista padrão: um .txt com o que sempre deve sair (ex.: os nomes de um cliente); a caixa fica para o resto
        self.list_file = o.list_file
        frow = QHBoxLayout()
        self.list_info = QLabel()
        self.list_info.setWordWrap(True)
        frow.addWidget(self.list_info, 1)
        b_pick = QPushButton(tr("Escolher lista padrão…"))
        b_pick.setObjectName("pickList")
        b_pick.setToolTip(tr("Um arquivo .txt com os termos que devem sair sempre (por exemplo, os nomes de um "
                             "cliente ou de uma empresa). Ele é usado junto com a lista abaixo, sem precisar "
                             "copiar nada."))
        b_pick.clicked.connect(self._pick_list)
        frow.addWidget(b_pick)
        self.b_nolist = QPushButton(tr("Não usar"))
        self.b_nolist.setToolTip(tr("Deixa de usar a lista padrão (o arquivo .txt não é apagado)."))
        self.b_nolist.clicked.connect(lambda: self._set_list(""))
        frow.addWidget(self.b_nolist)
        wl.addLayout(frow)
        self.words = QPlainTextEdit(o.words)
        self.words.setPlaceholderText(tr("João da Silva\nJoão = [PESSOA A]\n[EMPRESA]\nEmpresa Exemplo Ltda\n"
                                      "Outra Empresa S.A.\n[LOCAL]\nFazenda Boa Vista"))
        self.words.setFixedHeight(110)
        wl.addWidget(self.words)
        lrow = QHBoxLayout()
        b_label = QPushButton(tr("Novo rótulo…"))
        b_label.setToolTip(tr("Cria uma categoria sua (ex.: EMPRESA, LOCAL, PROJETO). Os termos que você escrever "
                              "embaixo dela viram [EMPRESA 1], [EMPRESA 2]…"))
        b_label.clicked.connect(self._new_label)
        lrow.addWidget(b_label)
        b_save = QPushButton(tr("Salvar em arquivo…"))
        b_save.setObjectName("saveList")
        b_save.setToolTip(tr("Grava a lista desta caixa num arquivo .txt. Se houver lista padrão, grava só as "
                             "entradas novas (as que ainda não estão nela)."))
        b_save.clicked.connect(self._save_list)
        lrow.addWidget(b_save)
        self.b_merge = QPushButton(tr("Juntar à lista padrão"))
        self.b_merge.setObjectName("mergeList")
        self.b_merge.setToolTip(tr("Acrescenta os termos desta caixa ao arquivo da lista padrão, sem repetir. Antes, "
                                   "guarda uma cópia do arquivo antigo (.bak)."))
        self.b_merge.clicked.connect(self._merge_list)
        lrow.addWidget(self.b_merge)
        self.labels_info = QLabel()
        self.labels_info.setProperty("hint", True)
        lrow.addWidget(self.labels_info, 1)
        wl.addLayout(lrow)
        self.words.textChanged.connect(self._show_labels)
        self._show_labels()
        self._show_list()
        rules = QLabel(tr("<b>Como a lista funciona:</b> ") + LIST_HELP)
        rules.setWordWrap(True)
        rules.setProperty("hint", True)
        wl.addWidget(rules)
        blay.addWidget(words)
        mode = QGroupBox(tr("Como substituir"))
        ml = QVBoxLayout(mode)
        self.modes = QButtonGroup(self)
        for mid, label in MODES:
            rb = QRadioButton(label)
            rb.setProperty("mode", mid)
            rb.setChecked(mid == o.mode)
            self.modes.addButton(rb)
            ml.addWidget(rb)
        blay.addWidget(mode)
        extra = QGroupBox(tr("Metadados e imagens"))
        el = QVBoxLayout(extra)
        self.meta = QCheckBox(tr("Tirar autor, datas, assunto e nome do arquivo dos metadados (frontmatter)"))
        self.meta.setChecked(o.metadata)
        self.exif = QCheckBox(tr("Tirar dados escondidos das imagens (GPS, câmera, data) — sem perder qualidade"))
        self.exif.setChecked(o.image_metadata)
        self.noimg = QCheckBox(tr("Não incluir imagens (fotos, assinaturas e documentos escaneados)"))
        self.noimg.setChecked(o.remove_images)
        self.birth_year = QCheckBox(tr("Data de nascimento: manter só o ano (em vez de esconder a data inteira)"))
        self.birth_year.setChecked(o.birth_year)
        self.save_mapping = QCheckBox(tr("Salvar a tabela de correspondência ([PESSOA 1] = nome original) num "
                                         "arquivo separado, para poder desfazer depois"))
        self.save_mapping.setChecked(o.save_mapping)
        self.save_mapping.setToolTip(tr("Grava “<nome>.correspondencia.csv” ao lado do arquivo. Esse arquivo contém os "
                                        "dados originais: guarde-o em local seguro e nunca o envie junto com o "
                                        "documento anonimizado (LGPD, art. 13, § 4º). Só funciona no modo "
                                        "“Pseudônimo numerado”."))
        for w in (self.meta, self.exif, self.noimg, self.birth_year, self.save_mapping):
            el.addWidget(w)
        el.addWidget(_hint(tr("O nome do arquivo .md segue o padrão de nomes das configurações: se o nome do "
                           "original identificar alguém, use um padrão como “documento_{n}”.")))
        blay.addWidget(extra)
        self.found = QLabel()
        self.found.setWordWrap(True)
        lay.addWidget(self.found)
        bb = QDialogButtonBox()
        if markdown is not None:
            b_prev = bb.addButton(tr("Ver resultado…"), QDialogButtonBox.ActionRole)
            b_prev.clicked.connect(self._preview)
            bb.addButton(tr("Salvar cópia anonimizada…"), QDialogButtonBox.AcceptRole)
            bb.addButton(QDialogButtonBox.Cancel)
            # recontagem só depois de uma pausa na digitação (documentos grandes travariam a janela)
            self._recount = QTimer(self)
            self._recount.setSingleShot(True)
            self._recount.setInterval(400)
            self._recount.timeout.connect(self._count)
            for w in list(self.kind_boxes.values()) + [self.words] + self.modes.buttons():
                (w.textChanged if w is self.words else w.toggled).connect(lambda *_: self._recount.start())
            self._count()
        else:
            bb.addButton(QDialogButtonBox.Ok)
            bb.addButton(QDialogButtonBox.Cancel)
        bb.accepted.connect(self._accept)
        bb.rejected.connect(self.reject)
        lay.addWidget(bb)

    def options(self):
        from .anonymize import AnonOptions

        mode = next((b.property("mode") for b in self.modes.buttons() if b.isChecked()), "pseudonimo")
        return AnonOptions(kinds=[k for k, cb in self.kind_boxes.items() if cb.isChecked()], mode=mode,
                           words=self.words.toPlainText(), metadata=self.meta.isChecked(),
                           image_metadata=self.exif.isChecked(), remove_images=self.noimg.isChecked(),
                           birth_year=self.birth_year.isChecked(), save_mapping=self.save_mapping.isChecked(),
                           list_file=self.list_file)

    def result_text(self) -> tuple[str, object]:
        from .anonymize import anonymize, strip_frontmatter_private

        o = self.options()
        md = self.markdown or ""
        if o.metadata:
            md = strip_frontmatter_private(md)
        if o.remove_images:
            import re

            md = re.sub(r"!\[[^\]\n]{0,500}\]\([^)\n]{0,2000}\)", "", md)
        return anonymize(md, o)

    def _count(self, *_):
        _, rep = self.result_text()
        text = tr('<b>Encontrado neste texto:</b> {0}.').format(rep.summary())
        if rep.residual:
            text += "<br>⚠ " + rep.residual_summary()
        self.found.setText(text)

    def _show_labels(self) -> None:
        from .anonymize import list_labels

        labels = list_labels(self.words.toPlainText())
        self.labels_info.setText(tr("Rótulos da lista: {0}").format(", ".join(f"[{x} 1]" for x in labels))
                                 if labels else "")

    # ---- lista padrão (arquivo .txt) ----
    def _base_text(self) -> str | None:
        from .anonymize import read_list_file

        if not self.list_file:
            return None
        try:
            return read_list_file(self.list_file)
        except (OSError, ValueError):
            return None

    def _show_list(self) -> None:
        from .anonymize import count_terms

        base = self._base_text()
        if not self.list_file:
            self.list_info.setText(tr("<b>Lista padrão:</b> nenhuma. Se você usa sempre os mesmos nomes (de um "
                                      "cliente, de uma empresa), guarde-os num arquivo .txt e escolha-o aqui."))
        elif base is None:
            self.list_info.setText(tr("<b>Lista padrão:</b> ⚠ “{0}” não pôde ser aberta (o arquivo foi movido ou "
                                      "apagado?). Escolha de novo ou clique em “Não usar”.").format(
                                          html.escape(Path(self.list_file).name)))
        else:
            self.list_info.setText(plural(count_terms(base),
                                          tr("<b>Lista padrão:</b> {1} · 1 termo, usado sempre, junto com a "
                                             "caixa abaixo."),
                                          tr("<b>Lista padrão:</b> {1} · {0} termos, usados sempre, junto com a "
                                             "caixa abaixo.")).replace("{1}", html.escape(Path(self.list_file).name)))
            self.list_info.setToolTip(self.list_file)
        self.b_nolist.setEnabled(bool(self.list_file))
        self.b_merge.setEnabled(base is not None)
        if self.markdown is not None and hasattr(self, "_recount"):
            self._recount.start()

    def _set_list(self, path: str) -> None:
        self.list_file = path
        self._show_list()

    def _pick_list(self) -> None:
        from .gui import recall_dir, remember_dir

        start = str(Path(self.list_file).parent) if self.list_file else recall_dir(self.settings, "list")
        path, _ = QFileDialog.getOpenFileName(self, tr("Escolher lista padrão"), start,
                                              tr("Lista de termos (*.txt);;Todos os arquivos (*)"))
        if path:
            remember_dir(self.settings, path, "list")
            self._set_list(path)

    def _save_list(self) -> str:
        """Grava a caixa num .txt (só as entradas novas, se houver lista padrão). Devolve o caminho ou ""."""
        from .anonymize import count_terms, new_terms
        from .gui import recall_dir, remember_dir

        text = self.words.toPlainText()
        base = self._base_text()
        if base is not None:
            text = new_terms(base, text)
        if not count_terms(text):
            QMessageBox.information(self, tr("Nada para salvar"),
                                    tr("Não há termos novos na caixa.") if base is not None
                                    else tr("A caixa está vazia."))
            return ""
        name = tr("lista_novos_termos.txt") if base is not None else tr("lista_padrao.txt")
        path, _ = QFileDialog.getSaveFileName(self, tr("Salvar lista"), str(Path(recall_dir(self.settings, "list"))
                                                                         / name), tr("Lista de termos (*.txt)"))
        if not path:
            return ""
        remember_dir(self.settings, path, "list")
        _write_atomic(Path(path), text)
        if base is None and QMessageBox.question(
                self, tr("Lista padrão"),
                tr("Usar este arquivo como sua lista padrão? Os termos saem da caixa e passam a vir do arquivo, "
                   "sempre que você anonimizar.")) == QMessageBox.Yes:
            self.words.clear()
            self._set_list(path)
        return path

    def _merge_list(self) -> int:
        """Junta a caixa ao arquivo da lista padrão (com cópia .bak). Devolve quantos termos entraram."""
        import shutil

        from .anonymize import count_terms, merge_lists

        base = self._base_text()
        if base is None:
            return 0
        merged = merge_lists(base, self.words.toPlainText())
        added = count_terms(merged) - count_terms(base)
        if added <= 0:
            QMessageBox.information(self, tr("Lista padrão"), tr("Todos os termos da caixa já estão na lista padrão."))
            return 0
        target = Path(self.list_file)
        try:
            shutil.copyfile(target, target.with_name(target.name + ".bak"))
            _write_atomic(target, merged)
        except OSError as exc:
            QMessageBox.warning(self, tr("Lista padrão"), tr("Não foi possível gravar a lista padrão: {0}").format(exc))
            return 0
        if QMessageBox.question(
                self, tr("Lista padrão"),
                plural(added, tr("1 termo novo entrou na lista padrão (a versão anterior ficou em “{1}”).\n\n"
                                 "Limpar a caixa? Os termos agora vêm do arquivo."),
                       tr("{0} termos novos entraram na lista padrão (a versão anterior ficou em “{1}”).\n\n"
                          "Limpar a caixa? Os termos agora vêm do arquivo.")).replace("{1}", target.name + ".bak")
        ) == QMessageBox.Yes:
            self.words.clear()
        self._show_list()
        return added

    def _new_label(self, name: str | None = None) -> str:
        """Pergunta o nome do rótulo e acrescenta “[RÓTULO]” no fim da lista, pronto para digitar os termos."""
        from PySide6.QtGui import QTextCursor
        from PySide6.QtWidgets import QInputDialog

        from .anonymize import clean_label

        if name is None:
            name, ok = QInputDialog.getText(self, tr("Novo rótulo"),
                                            tr("Nome da categoria (ex.: EMPRESA, LOCAL, PROJETO, BANCO):"))
            if not ok:
                return ""
        label = clean_label(name)
        if not label:
            return ""
        text = self.words.toPlainText().rstrip("\n")
        self.words.setPlainText((text + "\n" if text else "") + f"[{label}]\n")
        self.words.moveCursor(QTextCursor.End)
        self.words.setFocus()
        return label

    def _preview(self) -> None:
        text, _ = self.result_text()
        dlg = QDialog(self)
        dlg.setWindowTitle(tr("Resultado da anonimização"))
        dlg.resize(700, 600)
        lay = QVBoxLayout(dlg)
        view = QPlainTextEdit(text)
        view.setReadOnly(True)
        lay.addWidget(view)
        bb = QDialogButtonBox(QDialogButtonBox.Close)
        bb.rejected.connect(dlg.reject)
        lay.addWidget(bb)
        dlg.exec()

    def _accept(self) -> None:
        from .anonymize import DISCLAIMER
        from .quick import save_anon_options

        save_anon_options(self.settings, self.options())
        self.settings.setValue("anon/ack", True)        # o aviso estava à vista nesta janela
        if self.markdown is None:
            self.accept()
            return
        from .gui import recall_dir, remember_dir

        stem = self.source.stem if self.source else "documento"
        start = str(Path(recall_dir(self.settings, "anon", str(self.source.parent if self.source else Path.home())))
                    / tr('{0}_anonimizado.md').format(stem))
        path, _ = QFileDialog.getSaveFileName(self, tr("Salvar cópia anonimizada"), start, tr("Markdown (*.md)"))
        if not path:
            return
        remember_dir(self.settings, path, "anon")
        text, rep = self.result_text()
        Path(path).write_text(text, encoding="utf-8")
        msg = tr('Cópia anonimizada salva.\n\n{0}\n\n').format(rep.summary())
        if rep.residual:
            msg += "⚠ " + rep.residual_summary() + "\n\n"
        if self.save_mapping.isChecked():
            from .anonymize import write_mapping

            table = write_mapping(path, rep)
            if table:
                msg += tr("Tabela de correspondência salva em {0}. Guarde-a em local seguro, separada do "
                          "documento.").format(table) + "\n\n"
        QMessageBox.information(self, tr("Anonimizar"), msg + DISCLAIMER)
        self.accept()


# --------------------------------------------------------------------------- #
# Apoie o Markinho
# --------------------------------------------------------------------------- #
class FeedbackDialog(QDialog):
    """Críticas e sugestões: GitHub (formulário guiado) ou e-mail. Só abre o navegador/e-mail; nada é enviado daqui.

    Pode levar junto o relatório técnico (o de Ajuda > Gerar relatório de erro, com nomes de arquivos trocados):
    marcado sozinho quando houve erro nesta sessão. Se não couber no link, vai para a área de transferência."""

    def __init__(self, parent=None, settings: QSettings | None = None):
        from . import diagnostics, feedback

        super().__init__(parent)
        self.setWindowTitle(tr("Críticas e sugestões"))
        self.setMinimumWidth(540)
        self.settings = settings
        self.info = feedback.app_info()
        self.opened: list[str] = []            # links abertos (para os testes)
        lay = QVBoxLayout(self)
        head = QLabel(tr("<h3>Sua opinião melhora o Markinho</h3>"
                         "Achou algo confuso, sentiu falta de uma função ou encontrou um erro? Conte como foi "
                         "— críticas também são bem-vindas."))
        head.setWordWrap(True)
        lay.addWidget(head)
        rrow = QHBoxLayout()
        self.with_report = QCheckBox(tr("Levar junto o relatório técnico (ajuda a achar erros)"))
        self.with_report.setToolTip(tr("Versão, sistema, motores, configurações e os erros desde que o programa foi "
                                       "aberto, com os nomes dos arquivos trocados por arquivo1.pdf… "
                                       "Não tem o conteúdo dos documentos."))
        self.with_report.setChecked(diagnostics.has_errors())
        rrow.addWidget(self.with_report, 1)
        b_view = QPushButton(tr("Ver o que vai junto"))
        b_view.clicked.connect(self._view_report)
        rrow.addWidget(b_view)
        lay.addLayout(rrow)
        if diagnostics.has_errors():
            lay.addWidget(_hint(tr("⚠ Houve erro nesta sessão: o relatório já está marcado para ir junto.")))
        gh = QLabel(tr("<b>Pelo GitHub</b> (precisa de uma conta gratuita; a conversa fica pública e "
                       "ajuda outras pessoas):"))
        gh.setWordWrap(True)
        lay.addWidget(gh)
        row = QHBoxLayout()
        from . import icons

        b_idea = QPushButton(tr("Sugerir uma melhoria"))
        b_idea.setIcon(icons.icon("lightbulb"))
        b_idea.clicked.connect(lambda: self._github("sugestao"))
        row.addWidget(b_idea)
        b_bug = QPushButton(tr("Relatar um problema"))
        b_bug.setIcon(icons.icon("bug"))
        b_bug.clicked.connect(lambda: self._github("problema"))
        row.addWidget(b_bug)
        lay.addLayout(row)
        lay.addWidget(QLabel(tr("<b>Por e-mail</b> (sem conta, em particular):")))
        addr = QLabel(feedback.EMAIL)
        addr.setTextInteractionFlags(Qt.TextSelectableByMouse | Qt.TextSelectableByKeyboard)
        addr.setAlignment(Qt.AlignCenter)
        addr.setStyleSheet("QLabel { font-size: 14px; padding: 6px; border: 1px solid palette(mid);"
                           " border-radius: 4px; background: palette(base); }")
        lay.addWidget(addr)
        row2 = QHBoxLayout()
        b_mail = QPushButton(tr("Escrever e-mail"))
        b_mail.setIcon(icons.icon("mail"))
        b_mail.clicked.connect(self._mail)
        row2.addWidget(b_mail)
        self.b_copy = QPushButton(tr("Copiar endereço"))
        self.b_copy.clicked.connect(lambda: (QGuiApplication.clipboard().setText(feedback.EMAIL),
                                             self.b_copy.setText(tr("Endereço copiado ✓"))))
        row2.addWidget(self.b_copy)
        lay.addLayout(row2)
        self.status = QLabel()
        self.status.setWordWrap(True)
        self.status.setStyleSheet("QLabel { font-weight: bold; }")
        self.status.setVisible(False)
        lay.addWidget(self.status)
        lay.addWidget(_hint(tr("Vai junto só a versão do programa e o sistema ({0}) — e o relatório técnico, se "
                               "marcado — nunca seus documentos. Se o erro acontece com um arquivo específico, um "
                               "exemplo ajuda muito: anexe uma cópia <b>sem dados pessoais</b> (no GitHub, arraste "
                               "para a caixa de texto; no e-mail, como anexo). <b>Não anexe documentos "
                               "sigilosos.</b> Ideias são muito bem-vindas, mas contribuições de código não são "
                               "aceitas (o Markinho tem um único autor). Não há prazo de resposta: é um projeto "
                               "pessoal.").format(html.escape(self.info))))
        bb = QDialogButtonBox()
        bb.addButton(tr("Fechar"), QDialogButtonBox.AcceptRole)
        bb.accepted.connect(self.accept)
        lay.addWidget(bb)

    def _report(self) -> str | None:
        from .feedback import tech_report

        return tech_report(self.settings) if self.with_report.isChecked() else None

    def _view_report(self) -> None:
        dlg = ErrorReportDialog(self, self.settings or QSettings("Markinho", "Markinho"))
        dlg.hide.setChecked(True)               # igual ao que vai junto: nomes trocados
        dlg.exec()

    def _github(self, kind: str) -> None:
        from .feedback import issue_url, with_report

        report = self._report()
        url, fits = with_report("github", lambda r: issue_url(kind, self.info, r), report)
        self._after(report, fits, tr("O relatório técnico é grande para ir no link: ele foi copiado. No GitHub, "
                                     "clique no campo “Relatório” e cole com Ctrl+V."))
        self._open(url)

    def _mail(self) -> None:
        from .feedback import mailto_url, with_report

        report = self._report()
        subject, intro = tr("Markinho — crítica ou sugestão"), tr("Olá! Minha crítica ou sugestão:")
        url, fits = with_report("mail", lambda r: mailto_url(subject, intro, self.info, r), report)
        if not fits:
            url = mailto_url(subject, intro + "\n\n" + tr("(O relatório técnico foi copiado: cole aqui embaixo "
                                                           "com Ctrl+V.)"), self.info)
        self._after(report, fits, tr("O relatório técnico foi copiado. No e-mail, cole embaixo da sua mensagem com "
                                     "Ctrl+V."))
        self._open(url)

    def _after(self, report: str | None, fits: bool, message: str) -> None:
        if report and not fits:
            QGuiApplication.clipboard().setText(report)
            self.status.setText(message)
            self.status.setVisible(True)
        else:
            self.status.setVisible(False)

    def _open(self, url: str) -> None:
        from PySide6.QtCore import QUrl
        from PySide6.QtGui import QDesktopServices

        self.opened.append(url)
        QDesktopServices.openUrl(QUrl(url))


class SupportDialog(QDialog):
    """Doação opcional por Pix (QR Code, chave e copia e cola). `milestone`: agradecimento de marco de uso."""

    def __init__(self, parent=None, milestone: int | None = None, settings: QSettings | None = None):
        from PySide6.QtGui import QPixmap

        from .support import PIX_KEY, PIX_PAYLOAD

        super().__init__(parent)
        self.settings = settings
        self.setWindowTitle(tr("Apoie o Markinho"))
        self.setMinimumWidth(520)
        lay = QVBoxLayout(self)
        if milestone:
            head = QLabel(tr('<h3>Você já converteu {0} documentos com o Markinho</h3>').format(num(milestone)))
            head.setWordWrap(True)
            lay.addWidget(head)
        txt = QLabel(tr("O Markinho é gratuito e continuará sendo. Se ele foi útil e você quiser agradecer, "
                     "pode fazer uma doação de qualquer valor por <b>Pix</b>.<br><br>É totalmente "
                     "<b>opcional</b> e não cria nenhuma obrigação de suporte, correções ou novas versões."))
        txt.setWordWrap(True)
        lay.addWidget(txt)
        img = Path(__file__).resolve().parent / "resources" / "apoie-pix.png"
        if img.exists():
            qr = QLabel()
            qr.setPixmap(QPixmap(str(img)).scaledToWidth(200, Qt.SmoothTransformation))
            qr.setAlignment(Qt.AlignCenter)
            lay.addWidget(qr)
        lay.addWidget(QLabel(tr("<b>Chave Pix (aleatória):</b>")))
        key = QLabel(PIX_KEY)                  # por extenso, inteira e fácil de selecionar
        key.setTextInteractionFlags(Qt.TextSelectableByMouse | Qt.TextSelectableByKeyboard)
        key.setAlignment(Qt.AlignCenter)
        key.setStyleSheet("QLabel { font-family: Consolas, Menlo, monospace; font-size: 14px; padding: 6px;"
                          " border: 1px solid palette(mid); border-radius: 4px; background: palette(base); }")
        lay.addWidget(key)
        self.key_label = key
        row = QHBoxLayout()
        b_key = QPushButton(tr("Copiar chave"))
        b_key.clicked.connect(lambda: (QGuiApplication.clipboard().setText(PIX_KEY), b_key.setText(tr("Chave copiada ✓"))))
        row.addWidget(b_key)
        b_cc = QPushButton(tr("Copiar “Pix copia e cola”"))
        b_cc.clicked.connect(lambda: (QGuiApplication.clipboard().setText(PIX_PAYLOAD),
                                      b_cc.setText(tr("Pix copia e cola copiado ✓"))))
        row.addWidget(b_cc)
        lay.addLayout(row)
        lay.addWidget(_hint(tr("No aplicativo do banco aparece o nome do mantenedor como recebedor (padrão do Pix). "
                            "Outras formas de ajudar: relatar problemas e sugerir funções no GitHub, e indicar o "
                            "Markinho a quem precisa.")))
        bb = QDialogButtonBox()
        if milestone and settings is not None:
            never = bb.addButton(tr("Não mostrar de novo"), QDialogButtonBox.RejectRole)
            never.clicked.connect(lambda: settings.setValue("support/never", True))
        bb.addButton(tr("Fechar"), QDialogButtonBox.AcceptRole)
        bb.accepted.connect(self.accept)
        bb.rejected.connect(self.reject)
        lay.addWidget(bb)


# --------------------------------------------------------------------------- #
# Comparar duas versões
# --------------------------------------------------------------------------- #
def _doc_text(path: str, settings: QSettings) -> str:
    """Texto em Markdown de um arquivo: lido direto (.md/.txt) ou convertido com as configurações salvas."""
    p = Path(path)
    if p.suffix.lower() in (".md", ".markdown", ".txt"):
        return p.read_text(encoding="utf-8", errors="replace")
    import threading

    from PySide6.QtWidgets import QApplication

    from .core import convert
    from .quick import SettingsSnapshot, saved_job

    snap = SettingsSnapshot(settings)            # nunca ler QSettings fora da thread da interface
    box: dict = {}

    def work():
        try:
            eid, opts, fix, output, fallback = saved_job(snap, p)
            output.images = "none"
            box["md"] = convert(p, eid, opts, fix, output, fallback=fallback).markdown
        except Exception as exc:  # noqa: BLE001
            box["err"] = str(exc)

    t = threading.Thread(target=work, daemon=True)
    t.start()
    while t.is_alive():
        QApplication.processEvents()
        t.join(0.05)
    if "err" in box:
        raise RuntimeError(box["err"])
    return box["md"]


class CompareDialog(QDialog):
    """Ferramentas > Comparar duas versões: o que entrou, saiu ou mudou entre dois documentos."""

    def __init__(self, parent, settings: QSettings, current_path: str = "", current_text: str = ""):
        from PySide6.QtWidgets import QTextBrowser

        super().__init__(parent)
        self.settings = settings
        self.setWindowTitle(tr("Comparar duas versões"))
        self.resize(900, 700)
        self._texts: dict[str, str] = {}
        self._html = ""
        lay = QVBoxLayout(self)
        lay.addWidget(_hint(tr("Escolha a versão <b>antiga</b> e a <b>nova</b> (PDF, Word, Markdown…). O Markinho converte "
                            "as duas e mostra o que <b>saiu</b> (riscado em vermelho), o que <b>entrou</b> (em verde) "
                            "e os trechos alterados, palavra por palavra. Tudo no seu computador.")))
        form = QFormLayout()
        self.path_a, self.path_b = QLineEdit(), QLineEdit()
        for edit, label, key in ((self.path_a, tr("Versão antiga:"), "a"), (self.path_b, tr("Versão nova:"), "b")):
            row = QHBoxLayout()
            edit.setPlaceholderText(tr("Escolha um arquivo…"))
            b = QPushButton(tr("Escolher…"))
            b.clicked.connect(lambda _c=False, e=edit: self._pick(e))
            row.addWidget(edit, 1)
            row.addWidget(b)
            form.addRow(label, row)
        lay.addLayout(form)
        if current_text:
            self.path_a.setText(current_path or tr("(documento aberto)"))
            self._texts[self.path_a.text()] = current_text
        top = QHBoxLayout()
        self.b_go = QPushButton(tr("Comparar"))
        self.b_go.setDefault(True)
        self.b_go.clicked.connect(self.run)
        self.show_equal = QCheckBox(tr("Mostrar também os trechos iguais"))
        self.show_equal.toggled.connect(self._render)
        top.addWidget(self.b_go)
        top.addWidget(self.show_equal)
        top.addStretch()
        lay.addLayout(top)
        self.summary = QLabel()
        self.summary.setWordWrap(True)
        lay.addWidget(self.summary)
        self.view = QTextBrowser()
        lay.addWidget(self.view, 1)
        bb = QDialogButtonBox()
        self.b_save = bb.addButton(tr("Salvar relatório (HTML)…"), QDialogButtonBox.ActionRole)
        self.b_save.setEnabled(False)
        self.b_save.clicked.connect(self._save)
        bb.addButton(tr("Fechar"), QDialogButtonBox.RejectRole)
        bb.rejected.connect(self.reject)
        lay.addWidget(bb)
        self.comparison = None

    def _pick(self, edit: QLineEdit) -> None:
        from .gui import recall_dir, remember_dir

        path, _ = QFileDialog.getOpenFileName(self, tr("Escolher versão"), recall_dir(self.settings, "compare"))
        if path:
            remember_dir(self.settings, path, "compare")
            edit.setText(path)

    def _text(self, path: str) -> str:
        if path in self._texts:
            return self._texts[path]
        self._texts[path] = _doc_text(path, self.settings)
        return self._texts[path]

    def run(self) -> None:
        from PySide6.QtCore import Qt as _Qt
        from PySide6.QtWidgets import QApplication

        from .compare import compare

        a, b = self.path_a.text().strip(), self.path_b.text().strip()
        if not a or not b:
            QMessageBox.information(self, tr("Comparar"), tr("Escolha as duas versões."))
            return
        self.summary.setText(tr("Convertendo e comparando…"))
        self.b_go.setEnabled(False)
        QApplication.setOverrideCursor(_Qt.WaitCursor)
        try:
            self.comparison = compare(self._text(a), self._text(b))
        except Exception as exc:  # noqa: BLE001
            QApplication.restoreOverrideCursor()
            self.b_go.setEnabled(True)
            self.summary.setText("")
            QMessageBox.warning(self, tr("Comparar"), tr('Não foi possível ler um dos arquivos:\n\n{0}').format(exc))
            return
        QApplication.restoreOverrideCursor()
        self.b_go.setEnabled(True)
        self._render()

    def _render(self, *_):
        from .compare import to_html

        if self.comparison is None:
            return
        self.summary.setText(f"<b>{self.comparison.summary()}</b>")
        self._html = to_html(self.comparison, Path(self.path_a.text()).name, Path(self.path_b.text()).name,
                             self.show_equal.isChecked())
        self.view.setHtml(self._html)
        self.b_save.setEnabled(True)

    def _save(self) -> None:
        from .gui import recall_dir, remember_dir

        start = str(Path(recall_dir(self.settings, "compare")) / "comparacao.html")
        path, _ = QFileDialog.getSaveFileName(self, tr("Salvar relatório"), start, tr("Página HTML (*.html)"))
        if path:
            remember_dir(self.settings, path, "compare")
            Path(path).write_text(self._html, encoding="utf-8")


# --------------------------------------------------------------------------- #
# Cobertura do texto
# --------------------------------------------------------------------------- #
class CoverageDialog(QDialog):
    """Quanto do texto do original está no resultado, o que faltou e como ler a nota."""

    def __init__(self, parent, cov, name: str, go_to_page=None, set_cleaning=None):
        from .coverage import percent_text, reason_label

        super().__init__(parent)
        self.setWindowTitle(tr("Cobertura do texto"))
        self.resize(640, 600)
        self.go_to_page = go_to_page
        self.keep_btn = self.clean_btn = None
        lay = QVBoxLayout(self)
        color = "#b26a00" if cov.alert else "#2e7d32"
        lay.addWidget(QLabel(tr('<span style="font-size:20px;font-weight:600;color:{0}">{1}%</span> das palavras '
                                'do original estão no resultado').format(color, percent_text(cov.percent))))
        lay.addWidget(_hint(tr("{0} — {1} de {2} palavras encontradas.").format(
            html.escape(name), num(cov.found), num(cov.words))))
        if cov.set_aside:
            items = "".join(f"<li>{html.escape(reason_label(k))}: {num(v)}</li>" for k, v in
                            sorted(cov.set_aside.items(), key=lambda kv: -kv[1]))
            lay.addWidget(_hint(tr("<b>Tirado de propósito e deixado fora da conta</b> (palavras):") +
                                f"<ul style='margin:2px 0'>{items}</ul>"))
            if set_cleaning is not None and cov.unit == "page":
                row = QHBoxLayout()
                row.addWidget(_hint(tr("Precisa desse texto também? Ele volta para o resultado.")), 1)
                self.keep_btn = QPushButton(tr("Manter tudo e converter de novo"))
                self.keep_btn.setToolTip(tr("Desliga “remover cabeçalhos/rodapés repetidos” e “remover carimbos de "
                                            "assinatura eletrônica” (Configurações › Motor) e converte este "
                                            "documento outra vez. Vale para os próximos também."))
                self.keep_btn.clicked.connect(lambda: (self.accept(), set_cleaning(False)))
                row.addWidget(self.keep_btn)
                lay.addLayout(row)
        elif set_cleaning is not None and cov.unit == "page":
            row = QHBoxLayout()
            row.addWidget(_hint(tr("O resultado está completo: cabeçalhos, rodapés e números de página ficaram. "
                                   "Para leitura corrida ou IA, dá para tirá-los.")), 1)
            self.clean_btn = QPushButton(tr("Tirar repetidos e converter de novo"))
            self.clean_btn.setToolTip(tr("Liga “remover cabeçalhos/rodapés repetidos” e “remover carimbos de "
                                         "assinatura eletrônica” (Configurações › Motor) e converte este documento "
                                         "outra vez. Vale para os próximos também."))
            self.clean_btn.clicked.connect(lambda: (self.accept(), set_cleaning(True)))
            row.addWidget(self.clean_btn)
            lay.addLayout(row)
        if cov.pages_without_text:
            pages = ", ".join(map(str, cov.pages_without_text[:30])) + ("…" if len(cov.pages_without_text) > 30 else "")
            one = len(cov.pages_without_text) == 1
            lay.addWidget(_hint((tr("Página sem texto dentro do arquivo (escaneada ou só imagem): {0}. Para ela "
                                    "vale o aviso de confiança do OCR.") if one else
                                 tr("Páginas sem texto dentro do arquivo (escaneadas ou só imagem): {0}. Para elas "
                                    "vale o aviso de confiança do OCR.")).format(pages)))
        lay.addWidget(QLabel(tr("<b>Trechos do original que não apareceram no resultado</b>")))
        self.missing = QListWidget()
        page_word = {"page": tr("Página {0}"), "slide": tr("Slide {0}")}.get(cov.unit)
        for p, text in cov.missing:
            label = (page_word.format(p) + " — " if page_word else "") + text
            it = QListWidgetItem(label)
            it.setData(Qt.UserRole, p if cov.unit == "page" else 0)
            it.setToolTip(text)
            self.missing.addItem(it)
        if not cov.missing:
            self.missing.addItem(tr("Nenhum trecho faltando."))
        elif go_to_page and cov.unit == "page":
            self.missing.itemDoubleClicked.connect(self._open)
            lay.addWidget(_hint(tr("Clique duas vezes num trecho para ver a página no original.")))
        lay.addWidget(self.missing, 1)
        from .coverage import caveats

        note = QLabel(caveats())
        note.setWordWrap(True)
        note.setStyleSheet(WARN_STYLE)
        lay.addWidget(note)
        bb = QDialogButtonBox(QDialogButtonBox.Close)
        bb.rejected.connect(self.reject)
        bb.accepted.connect(self.accept)
        lay.addWidget(bb)

    def _open(self, item) -> None:
        page = item.data(Qt.UserRole)
        if page and self.go_to_page:
            self.go_to_page(page)


# --------------------------------------------------------------------------- #
# Alerta de manipulação da IA: faixa vermelha com a decisão do usuário
# --------------------------------------------------------------------------- #
def alert_kind_label(kind: str) -> str:
    return {"hidden": tr("texto escondido"), "phrase": tr("frase que dá ordens à IA"),
            "invisible": tr("caracteres invisíveis"),
            "link": tr("link que pode levar seus dados para fora")}.get(kind, kind)


class InjectionPanel(QFrame):
    """Faixa vermelha: com alerta, a conversão do arquivo para até o usuário decidir. Cada alerta tem o seu
    “Ignorar este alerta”; embaixo, “Tirar os trechos e continuar” (tira os que não foram ignorados) e “Ignorar
    todos os alertas e continuar”. Depois de decidir, fica uma linha lembrando a decisão, com a opção de trocar."""

    STYLE = ("QFrame#injectionPanel{background:#c62828; border-radius:6px;}"
             "QFrame#injectionPanel QLabel{color:#ffffff; background:transparent;}"
             "QFrame#injectionPanel QWidget#alertRows{background:transparent;}"
             "QFrame#injectionPanel QPushButton{background:#ffffff; color:#b71c1c; border:none; border-radius:4px;"
             " padding:5px 12px; font-weight:600;}"
             "QFrame#injectionPanel QPushButton:hover{background:#ffe5e5;}"
             "QFrame#injectionPanel QPushButton#ignoreOne{background:transparent; color:#ffffff;"
             " border:1px solid #ffffff; padding:2px 8px; font-weight:500;}"
             "QFrame#injectionPanel QPushButton#ignoreOne:hover{background:#d84343;}")
    MAX_ROWS = 8          # alertas à vista; ignorando um, aparece o próximo

    SNIPPET = 140         # letras do trecho na faixa; o resto em “ver tudo” e ao passar o mouse

    def __init__(self, on_decide, on_page=None, parent=None, on_ignore=None, on_find=None):
        super().__init__(parent)
        from PySide6.QtWidgets import QHBoxLayout, QPushButton, QVBoxLayout, QWidget

        self.setObjectName("injectionPanel")
        self.setStyleSheet(self.STYLE)
        self.on_decide, self.on_page, self.on_ignore, self.on_find = on_decide, on_page, on_ignore, on_find
        self._shown: list = []          # alertas à vista (na ordem das linhas)
        self.current = None             # alerta escolhido (clicado): “Ver no original” abre a página dele
        lay = QVBoxLayout(self)
        lay.setContentsMargins(12, 8, 12, 8)
        self.title = QLabel()
        self.title.setWordWrap(True)
        self.title.setTextFormat(Qt.RichText)
        lay.addWidget(self.title)
        self.rows = QWidget()
        self.rows.setObjectName("alertRows")
        self.rows_lay = QVBoxLayout(self.rows)
        self.rows_lay.setContentsMargins(0, 0, 0, 0)
        self.rows_lay.setSpacing(3)
        lay.addWidget(self.rows)
        self.body = QLabel()
        self.body.setWordWrap(True)
        self.body.setTextFormat(Qt.RichText)
        lay.addWidget(self.body)
        row = QHBoxLayout()
        self.strip_btn = QPushButton(tr("Tirar os trechos e continuar"))
        self.strip_btn.setToolTip(tr("Tira do resultado o texto escondido, os caracteres invisíveis e os parágrafos "
                                     "com frases ou links suspeitos"))
        self.keep_btn = QPushButton(tr("Ignorar todos os alertas e continuar"))
        self.keep_btn.setToolTip(tr("Você conferiu e o trecho pode ficar (por exemplo, um alarme falso)"))
        self.review_btn = QPushButton(tr("Rever os alertas"))
        self.review_btn.setToolTip(tr("Volta a mostrar cada alerta para decidir de novo"))
        self.page_btn = QPushButton(tr("Ver no original"))
        self.strip_btn.clicked.connect(lambda: self.on_decide("strip"))
        self.keep_btn.clicked.connect(lambda: self.on_decide("keep"))
        self.review_btn.clicked.connect(lambda: self.on_decide("review"))
        self.page_btn.clicked.connect(self._open_page)
        for b in (self.strip_btn, self.keep_btn, self.review_btn, self.page_btn):
            b.setCursor(Qt.PointingHandCursor)
            row.addWidget(b)
        row.addStretch(1)
        lay.addLayout(row)
        self._pages: list[int] = []
        self.ignore_btns: list = []
        self.labels: list = []
        self.setVisible(False)

    def _target_page(self) -> int | None:
        if self.current is not None and self.current.page:
            return self.current.page
        return self._pages[0] if self._pages else None

    def _open_page(self) -> None:
        page = self._target_page()
        if page and self.on_page:
            self.on_page(page)

    def _update_page_btn(self) -> None:
        page = self._target_page()
        self.page_btn.setText(tr("Ver no original — página {0}").format(page) if page else tr("Ver no original"))
        self.page_btn.setVisible(bool(page) and self.on_page is not None)

    def select(self, k: int) -> None:
        """Escolhe o alerta da linha k: marca o trecho no texto e “Ver no original” passa a abrir a página dele."""
        if not 0 <= k < len(self._shown):
            return
        self.current = self._shown[k]
        for j, lab in enumerate(self.labels):
            lab.setStyleSheet("font-weight:700; text-decoration:underline;" if j == k else "")
        self._update_page_btn()
        if self.on_find:
            self.on_find(self.current)

    def _link(self, link: str) -> None:
        kind, _, arg = link.partition(":")
        if kind == "page" and self.on_page:
            page = int(arg)
            self.current = next((f for f in self._shown if f.page == page), self.current)
            self._update_page_btn()
            self.on_page(page)
        elif kind == "find":
            self.select(int(arg))
        elif kind == "full":
            self.show_full(int(arg))

    def show_full(self, k: int) -> None:
        """O trecho inteiro do alerta, numa janela (dá para selecionar e copiar)."""
        if not 0 <= k < len(self._shown):
            return
        from PySide6.QtWidgets import QDialog, QDialogButtonBox, QPlainTextEdit, QVBoxLayout

        f = self._shown[k]
        d = QDialog(self.window())             # não herda as cores da faixa vermelha
        d.setWindowTitle(tr("Trecho do alerta"))
        d.resize(620, 360)
        lay = QVBoxLayout(d)
        where = (tr("Página {0}").format(f.page) + " — ") if f.page else ""
        lay.addWidget(QLabel("<b>" + html.escape(where + alert_kind_label(f.kind)) + "</b>"))
        box = QPlainTextEdit(f.detail)
        box.setReadOnly(True)
        lay.addWidget(box, 1)
        bb = QDialogButtonBox()
        bb.addButton(tr("Fechar"), QDialogButtonBox.RejectRole)
        if self.on_find:
            b = bb.addButton(tr("Mostrar no texto"), QDialogButtonBox.ActionRole)
            b.clicked.connect(lambda: (d.accept(), self.select(k)))
        bb.rejected.connect(d.reject)
        lay.addWidget(bb)
        self._full_dialog = d
        d.open()

    def _clear_rows(self) -> None:
        while self.rows_lay.count():
            w = self.rows_lay.takeAt(0).widget()
            if w is not None:
                w.setParent(None)
                w.deleteLater()
        self.ignore_btns = []
        self.labels = []

    def _add_row(self, f, key: str) -> None:
        from PySide6.QtWidgets import QHBoxLayout, QPushButton, QWidget

        w = QWidget()
        h = QHBoxLayout(w)
        h.setContentsMargins(0, 0, 0, 0)
        where = (f"<a style='color:#ffffff' href='page:{f.page}'>" + tr("Página {0}").format(f.page) + "</a> — "
                 if f.page and self.on_page else (tr("Página {0}").format(f.page) + " — " if f.page else ""))
        k = len(self._shown)
        self._shown.append(f)
        long = len(f.detail) > self.SNIPPET
        snip = html.escape(f.detail[:self.SNIPPET] + ("…" if long else ""))
        quote = (f"<a style='color:#ffffff' href='find:{k}'>“{snip}”</a>" if self.on_find else f"“{snip}”")
        more = f" <a style='color:#ffffff' href='full:{k}'>" + html.escape(tr("ver tudo")) + "</a>" if long else ""
        lab = QLabel(f"• {where}{html.escape(alert_kind_label(f.kind))}: {quote}{more}")
        tip = tr("Clique no trecho para marcá-lo no texto.") if self.on_find else ""
        lab.setToolTip("<p style='white-space:pre-wrap'>" + html.escape(f.detail[:3000]) + "</p>"
                       + (f"<p><i>{html.escape(tip)}</i></p>" if tip else ""))
        self.labels.append(lab)
        lab.setWordWrap(True)
        lab.setTextFormat(Qt.RichText)
        lab.linkActivated.connect(self._link)
        lab.setAlignment(Qt.AlignLeft | Qt.AlignVCenter)
        h.addWidget(lab, 1, Qt.AlignVCenter)
        b = QPushButton(tr("Ignorar este alerta"))
        b.setObjectName("ignoreOne")
        b.setCursor(Qt.PointingHandCursor)
        b.setToolTip(tr("Alarme falso: este trecho fica no resultado"))
        b.clicked.connect(lambda _=False, k=key: self.on_ignore and self.on_ignore(k))
        b.setVisible(self.on_ignore is not None)
        h.addWidget(b, 0, Qt.AlignVCenter)
        self.ignore_btns.append(b)
        self.rows_lay.addWidget(w)

    def show_for(self, result) -> None:
        from .injection import KEEP, STRIP, alert_groups, finding_key, needs_decision, pending_groups

        inj = getattr(result, "injection", None)
        self._clear_rows()
        self._shown, self.current = [], None
        if result is None or inj is None or not inj.alert:
            self.setVisible(False)
            return
        self._pages = list(inj.pages)
        n_ignored = len(alert_groups(inj)) - len(pending_groups(result))
        if needs_decision(result):
            groups = pending_groups(result)
            self.title.setText("<b>" + html.escape(tr("⛔ Possível tentativa de manipular a IA que ler este texto. "
                                                      "A conversão deste arquivo está parada até você decidir."))
                               + "</b>")
            for g in groups[:self.MAX_ROWS]:
                self._add_row(g[0], finding_key(g[0]))
            lines = []
            if len(groups) > self.MAX_ROWS:
                lines.append(html.escape(tr("… e mais {0} (aparecem conforme você decide os de cima)").format(
                    num(len(groups) - self.MAX_ROWS))))
            if n_ignored:
                lines.append(html.escape(plural(n_ignored, tr("1 alerta ignorado por você."),
                                                tr("{0} alertas ignorados por você."))))
            lines.append("<i>" + html.escape(tr("O Markinho não garante pegar todas as tentativas e também pode dar "
                                                "alarme falso. Confira o trecho e decida: ele só vai para o resultado "
                                                "com a sua autorização.")) + "</i>")
            self.body.setText("<br>".join(lines))
            self.rows.setVisible(True)
            self.body.setVisible(True)
            self.strip_btn.setText(tr("Tirar os trechos e continuar"))
            self.keep_btn.setText(tr("Ignorar todos os alertas e continuar"))
            self.strip_btn.setVisible(True)
            self.keep_btn.setVisible(True)
            self.review_btn.setVisible(n_ignored > 0)
        else:
            choice = getattr(result, "injection_decision", None)
            if choice == STRIP and n_ignored:
                msg = plural(n_ignored,
                             tr("⚠ Alerta de manipulação da IA: você tirou os trechos suspeitos e ignorou 1 alerta."),
                             tr("⚠ Alerta de manipulação da IA: você tirou os trechos suspeitos e ignorou {0} alertas."))
            elif choice == STRIP:
                msg = tr("⚠ Alerta de manipulação da IA: você decidiu tirar os trechos suspeitos.")
            else:
                msg = tr("⚠ Alerta de manipulação da IA: você decidiu ignorar os alertas (os trechos ficam).")
            self.title.setText("<b>" + html.escape(msg) + "</b>")
            self.rows.setVisible(False)
            self.body.setVisible(False)
            self.strip_btn.setText(tr("Tirar os trechos"))
            self.keep_btn.setText(tr("Ignorar todos os alertas"))
            self.strip_btn.setVisible(choice == KEEP)
            self.keep_btn.setVisible(choice == STRIP)
            self.review_btn.setVisible(True)
        self._update_page_btn()
        self.setVisible(True)


def batch_alert_message(ok: list[str], waiting: list[str], errors: list[str] | None = None,
                        pending: list[str] | None = None) -> str:
    """Resumo do fim do lote: quem ficou pronto e quem depende de você."""
    parts = [tr("Conversão terminada.")]
    if ok:
        parts.append(tr("✓ Prontos ({0}):").format(num(len(ok))) + "\n" + "\n".join(f"   • {n}" for n in ok[:15])
                     + ("\n   …" if len(ok) > 15 else ""))
    if waiting:
        parts.append(tr("⛔ Esperando sua decisão ({0}) — possível tentativa de manipular a IA; a conversão "
                        "destes só continua se você autorizar:").format(num(len(waiting))) + "\n"
                     + "\n".join(f"   • {n}" for n in waiting[:15]) + ("\n   …" if len(waiting) > 15 else ""))
    if pending:
        parts.append(tr("⏳ Pendentes ({0}) — o original tem tarja, riscado, comentários ou alterações que pedem a "
                        "sua escolha antes de entregar o Markdown:").format(num(len(pending))) + "\n"
                     + "\n".join(f"   • {n}" for n in pending[:15]) + ("\n   …" if len(pending) > 15 else ""))
    if errors:
        parts.append(tr("✗ Com erro ({0}):").format(num(len(errors))) + "\n"
                     + "\n".join(f"   • {n}" for n in errors[:15]) + ("\n   …" if len(errors) > 15 else ""))
    return "\n\n".join(parts)


# --------------------------------------------------------------------------- #
# Texto riscado: faixa amarela (não trava nada; a escolha vale para o documento aberto)
# --------------------------------------------------------------------------- #
def struck_choices() -> list[tuple[str, str, str]]:
    """(modo, rótulo do botão, explicação) — na ordem da faixa."""
    return [("manter", tr("Manter riscado"), tr("Fiel ao original: ~~texto~~, e continua riscado ao exportar")),
            ("tirar", tr("Tirar"), tr("Só a versão “valendo”: os trechos riscados saem do resultado")),
            ("fim", tr("Mover para o fim"), tr("O texto fica limpo e os trechos vão para uma seção no fim, com a "
                                              "página. Nada se perde")),
            ("etiqueta", tr("Etiqueta para IA"), tr("[riscado no original: …] — a IA não toma o trecho como válido")),
            ("ignorar", tr("Texto comum"), tr("Sem marca nenhuma (não recomendado: parece que vale)"))]


class StruckPanel(QFrame):
    """Faixa amarela: “N trechos riscados no original. O que fazer?”. Não trava a conversão nem o lote (o padrão
    das Configurações já foi aplicado); escolher aqui vale para o documento aberto."""

    STYLE = ("QFrame#struckPanel{background:#fff4c2; border:1px solid #e0b400; border-radius:6px;}"
             "QFrame#struckPanel QLabel{color:#3d3000; background:transparent;}"
             "QFrame#struckPanel QPushButton{background:#ffffff; color:#3d3000; border:1px solid #c9a400;"
             " border-radius:4px; padding:4px 10px;}"
             "QFrame#struckPanel QPushButton:checked{background:#e0b400; color:#000000; font-weight:600;}"
             "QFrame#struckPanel QPushButton:hover{background:#fff9dc;}")

    def __init__(self, on_choose, on_review, parent=None):
        super().__init__(parent)
        from PySide6.QtWidgets import QHBoxLayout, QPushButton, QVBoxLayout

        self.setObjectName("struckPanel")
        self.setStyleSheet(self.STYLE)
        self.setAccessibleName(tr("Aviso de texto riscado"))
        self.on_choose, self.on_review = on_choose, on_review
        lay = QVBoxLayout(self)
        lay.setContentsMargins(12, 8, 12, 8)
        self.title = QLabel()
        self.title.setWordWrap(True)
        self.title.setTextFormat(Qt.RichText)
        lay.addWidget(self.title)
        row = QHBoxLayout()
        self.buttons: dict[str, QPushButton] = {}
        for mode, label, tip in struck_choices():
            b = QPushButton(label)
            b.setToolTip(tip)
            b.setCheckable(True)
            b.setCursor(Qt.PointingHandCursor)
            b.clicked.connect(lambda _=False, m=mode: self.on_choose(m))
            self.buttons[mode] = b
            row.addWidget(b)
        self.review_btn = QPushButton(tr("Verificar um a um…"))
        self.review_btn.setToolTip(tr("Lista cada trecho com a página e deixa escolher trecho por trecho"))
        self.review_btn.clicked.connect(lambda: self.on_review())
        row.addWidget(self.review_btn)
        row.addStretch(1)
        lay.addLayout(row)
        self.setVisible(False)

    def show_for(self, result, mode: str = "manter", per_item: dict | None = None) -> None:
        items = list(getattr(result, "struck", None) or []) if result is not None else []
        if not items:
            self.setVisible(False)
            return
        from .riscado import summary

        pages = sorted({it.page for it in items if it.page})
        where = ""
        if len(pages) == 1:
            where = " " + tr("(página {0})").format(pages[0])
        elif pages:
            where = " " + tr("(páginas {0})").format(", ".join(str(p) for p in pages[:12]))
        mixed = tr(" — escolhas trecho a trecho") if per_item else ""
        self.title.setText("<b>" + html.escape(summary(items)) + html.escape(where) + "</b> " +
                           html.escape(tr("Riscado costuma querer dizer “revogado” ou “removido”. O que fazer?")) +
                           html.escape(mixed))
        for m, b in self.buttons.items():
            b.setChecked(m == mode and not per_item)
        self.setVisible(True)


class StruckReviewDialog(QDialog):
    """Um a um: cada trecho riscado com a página e a escolha dele."""

    def __init__(self, items, mode: str, per_item: dict | None, on_find=None, parent=None):
        super().__init__(parent)
        from PySide6.QtWidgets import QComboBox, QDialogButtonBox, QPushButton, QTableWidget, QTableWidgetItem, QVBoxLayout

        self.setWindowTitle(tr("Trechos riscados — verificar um a um"))
        self.resize(820, 460)
        self.items = list(items)
        lay = QVBoxLayout(self)
        info = QLabel(tr("Escolha o que fazer com cada trecho. “Ver no texto” marca o trecho em amarelo."))
        info.setWordWrap(True)
        lay.addWidget(info)
        self.table = QTableWidget(len(self.items), 4)
        self.table.setHorizontalHeaderLabels([tr("Página"), tr("Trecho riscado"), tr("O que fazer"), ""])
        self.table.setAccessibleName(tr("Trechos riscados"))
        self.combos = []
        per_item = per_item or {}
        for r, it in enumerate(self.items):
            self.table.setItem(r, 0, QTableWidgetItem(str(it.page) if it.page else "—"))
            cell = QTableWidgetItem(it.text if len(it.text) <= 160 else it.text[:157] + "…")
            cell.setToolTip(it.text)
            self.table.setItem(r, 1, cell)
            combo = QComboBox()
            for m, label, tip in struck_choices():
                combo.addItem(label, m)
                combo.setItemData(combo.count() - 1, tip, Qt.ToolTipRole)
            combo.setCurrentIndex(max(0, combo.findData(per_item.get(it.key, mode))))
            combo.setAccessibleName(tr("O que fazer com o trecho {0}").format(r + 1))
            self.table.setCellWidget(r, 2, combo)
            self.combos.append(combo)
            if on_find is not None:
                b = QPushButton(tr("Ver no texto"))
                b.clicked.connect(lambda _=False, t=it: on_find(t))
                self.table.setCellWidget(r, 3, b)
        self.table.resizeColumnsToContents()
        self.table.horizontalHeader().setStretchLastSection(False)
        self.table.setColumnWidth(1, 420)
        lay.addWidget(self.table)
        bb = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        bb.accepted.connect(self.accept)
        bb.rejected.connect(self.reject)
        lay.addWidget(bb)

    def choices(self) -> dict[str, str]:
        return {it.key: c.currentData() for it, c in zip(self.items, self.combos)}


# --------------------------------------------------------------------------- #
# Popup: tudo o que o documento pede antes de o Markdown ser entregue
# --------------------------------------------------------------------------- #
def decision_choices() -> dict[str, list[tuple[str, str]]]:
    """Opções de cada tipo amarelo (modo, rótulo); a primeira é o padrão do Markinho."""
    return {
        "tarja": [("tirar", tr("Tirar o texto (trocar por █████) — recomendado")),
                  ("manter", tr("Manter o texto (ele continuava no arquivo, debaixo da tarja)"))],
        "struck": [(m, label) for m, label, _tip in struck_choices()],
        "comments": [("fora", tr("Deixar de fora (só avisar)")),
                     ("junto", tr("Junto do trecho comentado, em quadro de nota")),
                     ("rodape", tr("Como notas de rodapé")),
                     ("fim", tr("Todos no fim, com a página ou célula")),
                     ("etiqueta", tr("Etiqueta no texto: [comentário de …]"))],
        "doc_revisions": [("conferir", tr("Entendi: vou conferir o texto (o excluído pode ter vindo junto)"))],
        "watermark": [("aviso", tr("Só avisar (o texto fica sem a marca)")),
                      ("topo", tr("Pôr uma linha no começo: “Marca d'água no original: …”"))],
        "attachments": [("fora", tr("Deixar de fora (só avisar)")),
                        ("converter", tr("Converter os anexos e pôr no fim, cada um na sua seção"))],
    }


class DecisionDialog(QDialog):
    """“Este documento pede decisões antes de ser entregue”: o alerta vermelho (se houver) e cada item amarelo,
    com a sua escolha. Só ao confirmar o Markdown é liberado (salvar, copiar, exportar)."""

    def __init__(self, result, current: dict[str, str], parent=None, on_review_struck=None, red: bool = False):
        super().__init__(parent)
        from PySide6.QtWidgets import QComboBox, QDialogButtonBox, QGroupBox, QPushButton, QRadioButton, QVBoxLayout

        from .decisoes import count, labels, pending

        self.setWindowTitle(tr("Este documento pede decisões antes de ser entregue"))
        self.setMinimumWidth(640)
        lay = QVBoxLayout(self)
        intro = QLabel(tr("<b>{0}</b> está pendente: o Markdown só é entregue (salvar, copiar, exportar) depois "
                          "que você decidir os itens abaixo.").format(html.escape(Path(str(result.source)).name)))
        intro.setWordWrap(True)
        intro.setTextFormat(Qt.RichText)
        lay.addWidget(intro)
        self.red_choice = None
        if red and getattr(result, "injection", None) is not None:
            box = QGroupBox(tr("⛔ Possível manipulação da IA (segurança)"))
            box.setStyleSheet("QGroupBox{border:2px solid #c62828; border-radius:6px; margin-top:12px; padding:8px;}"
                              "QGroupBox::title{color:#c62828; subcontrol-origin: margin; left:8px;}")
            bl = QVBoxLayout(box)
            info = QLabel(html.escape(result.injection.summary()))
            info.setWordWrap(True)
            bl.addWidget(info)
            self.red_strip = QRadioButton(tr("Tirar os trechos suspeitos e continuar (recomendado)"))
            self.red_keep = QRadioButton(tr("Ignorar os alertas e continuar (conferi: é alarme falso)"))
            self.red_later = QRadioButton(tr("Decidir depois, vendo cada alerta na faixa vermelha"))
            self.red_later.setChecked(True)
            for b in (self.red_strip, self.red_keep, self.red_later):
                bl.addWidget(b)
            lay.addWidget(box)
            self.red_choice = True
        lab = labels()
        opts = decision_choices()
        self.combos: dict[str, QComboBox] = {}
        self.never: dict[str, QCheckBox] = {}
        for kind in pending(result):
            box = QGroupBox(f"⚠ {lab[kind]} ({count(result, kind)})")
            box.setStyleSheet("QGroupBox{border:2px solid #e0b400; border-radius:6px; margin-top:12px; padding:8px;}"
                              "QGroupBox::title{color:#8a6d00; subcontrol-origin: margin; left:8px;}")
            bl = QVBoxLayout(box)
            hint = QLabel(self._hint(kind, result))
            hint.setWordWrap(True)
            bl.addWidget(hint)
            combo = QComboBox()
            for mode, label in opts[kind]:
                combo.addItem(label, mode)
            combo.setCurrentIndex(max(0, combo.findData(current.get(kind, opts[kind][0][0]))))
            combo.setAccessibleName(lab[kind])
            bl.addWidget(combo)
            self.combos[kind] = combo
            if kind == "struck" and on_review_struck is not None:
                b = QPushButton(tr("Verificar um a um…"))
                b.clicked.connect(lambda: on_review_struck(self))
                bl.addWidget(b)
            if kind != "doc_revisions":
                never = QCheckBox(tr("Usar sempre esta escolha e não perguntar de novo"))
                bl.addWidget(never)
                self.never[kind] = never
            lay.addWidget(box)
        bb = QDialogButtonBox()
        self.ok_btn = bb.addButton(tr("Confirmar e liberar"), QDialogButtonBox.AcceptRole)
        bb.addButton(tr("Decidir depois"), QDialogButtonBox.RejectRole)
        bb.accepted.connect(self.accept)
        bb.rejected.connect(self.reject)
        lay.addWidget(bb)

    @staticmethod
    def _hint(kind: str, result) -> str:
        if kind == "tarja":
            sample = ", ".join(sorted({f"p. {c.page}" for c in result.covered})[:6])
            return tr("Quem pôs a tarja queria esconder, mas o texto continuava no arquivo ({0}).").format(sample)
        if kind == "struck":
            return tr("Riscado costuma querer dizer “revogado” ou “removido”.")
        if kind == "comments":
            return tr("Comentários trazem o nome de quem comentou. Os que parecem dar ordens à IA nunca entram.")
        if kind == "watermark":
            return "; ".join(f"“{w.text}”" for w in result.watermarks[:3]) + " — " + \
                tr("o documento pode ser rascunho ou ter uso restrito.")
        if kind == "attachments":
            return ", ".join(a.name for a in result.attachments[:6])
        return tr("O leitor deste formato antigo não separa o que foi excluído: abra no Word, aceite ou rejeite as "
                  "alterações e salve como .docx para um resultado certo.")

    def choices(self) -> dict[str, str]:
        return {k: c.currentData() for k, c in self.combos.items()}

    def remember(self) -> list[str]:
        return [k for k, b in self.never.items() if b.isChecked()]

    def red(self) -> str | None:
        if not self.red_choice:
            return None
        return "strip" if self.red_strip.isChecked() else "keep" if self.red_keep.isChecked() else None
