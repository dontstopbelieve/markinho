# Armadilhas conhecidas

Movido do CLAUDE.md em 20/12/2026 (para o CLAUDE.md ser lido mais barato). Leia a parte do assunto que for mexer (`grep -n`); as 5 mais comuns estão resumidas no CLAUDE.md.

- Python 3.13 + ElementTree: use `iterfind(".//{*}tag")`, não `iter("{*}tag")` (curinga não funciona).
- python-docx usa caminhos como `docx/parts/../templates`: o PyInstaller precisa das pastas
  intermediárias (marcadores em `packaging/pyinstaller/keep.txt`).
- Docling 2.x é “guarda-chuva” (`docling-slim[...]`): o spec segue os extras das dependências.
- O exportador cria `QApplication` (não só `QGuiApplication`), senão a interface quebra depois.
- QtPdf **precisa** ficar nos instaladores (visualizador “Comparar com o original”).
- Links Markdown não aceitam espaço: pastas de imagens usam `safe_stem()`.
- Repositório público: dá para ver o GitHub Actions daqui sem login, pela API
  (`curl -s https://api.github.com/repos/dontstopbelieve/markinho/actions/runs?per_page=5` e `/runs/<id>/jobs`).
  Os registros completos (logs) exigem login: peça ao dono o print da etapa vermelha.
- Sinais de QThread ligados a função comum rodam na thread de quem emite: use um QObject receptor
  (ver `quick.py`), senão a interface é mexida fora da thread principal e entra em loop.
- Segurança (auditoria de 14/11/2026): não use regex com `.*?` seguido de `\s*`/fechamento em texto
  vindo de documentos (trava com texto preparado; ver `chunker._HeadingRe`, `postprocess.strip_comments`);
  leia partes de ZIP com `safety.read_zip_member`; toda exportação passa por `sanitize.sanitize_markdown`.
  Testes em `tests/test_safety.py` e `tests/test_sanitize.py`.
- Avisos de conversão: `core.warn(msg, pages, info=False)`; páginas a revisar vão para
  `ConversionResult.review_pages`; `info=True` não mostra ⚠. Progresso/parada: `report_progress`,
  `check_cancel` (o PDF nativo chama a cada página).
- Testes com Qt: um único QApplication (`tests/conftest.py`); nunca crie/destrua QCoreApplication em
  testes. A janela abre no modo Simples; o conftest força o Completo (`MainWindow.DEFAULT_MODE`) e apaga
  `ui/mode` antes de cada teste — testes do Simples ficam em `tests/test_modos.py`. Tarefas em segundo plano recebem `quick.SettingsSnapshot`, não QSettings.
- Idiomas: texto novo na tela = `tr("...")` com texto literal (f-string vira `tr("{0}").format(x)`) **e** a
  tradução em `locale/en.json` e `locale/es.json` (o teste `test_i18n` acusa). Nunca passe códigos internos por `tr()` nem decida
  nada comparando texto traduzido. Testes rodam em português (`MARKINHO_LANG=pt` no conftest).
- Abrir a janela **não executa programas** (Pandoc incluído é achado pelo arquivo: `engines.bundled_pandoc`;
  versão só quando mostrada: `pandoc_version_if_known`). O teste `test_desempenho` confere.
- `OMP_THREAD_LIMIT=1` só no ambiente do Tesseract (`ocr.TESSERACT_ENV`, via `ocr._pytesseract()`): no programa
  todo ele chega ao PyTorch e o modelo de fórmulas do Docling devolve tudo vazio, sem erro. Em medições, não exporte.
- Temporizador da janela: `QTimer.singleShot(ms, self, func)` (preso ao objeto), senão dispara depois de fechada.
- PP-OCR: um por vez (`ocr._RAPID_LOCK`), ele já usa todos os núcleos; dividir núcleos entre vários ficou mais lento.
- OCR automático: o Tesseract lê só `ocr.SAMPLE_BAND` (35–65% da altura) para decidir; página limpa com letra miúda
  vai direto ao PP-OCR. Mudou a decisão? Confira no olmOCR-bench (letra miúda + escaneados) antes de juntar.
- Fórmulas em PDF: use a linha de base das letras (`w["base"]`, de `return_chars`), não a caixa: a do CMSY vem
  deslocada e ≥/∀ caíam em outra linha. Índices pequenos se juntam à linha certa em `pdf._math_rows`.
- PDF sai **completo por padrão** (decidido em 05/12/2026): `pdf_strip_headers`/`pdf_strip_stamps` desligados; limpeza
  só se o usuário pedir (`--limpar`). No olmOCR-bench, meça com `--limpar` (a categoria de cabeçalhos cobra a retirada).
- Console do Windows é cp1252: não imprima “→”/acentos sem `reconfigure` (já feito em build.py e __main__).
