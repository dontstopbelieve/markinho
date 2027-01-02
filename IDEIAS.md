# Ideias para depois da 1ª versão (Markinho)

Detalhes dos itens de “Mais tarde” do PENDENCIAS.md. Leia só o item que for trabalhar.

- [ ] **Alinhar a página escaneada antes de ler (testado em 10/12/2026, não entrou)** — ideia do dono: endireitar
      antes de ler, para o OCR não juntar duas linhas. Medido no olmOCR-bench (PADRÃO), contra 54,2%:
      - ângulo fino (0,1° em vez de 0,5°) + ler cada lado de duas páginas abertas à parte (cada um com o seu ângulo):
        **53,8%** (escaneados antigos 24,7 → 23,2). Ler os lados à parte piorou 6 documentos (títulos falsos “##”,
        palavras perdidas); o ângulo fino empatou (ganhou em 3 documentos, perdeu em 3).
      - Próximo passo, se voltar: medir cada parte sozinha; o problema de lados à parte parece estar na altura das
        linhas (vira título) e na escolha Tesseract × PP-OCR por metade; testar desentortar linha curva (lombada).
- [ ] **Treino com fontes e palavras de época** (ideia do dono, 10/12/2026): fontes OFL parecidas com as de jornais
      antigos para treinar o Tesseract (módulo de treino abaixo) e listas de palavras da época (“pharmacia”,
      “commercio”) para escolher entre leituras quando o OCR está em dúvida — nunca inventar texto.
- [ ] **Manuscritos** (ideia do dono, 10/12/2026): 40 dos 98 escaneados antigos do olmOCR-bench são cartas
      manuscritas (zero nas duas edições; o Tesseract não lê letra de mão). Exige um leitor próprio de caligrafia,
      treinado com transcrições de licença livre e por época/país; os modelos prontos conhecidos foram treinados com
      dados de uso não comercial. Fontes a avaliar (termos de uso antes de baixar): Hemeroteca Digital (BN, impressos),
      Chronicling America e transcrições de voluntários da Biblioteca do Congresso (sem os documentos do teste).
- [ ] **Hemeroteca Digital (BN) — verificado em 10/12/2026**: a página da Hemeroteca (memoria.bn.gov.br) não publica
      termos de uso nem regras de reprodução, e não tem robots.txt; o bndigital.bn.gov.br **bloqueia acesso
      automático** (Cloudflare). Conclusão: baixar em quantidade para treino **não** sem autorização escrita da BN
      (“Fale Conosco” da Hemeroteca). Jornais antigos costumam ser domínio público (Lei 9.610/98: 70 anos após a
      morte do autor), mas as imagens digitalizadas e o OCR deles têm as regras da BN — pedir permissão citando: uso
      só para treinar um leitor offline, sem redistribuir as imagens, crédito à BN. Enquanto isso, fontes com licença
      clara a conferir: Chronicling America (EUA, domínio público, com OCR por página), Biblioteca Brasiliana
      Guita e José Mindlin (USP), Biblioteca Nacional Digital de Portugal, Internet Archive (cada item tem a sua
      licença). O treino de idiomas (fontes de época, listas de palavras) pode começar com textos de domínio público
      e fontes OFL, sem depender da BN.
- [ ] **Outros acervos de jornais (busca de 10/12/2026; conferir os termos de cada um antes de baixar)**:
      - **Espanha — Hemeroteca Digital da BNE**: imagens de domínio público em **CC BY 4.0** (uso comercial e não
        comercial, citando a fonte) e **texto completo (OCR) baixável em formato aberto** de 2.000+ títulos de
        domínio público. Melhor candidata hoje (espanhol e tipografia de época). Sem regra publicada sobre download
        em massa: usar a página de downloads deles, não raspar.
      - **Portugal — Hemeroteca Digital de Lisboa** (municipal): português com ortografia antiga; termos a conferir.
      - **SP — Arquivo Público do Estado (Memória da Imprensa)**: jornais dos séculos 19 e 20 (Correio Paulistano,
        Farol Paulistano…); parte pede cadastro; regras de uso variam por documento — pedir autorização.
      - **MG — Hemeroteca Digital do Triângulo Mineiro e Alto Paranaíba** (Arquivo Público Mineiro): ~50 mil edições,
        1875–1990; termos a conferir.
      - **SC — Hemeroteca Digital Catarinense** (Fundação Catarinense de Cultura/BPSC); termos a conferir.
      - **RS — HDIRS (UFRGS)**: imprensa sul-rio-grandense 1827–1900, projeto de pesquisa; sem licença publicada.
        Também IHGRGS (imprensa negra 1920–1930).
      - **PE — Diario de Pernambuco 1825–1923**, na coleção digital da Universidade da Flórida.
      - PR, BA, ES, PI: só acervo físico/microfilme ou digitalização sem acesso aberto encontrada.
      - A BN diz no tutorial da Hemeroteca que não é dona dos direitos do acervo e não autoriza nem licencia o uso
        das imagens; somado ao bloqueio de acesso automático, o caminho continua sendo pedir antes.
