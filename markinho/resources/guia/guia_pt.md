# Guia do Markinho

Este guia mostra o que cada parte do Markinho faz e quando usar, com um exemplo em cada assunto.
Clique num assunto na lista ao lado para ir direto a ele.

## O que é o Markinho e por que usar

O Markinho transforma documentos (PDF, Word, Excel, PowerPoint, páginas da web, fotos, escaneados…) em
**Markdown**: um texto simples, organizado com títulos, listas e tabelas, que qualquer programa entende.

**Para que serve:**

- **Para usar com IA** (ChatGPT, Claude, Gemini…): a IA entende muito melhor um texto limpo do que um PDF.
  Exemplo: você tem um contrato de 40 páginas em PDF e quer que a IA resuma as cláusulas de multa. Converta
  no Markinho, copie o texto e cole na IA.
- **Para editar e reaproveitar**: o texto sai organizado, pronto para virar um documento novo no Word, um
  PDF ou uma página.
- **Com sigilo**: **tudo é feito no seu computador**, sem precisar de internet. Isso é
  importante para contratos, processos, prontuários e qualquer coisa confidencial.

## Primeiros passos: converter um documento

O jeito mais simples, em três passos (a barra no alto da janela mostra em que passo você está):

1. **Adicionar**: arraste o arquivo para a janela, ou clique em **Adicionar**.
2. **Converter**: com a opção **Converter ao adicionar** ligada (vem ligada), a conversão começa sozinha.
   Se estiver desligada, clique em **▶ Converter** (ou aperte **F5**).
3. **Salvar, copiar ou exportar**: o texto aparece na tela. Clique em **Salvar .md**, **Copiar** ou
   **Exportar…**.

**Exemplo:** arraste `contrato.pdf` para a janela → espere aparecer o ✔ na lista → clique em **Copiar** →
cole na IA ou num e-mail.

**Quer testar antes, sem usar um documento seu?** Na tela inicial, clique em **Experimente com um exemplo**:
o Markinho abre e converte um contrato fictício (com CPF, e-mail, telefone e uma tabela, todos inventados).
Dá para conferir o resultado, copiar, salvar e experimentar a anonimização à vontade.

**Modo Simples e modo Completo** (botões no alto, à direita): o **Simples** mostra só o essencial, ótimo
para quem está começando. O **Completo** mostra a lista de arquivos, as configurações e todas as
ferramentas. Dá para trocar a qualquer momento (atalhos **Ctrl+1** e **Ctrl+2**).

## Vários arquivos de uma vez

Arraste vários arquivos (ou uma pasta inteira, em **Arquivo › Adicionar pasta**). Eles entram na lista à
esquerda e são convertidos um por um.

- **Salvar todos**: grava todos os resultados de uma vez numa pasta que você escolher.
- **Juntar todos em um .md** (menu Ferramentas): junta tudo num arquivo só. Útil para mandar vários
  documentos de uma vez para a IA.
- **Se o computador desligar no meio**: ao abrir de novo, o Markinho oferece continuar de onde parou, sem
  refazer o que já estava pronto.

**Exemplo:** você recebeu 30 notas fiscais em PDF. Arraste todas, espere converter, clique em
**Salvar todos** e escolha a pasta.

## Botão direito do Windows (sem abrir o programa)

No Windows, clique com o botão direito num arquivo e escolha **Markinho › Converter para Markdown aqui**.
O arquivo `.md` aparece na mesma pasta, sem abrir a janela. Funciona com vários arquivos selecionados.

- No **Windows 11**, o menu fica em **Mostrar mais opções**.
- Para ligar ou desligar esse menu: **Ferramentas › Botão direito do Windows**.
- Ele usa as mesmas configurações que você deixou na janela.

**Exemplo:** na pasta Downloads, selecione cinco PDFs, botão direito › Markinho › Converter para Markdown
aqui. Pronto: cinco arquivos `.md` ao lado dos originais.

## Documentos escaneados e fotos (OCR)

Um documento escaneado é, na verdade, uma **foto** do texto. Para virar texto de verdade, o Markinho usa
**OCR** (reconhecimento de caracteres), que "lê" a imagem. Isso acontece sozinho quando o PDF não tem texto.

