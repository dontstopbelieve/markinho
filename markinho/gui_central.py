# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 dontstopbelieve — Markinho
"""Modelo Central da janela (o padrão) e a janela “Aparência e acessibilidade”.

- ``NavRail``: menu lateral com as ações principais (botões de verdade: Tab chega em todos, Enter/Espaço
  acionam, leitores de tela leem o nome e a explicação de cada um).
- ``TopStrip``: faixa do alto com documento, fila, velocidade, motor, MCP e “sem internet”.
- ``ResultCard``: cartão com o estado do documento aberto (páginas, tempo, cobertura, alerta de IA, caracteres).
- ``LotStrip``: rodapé do lote — um botão por arquivo (com ícone e nome do estado, não só cor) e “X de Y prontos”.
- ``AppearanceDialog``: modelo, tema, fonte, tamanho e espaçamento das letras, com efeito na hora.

A faixa do alto e o cartão também recebem foco pelo Tab e têm um nome acessível com tudo o que mostram,
para quem usa leitor de tela não depender da leitura visual das colunas.
"""
from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import Qt, QTimer
from PySide6.QtGui import QFont
from PySide6.QtWidgets import (
    QButtonGroup, QComboBox, QDialog, QFormLayout, QFrame, QGridLayout, QHBoxLayout, QLabel, QPushButton,
    QRadioButton, QSizePolicy, QSlider, QToolButton, QVBoxLayout, QWidget,
)

from . import appearance
from .i18n import num, tr


def _repolish(w: QWidget) -> None:
    w.style().unpolish(w)
    w.style().polish(w)


def _cap(text: str) -> QLabel:
    lb = QLabel(text.upper())
    lb.setProperty("cap", True)
    return lb


def _val(text: str = "—", kind: str = "true") -> QLabel:
    lb = QLabel(text)
    lb.setProperty("val", kind)
    lb.setTextFormat(Qt.PlainText)
    return lb


