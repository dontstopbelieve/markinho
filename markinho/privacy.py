# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 dontstopbelieve — Markinho
"""Texto de privacidade (Ajuda > Privacidade e relatório de erro).

O arquivo PRIVACIDADE.md na raiz do projeto é uma cópia deste texto (um teste confere que são iguais).
"""

TEXT = """# Privacidade e relatório de erro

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
"""

TEXT_EN = """# Privacy and error report

*Last updated: 22/12/2026. When this text changes, the change appears in the release notes.*

## Works without accessing anything outside your computer

Markinho was made to convert everything **on your computer**, with no need for the internet. It has
no feature that sends documents, text, images or file names, has no telemetry (it does not “count”
what you do) and does not check for updates on its own. **It does not use the internet for anything**:
it downloads neither models nor updates. The AI models come inside the installer or in official extra packs,
checked by their fingerprint (SHA-256), and no outside command changes how the program works.
Since your documents never reach us, there is nothing to sell, rent or share.

- Image description uses the **Ollama installed on your computer** (a local address); no online
  service is called.
- **Extra packs** (e.g. Layout AI; OCR extra languages; Formulas): you download the .zip in your browser, or the
  Windows installer downloads it if you tick the option — only the pack is downloaded, nothing is sent.
  Markinho only checks and unpacks the file, without going online.
- The server for AI assistants (MCP) only opens the folders you authorized and only writes if you
  allow it.
- Since it does not check for updates, Markinho **reminds you every 2 months** to look at the releases
  page on GitHub (Help > Check for updates…). The page only opens if you click; the reminder can be
  turned off.
- Your settings (engine, options, last folders used) are saved only on your computer, in the
  system user settings. Markinho **does not keep a list of opened files or the names of your documents**;
  it only remembers the last **folders** used, your list of names to anonymize and which file is your
  standard list. To erase that: **Help › Forget saved folders and lists…**.
- Markinho counts, only on your computer, how many pages you have converted, to show an occasional
  thank-you with an invitation to support the project (starting at 100 pages, once per milestone; after
  30,000, every 5,000). This number is never sent to anyone.
- **Copy for AI** and **Export as AI skill** only prepare the text or the files on your computer.
  When **you** paste that text or use the skill in an online assistant (ChatGPT, Claude.ai,
  Gemini…), the content goes to that service, under its own rules. For confidential documents,
  anonymize first or use an assistant that runs on your computer.
- **What is outside Markinho's control:** what happens to files after they are saved depends on your
  computer and other programs — for example folders synced to the cloud (OneDrive, Google Drive,
  iCloud, Dropbox), backups, antivirus or an e-mail you send. For confidential documents, save the
  result in a folder that is not synced.
- To **resume interrupted batches**, Markinho writes, in its own internal folder (not in your folder), a
  record with fingerprints (SHA-256) of the files and settings — without the names or paths of the
  original files and without the error texts. **When the batch finishes, the record is deleted.** The queue still to be converted stays in the user
  settings until the batch finishes.

## Anonymize

The **Anonymize personal data** option replaces CPF, CNPJ, e-mails, phone numbers, names from your
list and other data with markers, and removes author, dates and hidden data from images. It runs on
your computer and only keeps the link between “[PESSOA 1]” and the real name if you ask (“Save the
mapping table” option, in a separate file that you should keep somewhere safe). The detection
rules are made for Brazilian documents (CPF, CNPJ, PIS, voter ID, CNJ case numbers, Brazilian phone
numbers); e-mails, credit cards and your own list work for any language.

In **your list**, upper case, lower case and accents make no difference (“joão”, “JOÃO” and “Joao”
are the same), but **each variation must be written**: “João da Silva” does not hide “João”,
“Sr. Silva” or “J. Silva”. Write all the forms, one per line.

**Disclaimer:** automatic anonymization is never 100%. Markinho is not responsible for data that is
not found or that is replaced by mistake; **it is up to the user to review the anonymized file
before any use or sharing.** Replacing names with markers is *pseudonymization* — under data
protection laws (such as Brazil's LGPD or the GDPR), the text may still be personal data if the
context shows who it is about.

This is not legal advice, and using Markinho does not certify compliance with the LGPD, the GDPR or any other law:
deciding what may be shared remains the user's responsibility.

## The error report

When a conversion fails, Markinho keeps the error **in memory, only while the program is open**.
Nothing is written to disk or sent automatically. In **Help > Generate error report…** you see the
whole report, can hide the file names and decide whether to save it, copy it or send it to
support.

**What the report contains**

- Markinho version; Python and Qt versions.
- Operating system, number of processors, memory, system language, screen size and scale.
- Available conversion engines (installed or not).
- What is turned on: how many folders the AI assistant (MCP) can use — **without the paths** —, whether it
  can write, installed extra packs and how many AI-alert decisions are remembered.
- Your Markinho settings, **without folders and paths** (for anonymization, only the options; the list of
  names you typed never goes in).
- A summary of each document open in the window, **numbers and types only**: engine, time, result size,
  number of warnings and pages to review, text coverage, character fixes, anonymization and the AI
  manipulation alert (how many alerts, of which kind, and your decision). **The alert passages and the
  text of the warnings are not included.**
- For each error since the program was opened: time, file name (it can be replaced with
  “arquivo1.pdf”), type and size, the error message, technical details (where the program failed)
  and the settings used in that conversion (engine, options, images, profile).
- The program's latest internal messages, with paths and the computer user name left out.

**What the report never contains**

- The content of your documents (text, tables, images).
- Full folders and file paths.
- Your user name on the computer.

## Do I need to agree to anything?

There is no automatic collection: the report only exists on the screen until you decide what to do
with it. If you choose to send it to support, it will be used **only to understand and fix the
problem**. Check the text before sending: if a file name is
confidential, tick “Hide file names”.

## Contact, website and applicable law

**Contact about your data.** Markinho does not receive data from its users: your documents and settings stay on your
computer. If you write to us at **markinhoconverter@gmail.com** or open an *issue* on GitHub, your contact details
will be used only to reply. That address is a **Gmail** account: messages are stored on Google's servers and are also
handled under Google's Privacy Policy (https://policies.google.com/privacy?hl=en). GitHub *issues* are **public** and
follow GitHub's rules: do not put personal data or excerpts of confidential documents in them — use e-mail instead.

**Website and downloads.** Markinho's website and downloads are hosted on **GitHub** (GitHub Pages and Releases),
which records access data like any website — for example, the visitor's internet address — under the GitHub General
Privacy Statement (https://docs.github.com/en/site-policy/privacy-policies/github-general-privacy-statement). The
website uses no cookies, visit counters or trackers.

**Applicable law.** This text and the way Markinho works were prepared under Brazilian law, in particular the General
Data Protection Law (LGPD, Law No. 13,709/2018). Anyone using Markinho in another country is responsible for complying
with the data protection laws and other rules in force there, where they are stricter. If any rule where you are
prohibits or restricts the use of Markinho, do not use it.

*This text describes how the program works; it is not legal advice.*
"""