- **Idioma automático**: o Markinho reconhece se a página está em português, inglês, espanhol, francês,
  alemão, russo, chinês ou árabe (os últimos seis precisam do pacote extra de idiomas, veja adiante).
- **Letra miúda**: em páginas limpas com letra pequena, o Markinho usa um segundo leitor (PP-OCR), que
  acerta mais nesses casos.
- **Manuscrito antigo**: para documentos escritos à mão em português dos séculos XVI a XIX (processos, cartas,
  livros de registro), instale o pacote extra **Manuscrito** e escolha **Manuscrito** em Configurações › Motor
  de OCR. Ele devolve a grafia do documento ("naõ", "Juramto"), sem modernizar. Numa página típica erra cerca
  de 1 letra a cada 9; em páginas manchadas, mais.
- **Como escanear para ler melhor**: use **cor de 24 bits** (ou tons de cinza), **300 a 400 dpi**, página reta e
  bem iluminada, e salve em PDF ou PNG/TIFF. **Não** transforme em preto e branco nem “melhore” a imagem antes:
  isso apaga traços finos que o leitor aproveitaria. Letra miúda ou papel velho pedem 400 dpi.
- **Trechos que não dá para ler**: em Configurações (ou `--opt ocr_ilegivel=...`) você escolhe o que fazer com
  palavras de baixa confiança: nada (padrão), trocar por **[não inteligível]** ou manter o texto lido com um
  comentário `<!-- [não inteligível] -->`. O Markinho nunca inventa o que não leu e avisa quais páginas têm
  trechos assim.
- **Revise sempre**: o OCR pode errar letras, principalmente em papel velho, manchado ou torto. O Markinho
  avisa quando a leitura ficou fraca e diz quais páginas conferir.

**Exemplo:** você fotografou uma página de livro com o celular. Arraste a foto (JPG, PNG ou HEIC, a do iPhone) para a janela:
o texto aparece pronto para copiar.

## Qualidade, velocidade e motores

Nas configurações há três **modos**:

- **Rápido**: para muitos arquivos digitais (que já têm texto). Não lê escaneados.
- **Equilibrado** (padrão): o melhor para a maioria dos documentos.
- **Máxima qualidade**: mais lento, para PDFs difíceis (tabelas complicadas, artigos científicos). Com o pacote
  **IA de layout** instalado, usa uma IA que roda no seu computador.

Os **motores** são as diferentes "máquinas" de conversão. Deixe em **Automático**: o Markinho escolhe o
melhor para cada arquivo. Motores que não vêm no Markinho aparecem apagados na lista.

**Uso do computador** (Configurações › Opções avançadas › Desempenho): **Econômico** usa metade do processador
e deixa o computador folgado para outras coisas; **Equilibrado** (padrão) usa tudo menos um núcleo; **Máximo**
usa o processador inteiro e termina antes lotes grandes e escaneados. Em **Personalizado** você escolhe os números.

**Exemplo:** vai converter um processo escaneado de 300 páginas no fim do dia? Escolha **Máximo** e deixe rodando.

## Conferir o resultado

- **Ver original ao lado**: mostra o PDF original ao lado do texto. Ao rolar o texto, o original acompanha
  a página certa. Ótimo para conferir uma tabela ou um número.
- **Cobertura do texto** (Ferramentas › Cobertura do texto…): quando o original traz o texto dentro (PDF digital,
  Word, PowerPoint, planilhas), o Markinho mostra quanto das palavras dele apareceu no resultado — por exemplo
  **98,7%** — e lista os trechos que faltaram, com a página. **Por padrão o arquivo sai completo:** cabeçalhos,
  rodapés, números de página e carimbos ficam e contam na nota. Se você preferir tirá-los (bom para leitura corrida
  ou para levar a uma IA), clique em **Tirar repetidos e converter de novo** na mesma janela ou ligue, em
  Configurações › Motor, “remover cabeçalhos/rodapés repetidos” e “remover carimbos de assinatura eletrônica” (e, se quiser, “tirar páginas em branco”). Aí o
  que foi tirado **de propósito** fica fora da conta e aparece à parte — a escolha não mexe na nota; **Manter tudo e
  converter de novo** traz tudo de volta. Fórmulas, correções de caracteres e palavras coladas no original ainda
  podem baixar a nota sem erro real, e a nota não vê ordem trocada nem tabela desmontada. **É uma ajuda: mantenha
  sempre a conferência do seu documento.** Em escaneados, vale o aviso de confiança do OCR.
