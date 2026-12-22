# Privacidade e relatório de erro

*Última atualização: 22/12/2026. Quando este texto mudar, a mudança aparece nas notas da versão.*

## Funciona sem acessar nada fora do seu computador

O Markinho foi feito para converter tudo **no seu computador**, sem precisar de internet. Ele não
tem nenhuma função que envie documentos, textos, imagens ou nomes de arquivos, não tem telemetria
(não “conta” o que você faz) e não procura atualizações sozinho. **Ele não usa a internet para nada**:
não baixa modelos nem atualizações. Os modelos de IA vêm dentro do instalador ou em pacotes extras oficiais,
conferidos pela impressão digital (SHA-256), e nenhuma ordem de fora muda o funcionamento do programa.
Como os seus documentos nunca chegam até nós, não há o que vender, alugar ou compartilhar.

- A descrição de imagens usa o **Ollama instalado no seu computador** (endereço local); nenhum
  serviço on-line é chamado.
- **Pacotes extras** (ex.: IA de layout; Idiomas extras do OCR; Fórmulas): você baixa o .zip pelo navegador, ou o instalador do
  Windows baixa se você marcar a opção — só o pacote é baixado, nada é enviado. O Markinho apenas confere
  e descompacta o arquivo, sem acessar a internet.
- O servidor para assistentes de IA (MCP) só abre as pastas que você autorizou e só grava se você
  permitir.
- Como não procura atualizações, o Markinho **lembra você a cada 2 meses** de conferir a página de
  versões no GitHub (Ajuda > Procurar atualizações…). A página só abre se você clicar; o lembrete
  pode ser desligado.
- As suas configurações (motor, opções, últimas pastas usadas) ficam salvas apenas no seu
  computador, nas configurações do usuário do sistema. O Markinho **não guarda a lista de arquivos abertos
  nem os nomes dos documentos**; ele lembra só as últimas **pastas** usadas, a sua lista de nomes para
  anonimizar e qual é a sua lista padrão. Para apagar isso: **Ajuda › Esquecer pastas e listas guardadas…**.
- O Markinho conta, só no seu computador, quantas páginas você já converteu, para mostrar de vez em
  quando um agradecimento com o convite para apoiar o projeto (a partir de 100 páginas, uma vez em cada
  marco; depois de 30.000, a cada 5.000). Esse número nunca é enviado a ninguém.
- **Copiar para IA** e **Exportar como skill para IA** só preparam o texto ou os arquivos no seu
  computador. Quando **você** cola esse texto ou usa a skill num assistente on-line (ChatGPT,
  Claude.ai, Gemini…), o conteúdo passa a ir para esse serviço, conforme as regras dele. Para
  documentos sigilosos, anonimize antes ou use um assistente que rode no seu computador.
- **O que fica fora do controle do Markinho:** o que acontece com os arquivos depois de salvos depende
  do seu computador e de outros programas — por exemplo, pastas sincronizadas com a nuvem (OneDrive,
  Google Drive, iCloud, Dropbox), backup, antivírus ou um e-mail que você mande. Para documentos
  sigilosos, salve o resultado numa pasta que não seja sincronizada.
- Para **retomar lotes interrompidos**, o Markinho grava, na pasta interna dele (não na sua pasta), um
  registro com impressões digitais (SHA-256) dos arquivos e das configurações — sem o nome nem o caminho
  dos arquivos originais e sem o texto dos erros. **Quando o lote termina, o registro é apagado.** A fila que faltava converter fica
  nas configurações do usuário até o lote terminar.

## Anonimizar

A opção **Anonimizar dados pessoais** troca CPF, CNPJ, e-mails, telefones, nomes da sua lista e
outros dados por marcadores, e tira autor, datas e dados escondidos das imagens. Ela roda no seu
computador e só guarda a correspondência entre “[PESSOA 1]” e o nome verdadeiro se você pedir (opção
“Salvar a tabela de correspondência”, num arquivo separado que você deve guardar em local seguro).

Na **sua lista**, maiúsculas, minúsculas e acentos não fazem diferença (“joão”, “JOÃO” e “Joao” são
iguais), mas **cada variação precisa ser escrita**: “João da Silva” não esconde “João”, “Sr. Silva”
nem “J. Silva”. Coloque todas as formas, uma por linha.

