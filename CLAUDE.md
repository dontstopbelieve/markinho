# CLAUDE.md — memória do projeto

Lido automaticamente pelo Claude Code no início de cada sessão. Mantenha curto e atual.

## O projeto

**Markinho — Conversor Markdown** (nome definido em 13/11/2026): conversor de documentos para
Markdown e de Markdown para outros formatos, com interface gráfica (PySide6) e linha de comando.
**Tudo roda no computador do usuário; nenhum documento vai para a internet.** Duas edições: PADRÃO e
COMPLETA. **Decidido em 16/11/2026:** gratuito e aberto sob **AGPL-3.0** (aplicada: LICENSE, cabeçalho SPDX nos .py),
“como está”, sem obrigação de atualizações; **não aceita código de terceiros** (o dono é o único autor,
para poder oferecer licença comercial no futuro).

- Dono: `dontstopbelieve` (GitHub, repositório `dontstopbelieve/markinho`). Explique os passos de forma
  simples, sem jargão.
- **Idioma**: conversa, interface, mensagens, comentários e commits em **português do Brasil**.
  Interface em pt-BR, **inglês** e **espanhol** (`i18n.tr("texto em português")`; traduções em `markinho/locale/en.json` e `es.json`).
- Antes de começar, leia **`PENDENCIAS.md`** (lista viva do que falta e do que foi decidido).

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
   `anydoc._anydoc`, sem caminho de rede); a descrição de imagens só usa Ollama local.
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

## Estrutura