- **Visualização**: mostra o texto já formatado (títulos, negrito, tabelas), como vai ficar.
- **Sumário**: lista os títulos do documento; clique num título para ir até ele.
- **Correções**: mostra o que o Markinho consertou sozinho (acentos trocados, letras grudadas…).
- Você pode **editar** o texto direto na aba **Markdown** antes de salvar.
- **Texto riscado (tachado)**: riscado costuma querer dizer “revogado” ou “removido”. Quando o original tem trechos
  riscados, aparece uma **faixa amarela** com a escolha: **manter riscado** (padrão), **tirar**, **mover para o fim**
  (com a página), **etiqueta para IA** (“[riscado no original: …]”) ou **texto comum**; **Verificar um a um…** deixa
  escolher trecho por trecho. O padrão fica em Configurações › Saída › Texto riscado. No PDF o riscado é deduzido do
  traço desenhado por cima das letras: confira. **Copiar para IA** e os assistentes (MCP) recebem o riscado com
  etiqueta, para a IA não tomar o trecho como válido.

## Copiar e mandar para a IA

- **Copiar**: copia o texto para colar em qualquer lugar.
- **Para IA**: prepara o texto para ChatGPT, Claude, Gemini… Tira o que só atrapalha (imagens, marcas de
  página), conta o tamanho em **tokens** (a "régua" que as IAs usam) e, se for grande demais, divide em
  partes para colar uma por vez.
- **Só um pedaço**: selecione um trecho do texto antes de clicar em **Copiar** ou **Para IA** — só o
  trecho vai.

**Exemplo:** um relatório de 200 páginas não cabe numa conversa. Clique em **Para IA**, escolha o tamanho
das partes, copie a Parte 1, cole na IA, depois a Parte 2…

O Markinho não usa IA nem gasta nada aqui: ele só prepara o texto. Quem envia é você, ao colar.

## Exportar para Word, PDF e outros formatos

Clique em **Exportar…** para transformar o texto em **Word, PDF, HTML, ODT, PowerPoint, EPUB** e outros.

- **Modelo ABNT**: ao exportar para Word, dá para usar a formatação das normas ABNT (margens, fonte,
  espaçamento) — útil para trabalhos acadêmicos.
- O caminho inverso também funciona: abra um `.md` e exporte para Word.

**Exemplo:** você converteu um PDF antigo, corrigiu o texto e quer um Word editável. **Exportar… › Word**.

## Só as tabelas para Excel

Em **Exportar…**, os formatos **Excel — só as tabelas** e **CSV — só as tabelas** tiram apenas as tabelas do documento,
uma em cada aba, com os números já como números (dá para somar).

**Exemplo:** um extrato bancário em PDF vira uma planilha para você filtrar e somar os gastos.

## Anonimizar dados pessoais

Antes de mandar um documento para alguém (ou para uma IA), você pode **esconder os dados pessoais**.

- Marque **Anonimizar dados pessoais** nas configurações e clique em **Opções…**, ou use
  **Ferramentas › Anonimizar um arquivo Markdown…** para um arquivo já salvo.
- O Markinho encontra **CPF, CNPJ, PIS, título de eleitor, cartão** (conferindo o dígito verificador),
  **e-mail, telefone, CEP, endereço, data de nascimento, processo, OAB, RG** e **nomes** depois de pistas
  como "Sr.", "réu", "paciente". Também reconhece documentos de outros países (SSN dos EUA, DNI da Espanha,
  CUIT da Argentina, CURP do México…), para quem trabalha com estrangeiros.
