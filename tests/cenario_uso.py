# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 dontstopbelieve — Markinho
"""Uso real do Markinho, para rodar sob o monitor de rede (tests/monitor_rede.py):

    python tests/monitor_rede.py -- python tests/cenario_uso.py [--completa]

Abre a janela e espera, converte todos os exemplos (motor automático), faz OCR numa página escaneada, lê uma
tabela com o modelo, exporta para DOCX/PDF/HTML pelo Pandoc, sobe o servidor MCP e pede a lista de ferramentas
e, com --completa, converte um PDF pelo Docling. Nenhum passo pode tentar acessar a rede.
"""
from __future__ import annotations

import os
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tests"))
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")


def passo(nome: str) -> None:
    print(f"-- {nome}", flush=True)


def janela(segundos: float) -> None:
    from PySide6.QtCore import QTimer
    from PySide6.QtWidgets import QApplication

    from markinho.gui import MainWindow

    app = QApplication.instance() or QApplication([])
    win = MainWindow()
    win.show()
    QTimer.singleShot(int(segundos * 1000), app.quit)
    app.exec()
    win.close()


def main() -> int:
    completa = "--completa" in sys.argv
    from markinho.core import convert

    tmp = Path(tempfile.mkdtemp(prefix="markinho-rede-"))
    passo("janela aberta por 40 s")
    janela(40)

    passo("converter todos os exemplos")
    for f in sorted((ROOT / "exemplos").iterdir()) + sorted((ROOT / "tests" / "fixtures").iterdir()):
        if f.is_file():
            shutil.copy(f, tmp / f.name)
            convert(tmp / f.name, "auto")

    passo("OCR em página escaneada (Tesseract e PP-OCR)")
    from make_pdf import make_pdf, make_scanned_pdf

    scan = make_scanned_pdf(tmp / "escaneado.pdf")
    for be in ("tesseract", "rapidocr"):
        try:
            convert(scan, "native", {"ocr_backend": be})
        except Exception as exc:  # noqa: BLE001  - OCR não instalado aqui: segue (o que importa é a rede)
            print(f"   ({be}: {exc.__class__.__name__})")

    passo("tabela com o modelo de estrutura")
    convert(make_pdf(tmp / "tabela.pdf"), "native", {"pdf_table_model": True})

    passo("exportar pelo Pandoc")
    md = tmp / "texto.md"
    md.write_text("# Título\n\nTexto com **negrito** e uma tabela:\n\n| a | b |\n|---|---|\n| 1 | 2 |\n",
                  encoding="utf-8")
    from markinho.exporter import export

    for fmt in ("docx", "html", "pdf"):
        try:
            export(md.read_text(encoding="utf-8"), tmp / f"texto.{fmt}", fmt)
        except Exception as exc:  # noqa: BLE001  - sem LaTeX/navegador para PDF: só registra
            print(f"   ({fmt}: {exc.__class__.__name__})")

    passo("servidor MCP: iniciar e listar ferramentas")
    proc = subprocess.Popen([sys.executable, "-m", "markinho", "--mcp"], cwd=ROOT, stdin=subprocess.PIPE,
                            stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True)
    msgs = ['{"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":"2025-06-18",'
            '"capabilities":{},"clientInfo":{"name":"teste","version":"1"}}}',
            '{"jsonrpc":"2.0","method":"notifications/initialized"}',
            '{"jsonrpc":"2.0","id":2,"method":"tools/list"}']
    for m in msgs:
        proc.stdin.write(m + "\n")
        proc.stdin.flush()
        time.sleep(1.5)
    proc.terminate()
    proc.wait(timeout=20)

    if completa:
        passo("Docling (COMPLETA)")
        convert(make_pdf(tmp / "docling.pdf"), "docling")
        passo("Docling sem os modelos no computador: recusa, não baixa")
        import markinho.models

        markinho.models.docling_artifacts = lambda: None
        try:
            from markinho.engines import ENGINES

            ENGINES["docling"]._cache.clear()
            convert(make_pdf(tmp / "docling2.pdf"), "docling")
        except Exception as exc:  # noqa: BLE001
            print(f"   (recusou: {exc.__class__.__name__})")

    passo("fim")
    shutil.rmtree(tmp, ignore_errors=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