```
markinho/
  core.py          convert(): motor → imagens → descrição → correção → perfil/metadados;
                   tentativa automática com outro motor no modo "auto"
  engines.py       motores: Nativo, AnyDoc, Pandoc, Docling, Marker, MarkItDown, PyMuPDF4LLM
  converters.py    conversores nativos (DOCX com sdt/caixas de texto, XLSX/XLS, PPTX, HTML, EPUB, ZIP…)
  pdf.py           PDF nativo: layout, colunas, código, imagens, OCR, cabeçalhos/rodapés
  hibrido.py       modo híbrido do PDF: o nativo pede ajuda só nas páginas que a conferência aponta (tabela, legenda sem
                   tabela; na COMPLETA também ordem das palavras ruim); ajudante Docling (COMPLETA) ou AnyDoc (PADRÃO);
                   “ACK” = página do ajudante só entra se trouxer as palavras do original pelo menos tão bem. Opção
                   pdf_hybrid; MARKINHO_HYBRID=0 desliga (os testes rodam assim; tests/test_hibrido.py liga)
  pdfmath.py       fórmulas em PDF digital pelas fontes de matemática (CMMI, CMSY…) → $LaTeX$ (sem IA; opção pdf_math);
                   enrich_docling completa o texto/fórmulas do Docling e unescape_math desfaz o \_ dele
  omml.py          equações do Word/PowerPoint (OMML) → LaTeX; postprocess.protect_math guarda $…$ do mdformat
  anydoc_engine.py AnyDoc: modelo do documento → Markdown (imagens, tabelas mescladas, notas)
  perf.py          quanto da máquina usar: grupo único de trabalhadores do OCR (páginas em paralelo, na ordem);
                   padrão = núcleos − 1; MARKINHO_WORKERS / set_workers(n); perfis “Uso do computador”
                   (perf/profile: economico/equilibrado/maximo/personalizado → apply_settings; CLI --nucleos)
  ocr.py           Tesseract (principal) / PP-OCR latino (RapidOCR, modelos locais em ppocr/; letra miúda limpa no
                   modo auto: prefer_ppocr) · idioma "auto" (OSD + palavras típicas) · nunca deixar o RapidOCR baixar nada
  assets.py        imagens (pasta <nome>_assets / base64 / nenhuma), tabelas HTML
  postprocess.py   frontmatter YAML, perfis (gfm, mdformat, obsidian, llm)
  textfix.py       correção de caracteres (mojibake, acentos, ligaduras…) com relatório
  chunker.py       pedaços para RAG (JSON/JSONL)
  batch.py         retomar lotes (terminal, botão direito, pasta monitorada, janela): registro em <dados>/lotes/
                   (nunca na pasta do usuário), apagado no fim do lote (Manifest.close; a pasta monitorada guarda o
                   dela); SHA-256 do conteúdo e do caminho (sem nomes de origem) + configuração; gravação atômica
  naming.py        padrões de nome de saída ({nome} {n} {titulo} {data}…)
  presets.py       modos Rápido / Equilibrado / Máxima qualidade
  exporter.py      Markdown → DOCX/PDF/HTML/… (Pandoc ou nativo)
  mcp_server.py    servidor MCP local (pastas autorizadas); "sempre anonimizar" (mcp.json anonymize: o assistente não desliga)
  mcp_clients.py   ligar/desligar o MCP com um clique: Claude Desktop, Cursor, VS Code, Windsurf, Gemini CLI, Codex
                   (TOML), LM Studio; mexe só na entrada "markinho", .bak e gravação atômica; comando do Claude Code
  docnav.py        economia de tokens no MCP: document_outline / read_section / search_document; converte uma vez
                   (Cache por caminho+data+tamanho+motor+anon); páginas pelas marcas <!-- Página N -->
  describe.py      texto alternativo via Ollama local
  models.py        modelos de IA offline (pasta do usuário / embutidos na COMPLETA)
  packs.py         pacotes extras (Idiomas do OCR; Fórmulas na COMPLETA): .zip nas Releases, conferido (SHA-256) e
                   instalado na pasta do usuário; junta com os embutidos/do sistema (atalhos); instalador do Windows oferece
  edition.py       edições PADRÃO / COMPLETA (marca gravada no build)
  credits.py       créditos e textos de licença (Ajuda > Sobre)
  gui.py           interface: fila, comparar com original, configurações, exportar, MCP…
  quick.py         botão direito “Converter para Markdown aqui” (sem a janela; configurações salvas)
  single.py        instância única: vários arquivos do botão direito → uma janela/um lote
  safety.py        proteções: ZIP-bomba, partes grandes, páginas de PDF gigantes
  paste.py         colar e converter (HTML/texto/imagem da área de transferência)
  aitools.py       Copiar para IA: tokens e divisão em partes
  agent_skill.py   skill “markinho” para Claude Code & cia. usarem o CLI (--instalar-skill/--mostrar-skill; botão no MCP);
                   bloco AGENTS.md/GEMINI.md entre marcas (--mostrar-instrucoes/--instalar-instrucoes; Codex e Gemini
                   globais). CLI econômico: --sumario / --secao ID [--parte N] / --buscar TEXTO (docnav)
  ai_manual.py     manual para a IA (--manual-ia; botão no MCP): comando exato, formatos de configuração, ferramentas
                   lidas do próprio servidor (list_tools), conferir com markinho_info, plano B pelo terminal; em inglês
  skillpack.py     Exportar como skill para IA (SKILL.md + chapters/; pasta, .zip ou ~/.claude/skills; --skill)
  tables.py        só as tabelas → Excel/CSV (formatos "xlsx"/"csv" do exportador; números, mesclagens, sem fórmulas)
  abnt.py          modelo de Word ABNT (exportação DOCX, nativo e Pandoc)
  splitter.py      dividir Markdown por títulos
  report.py        relatório do lote (CSV/HTML)
  diagnostics.py   relatório de erro: sistema, recursos (MCP sem caminhos, pacotes, decisões), configurações
                   (_SAFE_PREFIXES; nunca anon/words), resumo dos documentos abertos (set_documents; só números e
                   tipos: nunca texto, avisos por extenso nem trechos de alertas), erros com a configuração usada
  anonymize.py     anonimizar: CPF/CNPJ/PIS… (dígito verificador), e-mail, telefone, endereço, nascimento (só o ano),
                   nomes com pista, lista, metadados, EXIF; residual_risks (o que ainda identifica → aviso);
                   write_mapping (<nome>.correspondencia.csv, opcional). OutputOptions.anon; aplicado em finalize_result
  injection.py     alerta de prompt injection (sem IA): texto escondido no original que chegou ao resultado (PDF branco
                   fora de formas coloridas/minúsculo/fora da página/atrás de imagem opaca longe da borda; Word vanish/branco/minúsculo;
                   PPTX forma oculta/fora do slide/minúsculo/transparente; XLSX branco/;;;/aba muito oculta; ODF estilos;
                   HTML display:none…; curto só conta se falar com a IA; WEAK_HOWS = slide/aba/linha/coluna ocultos só
                   se falar com a IA), frases pt/en/es, caracteres invisíveis; aviso ⚠, injection_alert no --json e no
                   MCP; strip_hidden/--tirar-escondido. PDF: _PageRender (PDFium) desenha e confere se cada palavra
                   aparece (≤ 8 s por documento; desalinhado/girado → regras). Disfarces: unmask (embaralhadas,
                   outros alfabetos, números), letras separadas, base64; links com espaço para dados (_EXFIL, kind
                   "link"). Medido: 0 alarmes falsos em 143 documentos reais; base deepset 82/160 sem falsos.
                   **Com alerta, só segue se o usuário autorizar** (decidido em 05/12/2026): needs_decision → nada
                   gravado/copiado/entregue; decide(KEEP/STRIP), ignore_alert por alerta (finding_key,
                   alert_groups, remaining), review; decisão lembrada só pela janela em alertas.json
                   (selo HMAC com mcp.key, por SHA-256); faixa vermelha InjectionPanel (gui_tools); lote segue com os
                   outros e o fim mostra prontos × esperando; CLI --com-alerta (sem terminal: para, código 3); MCP e
                   docnav devolvem status needs_decision. Ler o alerta: locate() acha o trecho
                   (MainWindow.show_alert marca em amarelo), “ver tudo”, página de cada alerta. Testes em tests/test_alerta_decisao.py
  outline.py       títulos do Markdown (painel Sumário)
  coverage.py      nota de cobertura: palavras do original (pdfplumber/XML) × resultado; tira da conta o que sai de
                   propósito se a limpeza estiver ligada (nº de página, repetidos, carimbos, texto girado); alerta < 97%
  compare.py       comparar duas versões (parágrafos e palavras; relatório HTML)
  updates.py       lembrete de atualização sem internet (a cada 60 dias; data do build em resources/build-date.txt)
  feedback.py      Críticas e sugestões: links do GitHub (formulário + versão) e e-mail markinhoconverter@gmail.com
  support.py       Apoie o Markinho: Pix e agradecimento único aos 100/1.000 documentos
  privacy.py       texto de privacidade (Ajuda > Privacidade); PRIVACIDADE.md é cópia (teste confere)
  watch.py         pasta monitorada (QFileSystemWatcher + varredura)
  icons.py         ícones Lucide (ISC/MIT; resources/icons/ + LICENSE) na cor do tema: icon(nome), pixmap(); sem emojis na janela
  appearance.py    aparência: modelo (ui/template central|classico), tema, fonte (resources/fonts, OFL), tamanho
                   (ui/font_scale 80–200) e espaço entre letras (ui/letter_spacing); apply() = paleta + fonte + estilo
  gui_central.py   modelo Central (padrão): NavRail (barra à esquerda), TopStrip, ResultCard, LotStrip (CentralParts) e
                   AppearanceDialog; nomes acessíveis em tudo (tests/test_aparencia.py)
  gui_simple.py    modos Simples/Completo (cabeçalho com a troca, SimpleView) e a folha de estilo comum (claro/escuro)
  gui_tools.py     janelas: Para IA, Dividir, Pasta monitorada, Relatório de erro, Assistente inicial, Guia (F1;
                   texto em resources/guia/guia_{pt,en,es}.md — mesmos assuntos nos três, o teste confere)
  guide_search.py  busca no guia sem IA (“como escondo o CPF?” → Anonimizar): raízes, sinônimos, peso por raridade
  winshell.py      liga/desliga o menu do botão direito do Windows pelo programa (HKCU; igual ao instalador)
  pagesync.py      “Ver original ao lado”: posição no texto ↔ página do PDF
  i18n.py          idiomas: tr(), num() (1.000 / 1,000); locale/en.json e es.json; idioma: MARKINHO_LANG > ui/lang > sistema
  sanitize.py      limpeza antes de exportar: sem downloads, sem scripts, imagens só das pastas do MCP
  __main__.py      `markinho` sem argumentos abre a interface; com arquivos roda no terminal
  cli_json.py      --json do terminal: um resumo JSON no stdout (schema, ok, summary, files[]); saída 0/1/2/3 (3 = esperando decisão do alerta)
packaging/         build.py (todos os instaladores), markinho.spec (PyInstaller por edição),
                   windows/ (Inno Setup em pt/en/es, WiX; termos de uso gerados por make_terms.py), icons/ (ícone: markinho.svg é o original; LEIA-ME.md explica)
packaging/vitrine/ telas reais, GIFs, prévia social e site.py (gera o site do GitHub Pages em docs/); divulgacao.md
tests/             pytest; fixtures/ com .doc/.xls/.ppt/.odt/.rtf de teste
SEGURANCA.md       registro das verificações de segurança: acrescente uma entrada a cada nova verificação
```