class NavRail(QFrame):
    """Menu lateral do modelo Central. ``mw`` é a janela principal (MainWindow)."""

    def __init__(self, mw):
        super().__init__()
        self.mw = mw
        self.setObjectName("rail")
        self.setAttribute(Qt.WA_StyledBackground, True)
        self.setAccessibleName(tr("Menu principal"))
        self.setSizePolicy(QSizePolicy.Fixed, QSizePolicy.Expanding)
        lay = QVBoxLayout(self)
        lay.setContentsMargins(0, 12, 0, 10)
        lay.setSpacing(1)
        # sem o nome do programa aqui: ele já está no cabeçalho (revisão de 09/12/2026, “não repetir o logo”)
        self.buttons: dict[str, QPushButton] = {}
        mw_ = mw
        acts = [
            ("add", tr("Adicionar"), mw_.act_add, None),
            ("paste", tr("Colar"), mw_.act_paste, None),
            ("convert", tr("Converter"), mw_.act_convert, None),
            ("save", tr("Salvar"), mw_.act_save, None),
            ("export", tr("Exportar"), mw_.act_export, None),
            ("ai", tr("Para IA"), mw_.act_ai, None),
        ]
        panels = [
            ("queue", tr("Fila"), None, tr("Mostra ou esconde a lista de arquivos")),
            ("anon", tr("Anonimizar"), None, tr("Esconde CPF, e-mails, telefones, nomes… do documento aberto ou de "
                                                "um arquivo Markdown")),
            ("alert", tr("Alerta de IA"), None, tr("Vai para o próximo arquivo que espera sua decisão sobre uma "
                                                   "possível tentativa de manipular a IA")),
            ("mcp", tr("MCP"), None, tr("Deixar assistentes de IA (Claude Desktop, Cursor, VS Code…) converterem "
                                        "arquivos pelo Markinho")),
        ]
        adjust = [
            ("settings", tr("Configurações"), None, tr("Mostra ou esconde o painel de configurações (F9)")),
            ("look", tr("Aparência"), None, tr("Modelo da janela, tema claro ou escuro, fonte, tamanho e espaço "
                                               "entre as letras")),
        ]
        # ações (fazem algo na hora) separadas do que abre painéis e dos ajustes (revisão de 09/12/2026)
        groups = [(tr("Ações"), acts), (tr("Painéis"), panels), (tr("Ajustes"), adjust)]
        for n, (title, items) in enumerate(groups):
            cap = _cap(title)
            cap.setObjectName("railGroup")
            cap.setProperty("first", n == 0)
            cap.setContentsMargins(14, 8 if n else 0, 8, 4)
            lay.addWidget(cap)
            self._add_buttons(lay, items)
        self._wire(mw)

    def _add_buttons(self, lay, items) -> None:
        for key, text, action, tip in items:
            b = QPushButton(text.upper())
            b.setAccessibleName(text)
            b.setCursor(Qt.PointingHandCursor)
            b.setFocusPolicy(Qt.StrongFocus)
            if action is not None:
                self._bind(b, action, text)
            else:
                b.setToolTip(tip or "")
                b.setAccessibleDescription(tip or "")
            self.buttons[key] = b
            lay.addWidget(b)

    def _wire(self, mw) -> None:
        lay = self.layout()
        bt = self.buttons
        bt["convert"].setProperty("primary", True)
        bt["queue"].setCheckable(True)
        bt["queue"].setChecked(True)
        bt["queue"].toggled.connect(self._toggle_queue)
        bt["settings"].setCheckable(True)
        bt["settings"].toggled.connect(self._toggle_settings)
        bt["anon"].clicked.connect(mw.anonymize_file)
        bt["alert"].clicked.connect(self._next_alert)
        bt["mcp"].clicked.connect(mw.open_mcp)
        bt["look"].clicked.connect(mw.open_appearance)
        lay.addStretch(1)                # “Funciona sem internet” fica só no cabeçalho (uma vez)
        self.setMinimumWidth(176)
        self.setMaximumWidth(230)

    @staticmethod
    def _bind(button: QPushButton, action, text: str) -> None:
        """O botão faz o mesmo que a ação da janela e fica ativo/inativo junto com ela."""
        def sync():
            button.setEnabled(action.isEnabled())
            tip = action.toolTip() or text
            button.setToolTip(tip)
            button.setAccessibleDescription(tip if tip != text else "")

        button.clicked.connect(action.trigger)
        action.changed.connect(sync)
        sync()

    def _toggle_queue(self, on: bool) -> None:
        self.mw._left.setVisible(on)

    def _toggle_settings(self, on: bool) -> None:
        if self.mw._dock.isVisible() != on:
            self.mw._dock.setVisible(on)

    def _next_alert(self) -> None:
        self.mw.go_next_alert()

    def sync(self) -> None:
        """Botões que espelham o estado da janela (fila e painel visíveis, alerta pendente)."""
        mw = self.mw
        for key, on in (("queue", mw._left.isVisible() or mw._left.isHidden() is False),
                        ("settings", mw._dock.isVisible())):
            b = self.buttons[key]
            if b.isChecked() != on:
                b.blockSignals(True)
                b.setChecked(on)
                b.blockSignals(False)
        from .gui import waiting_decision

        waiting = sum(1 for e in mw.entries.values() if waiting_decision(e))
        b = self.buttons["alert"]
        label = tr("Alerta de IA") + (f" ({waiting})" if waiting else "")
        b.setText(label.upper())
        b.setAccessibleName(label)
        b.setEnabled(bool(waiting))


class _Fields(QFrame):
    """Linha de rótulo pequeno + valor, com um nome acessível que junta tudo."""

    def __init__(self, object_name: str, keys: list[tuple[str, str]], columns: int | None = None):
        super().__init__()
        self.setObjectName(object_name)
        self.setAttribute(Qt.WA_StyledBackground, True)
        self.setFocusPolicy(Qt.TabFocus)          # o leitor de tela chega aqui pelo Tab e lê o resumo
        self.labels: dict[str, QLabel] = {}
        self.caps: dict[str, str] = {}
        grid = QGridLayout(self)
        grid.setContentsMargins(12, 6, 12, 6)
        grid.setHorizontalSpacing(22)
        grid.setVerticalSpacing(1)
        self.grid = grid
        for col, (key, cap) in enumerate(keys):
            self.caps[key] = cap
            grid.addWidget(_cap(cap), 0, col)
            v = _val()
            grid.addWidget(v, 1, col)
            self.labels[key] = v

    def set(self, key: str, text: str, kind: str = "true") -> None:
        lb = self.labels[key]
        lb.setText(text)
        if lb.property("val") != kind:
            lb.setProperty("val", kind)
            _repolish(lb)

    def summary(self) -> str:
        return "; ".join(f"{self.caps[k]}: {lb.text()}" for k, lb in self.labels.items() if lb.isVisible()
                         or not self.isVisible())


