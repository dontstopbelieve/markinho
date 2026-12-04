# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 dontstopbelieve — Markinho
import os, sys
LANG = sys.argv[1] if len(sys.argv) > 1 else "en"
ANON = len(sys.argv) > 2 and sys.argv[2] == "anon"
os.environ["MARKINHO_LANG"] = LANG; os.environ["MARKINHO_QUIET"] = "1"
sys.path.insert(0, str(__import__("pathlib").Path(__file__).resolve().parents[2]))
from PySide6.QtWidgets import QApplication
from PySide6.QtCore import QTimer, QSettings
s = QSettings("Markinho", "Markinho"); s.clear(); s.setValue("welcome/done", True); s.setValue("ui/mode", "simple")
if ANON:
    s.setValue("anon/enabled", True); s.setValue("anon/words", "Ana Beatriz Souza\nCarlos Mendes")
from markinho.gui import MainWindow, apply_theme
app = QApplication([]); app.setStyle("Fusion"); apply_theme("light")
V = str(__import__('pathlib').Path(__file__).resolve().parent / 'saida') + '/'
OUT = V + f"telas_{LANG}/"; os.makedirs(OUT, exist_ok=True)
w = MainWindow(); w.resize(1280, 800); w.show()
def snap(name):
    app.processEvents(); w.grab().save(OUT + name); print("ok", name, flush=True)
def step1():
    if not ANON: snap("1_simples_vazio.png")
    w.add_paths([V + {"pt": "contrato_servicos.pdf", "es": "contrato_servicios.pdf"}.get(LANG, "service_agreement.pdf")])
    if hasattr(w, "convert_queue"): w.convert_queue(False)
    if not ANON: QTimer.singleShot(120, lambda: snap("2_convertendo.png"))
    QTimer.singleShot(400, wait)
def wait():
    if any(e.busy for e in w.entries.values()):
        QTimer.singleShot(300, wait); return
    if ANON:
        snap("7_anonimizado.png"); app.quit(); return
    snap("3_simples_pronto.png")
    w.set_mode("complete"); app.processEvents()
    w.list.setCurrentRow(0); app.processEvents()
    w.tabs.setCurrentIndex(1); snap("5_completo_visual.png")
    w.compare_btn.setChecked(True); app.processEvents()
    QTimer.singleShot(2500, after_cmp)
def after_cmp():
    snap("6_lado_a_lado.png"); app.quit()
QTimer.singleShot(800, step1)
app.exec()
