# Pendências do Markinho

Lista viva do que falta. Atualize ao concluir cada item. (Revisada em 15/11/2026.)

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
- [ ] **Busca opcional**: variação de som “Marquinho” nas classes 9 e 42.
- [ ] **Registro da marca “Markinho” no INPI** (opcional; tem taxa, com desconto para pessoa física
      e microempresa). O subtítulo “Conversor Markdown” é descritivo e não se registra.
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
- [ ] **Revisão jurídica dos avisos** (16/11/2026): o aviso “O Markinho não se responsabiliza…” da
      anonimização (janela, painel, termos de uso do instalador, PRIVACIDADE.md) e o “como está” dos
      termos; sem venda, o risco é menor, mas vale (opcional) um advogado revisar antes de divulgar.
      Também revisar PRIVACIDADE.md (LGPD).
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
- [ ] **Instaladores: falta** terminar o teste no computador do dono (Windows) e, se possível, num Mac de verdade.
      PADRÃO e COMPLETA (Windows e Linux) geradas sem erros em 29/11/2026 (execução 46304505800).
      **macOS gerado em 02/12/2026** (execução 46773109132): PADRÃO e COMPLETA, Apple (arm64) e Intel, com os 4
      testes do Actions aprovados (assinatura, abre, converte, OCR). Falta testar num Mac de verdade.
      Antes disso, várias rodadas ficaram sem máquina Mac no GitHub (falta de capacidade, não erro do Markinho).
      Histórico: o macOS nunca tinha sido gerado (todas as rodadas o deixaram de fora). Preparado em 01/12/2026: modelos da COMPLETA
      em `Markinho.app/Contents/Resources/models` (na pasta MacOS estragariam a assinatura → “app danificado”),
      nova assinatura local depois de embutir, e teste automático no Actions (assinatura, --version, --engines,
      exportar PDF, PP-OCR). Rodar: Actions > Instaladores > Run workflow > Sistemas: `macos`.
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
- [ ] **Ao lançar:** tirar do topo do README o aviso “Versão em preparação”.
- [ ] **Publicar a versão** (tag `v3.0.0` → Releases; a release já sai com `SHA256SUMS.txt`): depois de testar os instaladores e
      decidir a licença.
- [x] **Auditoria de segurança focada + verificação das bibliotecas** (14/11/2026): pip-audit sem falhas
      nas versões dos instaladores (mínimos elevados: pypdf, Pillow, soupsieve, opentelemetry); corrigidos
      ZIP-bomba, página de PDF gigante, extensão de imagem, listagem e exportação do MCP, downloads e
      scripts na exportação, 3 regex que travavam com texto preparado, Ollama só local, ações do GitHub
      fixadas por SHA, permissões mínimas e campos do Run workflow validados.
      COMPLETA (15/11): 213 pacotes auditados (Docling, PyTorch, Transformers, ONNX, RapidOCR, MarkItDown)
      sem falhas; Docling em modo offline quando os modelos estão no computador e sem serviços remotos.
      Riscos aceitos: appimagetool (versão “continuous”) e pacotes do Chocolatey sem versão fixa no CI.
- [ ] **Auditoria completa** com a skill da Cloudflare — opcional, antes do lançamento.
      https://github.com/cloudflare/security-audit-skill — focar em: servidor MCP (injeção de
      instruções vinda de documentos), arquivos maliciosos (ZIP-bomba, imagens gigantes, XML do
      EPUB, expressões regulares lentas), HTML exportado com `<script>`, cadeia de suprimentos do
      GitHub Actions. É a operação mais cara: muitos agentes.

## Feito em 07–08/12/2026

- [x] **Limpeza com vulture + pyflakes** (07/12): 10 funções sem uso, variáveis mortas e importações esquecidas
      removidas; ferramentas só de desenvolvimento (MIT). Alarmes falsos conhecidos anotados no CLAUDE.md.
- [x] **Botão direito com vários arquivos** (07/12): duas instâncias gravavam a senha do canal no mesmo temporário e uma
      parava (um arquivo ficava sem converter). Achado pelo GitHub Actions (falha intermitente); corrigido e testado.