- [ ] **Treino só com domínio público / licença livre (decisão do dono, 10/12/2026: sem e-mails por enquanto)**.
      Fontes achadas (conferir a licença de cada item ao baixar; nada vai para o repositório):
      - **Impresso antigo**: BNE (CC BY 4.0 + OCR baixável), Biblioteca Nacional Digital de Portugal (obras marcadas
        com *Public Domain Mark*), Wikisource pt (páginas digitalizadas no Commons + transcrição revisada; texto em
        CC BY-SA — serve para conferir, não para embutir), Brasiliana Mindlin/USP (domínio público com crédito à BBM).
      - **Manuscrito (letra de mão)**: Zenodo “Portuguese Handwriting 16th–19th c.” (TraPrInq, processos da Inquisição,
        com transcrição conservadora e critérios publicados) e iForal (cartas régias medievais) via HTR-United — o
        catálogo do HTR-United filtra por idioma e licença; usar só CC BY / CC0 (há conjuntos NC/ND: fora).
        Modelo “Early Modern Portuguese” (Loghi) é CC BY-SA: fora (exigiria compartilhar igual).
      - **Imigração**: Museu da Imigração (SP) — livros de registro das hospedarias (1882–1958) digitalizados com
        campos transcritos (nome, idade, origem): ótimo para letra de escrivão; termos de uso a conferir.
      - **Fora**: FamilySearch (uso só pessoal; acesso em massa por contrato), Corpus Tycho Brahe (só pesquisa, não
        comercial, sem redistribuir), cartórios (registro civil tem dado pessoal — LGPD; só >100 anos e de fonte
        aberta). Os documentos do olmOCR-bench (Biblioteca do Congresso) ficam de fora do treino.
- [ ] **Régua de licenças para o treino** (decisão do dono, 10/12/2026: só treinar; não usar nem divulgar o
      conteúdo de ninguém). Entra: domínio público, CC0, CC BY (crédito aos autores nos Créditos do Markinho e no
      THIRD_PARTY_LICENSES.md quando o modelo treinado entrar no programa). Fica fora: CC BY-SA (o modelo poderia
      ter de sair na mesma licença), CC BY-NC (licença comercial futura), CC BY-ND (interpretação incerta), sites
      com termos de uso “só pessoal”/“só pesquisa” (contrato vale por cima da licença) e acervos sem licença
      publicada (só com autorização). No Brasil não há exceção clara de mineração de texto para treino (a UE tem;
      conferir o andamento do PL 2338/2023). LGPD vale também no treino: nada com pessoa viva.
- [ ] **Dados de treino baixados (só no ambiente de desenvolvimento, nunca no repositório)**: TraPrInq
      “Portuguese Handwriting 16th–19th c.” (Zenodo 13986218, **CC BY 4.0**; Baudry, Pedro, de Campos, Soares
      Fatela, Garcia — processos da Inquisição portuguesa, Arquivo Nacional da Torre do Tombo). Linhas recortadas
      (cinza, 64 px, 16 tons) + texto (`.gt.txt`, formato do treino do Tesseract), um `.tar` por conjunto;
      validação: 504 páginas, 13.494 linhas. Transcrição conservadora (abreviaturas mantidas: “q̄”, “cristaõ”) —
      o leitor treinado devolve a grafia do documento, não a moderna.
      **Medido em 10–11/12/2026** (teste limpo: 250 páginas, 6.632 linhas, sem página repetida no treino; erro por
      letra / por palavra): Tesseract `por` original 86,7% / 98,2% → ajuste fino etapa 1 (30 mil passos) 50,4% / 84,5%
      → etapa 2 (+20 mil, aprendizado menor) **48,7% / 82,4%**. Ganho real, mas a curva achatou: o LSTM do Tesseract
      tem teto baixo para cursiva antiga; não vale embutir. Próximo: modelo de manuscrito próprio (CRNN + CTC, ONNX
      lido pelo OpenCV) treinado na GPU grátis do Colab/Kaggle (caderno fora do repositório), medido nas mesmas linhas.
      Só depois disso, inglês (LoC By the People, campanhas CC0).
      **CRNN próprio medido em 11/12/2026** (`treino/markinho_htr_por.ipynb`, Kaggle T4, 5,6 mi de parâmetros, 30
      épocas): mesmas 6.632 linhas, mesma conta para os dois (distância de edição / tamanho do gabarito):
      **CRNN 9,8% / 31,9%** × Tesseract ajustado 42,1% / 91,9% (com a conta do lstmeval eram 48,7% / 82,4%).
      Sem diferenciar maiúsculas: 9,3% / 30,2%. Lido só com NumPy (pesos tirados do ONNX com o pacote `onnx` no
      preparo, igual ao pacote Nomes; conferido contra o avaliador de referência do ONNX: diferença ≤ 1,4e-5);
      ~0,1–0,3 s por linha. O ONNX só tem operações de conta (Conv, LSTM, MatMul…), sem metadados nem dados externos.
      **Virou o pacote extra Manuscrito** (ver HISTORICO): página inteira, 210 páginas de teste, 19,5% (Tesseract
      76–84%); com as linhas desenhadas à mão seria 8,6% — o que falta está em achar as linhas (próximo passo:
      modelo de linhas treinado com as linhas de base do PAGE XML; ver PENDENCIAS). Também: dicionário na
      decodificação, aumento de dados no caderno.