- **Nomes sem pista** ("Ontem Maria Souza compareceu…", "Conversei com Rosa"): com o pacote extra **Nomes**
  instalado, um modelo de IA que roda no próprio computador acha também esses nomes. Nome completo some no texto
  todo; nome de uma palavra só ("Rosa", "Vitória") sai só onde o modelo viu uma pessoa (a cor e a cidade ficam).
  Leva cerca de 2 segundos por página. Ele também pode errar: revise sempre.
- **Sua lista**: escreva nomes que ele não acharia sozinho, um por linha. Para separar por tipo, crie
  **rótulos**: uma linha `[EMPRESA]` faz os nomes de baixo virarem `[EMPRESA 1]`, `[EMPRESA 2]`… (ou use o
  botão **Novo rótulo…**).
- **Aviso do que sobrou**: se ficar algo que ainda ajude a descobrir a pessoa (um endereço, uma idade), o
  Markinho avisa. Tirar só o nome não basta.
- **Lista padrão (arquivo .txt)**: se você trabalha sempre com o mesmo cliente ou com documentos
  padronizados, guarde os nomes que sempre devem sair num arquivo .txt (mesmo formato da lista, com
  rótulos) e escolha-o em **Escolher lista padrão…**. Ele vale sempre, junto com a caixa, que fica para o que
  for diferente. Depois, **Juntar à lista padrão** acrescenta à lista padrão o que você escreveu na caixa, sem
  repetir (guardando uma cópia `.bak` da versão anterior), e **Salvar em arquivo…** grava só as entradas novas
  num arquivo separado. Se o arquivo sumir, o Markinho avisa e usa só a caixa.
- **Esquecer**: em **Ajuda › Esquecer pastas e listas guardadas…** você apaga as últimas pastas usadas e, se
  quiser, a lista de nomes e a escolha da lista padrão (o arquivo .txt não é apagado).
- **Tabela de correspondência** (opcional): guarda num arquivo separado quem é `[PESSOA 1]`, para você
  poder desfazer depois. Guarde esse arquivo em lugar seguro, longe do documento.

**Exemplo:** "O réu João da Silva, CPF 123.456.789-09, mora na Rua das Flores, 123" vira
"O réu [PESSOA 1], CPF [CPF 1], mora na [ENDEREÇO 1]".

**Importante:** a anonimização automática nunca é 100%. **Revise sempre** o resultado antes de compartilhar.

## Colar e converter

Copie um texto de uma página da web, do Word ou de um e-mail e clique em **Colar** (ou **Ctrl+Shift+V**):
vira Markdown na hora. Se você copiar uma **imagem** (um print da tela), o Markinho lê o texto dela.

**Exemplo:** você tirou um print de uma tabela num site. Copie o print e clique em **Colar**.

## Dividir e juntar

- **Dividir por títulos** (Ferramentas): corta um documento grande em vários arquivos, um por capítulo.
- **Juntar todos em um .md** (Ferramentas): faz o contrário, junta vários num só.

**Exemplo:** uma apostila de 300 páginas vira 12 arquivos, um por capítulo, para estudar por partes.

## Comparar duas versões

**Ferramentas › Comparar duas versões…** mostra o que mudou entre dois documentos: o que entrou, o que saiu
e o que foi alterado, palavra por palavra.

**Exemplo:** o fornecedor mandou o "contrato revisado". Compare com o anterior e veja o que eles
mudaram.

## Pasta monitorada

**Ferramentas › Pasta monitorada…**: você escolhe uma pasta, e todo arquivo que cair nela é convertido
sozinho, enquanto o Markinho estiver aberto (e o que chegou com ele fechado é convertido ao abrir).

**Exemplo:** aponte para a pasta onde o scanner salva os documentos. Cada página escaneada vira texto
automaticamente.

## Usar com assistentes de IA

- **Exportar como skill para IA** (Ferramentas): transforma um documento grande (um manual, uma norma) num
  pacote que assistentes como o Claude conseguem consultar por partes.
