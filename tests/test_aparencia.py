"""Aparência e acessibilidade: modelos Central/Clássico, tema, fontes livres, tamanho e espaço entre as letras."""
import os

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
QtWidgets = pytest.importorskip("PySide6.QtWidgets")

from PySide6.QtCore import QSettings, Qt  # noqa: E402
from PySide6.QtGui import QFont, QPalette  # noqa: E402

from markinho import appearance  # noqa: E402
from markinho.gui_simple import stylesheet  # noqa: E402


@pytest.fixture
def app_state():
    """Guarda e devolve a aparência do QApplication (é um só para todos os testes)."""
    app = QtWidgets.QApplication.instance()
    saved = (QFont(app.font()), QPalette(app.palette()), app.styleSheet(), app.property("markinho_template"))
    yield app
    app.setFont(saved[0])
    app.setPalette(saved[1])
    app.setStyleSheet(saved[2])
    app.setProperty("markinho_template", saved[3])


@pytest.fixture
def settings(tmp_path):
    QSettings.setPath(QSettings.IniFormat, QSettings.UserScope, str(tmp_path))
    QSettings.setDefaultFormat(QSettings.IniFormat)
    s = QSettings("Markinho", "Markinho")
    for k in ("ui/template", "theme", "ui/font", "ui/font_scale", "ui/letter_spacing"):
        s.remove(k)
    return s


@pytest.fixture
def win(settings, app_state):
    from markinho.gui import MainWindow

    w = MainWindow()
    yield w
    w.close()


def test_padrao_e_valores_estranhos(settings):
    look = appearance.Look.load(settings)
    assert look == appearance.Look("central", "system", "system", 100, 0)        # Central é o padrão
    for k, v in (("ui/template", "xyz"), ("theme", "roxo"), ("ui/font", "comic"), ("ui/font_scale", "9999"),
                 ("ui/letter_spacing", "-5")):
        settings.setValue(k, v)
    look = appearance.Look.load(settings)
    assert (look.template, look.theme, look.font, look.scale, look.spacing) == \
        ("central", "system", "system", appearance.SCALE_MAX, 0)
    settings.setValue("ui/font_scale", "abc")
    assert appearance.Look.load(settings).scale == 100
    appearance.Look("classico", "dark", "atkinson", 130, 12).save(settings)
    assert appearance.Look.load(settings) == appearance.Look("classico", "dark", "atkinson", 130, 12)


def test_fontes_livres_registradas():
    fams = appearance.register_fonts()
    assert set(fams) == {"atkinson", "opendyslexic", "jetbrains"}
    assert appearance.available_fonts() == list(appearance.FONTS)
    assert appearance.family("system") is None and appearance.family("atkinson")
    assert "JetBrains" in appearance.mono_family()
    for key in appearance.FONTS:                       # nomes legíveis nas três línguas (texto traduzível)
        assert appearance.font_label(key)
    # cada fonte vai com a licença (SIL OFL 1.1) ao lado
    names = {p.name for p in appearance.FONTS_DIR.iterdir()}
    assert {"OFL-AtkinsonHyperlegible.txt", "OFL-OpenDyslexic.txt", "OFL-JetBrainsMono.txt"} <= names
    for files in appearance.FONT_FILES.values():
        assert set(files) <= names


def test_folha_de_estilo_acompanha_tamanho_e_modelo():
    classico = stylesheet(False)
    assert "#rail " not in classico and "#appName { font-size: 17px" in classico
    big = stylesheet(True, template="central", scale=150, mono="JetBrains Mono")
    assert "#rail " in big and "#appName { font-size: 26px" in big
    assert 'QLabel[hint="true"] { font-size: 18px' in big and '"JetBrains Mono"' in big
    assert appearance.CENTRAL_DARK["bg"] in big and appearance.CENTRAL_LIGHT["bg"] not in big


def test_aplicar_muda_janela_inteira(app_state):
    appearance._base_point.clear()
    appearance._base_point.append(10.0)
    appearance.apply(appearance.Look("central", "dark", "atkinson", 150, 20), app_state)
    f = app_state.font()
    assert f.pointSizeF() == pytest.approx(15.0)
    assert f.letterSpacingType() == QFont.PercentageSpacing and f.letterSpacing() == pytest.approx(120)
    assert f.family() == appearance.family("atkinson")
    assert app_state.palette().color(QPalette.Window).name() == appearance.CENTRAL_DARK["bg"]
    assert appearance.current_template(app_state) == "central"
    appearance.apply(appearance.Look("classico", "light", "system", 100, 0), app_state)
    assert app_state.font().pointSizeF() == pytest.approx(10.0)          # a escala não se acumula
    assert app_state.font().letterSpacing() == pytest.approx(100)
    assert appearance.current_template(app_state) == "classico"
    assert "#rail " not in app_state.styleSheet()


def test_tema_claro_e_escuro_nos_dois_modelos(app_state):
    for tpl in appearance.TEMPLATES:
        light = appearance.palette(tpl, False, app_state).color(QPalette.Window).lightness()
        dark = appearance.palette(tpl, True, app_state).color(QPalette.Window).lightness()
        assert light > 200 and dark < 60
    assert appearance.is_dark("dark") and not appearance.is_dark("light")