- [x] **Nada do nome antigo** (07–08/12): pasta de trabalho renomeada para `markinho`, endereço do GitHub atualizado,
      configurações, temporários, registros de sessões e uma cópia antiga de modelos (1,3 GB) apagados; histórico
      antigo (bundle) apagado de vez a pedido do dono. Nenhum arquivo do projeto cita o nome antigo.
- [x] **opendataloader-bench** (teste público, 200 PDFs, Apache-2.0; local, nada no repositório). Melhorias medidas
      nos dois testes (OpenDataLoader + olmOCR-bench) antes de juntar, todas no `main`:
      - “3�4” → “314”: letra que o pdfminer não sabe vem do PDFium (`pdfreader._improve`).
      - **Títulos**: negrito “-Medi” das fontes Nimbus, rótulo curto com “:”, título numerado colado no parágrafo;
        linha de algoritmo (“6: end while”) não vira título. Títulos 0,699 → 0,770.
      - **Tabelas**: só réguas horizontais (estilo artigo) viram tabela (`pdf.ruled_tables`); arrumação das tabelas
        desenhadas (`pdf.tidy_rows`: coluna partida, cabeçalho em várias linhas, colunas vazias); “μ” dobrado pelo
        Word (`𝜇𝜇L` → `𝜇L`). Tabelas 0,634 → 0,727.
      - Nota geral do nativo: **0,835 → 0,860**; olmOCR-bench 51,0% → 51,4% (tabelas 46,3% → 49,1%).
- [x] **Protocolo de conferência — passo 1 (medição)**: legenda “Tabela N” sem tabela pega 4 de 7 tabelas perdidas com
      3 alarmes em 158; títulos perdidos e ordem das palavras acertam ~2× o acaso. Base do modo híbrido.
- [x] **Ranking (opendataloader-bench, 08/12)**: COMPLETA “Máxima qualidade” (Docling + nossos acréscimos) **0,905**
      = 2º geral (1º: OpenDataLoader híbrido 0,907; empate técnico); Docling publicado 0,882; AnyDoc 0,867; Marker
      0,861; nativo 0,860. Perdemos para o 1º em ordem de leitura (−0,015) e tabelas (−0,016); ganhamos em títulos
      (+0,031). Teto “melhor motor por documento” 0,930. Tirar o “# nome do arquivo” piora (0,832): fica.
- [ ] **Modo híbrido** (ramo `hibrido`, esperando o olmOCR-bench): o nativo pede ajuda só nas páginas difíceis
      (`markinho/hibrido.py`). Ajudante = **Docling** na COMPLETA (tabela, legenda sem tabela, ordem das palavras ruim)
      e **AnyDoc** na PADRÃO (só páginas com tabela); a página do ajudante só entra se trouxer as palavras do original
      pelo menos tão bem (“ACK”); sumário fica com o nativo; sem o “# nome do arquivo” quando a página refeita traz
      títulos. Opção `pdf_hybrid` (ligada no Equilibrado; desligada no Rápido; `MARKINHO_HYBRID=0` desliga,
      `=anydoc` força o AnyDoc). Medido: PADRÃO **0,873** (~47 s/200 pág.), COMPLETA **0,879** (~5 min) — simulação
      previa ~0,895; os que pioram são páginas em que a tabela do nativo já era melhor (dois critérios testados para
      separar, nenhum ajudou). Devolver ao nativo as páginas em que o Docling perde palavras piora o Máxima qualidade
      (0,889–0,900): descartado.
- [ ] **Hardware** (ramo `placa-video`): Configurações › Desempenho mostra a placa de vídeo e se é usada
      (`perf.gpu_info`/`gpu_text`; só lê /sys, /proc e o registro do Windows; também no relatório de erro); o
      “Uso do computador” passa a limitar também a IA de layout (`perf.ai_threads` → acelerador do Docling;
      conferido: com 1 núcleo as fórmulas saem iguais). O instalador segue só com processador (bibliotecas NVIDIA:
      licença não permissiva). Ideias: pacote “Aceleração por placa de vídeo” (conferir a licença antes), escolha
      “usar placa: auto/sim/não”, aviso de pouca memória.