- [ ] **Módulo de treino do Tesseract (só nosso, fora do instalador)** — pedido do dono em 09/12/2026. O Tesseract do
      programa vem sem ferramentas de treino (packaging/tesseract). Ideia: uma montagem separada, com as ferramentas de
      treino ligadas (`BUILD_TRAINING_TOOLS=ON`, mesma versão de `versao.json`), e uma interface nossa para: gerar
      páginas de treino a partir de textos e fontes, treinar/ajustar um modelo (ex.: documentos jurídicos, PJe/SEI),
      medir antes × depois no olmOCR-bench e numa amostra nossa, e **atualizar o treinador** quando o Tesseract mudar
      (mesmo roteiro do VERSAO.md). Só para o dono; o resultado (um `.traineddata`) entraria como pacote extra.
- [ ] **Reescritas avaliadas e adiadas (medido em 09/12/2026; não refazer os testes, só se o cenário mudar)**:
      1. **COMPLETA sem PyTorch**: o modelo de layout do Docling (heron, ONNX 164 MB, RT-DETR com atenção deformável,
         18 GridSample) **trava o OpenCV 5 ao carregar** (falha de memória, nos dois motores). Exigiria reescrever o
         decodificador em NumPy e trocar o TableFormer; risco alto para a nota 0,905. Rever se o OpenCV passar a ler o
         modelo ou se aparecer um layout sem atenção deformável.
      2. **Achar tabelas sem linhas na PADRÃO** com o PP-DocLayoutV3 (PaddlePaddle, Apache-2.0, 130 MB; acha tabela e
         gráfico): roda no OpenCV **se** o modelo for cortado antes do pós-processamento (nó `p2o.pd_op.slice.92.0` =
         notas 300×25, `p2o.pd_op.concat.13.0` = caixas; o resto em NumPy), igual à referência (dif. 6e-5), 1,4 s por
         página. Mas o leitor nativo só deixa de achar a tabela em **3 dos 42** PDFs com tabela: ganho máximo ~+0,004
         na nota geral, por +130 MB (+40% no instalador) e ~10× mais lento se rodar em toda página. Faria sentido como
         **pacote extra opcional** (“Tabelas e gráficos avançados”), não embutido.
      3. **Leitor PDFium**: o nativo já faz os 200 PDFs do opendataloader-bench em 71 s; ganho de velocidade pequeno.
      **Medido em 20/12/2026 (122 PDFs de 1 página, sem alerta/cobertura): PDFium 447 s contra 558 s do pdfminer (−20%), mas 40 de 122 saídas diferem (texto quase igual, 99–100%; ordem/espaços). Padrão continua pdfminer; PDFium só por `MARKINHO_PDF_READER=pdfium`.**
      **Mais formatos (feito em 20/12/2026):** os 13 formatos de nicho aparecem sob “— Mais formatos —” nas janelas de exportação (`exporter.MORE_FORMATS`, `fill_format_combo`); a linha de comando lista todos.
- [ ] **Aparência e acessibilidade — o que falta** (a parte principal foi feita em 06/12/2026: modelos Central e
      Clássico, tamanho e espaço das letras, fontes livres, nomes para leitor de tela no modelo Central):
      1. **Testar com o NVDA/Narrador num Windows de verdade** (só o dono consegue) e conferir o uso só pelo teclado.
      2. ~~Nomes para leitor de tela no Clássico e nas janelas antigas~~ (conferido em 11/12/2026: nenhum botão só
         com ícone sem nome na janela e em 13 janelas dos menus; teste novo trava).
      3. ~~Tema alto contraste~~ (feito em 11/12/2026: preto, branco e amarelo, 7:1 no texto, nos dois modelos;
         faixa vermelha, marca amarela e quadros de aviso já têm fundo e texto próprios).
      Divulgar como “tem opções de acessibilidade”, nunca “é acessível” sem confirmação de quem usa leitor de tela.