class TopStrip(_Fields):
    def __init__(self):
        super().__init__("topStrip", [("doc", tr("Documento")), ("queue", tr("Fila")),
                                      ("speed", tr("Velocidade")), ("engine", tr("Motor")), ("mcp", tr("MCP"))])
        self.grid.setColumnStretch(0, 1)
        self.labels["doc"].setMinimumWidth(80)
        self.labels["doc"].setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Preferred)


class ResultCard(_Fields):
    def __init__(self):
        super().__init__("resultCard", [("pages", tr("Páginas")), ("time", tr("Tempo")),
                                        ("coverage", tr("Cobertura")), ("alert", tr("Alerta de IA")),
                                        ("chars", tr("Caracteres"))])
        self.title = QLabel()
        self.title.setProperty("val", "acc")
        self.title.setTextFormat(Qt.PlainText)
        self.grid.addWidget(self.title, 0, 5, 2, 1, Qt.AlignRight | Qt.AlignVCenter)
        self.grid.setColumnStretch(5, 1)

    def set_state(self, state: str, text: str) -> None:
        self.title.setText("●  " + text.upper())
        self.title.setProperty("val", {"ok": "ok", "warn": "warn"}.get(state, "acc"))
        self.setProperty("state", state)
        _repolish(self.title)
        _repolish(self)
        self.setAccessibleName(tr("Resultado: {0}").format(text))

    def summary(self) -> str:
        return super().summary()


class LotStrip(QFrame):
    """Rodapé do lote: um botão por arquivo (até ``MAX``) e quantos estão prontos."""

    MAX = 14

    def __init__(self, mw):
        super().__init__()
        self.mw = mw
        self.setObjectName("lotStrip")
        self.setAttribute(Qt.WA_StyledBackground, True)
        self.setAccessibleName(tr("Lote"))
        lay = QHBoxLayout(self)
        lay.setContentsMargins(10, 4, 10, 4)
        lay.setSpacing(4)
        lay.addWidget(_cap(tr("Lote")))
        self.row = QHBoxLayout()
        self.row.setSpacing(2)
        lay.addLayout(self.row, 1)
        self.more = QLabel()
        self.more.setProperty("cap", True)
        lay.addWidget(self.more)
        self.count = _val("", "true")
        lay.addWidget(self.count)
        self.group = QButtonGroup(self)
        self.group.setExclusive(True)
        self.buttons: list[QToolButton] = []

    @staticmethod
    def state(e) -> tuple[str, str, str]:
        """(chave, texto para quem lê, ícone) do arquivo — o estado nunca é só a cor."""
        from .gui import waiting_decision

        if e.busy:
            return "busy", tr("convertendo agora"), "refresh-cw"
        if e.queued:
            return "queued", tr("na fila"), "clock"
        if e.error:
            return "error", tr("deu erro"), "circle-x"
        if waiting_decision(e):
            return "waiting", tr("esperando decisão"), "triangle-alert"
        if e.result is not None:
            from .core import is_alert

            rep = e.result.fix_report
            if (rep is not None and rep.warnings()) or any(is_alert(w) for w in e.result.warnings) \
                    or e.result.review_pages:
                return "done_warn", tr("pronto, com avisos"), "triangle-alert"
            return "done", tr("pronto para salvar"), "circle-check"
        return "queued", tr("na fila"), "clock"

    def refresh(self) -> None:
        from . import icons

        mw = self.mw
        items = [mw.list.item(i) for i in range(mw.list.count())]
        from .gui import ROLE_PATH

        keys = [it.data(ROLE_PATH) for it in items]
        entries = [mw.entries.get(k) for k in keys]
        current = mw.list.currentRow()
        while len(self.buttons) < min(len(entries), self.MAX):
            b = QToolButton()
            b.setCheckable(True)
            b.setToolButtonStyle(Qt.ToolButtonTextBesideIcon)
            b.setFocusPolicy(Qt.StrongFocus)
            b.setCursor(Qt.PointingHandCursor)
            idx = len(self.buttons)
            b.clicked.connect(lambda _c=False, i=idx: self.mw.list.setCurrentRow(i))
            self.group.addButton(b)
            self.row.addWidget(b)
            self.buttons.append(b)
        colors = {"done": icons.semantic("ok"), "done_warn": icons.semantic("warn"),
                  "waiting": icons.semantic("error"), "error": icons.semantic("error"),
                  "busy": None, "queued": icons.muted_color()}
        for i, b in enumerate(self.buttons):
            if i >= len(entries) or entries[i] is None:
                b.setVisible(False)
                continue
            e = entries[i]
            key, said, icon = self.state(e)
            name = e.custom or (Path(e.path).name if not e.path.startswith("<") else items[i].text())
            short = name if len(name) <= 18 else name[:16] + "…"
            b.setText(short)
            b.setIcon(icons.icon(icon, colors[key]))
            b.setToolTip(f"{name} — {said}")
            b.setAccessibleName(f"{name}: {said}")
            b.setChecked(i == current)
            b.setVisible(True)
        rest = len(entries) - self.MAX
        self.more.setText(f"+{rest}" if rest > 0 else "")
        done = sum(1 for e in entries if e is not None and self.state(e)[0] in ("done", "done_warn"))
        text = tr("{0} de {1} prontos").format(num(done), num(len(entries)))
        self.count.setText(text.upper())
        self.count.setAccessibleName(text)
        waiting = sum(1 for e in entries if e is not None and self.state(e)[0] == "waiting")
        kind = "warn" if waiting else "ok" if entries and done == len(entries) else "true"
        if self.count.property("val") != kind:
            self.count.setProperty("val", kind)
            _repolish(self.count)
        self.setAccessibleDescription(text)
        self.setVisible(bool(entries))


