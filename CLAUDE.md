# CLAUDE.md — memória do projeto

Lido automaticamente pelo Claude Code no início de cada sessão. Mantenha curto e atual.

## O projeto

**Markinho — Conversor Markdown** (nome definido em 13/11/2026): conversor de documentos para
Markdown e de Markdown para outros formatos, com interface gráfica (PySide6) e linha de comando.
**Tudo roda no computador do usuário; nenhum documento vai para a internet.** Um instalador só (desde
12/12/2026; antes, PADRÃO e COMPLETA): o código do Docling vai junto e os modelos dele vêm no pacote extra “IA de layout”. **Decidido em 16/11/2026:** gratuito e aberto sob **AGPL-3.0** (aplicada: LICENSE, cabeçalho SPDX nos .py),
“como está”, sem obrigação de atualizações; **não aceita código de terceiros** (o dono é o único autor,
para poder oferecer licença comercial no futuro).

- Dono: `dontstopbelieve` (GitHub, repositório `dontstopbelieve/markinho`). Explique os passos de forma
  simples, sem jargão.
- **Idioma**: conversa, interface, mensagens, comentários e commits em **português do Brasil**.
  Interface em pt-BR, **inglês** e **espanhol** (`i18n.tr("texto em português")`; traduções em `markinho/locale/en.json` e `es.json`).
- Referências fixas em **`projeto/`** (design system, contrato da API, mapa das chaves, mapa de erros, plano de testes,
  registro de decisões, plano de volta), conferidas por `tests/test_projeto.py`: mudou o código, atualize o documento.
- Antes de começar, leia **`PENDENCIAS.md`** (lista curta do que falta). O que já foi feito/decidido está em
  `HISTORICO.md` e as ideias para depois em `IDEIAS.md`: consulte só quando precisar.

## Regras que não podem ser quebradas

1. **Só componentes com licença permissiva** (MIT, BSD, Apache, PSF, LGPL com ligação dinâmica,
   CDLA-Permissive; para fontes, SIL OFL 1.1 sem alteração — decidido em 06/12/2026): mantém possível uma licença comercial futura. Nada AGPL/GPL embutido no programa, nem modelos com restrição
   comercial. **Marker** e **PyMuPDF/PyMuPDF4LLM** nunca entram nos instaladores (o código só os
   usa se o usuário instalar por conta própria). Pandoc (GPL) vai como programa separado.
   Ao incluir algo novo, confira a licença de toda a árvore de dependências e atualize
   `THIRD_PARTY_LICENSES.md` **e** `markinho/credits.py` (janela Sobre > Créditos). Ideias de outros
   projetos entram em `INSPIRED_BY`; nunca copie código de terceiros.
2. **Nada sai do computador** (regra interna; nos textos públicos diga “não precisa acessar nada fora do computador” /
   “funciona sem internet”, nunca prometa “nada sai” — decidido em 05/12/2026 por cautela jurídica): o “OCR hospedado” do AnyDoc nunca é usado (chamamos direto
   `anydoc._anydoc`, sem caminho de rede); a descrição de imagens só usa Ollama local. **Inegociável (09/12/2026): nada que
   se comunique para fora, nem telemetria** — o que fizer isso é reescrito por nós ou removido. Fora: ONNX Runtime
   (telemetria; modelos rodam no OpenCV: `ppocr.py`, `tablemodel._decode`), RapidOCR, EasyOCR, MarkItDown/Magika.
   `markinho/__init__.py` força `ORT_DISABLE_TELEMETRY`/`HF_HUB_OFFLINE`…; Docling sem modelos recusa (não baixa).
   Conferir com `tests/monitor_rede.py -- comando` (strace: pega código nativo); a montagem para se
   `packaging/sem_telemetria.py` achar endereço de telemetria ou binário capaz de acessar a rede sem motivo em
   `packaging/rede_permitida.txt`. Dependência nova = rodar os dois.
   **Atualizações (09/12/2026)**: nada entra sozinho — mapa → busca → portão → aprovação do dono → trava
   (`packaging/atualizar/`: mapa.json, verificar.py, portao.py, travar.py, restricoes.txt; LEIA-ME.md). O GitHub instala
   sempre com `-c packaging/atualizar/restricoes.txt`. Ajuste/treino nosso passa pelo mesmo portão (`--treino`: nada
   dos benchmarks nos dados de treino).
3. **Nada entra no Markinho, só sai** (decidido em 05/12/2026): a IA usa, nunca muda. mcp.json selado pela janela
   (HMAC com `mcp.key`; mexido por fora = nenhuma pasta); `MARKINHO_MCP_*` só restringem; pastas do próprio
   Markinho bloqueadas (`protected_dirs`); terminal só instala pacote oficial (`packs.is_official`). **Nenhuma ordem de fora**: o MCP nunca
   substitui arquivo (sem `overwrite`; `free_name`), ignora variáveis de fora (`ignore_outside_env`); o canal da
   instância única exige senha (`single.accept_paths`, resposta "ok"); documento é só texto. Testes em
   `tests/test_nada_entra.py`. **Servidor MCP**: só acessa as pastas autorizadas; gravar exige permissão; nunca sobrescreve
   sem pedido. Qualquer mudança aí precisa manter os testes de acesso negado.
4. **Sem custos**: o dono não paga assinatura digital, serviços ou planos. O repositório é **público**
   desde 26/11/2026 (Actions e armazenamento gratuitos, inclusive macOS).