**Aviso de responsabilidade:** a anonimização automática nunca é 100%. O Markinho não se
responsabiliza por dados que deixarem de ser encontrados ou que forem trocados por engano; **cabe ao
usuário revisar o arquivo anonimizado antes de qualquer uso ou compartilhamento.** Trocar nomes por
marcadores é uma *pseudonimização* — para a LGPD, o texto ainda pode ser dado pessoal se der para
descobrir de quem se trata pelo contexto.

Isto não é aconselhamento jurídico, e usar o Markinho não certifica conformidade com a LGPD, o GDPR ou qualquer
outra lei: decidir o que pode ser compartilhado continua sendo responsabilidade de quem usa.

## O relatório de erro

Quando uma conversão falha, o Markinho guarda o erro **na memória, só enquanto o programa está
aberto**. Nada é gravado em disco nem enviado automaticamente. Em **Ajuda > Gerar relatório de
erro…** você vê o relatório inteiro, pode esconder os nomes dos arquivos e decide se salva, copia
ou manda para o suporte.

**O que o relatório contém**

- Versão do Markinho; versão do Python e do Qt.
- Sistema operacional, quantidade de processadores, memória, idioma do sistema, tamanho e escala
  da tela.
- Motores de conversão disponíveis (instalados ou não).
- Recursos ligados: quantas pastas o assistente de IA (MCP) pode usar — **sem os caminhos** —, se pode
  gravar, pacotes extras instalados e quantas decisões de alerta de IA estão lembradas.
- Suas configurações do Markinho, **sem pastas e caminhos** (da anonimização, só as opções; a lista de
  nomes que você digitou nunca entra).
- Um resumo de cada documento aberto na janela, **só com números e tipos**: motor, tempo, tamanho do
  resultado, quantidade de avisos e de páginas a revisar, cobertura do texto, correções de caracteres,
  anonimização e o alerta de manipulação da IA (quantos alertas, de que tipo e a sua decisão). **Os
  trechos dos alertas e o texto dos avisos não entram.**
- Para cada erro desde que o programa foi aberto: horário, nome do arquivo (pode ser trocado por
  “arquivo1.pdf”), tipo e tamanho, a mensagem de erro, detalhes técnicos (onde o programa falhou)
  e a configuração usada naquela conversão (motor, opções, imagens, perfil).
- As últimas mensagens internas do programa, com caminhos e o nome do usuário do computador
  omitidos.

**O que o relatório nunca contém**

- O conteúdo dos seus documentos (texto, tabelas, imagens).
- Pastas e caminhos completos dos arquivos.
- O nome do seu usuário no computador.

## Preciso concordar com alguma coisa?

Não há coleta automática: o relatório só existe na tela até você decidir o que fazer com ele.
Se você escolher mandá-lo ao suporte, ele será usado **apenas para entender e corrigir o
problema**. Confira o texto antes de enviar: se algum nome de
arquivo for confidencial, marque “Esconder os nomes dos arquivos”.

## Contato, site e legislação

**Contato sobre seus dados.** O Markinho não recebe dados de quem usa: seus documentos e configurações ficam no seu
computador. Se você nos escrever pelo e-mail **markinhoconverter@gmail.com** ou abrir uma *issue* no GitHub, o seu
contato será usado só para responder. Esse e-mail é uma conta do **Gmail**: as mensagens ficam guardadas nos
servidores do Google e são tratadas também conforme a Política de Privacidade do Google
(https://policies.google.com/privacy?hl=pt-BR). As *issues* do GitHub são **públicas** e seguem as regras do GitHub:
não coloque nelas dados pessoais nem trechos de documentos sigilosos — para isso, prefira o e-mail.

**Site e downloads.** O site do Markinho e os arquivos para baixar ficam no **GitHub** (GitHub Pages e Releases), que
registra dados de acesso como qualquer site — por exemplo, o endereço de internet de quem visita —, conforme a
Declaração de Privacidade do GitHub
(https://docs.github.com/pt/site-policy/privacy-policies/github-general-privacy-statement). O site não usa cookies,
contadores de visita nem rastreadores.

**Legislação aplicada.** Este texto e o funcionamento do Markinho foram preparados com base na legislação brasileira,
em especial a Lei Geral de Proteção de Dados (Lei nº 13.709/2018). Quem usa o Markinho em outro país é responsável
por observar as leis de proteção de dados e as demais normas vigentes nesse lugar, quando forem mais restritivas.
Se alguma norma do lugar onde você está proibir ou restringir o uso do Markinho, não o use.

*Este texto descreve como o programa funciona; não é uma orientação jurídica.*