def test_central_e_padrao_e_classico_e_opcao(win):
    w = win
    assert not w._rail_bar.isHidden() and w._toolbar.isHidden() and w.steps.isHidden()
    assert not w.central.top.isHidden() and not w.central.lot.isHidden() or not w.entries
    w.set_look(template="classico")
    assert w._rail_bar.isHidden() and not w._toolbar.isHidden() and not w.steps.isHidden()
    assert w.central.top.isHidden() and w.central.card.isHidden()
    assert w.settings.value("ui/template") == "classico"
    assert w.panel.template.currentData() == "classico"                 # painel acompanha
    assert w._look_actions[("template", "classico")].isChecked()
    w.set_look(template="central", theme="dark")
    assert not w._rail_bar.isHidden() and w._toolbar.isHidden()
    assert w._look_actions[("theme", "dark")].isChecked() and w.panel.theme.currentData() == "dark"
    w.set_mode("simple")
    assert w._rail_bar.isHidden() and w._toolbar.isHidden()              # o Simples continua simples
    w.set_mode("complete")
    assert not w._rail_bar.isHidden()


def test_letras_maiores_e_menores(win):
    w = win
    w.set_look(scale_step=10)
    assert appearance.Look.load(w.settings).scale == 110
    for _ in range(30):
        w.set_look(scale_step=10)
    assert appearance.Look.load(w.settings).scale == appearance.SCALE_MAX
    w.set_look(scale_step=-500)
    assert appearance.Look.load(w.settings).scale == appearance.SCALE_MIN


def test_central_acessivel_para_leitor_de_tela(win):
    """Todo botão do menu lateral tem nome para o leitor de tela, chega pelo Tab e funciona pelo teclado."""
    from PySide6.QtWidgets import QPushButton

    w = win
    rail = w.central.rail
    assert rail.accessibleName()
    buttons = rail.findChildren(QPushButton)
    assert len(buttons) >= 10
    for b in buttons:
        assert b.accessibleName() and b.accessibleName().upper() == b.text()   # lê “Converter”, não letra a letra
        assert b.focusPolicy() & Qt.TabFocus
    assert rail.buttons["convert"].accessibleName() == "Converter"         # nome normal, não em maiúsculas
    assert rail.buttons["anon"].accessibleDescription()
    # o botão espelha a ação da janela (ativo/inativo)
    w.act_save.setEnabled(False)
    assert not rail.buttons["save"].isEnabled()
    w.act_save.setEnabled(True)
    assert rail.buttons["save"].isEnabled()
    # Fila e Configurações mostram/escondem os painéis
    rail.buttons["queue"].setChecked(False)
    assert w._left.isHidden()
    rail.buttons["queue"].setChecked(True)
    assert not w._left.isHidden()
    rail.buttons["settings"].setChecked(True)
    assert not w._dock.isHidden()
    # faixas com resumo para quem não vê as colunas
    for part in (w.central.top, w.central.card):
        assert part.focusPolicy() & Qt.TabFocus


def test_faixas_cartao_e_rodape_do_lote(win, tmp_path):
    from pathlib import Path

    from markinho.gui import Entry

    w = win
    root = Path(__file__).resolve().parent.parent
    w.add_paths([str(root / "exemplos" / "relatorio.docx"), str(root / "exemplos" / "clientes.csv")])
    w.convert_queue(False)
    app = QtWidgets.QApplication.instance()
    import time

    end = time.time() + 30
    while any(e.busy or e.queued for e in w.entries.values()) and time.time() < end:
        app.processEvents()
        time.sleep(0.02)
    w.list.setCurrentRow(0)
    w.central.refresh()
    top, card, lot = w.central.top, w.central.card, w.central.lot
    assert top.labels["doc"].text() == "relatorio.docx"
    assert "Documento: relatorio.docx" in top.accessibleDescription()
    assert card.accessibleName() == "Resultado: Pronto para salvar"
    assert "Caracteres:" in card.accessibleDescription()
    assert card.labels["coverage"].text().endswith("%")
    shown = [b for b in lot.buttons if not b.isHidden()]
    assert len(shown) == 2 and shown[0].isChecked()
    assert all(": pronto" in b.accessibleName() for b in shown)           # o estado é dito, não só a cor
    assert lot.count.accessibleName() == "2 de 2 prontos"
    shown[1].click()
    assert w.list.currentRow() == 1
    # estados de cada arquivo
    st = lot.state
    assert st(Entry("a", queued=True))[0] == "queued"
    assert st(Entry("a", busy=True))[0] == "busy"
    assert st(Entry("a", error="x"))[0] == "error"
    # sem alerta pendente: o botão do alerta fica inativo e avisa na barra de status
    assert not w.central.rail.buttons["alert"].isEnabled()
    w.go_next_alert()
    assert "Nenhum arquivo" in w.statusBar().currentMessage()