## Comandos

```bash
pip install -r requirements-padrao.txt -r requirements-dev.txt   # padrao | completa
QT_QPA_PLATFORM=offscreen python -m pytest -q                    # ~270 testes, ~35 s
QT_QPA_PLATFORM=offscreen python -m pytest -q --cov               # cobertura (mínimo em pyproject: fail_under)
python run.py                                                    # interface
python -m markinho arquivo.pdf -o saida.md                        # terminal
vulture markinho --min-confidence 61 && python -m pyflakes markinho tests   # código/importações sem uso
python packaging/build.py --edition padrao app zip deb           # instaladores (alvos: --help)
```

- Testes de interface rodam sem tela com `QT_QPA_PLATFORM=offscreen`.
- Código sem uso: `vulture`/`pyflakes` dão alarmes falsos conhecidos (atributos do python-docx/openpyxl, ferramentas
  do MCP por decorador, métodos do Qt/HTMLParser, `import x  # noqa: F401` que só confere se o pacote existe).
  Antes de apagar, procure o nome em markinho/, tests/ e packaging/ (limpeza de 07/12/2026).
- Função nova = teste novo (a cobertura mínima trava o CI). Regras de negócio (textfix, chunker, exporter,
  anonymize, mcp_server) devem ficar ≥ 90%; `quick.py` é testado também em subprocesso (não entra na conta).
- Tesseract do sistema: `apt-get install tesseract-ocr tesseract-ocr-por`.
- Modelos do Docling: `python -m markinho --download-models docling` (precisa de acesso ao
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
- Medir qualidade: opendataloader-bench (200 PDFs; avaliador deles num ambiente separado) **e** olmOCR-bench; só
  juntar o que não piora nenhum dos dois. Não ajustar olhando um teste só (a nota fica “viciada”). Testes, PDFs e
  resultados ficam fora do repositório.
- PDF sai **completo por padrão** (decidido em 05/12/2026): `pdf_strip_headers`/`pdf_strip_stamps` desligados; limpeza
  só se o usuário pedir (`--limpar`). No olmOCR-bench, meça com `--limpar` (a categoria de cabeçalhos cobra a retirada).
- Console do Windows é cp1252: não imprima “→”/acentos sem `reconfigure` (já feito em build.py e __main__).