- [ ] **Figuras como SVG editável — Unlimited-SVG (Baidu), avaliado em 11/12/2026, não agora.** Modelo que redesenha
      uma imagem (gráfico, diagrama, desenho técnico) como SVG editável. Licença MIT no código e no modelo (base
      DeepSeek-OCR). Fora por enquanto: 6,7 GB; precisa de placa de vídeo NVIDIA (BF16) e PyTorch; usa
      `trust_remote_code` (roda código baixado do modelo); gera mais de 10 mil símbolos por imagem, o que no
      processador levaria minutos por figura. Não lê texto melhor que o OCR que já temos. Rever se sair versão
      pequena que rode no processador; aí seria pacote extra opcional para figuras (ligado ao item de gráficos).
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
- [ ] **Velocidade, próximos passos (medidos, ainda não feitos):** (2) ~~OCR automático sem ler a página limpa duas
      vezes~~ (feito 04/12/2026: o Tesseract lê só a faixa do meio para decidir; letra miúda 50,6 → 36,1 s em 12 págs,
      escaneados antigos 105 → 101 s; olmOCR-bench igual, 48,9%); (4) lotes de PDFs
      digitais em processos separados (4 threads 9,7 s → 4 processos 4,9 s; mexe no progresso/Parar e no
      PyInstaller); (5) leitor de PDF digital mais rápido (pypdfium2), mudança grande. Não medido: Máxima qualidade.
- [ ] **CLI-Hub** (catálogo do CLI-Anything, muito visitado por quem usa assistentes de IA): divulgar o
      Markinho lá **depois** da primeira versão publicada e de ele ser instalável por um comando (ex.: `pip`).
      Junto com a vitrine do GitHub.
- [x] **Pedidos de código (pull requests)**: feito em 11/12/2026 (`.github/workflows/pedidos-de-codigo.yml`): fecha
      PR de fora com resposta educada (pt/en/es) indicando as Issues e o e-mail; nada do pedido é executado.
- [ ] **Doações — GitHub Sponsors** (cadastro enviado em 27/11/2026, **em análise** pelo GitHub; conta
      bancária direta, 0% de taxa; doador vê só o usuário `dontstopbelieve`). `.github/FUNDING.yml` criado em 04/12/2026 só com o Pix (botão Sponsor → seção
      “Apoie o Markinho”); quando aprovado: acrescentar `github: dontstopbelieve` nele, seção “Apoie o Markinho” no README (opcional, sem
      obrigação de suporte ou atualização) e, se o dono quiser, Ajuda > Apoie o Markinho. **Pix** (chave aleatória)
      publicado no README em 27/11/2026, com QR Code em `markinho/resources/apoie-pix.png` (nome no código: MARKINHO).
- [x] **Testes de regressão com réplicas falsas** (plano de 16/11): ~~tabela que quebra entre páginas~~ (feito 27/11: `tests/test_tabela_paginas.py`),
      DOCX com caixas de texto/notas/comentários, XLSX com várias abas e células mescladas, PPTX com
      tabelas, página escaneada torta/invertida gerada no teste. **Conferido em 11/12/2026:** todos já têm teste
      com réplica; faltava a nota de rodapé/de fim do Word — o leitor nativo a perdia; corrigido
      (`tests/test_docx_notas.py`). Regra: defeito corrigido = teste novo
      com uma réplica do arquivo (nunca o documento real de terceiros).
- [x] **README**: casos de uso (feito em 11/12/2026: “How people use it” / “Como as pessoas usam”) (advocacia/PJe + anonimização, pesquisa + RAG, Obsidian, IA/JSONL),
      screenshots e GIFs (depois do ícone).
- [ ] **Assinatura digital gratuita** para código aberto (ex.: SignPath Foundation; tem requisitos),
      depois de o repositório ficar público.
- [x] **Anonimização — nomes sem pista** (feito em 11/12/2026 como pacote extra Nomes, nas duas edições): hoje (16/11/2026) a anonimização acha nomes só
      por pistas (Sr., réu, paciente, assinatura…) e pela lista do usuário. Detectar qualquer nome exige
      um modelo de IA de reconhecimento de nomes; antes, conferir a licença do modelo (venda permitida).
      **Pesquisa e teste de 11/12/2026** (só no ambiente de desenvolvimento; frases escritas para o teste, com nomes
      fictícios; scripts fora do repositório). Licença do modelo **e** dos dados de treino:
      - Passam: **inples-tech/anonimato-ner-ptbr** (Apache-2.0; BERTimbau MIT + LeNER-Br MIT + textos sintéticos;
        110 MB), **GLiNER multi v2.1** e **multi PII** (Apache-2.0; dados sintéticos Apache; 1,2 GB, precisa do PyTorch).
      - Fora: Babelscape/wikineural (proíbe venda), spaCy pt (CC BY-SA), pierreguillou/lenerbr (sem licença),
        lfcc, marquesafonso (HAREM) e watt-mind (dados com licença incerta).
      - Resultado (bateria 1: 37 nomes em 47 frases, 14 sem pessoa; bateria 2: e-mails, prontuário, conversa, tabela,
        nomes estrangeiros, texto longo, pegadinhas como “Fundação Getúlio Vargas”, “Rua Machado de Assis”):
        regra atual 5/37 e 2/26; **anonimato 37/37 e 25/26, 1 alarme falso (“Freud”)**; GLiNER 36/37 e 26/26, mas
        6 alarmes falsos (“O réu”, “paciente”, “Darwin”…) e ~10× mais lento.
      - O anonimato vem para ONNX Runtime (proibido: manda dados para a Microsoft ao ser carregado — visto de novo no
        teste, `mobile.events.data.microsoft.com`). **Rodado só com NumPy**: pesos extraídos do ONNX (int8 + escala,
        92 MB), BERT em NumPy e separador de palavras em Python puro (idêntico ao original em todas as frases):
        99,6% dos rótulos iguais ao original e o mesmo placar; ~150 ms por frase; serve também na PADRÃO.
      - Para entrar: pesos convertidos como pacote opcional (Releases, SHA-256) ou embutidos; créditos (Apache-2.0
        do modelo, MIT do BERTimbau e do LeNER-Br); trocar só nomes que o modelo achar e manter o aviso de conferir;
        medir em documentos de exemplo maiores. Alternativa 100% nossa: treinar o mesmo esquema (BERTimbau + LeNER-Br)
        na GPU grátis.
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
      - **Adaptar ao idioma/país** — conferido em 11/12/2026: já feito. Anonimização com SSN (EUA), NI (Reino Unido),
        DNI/NIE (Espanha), CUIT/CUIL (Argentina) e CURP (México), com dígito verificador; marcadores no idioma da
        interface; OCR “auto” relê no idioma achado (espanhol e outros, com o pacote Idiomas do OCR). Falta só, se
        pedirem: EIN (EUA) e RFC (México). PJe, SEI e ABNT continuam (são do Brasil).
      - Instaladores em inglês (termos de uso, mensagens do Inno/WiX): depois.

