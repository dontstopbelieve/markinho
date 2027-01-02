# Estrutura do Markinho — arquivo por arquivo

Consulte só a linha do arquivo que vai mexer (`grep -n "nome.py" ESTRUTURA.md`). Ao criar ou mudar
responsabilidade de um arquivo, atualize a linha dele aqui.

```
markinho/
  core.py          convert(): motor → imagens → descrição → correção → perfil/metadados;
                   tentativa automática com outro motor no modo "auto"
  engines.py       motores: Nativo, AnyDoc, Pandoc, Docling, Marker, MarkItDown (não incluído), PyMuPDF4LLM;
                   Tesseract do Docling com 1 linha de execução e tempo máximo (tame_docling_tesseract)
  converters.py    conversores nativos (DOCX com sdt/caixas de texto, XLSX/XLS, PPTX, HTML, EPUB, e-mail .eml, ZIP…)
  substituir.py    `--substituir "padrão=>novo"`: localizar e substituir (regex) no Markdown pronto
  codificacao.py   descobre a codificação de texto (UTF-8/16/32, Windows, japonês, chinês…); `_read_text` mostra um aviso
  pdf.py           PDF nativo: layout, colunas, código, imagens, OCR, cabeçalhos/rodapés; riscado (mark_struck)
  pdfrecover.py     PDF cortado no meio: acha os objetos inteiros, remonta o índice só com as páginas completas (core._convert_truncated_pdf)
  riscado.py       texto riscado: achar (com a página) e aplicar a escolha (manter/tirar/fim/etiqueta/ignorar)
  tarja.py         texto debaixo de tarja preta (PDF): achar (confere na página desenhada) e tirar (padrão)
  comentarios.py   comentários do original (Word/PDF/Excel/PowerPoint/ODF): ler e incluir conforme a escolha
  revisoes.py      alterações controladas e versões: RTF sem o excluído; avisos (.doc, .docx, .odt, PDF salvo por cima)
  marcas.py        marca d'água (aviso ou linha no topo) e anexos dentro do PDF (aviso ou converter no fim)
  decisoes.py      documento pendente: TABLE (fonte única dos amarelos), blocked/gate (portão de todos os caminhos);
                   o popup da janela decide e libera
  pdfmath.py       fórmulas em PDF digital pelas fontes de matemática (CMMI, CMSY…) → $LaTeX$ (sem IA; opção pdf_math);
                   fix_cids: “(cid:N)” das fontes de símbolos do TeX (CMEX/txex/MSAM/xy-pic) → símbolo ou nada;
                   enrich_docling completa o texto/fórmulas do Docling e unescape_math desfaz o \_ dele
  omml.py          equações do Word/PowerPoint (OMML) → LaTeX; postprocess.protect_math guarda $…$ do mdformat
  anydoc_engine.py AnyDoc: modelo do documento → Markdown (imagens, tabelas mescladas, notas); RTF: rtf_heading_levels
                   dá o nível aos títulos que só têm o nome do estilo (LibreOffice)
  perf.py          quanto da máquina usar: grupo único de trabalhadores do OCR (páginas em paralelo, na ordem);
                   padrão = núcleos − 1; MARKINHO_WORKERS / set_workers(n); perfis “Uso do computador”
                   (perf/profile: economico/equilibrado/maximo/personalizado → apply_settings; CLI --nucleos)
  ocr.py           Tesseract (principal) / PP-OCR latino (ppocr.py; modelos oficiais em ppocr/, versões fixas com SHA-256;
                   letra miúda limpa no modo auto: prefer_ppocr) · idioma "auto" (OSD + palavras típicas)
  preparo.py       Preparo adaptativo da imagem no OCR: perfil da página (nitidez, contraste, fundo), variantes (clahe, nitidez, binária, fundo uniformizado) e escolha pela evidência do próprio OCR (opção `ocr_adaptativo`; ligada em “Máxima qualidade”).
  ppocr.py         PP-OCR no OpenCV, código nosso (sem ONNX Runtime nem RapidOCR): detector DB → recorte → leitor CTC;
                   parâmetros do detector lidos do .yml publicado com ele
  assets.py        imagens (pasta <nome>_assets / base64 / nenhuma), tabelas HTML; clean_image ao guardar: foto sem
                   GPS/câmera/data (sempre), SVG sem código (clean_svg; ilegível/DOCTYPE = fica de fora)
  postprocess.py   frontmatter YAML, perfis (gfm, mdformat, obsidian, llm); normalize_heading_levels (títulos sem salto de nível)
  textfix.py       correção de caracteres (mojibake, acentos, ligaduras…) com relatório
  chunker.py       pedaços para RAG (JSON/JSONL)
  batch.py         retomar lotes (terminal, botão direito, pasta monitorada, janela): registro em <dados>/lotes/
                   (nunca na pasta do usuário), apagado no fim do lote (Manifest.close; a pasta monitorada guarda o
                   dela); SHA-256 do conteúdo e do caminho (sem nomes de origem) + configuração; gravação atômica
  naming.py        padrões de nome de saída ({nome} {n} {titulo} {data}…)
  pdftools.py      Ferramentas de PDF (ideia do Rato de Biblioteca): make_searchable (OCR por página escaneada; as com texto
                   são copiadas; texto do Tesseract por cima da imagem original, em paralelo), compress (leve/medio/forte,
                   teto em MB, DPI, cinza; só troca imagem se ganhar ≥10%; sem ganho = sem cópia; 1 MB = 1.000.000 B),
                   _verify (confere páginas/tamanhos/texto antes de entregar), signature_count (recusa PDF assinado),
                   senha só na memória, abnt_name_info/rename_by_abnt (NBR 6023; NFC, nomes reservados, 255 bytes,
                   [ca. ano]) + histórico/undo_rename e perfis de compactação (JSON na pasta de dados do usuário);
                   saída sempre em arquivo novo (free_path); terminal `markinho pdf …`
  presets.py       modos Rápido / Equilibrado / Máxima qualidade
  exporter.py      Markdown → DOCX/PDF/HTML/… (Pandoc ou nativo)
  selo.py          selo HMAC (mcp.key) do que só a janela decide: pastas do MCP e decisões de alerta
  mcp_server.py    servidor MCP local (pastas autorizadas); "sempre anonimizar" (mcp.json anonymize: o assistente não desliga)
  mcp_config.py    configuração do MCP (pastas autorizadas, selo, pastas protegidas) sem carregar a biblioteca do MCP; mcp_server a reexporta
  mcp_clients.py   ligar/desligar o MCP com um clique: Claude Desktop, Cursor, VS Code, Windsurf, Gemini CLI, Codex
                   (TOML), LM Studio; mexe só na entrada "markinho", .bak e gravação atômica; comando do Claude Code
  docnav.py        economia de tokens no MCP: document_outline / read_section / search_document; converte uma vez
                   (Cache por caminho+data+tamanho+motor+anon); páginas pelas marcas <!-- Página N -->
  describe.py      texto alternativo via Ollama local
  models.py        modelos de IA offline: só embutidos ou de pacote oficial (SHA-256); o programa não baixa nada nem aceita
                   pasta/variável de fora (12/12/2026); downloads da montagem em projeto/          documentos de referência: design system, contrato da API, mapas das chaves e de erros, plano de
                   testes, registro de decisões, plano de volta (tests/test_projeto.py confere com o código)
packaging/baixar_modelos.py
  packs.py         pacotes extras (Idiomas do OCR; Fórmulas na COMPLETA): .zip nas Releases, conferido (SHA-256) e
                   instalado na pasta do usuário; junta com os embutidos/do sistema (atalhos); instalador do Windows oferece;
                   versão própria por pacote (registro em .pacotes/; aviso sem internet de pacote antigo ao abrir)
  edition.py       o que o programa instalado traz (instalador único desde 12/12/2026; marca gravada no build)
  credits.py       créditos e textos de licença (Ajuda > Sobre)
  gui.py           interface: fila, comparar com original, configurações, exportar, MCP… (campo “Páginas (opcional)” nos dois modos: só desta conversão)
  quick.py         botão direito “Converter para Markdown aqui” (sem a janela; configurações salvas)
  single.py        instância única: vários arquivos do botão direito → uma janela/um lote
  safety.py        proteções: ZIP-bomba, partes grandes, páginas de PDF gigantes, imagem solta > 100 mi de pontos
                   (open_image_checked), deceptive_links (texto mostra um site, link leva a outro → ⚠)
  paste.py         colar e converter (HTML/texto/imagem da área de transferência)
  aitools.py       Copiar para IA: tokens e divisão em partes
  agent_skill.py   skill “markinho” para Claude Code & cia. usarem o CLI (--instalar-skill/--mostrar-skill; botão no MCP);
                   bloco AGENTS.md/GEMINI.md entre marcas (--mostrar-instrucoes/--instalar-instrucoes; Codex e Gemini
                   globais). CLI econômico: --sumario / --secao ID [--parte N] / --buscar TEXTO (docnav)
  ai_manual.py     manual para a IA (--manual-ia; botão no MCP): comando exato, formatos de configuração, ferramentas
                   lidas do próprio servidor (list_tools), conferir com markinho_info, plano B pelo terminal; em inglês
  skillpack.py     Exportar como skill para IA (SKILL.md + chapters/; pasta, .zip ou ~/.claude/skills; --skill)
  tables.py        só as tabelas → Excel/CSV/JSON (formatos "xlsx"/"csv"/"tables_json" do exportador; números, mesclagens, sem fórmulas)
  abnt.py          modelo de Word ABNT (exportação DOCX, nativo e Pandoc)
  splitter.py      dividir Markdown por títulos
  report.py        relatório do lote (CSV/HTML): situação, motor, tamanho, velocidade, cobertura, palavras, tabelas, páginas por OCR, trechos não inteligíveis
  diagnostics.py   relatório de erro: sistema, recursos (MCP sem caminhos, pacotes, decisões), configurações
                   (_SAFE_PREFIXES; nunca anon/words), resumo dos documentos abertos (set_documents; só números e
                   tipos: nunca texto, avisos por extenso nem trechos de alertas), erros com a configuração usada
  anonymize.py     anonimizar: CPF/CNPJ/PIS… (dígito verificador), e-mail, telefone, endereço, nascimento (só o ano),
                   nomes com pista, lista, metadados, EXIF; residual_risks (o que ainda identifica → aviso);
                   write_mapping (<nome>.correspondencia.csv, opcional). OutputOptions.anon; aplicado em finalize_result
  nomes.py         pacote extra Nomes: nomes sem pista (anonimato-ner-ptbr, Apache-2.0) com BERT em NumPy e WordPiece
                   próprio; convert() tira os pesos do ONNX na montagem (sem ONNX Runtime)
  manuscrito.py    pacote extra Manuscrito: letra de mão antiga em português (CRNN próprio, treino/markinho_htr_por.ipynb;
                   pesos em packaging/modelos/manuscrito, SHA-256 em SOURCE_SHA256) em NumPy; find_lines acha as linhas
                   sem IA (tinta × papel, blocos lado a lado, tiras que seguem a inclinação); motor de OCR "manuscrito"
                   (só quando escolhido); linhas inseguras (< MIN_CONF) ficam de fora. Se o pacote trouxer linhas.npz
                   (2ª rodada), find_lines_model: U-Net em NumPy pinta o meio de cada linha → linhas em ordem de leitura
  injection.py     alerta de prompt injection (sem IA): texto escondido no original que chegou ao resultado (PDF branco
                   fora de formas coloridas/minúsculo/fora da página/atrás de imagem opaca longe da borda; Word vanish/branco/minúsculo;
                   PPTX forma oculta/fora do slide/minúsculo/transparente; XLSX branco/;;;/aba muito oculta; ODF estilos;
                   HTML display:none…; curto só conta se falar com a IA; WEAK_HOWS = slide/aba/linha/coluna ocultos só
                   se falar com a IA), frases pt/en/es, caracteres invisíveis; aviso ⚠, injection_alert no --json e no
                   MCP; strip_hidden/--tirar-escondido. PDF: _PageRender (PDFium) desenha e confere se cada palavra
                   aparece (≤ 8 s por documento; desalinhado/girado → regras). Disfarces: variants() = unmask
                   (embaralhadas, outros alfabetos, números), camelCase, rot13, hex, morse, texto em seletores de
                   variação (vs_decoded: “emoji smuggling”), letras separadas, base64; links com espaço para dados
                   (_EXFIL, kind "link"). Medido: 0 alarmes falsos em 143 documentos reais; base deepset 82/160 sem
                   falsos; Promptfoo (09/12/2026, frases novas): texto visível 17 → 66/160, escondido 116 → 155/160.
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
  support.py       Apoie o Markinho: Pix e agradecimento em marcos de páginas (100 … 30.000; depois a cada 5.000)
  privacy.py       texto de privacidade (Ajuda > Privacidade); PRIVACIDADE.md é cópia (teste confere)
  watch.py         pasta monitorada (QFileSystemWatcher + varredura; opção de subpastas: cada uma sai separada, sem entrar em _assets, ocultas, links nem na pasta de saída)
  icons.py         ícones Lucide (ISC/MIT; resources/icons/ + LICENSE) na cor do tema: icon(nome), pixmap(); sem emojis na janela
  appearance.py    aparência: modelo (ui/template central|classico), tema, fonte (resources/fonts, OFL), tamanho
                   (ui/font_scale 80–200) e espaço entre letras (ui/letter_spacing); apply() = paleta + fonte + estilo
  gui_central.py   modelo Central (padrão): NavRail (barra à esquerda), TopStrip, ResultCard, LotStrip (CentralParts) e
                   AppearanceDialog; nomes acessíveis em tudo (tests/test_aparencia.py)
  gui_simple.py    modos Simples/Completo (cabeçalho com a troca, SimpleView) e a folha de estilo comum (claro/escuro);
                   fit_to_page (área com páginas = tamanho da página à mostra); Simples estreito: botões só com ícone
  gui_tools.py     janelas: Para IA, Dividir, Pasta monitorada, Relatório de erro, Assistente inicial, Guia (F1;
                   texto em resources/guia/guia_{pt,en,es}.md — mesmos assuntos nos três, o teste confere)
  gui_pdf.py       janela Ferramentas › Ferramentas de PDF (3 abas; tarefas em QThread; execute() devolve o texto do registro)
  guide_search.py  busca no guia sem IA (“como escondo o CPF?” → Anonimizar): raízes, sinônimos, peso por raridade
  winshell.py      liga/desliga o menu do botão direito do Windows pelo programa (HKCU; igual ao instalador)
  pagesync.py      “Ver original ao lado”: posição no texto ↔ página do PDF
  i18n.py          idiomas: tr(), num() (1.000 / 1,000); locale/en.json e es.json; idioma: MARKINHO_LANG > ui/lang > sistema
  sanitize.py      limpeza antes de exportar: sem downloads, sem scripts, imagens só das pastas do MCP
  __main__.py      `markinho` sem argumentos abre a interface; com arquivos roda no terminal
  figtext.py       COMPLETA (Docling): texto que o PDF guarda dentro de gráficos/diagramas (só a área da figura, sem
                   OCR; texto vertical desvirado por _unrotate) vai depois da imagem (pdf_chart_text); sumário que o
                   Docling monta como tabela volta a ser linhas (toc_as_text; _is_toc: título de sumário ou páginas
                   subindo + texto de capítulo; tabela de dados fica)
  tablemodel.py    estrutura de tabela pelo SLANet-plus (Apache-2.0, embutido nas duas edições em packaging/vendor/slanet_plus;
                   build.py slanet baixa versão fixa conferida por SHA-256 e divide: encoder.onnx no OpenCV + decoder.npz,
                   laço de leitura nosso em NumPy, _decode; o pacote onnx só na montagem). PDF nativo:
                   crop_job recorta só a tabela, read_table roda em paralelo (perf.submit) e devolve None se não
                   confia (≥85% das palavras nas células, ≥50% células com texto, linha de texto não partida, sem
                   colunas grudadas nem menos colunas/muito mais linhas que o leitor próprio); opção pdf_table_model;
                   MARKINHO_SLANET aponta outra pasta do modelo
  callouts.py      quadros de nota/aviso → > [!NOTE] (GitHub/Obsidian): estilo do Word, caixa de texto/moldura/
                   parágrafo sombreado com rótulo (“Nota:”, “Atenção:”), caixas de aviso de HTML (admonition, alert…)
  errors.py        erros mapeados: código fixo (pdf_com_senha, arquivo_danificado, formato_nao_suportado…) + mensagem
                   + “o que fazer”; ConversionError.code / CodedError; janela, --json (error_code, hint), MCP ([código])
  cli_json.py      --json do terminal: um resumo JSON no stdout (schema, ok, summary, files[]); saída 0/1/2/3 (3 = esperando decisão do alerta)
packaging/         build.py (todos os instaladores), markinho.spec (PyInstaller por edição),
                   windows/ (Inno Setup em pt/en/es, WiX; termos de uso gerados por make_terms.py), icons/ (ícone: markinho.svg é o original; LEIA-ME.md explica)
packaging/vitrine/ telas reais, GIFs, prévia social e site.py (gera o site do GitHub Pages em docs/); divulgacao.md
tests/             pytest; fixtures/ com .doc/.xls/.ppt/.odt/.rtf de teste; monitor_rede.py (strace: acusa conexão, DNS ou
                   proxy de qualquer processo, inclusive código nativo) + cenario_uso.py (janela, conversões, OCR,
                   tabelas, Pandoc, MCP, Docling) — rodam no CI
packaging/atualizar/ mapa de atualização: mapa.json (tudo de fora + nossas ferramentas ajustáveis, com portões),
                   verificar.py (busca versões novas; toda segunda no GitHub, issue), portao.py (testes, rede, telemetria,
                   licença, qualidade nos benchmarks locais, sem viés de treino → veredito), travar.py → restricoes.txt
packaging/tesseract/ Tesseract do Markinho no Windows: montar.py (código oficial, versões fixas em versao.json, sem
                   libcurl/visualizador/treino) e VERSAO.md (o que montamos, o que usamos dele, roteiro de atualização)
packaging/baixar_modelos.py  downloads da montagem (fora do programa), todos em commit fixado (FIXOS)
packaging/versoes.py  VERSOES.md de cada montagem (programas, modelos @ commit, pacotes, bibliotecas) e notas da
                   release (notas_release.md + pacotes atuais)
packaging/sem_telemetria.py  trava da montagem: procura endereços de telemetria em todos os arquivos do programa e lista,
                   pelas importações (pyelftools/pefile/nm, só na montagem), quem é capaz de acessar a rede; cada um
                   precisa de motivo em packaging/rede_permitida.txt, senão a montagem para (--inventario só lista)
SEGURANCA.md       registro das verificações de segurança: acrescente uma entrada a cada nova verificação
```