- [ ] **Tabelas do Docling** (em teste): o 1º lugar usa o modo rápido do TableFormer e acerta tabelas que erramos
      (ex.: cabeçalho grudado nos dados). Testando modo rápido e sem “cell matching” nas 42 páginas com tabela.
- [ ] **Depois**: ordem de leitura (ideia XY-Cut++, só a ideia); OCR de tabela que é imagem dentro do PDF (2 das
      tabelas perdidas); juiz treinado “melhor motor por página” (teto 0,930; treinar com outros documentos, nunca
      com os testes); refazer **toda a documentação e a vitrine** com os números novos (mensagem: qualidade de
      primeira linha, sem internet e sem programar — não usar “1º sem internet”, quase todos da tabela também rodam
      localmente). AnyDoc 0.2.5 já saiu (usamos 0.2.4).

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

- [ ] **Aparência e acessibilidade — o que falta** (a parte principal foi feita em 06/12/2026: modelos Central e
      Clássico, tamanho e espaço das letras, fontes livres, nomes para leitor de tela no modelo Central):
      1. **Testar com o NVDA/Narrador num Windows de verdade** (só o dono consegue) e conferir o uso só pelo teclado.
      2. Nomes para leitor de tela também nos botões só com ícone do modelo **Clássico** e nas janelas antigas.
      3. **Tema alto contraste** (revisar cores próprias: faixa vermelha do alerta, marca amarela, selos).
      Divulgar como “tem opções de acessibilidade”, nunca “é acessível” sem confirmação de quem usa leitor de tela.
- [ ] **Depois da 1ª versão — ideias da análise dos concorrentes (06/12/2026)**, nesta ordem (custo em trabalho;
      nenhum custa dinheiro). Referência medida/publicada: Marker 2 só processador 24 pág/s com 44%; Docling ~50%;
      LiteParse 1.700 pág/s com ~22%; líderes 76–86% com placa de vídeo. Markinho PADRÃO 53%, ~2 pág/s.
      1. **Posição de cada trecho** (só com o que temos, ~1–2 dias): página + caixa de cada bloco no JSON para IA
         (chunker) e no MCP/docnav, para a IA citar “pág. 3, 2º parágrafo”. O motor do PDF já tem a posição das palavras.
      2. **Página difícil vai para o motor pesado** (COMPLETA, ~2–3 dias + benchmark): converte rápido e manda ao
         Docling só as páginas com cobertura baixa, tabela ou escaneadas (usa `review_pages`/cobertura). Medir no olmOCR-bench.
      3. **Pacote “Leitura por IA”** (agregar, junto com o 2): Granite-Docling 258M (IBM, Apache 2.0; o Docling já
         sabe usar) só nas páginas difíceis. Pacote de ~0,5–1 GB nas Releases, com SHA-256; só COMPLETA (na PADRÃO
         traria o PyTorch). **Antes**: conferir licença da árvore e medir s/página num PC comum. PaddleOCR-VL
         (Apache) descartado: traz outro motor de IA (PaddlePaddle).
      4. **Modelos de extração para documentos padronizados** (só com o que temos, ~1–2 semanas): marcar uma vez
         “Processo nº:”, “Valor:”… e tirar os campos de todos os documentos iguais para planilha; sem IA quando o
         documento é sempre igual, Ollama opcional para os diferentes. Junta com a lista padrão da anonimização.
         A parte difícil é a janela para montar o modelo de forma simples.
      5. **Transcrição de áudio/vídeo** (item próprio logo abaixo).
      6. **DocLang** (formato “para IA” de IBM/ABBYY/Linux Foundation, 2026): só acompanhar; exportar se pegar.
      Fora: OCRia-nano (licença com restrição comercial), gráficos → tabela (IA grande), LiteParse (lê pior).