## Teste de carga e pior caso — 18/12/2026 (usuário experiente, funções combinadas)

**Corrigido:** linha enorme sem espaços (base64, JSON) levava minutos no alerta de IA (regex quadrático; 5 MB: >120 s → 6 s) ·
`-o` igual à entrada gravava por cima do original, e `-o /dev/full` trocava o dispositivo por arquivo comum (agora recusa, código
`saida_invalida`) · erro de gravação (disco cheio, pai que é arquivo) saía como traceback (agora `disco_cheio`/`saida_invalida`/`sem_permissao`) ·
arquivos saíam com permissão 0600 (agora seguem o umask) · Ctrl+C despejava traceback · **PDF exportado pelo motor nativo perdia todas as
imagens (ícone quebrado 16×16) e foto grande estourava a página** · pasta como entrada dizia “não encontrado”.

**Medidas (4 núcleos, 16 GB):** PDF digital 100/300/600 págs = 9/47/109 s e 0,5/1,5/2,9 GB de memória (≈5 MB por página);
OCR 25 págs = 25 s (1 pág/s); DOCX 3000 parágrafos 10 s; XLSX 60 mil linhas 19 s; CSV 500 mil linhas 72 s; HTML 15 MB 32 s;
300 arquivos na janela 82 s (pior congelada da janela 1,4 s; pico 2,4 GB); Markdown 2,5 MB → DOCX 47 s; zip bomba, PNG 30000², PDF
truncado, senha errada, injeção de prompt: todos recusados/sinalizados sem travar.

**Ainda a melhorar (ordem de valor):**
1. ~~**Memória do PDF grande**~~ **feito em 18/12/2026:** cada leitura guarda só as últimas 6 páginas com as letras soltas (`pdfreader._touch`); 600 páginas: 2,9 GB → 0,75 GB, mesmo tempo e mesma saída. O que sobra é o cache de letras (teto `CACHE_MAX_CHARS` = 400 mil; com 150 mil: 0,37 GB, mas +60% de tempo nas passadas de cobertura/alerta).
2. **CSV/XLSX grandes**: 500 mil linhas em 72 s e 22 MB de tabela Markdown; avisar “tabela enorme” e sugerir CSV/dividir.
   **Feito (18/12/2026):** aviso informativo a partir de 10 mil linhas (CSV e Excel). A lentidão (≈ 3 s por MB) vem do alerta de
   manipulação de IA, que lê a tabela inteira como um parágrafo; sem atalho seguro (pular verificação arriscaria deixar passar injeção), fica linear.
3. **PDF truncado** (metade do arquivo) falha inteiro; tentar recuperar as páginas legíveis e avisar quantas.
   **Feito (19/12/2026):** `pdfrecover.py`; PDF de 300 págs cortado ao meio converte as 130 páginas inteiras e avisa.
4. **`--images base64`** com muitas fotos gera Markdown de centenas de MB (820 MB num teste); avisar antes ou encolher.
   **Feito (19/12/2026):** aviso informativo quando as imagens passam de 25 MB (inclusive as que já vêm embutidas no HTML); não encolhe nada.
5. **HTML com mais de ~450 níveis aninhados** cai no Pandoc e fica quadrático (20 mil níveis ≈ 2 min); limitar com mensagem clara.
   **Feito (19/12/2026):** acima de 200 níveis as tags de dentro viram só texto, com aviso; 100 mil níveis em 1,4 s (antes passava de 2 min).