TEXT_ES = """# Privacidad e informe de error

*Última actualización: 22/12/2026. Cuando este texto cambie, el cambio aparecerá en las notas de la versión.*

## Funciona sin acceder a nada fuera de su equipo

Markinho se hizo para convertir todo **en su equipo**, sin necesidad de internet. No tiene ninguna
función que envíe documentos, textos, imágenes ni nombres de archivos, no tiene telemetría (no
“cuenta” lo que usted hace) y no busca actualizaciones por su cuenta. **No usa internet para nada**:
no descarga modelos ni actualizaciones. Los modelos de IA vienen dentro del instalador o en paquetes extra oficiales,
verificados por su huella digital (SHA-256), y ninguna orden externa cambia el funcionamiento del programa.
Como sus documentos nunca llegan a nosotros, no hay nada que vender, alquilar ni compartir.

- La descripción de imágenes usa el **Ollama instalado en su equipo** (una dirección local); no se
  llama a ningún servicio en línea.
- **Paquetes extra** (p. ej., IA de diseño; Idiomas extra del OCR; Fórmulas): usted descarga el .zip con el navegador, o el
  instalador de Windows lo descarga si marca la opción — solo se descarga el paquete, no se envía nada.
  Markinho solo verifica y descomprime el archivo, sin acceder a internet.
- El servidor para asistentes de IA (MCP) solo abre las carpetas que usted autorizó y solo escribe
  si usted lo permite.
- Como no busca actualizaciones, Markinho **le recuerda cada 2 meses** que consulte la página de
  versiones en GitHub (Ayuda > Buscar actualizaciones…). La página solo se abre si usted hace clic; el
  recordatorio se puede desactivar.
- Su configuración (motor, opciones, últimas carpetas usadas) se guarda solo en su equipo, en la
  configuración de usuario del sistema. Markinho **no guarda la lista de archivos abiertos ni los nombres
  de los documentos**; solo recuerda las últimas **carpetas** usadas, su lista de nombres para anonimizar y
  cuál es su lista estándar. Para borrarlo: **Ayuda › Olvidar carpetas y listas guardadas…**.
- Markinho cuenta, solo en su equipo, cuántas páginas ha convertido, para mostrar de vez en
  cuando un agradecimiento con la invitación a apoyar el proyecto (a partir de 100 páginas, una vez en cada
  hito; después de 30.000, cada 5.000). Ese número nunca se envía a nadie.
- **Copiar para IA** y **Exportar como skill para IA** solo preparan el texto o los archivos en su
  equipo. Cuando **usted** pega ese texto o usa la skill en un asistente en línea (ChatGPT,
  Claude.ai, Gemini…), el contenido va a ese servicio, según sus propias reglas. Para documentos
  confidenciales, anonimice antes o use un asistente que se ejecute en su equipo.
- **Lo que queda fuera del control de Markinho:** lo que pasa con los archivos después de guardados
  depende de su equipo y de otros programas — por ejemplo carpetas sincronizadas con la nube
  (OneDrive, Google Drive, iCloud, Dropbox), copias de seguridad, antivirus o un correo que usted
  envíe. Para documentos confidenciales, guarde el resultado en una carpeta que no se sincronice.
- Para **reanudar lotes interrumpidos**, Markinho guarda, en su carpeta interna (no en su carpeta), un
  registro con huellas (SHA-256) de los archivos y de la configuración — sin el nombre ni la ruta de los
  archivos originales y sin el texto de los errores. **Cuando el lote termina, el registro se borra.** La cola que faltaba convertir
  queda en la configuración del usuario hasta que el lote termina.

## Anonimizar

La opción **Anonimizar datos personales** reemplaza CPF, CNPJ, correos, teléfonos, nombres de su
lista y otros datos por marcadores, y quita el autor, las fechas y los datos ocultos de las
imágenes. Se ejecuta en su equipo y solo guarda la relación entre “[PESSOA 1]” y el nombre real si usted lo
pide (opción “Guardar la tabla de correspondencia”, en un archivo aparte que debe guardar en un lugar seguro). Las
reglas de detección están hechas para documentos brasileños (CPF, CNPJ, PIS, título de elector,
número de proceso del CNJ, teléfonos de Brasil); los correos, las tarjetas de crédito y su propia
lista funcionan en cualquier idioma.

En **su lista**, mayúsculas, minúsculas y acentos no importan (“josé”, “JOSÉ” y “Jose” son
iguales), pero **hay que escribir cada variante**: “Juan Pérez” no oculta “Juan”, “Sr. Pérez” ni
“J. Pérez”. Escriba todas las formas, una por línea.

**Aviso:** la anonimización automática nunca es 100 %. Markinho no se responsabiliza por datos que
no se encuentren o que se reemplacen por error; **le corresponde al usuario revisar el archivo
anonimizado antes de cualquier uso o difusión.** Reemplazar nombres por marcadores es
*seudonimización* — según las leyes de protección de datos (como el RGPD o la LGPD de Brasil), el
texto puede seguir siendo un dato personal si el contexto muestra de quién se trata.

Esto no es asesoramiento jurídico, y usar Markinho no certifica el cumplimiento del RGPD, la LGPD ni ninguna otra ley:
decidir qué puede compartirse sigue siendo responsabilidad del usuario.

## El informe de error

Cuando una conversión falla, Markinho guarda el error **en memoria, solo mientras el programa está
abierto**. No se escribe nada en el disco ni se envía nada automáticamente. En **Ayuda > Generar
informe de error…** usted ve el informe completo, puede ocultar los nombres de los archivos y
decide si lo guarda, lo copia o lo envía al soporte.

**Qué contiene el informe**

- Versión de Markinho; versiones de Python y Qt.
- Sistema operativo, número de procesadores, memoria, idioma del sistema, tamaño y escala de la
  pantalla.
- Motores de conversión disponibles (instalados o no).
- Lo que está activado: cuántas carpetas puede usar el asistente de IA (MCP) — **sin las rutas** —, si
  puede guardar, paquetes adicionales instalados y cuántas decisiones de alerta de IA se recuerdan.
- Su configuración de Markinho, **sin carpetas ni rutas** (de la anonimización, solo las opciones; la lista
  de nombres que usted escribió nunca entra).
- Un resumen de cada documento abierto en la ventana, **solo con números y tipos**: motor, tiempo, tamaño
  del resultado, cantidad de avisos y de páginas a revisar, cobertura del texto, correcciones de
  caracteres, anonimización y la alerta de manipulación de la IA (cuántas alertas, de qué tipo y su
  decisión). **Los fragmentos de las alertas y el texto de los avisos no entran.**
- Para cada error desde que se abrió el programa: hora, nombre del archivo (puede cambiarse por
  “arquivo1.pdf”), tipo y tamaño, el mensaje de error, detalles técnicos (dónde falló el programa)
  y la configuración usada en esa conversión (motor, opciones, imágenes, perfil).
- Los últimos mensajes internos del programa, sin rutas y sin el nombre del usuario del equipo.

**Qué nunca contiene el informe**

- El contenido de sus documentos (texto, tablas, imágenes).
- Carpetas y rutas completas de los archivos.
- Su nombre de usuario en el equipo.

## ¿Tengo que aceptar algo?

No hay recopilación automática: el informe solo existe en la pantalla hasta que usted decida qué
hacer con él. Si decide enviarlo al soporte, se usará **solo para entender y corregir el
problema**. Revise el texto antes de enviarlo: si algún nombre de
archivo es confidencial, marque “Ocultar los nombres de los archivos”.

## Contacto, sitio web y legislación

**Contacto sobre sus datos.** Markinho no recibe datos de quienes lo usan: sus documentos y su configuración quedan en
su equipo. Si nos escribe a **markinhoconverter@gmail.com** o abre una *issue* en GitHub, su contacto se usará solo
para responder. Esa dirección es una cuenta de **Gmail**: los mensajes se guardan en los servidores de Google y también
se tratan según la Política de Privacidad de Google (https://policies.google.com/privacy?hl=es). Las *issues* de
GitHub son **públicas** y siguen las reglas de GitHub: no ponga en ellas datos personales ni fragmentos de documentos
confidenciales; para eso, prefiera el correo.

**Sitio web y descargas.** El sitio de Markinho y los archivos de descarga están en **GitHub** (GitHub Pages y
Releases), que registra datos de acceso como cualquier sitio — por ejemplo, la dirección de internet de quien lo
visita —, según la Declaración de Privacidad de GitHub
(https://docs.github.com/es/site-policy/privacy-policies/github-general-privacy-statement). El sitio no usa cookies,
contadores de visitas ni rastreadores.

**Legislación aplicada.** Este texto y el funcionamiento de Markinho se prepararon con base en la legislación
brasileña, en especial la Ley General de Protección de Datos (LGPD, Ley n.º 13.709/2018). Quien use Markinho en otro
país es responsable de cumplir las leyes de protección de datos y las demás normas vigentes en ese lugar, cuando sean
más estrictas. Si alguna norma del lugar donde usted está prohíbe o restringe el uso de Markinho, no lo use.

*Este texto describe cómo funciona el programa; no es asesoramiento jurídico.*
"""


def text() -> str:
    """O texto no idioma da interface (português, inglês ou espanhol)."""
    from .i18n import language

    return {"pt": TEXT, "es": TEXT_ES}.get(language(), TEXT_EN)