5. Arquivo `.py` novo começa com `# SPDX-License-Identifier: AGPL-3.0-only` e a linha de copyright.
6. Commit e push **ao fim de cada etapa**, com mensagem em português e as linhas de atribuição. Autor e committer
   são sempre o dono (`dontstopbelieve`, já configurado no repositório): **não trocar para “Claude”** (decidido em
   01/12/2026; ele é o único autor). O aviso de commit “não verificado” do GitHub pode ser ignorado.

## Estrutura (detalhes por arquivo em `ESTRUTURA.md`)

Antes de mexer num arquivo, leia a linha dele em `ESTRUTURA.md` (`grep -n "nome.py" ESTRUTURA.md`), não o arquivo todo.

```
markinho/  conversão: core (convert) · engines (motores) · converters (DOCX/XLSX/PPTX/HTML/EPUB…) · pdf · pdfmath ·
             figtext · tablemodel · ppocr · manuscrito · omml · anydoc_engine · ocr · perf · assets · postprocess · textfix
           saída e IA: exporter · tables · abnt · chunker · splitter · aitools · skillpack · agent_skill · ai_manual ·
             mcp_server · mcp_clients · docnav · describe · models · cli_json · errors · callouts
           proteção: safety · sanitize · anonymize · nomes · injection · selo · decisoes · coverage · diagnostics
           interface: gui (gigante: ~5 mil linhas) · gui_tools · gui_central · gui_simple · appearance · icons · i18n ·
             quick · single · paste · watch · winshell · pagesync · outline · compare · guide_search
           outros: batch · naming · presets · packs · edition · credits · report · updates · feedback · support · privacy
packaging/ build.py, markinho.spec, windows/, icons/, vitrine/ (site do GitHub Pages em docs/)
tests/     pytest (fixtures/)        SEGURANCA.md  registro das verificações de segurança (acrescente a cada nova)
```

- **Alerta de prompt injection**: com alerta, nada é gravado/copiado/entregue sem o usuário autorizar
  (`injection.needs_decision`; decidido em 05/12/2026). Testes em `tests/test_alerta_decisao.py`.

## Como trabalhar (menos retrabalho, menos tokens)

- Pense antes de mexer: se o pedido tiver duas leituras possíveis, pergunte em vez de adivinhar.
- O mais simples que resolve: sem abstrações, opções ou “para o futuro” que ninguém pediu.
- Mudança cirúrgica: toque só no necessário; não reformate, não renomeie nem “melhore” código vizinho.
- Bug difícil: antes de teorizar, tenha um comando curto (teste ou PDF pequeno) que reproduza o erro e dê o resultado errado; só então procure a causa.
- Leia só o trecho necessário: procure o nome (`grep -n`) e abra as linhas em volta; `gui.py` e
  `gui_tools.py` são grandes demais para ler inteiros. `HISTORICO.md` e `IDEIAS.md`: só quando o assunto aparecer.
- **Mapa do código (Graphify, opcional)**: quando for procurar onde algo é usado, instale se faltar
  (`pip install -q graphifyy`, licença Apache-2.0, só ferramenta de desenvolvimento), rode `graphify update .` (≈7 s, local, sem IA; gera `graphify-out/`, fora do Git) e pergunte ao mapa antes de abrir
  arquivos: `graphify explain "nome_da_funcao"` (quem chama/usa) ou `graphify query "pergunta"`. Não use o
  `/graphify` completo nem `graphify label`: eles mandam documentos ao modelo e gastam tokens.
- Testes: rode primeiro só os do arquivo mexido (`pytest -q tests/test_x.py`); a suíte inteira, uma vez no fim.
  Use `-q` e, se falhar, `--tb=short`, para a saída não encher a conversa.
- Respostas ao dono curtas e diretas: o resultado primeiro, sem repetir o que já foi dito.

## Comandos

```bash
pip install -r requirements-padrao.txt -r requirements-dev.txt   # padrao | completa
QT_QPA_PLATFORM=offscreen python -m pytest -q                    # ~270 testes, ~35 s
QT_QPA_PLATFORM=offscreen python -m pytest -q --cov               # cobertura (mínimo em pyproject: fail_under)
python run.py                                                    # interface
python -m markinho arquivo.pdf -o saida.md                        # terminal
vulture markinho --min-confidence 61 && python -m pyflakes markinho tests   # código/importações sem uso
python packaging/build.py app zip deb                            # instaladores (alvos: --help)
```

- Testes de interface rodam sem tela com `QT_QPA_PLATFORM=offscreen`.
- Código sem uso: `vulture`/`pyflakes` dão alarmes falsos conhecidos (atributos do python-docx/openpyxl, ferramentas
  do MCP por decorador, métodos do Qt/HTMLParser, `import x  # noqa: F401` que só confere se o pacote existe).
  Antes de apagar, procure o nome em markinho/, tests/ e packaging/ (limpeza de 07/12/2026).
- Função nova = teste novo (a cobertura mínima trava o CI). Regras de negócio (textfix, chunker, exporter,
  anonymize, mcp_server) devem ficar ≥ 90%; `quick.py` é testado também em subprocesso (não entra na conta).
- Tesseract do sistema: `apt-get install tesseract-ocr tesseract-ocr-por`.
- Modelos do Docling: `python packaging/build.py models` (só a montagem baixa: o programa não tem código de download; precisa de acesso ao
  Hugging Face; no ambiente de nuvem do projeto os hosts já estão liberados, exceto modelscope.cn).
- Acervo de documentos reais para teste: `git clone --depth 1 --filter=blob:none --sparse
  https://github.com/docling-project/docling` + `git sparse-checkout set tests/data`
  (só para testar localmente; **não** copiar esses arquivos para o repositório).

## Armadilhas conhecidas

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