6. **Anonimização**: nomes sem pista (“João Pedro de Souza Lima” solto) ficam; CPF com dígito errado não é trocado. Mostrar no fim
   “N possíveis nomes/CPFs não trocados” (o rótulo da janela promete “nomes”).
   **Feito (20/12/2026):** CPF/CNPJ com a pontuação certa mas dígito errado entra no aviso “Ainda podem ajudar a identificar alguém”;
   sem o pacote “Nomes”, o aviso conta os “possíveis nomes sem pista” (2+ palavras com inicial maiúscula; estimativa, títulos e lugares entram) e diz como instalar o pacote.
7. **Exportar para DOCX com o motor nativo** troca imagem por “[imagem: …]” (só vale sem Pandoc; hoje o Pandoc vai junto).
   **Feito (20/12/2026):** o motor nativo põe a imagem no Word (arquivo da pasta do texto ou data URI, na largura da página A4, com texto alternativo); web e fora da pasta continuam “[imagem: …]”.
8. **Duas execuções na mesma saída**: vence a última sem aviso (rara).
   **Feito (20/12/2026):** em lote com `_2`, `_3`, o nome é reservado de forma atômica (`atomic_write(new_only=True)`); quem chega depois pega o próximo. Com `-o arquivo.md` já havia o aviso de “já existia”.
9. **Mensagem do sistema** (“File exists”) vem em inglês nos erros de gravação; mapear os casos comuns.
   **Feito (20/12/2026):** `errors.os_reason` traduz os 11 casos comuns (existe, não existe, permissão, disco cheio, só leitura, é pasta, nome longo, em uso…) no idioma da interface; usado no terminal e nos diálogos de salvar.
10. **OCR de página inclinada** (±1,5°, 150 dpi) errou 3,7% das palavras e perdeu acentos (“indice”); endireitar a página antes do OCR.
   **Feito (20/12/2026):** o endireitamento já existia (±5°, passo 0,5°); agora vai até ±10° e refina de 0,25° em 0,25°. Página de teste a 7°: 6,3% → 1,6% de palavras erradas (igual às retas inclinadas 1,5°–3°).

## Teste como usuário — 18/12/2026 (CLI + janela, documentos sintéticos e erros comuns)

**Corrigido nesse teste:** `--help` quebrava (meu `%` solto no texto do `--cobertura-minima`; teste novo nos 3 idiomas) ·
Word exportado saía **sem tamanho de página e com corretor em inglês** (agora A4 e pt-BR; ODT/HTML/EPUB também pt-BR) ·
PDF vazio/que não é PDF dizia “falha no motor” (agora “arquivo danificado”) · botão **Salvar desativado** ficava branco
sobre cinza (ilegível).

**Funcionou como esperado (80%):** DOCX/XLSX/PPTX/HTML/CSV/TXT/PDF digital/PDF escaneado/foto → Markdown em 0,2–4 s;
tabelas (Word e PDF), listas, negrito/itálico, links, imagens, notas do apresentador, duas colunas na ordem certa;
cobertura 100%; Markdown → DOCX/PDF/HTML/EPUB/ODT/RTF/PPTX; erros com código + “o que fazer” (inexistente, quebrado,
senha, extensão estranha); lote com um arquivo ruim segue e sai com código 1; salvar/copiar/“Copiar para IA”/modo Completo.

**Sugestões (ordem de valor) — feitas em 18/12/2026: 1, 2, 3, 4, 6 e 7; não feitas: 5 e 8 (ver fim da lista):**
1. **PDF com senha:** hoje manda abrir em outro programa. Pedir a senha na janela (e `--senha` no terminal) resolveria um caso comum.
2. **Título do Word + “Título 1” viram os dois `#`** (mesmo nível): achata a hierarquia. Opção: Título = `#`, Título 1 = `##` quando houver os dois.
3. **`-o arquivo.md` sobrescreve sem avisar**, enquanto `-o pasta/` acrescenta `_2`. Avisar (ou seguir `--se-existir`) evita perder um arquivo.
4. **Mensagem de erro na janela** começa pelo texto técnico (“Package not found at …”). Melhor: motivo em português primeiro, detalhe técnico recolhido.
5. **Imagem do Word sem texto alternativo** (`![]()`): usar o nome do arquivo ou “Imagem 1” (acessibilidade).
6. **Lista com marcadores seguida de lista numerada** sem linha em branco no meio: alguns leitores juntam as duas.
7. **Planilha com fórmula sem valor guardado** (salva por programa que não calcula) sai com a célula vazia, sem aviso. Avisar “célula com fórmula sem resultado”.
8. **PDF digital: rodapé “Página N” fica no texto** (por decisão: PDF completo por padrão). Dica na tela de que `--limpar` existe.
   *Não feitas de propósito:* **5** (texto alternativo vazio é correto quando o Word não traz descrição; inventar “Imagem 1” polui) e **8** (dica sobre `--limpar` em toda conversão de PDF viraria ruído).