- **Assistentes de IA (MCP)** (Ferramentas): deixa programas como Claude Desktop, Cursor, VS Code, Windsurf,
  Gemini CLI, Codex ou LM Studio converterem arquivos pelo Markinho — só nas pastas que você autorizar, e só
  gravando se você permitir. Escolha o assistente e clique em **Ligar** (depois, feche e abra o assistente). Em
  documentos longos, o assistente lê primeiro o sumário e só as partes que precisa, o que gasta menos tokens. Marque
  **Sempre anonimizar o que o assistente lê** para esconder CPF, nomes e e-mails antes de ele ver o texto. Para
  assistentes de terminal sem MCP, use **Instruções para outros assistentes (AGENTS.md)**.
- **Copiar manual para a IA** (na mesma janela): copia um texto que explica à IA como o Markinho funciona e como
  se conectar a ele. Cole na conversa e pergunte “Como ligo o Markinho aqui?”: ela explica os passos exatos para a
  versão dela, e **quem faz a mudança é você** (o manual diz a ela para não mexer em arquivos nem rodar comandos).
  Serve para qualquer assistente, mesmo um que não está na lista ou mudou de versão — e é o que fazer se, depois de
  ligar, o assistente não enxergar o Markinho.
- **Alerta de manipulação da IA (prompt injection):** se o documento tiver texto que você não vê (letra branca,
  oculta, minúscula ou atrás de uma imagem), frases que dão ordens à IA (mesmo disfarçadas), links que podem levar seus dados para fora ou caracteres invisíveis, aparece uma **faixa vermelha** e a
  conversão daquele arquivo **para até você decidir**. Cada alerta tem o seu botão **Ignorar este alerta**
  (se for alarme falso, aquele trecho fica); embaixo, **Tirar os trechos e continuar** (tira os que você não
  ignorou) ou **Ignorar todos os alertas e continuar**. **Rever os alertas** traz todos de volta.
  Para ler o alerta: **clique no trecho** e ele fica marcado em amarelo no texto; passe o mouse para ver o
  trecho inteiro (ou clique em **ver tudo**); clique em **Página N** (ou em **Ver no original — página N**)
  para abrir o original naquela página. Antes disso nada daquele arquivo é salvo, copiado ou entregue a uma IA. Num
  lote, só os arquivos com alerta param; os outros seguem, e no fim a janela mostra os prontos e os que esperam
  você. O Markinho lembra a decisão para aquele arquivo. Para tirar sempre, sem perguntar, marque **Tirar texto
  escondido** nas Configurações. **O Markinho não garante pegar todas as tentativas e também pode dar alarme
  falso** — confira o trecho (botão **Ver no original**) antes de decidir. O alerta vem ligado; para desligar,
  desmarque **Alerta de manipulação da IA** nas Configurações (ou a opção `--sem-alerta-ia` no
  terminal). Para os assistentes de IA (MCP) ele fica sempre ligado.
- **Nada entra no Markinho, só sai:** a IA usa o Markinho, mas não consegue mudá-lo. Se o arquivo de pastas for
  alterado fora do programa (por exemplo, por uma IA), o Markinho ignora e a janela avisa: confira as pastas e
  clique em **Salvar**.

## Pacotes extras

Alguns recursos usados por poucas pessoas vêm à parte, para o instalador ficar menor
(**Ferramentas › Pacotes extras…**):

- **IA de layout**: liga o motor Docling, que entende páginas difíceis (artigos científicos, tabelas complicadas,
  várias colunas). A conversão fica mais lenta; para Word, Excel e PDFs simples não precisa.
- **Idiomas extras do OCR**: ler escaneados em espanhol, francês, alemão, russo, chinês e árabe.
- **Fórmulas e código** (precisa da IA de layout): transformar equações em texto editável (LaTeX).
- **Nomes**: na anonimização, achar também nomes de pessoas sem pista (veja "Anonimizar dados pessoais").
- **Manuscrito**: ler letra de mão antiga em português (veja "Documentos escaneados e fotos (OCR)").

Baixe o arquivo `.zip` uma vez (pelo navegador) e clique em **Instalar de um arquivo…**. Depois funciona
sem internet. O instalador do Windows também oferece esses pacotes durante a instalação.