def test_janela_aparencia(settings, app_state):
    from markinho.gui_central import AppearanceDialog

    seen = []
    d = AppearanceDialog(None, settings, seen.append)
    for widget in (d.theme, d.font, d.scale, d.spacing):
        assert widget.accessibleName()
    from PySide6.QtWidgets import QLabel

    buddies = {lb.buddy() for lb in d.findChildren(QLabel) if lb.buddy() is not None}
    assert {d.theme, d.font, d.scale, d.spacing} <= buddies                 # Alt+letra e leitor de tela
    d.scale.setValue(140)
    d.spacing.setValue(10)
    d.font.setCurrentIndex(d.font.findData("opendyslexic"))
    d.tpl_buttons["classico"].setChecked(True)
    assert seen[-1] == appearance.Look("classico", "system", "opendyslexic", 140, 10)
    assert appearance.Look.load(settings).scale == 140 and d.scale_label.text() == "140%"
    d.reset()
    assert seen[-1] == appearance.DEFAULT and appearance.Look.load(settings) == appearance.DEFAULT
    d.scale.setValue(170)
    d.reject()                                                             # Cancelar volta ao que era
    assert seen[-1] == appearance.DEFAULT and appearance.Look.load(settings) == appearance.DEFAULT


def _contraste(a: str, b: str) -> float:
    def lum(h):
        r, g, b_ = (int(h.lstrip("#")[i:i + 2], 16) / 255 for i in (0, 2, 4))
        f = lambda c: c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4  # noqa: E731
        return 0.2126 * f(r) + 0.7152 * f(g) + 0.0722 * f(b_)
    x, y = sorted((lum(a), lum(b)), reverse=True)
    return (x + 0.05) / (y + 0.05)


@pytest.mark.parametrize("template", ["central", "classico"])
@pytest.mark.parametrize("dark", [False, True])
def test_cores_com_contraste_suficiente(template, dark):
    """Texto pequeno ≥ 4,5:1 sobre todos os fundos; contorno da área de soltar ≥ 3:1 (revisão de 09/12/2026)."""
    c = appearance.colors(template, dark)
    for fg in ("text", "muted", "blue", "ok"):
        for bg in ("bg", "card", "sel", "panel", "hover"):
            assert _contraste(c[fg], c[bg]) >= 4.5, (fg, bg)
    assert _contraste(c["on_blue"], c["blue"]) >= 4.5
    assert _contraste(c["drop"], c["card"]) >= 3


def test_icone_do_botao_de_destaque_segue_o_tema(app_state):
    from markinho import icons

    app = QtWidgets.QApplication.instance()
    app.setPalette(appearance.palette("classico", True, app))
    assert icons.on_accent_color() == "#0b1520"           # azul claro no escuro: ícone quase preto
    app.setPalette(appearance.palette("central", False, app))
    assert icons.on_accent_color() == "#ffffff"


def test_faixa_de_avisos_so_fica_amarela_com_algo_a_revisar():
    from markinho.core import INFO
    from markinho.gui import review_tone

    assert review_tone([], [INFO + "Cobertura do texto: 100,0%"]) == "info"      # notícia boa: faixa neutra
    assert review_tone([], [INFO + "x", "OCR com baixa confiança"]) == "warn"
    assert review_tone([3], []) == "warn"
    sheet = stylesheet(False, template="central")
    assert '#reviewBar[tone="info"]' in sheet


def test_caixas_de_marcar_com_area_de_clique_de_22px():
    for template in ("central", "classico"):
        assert "QCheckBox, QRadioButton {{ min-height: 22px; }}".replace("{{", "{").replace("}}", "}") in \
            stylesheet(False, template=template)


def test_alto_contraste_nos_dois_modelos(app_state):
    """Tema alto contraste: preto, branco e amarelo nos dois modelos; contraste de 7:1 no texto (nível AAA)."""
    c = appearance.colors("classico", True, contrast=True)
    assert c == appearance.colors("central", False, contrast=True)
    for fg in ("text", "muted", "blue", "ok"):
        for bg in ("bg", "card", "sel", "panel", "hover"):
            assert _contraste(c[fg], c[bg]) >= 7, (fg, bg)
    assert _contraste(c["on_blue"], c["blue"]) >= 7 and _contraste(c["line"], c["bg"]) >= 7
    assert appearance.is_dark("contrast") and "contrast" in appearance.THEMES
    assert appearance.theme_label("contrast") == "Alto contraste"
    app = QtWidgets.QApplication.instance()
    for tpl in appearance.TEMPLATES:
        appearance.apply(appearance.Look(template=tpl, theme="contrast"), app)
        assert app.palette().color(app.palette().ColorRole.Window).name() == "#000000"
        assert "#ffff00" in app.styleSheet()


def test_classico_sem_botao_mudo_para_leitor_de_tela(win):
    """Modelo Clássico: todo botão visível só com ícone tem nome para o leitor de tela."""
    w, app = win, QtWidgets.QApplication.instance()
    w.show()
    w.panel.template.setCurrentIndex(w.panel.template.findData("classico"))
    app.processEvents()
    mudos = [b.toolTip() for b in w.findChildren(QtWidgets.QAbstractButton)
             if b.isVisibleTo(w) and not b.text().strip() and not b.accessibleName().strip()]
    assert not mudos