9. Já anotadas antes e ainda valem: campo “Páginas (opcional)” e relatório do lote mais rico (ver PRIORIDADE acima).

## PRIORIDADE — anotadas em 16/12/2026 (a partir do estudo dos “Folio”; o dono quer ver estas primeiro)

Comparação feita lendo os READMEs de Folio-OCR (vorojar), Sōta Folio (xinhuayu, AGPL: só a ideia, nada de código) e
outros conversores chamados “Folio”. Conferido no nosso código: intervalo de páginas e “Ver original ao lado” já
existiam; sobraram estas duas lacunas, ambas pequenas, sem mexer em OCR, licença ou rede.

- [x] **FEITO em 20/12/2026 — PRIORIDADE 1 — Escolher páginas na tela, só para esta conversão** (ideia do Sōta Folio: testar um trecho antes do
      livro todo). Hoje a opção `pages` (“Páginas (ex.: 1-3,5)”, `engines.py:150`, aplicada em `pdf.py:1421`) só
      aparece no painel de opções do motor da janela Completa, vale para todo arquivo depois (fica nas configurações) e
      **o modo Simples não tem como escolher páginas**. Fazer: campo “Páginas (opcional)” junto do arquivo/lote, nos
      modos Simples e Completo, valendo só para a conversão atual e voltando vazio; reaproveita a opção `pages` (sem
      mexer no motor). Conferir: numeração do resultado e do “Ver original ao lado” quando só parte das páginas é lida;
      lote com vários PDFs (a mesma faixa vale para todos?); texto novo em `tr()` + `locale/en.json` e `es.json`;
      testes (Simples e Completo); `ESTRUTURA.md`. Esforço: ~½ dia.
- [x] **FEITO em 20/12/2026 (menos “páginas que trocaram de variante”, que o preparo ainda não registra) — PRIORIDADE 2 — Mais números no relatório do lote** (ideia do Sōta Folio: relatório da conversão). O
      `report.py` (CSV/HTML) mostra situação, motor, caracteres, imagens, segundos, páginas, velocidade, cobertura,
      páginas a revisar, avisos e erro. `report.metrics()` já calcula, e a dica da janela e o `--json` já usam, **páginas
      por OCR, páginas de texto, páginas em branco retiradas, palavras e tabelas** — falta pôr no relatório. Acrescentar
      também a contagem de trechos `[não inteligível]` (hoje só dentro do texto do aviso) e, quando o preparo adaptativo
      for usado, quantas páginas trocaram de variante (`preparo`). Só números que já existem; sem OCR novo.
      Conferir: cabeçalhos do CSV/HTML em pt/en/es, `projeto/` (contrato da API cita os campos; `tests/test_projeto.py`),
      teste novo em `tests/test_report.py`. Esforço: ~½ dia.
- Não entra: **OCR do Windows** (decisão do dono, 16/12/2026) e **modelo de visão para OCR** (Folio-OCR usa GLM-OCR via
  Ollama; já medido/descartado: PyTorch, 0,5–1 GB, lento em PC comum — ver itens do Granite-Docling acima).

## Anotadas em 14/12/2026 (a partir de repositórios que o dono mandou ver)

- [ ] **Servidor MCP: respostas longas em páginas** (ideia vista no Zword, github.com/sai2fast/zword, Apache-2.0, sem copiar
      código): o Zword devolve respostas pequenas, paginadas, para caber no contexto da IA. Só se alguém pedir.
- [ ] **Zword como ferramenta de conferência, só se precisar** (visto em 14/12/2026): é um descompilador de binários, não entra no
      Markinho. Já cobrimos “o binário fala com a internet?” com `packaging/sem_telemetria.py` (tabela de importações),
      `tests/monitor_rede.py` (strace) e `packaging/rede_permitida.txt`. Rodar o Zword num binário só se o monitor de rede
      acusar uma conexão que não sabemos explicar (precisa compilar com o Rust 1.98.1 pedido por ele; não há versão pronta).

## Anotadas em 18/12/2026 (comparação com outros projetos; nada de código copiado)

