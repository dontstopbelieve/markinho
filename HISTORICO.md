# Histórico do Markinho

O que já foi feito e decidido, com os detalhes. **Não precisa ler no início da sessão**: consulte só
quando o assunto aparecer (procure pela palavra, ex.: `grep -n "olmOCR" HISTORICO.md`).
Itens concluídos saem de PENDENCIAS.md e vêm para cá.

> Nota (22/12/2026): a primeira versão pública passou a ser a **1.0.0** (nunca houve release; o “3.0.0” antigo citado abaixo é o mesmo marco).

## Onde paramos (27/11/2026)

~270 testes, cobertura ~79% (mínimo 75% no CI). Repositório **público** desde 26/11. Novidades de 27/11:
interface em **inglês e espanhol** (Configurações > Aparência > Idioma) e **Exportar como skill para IA**
(Ferramentas; `--skill` no terminal). Documentação (README, PRIVACIDADE, SEGURANCA) atualizada.
Falta: teste do instalador no Windows pelo dono → publicar a v3.0.0.


### Histórico (16/11/2026)

221 testes, cobertura 76% (mínimo 75% no CI). Desde 15/11: relatório de erro com configuração e
sistema, privacidade, anonimização (com avisos), cobertura de testes, decisão de projeto gratuito e
aberto e **licença AGPL-3.0 aplicada**. Instalador PADRÃO (Windows/Linux) gerado sem erros na execução
#10 (commit dfc39ec, ainda sem a licença).

Instaladores **PADRÃO** (Windows e Linux) gerados sem erros em 16/11/2026, já com a licença
AGPL-3.0 e o ícone novo — falta o teste no Windows.

Instaladores **PADRÃO** gerados de novo em 26/11/2026 (execução 45912923298, commit 815c412), já com a
interface nova (UX A+B) e as 7 correções da anonimização — falta o teste no Windows.

**Próximos passos, em ordem:**
1. Dono testa no Windows o instalador PADRÃO (anonimização, relatório de erro, botão direito, pastas
   lembradas, Ver original ao lado) e relata o que achar.
2. ~~Ícone~~ definido em 16/11 (packaging/icons/).
3. Antes de tornar público: revisar o histórico do Git, avisar que pull requests não são aceitos,
   modelo de relato de problema (issue).
4. Tornar o repositório público (o dono aperta o botão) → GitHub Actions passa a ser gratuito.
5. Publicar a v3.0.0 (Releases) com changelog; README com casos de uso e screenshots.


## Decisões que dependem do dono do projeto

- [x] **Modos Simples e Completo** (aprovado em 27/11/2026, a partir do protótipo): abre no Simples (soltar →
      converte sozinho → Salvar/Copiar/Copiar para IA/Exportar; anonimizar à vista; avisos com link para o
      Completo); Completo = janela de sempre. Troca no cabeçalho (Ctrl+1/2), lembra o último. Mesmo visual nos
      dois (`gui_simple.stylesheet`, claro e escuro). O antigo “modo simples” (esconder opções) saiu.
- [x] **OCR quase parando com várias conversões ao mesmo tempo** (achado no teste público, 27/11/2026): cada
      Tesseract tentava usar todos os núcleos (OpenMP) e 4 ao mesmo tempo se atropelavam (página de 2 s → 30 min).
      Corrigido com `OMP_THREAD_LIMIT=1` em `ocr.py` (4 páginas: 6 s) e limite de 180 s por página (a página é
      pulada com aviso). Vale também para o botão direito e a pasta monitorada.
- [x] **Lembrete de atualização sem internet** (27/11/2026): a cada 60 dias (contando da data do instalador,
      `resources/build-date.txt`), nunca na 1ª semana; Ajuda > Procurar atualizações…; `--version` mostra o link.
- [x] **Duas edições** (27/11/2026): **PADRÃO** (recomendada) e **COMPLETA**.
- [x] **Equações do Word/PowerPoint → LaTeX** (04/12/2026): antes sumiam sem aviso (no PowerPoint, a caixa inteira,
      com o texto junto). `omml.py` próprio (frações, potências, raízes, somatórios, delimitadores, funções,
      matrizes, acentos…); `$…$` na linha e `$$…$$` destacada; o mdformat não mexe nas fórmulas
      (`postprocess.protect_math`). ODT já saía em LaTeX pelo AnyDoc. Falta: equações antigas (Equation Editor 3, .doc).
- [x] **Fórmulas em PDF digital pelas fontes de matemática** (04/12/2026, `pdfmath.py`, sem IA, opção `pdf_math`):
      lê CMMI/CMSY/MSBM… com a linha de base das letras (índices, expoentes, frações pequenas, acentos, ℝ/𝒜).
      PADRÃO, categoria arxiv_math inteira (2.927 testes): **0% → 44,8%**; cabeçalhos, colunas (−1 teste em 884),
      tabelas e base iguais. COMPLETA: `enrich_docling` refaz os parágrafos do Docling que têm fórmula (só quando
      o texto bate; símbolos da CMSY e ordem de índices empilhados não contam) e preenche fórmulas destacadas
      vazias. Amostra de 30 páginas: **sem pacote 0% → 53,8%; com o pacote 17,3% → 62,2%**. Ainda falham:
      fórmulas grandes de várias linhas (sem o pacote), `\left(`, operadores de várias letras, PDF escaneado.
      **OCR automático Tesseract + PP-OCR latino (27/11):** texto miúdo **63% → 74%**, escaneados antigos
      21,5% (igual: lá o Tesseract continua). O PP-OCR é lento (4–12 s/página de letra miúda neste servidor);
      OpenVINO deixa 2× mais rápido, mas tem 180 MB e um pacote de telemetria — avaliar só como pacote extra.
- [x] **Destino da COMPLETA** (resolvido: gerada em Windows, Linux e macOS; cada instalador ~1,1–1,2 GB, abaixo do
      limite de 2 GB das Releases; fórmulas num pacote extra): gerar no GitHub (Windows e Linux) para ver o tamanho real (limite de 2 GB
      por arquivo nas Releases) e comparar a qualidade Docling × Nativo. Se o ganho for pequeno, ficar com
      uma versão só.
      **27/11/2026 — COMPLETA mais leve + pacotes extras:** a primeira geração no Linux deu 3 arquivos de
      ~1,9 GB (no limite). Agora vão embutidos só os modelos de layout e de tabelas (~506 MB em vez de
      1,3 GB; testado sem internet). Fórmulas e código viram o **pacote extra** `Markinho-Pacote-Formulas`
      (~640 MB): o instalador do Windows oferece (baixa ou usa o .zip ao lado, com SHA-256), e em todos os
      sistemas há Ferramentas › Pacotes extras e `--instalar-pacote`. Testado: com o pacote e sem rede, um
      artigo de matemática sai com as fórmulas em LaTeX. Todos os formatos de instalador continuam.
      Falta: gerar de novo e conferir cada arquivo < 2 GB e a opção do pacote no instalador.
      **Pacotes têm página própria** (tag `pacotes-1`, workflow “Pacotes extras”, rodar uma vez): servem a
      todas as versões do programa e o instalador acha o pacote antes mesmo da v3.0.0. O build do instalador
      lê o SHA256SUMS.txt dessa página; se ainda não existir, o instalador sai sem a tela de pacotes.
      **Pacote Idiomas extras do OCR** (27/11, as duas edições, ~95 MB): espanhol, francês, alemão, russo,
      chinês simplificado (e vertical) e árabe, rápidos e precisos (tessdata, Apache-2.0). Testado sem rede:
      os 6 idiomas lidos certo (sem o pacote, russo/chinês/árabe viravam lixo). Chinês sem espaços entre
      caracteres (`ocr.cjk_join`). Instalador do Windows oferece os dois pacotes.
      **Idioma do OCR automático** (27/11, ideia do OCRia-nano-1 da LlamaIndex, cuja licença proíbe uso em
      produto concorrente — não entra): `ocr_lang = auto` (padrão) lê em por+eng; se a confiança cai, o OSD do
      Tesseract diz a escrita (cirílica/árabe/chinesa); se é latina, palavras típicas escolhem spa/fra/deu; relê
      no idioma instalado ou avisa para instalar o pacote. Português continua com uma leitura só.
      **Comparação de 27/11/2026** (11 PDFs do acervo do Docling: artigos, jornal, relatório IBM, formulário):
      - Achado: o Nativo **grudava palavras** em PDFs do LaTeX e jornais (espaço de ~1,5 pt; até 640 palavras
        coladas num artigo). Corrigido: espaço proporcional à letra (`pdf.WORD_GAP`); agora 0–4 por documento.
      - Corrigido também: seções numeradas em negrito (“1. Introdução”, “2.1 …”) viram títulos (`_SECTION_RE`).
      - Depois disso o Nativo empata no texto (mesma quantidade de palavras) e é **5–15× mais rápido**
        (artigo de 9 páginas: 4 s × 51 s). O Docling ainda ganha em **tabelas sem linhas** (artigo da
        Elsevier: 3 × 0; formulário com tabela “desenhada como imagem”: 3 × 0) e em alguns subtítulos sem
        negrito. Em escaneados, ambos dependem de OCR.
- [x] **Nome do produto**: **Markinho — Conversor Markdown** (decidido em 13/11/2026).
      O nome provisório anterior já era usado por terceiros (um produto da Fraunhofer SIT e um
      projeto no GitHub), por isso foi trocado. Busca no INPI (13/11/2026): nenhuma marca
      “Markinho” e nenhum programa de computador “MARKINHO”.
- [x] **Busca por radical no INPI** (13/11/2026): 13 marcas contêm “Markinho” (Markinhos Moura,
      Markinho Duran, Markinhos Festas & Lanches, Markinhos Multi…), **nenhuma nas classes 9 ou 42**
      (software): são das classes 41 (entretenimento), 35, 37; a única antiga de classe 09 (1990) está
      arquivada. Pelo princípio da especialidade, marcas iguais convivem em classes diferentes.
      Busca de patente: nada (nomes não se patenteiam).
- [x] **Repositório renomeado** para `dontstopbelieve/markinho` (13/11/2026).
- [x] **Ícone** (16/11/2026): folha com setas verde e amarela e “MD” (Raleway) em fundo azul da
      bandeira — arquivos e instruções em `packaging/icons/` (LEIA-ME.md). Mascote (foca bebê): em estudo.
- [x] **Modelo do projeto** (decidido em 16/11/2026): **gratuito e de código aberto, “como está”**, sem
      venda e sem obrigação de atualizações ou suporte (projeto pessoal, versões quando o dono quiser).
      As três edições continuam, como tamanhos de download, todas grátis.
- [x] **Licença** (decidida em 16/11/2026): **AGPL-3.0** — ninguém pode fechar o código nem oferecer uma
      versão modificada como serviço on-line sem abrir as mudanças. **Aplicada** (era preciso o
      arquivo LICENSE e ajustar os textos — feito em 16/11/2026).
- [x] **Contribuições** (16/11/2026): **não aceitar código de terceiros** (só relatos de problema/issues),
      para o dono continuar único autor e poder, no futuro, oferecer licença comercial a quem pedir
      (licenciamento duplo). Ideias de outros projetos podem inspirar; código nunca é copiado.
      Dependências continuam **permissivas** (MIT/BSD/Apache/LGPL): uma dependência GPL/AGPL embutida
      impediria a licença comercial futura — por isso Marker e PyMuPDF continuam fora dos instaladores.