**Qual instalar?** Na instalação (Windows) e na primeira abertura do programa, o Markinho pergunta **que tipo de
documento você mais vai converter** e recomenda o pacote certo: escaneados em outros idiomas → Idiomas do OCR;
artigos científicos com fórmulas → IA de layout e Fórmulas. Para contratos, processos e relatórios, não
precisa de nenhum. Dá para refazer a pergunta em **Ferramentas › Assistente inicial**.

**Exemplo:** você converte artigos de física para estudar. Responda "Artigos científicos": o Markinho liga o
modo Máxima qualidade e indica os pacotes IA de layout e Fórmulas, que transformam as equações em texto editável.

## Aparência e acessibilidade

- **Modelo da janela**: **Central** (o padrão: menu lateral, faixa com documento, fila, velocidade, motor e MCP no
  alto, cartão do resultado e rodapé do lote) ou **Clássico** (a janela de antes, com barra de ferramentas e as
  etapas ① ② ③). Os dois têm **tema claro, escuro e alto contraste** (preto, branco e amarelo) ou o do sistema.
- Para trocar rápido: botão **Aparência** no alto da janela (ou menu **Exibir › Aparência**). Para tudo de uma
  vez: **Aparência e acessibilidade…** — modelo, tema, **fonte**, **tamanho das letras** (80% a 200%) e
  **espaço entre as letras**. Muda na hora; **Cancelar** volta ao que era e **Voltar ao padrão** desfaz tudo.
- Atalhos: **Ctrl+Alt+=** letras maiores, **Ctrl+Alt+−** letras menores (a janela inteira). O texto do documento
  também tem o seu tamanho: **A− / A+** ao lado das abas (Ctrl + / Ctrl −).
- **Fontes livres** que já vêm com o programa: **Atkinson Hyperlegible** (letras fáceis de distinguir, feita
  pelo Braille Institute para baixa visão), **OpenDyslexic** (para quem tem dislexia) e **JetBrains Mono**
  (letras de mesma largura). Valem só dentro do Markinho; nada é instalado no computador.
- **Leitores de tela** (NVDA, Narrador, VoiceOver, Orca): todos os botões do menu lateral têm nome e explicação,
  chegam pelo **Tab** e funcionam com Enter/Espaço. A faixa do alto e o cartão do resultado também recebem o
  Tab e leem um resumo (por exemplo, “Documento: contrato.pdf; Fila: 2/3…”). No rodapé do lote, cada arquivo
  diz o seu estado em palavras (pronto, na fila, esperando decisão…), não só pela cor.

## Privacidade e sigilo

- **Não precisa acessar nada fora do seu computador.** O Markinho funciona sem internet, não tem propaganda e
  não "conta" o que você faz. Cuidado só com pastas sincronizadas com a nuvem (OneDrive, Google Drive…): o que
  for salvo nelas é copiado pelo programa da nuvem, não pelo Markinho.
- Ele **não procura atualizações sozinho**: de tempos em tempos, lembra você de conferir a página do projeto.
- Se der um problema, **Ajuda › Gerar relatório de erro…** cria um arquivo **sem o conteúdo dos seus
  documentos** para você mandar, se quiser.
- Ao **colar** um texto numa IA da internet, aí sim o texto vai para aquele serviço. Para documentos
  sigilosos, anonimize antes.

## Recursos que passam despercebidos

- **PDF com senha**: o Markinho pede a senha numa janela (e tenta de novo se errar). No terminal: `--senha`.
- **PDF incompleto ou danificado**: ele recupera as páginas inteiras que conseguir ler e avisa quantas foram.
- **Só algumas páginas**: o campo **Páginas (opcional)** (na tela inicial do modo Simples e no painel da esquerda do
  Completo) aceita `1-3,5`. Vale para PDF, e a conferência de cobertura conta só essas páginas.
- **Novo documento**: o botão **Novo documento** (ou Arquivo › Novo documento em branco) abre um Markdown vazio para
  escrever ou colar e depois **Exportar…**.
- **Mais formatos**: na janela de exportação, Word, PDF, HTML, ODT, EPUB, PowerPoint e RTF vêm primeiro; LaTeX, Typst,
  AsciiDoc e os outros formatos menos comuns ficam depois do separador **Mais formatos**. O Word leva as imagens junto.