- [ ] **opendataloader-bench** (teste público de qualidade, Apache-2.0, 200 PDFs; 08/12/2026): notas publicadas de
      Docling 0,882, OpenDataLoader 0,831, PyMuPDF4LLM 0,732, MarkItDown 0,589 (ordem de leitura, tabelas, títulos).
      **Markinho PADRÃO (motor nativo, configuração padrão), medido em 08/12/2026: 0,835** — ordem de leitura 0,907
      (melhor que Docling 0,898 e OpenDataLoader 0,902), tabelas 0,634, títulos 0,699; 200 páginas em ~54 s
      (~0,27 s/página) neste computador. Acima do OpenDataLoader rápido (0,831) e do PyMuPDF4LLM (0,732).
      Onde perde: tabelas sem linhas de grade (7 de 42 com nota 0) e títulos em negrito do tamanho do texto, inclusive
      “B.3 Título” no começo do parágrafo; o “# nome do arquivo” no topo também conta contra (escolha do dono).
      **Títulos melhorados (08/12/2026)**: negrito “-Medi” das fontes Nimbus, rótulo curto em negrito com “:”,
      título numerado colado no parágrafo; linha de algoritmo (“6: end while”) não vira título. Nota **0,851**
      (títulos 0,699 → 0,768; 13 documentos melhores, nenhum pior). olmOCR-bench igual (51,0% antes e depois).
      **Tabelas “de artigo” (08/12/2026)**: só réguas horizontais (estilo booktabs) viram tabela; rótulos de
      gráfico não. Nota **0,857** (tabelas 0,634 → 0,704; 4 documentos melhores, nenhum pior); olmOCR-bench 51,0% →
      51,1% (tabelas 46,3% → 47,0%). Faltam: slide com células de várias linhas, tabela numérica grande lida como
      duas colunas de texto, molduras desenhadas de outro jeito, e as 5 tabelas achadas mas montadas errado.
      **Arrumação das tabelas desenhadas + “μ” dobrado do Word (08/12/2026)**: nota **0,860** (tabelas 0,704 →
      0,727; 12 documentos melhores, nenhum pior); olmOCR-bench 51,1% → 51,4% (tabelas 47,0% → 49,1%). Das tabelas
      perdidas, 2 são imagens dentro do PDF (nem o Docling lê): ideia = OCR da imagem quando ela parecer tabela.
      Publicar no README só se o dono quiser.
- [ ] **Protocolo de conferência (ideia do dono, 08/12/2026)**: original × resultado, como o “ACK” das transmissões.
      Conteúdo tem conferência exata (palavras, números e códigos por página, contagem de linhas/colunas de tabela);
      estrutura só por indícios (numeração de títulos em sequência, legenda sem tabela, ordem de leitura). Redundância
      = dois leitores/dois OCRs que discordam; “retransmissão” = reconverter só a página que falhou (outro leitor, outro
      OCR ou o Docling na COMPLETA); recibo de conversão (o que passou em cada página; nunca “garantia”).
      **Passo 1 feito (só medição, fora do programa; opendataloader-bench, 200 PDFs):**
      - títulos perdidos (negrito/numerado/maior que o texto, inclusive colado no parágrafo): acerta ~50% dos
        documentos com nota baixa de títulos (o acaso daria 33%) e encontra ~50% deles;
      - **legenda “Table/Tabela N” sem tabela por perto**: pega 4 das 7 tabelas perdidas, só 3 alarmes em 158
        documentos sem tabela (sinal forte e barato); vãos largos entre palavras não serviram;
      - ordem das palavras (original × resultado) < 0,9: encontra 60% dos documentos com ordem ruim (precisão 32%;
        acaso 17%); números fora de ordem: parecido; dois leitores discordando: fraco aqui (PDFs digitais limpos).
      - Simulação do híbrido (mandar ao Docling só o que as conferências apontam): 104 de 200 documentos → 0,883
        (Docling sozinho 0,882; Markinho 0,835). Ganho modesto por documento inteiro; o próximo passo é por página
        e depois das melhorias de títulos/tabelas. Cuidado: limites escolhidos olhando este mesmo teste — conferir no
        olmOCR-bench antes de confiar.
      Ideias do OpenDataLoader (Apache-2.0; só ideias): usar as marcações de estrutura de PDFs “acessíveis”
      (StructTreeRoot: títulos e ordem de leitura que o próprio arquivo traz); ordem de leitura XY-Cut++.
