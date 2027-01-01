; Instalador do Markinho para Windows (Inno Setup 6).
; Gere com: python packaging/build.py inno
; Instalador único (12/12/2026). Mesmo AppId de sempre: instalar por cima substitui a versão anterior (inclusive
; as antigas edições PADRÃO e COMPLETA).

#ifndef AppVersion
  #define AppVersion "1.0.0"
#endif
#ifndef SourceDir
  #define SourceDir "..\..\build\dist\Markinho"
#endif
#ifndef OutputDir
  #define OutputDir "..\..\release"
#endif
#ifndef OutputName
  #define OutputName "Markinho-" + AppVersion + "-setup"
#endif
#ifndef IconFile
  #define IconFile "..\icons\markinho.ico"
#endif

#if defined(PackLayoutFile) || defined(PackFormulasFile) || defined(PackIdiomasFile) || defined(PackNomesFile) || defined(PackManuscritoFile)
  #define HasPacks
#endif

[Setup]
AppId={{6F1C2B9E-3D4A-4E8B-9C7D-2A5F0E1B3C4D}
AppName=Markinho
AppComments=Conversor Markdown
AppVersion={#AppVersion}
AppVerName=Markinho {#AppVersion}
AppPublisher=dontstopbelieve
AppPublisherURL=https://github.com/dontstopbelieve/markinho
AppSupportURL=https://github.com/dontstopbelieve/markinho/issues
DefaultDirName={autopf}\Markinho
DefaultGroupName=Markinho
DisableProgramGroupPage=yes
; o usuário escolhe: instalar só para si (sem senha de administrador) ou para todos
PrivilegesRequired=lowest
PrivilegesRequiredOverridesAllowed=dialog
OutputDir={#OutputDir}
OutputBaseFilename={#OutputName}
SetupIconFile={#IconFile}
UninstallDisplayIcon={app}\Markinho.exe
Compression=lzma2/ultra64
SolidCompression=yes
WizardStyle=modern
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
ChangesEnvironment=yes
LicenseFile=termos.rtf
; janela de escolha do idioma, com o português marcado (o primeiro da lista), seja qual for o idioma do Windows
ShowLanguageDialog=yes
LanguageDetectionMethod=none

[Languages]
Name: "brazilianportuguese"; MessagesFile: "compiler:Languages\BrazilianPortuguese.isl"; LicenseFile: "termos.rtf"
Name: "english"; MessagesFile: "compiler:Default.isl"; LicenseFile: "termos_en.rtf"
Name: "spanish"; MessagesFile: "compiler:Languages\Spanish.isl"; LicenseFile: "termos_es.rtf"

[Messages]
; a janela de idioma aparece antes da escolha: texto em português e, depois, em inglês
brazilianportuguese.SelectLanguageTitle=Idioma da instalação / Setup language
brazilianportuguese.SelectLanguageLabel=Escolha o idioma da instalação:%nChoose the setup language:
english.SelectLanguageTitle=Idioma da instalação / Setup language
english.SelectLanguageLabel=Escolha o idioma da instalação:%nChoose the setup language:
spanish.SelectLanguageTitle=Idioma da instalação / Setup language
spanish.SelectLanguageLabel=Escolha o idioma da instalação:%nChoose the setup language:
spanish.FinishedLabel=Markinho se ha instalado.%n%nConsejo: para anclarlo a la barra de tareas, abra Markinho, haga clic derecho en su icono de la barra de tareas y elija “Anclar a la barra de tareas”.%n%nPara convertir sin abrir el programa: clic derecho en el archivo > Markinho (en Windows 11, en “Mostrar más opciones”).
brazilianportuguese.FinishedLabel=O Markinho foi instalado.%n%nDica: para fixá-lo na barra de tarefas, abra o Markinho, clique com o botão direito no ícone dele na barra de tarefas e escolha “Fixar na barra de tarefas”.%n%nPara converter sem abrir o programa: botão direito no arquivo > Markinho (no Windows 11, em “Mostrar mais opções”).
english.FinishedLabel=Markinho has been installed.%n%nTip: to pin it to the taskbar, open Markinho, right-click its taskbar icon and choose “Pin to taskbar”.%n%nTo convert without opening the program: right-click a file > Markinho > Convert to Markdown here (on Windows 11, under “Show more options”).
#ifdef HasPacks
  #ifdef PackIdiomasFile
    #define TxtIdiomasPt "Idiomas extras do OCR: lê escaneados e fotos em espanhol, francês, alemão, russo, chinês e árabe. Vale a pena para quem recebe documentos escaneados nesses idiomas; dispensável para documentos digitais (PDF com texto, Word) e escaneados só em português ou inglês.%n%n"
    #define TxtIdiomasEn "OCR extra languages: reads scans and photos in Spanish, French, German, Russian, Chinese and Arabic. Worth it if you receive scanned documents in those languages; not needed for digital documents (PDF with text, Word) or scans only in Portuguese or English.%n%n"
    #define TxtIdiomasEs "Idiomas extra del OCR: lee escaneados y fotos en español, francés, alemán, ruso, chino y árabe. Vale la pena para quien recibe documentos escaneados en esos idiomas; prescindible para documentos digitales (PDF con texto, Word) y escaneados solo en portugués o inglés.%n%n"
  #else
    #define TxtIdiomasPt ""
    #define TxtIdiomasEn ""
    #define TxtIdiomasEs ""
  #endif
  #ifdef PackLayoutFile
    #define TxtLayoutPt "IA de layout: liga o motor Docling, que entende a página (colunas, tabelas complexas) e acerta mais em PDFs difíceis. Vale a pena para artigos, relatórios com muitas tabelas e revistas; dispensável para Word, Excel e PDFs simples.%n%n"
    #define TxtLayoutEn "Layout AI: turns on the Docling engine, which understands the page (columns, complex tables) and does better on hard PDFs. Worth it for papers, table-heavy reports and magazines; not needed for Word, Excel and simple PDFs.%n%n"
    #define TxtLayoutEs "IA de diseño: activa el motor Docling, que entiende la página (columnas, tablas complejas) y acierta más en PDF difíciles. Vale la pena para artículos, informes con muchas tablas y revistas; prescindible para Word, Excel y PDF simples.%n%n"
  #else
    #define TxtLayoutPt ""
    #define TxtLayoutEn ""
    #define TxtLayoutEs ""
  #endif
  #ifdef PackFormulasFile
    #define TxtFormulasPt "Fórmulas e código: converte equações em texto editável (LaTeX) e reconhece código de programação. Vale a pena para artigos científicos, teses e apostilas de exatas; dispensável para contratos, processos, relatórios e documentos de escritório.%n%n"
    #define TxtFormulasEn "Formulas and code: turns equations into editable text (LaTeX) and recognizes programming code. Worth it for scientific papers, theses and STEM material; not needed for contracts, reports and office documents.%n%n"
    #define TxtFormulasEs "Fórmulas y código: convierte ecuaciones en texto editable (LaTeX) y reconoce código de programación. Vale la pena para artículos científicos, tesis y apuntes de ciencias; prescindible para contratos, expedientes, informes y documentos de oficina.%n%n"
  #else
    #define TxtFormulasPt ""
    #define TxtFormulasEn ""
    #define TxtFormulasEs ""
  #endif
brazilianportuguese.SelectComponentsLabel2=Que tipo de documento você mais vai converter? Escolha na lista acima e o instalador marca os pacotes extras que ajudam (ou escolha à mão). Os pacotes são opcionais: instale só o que for usar. Cada um fica no computador e funciona sem internet; dá para instalar depois em Ferramentas > Pacotes extras.%n%n{#TxtLayoutPt}{#TxtIdiomasPt}{#TxtFormulasPt}Os pacotes marcados são baixados do GitHub agora (só o pacote: nenhum documento seu é enviado). Sem internet? Coloque o arquivo .zip do pacote na mesma pasta deste instalador.
english.SelectComponentsLabel2=What kind of document will you convert the most? Choose it in the list above and the installer ticks the extra packs that help (or choose them yourself). The packs are optional: install only what you will use. Each one stays on your computer and works offline; you can also install them later in Tools > Extra packs.%n%n{#TxtLayoutEn}{#TxtIdiomasEn}{#TxtFormulasEn}Ticked packs are downloaded from GitHub now (only the pack: none of your documents is sent). Offline? Put the pack's .zip file in the same folder as this installer.
spanish.SelectComponentsLabel2=¿Qué tipo de documento va a convertir más? Elíjalo en la lista de arriba y el instalador marca los paquetes extra que ayudan (o elíjalos a mano). Los paquetes son opcionales: instale solo lo que vaya a usar. Cada uno queda en el equipo y funciona sin internet; también puede instalarlos después en Herramientas > Paquetes extra.%n%n{#TxtLayoutEs}{#TxtIdiomasEs}{#TxtFormulasEs}Los paquetes marcados se descargan de GitHub ahora (solo el paquete: no se envía ninguno de sus documentos). ¿Sin internet? Ponga el archivo .zip del paquete en la misma carpeta que este instalador.
#endif

#ifdef HasPacks
; Pacotes extras: a pessoa marca o que quer. Se o .zip estiver na mesma pasta deste instalador, ele é
; usado sem internet; senão, o instalador baixa das Releases e confere o SHA-256. Quem descompacta e
; confere arquivo por arquivo é o próprio Markinho (--instalar-pacote), depois de instalado.
; Os tipos de instalação são TIPOS DE DOCUMENTO: a pessoa diz o que vai converter e o instalador marca os
; pacotes que ajudam (o tipo também fica gravado para o assistente inicial do programa já abrir com ele).
#ifdef PackIdiomasFile
  #define TIdi "idiomas "
#else
  #define TIdi ""
#endif
#if defined(PackFormulasFile) || defined(PackLayoutFile)
  #define TCien "ciencia "
#else
  #define TCien ""
#endif
[Types]
Name: "diaadia"; Description: "{cm:TypeEveryday}"
#ifdef PackIdiomasFile
Name: "idiomas"; Description: "{cm:TypeLanguages}"
#endif
#if defined(PackFormulasFile) || defined(PackLayoutFile)
Name: "ciencia"; Description: "{cm:TypeScience}"
#endif
Name: "tudo"; Description: "{cm:TypeAll}"
Name: "escolher"; Description: "{cm:TypeCustom}"; Flags: iscustom

[Components]
Name: "programa"; Description: "{cm:CompProgram}"; Types: diaadia {#TIdi}{#TCien}tudo escolher; Flags: fixed
#ifdef PackLayoutFile
Name: "layout"; Description: "{cm:CompLayout,{#PackLayoutSize}}"; Types: ciencia tudo
#endif
#ifdef PackIdiomasFile
Name: "idiomas"; Description: "{cm:CompIdiomas,{#PackIdiomasSize}}"; Types: idiomas tudo
#endif
#ifdef PackFormulasFile
Name: "formulas"; Description: "{cm:CompFormulas,{#PackFormulasSize}}"; Types: ciencia tudo
#endif
#ifdef PackNomesFile
Name: "nomes"; Description: "{cm:CompNomes,{#PackNomesSize}}"; Types: tudo
#endif
#ifdef PackManuscritoFile
Name: "manuscrito"; Description: "{cm:CompManuscrito,{#PackManuscritoSize}}"; Types: tudo
#endif

#endif
[Tasks]
Name: "desktopicon"; Description: "{cm:TaskDesktop}"; GroupDescription: "{cm:GroupShortcuts}"
Name: "contextmenu"; Description: "{cm:TaskContext}"; GroupDescription: "{cm:GroupIntegration}"
Name: "addtopath"; Description: "{cm:TaskPath}"; GroupDescription: "{cm:GroupIntegration}"; Flags: unchecked

[Files]
Source: "{#SourceDir}\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{group}\Markinho"; Filename: "{app}\Markinho.exe"
Name: "{group}\Markinho (terminal)"; Filename: "{cmd}"; Parameters: "/k ""{app}\markinho-cli.exe"" --help"; WorkingDir: "{userdocs}"
Name: "{group}\Desinstalar Markinho"; Filename: "{uninstallexe}"
Name: "{autodesktop}\Markinho"; Filename: "{app}\Markinho.exe"; Tasks: desktopicon

[Registry]
; idioma da interface = idioma escolhido na instalação (QSettings: HKCU\Software\Markinho\Markinho, chave ui/lang)
Root: HKCU; Subkey: "Software\Markinho\Markinho\ui"; ValueType: string; ValueName: "lang"; ValueData: "pt"; Languages: brazilianportuguese; Flags: createvalueifdoesntexist
Root: HKCU; Subkey: "Software\Markinho\Markinho\ui"; ValueType: string; ValueName: "lang"; ValueData: "en"; Languages: english; Flags: createvalueifdoesntexist
Root: HKCU; Subkey: "Software\Markinho\Markinho\ui"; ValueType: string; ValueName: "lang"; ValueData: "es"; Languages: spanish; Flags: createvalueifdoesntexist
#ifdef HasPacks
; tipo de documento escolhido na instalação → o assistente inicial do programa já abre com ele marcado
Root: HKCU; Subkey: "Software\Markinho\Markinho\ui"; ValueType: string; ValueName: "doc_kind"; ValueData: "dia_a_dia"; Check: SetupTypeIs('diaadia')
Root: HKCU; Subkey: "Software\Markinho\Markinho\ui"; ValueType: string; ValueName: "doc_kind"; ValueData: "idiomas"; Check: SetupTypeIs('idiomas')
Root: HKCU; Subkey: "Software\Markinho\Markinho\ui"; ValueType: string; ValueName: "doc_kind"; ValueData: "cientificos"; Check: SetupTypeIs('ciencia')
Root: HKCU; Subkey: "Software\Markinho\Markinho\ui"; ValueType: string; ValueName: "doc_kind"; ValueData: "tudo"; Check: SetupTypeIs('tudo')
#endif
; Botão direito: submenu “Markinho”. Documentos: “Converter para Markdown…” (escolhe onde salvar),
; “Converter para Markdown aqui” (sem perguntar) e “Abrir no Markinho”. Arquivos .md: “Converter Markdown
; para…” (Word, PDF, HTML…). No Windows 11 aparece em “Mostrar mais opções” (o menu novo exige pacote assinado).
Root: HKA; Subkey: "Software\Classes\SystemFileAssociations\.pdf\shell\Markinho"; ValueType: string; ValueName: "MUIVerb"; ValueData: "Markinho"; Flags: uninsdeletekey; Tasks: contextmenu
Root: HKA; Subkey: "Software\Classes\SystemFileAssociations\.pdf\shell\Markinho"; ValueType: string; ValueName: "SubCommands"; ValueData: ""; Tasks: contextmenu
Root: HKA; Subkey: "Software\Classes\SystemFileAssociations\.pdf\shell\Markinho"; ValueType: string; ValueName: "Icon"; ValueData: "{app}\Markinho.exe"; Tasks: contextmenu
Root: HKA; Subkey: "Software\Classes\SystemFileAssociations\.pdf\shell\Markinho\shell\1perguntar"; ValueType: string; ValueName: ""; ValueData: "{cm:CtxAsk}"; Tasks: contextmenu
Root: HKA; Subkey: "Software\Classes\SystemFileAssociations\.pdf\shell\Markinho\shell\1perguntar"; ValueType: string; ValueName: "MultiSelectModel"; ValueData: "Player"; Tasks: contextmenu
Root: HKA; Subkey: "Software\Classes\SystemFileAssociations\.pdf\shell\Markinho\shell\1perguntar\command"; ValueType: string; ValueName: ""; ValueData: """{app}\Markinho.exe"" --converter-para-md ""%1"""; Tasks: contextmenu
Root: HKA; Subkey: "Software\Classes\SystemFileAssociations\.pdf\shell\Markinho\shell\2aqui"; ValueType: string; ValueName: ""; ValueData: "{cm:CtxHere}"; Tasks: contextmenu
Root: HKA; Subkey: "Software\Classes\SystemFileAssociations\.pdf\shell\Markinho\shell\2aqui"; ValueType: string; ValueName: "MultiSelectModel"; ValueData: "Player"; Tasks: contextmenu
Root: HKA; Subkey: "Software\Classes\SystemFileAssociations\.pdf\shell\Markinho\shell\2aqui\command"; ValueType: string; ValueName: ""; ValueData: """{app}\Markinho.exe"" --converter-aqui ""%1"""; Tasks: contextmenu
Root: HKA; Subkey: "Software\Classes\SystemFileAssociations\.pdf\shell\Markinho\shell\3abrir"; ValueType: string; ValueName: ""; ValueData: "{cm:CtxOpen}"; Tasks: contextmenu
Root: HKA; Subkey: "Software\Classes\SystemFileAssociations\.pdf\shell\Markinho\shell\3abrir"; ValueType: string; ValueName: "MultiSelectModel"; ValueData: "Player"; Tasks: contextmenu
Root: HKA; Subkey: "Software\Classes\SystemFileAssociations\.pdf\shell\Markinho\shell\3abrir\command"; ValueType: string; ValueName: ""; ValueData: """{app}\Markinho.exe"" ""%1"""; Tasks: contextmenu
Root: HKA; Subkey: "Software\Classes\SystemFileAssociations\.docx\shell\Markinho"; ValueType: string; ValueName: "MUIVerb"; ValueData: "Markinho"; Flags: uninsdeletekey; Tasks: contextmenu
Root: HKA; Subkey: "Software\Classes\SystemFileAssociations\.docx\shell\Markinho"; ValueType: string; ValueName: "SubCommands"; ValueData: ""; Tasks: contextmenu
Root: HKA; Subkey: "Software\Classes\SystemFileAssociations\.docx\shell\Markinho"; ValueType: string; ValueName: "Icon"; ValueData: "{app}\Markinho.exe"; Tasks: contextmenu
Root: HKA; Subkey: "Software\Classes\SystemFileAssociations\.docx\shell\Markinho\shell\1perguntar"; ValueType: string; ValueName: ""; ValueData: "{cm:CtxAsk}"; Tasks: contextmenu
Root: HKA; Subkey: "Software\Classes\SystemFileAssociations\.docx\shell\Markinho\shell\1perguntar"; ValueType: string; ValueName: "MultiSelectModel"; ValueData: "Player"; Tasks: contextmenu
Root: HKA; Subkey: "Software\Classes\SystemFileAssociations\.docx\shell\Markinho\shell\1perguntar\command"; ValueType: string; ValueName: ""; ValueData: """{app}\Markinho.exe"" --converter-para-md ""%1"""; Tasks: contextmenu
Root: HKA; Subkey: "Software\Classes\SystemFileAssociations\.docx\shell\Markinho\shell\2aqui"; ValueType: string; ValueName: ""; ValueData: "{cm:CtxHere}"; Tasks: contextmenu
Root: HKA; Subkey: "Software\Classes\SystemFileAssociations\.docx\shell\Markinho\shell\2aqui"; ValueType: string; ValueName: "MultiSelectModel"; ValueData: "Player"; Tasks: contextmenu
Root: HKA; Subkey: "Software\Classes\SystemFileAssociations\.docx\shell\Markinho\shell\2aqui\command"; ValueType: string; ValueName: ""; ValueData: """{app}\Markinho.exe"" --converter-aqui ""%1"""; Tasks: contextmenu
Root: HKA; Subkey: "Software\Classes\SystemFileAssociations\.docx\shell\Markinho\shell\3abrir"; ValueType: string; ValueName: ""; ValueData: "{cm:CtxOpen}"; Tasks: contextmenu
Root: HKA; Subkey: "Software\Classes\SystemFileAssociations\.docx\shell\Markinho\shell\3abrir"; ValueType: string; ValueName: "MultiSelectModel"; ValueData: "Player"; Tasks: contextmenu
Root: HKA; Subkey: "Software\Classes\SystemFileAssociations\.docx\shell\Markinho\shell\3abrir\command"; ValueType: string; ValueName: ""; ValueData: """{app}\Markinho.exe"" ""%1"""; Tasks: contextmenu
Root: HKA; Subkey: "Software\Classes\SystemFileAssociations\.doc\shell\Markinho"; ValueType: string; ValueName: "MUIVerb"; ValueData: "Markinho"; Flags: uninsdeletekey; Tasks: contextmenu
Root: HKA; Subkey: "Software\Classes\SystemFileAssociations\.doc\shell\Markinho"; ValueType: string; ValueName: "SubCommands"; ValueData: ""; Tasks: contextmenu
Root: HKA; Subkey: "Software\Classes\SystemFileAssociations\.doc\shell\Markinho"; ValueType: string; ValueName: "Icon"; ValueData: "{app}\Markinho.exe"; Tasks: contextmenu
Root: HKA; Subkey: "Software\Classes\SystemFileAssociations\.doc\shell\Markinho\shell\1perguntar"; ValueType: string; ValueName: ""; ValueData: "{cm:CtxAsk}"; Tasks: contextmenu
Root: HKA; Subkey: "Software\Classes\SystemFileAssociations\.doc\shell\Markinho\shell\1perguntar"; ValueType: string; ValueName: "MultiSelectModel"; ValueData: "Player"; Tasks: contextmenu
Root: HKA; Subkey: "Software\Classes\SystemFileAssociations\.doc\shell\Markinho\shell\1perguntar\command"; ValueType: string; ValueName: ""; ValueData: """{app}\Markinho.exe"" --converter-para-md ""%1"""; Tasks: contextmenu
Root: HKA; Subkey: "Software\Classes\SystemFileAssociations\.doc\shell\Markinho\shell\2aqui"; ValueType: string; ValueName: ""; ValueData: "{cm:CtxHere}"; Tasks: contextmenu
Root: HKA; Subkey: "Software\Classes\SystemFileAssociations\.doc\shell\Markinho\shell\2aqui"; ValueType: string; ValueName: "MultiSelectModel"; ValueData: "Player"; Tasks: contextmenu
Root: HKA; Subkey: "Software\Classes\SystemFileAssociations\.doc\shell\Markinho\shell\2aqui\command"; ValueType: string; ValueName: ""; ValueData: """{app}\Markinho.exe"" --converter-aqui ""%1"""; Tasks: contextmenu
Root: HKA; Subkey: "Software\Classes\SystemFileAssociations\.doc\shell\Markinho\shell\3abrir"; ValueType: string; ValueName: ""; ValueData: "{cm:CtxOpen}"; Tasks: contextmenu
Root: HKA; Subkey: "Software\Classes\SystemFileAssociations\.doc\shell\Markinho\shell\3abrir"; ValueType: string; ValueName: "MultiSelectModel"; ValueData: "Player"; Tasks: contextmenu
Root: HKA; Subkey: "Software\Classes\SystemFileAssociations\.doc\shell\Markinho\shell\3abrir\command"; ValueType: string; ValueName: ""; ValueData: """{app}\Markinho.exe"" ""%1"""; Tasks: contextmenu
Root: HKA; Subkey: "Software\Classes\SystemFileAssociations\.odt\shell\Markinho"; ValueType: string; ValueName: "MUIVerb"; ValueData: "Markinho"; Flags: uninsdeletekey; Tasks: contextmenu
Root: HKA; Subkey: "Software\Classes\SystemFileAssociations\.odt\shell\Markinho"; ValueType: string; ValueName: "SubCommands"; ValueData: ""; Tasks: contextmenu
Root: HKA; Subkey: "Software\Classes\SystemFileAssociations\.odt\shell\Markinho"; ValueType: string; ValueName: "Icon"; ValueData: "{app}\Markinho.exe"; Tasks: contextmenu
Root: HKA; Subkey: "Software\Classes\SystemFileAssociations\.odt\shell\Markinho\shell\1perguntar"; ValueType: string; ValueName: ""; ValueData: "{cm:CtxAsk}"; Tasks: contextmenu
Root: HKA; Subkey: "Software\Classes\SystemFileAssociations\.odt\shell\Markinho\shell\1perguntar"; ValueType: string; ValueName: "MultiSelectModel"; ValueData: "Player"; Tasks: contextmenu
Root: HKA; Subkey: "Software\Classes\SystemFileAssociations\.odt\shell\Markinho\shell\1perguntar\command"; ValueType: string; ValueName: ""; ValueData: """{app}\Markinho.exe"" --converter-para-md ""%1"""; Tasks: contextmenu
Root: HKA; Subkey: "Software\Classes\SystemFileAssociations\.odt\shell\Markinho\shell\2aqui"; ValueType: string; ValueName: ""; ValueData: "{cm:CtxHere}"; Tasks: contextmenu
Root: HKA; Subkey: "Software\Classes\SystemFileAssociations\.odt\shell\Markinho\shell\2aqui"; ValueType: string; ValueName: "MultiSelectModel"; ValueData: "Player"; Tasks: contextmenu
Root: HKA; Subkey: "Software\Classes\SystemFileAssociations\.odt\shell\Markinho\shell\2aqui\command"; ValueType: string; ValueName: ""; ValueData: """{app}\Markinho.exe"" --converter-aqui ""%1"""; Tasks: contextmenu
Root: HKA; Subkey: "Software\Classes\SystemFileAssociations\.odt\shell\Markinho\shell\3abrir"; ValueType: string; ValueName: ""; ValueData: "{cm:CtxOpen}"; Tasks: contextmenu
Root: HKA; Subkey: "Software\Classes\SystemFileAssociations\.odt\shell\Markinho\shell\3abrir"; ValueType: string; ValueName: "MultiSelectModel"; ValueData: "Player"; Tasks: contextmenu
Root: HKA; Subkey: "Software\Classes\SystemFileAssociations\.odt\shell\Markinho\shell\3abrir\command"; ValueType: string; ValueName: ""; ValueData: """{app}\Markinho.exe"" ""%1"""; Tasks: contextmenu
Root: HKA; Subkey: "Software\Classes\SystemFileAssociations\.rtf\shell\Markinho"; ValueType: string; ValueName: "MUIVerb"; ValueData: "Markinho"; Flags: uninsdeletekey; Tasks: contextmenu
Root: HKA; Subkey: "Software\Classes\SystemFileAssociations\.rtf\shell\Markinho"; ValueType: string; ValueName: "SubCommands"; ValueData: ""; Tasks: contextmenu
Root: HKA; Subkey: "Software\Classes\SystemFileAssociations\.rtf\shell\Markinho"; ValueType: string; ValueName: "Icon"; ValueData: "{app}\Markinho.exe"; Tasks: contextmenu
Root: HKA; Subkey: "Software\Classes\SystemFileAssociations\.rtf\shell\Markinho\shell\1perguntar"; ValueType: string; ValueName: ""; ValueData: "{cm:CtxAsk}"; Tasks: contextmenu
Root: HKA; Subkey: "Software\Classes\SystemFileAssociations\.rtf\shell\Markinho\shell\1perguntar"; ValueType: string; ValueName: "MultiSelectModel"; ValueData: "Player"; Tasks: contextmenu
Root: HKA; Subkey: "Software\Classes\SystemFileAssociations\.rtf\shell\Markinho\shell\1perguntar\command"; ValueType: string; ValueName: ""; ValueData: """{app}\Markinho.exe"" --converter-para-md ""%1"""; Tasks: contextmenu
Root: HKA; Subkey: "Software\Classes\SystemFileAssociations\.rtf\shell\Markinho\shell\2aqui"; ValueType: string; ValueName: ""; ValueData: "{cm:CtxHere}"; Tasks: contextmenu
Root: HKA; Subkey: "Software\Classes\SystemFileAssociations\.rtf\shell\Markinho\shell\2aqui"; ValueType: string; ValueName: "MultiSelectModel"; ValueData: "Player"; Tasks: contextmenu
Root: HKA; Subkey: "Software\Classes\SystemFileAssociations\.rtf\shell\Markinho\shell\2aqui\command"; ValueType: string; ValueName: ""; ValueData: """{app}\Markinho.exe"" --converter-aqui ""%1"""; Tasks: contextmenu
Root: HKA; Subkey: "Software\Classes\SystemFileAssociations\.rtf\shell\Markinho\shell\3abrir"; ValueType: string; ValueName: ""; ValueData: "{cm:CtxOpen}"; Tasks: contextmenu
Root: HKA; Subkey: "Software\Classes\SystemFileAssociations\.rtf\shell\Markinho\shell\3abrir"; ValueType: string; ValueName: "MultiSelectModel"; ValueData: "Player"; Tasks: contextmenu
Root: HKA; Subkey: "Software\Classes\SystemFileAssociations\.rtf\shell\Markinho\shell\3abrir\command"; ValueType: string; ValueName: ""; ValueData: """{app}\Markinho.exe"" ""%1"""; Tasks: contextmenu
Root: HKA; Subkey: "Software\Classes\SystemFileAssociations\.xlsx\shell\Markinho"; ValueType: string; ValueName: "MUIVerb"; ValueData: "Markinho"; Flags: uninsdeletekey; Tasks: contextmenu
Root: HKA; Subkey: "Software\Classes\SystemFileAssociations\.xlsx\shell\Markinho"; ValueType: string; ValueName: "SubCommands"; ValueData: ""; Tasks: contextmenu
Root: HKA; Subkey: "Software\Classes\SystemFileAssociations\.xlsx\shell\Markinho"; ValueType: string; ValueName: "Icon"; ValueData: "{app}\Markinho.exe"; Tasks: contextmenu
Root: HKA; Subkey: "Software\Classes\SystemFileAssociations\.xlsx\shell\Markinho\shell\1perguntar"; ValueType: string; ValueName: ""; ValueData: "{cm:CtxAsk}"; Tasks: contextmenu
Root: HKA; Subkey: "Software\Classes\SystemFileAssociations\.xlsx\shell\Markinho\shell\1perguntar"; ValueType: string; ValueName: "MultiSelectModel"; ValueData: "Player"; Tasks: contextmenu
Root: HKA; Subkey: "Software\Classes\SystemFileAssociations\.xlsx\shell\Markinho\shell\1perguntar\command"; ValueType: string; ValueName: ""; ValueData: """{app}\Markinho.exe"" --converter-para-md ""%1"""; Tasks: contextmenu
Root: HKA; Subkey: "Software\Classes\SystemFileAssociations\.xlsx\shell\Markinho\shell\2aqui"; ValueType: string; ValueName: ""; ValueData: "{cm:CtxHere}"; Tasks: contextmenu
Root: HKA; Subkey: "Software\Classes\SystemFileAssociations\.xlsx\shell\Markinho\shell\2aqui"; ValueType: string; ValueName: "MultiSelectModel"; ValueData: "Player"; Tasks: contextmenu
Root: HKA; Subkey: "Software\Classes\SystemFileAssociations\.xlsx\shell\Markinho\shell\2aqui\command"; ValueType: string; ValueName: ""; ValueData: """{app}\Markinho.exe"" --converter-aqui ""%1"""; Tasks: contextmenu
Root: HKA; Subkey: "Software\Classes\SystemFileAssociations\.xlsx\shell\Markinho\shell\3abrir"; ValueType: string; ValueName: ""; ValueData: "{cm:CtxOpen}"; Tasks: contextmenu
Root: HKA; Subkey: "Software\Classes\SystemFileAssociations\.xlsx\shell\Markinho\shell\3abrir"; ValueType: string; ValueName: "MultiSelectModel"; ValueData: "Player"; Tasks: contextmenu
Root: HKA; Subkey: "Software\Classes\SystemFileAssociations\.xlsx\shell\Markinho\shell\3abrir\command"; ValueType: string; ValueName: ""; ValueData: """{app}\Markinho.exe"" ""%1"""; Tasks: contextmenu
Root: HKA; Subkey: "Software\Classes\SystemFileAssociations\.xlsm\shell\Markinho"; ValueType: string; ValueName: "MUIVerb"; ValueData: "Markinho"; Flags: uninsdeletekey; Tasks: contextmenu
Root: HKA; Subkey: "Software\Classes\SystemFileAssociations\.xlsm\shell\Markinho"; ValueType: string; ValueName: "SubCommands"; ValueData: ""; Tasks: contextmenu
Root: HKA; Subkey: "Software\Classes\SystemFileAssociations\.xlsm\shell\Markinho"; ValueType: string; ValueName: "Icon"; ValueData: "{app}\Markinho.exe"; Tasks: contextmenu
Root: HKA; Subkey: "Software\Classes\SystemFileAssociations\.xlsm\shell\Markinho\shell\1perguntar"; ValueType: string; ValueName: ""; ValueData: "{cm:CtxAsk}"; Tasks: contextmenu
Root: HKA; Subkey: "Software\Classes\SystemFileAssociations\.xlsm\shell\Markinho\shell\1perguntar"; ValueType: string; ValueName: "MultiSelectModel"; ValueData: "Player"; Tasks: contextmenu
Root: HKA; Subkey: "Software\Classes\SystemFileAssociations\.xlsm\shell\Markinho\shell\1perguntar\command"; ValueType: string; ValueName: ""; ValueData: """{app}\Markinho.exe"" --converter-para-md ""%1"""; Tasks: contextmenu
Root: HKA; Subkey: "Software\Classes\SystemFileAssociations\.xlsm\shell\Markinho\shell\2aqui"; ValueType: string; ValueName: ""; ValueData: "{cm:CtxHere}"; Tasks: contextmenu
Root: HKA; Subkey: "Software\Classes\SystemFileAssociations\.xlsm\shell\Markinho\shell\2aqui"; ValueType: string; ValueName: "MultiSelectModel"; ValueData: "Player"; Tasks: contextmenu
Root: HKA; Subkey: "Software\Classes\SystemFileAssociations\.xlsm\shell\Markinho\shell\2aqui\command"; ValueType: string; ValueName: ""; ValueData: """{app}\Markinho.exe"" --converter-aqui ""%1"""; Tasks: contextmenu
Root: HKA; Subkey: "Software\Classes\SystemFileAssociations\.xlsm\shell\Markinho\shell\3abrir"; ValueType: string; ValueName: ""; ValueData: "{cm:CtxOpen}"; Tasks: contextmenu
Root: HKA; Subkey: "Software\Classes\SystemFileAssociations\.xlsm\shell\Markinho\shell\3abrir"; ValueType: string; ValueName: "MultiSelectModel"; ValueData: "Player"; Tasks: contextmenu
Root: HKA; Subkey: "Software\Classes\SystemFileAssociations\.xlsm\shell\Markinho\shell\3abrir\command"; ValueType: string; ValueName: ""; ValueData: """{app}\Markinho.exe"" ""%1"""; Tasks: contextmenu
Root: HKA; Subkey: "Software\Classes\SystemFileAssociations\.xls\shell\Markinho"; ValueType: string; ValueName: "MUIVerb"; ValueData: "Markinho"; Flags: uninsdeletekey; Tasks: contextmenu
Root: HKA; Subkey: "Software\Classes\SystemFileAssociations\.xls\shell\Markinho"; ValueType: string; ValueName: "SubCommands"; ValueData: ""; Tasks: contextmenu
Root: HKA; Subkey: "Software\Classes\SystemFileAssociations\.xls\shell\Markinho"; ValueType: string; ValueName: "Icon"; ValueData: "{app}\Markinho.exe"; Tasks: contextmenu
Root: HKA; Subkey: "Software\Classes\SystemFileAssociations\.xls\shell\Markinho\shell\1perguntar"; ValueType: string; ValueName: ""; ValueData: "{cm:CtxAsk}"; Tasks: contextmenu
Root: HKA; Subkey: "Software\Classes\SystemFileAssociations\.xls\shell\Markinho\shell\1perguntar"; ValueType: string; ValueName: "MultiSelectModel"; ValueData: "Player"; Tasks: contextmenu
Root: HKA; Subkey: "Software\Classes\SystemFileAssociations\.xls\shell\Markinho\shell\1perguntar\command"; ValueType: string; ValueName: ""; ValueData: """{app}\Markinho.exe"" --converter-para-md ""%1"""; Tasks: contextmenu
Root: HKA; Subkey: "Software\Classes\SystemFileAssociations\.xls\shell\Markinho\shell\2aqui"; ValueType: string; ValueName: ""; ValueData: "{cm:CtxHere}"; Tasks: contextmenu
Root: HKA; Subkey: "Software\Classes\SystemFileAssociations\.xls\shell\Markinho\shell\2aqui"; ValueType: string; ValueName: "MultiSelectModel"; ValueData: "Player"; Tasks: contextmenu
Root: HKA; Subkey: "Software\Classes\SystemFileAssociations\.xls\shell\Markinho\shell\2aqui\command"; ValueType: string; ValueName: ""; ValueData: """{app}\Markinho.exe"" --converter-aqui ""%1"""; Tasks: contextmenu
Root: HKA; Subkey: "Software\Classes\SystemFileAssociations\.xls\shell\Markinho\shell\3abrir"; ValueType: string; ValueName: ""; ValueData: "{cm:CtxOpen}"; Tasks: contextmenu
Root: HKA; Subkey: "Software\Classes\SystemFileAssociations\.xls\shell\Markinho\shell\3abrir"; ValueType: string; ValueName: "MultiSelectModel"; ValueData: "Player"; Tasks: contextmenu
Root: HKA; Subkey: "Software\Classes\SystemFileAssociations\.xls\shell\Markinho\shell\3abrir\command"; ValueType: string; ValueName: ""; ValueData: """{app}\Markinho.exe"" ""%1"""; Tasks: contextmenu
Root: HKA; Subkey: "Software\Classes\SystemFileAssociations\.ods\shell\Markinho"; ValueType: string; ValueName: "MUIVerb"; ValueData: "Markinho"; Flags: uninsdeletekey; Tasks: contextmenu
Root: HKA; Subkey: "Software\Classes\SystemFileAssociations\.ods\shell\Markinho"; ValueType: string; ValueName: "SubCommands"; ValueData: ""; Tasks: contextmenu
Root: HKA; Subkey: "Software\Classes\SystemFileAssociations\.ods\shell\Markinho"; ValueType: string; ValueName: "Icon"; ValueData: "{app}\Markinho.exe"; Tasks: contextmenu
Root: HKA; Subkey: "Software\Classes\SystemFileAssociations\.ods\shell\Markinho\shell\1perguntar"; ValueType: string; ValueName: ""; ValueData: "{cm:CtxAsk}"; Tasks: contextmenu
Root: HKA; Subkey: "Software\Classes\SystemFileAssociations\.ods\shell\Markinho\shell\1perguntar"; ValueType: string; ValueName: "MultiSelectModel"; ValueData: "Player"; Tasks: contextmenu
Root: HKA; Subkey: "Software\Classes\SystemFileAssociations\.ods\shell\Markinho\shell\1perguntar\command"; ValueType: string; ValueName: ""; ValueData: """{app}\Markinho.exe"" --converter-para-md ""%1"""; Tasks: contextmenu
Root: HKA; Subkey: "Software\Classes\SystemFileAssociations\.ods\shell\Markinho\shell\2aqui"; ValueType: string; ValueName: ""; ValueData: "{cm:CtxHere}"; Tasks: contextmenu
Root: HKA; Subkey: "Software\Classes\SystemFileAssociations\.ods\shell\Markinho\shell\2aqui"; ValueType: string; ValueName: "MultiSelectModel"; ValueData: "Player"; Tasks: contextmenu
Root: HKA; Subkey: "Software\Classes\SystemFileAssociations\.ods\shell\Markinho\shell\2aqui\command"; ValueType: string; ValueName: ""; ValueData: """{app}\Markinho.exe"" --converter-aqui ""%1"""; Tasks: contextmenu
Root: HKA; Subkey: "Software\Classes\SystemFileAssociations\.ods\shell\Markinho\shell\3abrir"; ValueType: string; ValueName: ""; ValueData: "{cm:CtxOpen}"; Tasks: contextmenu
Root: HKA; Subkey: "Software\Classes\SystemFileAssociations\.ods\shell\Markinho\shell\3abrir"; ValueType: string; ValueName: "MultiSelectModel"; ValueData: "Player"; Tasks: contextmenu
Root: HKA; Subkey: "Software\Classes\SystemFileAssociations\.ods\shell\Markinho\shell\3abrir\command"; ValueType: string; ValueName: ""; ValueData: """{app}\Markinho.exe"" ""%1"""; Tasks: contextmenu
Root: HKA; Subkey: "Software\Classes\SystemFileAssociations\.csv\shell\Markinho"; ValueType: string; ValueName: "MUIVerb"; ValueData: "Markinho"; Flags: uninsdeletekey; Tasks: contextmenu
Root: HKA; Subkey: "Software\Classes\SystemFileAssociations\.csv\shell\Markinho"; ValueType: string; ValueName: "SubCommands"; ValueData: ""; Tasks: contextmenu
Root: HKA; Subkey: "Software\Classes\SystemFileAssociations\.csv\shell\Markinho"; ValueType: string; ValueName: "Icon"; ValueData: "{app}\Markinho.exe"; Tasks: contextmenu
Root: HKA; Subkey: "Software\Classes\SystemFileAssociations\.csv\shell\Markinho\shell\1perguntar"; ValueType: string; ValueName: ""; ValueData: "{cm:CtxAsk}"; Tasks: contextmenu
Root: HKA; Subkey: "Software\Classes\SystemFileAssociations\.csv\shell\Markinho\shell\1perguntar"; ValueType: string; ValueName: "MultiSelectModel"; ValueData: "Player"; Tasks: contextmenu
Root: HKA; Subkey: "Software\Classes\SystemFileAssociations\.csv\shell\Markinho\shell\1perguntar\command"; ValueType: string; ValueName: ""; ValueData: """{app}\Markinho.exe"" --converter-para-md ""%1"""; Tasks: contextmenu
Root: HKA; Subkey: "Software\Classes\SystemFileAssociations\.csv\shell\Markinho\shell\2aqui"; ValueType: string; ValueName: ""; ValueData: "{cm:CtxHere}"; Tasks: contextmenu
Root: HKA; Subkey: "Software\Classes\SystemFileAssociations\.csv\shell\Markinho\shell\2aqui"; ValueType: string; ValueName: "MultiSelectModel"; ValueData: "Player"; Tasks: contextmenu
Root: HKA; Subkey: "Software\Classes\SystemFileAssociations\.csv\shell\Markinho\shell\2aqui\command"; ValueType: string; ValueName: ""; ValueData: """{app}\Markinho.exe"" --converter-aqui ""%1"""; Tasks: contextmenu
Root: HKA; Subkey: "Software\Classes\SystemFileAssociations\.csv\shell\Markinho\shell\3abrir"; ValueType: string; ValueName: ""; ValueData: "{cm:CtxOpen}"; Tasks: contextmenu
Root: HKA; Subkey: "Software\Classes\SystemFileAssociations\.csv\shell\Markinho\shell\3abrir"; ValueType: string; ValueName: "MultiSelectModel"; ValueData: "Player"; Tasks: contextmenu
Root: HKA; Subkey: "Software\Classes\SystemFileAssociations\.csv\shell\Markinho\shell\3abrir\command"; ValueType: string; ValueName: ""; ValueData: """{app}\Markinho.exe"" ""%1"""; Tasks: contextmenu
Root: HKA; Subkey: "Software\Classes\SystemFileAssociations\.pptx\shell\Markinho"; ValueType: string; ValueName: "MUIVerb"; ValueData: "Markinho"; Flags: uninsdeletekey; Tasks: contextmenu
Root: HKA; Subkey: "Software\Classes\SystemFileAssociations\.pptx\shell\Markinho"; ValueType: string; ValueName: "SubCommands"; ValueData: ""; Tasks: contextmenu
Root: HKA; Subkey: "Software\Classes\SystemFileAssociations\.pptx\shell\Markinho"; ValueType: string; ValueName: "Icon"; ValueData: "{app}\Markinho.exe"; Tasks: contextmenu
Root: HKA; Subkey: "Software\Classes\SystemFileAssociations\.pptx\shell\Markinho\shell\1perguntar"; ValueType: string; ValueName: ""; ValueData: "{cm:CtxAsk}"; Tasks: contextmenu
Root: HKA; Subkey: "Software\Classes\SystemFileAssociations\.pptx\shell\Markinho\shell\1perguntar"; ValueType: string; ValueName: "MultiSelectModel"; ValueData: "Player"; Tasks: contextmenu
Root: HKA; Subkey: "Software\Classes\SystemFileAssociations\.pptx\shell\Markinho\shell\1perguntar\command"; ValueType: string; ValueName: ""; ValueData: """{app}\Markinho.exe"" --converter-para-md ""%1"""; Tasks: contextmenu
Root: HKA; Subkey: "Software\Classes\SystemFileAssociations\.pptx\shell\Markinho\shell\2aqui"; ValueType: string; ValueName: ""; ValueData: "{cm:CtxHere}"; Tasks: contextmenu
Root: HKA; Subkey: "Software\Classes\SystemFileAssociations\.pptx\shell\Markinho\shell\2aqui"; ValueType: string; ValueName: "MultiSelectModel"; ValueData: "Player"; Tasks: contextmenu
Root: HKA; Subkey: "Software\Classes\SystemFileAssociations\.pptx\shell\Markinho\shell\2aqui\command"; ValueType: string; ValueName: ""; ValueData: """{app}\Markinho.exe"" --converter-aqui ""%1"""; Tasks: contextmenu
Root: HKA; Subkey: "Software\Classes\SystemFileAssociations\.pptx\shell\Markinho\shell\3abrir"; ValueType: string; ValueName: ""; ValueData: "{cm:CtxOpen}"; Tasks: contextmenu
Root: HKA; Subkey: "Software\Classes\SystemFileAssociations\.pptx\shell\Markinho\shell\3abrir"; ValueType: string; ValueName: "MultiSelectModel"; ValueData: "Player"; Tasks: contextmenu
Root: HKA; Subkey: "Software\Classes\SystemFileAssociations\.pptx\shell\Markinho\shell\3abrir\command"; ValueType: string; ValueName: ""; ValueData: """{app}\Markinho.exe"" ""%1"""; Tasks: contextmenu
Root: HKA; Subkey: "Software\Classes\SystemFileAssociations\.ppt\shell\Markinho"; ValueType: string; ValueName: "MUIVerb"; ValueData: "Markinho"; Flags: uninsdeletekey; Tasks: contextmenu
Root: HKA; Subkey: "Software\Classes\SystemFileAssociations\.ppt\shell\Markinho"; ValueType: string; ValueName: "SubCommands"; ValueData: ""; Tasks: contextmenu
Root: HKA; Subkey: "Software\Classes\SystemFileAssociations\.ppt\shell\Markinho"; ValueType: string; ValueName: "Icon"; ValueData: "{app}\Markinho.exe"; Tasks: contextmenu
Root: HKA; Subkey: "Software\Classes\SystemFileAssociations\.ppt\shell\Markinho\shell\1perguntar"; ValueType: string; ValueName: ""; ValueData: "{cm:CtxAsk}"; Tasks: contextmenu
Root: HKA; Subkey: "Software\Classes\SystemFileAssociations\.ppt\shell\Markinho\shell\1perguntar"; ValueType: string; ValueName: "MultiSelectModel"; ValueData: "Player"; Tasks: contextmenu
Root: HKA; Subkey: "Software\Classes\SystemFileAssociations\.ppt\shell\Markinho\shell\1perguntar\command"; ValueType: string; ValueName: ""; ValueData: """{app}\Markinho.exe"" --converter-para-md ""%1"""; Tasks: contextmenu
Root: HKA; Subkey: "Software\Classes\SystemFileAssociations\.ppt\shell\Markinho\shell\2aqui"; ValueType: string; ValueName: ""; ValueData: "{cm:CtxHere}"; Tasks: contextmenu
Root: HKA; Subkey: "Software\Classes\SystemFileAssociations\.ppt\shell\Markinho\shell\2aqui"; ValueType: string; ValueName: "MultiSelectModel"; ValueData: "Player"; Tasks: contextmenu
Root: HKA; Subkey: "Software\Classes\SystemFileAssociations\.ppt\shell\Markinho\shell\2aqui\command"; ValueType: string; ValueName: ""; ValueData: """{app}\Markinho.exe"" --converter-aqui ""%1"""; Tasks: contextmenu
Root: HKA; Subkey: "Software\Classes\SystemFileAssociations\.ppt\shell\Markinho\shell\3abrir"; ValueType: string; ValueName: ""; ValueData: "{cm:CtxOpen}"; Tasks: contextmenu
Root: HKA; Subkey: "Software\Classes\SystemFileAssociations\.ppt\shell\Markinho\shell\3abrir"; ValueType: string; ValueName: "MultiSelectModel"; ValueData: "Player"; Tasks: contextmenu
Root: HKA; Subkey: "Software\Classes\SystemFileAssociations\.ppt\shell\Markinho\shell\3abrir\command"; ValueType: string; ValueName: ""; ValueData: """{app}\Markinho.exe"" ""%1"""; Tasks: contextmenu
Root: HKA; Subkey: "Software\Classes\SystemFileAssociations\.odp\shell\Markinho"; ValueType: string; ValueName: "MUIVerb"; ValueData: "Markinho"; Flags: uninsdeletekey; Tasks: contextmenu
Root: HKA; Subkey: "Software\Classes\SystemFileAssociations\.odp\shell\Markinho"; ValueType: string; ValueName: "SubCommands"; ValueData: ""; Tasks: contextmenu
Root: HKA; Subkey: "Software\Classes\SystemFileAssociations\.odp\shell\Markinho"; ValueType: string; ValueName: "Icon"; ValueData: "{app}\Markinho.exe"; Tasks: contextmenu
Root: HKA; Subkey: "Software\Classes\SystemFileAssociations\.odp\shell\Markinho\shell\1perguntar"; ValueType: string; ValueName: ""; ValueData: "{cm:CtxAsk}"; Tasks: contextmenu
Root: HKA; Subkey: "Software\Classes\SystemFileAssociations\.odp\shell\Markinho\shell\1perguntar"; ValueType: string; ValueName: "MultiSelectModel"; ValueData: "Player"; Tasks: contextmenu
Root: HKA; Subkey: "Software\Classes\SystemFileAssociations\.odp\shell\Markinho\shell\1perguntar\command"; ValueType: string; ValueName: ""; ValueData: """{app}\Markinho.exe"" --converter-para-md ""%1"""; Tasks: contextmenu
Root: HKA; Subkey: "Software\Classes\SystemFileAssociations\.odp\shell\Markinho\shell\2aqui"; ValueType: string; ValueName: ""; ValueData: "{cm:CtxHere}"; Tasks: contextmenu
Root: HKA; Subkey: "Software\Classes\SystemFileAssociations\.odp\shell\Markinho\shell\2aqui"; ValueType: string; ValueName: "MultiSelectModel"; ValueData: "Player"; Tasks: contextmenu
Root: HKA; Subkey: "Software\Classes\SystemFileAssociations\.odp\shell\Markinho\shell\2aqui\command"; ValueType: string; ValueName: ""; ValueData: """{app}\Markinho.exe"" --converter-aqui ""%1"""; Tasks: contextmenu
Root: HKA; Subkey: "Software\Classes\SystemFileAssociations\.odp\shell\Markinho\shell\3abrir"; ValueType: string; ValueName: ""; ValueData: "{cm:CtxOpen}"; Tasks: contextmenu
Root: HKA; Subkey: "Software\Classes\SystemFileAssociations\.odp\shell\Markinho\shell\3abrir"; ValueType: string; ValueName: "MultiSelectModel"; ValueData: "Player"; Tasks: contextmenu
Root: HKA; Subkey: "Software\Classes\SystemFileAssociations\.odp\shell\Markinho\shell\3abrir\command"; ValueType: string; ValueName: ""; ValueData: """{app}\Markinho.exe"" ""%1"""; Tasks: contextmenu
Root: HKA; Subkey: "Software\Classes\SystemFileAssociations\.epub\shell\Markinho"; ValueType: string; ValueName: "MUIVerb"; ValueData: "Markinho"; Flags: uninsdeletekey; Tasks: contextmenu
Root: HKA; Subkey: "Software\Classes\SystemFileAssociations\.epub\shell\Markinho"; ValueType: string; ValueName: "SubCommands"; ValueData: ""; Tasks: contextmenu
Root: HKA; Subkey: "Software\Classes\SystemFileAssociations\.epub\shell\Markinho"; ValueType: string; ValueName: "Icon"; ValueData: "{app}\Markinho.exe"; Tasks: contextmenu
Root: HKA; Subkey: "Software\Classes\SystemFileAssociations\.epub\shell\Markinho\shell\1perguntar"; ValueType: string; ValueName: ""; ValueData: "{cm:CtxAsk}"; Tasks: contextmenu
Root: HKA; Subkey: "Software\Classes\SystemFileAssociations\.epub\shell\Markinho\shell\1perguntar"; ValueType: string; ValueName: "MultiSelectModel"; ValueData: "Player"; Tasks: contextmenu
Root: HKA; Subkey: "Software\Classes\SystemFileAssociations\.epub\shell\Markinho\shell\1perguntar\command"; ValueType: string; ValueName: ""; ValueData: """{app}\Markinho.exe"" --converter-para-md ""%1"""; Tasks: contextmenu
Root: HKA; Subkey: "Software\Classes\SystemFileAssociations\.epub\shell\Markinho\shell\2aqui"; ValueType: string; ValueName: ""; ValueData: "{cm:CtxHere}"; Tasks: contextmenu
Root: HKA; Subkey: "Software\Classes\SystemFileAssociations\.epub\shell\Markinho\shell\2aqui"; ValueType: string; ValueName: "MultiSelectModel"; ValueData: "Player"; Tasks: contextmenu
Root: HKA; Subkey: "Software\Classes\SystemFileAssociations\.epub\shell\Markinho\shell\2aqui\command"; ValueType: string; ValueName: ""; ValueData: """{app}\Markinho.exe"" --converter-aqui ""%1"""; Tasks: contextmenu
Root: HKA; Subkey: "Software\Classes\SystemFileAssociations\.epub\shell\Markinho\shell\3abrir"; ValueType: string; ValueName: ""; ValueData: "{cm:CtxOpen}"; Tasks: contextmenu
Root: HKA; Subkey: "Software\Classes\SystemFileAssociations\.epub\shell\Markinho\shell\3abrir"; ValueType: string; ValueName: "MultiSelectModel"; ValueData: "Player"; Tasks: contextmenu
Root: HKA; Subkey: "Software\Classes\SystemFileAssociations\.epub\shell\Markinho\shell\3abrir\command"; ValueType: string; ValueName: ""; ValueData: """{app}\Markinho.exe"" ""%1"""; Tasks: contextmenu
Root: HKA; Subkey: "Software\Classes\SystemFileAssociations\.html\shell\Markinho"; ValueType: string; ValueName: "MUIVerb"; ValueData: "Markinho"; Flags: uninsdeletekey; Tasks: contextmenu
Root: HKA; Subkey: "Software\Classes\SystemFileAssociations\.html\shell\Markinho"; ValueType: string; ValueName: "SubCommands"; ValueData: ""; Tasks: contextmenu
Root: HKA; Subkey: "Software\Classes\SystemFileAssociations\.html\shell\Markinho"; ValueType: string; ValueName: "Icon"; ValueData: "{app}\Markinho.exe"; Tasks: contextmenu
Root: HKA; Subkey: "Software\Classes\SystemFileAssociations\.html\shell\Markinho\shell\1perguntar"; ValueType: string; ValueName: ""; ValueData: "{cm:CtxAsk}"; Tasks: contextmenu
Root: HKA; Subkey: "Software\Classes\SystemFileAssociations\.html\shell\Markinho\shell\1perguntar"; ValueType: string; ValueName: "MultiSelectModel"; ValueData: "Player"; Tasks: contextmenu
Root: HKA; Subkey: "Software\Classes\SystemFileAssociations\.html\shell\Markinho\shell\1perguntar\command"; ValueType: string; ValueName: ""; ValueData: """{app}\Markinho.exe"" --converter-para-md ""%1"""; Tasks: contextmenu
Root: HKA; Subkey: "Software\Classes\SystemFileAssociations\.html\shell\Markinho\shell\2aqui"; ValueType: string; ValueName: ""; ValueData: "{cm:CtxHere}"; Tasks: contextmenu
Root: HKA; Subkey: "Software\Classes\SystemFileAssociations\.html\shell\Markinho\shell\2aqui"; ValueType: string; ValueName: "MultiSelectModel"; ValueData: "Player"; Tasks: contextmenu
Root: HKA; Subkey: "Software\Classes\SystemFileAssociations\.html\shell\Markinho\shell\2aqui\command"; ValueType: string; ValueName: ""; ValueData: """{app}\Markinho.exe"" --converter-aqui ""%1"""; Tasks: contextmenu
Root: HKA; Subkey: "Software\Classes\SystemFileAssociations\.html\shell\Markinho\shell\3abrir"; ValueType: string; ValueName: ""; ValueData: "{cm:CtxOpen}"; Tasks: contextmenu
Root: HKA; Subkey: "Software\Classes\SystemFileAssociations\.html\shell\Markinho\shell\3abrir"; ValueType: string; ValueName: "MultiSelectModel"; ValueData: "Player"; Tasks: contextmenu
Root: HKA; Subkey: "Software\Classes\SystemFileAssociations\.html\shell\Markinho\shell\3abrir\command"; ValueType: string; ValueName: ""; ValueData: """{app}\Markinho.exe"" ""%1"""; Tasks: contextmenu
Root: HKA; Subkey: "Software\Classes\SystemFileAssociations\.htm\shell\Markinho"; ValueType: string; ValueName: "MUIVerb"; ValueData: "Markinho"; Flags: uninsdeletekey; Tasks: contextmenu
Root: HKA; Subkey: "Software\Classes\SystemFileAssociations\.htm\shell\Markinho"; ValueType: string; ValueName: "SubCommands"; ValueData: ""; Tasks: contextmenu
Root: HKA; Subkey: "Software\Classes\SystemFileAssociations\.htm\shell\Markinho"; ValueType: string; ValueName: "Icon"; ValueData: "{app}\Markinho.exe"; Tasks: contextmenu
Root: HKA; Subkey: "Software\Classes\SystemFileAssociations\.htm\shell\Markinho\shell\1perguntar"; ValueType: string; ValueName: ""; ValueData: "{cm:CtxAsk}"; Tasks: contextmenu
Root: HKA; Subkey: "Software\Classes\SystemFileAssociations\.htm\shell\Markinho\shell\1perguntar"; ValueType: string; ValueName: "MultiSelectModel"; ValueData: "Player"; Tasks: contextmenu
Root: HKA; Subkey: "Software\Classes\SystemFileAssociations\.htm\shell\Markinho\shell\1perguntar\command"; ValueType: string; ValueName: ""; ValueData: """{app}\Markinho.exe"" --converter-para-md ""%1"""; Tasks: contextmenu
Root: HKA; Subkey: "Software\Classes\SystemFileAssociations\.htm\shell\Markinho\shell\2aqui"; ValueType: string; ValueName: ""; ValueData: "{cm:CtxHere}"; Tasks: contextmenu
Root: HKA; Subkey: "Software\Classes\SystemFileAssociations\.htm\shell\Markinho\shell\2aqui"; ValueType: string; ValueName: "MultiSelectModel"; ValueData: "Player"; Tasks: contextmenu
Root: HKA; Subkey: "Software\Classes\SystemFileAssociations\.htm\shell\Markinho\shell\2aqui\command"; ValueType: string; ValueName: ""; ValueData: """{app}\Markinho.exe"" --converter-aqui ""%1"""; Tasks: contextmenu
Root: HKA; Subkey: "Software\Classes\SystemFileAssociations\.htm\shell\Markinho\shell\3abrir"; ValueType: string; ValueName: ""; ValueData: "{cm:CtxOpen}"; Tasks: contextmenu
Root: HKA; Subkey: "Software\Classes\SystemFileAssociations\.htm\shell\Markinho\shell\3abrir"; ValueType: string; ValueName: "MultiSelectModel"; ValueData: "Player"; Tasks: contextmenu
Root: HKA; Subkey: "Software\Classes\SystemFileAssociations\.htm\shell\Markinho\shell\3abrir\command"; ValueType: string; ValueName: ""; ValueData: """{app}\Markinho.exe"" ""%1"""; Tasks: contextmenu
Root: HKA; Subkey: "Software\Classes\SystemFileAssociations\.txt\shell\Markinho"; ValueType: string; ValueName: "MUIVerb"; ValueData: "Markinho"; Flags: uninsdeletekey; Tasks: contextmenu
Root: HKA; Subkey: "Software\Classes\SystemFileAssociations\.txt\shell\Markinho"; ValueType: string; ValueName: "SubCommands"; ValueData: ""; Tasks: contextmenu
Root: HKA; Subkey: "Software\Classes\SystemFileAssociations\.txt\shell\Markinho"; ValueType: string; ValueName: "Icon"; ValueData: "{app}\Markinho.exe"; Tasks: contextmenu
Root: HKA; Subkey: "Software\Classes\SystemFileAssociations\.txt\shell\Markinho\shell\1perguntar"; ValueType: string; ValueName: ""; ValueData: "{cm:CtxAsk}"; Tasks: contextmenu
Root: HKA; Subkey: "Software\Classes\SystemFileAssociations\.txt\shell\Markinho\shell\1perguntar"; ValueType: string; ValueName: "MultiSelectModel"; ValueData: "Player"; Tasks: contextmenu
Root: HKA; Subkey: "Software\Classes\SystemFileAssociations\.txt\shell\Markinho\shell\1perguntar\command"; ValueType: string; ValueName: ""; ValueData: """{app}\Markinho.exe"" --converter-para-md ""%1"""; Tasks: contextmenu
Root: HKA; Subkey: "Software\Classes\SystemFileAssociations\.txt\shell\Markinho\shell\2aqui"; ValueType: string; ValueName: ""; ValueData: "{cm:CtxHere}"; Tasks: contextmenu
Root: HKA; Subkey: "Software\Classes\SystemFileAssociations\.txt\shell\Markinho\shell\2aqui"; ValueType: string; ValueName: "MultiSelectModel"; ValueData: "Player"; Tasks: contextmenu
Root: HKA; Subkey: "Software\Classes\SystemFileAssociations\.txt\shell\Markinho\shell\2aqui\command"; ValueType: string; ValueName: ""; ValueData: """{app}\Markinho.exe"" --converter-aqui ""%1"""; Tasks: contextmenu
Root: HKA; Subkey: "Software\Classes\SystemFileAssociations\.txt\shell\Markinho\shell\3abrir"; ValueType: string; ValueName: ""; ValueData: "{cm:CtxOpen}"; Tasks: contextmenu
Root: HKA; Subkey: "Software\Classes\SystemFileAssociations\.txt\shell\Markinho\shell\3abrir"; ValueType: string; ValueName: "MultiSelectModel"; ValueData: "Player"; Tasks: contextmenu
Root: HKA; Subkey: "Software\Classes\SystemFileAssociations\.txt\shell\Markinho\shell\3abrir\command"; ValueType: string; ValueName: ""; ValueData: """{app}\Markinho.exe"" ""%1"""; Tasks: contextmenu
Root: HKA; Subkey: "Software\Classes\SystemFileAssociations\.png\shell\Markinho"; ValueType: string; ValueName: "MUIVerb"; ValueData: "Markinho"; Flags: uninsdeletekey; Tasks: contextmenu
Root: HKA; Subkey: "Software\Classes\SystemFileAssociations\.png\shell\Markinho"; ValueType: string; ValueName: "SubCommands"; ValueData: ""; Tasks: contextmenu
Root: HKA; Subkey: "Software\Classes\SystemFileAssociations\.png\shell\Markinho"; ValueType: string; ValueName: "Icon"; ValueData: "{app}\Markinho.exe"; Tasks: contextmenu
Root: HKA; Subkey: "Software\Classes\SystemFileAssociations\.png\shell\Markinho\shell\1perguntar"; ValueType: string; ValueName: ""; ValueData: "{cm:CtxAsk}"; Tasks: contextmenu
Root: HKA; Subkey: "Software\Classes\SystemFileAssociations\.png\shell\Markinho\shell\1perguntar"; ValueType: string; ValueName: "MultiSelectModel"; ValueData: "Player"; Tasks: contextmenu
Root: HKA; Subkey: "Software\Classes\SystemFileAssociations\.png\shell\Markinho\shell\1perguntar\command"; ValueType: string; ValueName: ""; ValueData: """{app}\Markinho.exe"" --converter-para-md ""%1"""; Tasks: contextmenu
Root: HKA; Subkey: "Software\Classes\SystemFileAssociations\.png\shell\Markinho\shell\2aqui"; ValueType: string; ValueName: ""; ValueData: "{cm:CtxHere}"; Tasks: contextmenu
Root: HKA; Subkey: "Software\Classes\SystemFileAssociations\.png\shell\Markinho\shell\2aqui"; ValueType: string; ValueName: "MultiSelectModel"; ValueData: "Player"; Tasks: contextmenu
Root: HKA; Subkey: "Software\Classes\SystemFileAssociations\.png\shell\Markinho\shell\2aqui\command"; ValueType: string; ValueName: ""; ValueData: """{app}\Markinho.exe"" --converter-aqui ""%1"""; Tasks: contextmenu
Root: HKA; Subkey: "Software\Classes\SystemFileAssociations\.png\shell\Markinho\shell\3abrir"; ValueType: string; ValueName: ""; ValueData: "{cm:CtxOpen}"; Tasks: contextmenu
Root: HKA; Subkey: "Software\Classes\SystemFileAssociations\.png\shell\Markinho\shell\3abrir"; ValueType: string; ValueName: "MultiSelectModel"; ValueData: "Player"; Tasks: contextmenu
Root: HKA; Subkey: "Software\Classes\SystemFileAssociations\.png\shell\Markinho\shell\3abrir\command"; ValueType: string; ValueName: ""; ValueData: """{app}\Markinho.exe"" ""%1"""; Tasks: contextmenu
Root: HKA; Subkey: "Software\Classes\SystemFileAssociations\.jpg\shell\Markinho"; ValueType: string; ValueName: "MUIVerb"; ValueData: "Markinho"; Flags: uninsdeletekey; Tasks: contextmenu
Root: HKA; Subkey: "Software\Classes\SystemFileAssociations\.jpg\shell\Markinho"; ValueType: string; ValueName: "SubCommands"; ValueData: ""; Tasks: contextmenu
Root: HKA; Subkey: "Software\Classes\SystemFileAssociations\.jpg\shell\Markinho"; ValueType: string; ValueName: "Icon"; ValueData: "{app}\Markinho.exe"; Tasks: contextmenu
Root: HKA; Subkey: "Software\Classes\SystemFileAssociations\.jpg\shell\Markinho\shell\1perguntar"; ValueType: string; ValueName: ""; ValueData: "{cm:CtxAsk}"; Tasks: contextmenu
Root: HKA; Subkey: "Software\Classes\SystemFileAssociations\.jpg\shell\Markinho\shell\1perguntar"; ValueType: string; ValueName: "MultiSelectModel"; ValueData: "Player"; Tasks: contextmenu
Root: HKA; Subkey: "Software\Classes\SystemFileAssociations\.jpg\shell\Markinho\shell\1perguntar\command"; ValueType: string; ValueName: ""; ValueData: """{app}\Markinho.exe"" --converter-para-md ""%1"""; Tasks: contextmenu
Root: HKA; Subkey: "Software\Classes\SystemFileAssociations\.jpg\shell\Markinho\shell\2aqui"; ValueType: string; ValueName: ""; ValueData: "{cm:CtxHere}"; Tasks: contextmenu
Root: HKA; Subkey: "Software\Classes\SystemFileAssociations\.jpg\shell\Markinho\shell\2aqui"; ValueType: string; ValueName: "MultiSelectModel"; ValueData: "Player"; Tasks: contextmenu
Root: HKA; Subkey: "Software\Classes\SystemFileAssociations\.jpg\shell\Markinho\shell\2aqui\command"; ValueType: string; ValueName: ""; ValueData: """{app}\Markinho.exe"" --converter-aqui ""%1"""; Tasks: contextmenu
Root: HKA; Subkey: "Software\Classes\SystemFileAssociations\.jpg\shell\Markinho\shell\3abrir"; ValueType: string; ValueName: ""; ValueData: "{cm:CtxOpen}"; Tasks: contextmenu
Root: HKA; Subkey: "Software\Classes\SystemFileAssociations\.jpg\shell\Markinho\shell\3abrir"; ValueType: string; ValueName: "MultiSelectModel"; ValueData: "Player"; Tasks: contextmenu
Root: HKA; Subkey: "Software\Classes\SystemFileAssociations\.jpg\shell\Markinho\shell\3abrir\command"; ValueType: string; ValueName: ""; ValueData: """{app}\Markinho.exe"" ""%1"""; Tasks: contextmenu
Root: HKA; Subkey: "Software\Classes\SystemFileAssociations\.jpeg\shell\Markinho"; ValueType: string; ValueName: "MUIVerb"; ValueData: "Markinho"; Flags: uninsdeletekey; Tasks: contextmenu
Root: HKA; Subkey: "Software\Classes\SystemFileAssociations\.jpeg\shell\Markinho"; ValueType: string; ValueName: "SubCommands"; ValueData: ""; Tasks: contextmenu
Root: HKA; Subkey: "Software\Classes\SystemFileAssociations\.jpeg\shell\Markinho"; ValueType: string; ValueName: "Icon"; ValueData: "{app}\Markinho.exe"; Tasks: contextmenu
Root: HKA; Subkey: "Software\Classes\SystemFileAssociations\.jpeg\shell\Markinho\shell\1perguntar"; ValueType: string; ValueName: ""; ValueData: "{cm:CtxAsk}"; Tasks: contextmenu
Root: HKA; Subkey: "Software\Classes\SystemFileAssociations\.jpeg\shell\Markinho\shell\1perguntar"; ValueType: string; ValueName: "MultiSelectModel"; ValueData: "Player"; Tasks: contextmenu
Root: HKA; Subkey: "Software\Classes\SystemFileAssociations\.jpeg\shell\Markinho\shell\1perguntar\command"; ValueType: string; ValueName: ""; ValueData: """{app}\Markinho.exe"" --converter-para-md ""%1"""; Tasks: contextmenu
Root: HKA; Subkey: "Software\Classes\SystemFileAssociations\.jpeg\shell\Markinho\shell\2aqui"; ValueType: string; ValueName: ""; ValueData: "{cm:CtxHere}"; Tasks: contextmenu
Root: HKA; Subkey: "Software\Classes\SystemFileAssociations\.jpeg\shell\Markinho\shell\2aqui"; ValueType: string; ValueName: "MultiSelectModel"; ValueData: "Player"; Tasks: contextmenu
Root: HKA; Subkey: "Software\Classes\SystemFileAssociations\.jpeg\shell\Markinho\shell\2aqui\command"; ValueType: string; ValueName: ""; ValueData: """{app}\Markinho.exe"" --converter-aqui ""%1"""; Tasks: contextmenu
Root: HKA; Subkey: "Software\Classes\SystemFileAssociations\.jpeg\shell\Markinho\shell\3abrir"; ValueType: string; ValueName: ""; ValueData: "{cm:CtxOpen}"; Tasks: contextmenu
Root: HKA; Subkey: "Software\Classes\SystemFileAssociations\.jpeg\shell\Markinho\shell\3abrir"; ValueType: string; ValueName: "MultiSelectModel"; ValueData: "Player"; Tasks: contextmenu
Root: HKA; Subkey: "Software\Classes\SystemFileAssociations\.jpeg\shell\Markinho\shell\3abrir\command"; ValueType: string; ValueName: ""; ValueData: """{app}\Markinho.exe"" ""%1"""; Tasks: contextmenu
Root: HKA; Subkey: "Software\Classes\SystemFileAssociations\.tif\shell\Markinho"; ValueType: string; ValueName: "MUIVerb"; ValueData: "Markinho"; Flags: uninsdeletekey; Tasks: contextmenu
Root: HKA; Subkey: "Software\Classes\SystemFileAssociations\.tif\shell\Markinho"; ValueType: string; ValueName: "SubCommands"; ValueData: ""; Tasks: contextmenu
Root: HKA; Subkey: "Software\Classes\SystemFileAssociations\.tif\shell\Markinho"; ValueType: string; ValueName: "Icon"; ValueData: "{app}\Markinho.exe"; Tasks: contextmenu
Root: HKA; Subkey: "Software\Classes\SystemFileAssociations\.tif\shell\Markinho\shell\1perguntar"; ValueType: string; ValueName: ""; ValueData: "{cm:CtxAsk}"; Tasks: contextmenu
Root: HKA; Subkey: "Software\Classes\SystemFileAssociations\.tif\shell\Markinho\shell\1perguntar"; ValueType: string; ValueName: "MultiSelectModel"; ValueData: "Player"; Tasks: contextmenu
Root: HKA; Subkey: "Software\Classes\SystemFileAssociations\.tif\shell\Markinho\shell\1perguntar\command"; ValueType: string; ValueName: ""; ValueData: """{app}\Markinho.exe"" --converter-para-md ""%1"""; Tasks: contextmenu
Root: HKA; Subkey: "Software\Classes\SystemFileAssociations\.tif\shell\Markinho\shell\2aqui"; ValueType: string; ValueName: ""; ValueData: "{cm:CtxHere}"; Tasks: contextmenu
Root: HKA; Subkey: "Software\Classes\SystemFileAssociations\.tif\shell\Markinho\shell\2aqui"; ValueType: string; ValueName: "MultiSelectModel"; ValueData: "Player"; Tasks: contextmenu
Root: HKA; Subkey: "Software\Classes\SystemFileAssociations\.tif\shell\Markinho\shell\2aqui\command"; ValueType: string; ValueName: ""; ValueData: """{app}\Markinho.exe"" --converter-aqui ""%1"""; Tasks: contextmenu
Root: HKA; Subkey: "Software\Classes\SystemFileAssociations\.tif\shell\Markinho\shell\3abrir"; ValueType: string; ValueName: ""; ValueData: "{cm:CtxOpen}"; Tasks: contextmenu
Root: HKA; Subkey: "Software\Classes\SystemFileAssociations\.tif\shell\Markinho\shell\3abrir"; ValueType: string; ValueName: "MultiSelectModel"; ValueData: "Player"; Tasks: contextmenu
Root: HKA; Subkey: "Software\Classes\SystemFileAssociations\.tif\shell\Markinho\shell\3abrir\command"; ValueType: string; ValueName: ""; ValueData: """{app}\Markinho.exe"" ""%1"""; Tasks: contextmenu
Root: HKA; Subkey: "Software\Classes\SystemFileAssociations\.tiff\shell\Markinho"; ValueType: string; ValueName: "MUIVerb"; ValueData: "Markinho"; Flags: uninsdeletekey; Tasks: contextmenu
Root: HKA; Subkey: "Software\Classes\SystemFileAssociations\.tiff\shell\Markinho"; ValueType: string; ValueName: "SubCommands"; ValueData: ""; Tasks: contextmenu
Root: HKA; Subkey: "Software\Classes\SystemFileAssociations\.tiff\shell\Markinho"; ValueType: string; ValueName: "Icon"; ValueData: "{app}\Markinho.exe"; Tasks: contextmenu
Root: HKA; Subkey: "Software\Classes\SystemFileAssociations\.tiff\shell\Markinho\shell\1perguntar"; ValueType: string; ValueName: ""; ValueData: "{cm:CtxAsk}"; Tasks: contextmenu
Root: HKA; Subkey: "Software\Classes\SystemFileAssociations\.tiff\shell\Markinho\shell\1perguntar"; ValueType: string; ValueName: "MultiSelectModel"; ValueData: "Player"; Tasks: contextmenu
Root: HKA; Subkey: "Software\Classes\SystemFileAssociations\.tiff\shell\Markinho\shell\1perguntar\command"; ValueType: string; ValueName: ""; ValueData: """{app}\Markinho.exe"" --converter-para-md ""%1"""; Tasks: contextmenu
Root: HKA; Subkey: "Software\Classes\SystemFileAssociations\.tiff\shell\Markinho\shell\2aqui"; ValueType: string; ValueName: ""; ValueData: "{cm:CtxHere}"; Tasks: contextmenu
Root: HKA; Subkey: "Software\Classes\SystemFileAssociations\.tiff\shell\Markinho\shell\2aqui"; ValueType: string; ValueName: "MultiSelectModel"; ValueData: "Player"; Tasks: contextmenu
Root: HKA; Subkey: "Software\Classes\SystemFileAssociations\.tiff\shell\Markinho\shell\2aqui\command"; ValueType: string; ValueName: ""; ValueData: """{app}\Markinho.exe"" --converter-aqui ""%1"""; Tasks: contextmenu
Root: HKA; Subkey: "Software\Classes\SystemFileAssociations\.tiff\shell\Markinho\shell\3abrir"; ValueType: string; ValueName: ""; ValueData: "{cm:CtxOpen}"; Tasks: contextmenu
Root: HKA; Subkey: "Software\Classes\SystemFileAssociations\.tiff\shell\Markinho\shell\3abrir"; ValueType: string; ValueName: "MultiSelectModel"; ValueData: "Player"; Tasks: contextmenu
Root: HKA; Subkey: "Software\Classes\SystemFileAssociations\.tiff\shell\Markinho\shell\3abrir\command"; ValueType: string; ValueName: ""; ValueData: """{app}\Markinho.exe"" ""%1"""; Tasks: contextmenu
Root: HKA; Subkey: "Software\Classes\SystemFileAssociations\.bmp\shell\Markinho"; ValueType: string; ValueName: "MUIVerb"; ValueData: "Markinho"; Flags: uninsdeletekey; Tasks: contextmenu
Root: HKA; Subkey: "Software\Classes\SystemFileAssociations\.bmp\shell\Markinho"; ValueType: string; ValueName: "SubCommands"; ValueData: ""; Tasks: contextmenu
Root: HKA; Subkey: "Software\Classes\SystemFileAssociations\.bmp\shell\Markinho"; ValueType: string; ValueName: "Icon"; ValueData: "{app}\Markinho.exe"; Tasks: contextmenu
Root: HKA; Subkey: "Software\Classes\SystemFileAssociations\.bmp\shell\Markinho\shell\1perguntar"; ValueType: string; ValueName: ""; ValueData: "{cm:CtxAsk}"; Tasks: contextmenu
Root: HKA; Subkey: "Software\Classes\SystemFileAssociations\.bmp\shell\Markinho\shell\1perguntar"; ValueType: string; ValueName: "MultiSelectModel"; ValueData: "Player"; Tasks: contextmenu
Root: HKA; Subkey: "Software\Classes\SystemFileAssociations\.bmp\shell\Markinho\shell\1perguntar\command"; ValueType: string; ValueName: ""; ValueData: """{app}\Markinho.exe"" --converter-para-md ""%1"""; Tasks: contextmenu
Root: HKA; Subkey: "Software\Classes\SystemFileAssociations\.bmp\shell\Markinho\shell\2aqui"; ValueType: string; ValueName: ""; ValueData: "{cm:CtxHere}"; Tasks: contextmenu
Root: HKA; Subkey: "Software\Classes\SystemFileAssociations\.bmp\shell\Markinho\shell\2aqui"; ValueType: string; ValueName: "MultiSelectModel"; ValueData: "Player"; Tasks: contextmenu
Root: HKA; Subkey: "Software\Classes\SystemFileAssociations\.bmp\shell\Markinho\shell\2aqui\command"; ValueType: string; ValueName: ""; ValueData: """{app}\Markinho.exe"" --converter-aqui ""%1"""; Tasks: contextmenu
Root: HKA; Subkey: "Software\Classes\SystemFileAssociations\.bmp\shell\Markinho\shell\3abrir"; ValueType: string; ValueName: ""; ValueData: "{cm:CtxOpen}"; Tasks: contextmenu
Root: HKA; Subkey: "Software\Classes\SystemFileAssociations\.bmp\shell\Markinho\shell\3abrir"; ValueType: string; ValueName: "MultiSelectModel"; ValueData: "Player"; Tasks: contextmenu
Root: HKA; Subkey: "Software\Classes\SystemFileAssociations\.bmp\shell\Markinho\shell\3abrir\command"; ValueType: string; ValueName: ""; ValueData: """{app}\Markinho.exe"" ""%1"""; Tasks: contextmenu
Root: HKA; Subkey: "Software\Classes\SystemFileAssociations\.webp\shell\Markinho"; ValueType: string; ValueName: "MUIVerb"; ValueData: "Markinho"; Flags: uninsdeletekey; Tasks: contextmenu
Root: HKA; Subkey: "Software\Classes\SystemFileAssociations\.webp\shell\Markinho"; ValueType: string; ValueName: "SubCommands"; ValueData: ""; Tasks: contextmenu
Root: HKA; Subkey: "Software\Classes\SystemFileAssociations\.webp\shell\Markinho"; ValueType: string; ValueName: "Icon"; ValueData: "{app}\Markinho.exe"; Tasks: contextmenu
Root: HKA; Subkey: "Software\Classes\SystemFileAssociations\.webp\shell\Markinho\shell\1perguntar"; ValueType: string; ValueName: ""; ValueData: "{cm:CtxAsk}"; Tasks: contextmenu
Root: HKA; Subkey: "Software\Classes\SystemFileAssociations\.webp\shell\Markinho\shell\1perguntar"; ValueType: string; ValueName: "MultiSelectModel"; ValueData: "Player"; Tasks: contextmenu
Root: HKA; Subkey: "Software\Classes\SystemFileAssociations\.webp\shell\Markinho\shell\1perguntar\command"; ValueType: string; ValueName: ""; ValueData: """{app}\Markinho.exe"" --converter-para-md ""%1"""; Tasks: contextmenu
Root: HKA; Subkey: "Software\Classes\SystemFileAssociations\.webp\shell\Markinho\shell\2aqui"; ValueType: string; ValueName: ""; ValueData: "{cm:CtxHere}"; Tasks: contextmenu
Root: HKA; Subkey: "Software\Classes\SystemFileAssociations\.webp\shell\Markinho\shell\2aqui"; ValueType: string; ValueName: "MultiSelectModel"; ValueData: "Player"; Tasks: contextmenu
Root: HKA; Subkey: "Software\Classes\SystemFileAssociations\.webp\shell\Markinho\shell\2aqui\command"; ValueType: string; ValueName: ""; ValueData: """{app}\Markinho.exe"" --converter-aqui ""%1"""; Tasks: contextmenu
Root: HKA; Subkey: "Software\Classes\SystemFileAssociations\.webp\shell\Markinho\shell\3abrir"; ValueType: string; ValueName: ""; ValueData: "{cm:CtxOpen}"; Tasks: contextmenu
Root: HKA; Subkey: "Software\Classes\SystemFileAssociations\.webp\shell\Markinho\shell\3abrir"; ValueType: string; ValueName: "MultiSelectModel"; ValueData: "Player"; Tasks: contextmenu
Root: HKA; Subkey: "Software\Classes\SystemFileAssociations\.webp\shell\Markinho\shell\3abrir\command"; ValueType: string; ValueName: ""; ValueData: """{app}\Markinho.exe"" ""%1"""; Tasks: contextmenu
Root: HKA; Subkey: "Software\Classes\SystemFileAssociations\.heic\shell\Markinho"; ValueType: string; ValueName: "MUIVerb"; ValueData: "Markinho"; Flags: uninsdeletekey; Tasks: contextmenu
Root: HKA; Subkey: "Software\Classes\SystemFileAssociations\.heic\shell\Markinho"; ValueType: string; ValueName: "SubCommands"; ValueData: ""; Tasks: contextmenu
Root: HKA; Subkey: "Software\Classes\SystemFileAssociations\.heic\shell\Markinho"; ValueType: string; ValueName: "Icon"; ValueData: "{app}\Markinho.exe"; Tasks: contextmenu
Root: HKA; Subkey: "Software\Classes\SystemFileAssociations\.heic\shell\Markinho\shell\1perguntar"; ValueType: string; ValueName: ""; ValueData: "{cm:CtxAsk}"; Tasks: contextmenu
Root: HKA; Subkey: "Software\Classes\SystemFileAssociations\.heic\shell\Markinho\shell\1perguntar"; ValueType: string; ValueName: "MultiSelectModel"; ValueData: "Player"; Tasks: contextmenu
Root: HKA; Subkey: "Software\Classes\SystemFileAssociations\.heic\shell\Markinho\shell\1perguntar\command"; ValueType: string; ValueName: ""; ValueData: """{app}\Markinho.exe"" --converter-para-md ""%1"""; Tasks: contextmenu
Root: HKA; Subkey: "Software\Classes\SystemFileAssociations\.heic\shell\Markinho\shell\2aqui"; ValueType: string; ValueName: ""; ValueData: "{cm:CtxHere}"; Tasks: contextmenu
Root: HKA; Subkey: "Software\Classes\SystemFileAssociations\.heic\shell\Markinho\shell\2aqui"; ValueType: string; ValueName: "MultiSelectModel"; ValueData: "Player"; Tasks: contextmenu
Root: HKA; Subkey: "Software\Classes\SystemFileAssociations\.heic\shell\Markinho\shell\2aqui\command"; ValueType: string; ValueName: ""; ValueData: """{app}\Markinho.exe"" --converter-aqui ""%1"""; Tasks: contextmenu
Root: HKA; Subkey: "Software\Classes\SystemFileAssociations\.heic\shell\Markinho\shell\3abrir"; ValueType: string; ValueName: ""; ValueData: "{cm:CtxOpen}"; Tasks: contextmenu
Root: HKA; Subkey: "Software\Classes\SystemFileAssociations\.heic\shell\Markinho\shell\3abrir"; ValueType: string; ValueName: "MultiSelectModel"; ValueData: "Player"; Tasks: contextmenu
Root: HKA; Subkey: "Software\Classes\SystemFileAssociations\.heic\shell\Markinho\shell\3abrir\command"; ValueType: string; ValueName: ""; ValueData: """{app}\Markinho.exe"" ""%1"""; Tasks: contextmenu
Root: HKA; Subkey: "Software\Classes\SystemFileAssociations\.heif\shell\Markinho"; ValueType: string; ValueName: "MUIVerb"; ValueData: "Markinho"; Flags: uninsdeletekey; Tasks: contextmenu
Root: HKA; Subkey: "Software\Classes\SystemFileAssociations\.heif\shell\Markinho"; ValueType: string; ValueName: "SubCommands"; ValueData: ""; Tasks: contextmenu
Root: HKA; Subkey: "Software\Classes\SystemFileAssociations\.heif\shell\Markinho"; ValueType: string; ValueName: "Icon"; ValueData: "{app}\Markinho.exe"; Tasks: contextmenu
Root: HKA; Subkey: "Software\Classes\SystemFileAssociations\.heif\shell\Markinho\shell\1perguntar"; ValueType: string; ValueName: ""; ValueData: "{cm:CtxAsk}"; Tasks: contextmenu
Root: HKA; Subkey: "Software\Classes\SystemFileAssociations\.heif\shell\Markinho\shell\1perguntar"; ValueType: string; ValueName: "MultiSelectModel"; ValueData: "Player"; Tasks: contextmenu
Root: HKA; Subkey: "Software\Classes\SystemFileAssociations\.heif\shell\Markinho\shell\1perguntar\command"; ValueType: string; ValueName: ""; ValueData: """{app}\Markinho.exe"" --converter-para-md ""%1"""; Tasks: contextmenu
Root: HKA; Subkey: "Software\Classes\SystemFileAssociations\.heif\shell\Markinho\shell\2aqui"; ValueType: string; ValueName: ""; ValueData: "{cm:CtxHere}"; Tasks: contextmenu
Root: HKA; Subkey: "Software\Classes\SystemFileAssociations\.heif\shell\Markinho\shell\2aqui"; ValueType: string; ValueName: "MultiSelectModel"; ValueData: "Player"; Tasks: contextmenu
Root: HKA; Subkey: "Software\Classes\SystemFileAssociations\.heif\shell\Markinho\shell\2aqui\command"; ValueType: string; ValueName: ""; ValueData: """{app}\Markinho.exe"" --converter-aqui ""%1"""; Tasks: contextmenu
Root: HKA; Subkey: "Software\Classes\SystemFileAssociations\.heif\shell\Markinho\shell\3abrir"; ValueType: string; ValueName: ""; ValueData: "{cm:CtxOpen}"; Tasks: contextmenu
Root: HKA; Subkey: "Software\Classes\SystemFileAssociations\.heif\shell\Markinho\shell\3abrir"; ValueType: string; ValueName: "MultiSelectModel"; ValueData: "Player"; Tasks: contextmenu
Root: HKA; Subkey: "Software\Classes\SystemFileAssociations\.heif\shell\Markinho\shell\3abrir\command"; ValueType: string; ValueName: ""; ValueData: """{app}\Markinho.exe"" ""%1"""; Tasks: contextmenu
Root: HKA; Subkey: "Software\Classes\SystemFileAssociations\.md\shell\Markinho"; ValueType: string; ValueName: "MUIVerb"; ValueData: "Markinho"; Flags: uninsdeletekey; Tasks: contextmenu
Root: HKA; Subkey: "Software\Classes\SystemFileAssociations\.md\shell\Markinho"; ValueType: string; ValueName: "SubCommands"; ValueData: ""; Tasks: contextmenu
Root: HKA; Subkey: "Software\Classes\SystemFileAssociations\.md\shell\Markinho"; ValueType: string; ValueName: "Icon"; ValueData: "{app}\Markinho.exe"; Tasks: contextmenu
Root: HKA; Subkey: "Software\Classes\SystemFileAssociations\.md\shell\Markinho\shell\1exportar"; ValueType: string; ValueName: ""; ValueData: "{cm:CtxExport}"; Tasks: contextmenu
Root: HKA; Subkey: "Software\Classes\SystemFileAssociations\.md\shell\Markinho\shell\1exportar"; ValueType: string; ValueName: "MultiSelectModel"; ValueData: "Player"; Tasks: contextmenu
Root: HKA; Subkey: "Software\Classes\SystemFileAssociations\.md\shell\Markinho\shell\1exportar\command"; ValueType: string; ValueName: ""; ValueData: """{app}\Markinho.exe"" --exportar ""%1"""; Tasks: contextmenu
Root: HKA; Subkey: "Software\Classes\SystemFileAssociations\.md\shell\Markinho\shell\2abrir"; ValueType: string; ValueName: ""; ValueData: "{cm:CtxOpen}"; Tasks: contextmenu
Root: HKA; Subkey: "Software\Classes\SystemFileAssociations\.md\shell\Markinho\shell\2abrir"; ValueType: string; ValueName: "MultiSelectModel"; ValueData: "Player"; Tasks: contextmenu
Root: HKA; Subkey: "Software\Classes\SystemFileAssociations\.md\shell\Markinho\shell\2abrir\command"; ValueType: string; ValueName: ""; ValueData: """{app}\Markinho.exe"" ""%1"""; Tasks: contextmenu
Root: HKA; Subkey: "Software\Classes\SystemFileAssociations\.markdown\shell\Markinho"; ValueType: string; ValueName: "MUIVerb"; ValueData: "Markinho"; Flags: uninsdeletekey; Tasks: contextmenu
Root: HKA; Subkey: "Software\Classes\SystemFileAssociations\.markdown\shell\Markinho"; ValueType: string; ValueName: "SubCommands"; ValueData: ""; Tasks: contextmenu
Root: HKA; Subkey: "Software\Classes\SystemFileAssociations\.markdown\shell\Markinho"; ValueType: string; ValueName: "Icon"; ValueData: "{app}\Markinho.exe"; Tasks: contextmenu
Root: HKA; Subkey: "Software\Classes\SystemFileAssociations\.markdown\shell\Markinho\shell\1exportar"; ValueType: string; ValueName: ""; ValueData: "{cm:CtxExport}"; Tasks: contextmenu
Root: HKA; Subkey: "Software\Classes\SystemFileAssociations\.markdown\shell\Markinho\shell\1exportar"; ValueType: string; ValueName: "MultiSelectModel"; ValueData: "Player"; Tasks: contextmenu
Root: HKA; Subkey: "Software\Classes\SystemFileAssociations\.markdown\shell\Markinho\shell\1exportar\command"; ValueType: string; ValueName: ""; ValueData: """{app}\Markinho.exe"" --exportar ""%1"""; Tasks: contextmenu
Root: HKA; Subkey: "Software\Classes\SystemFileAssociations\.markdown\shell\Markinho\shell\2abrir"; ValueType: string; ValueName: ""; ValueData: "{cm:CtxOpen}"; Tasks: contextmenu
Root: HKA; Subkey: "Software\Classes\SystemFileAssociations\.markdown\shell\Markinho\shell\2abrir"; ValueType: string; ValueName: "MultiSelectModel"; ValueData: "Player"; Tasks: contextmenu
Root: HKA; Subkey: "Software\Classes\SystemFileAssociations\.markdown\shell\Markinho\shell\2abrir\command"; ValueType: string; ValueName: ""; ValueData: """{app}\Markinho.exe"" ""%1"""; Tasks: contextmenu

[InstallDelete]
; Atualizar ou trocar de edição: o instalador substitui a versão atual no mesmo lugar (mesmo AppId).
; Antes de copiar, apaga a pasta interna do programa anterior, para não sobrar biblioteca de outra edição
; (ex.: sobras das antigas edições). As configurações do usuário ficam na pasta do perfil
; (não aqui) e são mantidas.
Type: filesandordirs; Name: "{app}\_internal"
; modelos embutidos de versões antigas (COMPLETA); os pacotes extras ficam na pasta do perfil e não são apagados
Type: filesandordirs; Name: "{app}\models"

[UninstallDelete]
Type: filesandordirs; Name: "{app}\models"

[Run]
Filename: "{app}\Markinho.exe"; Description: "{cm:RunNow}"; Flags: nowait postinstall skipifsilent

[CustomMessages]
brazilianportuguese.TypeEveryday=Documentos do dia a dia: contratos, processos, relatórios, planilhas (recomendado)
english.TypeEveryday=Everyday documents: contracts, case files, reports, spreadsheets (recommended)
spanish.TypeEveryday=Documentos del día a día: contratos, expedientes, informes, hojas de cálculo (recomendado)
brazilianportuguese.TypeLanguages=Escaneados em espanhol, francês, alemão, russo, chinês ou árabe
english.TypeLanguages=Scans in Spanish, French, German, Russian, Chinese or Arabic
spanish.TypeLanguages=Escaneados en español, francés, alemán, ruso, chino o árabe
brazilianportuguese.TypeScience=Artigos científicos, teses, apostilas de exatas (com fórmulas)
english.TypeScience=Scientific papers, theses, math and science handouts (with formulas)
spanish.TypeScience=Artículos científicos, tesis, apuntes de ciencias exactas (con fórmulas)
brazilianportuguese.TypeAll=Um pouco de tudo (todos os pacotes extras)
english.TypeAll=A bit of everything (all extra packs)
spanish.TypeAll=Un poco de todo (todos los paquetes extra)
brazilianportuguese.TypeCustom=Escolher os pacotes à mão
english.TypeCustom=Choose the packs myself
spanish.TypeCustom=Elegir los paquetes a mano
brazilianportuguese.CompProgram=Markinho (obrigatório)
english.CompProgram=Markinho (required)
spanish.CompProgram=Markinho (obligatorio)
brazilianportuguese.CompLayout=IA de layout: motor Docling para PDFs difíceis (~%1 MB)
english.CompLayout=Layout AI: Docling engine for hard PDFs (~%1 MB)
spanish.CompLayout=IA de diseño: motor Docling para PDF difíciles (~%1 MB)
brazilianportuguese.CompIdiomas=Idiomas extras do OCR: espanhol, francês, alemão, russo, chinês e árabe (~%1 MB)
english.CompIdiomas=OCR extra languages: Spanish, French, German, Russian, Chinese and Arabic (~%1 MB)
spanish.CompIdiomas=Idiomas extra del OCR: español, francés, alemán, ruso, chino y árabe (~%1 MB)
brazilianportuguese.CompFormulas=Fórmulas e código: equações em LaTeX (~%1 MB)
english.CompFormulas=Formulas and code: equations in LaTeX (~%1 MB)
spanish.CompFormulas=Fórmulas y código: ecuaciones en LaTeX (~%1 MB)
brazilianportuguese.CompNomes=Nomes: na anonimização, acha também nomes de pessoas sem pista (~%1 MB)
english.CompNomes=Names: in anonymization, also finds people's names without hints (~%1 MB)
spanish.CompNomes=Nombres: en la anonimización, encuentra también nombres de personas sin pista (~%1 MB)
brazilianportuguese.CompManuscrito=Manuscrito: lê letra de mão antiga em português, séculos XVI a XIX (~%1 MB)
english.CompManuscrito=Handwriting: reads old Portuguese handwriting, 16th to 19th century (~%1 MB)
spanish.CompManuscrito=Manuscrito: lee letra manuscrita antigua en portugués, siglos XVI a XIX (~%1 MB)
brazilianportuguese.TaskDesktop=Criar atalho na Área de Trabalho
english.TaskDesktop=Create a desktop shortcut
spanish.TaskDesktop=Crear un acceso directo en el Escritorio
brazilianportuguese.GroupShortcuts=Atalhos:
english.GroupShortcuts=Shortcuts:
spanish.GroupShortcuts=Accesos directos:
brazilianportuguese.TaskContext=Adicionar o menu “Markinho” ao botão direito (converter para Markdown, converter Markdown para Word/PDF/HTML, abrir no Markinho)
english.TaskContext=Add the “Markinho” menu to the right-click menu (convert to Markdown, convert Markdown to Word/PDF/HTML, open in Markinho)
spanish.TaskContext=Añadir el menú “Markinho” al clic derecho (convertir a Markdown, convertir Markdown a Word/PDF/HTML, abrir en Markinho)
brazilianportuguese.GroupIntegration=Integração:
english.GroupIntegration=Integration:
spanish.GroupIntegration=Integración:
brazilianportuguese.TaskPath=Permitir usar o comando “markinho-cli” no terminal (adiciona ao PATH)
english.TaskPath=Allow using the “markinho-cli” command in the terminal (adds it to PATH)
spanish.TaskPath=Permitir usar el comando “markinho-cli” en la terminal (lo añade al PATH)
brazilianportuguese.RunNow=Abrir o Markinho agora
english.RunNow=Open Markinho now
spanish.RunNow=Abrir Markinho ahora
brazilianportuguese.CtxAsk=Converter para Markdown…
english.CtxAsk=Convert to Markdown…
spanish.CtxAsk=Convertir a Markdown…
brazilianportuguese.CtxHere=Converter para Markdown aqui
english.CtxHere=Convert to Markdown here
spanish.CtxHere=Convertir a Markdown aquí
brazilianportuguese.CtxOpen=Abrir no Markinho
english.CtxOpen=Open in Markinho
spanish.CtxOpen=Abrir en Markinho
brazilianportuguese.CtxExport=Converter Markdown para… (Word, PDF, HTML…)
english.CtxExport=Convert Markdown to… (Word, PDF, HTML…)
spanish.CtxExport=Convertir Markdown a… (Word, PDF, HTML…)
spanish.PackFail=No se pudo instalar el paquete extra ahora. Markinho se instaló normalmente; puede instalar el paquete después en Herramientas > Paquetes extra (descargue el .zip de la página de versiones del proyecto).
spanish.PackInstalling=Verificando e instalando el paquete extra…
brazilianportuguese.PackFail=Não foi possível instalar o pacote extra agora. O Markinho foi instalado normalmente; o pacote pode ser instalado depois em Ferramentas > Pacotes extras (baixe o .zip na página de versões do projeto).
english.PackFail=The extra pack could not be installed now. Markinho was installed normally; you can install the pack later in Tools > Extra packs (download the .zip from the project's releases page).
brazilianportuguese.PackInstalling=Conferindo e instalando o pacote extra…
english.PackInstalling=Checking and installing the extra pack…

[Code]
const EnvKeyUser = 'Environment';

{ tipo de instalação (= tipo de documento) escolhido na página de componentes }
function SetupTypeIs(T: String): Boolean;
begin
  Result := WizardSetupType(False) = T;
end;

#ifdef HasPacks
var
  DownloadPage: TDownloadWizardPage;
  ZipLayout, ZipIdiomas, ZipFormulas, ZipNomes, ZipManuscrito: string;

procedure InitializeWizard;
begin
  DownloadPage := CreateDownloadPage(SetupMessage(msgWizardPreparing), SetupMessage(msgPreparingDesc), nil);
end;

{ .zip ao lado do instalador e íntegro: usa sem internet. Senão, agenda o download (o Inno confere o SHA-256). }
function PickZip(Comp, FileName, Url, Sha: string): string;
begin
  Result := '';
  if not WizardIsComponentSelected(Comp) then exit;
  Result := ExpandConstant('{src}\') + FileName;
  if FileExists(Result) and (CompareText(GetSHA256OfFile(Result), Sha) = 0) then exit;
  Result := ExpandConstant('{tmp}\') + FileName;
  DownloadPage.Add(Url, FileName, Sha);
end;

function NextButtonClick(CurPageID: Integer): Boolean;
begin
  Result := True;
  if CurPageID <> wpReady then exit;
  DownloadPage.Clear;
#ifdef PackLayoutFile
  ZipLayout := PickZip('layout', '{#PackLayoutFile}', '{#PackLayoutUrl}', '{#PackLayoutSha}');
#endif
#ifdef PackIdiomasFile
  ZipIdiomas := PickZip('idiomas', '{#PackIdiomasFile}', '{#PackIdiomasUrl}', '{#PackIdiomasSha}');
#endif
#ifdef PackFormulasFile
  ZipFormulas := PickZip('formulas', '{#PackFormulasFile}', '{#PackFormulasUrl}', '{#PackFormulasSha}');
#endif
#ifdef PackNomesFile
  ZipNomes := PickZip('nomes', '{#PackNomesFile}', '{#PackNomesUrl}', '{#PackNomesSha}');
#endif
#ifdef PackManuscritoFile
  ZipManuscrito := PickZip('manuscrito', '{#PackManuscritoFile}', '{#PackManuscritoUrl}', '{#PackManuscritoSha}');
#endif
  if ((ZipLayout = '') or FileExists(ZipLayout)) and ((ZipIdiomas = '') or FileExists(ZipIdiomas)) and ((ZipFormulas = '') or FileExists(ZipFormulas)) and
     ((ZipNomes = '') or FileExists(ZipNomes)) and ((ZipManuscrito = '') or FileExists(ZipManuscrito)) then exit;
  DownloadPage.Show;
  try
    try
      DownloadPage.Download;
    except
      if not DownloadPage.AbortedByUser then
        SuppressibleMsgBox(CustomMessage('PackFail') + #13#10#13#10 + GetExceptionMessage, mbInformation, MB_OK, IDOK);
    end;
  finally
    DownloadPage.Hide;
  end;
end;

procedure InstallZip(Zip: string);
var Code: Integer;
begin
  if (Zip = '') or not FileExists(Zip) then exit;
  WizardForm.StatusLabel.Caption := CustomMessage('PackInstalling');
  if not Exec(ExpandConstant('{app}\Markinho.exe'), '--instalar-pacote "' + Zip + '"', '', SW_HIDE,
              ewWaitUntilTerminated, Code) or (Code <> 0) then
    SuppressibleMsgBox(CustomMessage('PackFail'), mbInformation, MB_OK, IDOK);
end;

procedure InstallPacks;
begin
  InstallZip(ZipLayout);              { antes do Fórmulas, que usa a IA de layout }
  InstallZip(ZipIdiomas);
  InstallZip(ZipFormulas);
  InstallZip(ZipNomes);
  InstallZip(ZipManuscrito);
end;
#else
procedure InstallPacks;
begin
end;
#endif

function NeedsAddPath(Dir: string): Boolean;
var Paths: string;
begin
  if not RegQueryStringValue(HKCU, EnvKeyUser, 'Path', Paths) then Paths := '';
  Result := Pos(';' + Uppercase(Dir) + ';', ';' + Uppercase(Paths) + ';') = 0;
end;

procedure CurStepChanged(CurStep: TSetupStep);
var Paths: string;
begin
  if CurStep = ssPostInstall then InstallPacks;
  if (CurStep = ssPostInstall) and WizardIsTaskSelected('addtopath') and NeedsAddPath(ExpandConstant('{app}')) then
  begin
    if not RegQueryStringValue(HKCU, EnvKeyUser, 'Path', Paths) then Paths := '';
    if (Paths <> '') and (Copy(Paths, Length(Paths), 1) <> ';') then Paths := Paths + ';';
    RegWriteExpandStringValue(HKCU, EnvKeyUser, 'Path', Paths + ExpandConstant('{app}'));
  end;
end;

// O desinstalador do Inno apaga arquivo por arquivo, pelo registro da instalação: com dezenas de milhares de arquivos
// (PyTorch, Docling) leva muitos minutos. Uma chamada só ao “rd /s /q” das pastas internas é bem mais rápida; o resto
// (programa, atalhos, registro) continua por conta do desinstalador, que ignora o que já foi apagado.
procedure ApagarPastaRapido(const Pasta: string);
var Codigo: Integer;
begin
  if DirExists(Pasta) then
    Exec(ExpandConstant('{cmd}'), '/C rd /s /q "' + Pasta + '"', '', SW_HIDE, ewWaitUntilTerminated, Codigo);
end;

procedure CurUninstallStepChanged(CurUninstallStep: TUninstallStep);
var Paths, Dir: string; P: Integer;
begin
  if CurUninstallStep = usUninstall then
  begin
    ApagarPastaRapido(ExpandConstant('{app}\_internal'));
    ApagarPastaRapido(ExpandConstant('{app}\models'));
  end;
  if CurUninstallStep = usPostUninstall then
  begin
    Dir := ExpandConstant('{app}');
    if RegQueryStringValue(HKCU, EnvKeyUser, 'Path', Paths) then
    begin
      P := Pos(';' + Uppercase(Dir), Uppercase(Paths));
      if P > 0 then
      begin
        Delete(Paths, P, Length(Dir) + 1);
        RegWriteExpandStringValue(HKCU, EnvKeyUser, 'Path', Paths);
      end;
    end;
  end;
end;