class CentralParts:
    """Monta e atualiza as peças do modelo Central dentro da janela principal."""

    def __init__(self, mw):
        self.mw = mw
        self.rail = NavRail(mw)
        self.top = TopStrip()
        self.card = ResultCard()
        self.lot = LotStrip(mw)
        self._timer = QTimer(mw, singleShot=True, interval=60, timeout=self.refresh)
        self._mcp: tuple[float, str] | None = None

    def schedule(self) -> None:
        self._timer.start()

    def _mcp_text(self) -> tuple[str, str]:
        """MCP ligado (alguma pasta autorizada) ou desligado. Só lê o arquivo de configuração (nada é executado)."""
        import time

        now = time.monotonic()
        if self._mcp is None or now - self._mcp[0] > 5:
            try:
                from .mcp_server import load_config

                cfg = load_config()
                on = bool(cfg.get("folders")) and not cfg.get("tampered")
            except Exception:  # noqa: BLE001 — a faixa nunca derruba a janela
                on = False
            self._mcp = (now, "on" if on else "off")
        return (tr("Ligado"), "ok") if self._mcp[1] == "on" else (tr("Desligado"), "true")

    def forget_mcp(self) -> None:
        self._mcp = None

    def refresh(self) -> None:
        mw = self.mw
        if getattr(mw, "_template", "central") != "central":      # no Clássico as peças ficam escondidas
            return
        try:
            self.top.objectName()
        except RuntimeError:                                       # janela já fechada
            return
        from .gui import waiting_decision
        from .report import decimal, page_count, speed

        e = mw._current()
        entries = list(mw.entries.values())
        done = sum(1 for x in entries if x.result is not None and not x.busy and not x.error)
        top, card = self.top, self.card
        name = "—"
        if e is not None:
            name = e.custom or (Path(e.path).name if not e.path.startswith("<") else tr("Documento novo"))
        top.set("doc", name, "acc" if e is not None else "true")
        top.labels["doc"].setToolTip(name)
        top.set("queue", f"{num(done)}/{num(len(entries))}" if entries else "0")
        res = e.result if e is not None and not e.busy else None
        pages = page_count(res) if res is not None else None
        v = speed(pages, res.seconds) if res is not None else None
        top.set("speed", tr("{0} pág/s").format(decimal(v)) if v else "—")
        if res is not None:
            engine = res.converter or res.engine
        else:
            from .engines import AUTO, ENGINES

            key = mw.panel.engine_id()
            eng = ENGINES.get(key)
            engine = tr("Automático") if key == AUTO else getattr(eng, "name", None) or key
        top.set("engine", str(engine).upper())
        mcp, kind = self._mcp_text()
        top.set("mcp", mcp.upper(), kind)
        top.setAccessibleName(tr("Informações"))
        top.setAccessibleDescription(top.summary())
        # cartão do resultado
        card.setVisible(e is not None)
        if e is None:
            self.rail.sync()
            self.lot.refresh()
            return
        if e.busy:
            prog = e.progress
            card.set_state("busy", tr("Convertendo") + (f" {prog[0]}/{prog[1]}" if prog and prog[1] > 1 else ""))
        elif e.queued:
            card.set_state("queued", tr("Na fila"))
        elif e.error:
            card.set_state("warn", tr("Erro na conversão"))
        elif waiting_decision(e):
            card.set_state("warn", tr("Esperando sua decisão"))
        elif res is not None:
            card.set_state("ok", tr("Pronto para salvar"))
        else:
            card.set_state("queued", tr("Na fila"))
        card.set("pages", num(pages) if pages else "—")
        card.set("time", (decimal(res.seconds) + " s") if res is not None else "—")
        cov = getattr(res, "coverage", None) if res is not None else None
        if cov is not None:
            card.set("coverage", f"{decimal(cov.percent)}%", "warn" if cov.alert else "ok")
        else:
            card.set("coverage", "—")
        inj = getattr(res, "injection", None) if res is not None else None
        if inj is not None and inj.alert:
            card.set("alert", tr("Decidir") if waiting_decision(e) else tr("Decidido"), "warn")
        elif res is not None:
            card.set("alert", tr("Nenhum"), "ok")
        else:
            card.set("alert", "—")
        card.set("chars", num(len(e.text)) if res is not None else "—")
        card.setAccessibleDescription(card.summary())
        self.rail.sync()
        self.lot.refresh()