- [ ] **Depois da 1ª versão — Áudio e vídeo → Markdown (pacote extra “Transcrição”)** (o dono achou que tem a ver,
      06/12/2026). Gravação também é documento: reunião, audiência, aula, entrevista, mensagem de voz → Markdown com
      marcas de tempo (`**[04:32]**`), títulos a cada trecho (Sumário), pronto para anonimizar/dividir/Para IA.
      Sem internet: Whisper (modelos MIT) via faster-whisper/CTranslate2 (MIT) ou whisper.cpp (MIT).
      **Antes de começar, conferir**: licença de toda a árvore (o decodificador de áudio/vídeo — PyAV/FFmpeg — tem de
      ser build LGPL, sem partes GPL); nunca deixar a biblioteca baixar modelo sozinha (regra do RapidOCR vale aqui:
      modelo só pelo pacote conferido com SHA-256). Pacote nas Releases como Idiomas/Fórmulas, instalado pelo
      instalador ou pela janela. Escolha do modelo: medir em PC comum (pequeno ~500 MB × turbo ~800 MB) velocidade e
      erros em pt/en/es com gravações próprias (nunca de terceiros no repositório). Mostrar tempo estimado e
      permitir parar. Falas de várias pessoas (quem falou) fica para depois. Divulgar: “transcreve sem enviar o
      áudio para site nenhum”; sempre dizer que a transcrição pode ter erros e precisa de revisão.
- [ ] **Depois da 1ª versão — Pandoc como pacote extra “Exportação extra”** (aprovado pelo dono em 06/12/2026;
      não fazer antes da 1ª versão, para não refazer o teste no Windows). Tira ~150 MB da PADRÃO; não melhora a
      qualidade do PDF → Markdown (isso é do motor próprio). **Sem o pacote continuam:** exportar Word (inclusive
      ABNT), PDF, HTML, TXT, Excel/CSV das tabelas e pedaços para RAG; ler PDF, Office (novo e antigo),
      LibreOffice (.odt/.ods/.odp, pelo AnyDoc), RTF, EPUB, HTML, imagens, CSV/JSON/XML/ZIP. **Passam ao pacote:**
      exportar ODT, EPUB, LaTeX, RTF etc. (~13 formatos) e ler LaTeX, AsciiDoc, Org, MediaWiki, DocBook, Typst…
      Planejado:
      - Pacote no mesmo sistema dos outros (`packs.py`, .zip nas Releases conferido por SHA-256); no instalador do
        Windows, mais uma caixinha (que baixa sozinha com barra de progresso, como hoje), **desmarcada** por padrão.
        O programa acha o Pandoc pelo arquivo (`engines.bundled_pandoc`), sem reiniciar. Pandoc (GPL) segue
        programa separado; licença no pacote.
      - **O programa continua sem acessar a internet** (decisão mantida): formato que precisa do pacote → aviso
        claro + botão “Baixar o pacote” que abre o **navegador no link direto do .zip** + “Instalar o pacote
        baixado…” já na pasta Downloads. No Windows, também dá para rodar o instalador de novo e marcar o pacote.
      - **Leitores próprios fáceis:** Jupyter (.ipynb: células Markdown + código) e talvez FB2 (XML de e-book).
        LaTeX e o resto ficam no Pandoc (fazer bem seria muito trabalho).
      - Sem o pacote, formatos de texto técnicos (.tex, .adoc, .org…) abrem como **texto puro** com aviso
        (“para converter direito, instale o pacote Exportação extra”), em vez de recusar.
      - Atualizar README, guia ×3, site e notas da versão com o que vem junto e o que é do pacote; testes.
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
- [ ] **Velocidade, próximos passos (medidos, ainda não feitos):** (2) ~~OCR automático sem ler a página limpa duas
      vezes~~ (feito 04/12/2026: o Tesseract lê só a faixa do meio para decidir; letra miúda 50,6 → 36,1 s em 12 págs,
      escaneados antigos 105 → 101 s; olmOCR-bench igual, 48,9%); (4) lotes de PDFs
      digitais em processos separados (4 threads 9,7 s → 4 processos 4,9 s; mexe no progresso/Parar e no
      PyInstaller); (5) leitor de PDF digital mais rápido (pypdfium2), mudança grande. Não medido: Máxima qualidade.