- [x] **Repositório público** (26/11/2026), com aviso “Versão em preparação” no README.

## Medições do olmOCR-bench (item em andamento)

- [~] **Teste público olmOCR-bench** (Allen AI, licença ODC-BY; só medição, nada no repositório), avaliador
      oficial. Motor Nativo (PADRÃO): **33,7% → 42,5%** em 27/11/2026, sem IA (OCR em paralelo, colunas bem
      juntas, tabelas sem linhas + colunas pelos corredores, cabeçalho/rodapé de página única). Por categoria:
      texto da página 99,5% · cabeçalhos/rodapés 64% · texto miúdo 58% · colunas 53% · tabelas 46% ·
      escaneados 19% · fórmulas 0%. **Docling (COMPLETA, IA local): 53,5%** (cabeçalhos 91%, colunas 75%,
      tabelas 68%, escaneados 26%), 6,7 s/página contra 0,5 s do Nativo. Fórmulas: 0% nos dois.
      **Depois (27/11, ideias tiradas da comparação com o dots.ocr, sem IA):** cabeçalho/rodapé por faixa
      (partes na mesma altura juntas, “5 of 15”, citação da revista) **64% → 80%**; colunas achadas pelas
      palavras (`pdf.column_rivers` + `river_order`, 2/3+ colunas, também escaneadas) **53% → 59%**; texto
      miúdo **58% → 63%**; escaneados 20,5% → 21,5% (pelo diagnóstico das 5 categorias; total estimado ~46%).
      dots.ocr (IA de 3B, placa de vídeo, licença própria): 79,1%. Onde ele ainda ganha longe: tabelas (88%
      × 46%) e fórmulas (82% × 0%) — precisam de IA que lê a imagem. Próximo passo possível: medir o Docling
      com o pacote Fórmulas na categoria de fórmulas.
      **Medição completa de 04/12/2026 (PADRÃO): 47,4%** (base 99,5 · cabeçalhos 79,2 · letra miúda 74,0 ·
      colunas 59,0 · tabelas 46,3 · escaneados 21,5 · fórmulas 0, depois 44,8: ver abaixo). **Com as fórmulas: 53,0%** (média das 8 categorias; README e site usam esse número desde 06/12/2026). Ranking oficial: líderes 72–83% (Chandra,
      Infinity-Parser, olmOCR, PaddleOCR-VL, Marker, MinerU, Mistral OCR), todos com placa de vídeo ou nuvem.
      **Pacote Fórmulas (COMPLETA, 04/12/2026)**, amostra de 45 PDFs: fórmulas de artigos **0% → 17,3%**, de
      escaneados antigos **0% → 30,7%**; ~50 s/página. A 1ª medição deu 0% por um defeito: o OCR punha
      `OMP_THREAD_LIMIT=1` no programa todo e o modelo de fórmulas saía vazio (corrigido: só no Tesseract).
      Os 53,5% da COMPLETA (27/11) foram medidos com esse limite; vale medir de novo um dia.

## Antes de publicar

- [x] **AGPL-3.0 aplicada** (16/11/2026): LICENSE (texto oficial), `pyproject.toml`, cabeçalho SPDX em
      todos os .py, README (Licença e manutenção), janela Sobre, termos do instalador, LICENSE nos
      instaladores.
- [x] **Busca de segredos e bibliotecas** (16/11/2026): nenhuma chave/senha/token em todo o histórico
      (73 commits); e-mail de autor é o “noreply” do GitHub; `pip-audit` sem falhas conhecidas nas três
      edições e nas ferramentas de desenvolvimento. Nome real trocado por fictício num teste.
- [x] **Histórico recomeçado** (16/11/2026): um único commit inicial; o histórico antigo (com rascunhos
      de ícone e um nome de usuário de teste) foi apagado de vez a pedido do dono (06/12/2026), junto com
      todo resto do nome antigo do projeto. Execuções antigas do GitHub Actions apagadas
      pelo dono (16/11/2026).
- [x] **Aviso de contribuições** (26/11/2026): CONTRIBUTING.md, modelo de pull request com aviso,
      modelos de issue (problema e sugestão) e link para relato privado de segurança.
- [x] **Relato privado de falhas** ligado (26/11/2026; conferido pela API).
- [x] **CodeQL e secret scanning** ligados (27/11/2026). Primeira análise do CodeQL concluída; o dono
      confere os alertas em Security > Code scanning (eles só aparecem com login).
- [x] **Dependabot** (26/11/2026): o GitHub já analisa as dependências (execução “Graph Update: pip”).
      Rodar `pip-audit` antes de cada release (`pip install pip-audit` e `pip-audit -r requirements-padrao.txt`).
- [x] **Instaladores no GitHub** (14/11/2026, execução #3): Windows completo (ZIP, EXE portátil,
      instalador .exe e .msi) e Linux (.deb, .tar.gz, teste do programa) ✓. Corrigidos: console do
      Windows sem UTF-8, coleta do MCP sem typer, caractere inválido no termos.rtf (WiX), ações do
      GitHub para Node.js 24, macOS 14/13 aposentados → macos-latest / macos-15-intel.
- [x] **Botão direito do Windows** (14/11/2026): submenu Markinho > “Converter para Markdown aqui”
      (sem abrir a janela) e “Abrir no Markinho”; instância única (vários arquivos = uma janela/um lote);
      mais formatos; dica da barra de tarefas no fim da instalação. **Testar num Windows real.**
      O .msi (WiX) não tem o menu do botão direito (só o instalador .exe).