class AppearanceDialog(QDialog):
    """Aparência e acessibilidade. Tudo vale na hora; “Cancelar” volta ao que era."""

    SAMPLE = "Markinho — 0O 1lI rn m · Ação, São Paulo, 2026"

    def __init__(self, parent, settings, on_change):
        super().__init__(parent)
        self.setWindowTitle(tr("Aparência e acessibilidade"))
        self.setAccessibleName(tr("Aparência e acessibilidade"))
        self.settings = settings
        self.on_change = on_change
        self.original = appearance.Look.load(settings)
        look = self.original
        lay = QVBoxLayout(self)
        form = QFormLayout()
        lay.addLayout(form)

        # modelo
        self.tpl_group = QButtonGroup(self)
        tpl_box = QVBoxLayout()
        self.tpl_buttons: dict[str, QRadioButton] = {}
        for key, desc in (("central", tr("Menu lateral, faixa de informações no alto, cartão do resultado e "
                                         "rodapé do lote.")),
                          ("classico", tr("A janela de antes: barra de ferramentas e etapas ① ② ③."))):
            rb = QRadioButton(appearance.template_label(key))
            rb.setToolTip(desc)
            rb.setAccessibleDescription(desc)
            self.tpl_group.addButton(rb)
            self.tpl_buttons[key] = rb
            tpl_box.addWidget(rb)
            hint = QLabel(desc)
            hint.setProperty("hint", True)
            hint.setWordWrap(True)
            hint.setContentsMargins(22, 0, 0, 4)
            tpl_box.addWidget(hint)
        self.tpl_buttons[look.template].setChecked(True)
        tpl_label = QLabel(tr("Modelo da janela:"))
        form.addRow(tpl_label, tpl_box)

        # tema
        self.theme = QComboBox()
        for key in appearance.THEMES:
            self.theme.addItem(appearance.theme_label(key), key)
        self.theme.setCurrentIndex(max(0, self.theme.findData(look.theme)))
        self.theme.setAccessibleName(tr("Tema"))
        form.addRow(self._buddy(tr("&Tema:"), self.theme), self.theme)

        # fonte
        self.font = QComboBox()
        fams = appearance.register_fonts()
        for key in appearance.available_fonts():
            self.font.addItem(appearance.font_label(key), key)
            fam = fams.get(key)
            if fam:
                self.font.setItemData(self.font.count() - 1, QFont(fam), Qt.FontRole)
        self.font.setCurrentIndex(max(0, self.font.findData(look.font)))
        self.font.setAccessibleName(tr("Fonte"))
        form.addRow(self._buddy(tr("&Fonte:"), self.font), self.font)

        # tamanho
        self.scale = QSlider(Qt.Horizontal)
        self.scale.setRange(appearance.SCALE_MIN, appearance.SCALE_MAX)
        self.scale.setSingleStep(10)
        self.scale.setPageStep(20)
        self.scale.setTickInterval(20)
        self.scale.setTickPosition(QSlider.TicksBelow)
        self.scale.setValue(look.scale)
        self.scale_label = QLabel()
        self.scale.setAccessibleName(tr("Tamanho das letras"))
        srow = QHBoxLayout()
        smaller = QPushButton("A−")
        smaller.setAccessibleName(tr("Diminuir as letras"))
        smaller.clicked.connect(lambda: self.scale.setValue(self.scale.value() - 10))
        bigger = QPushButton("A+")
        bigger.setAccessibleName(tr("Aumentar as letras"))
        bigger.clicked.connect(lambda: self.scale.setValue(self.scale.value() + 10))
        for b in (smaller, bigger):
            b.setFixedWidth(44)
        srow.addWidget(smaller)
        srow.addWidget(self.scale, 1)
        srow.addWidget(bigger)
        srow.addWidget(self.scale_label)
        form.addRow(self._buddy(tr("Ta&manho das letras:"), self.scale), srow)

        # espaçamento
        self.spacing = QSlider(Qt.Horizontal)
        self.spacing.setRange(0, appearance.SPACING_MAX)
        self.spacing.setSingleStep(2)
        self.spacing.setPageStep(6)
        self.spacing.setTickInterval(6)
        self.spacing.setTickPosition(QSlider.TicksBelow)
        self.spacing.setValue(look.spacing)
        self.spacing.setAccessibleName(tr("Espaço entre as letras"))
        self.spacing_label = QLabel()
        prow = QHBoxLayout()
        prow.addWidget(self.spacing, 1)
        prow.addWidget(self.spacing_label)
        form.addRow(self._buddy(tr("&Espaço entre as letras:"), self.spacing), prow)

        self.sample = QLabel(self.SAMPLE)
        self.sample.setObjectName("card")
        self.sample.setContentsMargins(12, 10, 12, 10)
        self.sample.setWordWrap(True)
        self.sample.setAccessibleName(tr("Exemplo de texto"))
        lay.addWidget(self.sample)
        note = QLabel(tr("Vale para a janela inteira, em qualquer modelo e tema. O tamanho do texto do documento "
                         "também muda com A− / A+ ao lado das abas. Os leitores de tela (NVDA, Narrador, VoiceOver, "
                         "Orca) leem os botões e as informações em todos os modelos."))
        note.setProperty("hint", True)
        note.setWordWrap(True)
        lay.addWidget(note)
        btns = QHBoxLayout()
        reset = QPushButton(tr("Voltar ao padrão"))
        reset.clicked.connect(self.reset)
        cancel = QPushButton(tr("Cancelar"))
        cancel.clicked.connect(self.reject)
        ok = QPushButton(tr("Fechar"))
        ok.setProperty("primary", True)
        ok.setDefault(True)
        ok.clicked.connect(self.accept)
        btns.addWidget(reset)
        btns.addStretch(1)
        btns.addWidget(cancel)
        btns.addWidget(ok)
        lay.addLayout(btns)
        self._labels()
        self.tpl_group.buttonToggled.connect(lambda _b, on: on and self._changed())
        self.theme.currentIndexChanged.connect(lambda _i: self._changed())
        self.font.currentIndexChanged.connect(lambda _i: self._changed())
        self.scale.valueChanged.connect(lambda _v: self._changed())
        self.spacing.valueChanged.connect(lambda _v: self._changed())
        self.resize(560, self.sizeHint().height())

    @staticmethod
    def _buddy(text: str, w: QWidget) -> QLabel:
        lb = QLabel(text)
        lb.setBuddy(w)                 # Alt+letra leva ao controle; o leitor de tela lê o rótulo com ele
        return lb

    def look(self) -> appearance.Look:
        tpl = next((k for k, b in self.tpl_buttons.items() if b.isChecked()), "central")
        return appearance.Look(template=tpl, theme=self.theme.currentData(), font=self.font.currentData(),
                               scale=self.scale.value(), spacing=self.spacing.value())

    def _labels(self) -> None:
        self.scale_label.setText(f"{self.scale.value()}%")
        self.spacing_label.setText(f"+{self.spacing.value()}%")
        self.scale.setAccessibleDescription(f"{self.scale.value()}%")
        self.spacing.setAccessibleDescription(f"+{self.spacing.value()}%")

    def _changed(self) -> None:
        self._labels()
        look = self.look()
        look.save(self.settings)
        self.on_change(look)

    def reset(self) -> None:
        d = appearance.DEFAULT
        for w in (self.theme, self.font, self.scale, self.spacing):
            w.blockSignals(True)
        self.tpl_buttons[d.template].setChecked(True)
        self.theme.setCurrentIndex(max(0, self.theme.findData(d.theme)))
        self.font.setCurrentIndex(max(0, self.font.findData(d.font)))
        self.scale.setValue(d.scale)
        self.spacing.setValue(d.spacing)
        for w in (self.theme, self.font, self.scale, self.spacing):
            w.blockSignals(False)
        self._changed()

    def reject(self) -> None:
        self.original.save(self.settings)
        self.on_change(self.original)
        super().reject()