- [x] **Uso do computador ajustável** (04/12/2026): Configurações › Opções avançadas › Desempenho › Econômico
      (metade dos núcleos, 1 arquivo), Equilibrado (núcleos − 1, até 4 arquivos), Máximo (todos), Personalizado;
      vale na janela, no botão direito (perfil salvo) e no terminal (`--nucleos N`). Guia (F1) explica.
- [x] **`--json` no terminal** (01/12/2026): resumo único em JSON para assistentes de IA (arquivos, saída,
      avisos, páginas a revisar, erros, anonimização, skill), códigos de saída 0/1/2, `--engines --json`; a skill
      ensina a usar. Ideia do CLI-Anything (HKUDS), código próprio (`cli_json.py`).
- [ ] **CLI-Hub** (catálogo do CLI-Anything, muito visitado por quem usa assistentes de IA): divulgar o
      Markinho lá **depois** da primeira versão publicada e de ele ser instalável por um comando (ex.: `pip`).
      Junto com a vitrine do GitHub.
- [x] **Auditoria visual com o unslop** (01/12/2026, aprovada pelo dono): ícones Lucide (ISC/MIT) no lugar de
      emojis, selo offline só no cabeçalho, Completo sem repetições, etapas sem caixa azul, menos negrito,
      Visualização como folha de papel. Commit d64b107.
- [x] **Revisar os textos** (01/12/2026; ideias do stop-slop / no-ai-slop adaptadas ao português, sem copiar):
      README (topo reescrito: sem “Por que isso importa”, “não só prometido”, “com honestidade”, travessões
      40→26, Docling sem “entende como uma pessoa”), guia pt/en/es (abertura, pergunta-título, final de
      efeito), CONTRIBUTING e duas telas com “!”. Falta, quando houver: a vitrine.
- [ ] **Pedidos de código (pull requests)**: automação própria que fecha qualquer PR com mensagem educada
      (o projeto não aceita código) indicando Críticas e sugestões e o e-mail.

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

- [ ] **Doações — GitHub Sponsors** (cadastro enviado em 27/11/2026, **em análise** pelo GitHub; conta
      bancária direta, 0% de taxa; doador vê só o usuário `dontstopbelieve`). `.github/FUNDING.yml` criado em 04/12/2026 só com o Pix (botão Sponsor → seção
      “Apoie o Markinho”); quando aprovado: acrescentar `github: dontstopbelieve` nele, seção “Apoie o Markinho” no README (opcional, sem
      obrigação de suporte ou atualização) e, se o dono quiser, Ajuda > Apoie o Markinho. **Pix** (chave aleatória)
      publicado no README em 27/11/2026, com QR Code em `markinho/resources/apoie-pix.png` (nome no código: MARKINHO).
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
- [ ] **Testes de regressão com réplicas falsas** (plano de 16/11): ~~tabela que quebra entre páginas~~ (feito 27/11: `tests/test_tabela_paginas.py`),
      DOCX com caixas de texto/notas/comentários, XLSX com várias abas e células mescladas, PPTX com
      tabelas, página escaneada torta/invertida gerada no teste. Regra: defeito corrigido = teste novo
      com uma réplica do arquivo (nunca o documento real de terceiros).
- [ ] **README**: casos de uso (advocacia/PJe + anonimização, pesquisa + RAG, Obsidian, IA/JSONL),
      screenshots e GIFs (depois do ícone).