- [ ] **Stirling-PDF × Markinho** (github.com/Stirling-Tools/Stirling-PDF, “open-core”: núcleo MIT, mas as pastas
      `app/proprietary`, `app/saas`, `engine` e outras têm licença própria; usa PostHog para análise de uso): **complementares, não
      concorrentes**. Ele trabalha sobre o próprio PDF (juntar, dividir, girar, recortar, assinar, tarjar, comprimir, reparar,
      achatar, metadados, PDF/A, formulários, marca d'água, servidor com API e login); o Markinho trabalha sobre o conteúdo
      (Markdown, OCR, tabelas, fórmulas, anonimização, MCP, conferência). O PDF → Markdown do Stirling é básico (títulos, duas
      colunas, tabelas simples, listas, imagens; ~1.000 linhas). **Nenhuma lacuna a fechar**: as funções dele ficam fora do foco e
      esbarram na regra de licenças permissivas. Só como lembrete: “dividir por capítulos” e “tirar páginas em branco” já têm
      equivalente no Markinho (`--chunk-by`, `splitter`, remoção de páginas em branco na conversão).
- Vistos e descartados em 18/12/2026: **Crawl4AI** (Apache-2.0; rastreia a web, o Markinho não se comunica para fora),
  **Dify** (licença Apache modificada: exige licença comercial para multiusuário e proíbe tirar a logo), **Filee** (conversor
  de arquivos; só a ideia de filtrar os formatos de destino pelo tipo do arquivo, descartada por ganho pequeno),
  **Strata/Magnitude** (motores locais de IA; o Markinho só fala com o Ollama), **ConvertX** (servidor), **md2html** (skill de IA).

## Concorrentes vistos nas respostas das IAs (22/12/2026)

Fontes lidas: READMEs de Docling, MarkItDown, Marker, MinerU, OCRmyPDF, Presidio; blogs markdownconverters.com,
file2markdown.ai, jimmysong.io, quarrywise.com; páginas do PDF24, do PII Shield e do CK OCRmyPDF (Microsoft Store);
AnythingLLM. Os blogs são de empresas com conversor próprio pago (têm interesse); os números do Marker são dele mesmo.
- **Onde o Markinho se destaca**: único com janela + terminal + MCP, offline e sem Python; anonimização com dígito
  verificador (Presidio exige programar; PII Shield é pago, US$ 4,99, e só tarja, não converte para Markdown); casos
  brasileiros (PJe/SEI, ABNT); conferência lado a lado, nota de cobertura, alerta de ordens escondidas; 3 idiomas.
  Hospedados (file2markdown, LlamaParse, PDF24 online) mandam o arquivo para fora; MarkItDown tem partes que usam a web.
- **Onde melhorar**: (1) publicar nossos números de benchmark, honestos, com e sem a IA de layout (concorrentes citam
  números; os blogs comparam por velocidade e tabelas); (2) tabelas sem linhas e em escaneados (nosso ponto fraco);
  (3) formatos que o Docling tem e nós não: e-mail (.eml/.msg), áudio/vídeo (já em PENDENCIAS), Keynote/Numbers;
  (4) distribuição gratuita em lugares que as IAs citam: winget, Homebrew, Flathub (a Microsoft Store tem taxa a conferir);
  (5) página “Markinho + AnythingLLM/Ollama” (as IAs recomendam AnythingLLM para “documentos para a IA, sem nuvem”).
- Marker: código Apache-2.0; modelos grátis só para pesquisa, uso pessoal e startups abaixo de US$ 5 mi. Continua fora dos
  instaladores (regra 1: sem modelo com restrição comercial).

## Medição da anonimização (22/12/2026)
`tests/bench_anonimizacao/` (textos sintéticos em pt-BR, 700 dados). Resultado de uma execução:
Markinho sem pacote Nomes: 78,6% achados (nomes sem pista 0%); **com pacote Nomes: 100%** (os “4 vazamentos” da primeira conta eram erro do corretor: “São Paulo” e marcadores como [NASCIMENTO 1]), 0 iscas escondidas;
Presidio (spaCy pt_core_news_lg) como vem: 64,0% achados, 118/250 iscas escondidas; Presidio + 4 padrões de texto
escritos por nós (CPF, CNPJ, CEP, processo): 88,6%, 140/250 iscas. Presidio acha nomes sem pista (100%) e Markinho
dispensa o pacote só onde há pista. Ressalva: textos escritos por nós, perto do que o Markinho reconhece → só para comparar versões.
Não publicar como “melhor que o Presidio” sem textos reais de terceiros.

Conjunto DIFÍCIL (`dificil.json`: maiúsculas, tabela, só o primeiro nome, OCR, número sem pontuação, nome quebrado em linhas):
primeira rodada 74,5% — buracos reais: CPF com espaços do OCR (“123 . 456 . 789 - 09”) e celular sem pontuação (“celular 11999998888”).
Corrigidos (anonymize.py, com teste); depois 90,9%. **Resta:** nome quebrado em duas linhas (“sr.⏎Mariana⏎Gomes”, PDF em colunas) — não
corrigido de propósito: aceitar quebra de linha dentro do nome faria o programa engolir a primeira palavra da linha seguinte.
Aviso na janela e no terminal quando o pacote Nomes não está instalado: feito.

## Anotadas em 02/01/2027 (Calibre-Web-Automated, GPL: só ideias)
- [ ] **Avisar documento repetido na pasta monitorada:** se um arquivo com o mesmo conteúdo (hash) já foi convertido para a mesma
      pasta de saída, pular e avisar em vez de gerar `nome_2.md`. O registro do lote (`batch.py`) já guarda o hash.
- [ ] Cópia do original antes de mover/apagar (só se um dia a pasta monitorada passar a mover o arquivo convertido).