- **Avisos que não são erro** (sem o ícone ⚠): o Markinho informa o que viu, por exemplo *Tabelas nas páginas 3, 5*
  (a **IA de layout** lê tabelas difíceis melhor), *Codificação do arquivo: UTF-16* (qualquer texto em UTF-16, Windows,
  cirílico, japonês… sai sempre em **UTF-8**), *Fim de linha: Windows (CRLF)* (o resultado usa LF), *Arquivo de texto
  grande* e *Tabela grande* (CSV e Excel com 10 mil linhas ou mais).
- **Relatório do lote** (Ferramentas): uma linha por arquivo, com palavras, tabelas, páginas lidas por OCR, páginas de
  texto, páginas em branco tiradas e trechos não inteligíveis.
- **Correções**: a aba mostra o nome de cada caractere invisível tirado (por exemplo, “espaço de largura zero (U+200B)”).
- **Anonimização**: sem o pacote de nomes, o Markinho avisa que podem sobrar nomes de pessoas; CPF ou CNPJ com dígito
  verificador errado também contam como risco.
- **Terminal**: `--cobertura-minima 98` (falha se a cobertura ficar abaixo), `--substituir 'Rascunho=>Final'`
  (troca no Markdown pronto, com expressão regular, pode repetir), `--retomar` (continua um lote parado) e `--senha`.

## Problemas comuns

- **"Nenhum texto reconhecido"**: o arquivo é escaneado e o OCR está desligado, ou a imagem está muito ruim.
  Confira em configurações se o OCR está ligado e tente o modo **Máxima qualidade**.
- **Letras trocadas ou sem acento**: abra a aba **Correções** e confira; se for escaneado, a qualidade da
  imagem conta muito.
- **A tabela saiu bagunçada**: tente o modo **Máxima qualidade** (com o pacote IA de layout, acerta
  mais tabelas) ou exporte **só as tabelas** para Excel.
- **Demorou para abrir na primeira vez**: é normal logo depois de instalar (o antivírus do Windows examina os
  arquivos). Clique uma vez e espere a telinha "Abrindo o Markinho…".
- **Equações**: as do Word, do PowerPoint e do LibreOffice saem em LaTeX (`$x^2$` no meio do texto,
  `$$…$$` quando destacadas). Em PDF digital (feito no computador, como artigos do LaTeX), o
  Markinho reconhece as fórmulas pelas fontes de matemática; as grandes, de várias linhas, e as de
  PDF escaneado saem melhores com os pacotes **IA de layout** e **Fórmulas**.
- **Quer ver uma versão nova?** **Ajuda › Procurar atualizações…** abre a página com as versões.

## Críticas e sugestões

Se algo ficou confuso, faltou uma função ou apareceu um erro, conte para a gente.

- **Ajuda › Críticas e sugestões…** abre uma janelinha com dois caminhos:
  - **GitHub** (precisa de conta gratuita): abre um formulário já com a versão e o sistema preenchidos. A
    conversa fica pública e ajuda outras pessoas com a mesma dúvida.
  - **E-mail**: escreva para **markinhoconverter@gmail.com**, sem precisar de conta.
- **Relatório técnico** (opcional): marque **Levar junto o relatório técnico** para mandar os erros desde que
  o programa foi aberto, com os nomes dos arquivos trocados (arquivo1.pdf…). Se houve erro, ele já vem marcado.
  Quando é grande demais para o link, o Markinho copia e avisa: é só colar com **Ctrl+V**.
- **Erro com um arquivo específico?** Anexe uma cópia **sem dados pessoais** (no GitHub, arraste para a caixa
  de texto; no e-mail, como anexo).
- Vai junto só a versão do programa e o sistema (e o relatório, se marcado) — **nunca seus documentos**. Não anexe documentos sigilosos;
  para mostrar um exemplo, use um arquivo sem dados pessoais.
- Ideias são muito bem-vindas, mas o Markinho não aceita código de outras pessoas (tem um único autor).

**Exemplo:** "Converto extratos todo mês e queria que o Markinho somasse as colunas" → **Sugerir uma melhoria**.