- [ ] **Assinatura digital gratuita** para código aberto (ex.: SignPath Foundation; tem requisitos),
      depois de o repositório ficar público.
- [x] **Benchmark de qualidade** dos motores: feito com o olmOCR-bench em 27/11/2026 (ver “Teste público” acima).
- [ ] **Anonimização — nomes sem pista (COMPLETA)**: hoje (16/11/2026) a anonimização acha nomes só
      por pistas (Sr., réu, paciente, assinatura…) e pela lista do usuário. Detectar qualquer nome exige
      um modelo de IA de reconhecimento de nomes; antes, conferir a licença do modelo (venda permitida).
- [~] **Idiomas** (decidido em 27/11/2026): **inglês feito em 27/11/2026** (interface, terminal, servidor MCP,
      relatório do lote, Privacidade; ~960 textos em `locale/en.json`); **espanhol feito em 27/11/2026**
      (`locale/es.json`, Privacidade em espanhol, sistema em espanhol → interface em espanhol). Falta revisão de
      nativos (inglês e espanhol) antes de divulgar fora do Brasil; outros idiomas saem do mesmo jeito.
      - Ficam em português de propósito: relatório de erro (é para o dono ler), marcadores do texto anonimizado
        ([PESSOA 1], CPF…), marcas dentro do Markdown (`<!-- página N -->`), nomes das opções do terminal.
      - Testes (`tests/test_i18n.py`): todo `tr()` tem tradução, mesmos `{0}`, sem sobras, `tr()` só com texto
        literal e nunca em códigos internos (“auto”, “padrao”…). Decisões não podem depender do texto traduzido
        (ver `core._NO_RETRY` e `report.STATES`).
      - Estrutura: `markinho/i18n.py` (`tr()`, chave = texto em português) + `markinho/locale/<idioma>.json`;
        idioma automático pelo sistema ou escolhido em Configurações > Aparência (reiniciar para aplicar).
      - ~950 textos (~12 mil palavras) no programa + ~6 mil na documentação (README/PRIVACIDADE em inglês: depois).
      - **Adaptar ao idioma/país** (etapa seguinte): anonimização com documentos de cada país (EUA: SSN/EIN;
        Reino Unido: NI number; Espanha: DNI/NIE; México: CURP/RFC…), idioma do OCR (eng, spa — hoje só por+eng), exemplos e dicas.
        PJe, SEI e ABNT continuam (são do Brasil).
      - Instaladores em inglês (termos de uso, mensagens do Inno/WiX): depois.
- [x] `CLAUDE.md` criado: memória do projeto lida em toda sessão nova.
- [x] **Exportar como skill para IA** (27/11/2026; ideia do book-to-skill, código próprio): `skillpack.py`,
      Ferramentas > Exportar como skill para IA e `--skill` no terminal. Capítulos pelos títulos (nível 1, senão
      2/3), capítulos grandes redivididos (~6 mil tokens), trechos minúsculos juntados ao vizinho; SKILL.md com
      nome/descrição (formato Agent Skills), instruções e índice; pasta, .zip ou ~/.claude/skills.
      Depois, se pedirem: ferramenta no servidor MCP; glossário/resumo por capítulo com o Ollama local (opcional).

## Limitações conhecidas

- **PDF em árabe/hebraico sai na ordem visual** (de trás para frente) nos dois leitores: a linha precisa ser
  reordenada (algoritmo bidirecional) para ficar legível. Visto em 06/12/2026 nos PDFs `right_to_left_*`.
- **Fonte sem tradução** (sem ToUnicode): sai “(cid:N)” nos dois leitores. Ideia: muitas são subconjuntos com os
  números de glifo na ordem padrão (letra = código + 29: “7KHUH” = “There”); dava para decodificar com cuidado.
- No macOS e no AppImage/tar.gz do Linux, o OCR com acentos precisa do Tesseract instalado à parte.
- RTF convertido pelo AnyDoc pode perder o nível dos títulos.
- RapidOCR (só na COMPLETA, como reserva do Docling) perde acentos; o Tesseract é o OCR principal.