- [x] **Instaladores PADRÃO no GitHub** (14/11/2026, execução #6, commit 6118499): Windows e Linux ✓,
      já com OCR melhorado e menu do botão direito.
- [x] **Rodar os instaladores no GitHub** (só o dono consegue, o repositório é privado):
      Actions > Instaladores > Run workflow > “Edições”: `padrao`, “Sistemas”: `linux,windows`
      (o macOS gasta 10× a cota; deixe para depois) > Run workflow. Ao terminar,
      os arquivos ficam em “Artifacts”, no fim da página da execução. Se falhar, abrir o job em
      vermelho e copiar a mensagem de erro.
      **Custo**: em repositório **privado** no plano gratuito são 2.000 min/mês de Actions, e o
      macOS conta 10× e o Windows 2×; o armazenamento de artefatos é de 500 MB. Uma execução com as
      duas edições pode consumir a maior parte da cota e a COMPLETA (1–2 GB) não cabe no armazenamento.
      Em repositório **público**, o Actions é gratuito e sem esse limite.
- [x] **Conferir os testes automáticos** (Actions > Testes; verdes em 14/11). Para economizar a cota, agora rodam só
      no Linux e só quando o código muda; o Windows é opcional (Run workflow > marcar “windows”).
- [x] **Auditoria de segurança focada + verificação das bibliotecas** (14/11/2026): pip-audit sem falhas
      nas versões dos instaladores (mínimos elevados: pypdf, Pillow, soupsieve, opentelemetry); corrigidos
      ZIP-bomba, página de PDF gigante, extensão de imagem, listagem e exportação do MCP, downloads e
      scripts na exportação, 3 regex que travavam com texto preparado, Ollama só local, ações do GitHub
      fixadas por SHA, permissões mínimas e campos do Run workflow validados.
      COMPLETA (15/11): 213 pacotes auditados (Docling, PyTorch, Transformers, ONNX, RapidOCR, MarkItDown)
      sem falhas; Docling em modo offline quando os modelos estão no computador e sem serviços remotos.
      Riscos aceitos: appimagetool (versão “continuous”) e pacotes do Chocolatey sem versão fixa no CI.

## Feito em 12/12/2026 — treino do Tesseract para escaneados em português (caderno pronto)

- Foco escolhido pelo dono: o que o público mais usa e onde o Markinho mais perde (escaneados antigos/ruins: 24,7% no
  olmOCR-bench). Caderno `treino/markinho_tesseract_escaneados.ipynb` (código em `treino/treino_escaneados.py`), só
  processador: artigos jurídicos brasileiros em PDF **CC BY 4.0** do Zenodo (995 na lista, com checksum e crédito);
  sem 1ª página e sem linhas com e-mail, web, ORCID ou DOI; separação treino × teste **por documento**; linhas
  desenhadas com fontes livres e estragadas (papel, sombra, carimbo, tinta, borrão, ruído, inclinação, baixa
  resolução, JPEG, binarização); ajuste fino do `por` (tessdata_best, commit fixo); mede original × ajustado em
  linhas estragadas e limpas. Nada dos benchmarks entra. Teste local pequeno: 8,13% → 7,84% em 54 rodadas.
- **Resultado (12/12/2026): modelo descartado.** Treino de 207 min no Kaggle: erro nas linhas estragadas 6,06% → 4,61%, nas
  limpas 0,14% → 0,15%. No olmOCR-bench (Tesseract “best”, `--limpar`): escaneados antigos 21,5% → 20,5% (modelo
  normal e quantizado); letra miúda 66,7% → 67,2% (ruído). Não entra; os arquivos do treino ficaram só fora do
  repositório. Decisão do dono: treino encerrado. Se for retomado, treinar com fundos e estragos mais parecidos com os
  documentos antigos reais.
- Manuscrito v2 (Kaggle, 40 páginas de ajuste): leitor v2 pior (15,1–15,3%); leitor v1 + achador de linhas v2 13,6%
  (hoje 14,2%) mas 4× mais lento. Não adotado por enquanto.

## Feito em 12/12/2026 — instalador único e pacote “IA de layout”

- Decisão do dono: um instalador só. O código do Docling (e o PyTorch para processador) vai no programa; os modelos
  dele (layout heron + tabelas, ~530 MB) viram o pacote extra `layout` (versão 1; catálogo `pacotes-4`). O motor
  Docling só fica disponível com o pacote; sem ele, “Máxima qualidade” usa o nativo com o OCR mais preciso.
- Montagem: sem `--edition`; nomes sem edição (`Markinho-<v>-<so>-<arq>…`, `markinho_<v>_amd64.deb`, que substitui
  os antigos `markinho-padrao`/`markinho-completa`); sem EXE portátil de arquivo único (ficou grande demais);
  `embed_models`/`build_models` saíram; workflows `release.yml` e `pacotes.yml` sem matriz de edição.
- Instalador do Windows: caixinha “IA de layout” (tipos “científicos” e “tudo”), instalada antes do Fórmulas.
- `edition.py`: um produto só (`MARKINHO`); `upgrade_hint("docling")` aponta o pacote. Janela, guia (seção
  “Edições” retirada nos três idiomas), privacidade, site, README, notas da release e traduções sem edições.

## Feito em 12/12/2026 — documentos do projeto (`projeto/`)

- Escritos: design system, contrato da API (`--json`, códigos de saída, ferramentas do MCP), mapa das chaves
  (configurações, variáveis, arquivos da pasta do usuário, `mcp.key`), mapa de erros (gerado de `errors.hints`),
  plano de testes (automático, qualidade, montagem, à mão), registro de decisões e plano de volta.
- `tests/test_projeto.py`: índice completo; todos os códigos de erro, grupos de configuração, variáveis `MARKINHO_*`
  e ferramentas do MCP registrados; número do `schema` do `--json` igual ao do código.
- Achado: `MARKINHO_PPOCR`, `MARKINHO_SLANET` e `MARKINHO_TESSDATA_BEST` ainda apontam pasta de modelos de fora
  (decisão em aberto, em PENDENCIAS.md).

## Feito em 12/12/2026 — versões de tudo em cada release; modelos com commit fixado

- Modelos do Docling (layout, tabelas, fórmulas) e idiomas do Tesseract (fast/best) passaram a ser baixados num
  commit fixo (`packaging/baixar_modelos.py`, `FIXOS`); antes a montagem pegava o mais novo (`main`). Mapa de
  atualização sem nenhum item “NÃO FIXADO”; entraram os modelos dos pacotes Fórmulas e Nomes.
- Cada montagem gera `VERSOES.md` (programas, modelos @ commit, pacotes atuais com SHA-256, bibliotecas Python com
  licença), dentro do programa e na release como `<arquivo>-versoes.md`.
- Notas da release geradas (`packaging/notas_release.md` + tabela dos pacotes atuais); corrigido o link antigo
  para `pacotes-1`. Testes em `tests/test_versoes.py`.

## Feito em 12/12/2026 — versão própria para cada pacote e aviso de pacote antigo

- `Pack.version` por pacote (todos começam em 3, os mesmos arquivos já publicados); `PACKS_CATALOG` é o número da
  página de pacotes e nunca fica atrás de nenhum (teste). Ao instalar, a versão vai para `<modelos>/.pacotes/<id>.json`.
- Ao abrir depois de atualizar, o Markinho avisa uma vez (por versão do programa) os pacotes instalados mais antigos
  que os desta versão — sem internet: a lista vem no próprio programa. Janela Pacotes extras e `--pacotes` mostram a
  versão instalada; instalados antes do registro aparecem como “versão não registrada”.
- Regra: pacote novo só junto com versão nova do programa. A montagem de uma versão publicada para se faltar pacote
  atual na página de pacotes. Roteiro em `packaging/atualizar/LEIA-ME.md`.

## Feito em 12/12/2026 — o programa não baixa modelos

- Pedido do dono: nenhuma ordem do usuário muda o funcionamento do Markinho. Saíram o botão “Baixar modelos”, o
  comando `--download-models` e a variável `MARKINHO_MODELS`; mensagens agora dizem que os modelos vêm na COMPLETA.
- Código de download (Docling, PP-OCR, Nomes, SLANet-plus) movido para `packaging/baixar_modelos.py` (fora dos
  instaladores); `build.py` e o CI usam esse arquivo. Teste novo confere que `markinho/` não tem código de download.
- Privacidade (pt/en/es), README, ESTRUTURA, SEGURANCA e site: “não usa a internet para nada”.

## Feito em 12/12/2026 — privacidade: contato, site e legislação; página no site

- `privacy.py` (pt/en/es) ganhou a seção “Contato, site e legislação”: e-mail markinhoconverter@gmail.com (conta Gmail,
  mensagens tratadas também pela Política de Privacidade do Google); issues do GitHub são públicas (não colocar dados
  pessoais); site e downloads no GitHub (que registra dados de acesso), sem cookies, contadores ou rastreadores;
  feito com base na LGPD — em outro país o usuário se adequa às normas locais e, se alguma norma proibir ou restringir
  o uso, não usa o Markinho. Textos aprovados pelo dono. `PRIVACIDADE.md` regenerado.
- Site: página de privacidade em cada idioma (texto do próprio `privacy.py` + termos AGPL “como está”), link no rodapé
  e no sitemap. Conferido no navegador: sem recursos externos.
- Depois da comparação com políticas de programas AGPL conhecidos (Joplin, Mastodon, Anki, Nextcloud, Signal):
  data da última atualização (mudanças nas notas da versão), frase “não há o que vender, alugar ou compartilhar” e
  retirada do “pode pedir que seja apagado” do relatório de erro (decisão do dono).

## Feito em 12/12/2026 — Tesseract próprio nos instaladores de Linux e macOS (conferido)

- Linux, Mac Apple Silicon e Mac Intel: o Tesseract montado (estático) passou na conferência sem rede — só as
  bibliotecas básicas do sistema (`libc`/`libm`; `libSystem`/`libc++`), nenhuma função de rede, OCR “Contrato de teste:
  ação” certo; no Mac, assinado junto com o app. No Linux o programa empacotado leu um PDF com ele, rede desligada.
- README, texto do pacote de idiomas e limitações atualizados: o OCR vem junto em todos os instaladores.
- Na mesma rodada apareceram dois problemas antigos de montagem do Mac, sem relação com o Tesseract (ver PENDENCIAS).

## Feito em 12/12/2026 — imagens do site e do README em WebP

- Telas e animações de `docs/img` passaram de PNG/GIF para **WebP sem perda** (pixel por pixel iguais; animação com
  os mesmos 4 quadros e tempos): 2,5 MB → 1,3 MB (telas 42–49% do tamanho, animações 62%). Site regerado e conferido
  num navegador; `gif.py` já grava também o `.webp`. `icon.png` e `social_preview.png` continuam PNG (o GitHub exige).

## Feito em 12/12/2026 — quatro proteções novas (imagens e links)

- **SVG com código escondido**: ao guardar as imagens de um documento, o SVG perde `<script>`, `<foreignObject>`,
  animações, atributos `on…=`, links `javascript:` e endereços da internet (abrir o desenho não acessa nada fora); o
  desenho continua. SVG ilegível ou com DOCTYPE/entidades fica de fora. Aviso informativo.
- **GPS nas fotos**: localização, câmera, data e comentários saem de toda foto guardada (JPEG/PNG/WebP), **mesmo sem
  anonimizar**, sem recompactar (qualidade igual). Aviso informativo com quantas tinham.
- **Imagem gigante**: imagem solta acima de 100 milhões de pontos (10.000 × 10.000) é recusada antes de carregar, com
  mensagem clara do tamanho e de como diminuir (código `arquivo_recusado_seguranca`).
- **PDF com login falso**: aviso ⚠ de **link disfarçado** — o texto mostra um site (“www.seubanco.com.br”) e o link
  leva a outro (vale para qualquer formato). Compara o domínio principal (gov.br, jus.br, com.br… entendidos).

## Feito em 11/12/2026 — títulos de RTF do LibreOffice

- RTF cujo estilo de título só tem o nome (“Heading 1”, “Título 2”, “Titre 3”…, sem `\outlinelevel`, como grava o
  LibreOffice) saía com os títulos em negrito. Antes de entregar ao AnyDoc, a folha de estilos ganha o nível
  (`anydoc_engine.rtf_heading_levels`; leitura linear, chaves escapadas respeitadas). RTF do Word não muda.

## Feito em 11/12/2026 — símbolos do TeX sem tradução (“(cid:N)”)

- Fontes de símbolos do TeX (CMEX, txex, pxex, Latin Modern Math Extension; MSAM; pontas de seta do xy-pic) muitas
  vezes não trazem a tabela de tradução e o texto saía com “(cid:16)(cid:17)”. A disposição dessas fontes é fixa:
  agora parênteses grandes, colchetes, chaves, raiz, somatório, integral etc. viram o símbolo, e pedaços de desenho
  (meio de chave alta, encaixe da raiz, ponta de seta) saem (`pdfmath.fix_cids`, `pdf._fix_symbol_cids`). Fonte de
  texto embaralhada continua igual (é o sinal para mandar a página ao OCR).
- olmOCR-bench: páginas com “(cid:N)” sobrando 273 → 56; nota igual (54,1%, nenhuma categoria pior).
  opendataloader-bench igual (0,8633; 2 PDFs afetados).

## Feito em 11/12/2026 — pacotes publicados e caixinhas no instalador do Windows

- Workflow “Pacotes extras” disparado daqui (API do GitHub): página `pacotes-3` com Fórmulas (639 MB), Idiomas
  (94 MB), Nomes (93 MB) e Manuscrito (10 MB).
- Instalador do Windows: caixinhas dos pacotes Nomes e Manuscrito (marcadas no tipo “Um pouco de tudo”, que agora
  traz todos os pacotes também no assistente inicial). Teste novo: todo pacote do programa precisa ter caixinha,
  download e instalação no roteiro do Inno.

## Feito em 11/12/2026 — pacote extra Manuscrito (letra de mão antiga em português)

- Modelo **próprio**: CRNN (5,6 mi de números) treinado no Kaggle com o caderno `treino/markinho_htr_por.ipynb` e o
  TraPrInq (Zenodo 13986218, CC BY 4.0; processos da Inquisição, Torre do Tombo). Roda só com NumPy (`manuscrito.py`),
  conferido contra o avaliador de referência do ONNX (diferença ≤ 1,4e-5). Pesos em meia precisão no repositório
  (`packaging/modelos/manuscrito`, 10 MB, SHA-256 conferido no build e no teste; texto igual ao do original em
  298 de 300 linhas).
- Linhas recortadas à mão, 6.632 linhas de teste: erro por letra **9,8%** × Tesseract ajustado 42,1%.
- Página inteira: as linhas são achadas sem IA (`find_lines`: tinta × papel, sem a tinta do verso; página dupla e
  colunas; tiras que seguem a inclinação; leitor descarta linhas inseguras). Ajustado em 40 páginas, medido em
  outras **210 páginas de teste**: **19,5%** (página típica 11,6%) × Tesseract `por` 83,8% e ajustado 76,3%; com as
  linhas desenhadas à mão seria 8,6%. Detector do PP-OCR e linhas do Tesseract ficaram muito piores (31% e 61%).
- Motor de OCR “Manuscrito antigo em português (pacote extra)”: só quando a pessoa escolhe; nunca no automático.
  Pacote `Markinho-Pacote-Manuscrito-3.zip` (~11 MB); `PACKS_VERSION` 3; crédito dos dados na janela Sobre, em
  THIRD_PARTY_LICENSES.md e no AVISO.txt do pacote; guia nos três idiomas.

## Feito em 11/12/2026 — pacote extra Nomes (nomes sem pista na anonimização)

- Modelo **inples-tech/anonimato-ner-ptbr** (Apache-2.0; BERTimbau MIT + LeNER-Br MIT + textos sintéticos), escolhido
  depois de conferir a licença do modelo e dos dados de 9 candidatos (ver IDEIAS). Vem para o ONNX Runtime, proibido
  no Markinho (manda dados para a Microsoft ao ser carregado): na montagem do pacote os pesos são tirados do ONNX
  (`nomes.convert`, int8 + escala) e o BERT roda **só com NumPy**, com o separador de palavras em Python (`nomes.py`).
  Rótulos iguais ao original em 99,6%; ~1,7 s por página; ~220 MB de memória; funciona nas duas edições.
- Anonimização: opção “Nomes sem pista” (`nomes_ia`, ligada quando o pacote está instalado). Nome completo some no
  texto todo com o mesmo número; nome de uma palavra (“Rosa”, “Vitória”) sai só onde o modelo viu uma pessoa. Sem o
  pacote, a opção aparece desligada com o caminho para instalar; textos da janela e do aviso atualizados.
- Medido em 4 documentos fictícios (petição, prontuário, ata, e-mails; 34 nomes): nomes que sobraram **32 → 0**;
  nenhum termo a mais sumiu (os 3 que somem são endereços, pela regra de sempre). Frases de teste: 37/37 e 25/26.
- Pacote `Markinho-Pacote-Nomes-2.zip` (~93 MB, SHA-256 por arquivo); `PACKS_VERSION` 2; créditos na janela Sobre e
  em THIRD_PARTY_LICENSES.md; guia nos três idiomas.

## Feito em 11/12/2026 — notas de rodapé do Word

- O leitor nativo do Word (o padrão para .docx) **perdia as notas de rodapé e de fim**. Agora entram como no
  Markdown comum: `[^1]` no texto e `[^1]: texto da nota` no fim (notas de fim: `[^fim-1]`), só as citadas, na
  ordem em que aparecem. O perfil mdformat deixava as marcas escapadas (`\[^1\]`, também nas notas vindas do
  AnyDoc/Pandoc): agora ficam protegidas. Achado na revisão dos testes de regressão com réplicas (os outros casos
  da lista já tinham teste).

## Feito em 11/12/2026 — árabe/hebraico e fontes sem tradução (limitações conhecidas)

- **Árabe e hebraico na ordem de leitura** (`textfix.visual_to_logical`): o leitor de PDF junta as letras pela
  posição (ordem da tela); a linha volta à ordem de leitura, com trechos latinos e números na ordem deles e
  parênteses espelhados. Tabelas também (células e colunas, que começam pela direita). Docling `right_to_left_01`:
  semelhança com o gabarito 0,05 → 0,88; `_03`: 0,06 → 0,36 (o `_02` é um PowerPoint com texto estragado).
- **Página com fonte sem tradução vai para o OCR** (`pdf.unreadable_text`): 40% ou mais das letras como “(cid:N)”,
  código de controle ou “�” (nem o PDFium sabe as letras) → a página é lida pelo desenho, com aviso para revisar.
  Carimbo lateral já achado no texto digital não volta pelo OCR; carimbo “Downloaded from <site> at/on/by…”
  (JSTOR, revistas) entra na limpeza de carimbos (só com `--limpar`).
- Medido (só os documentos que podiam mudar, com o mesmo ambiente da medição oficial): olmOCR-bench PADRÃO 54,1%
  igual no total, cabeçalhos 602 → 603, colunas 540 → 544, nenhum teste pior; opendataloader-bench 0,8633 igual.

## Feito em 11/12/2026 — acessibilidade e notas no README

- **Tema alto contraste** (Aparência > Tema): preto, branco e amarelo, texto com contraste de 7:1 (nível AAA), nos
  modelos Central e Clássico; o botão de destaque e o link das etapas, que tinham cor fixa, seguem o tema.
- Nomes para leitor de tela conferidos no modelo Clássico e em 13 janelas abertas pelos menus: nenhum botão só com
  ícone sem nome (teste novo).
- README e site com as notas finais de 10/12: olmOCR-bench PADRÃO 54,2% / COMPLETA 58,7%; opendataloader-bench
  0,863 / 0,9185.

## Feito em 11/12/2026 — arrumação do código (roteiro “untangle-codebase”, MIT; só como roteiro de trabalho)

- Lista de problemas primeiro, sem mexer; depois correções em partes, cada uma com todos os testes passando
  (975 → 981) e sem mudar a conversão (as notas do olmOCR-bench e do opendataloader-bench não mudam: nada da
  leitura dos documentos foi tocado).
- **Avisos amarelos numa tabela só** (`decisoes.TABLE`): janela, terminal, botão direito e relatório de erro
  consultam a tabela; um aviso novo entra num lugar só.
- **Portão único** (`decisoes.blocked`/`gate`) no MCP, na navegação e no terminal. **Falha corrigida:** o botão
  direito e a pasta monitorada gravavam o .md com tarja, riscado ou comentários sem decisão; agora param.
- **Selo** num módulo próprio (`selo.py`); o detector de alertas não depende mais do servidor MCP.
- Cópias juntadas: `textfix.fold`, `postprocess.first_heading`, `tarja.lightness`, opções salvas dos motores.
- Extras pedidos pelo dono: comentários (a maioria explica o porquê; saíram só os que repetiam o código) e testes
  (um teste sem verificação passou a conferir o resultado; um teste que falhava conforme a ordem ganhou folga).
- Mantidos de propósito: proteções em volta do PDFium, a espera curta da instância única, a janela principal
  grande (dividir tudo seria arriscado).

## Feito em 09/12/2026 — alerta de IA testado com o Promptfoo e o SkillSpector

- Promptfoo (ataques disfarçados, documentos de verdade): achado e corrigido o texto escondido em emoji e as
  palavras coladas; desfeitos rot13, hex, morse; mais frases gerais. Números e método em SEGURANCA.md.
- Comparação com o pdf2md (motor @opendocsg/pdf2md 0.4.1, MIT; conversor de PDF no navegador) no opendataloader-bench:
  geral 0,687 (texto 0,877, tabelas 0,000 — não faz tabelas, títulos 0,411), em 13 s para os 200 PDFs; Markinho nativo
  0,860, híbrido 0,878, COMPLETA (Docling) 0,905. Só medição: nada dele entra no Markinho.
- LiteDoc 3.5.0 (MIT; PDF → Markdown no navegador, motor rodado num Chromium invisível, sem OCR e sem IA, como vem):
  geral 0,658 (texto 0,804, tabelas 0,305, títulos 0,384), 392 s para os 200 PDFs, 3 travaram (> 2 min); sem as
  marcas “## Page N” 0,662. Só medição.
- **Callouts** (`callouts.py`): quadros de nota, dica e aviso do Word (estilo “Nota/Aviso/Dica…”, caixa de texto,
  moldura ou parágrafo destacado que começa por “Nota:”, “Atenção:”…) e caixas de aviso de páginas da web viram
  `> [!NOTE]`/`[!TIP]`/`[!WARNING]`… (GitHub e Obsidian). Parágrafo comum fica como está. Dor vista num tópico
  do r/Markdown sobre ferramentas.
- Ideias do GetMarkdown (serviço pago; nada do código): **erros mapeados** (`errors.py`: código fixo + mensagem +
  “o que fazer”, na janela, no `--json` com `error_code`/`hint` e no MCP com `[código]`); **métricas** (palavras,
  tabelas, imagens, páginas lidas por texto/OCR/em branco tiradas); **RAG**: cada pedaço leva `source_sha256`,
  `source_modified` e `converted_at`; teste garante que tabela grande repete o cabeçalho e não corta linhas.
  Achado no caminho: com “anonimizar metadados”, autor e datas ainda iam nos pedaços/`--json` — corrigido.
- Fotos **HEIC/HEIF** (iPhone) com OCR, pelo pi-heif (BSD; libheif/libde265 LGPL, bibliotecas separadas; sem o x265,
  GPL) e opção **PDF: tirar páginas em branco** (`pdf_strip_blank`, desligada por padrão; entra no `--limpar` e no
  botão de limpeza): página sem texto e quase toda branca sai; com foto ou desenho fica. Ideias vistas no BentoPDF
  (AGPL; nada do código).
- Teste de usabilidade (pessoa comum e experiente, 09/12/2026), correções 1 a 5: sem erro ao fechar a janela;
  painel de Configurações cabe na coluna (textos curtos, rótulo sobe quando estreito) e aparece na 1ª troca para o
  Completo; Word/Excel/PowerPoint “Strict” abrem no leitor próprio (e o alerta de IA os confere); aviso de troca de
  motor sem jargão; singular/plural nas mensagens mais vistas (`i18n.plural`).
- SkillSpector (NVIDIA): skill e manual do MCP com 0 alertas depois de tirar os caminhos de configuração de outros
  assistentes do manual. Detalhes em SEGURANCA.md.

## Feito em 09/12/2026 — mapa de atualização e Tesseract próprio

- **Mapa de atualização** (`packaging/atualizar/`, pedido do dono): inventário de ~50 itens (pacotes, modelos,
  programas, ações, e nossas ferramentas ajustáveis), buscador semanal (issue no GitHub), portão com veredito
  (APROVADO só se melhora algo sem piorar nada; segurança pode entrar sem ganho) e trava de versões (`restricoes.txt`,
  168 pacotes) usada em todas as instalações do GitHub. Achado: as dependências só tinham versão mínima — foi assim que
  o ONNX Runtime 1.29 entrou. Primeira rodada real do portão (nativo, 200 PDFs): “SEM GANHO”, como esperado.
- **Tesseract do Markinho no Windows** (`packaging/tesseract/`): Tesseract 5.5.5 + Leptonica 1.87.0 do código oficial,
  sem libcurl, sem visualizador de depuração (único código com Winsock) e sem ferramentas de treino; roteiro de
  atualização em VERSAO.md. Módulo de treino próprio registrado em IDEIAS.md.

## Feito em 09/12/2026 — sem nada que fale para fora (ONNX Runtime fora) e amostra de tabelas e gráficos

- **Regra inegociável** (dono, 09/12/2026): nada que se comunique para fora. ONNX Runtime, RapidOCR, MarkItDown/Magika e
  EasyOCR saíram; PP-OCR (`ppocr.py`) e modelo de tabelas (`tablemodel._decode`) reescritos sobre OpenCV/NumPy;
  Docling recusa sem modelos; monitor de rede (`tests/monitor_rede.py`) e trava da montagem (`sem_telemetria.py`).
  Detalhes em SEGURANCA.md.
- **OCR reescrito sem perda** (olmOCR-bench, 40 PDFs de cada): letra miúda 69,1% → 69,5%; escaneados 21,1% → 22,8%.
- **Quem é capaz de acessar a rede** (ideia do REA): `sem_telemetria.py` lê as importações dos binários do programa
  montado e para a montagem se algum não tiver motivo em `rede_permitida.txt`; saíram plugins TLS e de informação de
  rede do Qt e a `vcamp140.dll`.
- **Modelo de tabelas**: duas conferências a mais (colunas grudadas numa célula; menos colunas que o leitor próprio).
- **COMPLETA nos 200 PDFs do opendataloader-bench** (4 lotes de 50; avaliador deles, fora do repositório):
  **0,9185** (texto 0,935; tabelas 0,922; títulos 0,864) contra **0,9066 do opendataloader-hybrid**, o 1º do ranking
  publicado (docling puro 0,882). Sem as mudanças de 09/12 (texto dos gráficos, sumário em linhas): 0,9055.
  Por documento: 27 melhoraram, 3 pioraram (o maior, −0,013), 170 iguais; contra o hybrid, ganhamos em 94 e perdemos
  em 86. Medido por nós com o avaliador público deles; não é uma entrada no ranking oficial.
- **Pontuação final de 10/12/2026** (código dos instaladores de 09/12; 6 lotes; olmOCR-bench sempre com a limpeza
  ligada; testes e resultados fora do repositório):

  | | opendataloader-bench (200) | olmOCR-bench (1.403) |
  |---|---|---|
  | PADRÃO (nativo) | 0,862 | 54,1% ± 0,8 |
  | COMPLETA (Docling) | 0,9185 | 58,7% ± 0,9 |

  olmOCR por categoria (PADRÃO → COMPLETA): fórmulas arXiv 45,1 → 42,0; cabeçalhos/rodapés 79,2 → 89,9; letra miúda
  74,9 → 67,9; colunas 61,1 → 75,3; escaneados antigos 23,6 → 26,4; escaneados com fórmulas 0 → 0; tabelas 49,0 →
  68,4; base 99,5 → 99,4. Na COMPLETA, o Tesseract travava quando vários rodavam juntos (páginas de letra miúda):
  a medição passou a converter um documento por vez, com limite de 10 min (nenhum estourou).
- **Tesseract do Docling não trava mais** (achado na pontuação final): o Docling chamava o Tesseract sem limite de
  linhas de execução nem de tempo; vários juntos (lote, pasta monitorada) disputavam o processador e não terminavam.
  Agora `engines.tame_docling_tesseract` passa `OMP_THREAD_LIMIT=1` e o mesmo tempo máximo por imagem do OCR próprio
  (estourou = o Docling pula o trecho). Três conversões juntas que passavam de 5 min: 86 s, mesmo texto.
- **Colunas em página escaneada** (achados nos escaneados antigos):
  - página gigante (jornal aberto em duas páginas) é desenhada com menos de 300 dpi, mas as posições do OCR
    voltavam para pontos com 72/300 fixo: o texto ficava espremido no canto e as colunas não eram achadas. Agora a
    escala vem do tamanho real da imagem;
  - linhas do OCR de colunas vizinhas encostam (separadas só por um fio): qualquer vão entre dois trechos conta,
    com folga; pedaços do corredor quase no mesmo x (papel torto) viram um só, da primeira à última linha; um
    trecho só “atravessa” o corredor se passar dele mais de 1,5% da largura (`OCR_RIVER_SLACK`).
  - Medido (PADRÃO): olmOCR 54,1% → 54,2% (escaneados antigos 23,6 → 24,7; letra miúda 74,9 → 75,1; nenhum teste
    piorou, 7 melhoraram); opendataloader 0,8623 → 0,8633.
  - 40 dos 98 escaneados antigos são cartas manuscritas: o Tesseract não lê letra de mão (zero nas duas edições).
- **Riscado e alterações controladas** (pedido do dono, 10/12/2026):
  - HTML: `<strike>` e `style="text-decoration: line-through"` agora viram `~~ ~~` (antes o risco sumia);
  - Word (motor nativo): o texto **incluído** com “controlar alterações” (`w:ins`) sumia do resultado (“O prazo é de
    corridos.”); agora o parágrafo é lido pelo XML na ordem e entra o que o Word mostra com as alterações aceitas
    (o excluído fica de fora). Também entram campos de formulário dentro do parágrafo (`w:sdt`) e campos simples.
  - PDF digital (motor nativo): o riscado é um traço desenhado por cima das letras; `pdf.mark_struck` acha o traço
    fino no meio da altura da palavra (o sublinhado fica embaixo), todo em cima das palavras (linha de grade que
    passa por um rótulo não conta) e em letra ≥ 5 pt; vira `~~ ~~`, também dentro de tabela. Em 234 PDFs reais:
    só os riscados de verdade (documentos de teste do Docling). Medido: olmOCR e opendataloader iguais (nenhum teste
    mudou). `riscado.py` (núcleo do aviso: achar com a página, manter/tirar/fim/etiqueta/ignorar, um a um).
  - **Aviso de riscado** (faixa amarela, Simples e Completo): “N trechos riscados no original… O que fazer?” com
    manter riscado (padrão) / tirar / mover para o fim (com a página) / etiqueta para IA / texto comum e
    “Verificar um a um…” (página, trecho, escolha e “Ver no texto”). Não trava a conversão nem o lote; a escolha
    vale para o arquivo aberto e o padrão fica em Configurações › Saída › Texto riscado (`out/struck`, também no
    botão direito). **Usos diferentes, decisões diferentes:** o arquivo salvo segue a escolha da pessoa; “Copiar
    para IA” e o MCP levam o riscado como `[riscado no original: …]` (muitas IAs ignoram `~~`). Terminal:
    `--riscado manter|tirar|fim|etiqueta|ignorar`; `--json` traz `struck` (quantos, prováveis, trechos). Guia nos 3
    idiomas e skill para assistentes atualizados.
- **Formulário PDF preenchido** (motor nativo): o que foi digitado nos campos (AcroForm) não está no texto da
  página e sumia (“Nome do requerente:” sem o nome). `pdf.form_words` lê os campos (texto, lista, caixa marcada
  [x] / desmarcada [ ]; ocultos e botões de ação ficam de fora) e põe o valor na linha do rótulo (“Estado: SP”).
  Medido: olmOCR e opendataloader iguais (nenhum teste mudou).
- **Itens do original que pedem decisão** (pedido do dono, 10/12/2026): levantamento testado em cada motor —
  tarja preta (o texto escondido vazava), comentários (sumiam calados), alterações controladas (RTF e .doc
  misturavam o excluído com o novo), PDF salvo por cima (versões antigas dentro do arquivo), marca d'água e anexos
  embutidos (somem calados; aviso a fazer). Novos: `tarja.py`, `comentarios.py` (Word, PDF, Excel, PowerPoint,
  OpenDocument; fora/junto/rodapé/fim/etiqueta), `revisoes.py`, `decisoes.py`.
  - **Documento pendente e popup único** (pedido do dono): com alerta vermelho ou item amarelo sem decisão, o
    arquivo fica “⏳ pendente” na lista e nada é salvo, copiado ou exportado. Ao terminar (ou ao tentar salvar) abre
    o popup “Este documento pede decisões antes de ser entregue”, com o vermelho em cima e cada amarelo com a sua
    escolha (decisões diferentes para usos diferentes) e “Usar sempre esta escolha e não perguntar de novo”
    (`out/ask_<tipo>`, `out/tarja`, `out/comments`). No lote, o fim lista “Pendentes” à parte. Terminal e MCP seguem
    o padrão configurado e informam os itens. **Atualizado no mesmo dia (pedido do dono): os amarelos também param
    no terminal e no MCP.** Terminal com pessoa: pergunta item por item; sem pessoa (script/IA): não grava, código
    3, `pending_decisions` no `--json` e as opções `--tarja`, `--riscado`, `--comentarios`, `--conferi-alteracoes`.
    MCP (convert_document, convert_to_chunks, document_outline, read_section, search_document, save_markdown):
    `status: needs_decision` sem o texto; o assistente pergunta e chama de novo com `decisions={...}`. Manter o
    texto de tarja só na janela (um assistente nunca revela o que alguém tarjou).
  - Medido com tudo ligado: olmOCR 54,2% e opendataloader 0,8633 (iguais). A tarja achou 1 caso nos 1.403 PDFs:
    era letra clara sobre quadro escuro (legível) — agora texto de cor clara nunca conta como tarja.
  - **Marca d'água e anexos do PDF** (`marcas.py`): marca d'água (letra grande na diagonal, ou enorme e bem clara;
    tamanho pela caixa da letra girada) sumia calada → aviso, ou linha no topo “> Marca d'água no original: MINUTA”;
    anexos guardados dentro do PDF não eram avisados → aviso, ou converter cada um no fim (pasta temporária,
    nome limpo, só formatos que o Markinho lê, até 50 MB, anexo de anexo não). Os dois entram nas decisões
    pendentes (janela, `--marca-dagua`, `--anexos`, MCP). 0 alarmes falsos de marca d'água em 435 PDFs reais.
  - Teste de instância única instável: as janelas dos testes novos deixavam trabalho na fila de eventos; agora
    são destruídas de vez no fim (5 rodadas seguidas sem falha).
- **Letra miúda no OCR** (ideia do dono): a altura das palavras lidas diz o tamanho da letra; abaixo de 20 px o
  Tesseract relê a página ampliada (Lanczos, mesma proporção, até 2×) com realce suave de nitidez e fica a leitura
  mais confiante (`ocr.small_text_scale`, `upscale`, `scale_data`; `MARKINHO_OCR_UPSCALE=0` desliga). Medido:
  olmOCR e opendataloader iguais (nas páginas deles a letra já chega com 21–25 px); em página de baixa
  resolução, 99,0% → 99,4% (letra de 9 px) e 99,6% → 100% (11 px).
- **Amostra de 40 PDFs com tabelas e gráficos** (opendataloader-bench; 22 com tabela, 21 com gráfico — só 3 têm os
  dois; categorias tiradas da referência do próprio teste):
  - COMPLETA: 0,886 → **0,899** (texto 0,896 → 0,909; títulos 0,792 → 0,802; tabelas iguais 0,927). Nos mesmos 40,
    o opendataloader-hybrid (1º do ranking) tem **0,891**.
  - PADRÃO: 0,778 → **0,790** (tabelas 0,672 → 0,718). Nos 21 PDFs com tabela fora da amostra: 0,745 → 0,758.
    Nos 200: 0,860 → 0,862 (tabelas 0,727 → 0,755).

## Feito em 09/12/2026 — gráficos, sumário e tabelas (para encostar no opendataloader-hybrid)

- **Texto dos gráficos** (`figtext.py`, COMPLETA/Docling, opção `pdf_chart_text`): o Docling troca a figura por uma
  imagem e perde números, datas e rótulos que o PDF tem como texto. Agora só a área de cada figura é lida (sem OCR,
  sem modelo) e o texto vai logo depois da imagem; texto vertical dos eixos é desvirado (“9102/10” → “01/2019”).
- **Sumário em tabela** (`toc_as_text`): sumário que o Docling monta como tabela volta a ser linhas; tabela de
  dados (anos × valores) continua tabela.
- **Modelo de estrutura de tabelas** (`tablemodel.py`, PADRÃO e COMPLETA no leitor nativo, opção
  `pdf_table_model`): SLANet-plus da PaddlePaddle (Apache-2.0, ONNX, ~7,8 MB), sem pacote novo (usa o ONNX Runtime
  que já vem). Recorta só a tabela, roda em paralelo no grupo de trabalhadores (`perf.submit`) e só troca a tabela
  quando confia: palavras dentro das células, células com texto, nenhuma linha de texto da página partida entre
  linhas da tabela e sem inventar muito mais linhas que o leitor próprio. RapidTable descartado (pede
  `opencv_python`, que briga com o headless, e baixa modelos do modelscope).
- **Medições** (opendataloader-bench; avaliador deles, fora do repositório):
  - COMPLETA, 40 primeiros PDFs (sem tabelas): 0,933 → **0,944** (texto 0,934 → 0,948; títulos 0,927 → 0,947);
    nenhum piorou. Nos mesmos 40, o opendataloader-hybrid tem 0,936.
  - PADRÃO, amostra de 40 (20 com tabela): 0,865 → 0,871 (tabelas 0,792 → 0,820); conferido nos 21 PDFs com
    tabela que ficaram fora da amostra: 0,745 → 0,755 (tabelas 0,662 → 0,685).
  - PADRÃO, 200 PDFs: 0,860 → **0,863** (tabelas 0,727 → 0,752).
  - olmOCR-bench, leitor nativo, 40 PDFs: tabelas 48,0% → **52,0%**; várias colunas igual (53,0%).
  - olmOCR-bench, COMPLETA (Docling), 40 PDFs de várias colunas: 74,5% → 75,2%.
  - **Telemetria do ONNX Runtime 1.29** (envio à Microsoft ao importar) descoberta e desligada com
    `ORT_DISABLE_TELEMETRY=1` em `markinho/__init__.py` (ver SEGURANCA.md, 09/12/2026).
  - Ainda perde: tabela de texto muito comprido em que o modelo erra a divisa das linhas (doc. 88).

## Feito em 09/12/2026 — revisão da janela pelas regras de design da Apple

Revisão com o apple-design-skill (dickwu, MIT; usado só como revisor aqui, nada dele entra no repositório: as páginas
de regras são texto da Apple). Corrigido, nesta ordem:
- **Contraste**: azul, verde e cinza ≥ 4,5:1 sobre todos os fundos, contorno da área de soltar ≥ 3:1, nos dois modelos
  e temas (no Clássico escuro o botão de destaque passou a azul claro com texto/ícone escuro). Teste em test_aparencia.
- **Tela pequena**: largura mínima 1.084 → 846 px (Completo) e 896 → 730 px (Simples). `gui_simple.fit_to_page`: área
  com páginas ocupa só a página à mostra; no Simples estreito (< 1.000 px) os botões de ação viram ícones.
- Faixa de avisos amarela só com algo a revisar (`gui.review_tone`); neutra quando é só informação.
- Rótulos em maiúsculas de 7,5 → 9 pt; “1 documento pronto”, “1 página em…” (sem “(s)”).
- Sem repetições no Completo: nome e “Funciona sem internet” só no cabeçalho; menu lateral em Ações / Painéis / Ajustes.
- No Mac a barra de menus fica também no Simples (`gui.menu_bar_visible`); caixas de marcar com 22 px de altura.
- Mantido de propósito: escolha de tema claro/escuro dentro do programa (Windows/Linux), com “Automático” como padrão.

## Feito em 06/12/2026

- [x] **Aparência e acessibilidade** (juntado ao `main` em 06/12/2026, aprovado pelo dono):
      modelo **Central** (padrão, ideia visual do OSIRIS: menu lateral, faixa do alto, cartão do resultado, rodapé do
      lote) e **Clássico** (a janela de antes) como opção; tema claro/escuro/do sistema nos dois; fonte (do sistema,
      Atkinson Hyperlegible, OpenDyslexic, JetBrains Mono — OFL 1.1, sem alteração), **tamanho das letras** (80–200%)
      e **espaço entre as letras** (0–30%) para a janela inteira; troca fácil pelo botão **Aparência** do cabeçalho,
      Exibir › Aparência, painel Configurações e Ctrl+Alt+=/−. Todos os botões novos com nome para leitor de tela e
      Tab; faixas com resumo falado; estado de cada arquivo em palavras (não só cor). `appearance.py`, `gui_central.py`.
      Decidido: a SIL OFL 1.1 (fontes sem alteração) entrou na lista de licenças permitidas do CLAUDE.md.
- [x] **Leitor de PDF: experiência com o PDFium** (juntado ao `main` em 06/12/2026, opção A do dono):
      `pdfreader.open_pdf` com dois leitores atrás da mesma porta (`MARKINHO_PDF_READER=pdfium`; padrão pdfminer).
      Ganhos para os dois: leitura reaproveitada entre conversão, cobertura e alerta; figura desenhada uma vez por
      página; página do PDFium compartilhada (foto grande aberta uma vez). Acervo de 35 PDFs: 67 s → 35 s com
      resultado idêntico. O melhor do PDFium entrou no leitor de sempre: “(cid:N)” vira a letra quando o PDFium
      sabe (✓ ✗) e a ligadura árabe “لا” fica na ordem da linha. olmOCR-bench (5 categorias digitais, com
      `--limpar`): empate, PDFium +18 testes. Decidido: o pdfminer continua padrão; PDFium como opção.
- [x] **Velocidade da conversão** (06/12/2026, ideia da análise dos concorrentes): páginas por segundo no fim do
      lote (páginas ÷ tempo de relógio; em paralelo conta uma vez), na dica de cada arquivo da fila, no terminal,
      no `--json` (`pages_converted`, `pages_per_second`) e no relatório do lote (colunas Páginas e Páginas por
      segundo). Word/planilha/HTML não têm página fixa: não mostra. `report.page_count/speed_text`; `tests/test_velocidade.py`.
- [x] **Ajuda › Esquecer pastas e listas guardadas…** (`gui.forget_remembered`): apaga `dir/*`, `last_dir`,
      `out_dir` e, se a pessoa marcar, `anon/words` e `anon/list_file` (o .txt não é apagado). O Markinho nunca
      guardou lista de arquivos recentes nem nomes de documentos (conferido em 06/12/2026).
- [x] **Lista padrão da anonimização num .txt** (ideia do dono: “ontologia” por cliente/empresa): mesmo formato
      da lista (rótulos, `termo = substituto`, `#` comentário); `AnonOptions.list_file`, usada junto com a caixa
      (`anonymize.combined_words`, um `[NOME]` separa as duas). Na janela de opções: Escolher lista padrão… /
      Não usar / Salvar em arquivo… (só as entradas novas, `new_terms`) / Juntar à lista padrão (`merge_lists`,
      sem repetir, cópia `.bak`, gravação atômica). Arquivo sumido → aviso no resultado e só a caixa é usada.
      Leitura UTF-8 (com BOM) ou Windows-1252, até 2 MB (também no `--anonimizar-lista`). O relatório de erro não
      mostra o caminho nem a lista. Testes em `tests/test_listas_esquecer.py`.
- [x] **“Experimente com um exemplo”** na tela inicial (Simples e Completo): abre e converte um contrato fictício
      (`markinho/resources/exemplos/exemplo_{pt,en,es}.pdf`, gerados por `packaging/vitrine/amostra*.py`; CPF,
      e-mail, telefone e tabela inventados; sem alerta de IA). A cópia vai para a pasta temporária
      (`gui.sample_copy`), porque a pasta do programa pode ser só leitura; abrir de novo não duplica. A dica na
      barra de status fala só dos botões que existem em cada modo. Testes em `tests/test_exemplo.py`; guia ×3 e
      README atualizados. Entrada antiga e curta de “Acessibilidade” juntada à de “Aparência e acessibilidade”.

## Feito em 05/12/2026

- [x] **Nota de cobertura do texto** (`coverage.py`): quanto das palavras do original chegou ao Markdown, com a lista
      dos trechos que faltaram (página a página no PDF). Cabeçalhos/rodapés repetidos, números de página, carimbos e
      texto girado ficam fora da conta. Alerta abaixo de 97%. Ferramentas › Cobertura do texto; relatório do lote;
      `--json`; desligável (`--no-coverage`, ~0,2 s por página de PDF). Textos avisam que a nota não substitui a
      conferência do documento.
- [x] **Arquivo completo por padrão** (pedido do dono): `pdf_strip_headers` e `pdf_strip_stamps` agora começam
      **desligados**; os modos não mexem mais neles. Quem quiser tirar cabeçalhos/rodapés/números de página/carimbos
      liga nas opções do motor, no botão “Tirar repetidos e converter de novo” da janela da cobertura ou com
      `--limpar`; “Manter tudo e converter de novo” desfaz. Configurações antigas: `gui.migrate_clean_default`
      (uma vez). O que fica no resultado conta normal na nota (`coverage.kept`). Medições no olmOCR-bench
      (categoria cabeçalhos/rodapés) devem rodar com `--limpar`.
- [x] **MCP econômico** (`docnav.py`): `document_outline`, `read_section`, `search_document`; documento convertido
      uma vez e guardado; `anonymize=true` em todas as leituras e “Sempre anonimizar” na janela (o assistente não
      desliga). Medido: artigo de 19 p. 29 mil → 3,3 mil tokens. Feito também: (2) ligar com um clique
      (`mcp_clients.py`: Claude Desktop, Cursor, VS Code, Windsurf, Gemini CLI, Codex, LM Studio; comando do
      Claude Code). E (3): instruções universais AGENTS.md/GEMINI.md
      (bloco entre marcas; globais do Codex e Gemini CLI, pasta de projeto ou copiar) e o mesmo fluxo econômico no
      terminal (`--sumario`, `--secao`, `--buscar`). Locais dos arquivos conferidos na documentação em 05/12/2026;
      **falta o dono testar num computador com esses programas**. (4) **Manual para a IA** (`ai_manual.py`,
      `--manual-ia`, botão “Copiar manual para a IA”): gerado na hora; a IA **só explica** os passos (decidido em 05/12/2026:
      nenhuma IA mexe em arquivo; quem muda é o usuário); aparece como plano B nas mensagens de ligar. (5) **Nada entra no Markinho, só sai**: configuração selada,
      variáveis só restringem, pastas do Markinho bloqueadas, terminal só aceita pacote oficial, regra nos textos
      para IA. Quem atualizar de versão antiga vê o aviso uma vez e precisa salvar as pastas de novo.
      (6) **Nenhuma ordem de fora**: MCP sem `overwrite` (grava `nome (2)`), servidor ignora variáveis de modelos,
      canal da instância única com senha e confirmação, teste de documento hostil.
      (7) **Alerta de prompt injection** (`injection.py`): texto escondido (PDF — inclusive atrás de imagens —,
      Word, PowerPoint, Excel, ODT/ODS/ODP, HTML), frases pt/en/es, caracteres invisíveis; aviso na janela, `--json`
      e MCP; opção de tirar (desligada). 0 alarmes falsos em 143 documentos reais. (8) Reforço pela pesquisa
      (OWASP, PhantomLint, prompts escondidos em artigos, EchoLeak, base deepset): página desenhada, frases
      de ataques reais em 5 idiomas, disfarces, base64, links que levam dados. (9) **Com alerta, a conversão só
      segue com a autorização do usuário** (decidido em 05/12/2026): faixa vermelha com “Tirar os trechos” /
      “Ignorar todos os alertas” e “Ignorar este alerta” em cada um; num lote só param os arquivos com alerta e o fim mostra prontos × esperando; botão direito e
      pasta monitorada não gravam; terminal pergunta (sem terminal: código 3; `--com-alerta`); MCP só recebe o
      alerta. Textos dizem que não há garantia de pegar tudo e que pode haver alarme falso. Depois: API interna (localhost) só se houver pedido.

## Decidido / feito em 13/11/2026

- [x] **Assinatura digital** dos instaladores: **não** (sem custo). Avisos do Windows (SmartScreen:
      “Mais informações” > “Executar assim mesmo”) e do macOS (botão direito > Abrir) documentados.
- [x] **Docling em PDF** testado (texto, tabelas, escaneado); OCR do Docling agora usa o Tesseract.
- [x] **Licenças dos modelos do Docling** conferidas: Apache-2.0, CDLA-Permissive-2.0, MIT
      (texto da CDLA em `licenses/`).
- [x] **Documentos reais**: 164 arquivos do acervo de testes do Docling → 163 convertidos (o outro é
      PDF com senha, com mensagem clara). Corrigidos: controles de conteúdo e caixas de texto no
      DOCX, EPUB, forma desconhecida no PPTX; tentativa automática com outro motor.
- [x] **MCP com assistente real**: testado com o Claude Code (listar, converter, acesso negado fora
      das pastas). Claude Desktop, Cursor e VS Code usam o mesmo protocolo.
- [x] **Comparar com o original** e ver arquivo exportado dentro do programa.
- [x] **Modos** Rápido / Equilibrado / Máxima qualidade e conversões simultâneas.
- [x] **OCR**: só português e inglês em todas as edições.
- [x] **OCR melhorado** (14/11/2026): imagem tratada antes (cinza, contraste, endireitar, girar página
      de lado/invertida) e modelos *best* no modo Máxima qualidade (Windows PADRÃO/COMPLETA; +~25 MB).
      Os modelos best não puderam ser baixados no ambiente de nuvem: confirmar no build do Windows.

## Mais tarde

- [x] **Velocidade** (medição de 04/12/2026, 4 núcleos a 2,3 GHz): PDF digital
      0,06–0,36 s/pág (70% nas bibliotecas pdfminer/pdfplumber, só 3–4% no código do Markinho → fast-anything não
      ajuda). Feito: **OCR com várias páginas ao mesmo tempo** (`perf.py`, grupo único; só Tesseract 15,1 → 6,8 s
      em 4 páginas, automático 31,8 → 23,5 s; texto idêntico) e **janela abre sem executar o Pandoc** (eram 9
      execuções; 0,96 → 0,16 s aqui; no Windows recém-instalado o antivírus examinava cada uma).
- [x] **Ajustes do PP-OCR testados (04/12/2026), nenhum entra:** lotes de leitura maiores (16/32) ficam 2× mais
      lentos; lote de 1 linha = mesmo tempo (alternando as versões, medianas 5,19 × 5,16 s/pág; um ganho de 24% visto
      antes era variação da máquina); dividir os núcleos entre vários PP-OCR fica mais lento; reduzir a página para
      achar as linhas (1600 px) ganha ~15% mas perde 1 teste de letra miúda no olmOCR-bench (74,0 → 73,8%).
      O PP-OCR já usa todos os núcleos: o ganho que sobra é não ler a página limpa duas vezes (item 2 abaixo).
- [x] **Uso do computador ajustável** (04/12/2026): Configurações › Opções avançadas › Desempenho › Econômico
      (metade dos núcleos, 1 arquivo), Equilibrado (núcleos − 1, até 4 arquivos), Máximo (todos), Personalizado;
      vale na janela, no botão direito (perfil salvo) e no terminal (`--nucleos N`). Guia (F1) explica.
- [x] **`--json` no terminal** (01/12/2026): resumo único em JSON para assistentes de IA (arquivos, saída,
      avisos, páginas a revisar, erros, anonimização, skill), códigos de saída 0/1/2, `--engines --json`; a skill
      ensina a usar. Ideia do CLI-Anything (HKUDS), código próprio (`cli_json.py`).
- [x] **Auditoria visual com o unslop** (01/12/2026, aprovada pelo dono): ícones Lucide (ISC/MIT) no lugar de
      emojis, selo offline só no cabeçalho, Completo sem repetições, etapas sem caixa azul, menos negrito,
      Visualização como folha de papel. Commit d64b107.
- [x] **Revisar os textos** (01/12/2026; ideias do stop-slop / no-ai-slop adaptadas ao português, sem copiar):
      README (topo reescrito: sem “Por que isso importa”, “não só prometido”, “com honestidade”, travessões
      40→26, Docling sem “entende como uma pessoa”), guia pt/en/es (abertura, pergunta-título, final de
      efeito), CONTRIBUTING e duas telas com “!”. Falta, quando houver: a vitrine.
- [x] **Textos de privacidade com cautela jurídica** (05/12/2026): em vez de “nada sai do computador”, os textos
      públicos dizem “não precisa acessar nada fora do computador” / “funciona sem internet” / “não tem função de
      envio de documentos”; privacidade e termos de uso explicam o que fica fora do controle do Markinho (pastas
      sincronizadas com a nuvem, backup, antivírus, e-mail, IA on-line). Selo da janela: “Funciona sem internet”.
      Vitrine ganhou “Você no controle”, “No seu idioma” e “Lotes, todos de uma vez”.
- [x] **Vitrine feita** (04/12/2026): README em inglês com aviso e versão em português abaixo; animações e telas
      reais en/pt/es (`packaging/vitrine/`: amostra*.py, telas.py, gif.py); `docs/img/social_preview.png`; site
      estático en/pt/es em `docs/` gerado por `packaging/vitrine/site.py` (rode de novo após mudar textos).
      **Feito pelo dono em 05/12/2026:** Pages ligado (main, /docs) e descrição nova (“works offline”).
      **Falta o dono, no computador:** na página do repositório, engrenagem ao lado de “About” → marcar “Use your
      GitHub Pages website” → Save changes (o link do site está só no perfil); tópicos; enviar a prévia social
      (Settings > General > Social preview, `docs/img/social_preview.png`); Search Console — passo a passo e textos de divulgação em
      `packaging/vitrine/divulgacao.md`. Depois da 1ª Release: Microsoft Store (grátis p/ pessoa física),
      pedido à SignPath Foundation (assinatura grátis p/ código aberto) e winget.
      **Microsoft Store: só por pacote MSIX** (a loja assina de graça); .exe/.msi exigem certificado pago (regra 4).
      Falta: dono criar a conta e reservar o nome “Markinho” no Partner Center e passar os dados de “Product
      identity” (Name, Publisher CN=…, PublisherDisplayName) → gerar o .msix no GitHub Actions (makeappx, saída
      “onedir” do PyInstaller). No MSIX o registro do Windows é isolado: o botão direito (winshell.py/HKCU) precisa
      virar extensão do manifesto; conferir também pacotes extras e pastas de dados.
- [x] ~~Vitrine da página do GitHub~~ (pedido em 29/11/2026; registro original): banner com o logo
      (a partir de `packaging/icons/markinho.svg`), prints da janela (Simples, Completo, Ver original ao lado; só
      com arquivos de `exemplos/`), selos (licença, sistemas, 100% offline) e README com vitrine no topo;
      imagem 1280×640 para **Settings › General › Social preview** (o dono envia); GIF curto gravado pelo dono
      (ex.: ScreenToGif); depois, se quiser, site no GitHub Pages. Mostrar as imagens para aprovação antes.
      **Ferramentas para a vitrine** (avaliadas em 03/12/2026; só ferramentas de trabalho, nada vai para o programa):
      `fatihaydost/brand-identity-skill` (MIT) no modo **paleta e regras para o logo existente** ou crítica da
      identidade (sem trocar o “MD”), para banner e imagem de compartilhamento; baixa fontes do Google Fonts (OFL).
      `oil-oil/oil-ui` (só a versão aberta; a “Pro” é paga) **apenas se** fizermos um site no GitHub Pages: compara 3
      direções visuais. Descartados: stageshow (telas de produto inventadas; usar prints/GIF reais),
      dimensional-drawing e emil-design-eng (feitos para web/React, não se aplicam ao Qt).
      Também para a vitrine/site (avaliados em 03/12/2026, artigo da Snyk sobre skills de UI/UX):
      `nextlevelbuilder/ui-ux-pro-max-skill` (MIT) para **paleta e pares de fontes**, e `anthropics/skills`
      › `frontend-design` para a **direção visual** de um site. Descartados para o programa: Vercel
      web-design-guidelines, React best practices, composition patterns e React Native (web/React), Bencium (web;
      repetiria o unslop) e AccessLint (só páginas web; a acessibilidade do Markinho pede teste com leitor de tela —
      NVDA no Windows, VoiceOver no Mac — e navegação só pelo teclado).
- [x] **Descrição “About” do repositório** atualizada pelo dono (29/11/2026): só PADRÃO e COMPLETA.
- [x] **Críticas e sugestões** (29/11/2026): Ajuda > Críticas e sugestões… (GitHub com formulário guiado e
      versão/edição/sistema preenchidos, ou e-mail **markinhoconverter@gmail.com**); contato nas boas-vindas
      dos modos Simples e Completo e no Assistente inicial; formulários `.github/ISSUE_TEMPLATE` revistos;
      seção no Guia (3 idiomas) e no README. Falta só o **GitHub Sponsors** (item abaixo), quando aprovado.
- [x] **Ideias de usabilidade inspiradas na SoMark** (todas implementadas em 27/11/2026) (27/11/2026; só ideias, sem código nem o modelo OXR, cuja
      licença tem restrição comercial; se alguma entrar, registrar a SoMark em `INSPIRED_BY`):
      1. Selo fixo “🔒 Offline: seus documentos não saíram do computador” na barra de status (pequeno; v3.0).
      2. Painel “Sumário” clicável com os títulos do documento convertido (médio; v3.0 ou 3.1).
      3. Texto aparecendo enquanto converte PDFs grandes, página a página (médio; v3.1).
      4. Código colorido na aba Visualização, com biblioteca de licença livre (pequeno; v3.0).
      5. “Ler esta imagem como…” texto/tabela/código ao converter fotos e prints (médio; v3.1).
      6. Ferramentas > Comparar duas versões de um documento (grande; depois).
- [x] **Espaço de arquivos do GitHub esgotado** (26/11/2026): em repositório privado são 500 MB para os
      instaladores gerados (“Artifact storage quota has been hit”). Arquivos agora ficam guardados só 2 dias.
      Se acontecer de novo: apagar artefatos antigos (Actions > execução > Artifacts > lixeira; o GitHub
      leva algumas horas para recalcular) ou tornar o repositório público (sem esse limite).
- [x] **UX níveis A e B** (26/11/2026): menus Arquivo/Exibir, barra enxuta (Adicionar com menu, Converter e
      Salvar em destaque azul, ícones próprios, botões secundários só com ícone em janela estreita),
      cabeçalho só com o nome do arquivo e números em pt-BR, painel em “Principal” + “Opções avançadas”
      (fechadas), correção de caracteres resumida, painel começa fechado em telas < 1280 px, textos sem jargão.
- [x] **UX nível C** (feito em 27/11/2026): tela vazia acolhedora com área grande para soltar arquivos, barra de etapas
      (Adicionar → Converter → Salvar), aba Visualização como inicial no modo simples.
- [x] **Benchmark de qualidade** dos motores: feito com o olmOCR-bench em 27/11/2026 (ver “Teste público” acima).
- [x] `CLAUDE.md` criado: memória do projeto lida em toda sessão nova.
- [x] **Exportar como skill para IA** (27/11/2026; ideia do book-to-skill, código próprio): `skillpack.py`,
      Ferramentas > Exportar como skill para IA e `--skill` no terminal. Capítulos pelos títulos (nível 1, senão
      2/3), capítulos grandes redivididos (~6 mil tokens), trechos minúsculos juntados ao vizinho; SKILL.md com
      nome/descrição (formato Agent Skills), instruções e índice; pasta, .zip ou ~/.claude/skills.
      Depois, se pedirem: ferramenta no servidor MCP; glossário/resumo por capítulo com o Ollama local (opcional).

## Feito em 13–14/12/2026 — Tesseract de tipografia antiga e datilografia: medido e descartado

- Treino no Kaggle (só processador, ~9 h): fontes de época e de máquina de escrever (OFL/Apache) sobre livros do Projeto
  Gutenberg (autor morto até 1950) + artigos modernos CC BY. CER nas linhas de teste (por → por_tipografia): impresso
  antigo 7,75 → 4,46 · datilografia 8,68 → 5,84 · moderno sujo 1,38 → 1,01 · moderno limpo 0,11 → 0,10.
- **olmOCR-bench, só Tesseract** (com `tesseract-ocr-por`; sem ele base e novo saem idênticos): old_scans 21,48% → 20,91% (−0,57);
  long_tiny_text 66,74% → 66,97% (+0,23). A regra pedia ≥ +2 pontos nos escaneados antigos: **modelo descartado**
  (`por_tipografia_int` não foi medido). Lição: o ganho em linhas desenhadas por nós não vale nos escaneados reais do benchmark
  (letra de época sintética ≠ papel real; boa parte dos escaneados antigos do benchmark é manuscrita).
- Preparo adaptativo da imagem (olmOCR-bench old_scans, 98 páginas): sem ganho; ver PENDENCIAS.md (“OCR adaptativo”).

## Feito em 14/12/2026 — Kraken 7.3 + PP-OCRv6 `medium` medido em old_scans (só medição; nada entrou no programa)

- Indicação de uma pesquisa feita pelo dono. Verificado: Kraken 7.3 (Apache-2.0) e pesos `medium` (63,8 MB, Apache-2.0, soma
  MD5 conferida) existem no Zenodo (registro 21788410). Zero-shot, página inteira (`segment -bl ocr`), 98 páginas de old_scans:
  **139/526 = 26,4%** contra 113/526 = 21,5% do Tesseract do Markinho (present 59 × 39, order 33 × 15, absent 47 × 59).
  A nota do pipeline completo do Markinho com PP-OCR já ficava em 23,6–26,4%: o ganho sobre o Tesseract é real (+4,9 pontos),
  mas não passa do que já temos com PP-OCR.
- Custo: ambiente de 5,8 GB (PyTorch inteiro; torch, torchvision, lightning, coremltools, htrmopo), 35–144 s por página em 4 núcleos.
- **Bloqueio de licença (regra 1):** o cartão do modelo lista no treino o IAM (só pesquisa, não comercial) e conjuntos privados
  de proveniência desconhecida. Os pesos são Apache-2.0, a origem dos dados não está limpa: não entra no Markinho nem no
  instalador sem decisão do dono (e parecer jurídico). Seria preciso retreinar só com dados CC-BY/CC0 (HTR-United: iForal,
  Portuguese Handwriting 16th-19th c., FONDUE) — arquitetura e treino pelo próprio Kraken, em CPU, 16 M de parâmetros.


## Feito em 20/12/2026 — retreinar o Kraken só com dados livres: levantamento (nada treinado)

- Catálogo do HTR-United (clone raso, só leitura): dos conjuntos em português só dois têm licença CC-BY simples (sem “-SA”/“-NC”):
  **iForal** (forais medievais, 1217–1491, latim/português) e **FONDUE-MLT-CAT** (por/fra/ita, 1818–1972). Os de espanhol, catalão e
  italiano são quase todos CC-BY-SA (a regra 1 evita herdar a condição “compartilhar igual”). Nenhum cobre o que o old_scans mede
  (cartas datilografadas/manuscritas da Biblioteca do Congresso).
- Retreinar resolveria só a licença dos dados. Continuariam o ambiente de 5,8 GB (PyTorch) e 35–144 s por página, e o ganho (+4,9
  pontos sobre o Tesseract) já é alcançado pelo PP-OCR que temos. **Recomendação: não retreinar.** Decisão do dono pendente.

## 25/12/2026 — Ferramentas de PDF: Camadas 1 e 2 (ideias do Rato de Biblioteca, nada do código deles)

- OCR sem refazer a imagem (texto do Tesseract por cima do escaneado original; páginas girada/recortada testadas), em paralelo.
  Medido (80 páginas densas, 4 núcleos): 1 trabalhador 186 s, 4 trabalhadores 60 s; memória de pico ≈ 430–470 MB; livro de
  200 páginas/96 MB: ≈ 530 MB. A memória cresce com o tamanho do arquivo (o pypdf segura o documento): não prometer menos.
- PDF assinado: recusado por padrão (`--permitir-assinado` / caixa na janela); só olha a estrutura, não valida certificado.
- Compactar: só troca imagem que ganha ≥10%; sem ganho ou já cabendo no teto = nenhuma cópia; 1 MB = 1.000.000 bytes; cinza
  opcional; a cópia é conferida contra o original (páginas, tamanhos, texto) antes de entregar.
- Nome ABNT: NFC, nomes reservados, limite de 255 bytes e de caminho com aviso, `[ca. 1995]`, nome em lote, histórico e
  `markinho pdf desfazer`. Senha só na memória (a cópia mantém a proteção; no OCR a cifra entra num segundo passo, porque
  cifrar durante a fusão perdia o texto), aviso de PDF/A, checagem de espaço em disco. Perfis de compactação (`--perfil`).
- Opção `pdf_page_markers_visible` (`*[página N]*` junto do comentário invisível). Camada 3 não foi aprovada: fica fora.

## 28/12/2026 — Ideias dos usuários (Hacker News) e teste de estrutura de PDF

- Lidas 7 discussões do Hacker News (o Reddit é bloqueado no ambiente; o espelho redlib não existe mais). Queixas: ordem de
  leitura/rodapé, tabelas, 100% de acerto com conferência manual, texto engolido como imagem, títulos errados em escaneado,
  dados que não podem ir para a nuvem.
- `tests/bench_pdf_estrutura/` (gerar + medir + LEIA-ME): duas colunas, cabeçalho/rodapé, tabelas, recibo, escaneado, livro.
  **Defeito achado e corrigido:** `ocr.enhance` apagava página com pouca tinta (recibo/formulário). Resultados na página
  “Qualidade medida” do site (com o aviso de que os PDFs são nossos).
- OCR de página escaneada passa a ser desenhado **suavizado** (`antialias=True` em `pdf.py`): “mês” saía “més” em escaneado de
  200 dpi. Medido no olmOCR-bench sem a limpeza: letra miúda 66,3% → 70,4% (nenhuma página pior), escaneado antigo 21,3% → 20,7%.
  Repetido com os modelos “best” do Tesseract e a limpeza ligada: letra miúda 65,8% → 70,6% (5 páginas melhores, 1 pior),
  escaneado antigo 22,1% → 21,1% (3 melhores, 8 piores): mesmo padrão, o saldo segue positivo (+16 verificações).
  olmOCR-bench completo em 30/12/2026 (sem IA de layout, sem fórmulas, sem PP-OCR/modelo de tabelas neste ambiente):
  cabeçalhos 78,6%, colunas 60,1%, tabelas 50,0% — dentro de 1 ponto do site. Letra miúda e escaneados ficam abaixo do site só
  porque o PP-OCR não está aqui; **não atualizei a página** (os números do site continuam os de 10/12/2026, medidos no ambiente completo).
- **Saúde do código (02/01/2027)**: pyflakes, vulture (60%), ruff (bugs), bandit, cobertura, chaves de tradução, módulos sem uso, links locais
  e dependências. Nada quebrado: só alarmes já conhecidos. Cobertura 87% (ppocr 42%, quick 54% — testado em subprocesso —, engines 55%);
  `exporter.py` em 89% (ramos de motor PDF do Pandoc e reserva do Qt). Bandit: só B314 (XML do ElementTree), risco já testado em
  `SEGURANCA.md` (21/12/2026). Corrigido: U+200B escrito solto em `textfix.py` (agora `\u200b`) e um import sobrando num teste.
- **Revisão de código (02/01/2027, skill code-review, nível alto)** em pdfreader, watch, postprocess e report. Corrigidos (testes em
  `tests/test_revisao_de_codigo.py`): comentário `<!-- -->` no meio da linha colava a linha seguinte (perfil “para IA”); texto com
  “MKMATH7X”/“MKNOTE9X” quebrava o perfil mdformat (marcadores agora levam uma senha por chamada); CSV do lote podia virar
  fórmula no Excel (nome de arquivo começando com `=`, `+`, `-`, `@`); o relatório travava com milhares de `<!--` abertos
  (`metrics` usa `strip_comments` e a regra de tabela sem `\s`); título “Documentação…”/“Relatório 2023/2024” era descartado como
  genérico; texto começando com `---` (slides) perdia tudo até o 2º `---` (agora só é cabeçalho se for YAML); pasta monitorada:
  subpasta nova criada com o programa fechado era ignorada, `start()` varria a pasta uma vez por arquivo e desligar não esvaziava a
  fila; dois perfis de saída sem tradução. `pdfreader.py`: nada encontrado.
- **Ideias do Calibre-Web-Automated (02/01/2027; GPL, só ideias, creditado em `INSPIRED_BY`)**: (1) pasta monitorada com **subpastas**
  (opção em Pasta monitorada; cada subpasta sai separada, inclusive na pasta de saída; não entra em `_assets`, pastas ocultas, links
  de pasta nem na própria pasta de saída; até 6 níveis); (2) caixa **“Só os que pedem conferência”** na lista de arquivos (erro,
  aviso, decisão pendente ou páginas a revisar). Fica no `IDEIAS.md`: avisar documento repetido na pasta monitorada.
- **PDF grande mais rápido (01/01/2027)**: o perfil do livro do Proust (378 páginas densas) mostrou que cada página era lida 4 vezes
  (conversão, cobertura, alerta de injeção e mais uma) e o cache de leitura (`pdfreader`) guardava só 400 mil letras, umas 40 páginas.
  Agora as letras ficam em colunas compactas (`_pack_chars`, ~130 bytes por letra, contra ~1,4 KB do dicionário) e o teto é de 4 milhões
  de letras. Proust: 531 s → 284 s, pico 986 → 962 MB; saída idêntica (mesmo hash no Dom Casmurro e no Moby Dick). Ganho menor em PDF leve.
- Site: seção **“Qual arquivo baixar?”** na página inicial (pt, en e es): cada instalador com a quem serve (antes só o README
  tinha isso; o site só levava à página de Releases).
- **Desinstalar demorava muito** (relato do dono, 01/01/2027, versão antiga COMPLETA). Causa provável: o desinstalador do Inno apaga
  arquivo por arquivo e o programa tem dezenas de milhares (PyTorch + Docling). Medido no wheel do PyTorch para Windows: 12.489
  arquivos, **9.597 (77%) em `torch/include`** (cabeçalhos C++ que o programa nunca abre). Feito: (1) `UNUSED_FILES` no `markinho.spec`
  tira `torch/include/` e `torch/lib/*.lib` do instalador; (2) o desinstalador apaga `_internal` e `models` de uma vez com `rd /s /q`
  (`ApagarPastaRapido` em `markinho.iss`, só no passo de desinstalar). **Não medido** (Inno só roda no Windows): o dono cronometra a
  desinstalação da próxima versão. O desinstalador já instalado é o da época e não muda.
  (3) `.msi`: `make_wxs.py` passou de um componente por arquivo para **um por pasta** (o Windows Installer gasta tempo por
  componente, ao instalar e ao desinstalar; GUID estável por pasta; teste em `tests/test_wxs.py`). Também não medido: o WiX só roda no
  Windows. Deb, AppImage e dmg não têm desinstalador nosso a acelerar (dpkg apaga por lista; AppImage é um arquivo; dmg é arrastar).
- **Títulos sem salto de nível** (`postprocess.normalize_heading_levels`, em todo `finalize`): h1→h4 vira h1→h2, mantendo o
  aninhamento (EPUB do Dom Casmurro usa h1, h2, h4, h5). Testado em livros do Gutenberg (PDF de até 1.084 págs., EPUB, HTML):
  cobertura 99,9–100%, ~1 GB de pico, 0,12–0,38 s por página.
- Novo formato de exportação **JSON — só as tabelas** (`tables.write_json`): cabeçalho, linhas, página e mesclagens.
- A coluna “Páginas a revisar” do relatório do lote já existia (OCR fraco, trecho não inteligível): serve de nota de confiança.

