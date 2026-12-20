# Guía de Markinho

Esta guía muestra qué hace cada parte de Markinho y cuándo usarla, con un ejemplo en cada tema.
Haga clic en un tema de la lista lateral para ir directo a él.

## Qué es Markinho y por qué usarlo

Markinho transforma documentos (PDF, Word, Excel, PowerPoint, páginas web, fotos, escaneados…) en
**Markdown**: un texto simple, organizado con títulos, listas y tablas, que cualquier programa entiende.

**Para qué sirve:**

- **Para usar con IA** (ChatGPT, Claude, Gemini…): la IA entiende mucho mejor un texto limpio que un PDF.
  Ejemplo: tiene un contrato de 40 páginas en PDF y quiere que la IA resuma las cláusulas de penalización.
  Conviértalo en Markinho, copie el texto y péguelo en la IA.
- **Para editar y reutilizar**: el texto sale organizado, listo para convertirse en un nuevo Word, un PDF o
  una página.
- **Con confidencialidad**: **todo se hace en su equipo**, sin necesidad de internet. Esto es importante
  para contratos, expedientes, historias clínicas y cualquier cosa confidencial.

## Primeros pasos: convertir un documento

La forma más sencilla, en tres pasos (la barra de arriba de la ventana muestra en qué paso está):

1. **Añadir**: arrastre el archivo a la ventana, o haga clic en **Añadir**.
2. **Convertir**: con la opción **Convertir al añadir** activada (viene activada), la conversión empieza
   sola. Si está desactivada, haga clic en **▶ Convertir** (o pulse **F5**).
3. **Guardar, copiar o exportar**: el texto aparece en la pantalla. Haga clic en **Guardar .md**, **Copiar**
   o **Exportar…**.

**Ejemplo:** arrastre `contrato.pdf` a la ventana → espere a que aparezca el ✔ en la lista → haga clic en
**Copiar** → péguelo en la IA o en un correo.

**¿Quiere probar antes, sin usar un documento suyo?** En la pantalla inicial, haga clic en **Pruébelo con un
ejemplo**: Markinho abre y convierte un contrato ficticio (con documento de identidad, correo, teléfono y una
tabla, todos inventados). Puede revisar el resultado, copiarlo, guardarlo y probar la anonimización libremente.

**Modo Simple y modo Completo** (botones arriba a la derecha): el **Simple** muestra solo lo esencial, ideal
para empezar. El **Completo** muestra la lista de archivos, la configuración y todas las herramientas. Puede
cambiar en cualquier momento (atajos **Ctrl+1** y **Ctrl+2**).

## Varios archivos a la vez

Arrastre varios archivos (o una carpeta entera, en **Archivo › Añadir carpeta…**). Entran en la lista de la
izquierda y se convierten uno por uno.

- **Guardar todos**: guarda todos los resultados a la vez en la carpeta que elija.
- **Unir todos en un .md** (menú Herramientas): junta todo en un solo archivo. Útil para mandar varios
  documentos a la IA de una vez.
- **Si el equipo se apaga a mitad**: al abrir de nuevo, Markinho ofrece seguir donde se quedó, sin rehacer
  lo que ya estaba listo.

**Ejemplo:** recibió 30 facturas en PDF. Arrástrelas todas, espere la conversión, haga clic en
**Guardar todos** y elija la carpeta.

## Clic derecho de Windows (sin abrir el programa)

En Windows, haga clic derecho en un archivo y elija **Markinho › Convertir a Markdown aquí**. El archivo
`.md` aparece en la misma carpeta, sin abrir la ventana. Funciona con varios archivos seleccionados.

- En **Windows 11**, el menú está en **Mostrar más opciones**.
- Para activar o desactivar ese menú: **Herramientas › Clic derecho de Windows (menú Markinho)**.
- Usa la misma configuración que dejó en la ventana.

**Ejemplo:** en la carpeta Descargas, seleccione cinco PDF, clic derecho › Markinho › Convertir a Markdown
aquí. Listo: cinco archivos `.md` junto a los originales.

## Documentos escaneados y fotos (OCR)

Un documento escaneado es, en realidad, una **foto** del texto. Para convertirlo en texto de verdad,
Markinho usa **OCR** (reconocimiento de caracteres), que "lee" la imagen. Esto ocurre solo cuando el PDF no
tiene texto.

- **Idioma automático**: Markinho reconoce si la página está en portugués, inglés, español, francés,
  alemán, ruso, chino o árabe (los seis últimos necesitan el paquete extra de idiomas, vea más adelante).
- **Letra pequeña**: en páginas limpias con letra pequeña, Markinho usa un segundo lector (PP-OCR), que
  acierta más en esos casos.
- **Manuscrito antiguo**: para documentos escritos a mano en portugués de los siglos XVI a XIX (procesos,
  cartas, libros de registro), instale el paquete extra **Manuscrito** y elija **Manuscrito** en Configuración ›
  Motor de OCR. Devuelve la grafía del documento ("naõ", "Juramto"), sin modernizarla. En una página típica se
  equivoca en cerca de 1 de cada 9 letras; en páginas manchadas, más.
- **Cómo escanear para leer mejor**: use **color de 24 bits** (o escala de grises), **300 a 400 dpi**, página
  recta y bien iluminada, y guarde en PDF o PNG/TIFF. **No** la pase a blanco y negro ni “mejore” la imagen antes:
  eso borra trazos finos que el lector aprovecharía. Letra pequeña o papel viejo piden 400 dpi.
- **Tramos que no se pueden leer**: en Configuración (o `--opt ocr_ilegivel=...`) elige qué hacer con las
  palabras de baja confianza: nada (predeterminado), cambiarlas por **[não inteligível]** (ilegible) o dejar el
  texto leído con un comentario `<!-- [não inteligível] -->`. Markinho nunca inventa lo que no leyó y avisa qué
  páginas tienen esos tramos.
- **Revise siempre**: el OCR puede equivocarse, sobre todo en papel viejo, manchado o torcido. Markinho avisa
  cuando la lectura fue débil y dice qué páginas revisar.

**Ejemplo:** fotografió una página de un libro con el móvil. Arrastre la foto (JPG, PNG o HEIC, la del iPhone) a la ventana: el
texto aparece listo para copiar.

## Calidad, velocidad y motores

En la configuración hay tres **modos**:

- **Rápido**: para muchos archivos digitales (que ya tienen texto). No lee escaneados.
- **Equilibrado** (predeterminado): el mejor para la mayoría de los documentos.
- **Máxima calidad**: más lento, para PDF difíciles (tablas complicadas, artículos científicos). Con el paquete
  **IA de diseño** instalado, usa una IA que se ejecuta en su equipo.

Los **motores** son las distintas "máquinas" de conversión. Déjelo en **Automático**: Markinho elige el mejor
para cada archivo. Los motores que no vienen con Markinho aparecen atenuados en la lista.

**Uso del equipo** (Configuración › Opciones avanzadas › Rendimiento): **Económico** usa la mitad del procesador
y deja el equipo libre para otras cosas; **Equilibrado** (por defecto) usa todo menos un núcleo; **Máximo** usa el
procesador entero y termina antes los lotes grandes y los escaneados. En **Personalizado** usted elige los números.

**Ejemplo:** ¿va a convertir un expediente escaneado de 300 páginas al final del día? Elija **Máximo** y déjelo trabajar.

## Revisar el resultado

- **Ver original al lado**: muestra el PDF original junto al texto. Al desplazar el texto, el original
  acompaña la página correcta. Ideal para revisar una tabla o un número.
- **Cobertura del texto** (Herramientas › Cobertura del texto…): cuando el original trae el texto dentro (PDF
  digital, Word, PowerPoint, hojas de cálculo), Markinho muestra cuántas de sus palabras aparecieron en el
  resultado — por ejemplo **98,7%** — y enumera los fragmentos que faltaron, con la página. **Por defecto el archivo
  sale completo:** encabezados, pies, números de página y sellos se mantienen y cuentan en la nota. Si prefiere
  quitarlos (bueno para lectura corrida o para llevarlo a una IA), haga clic en **Quitar repetidos y convertir de
  nuevo** en la misma ventana o active, en Configuración › Motor, “quitar encabezados/pies de página repetidos” y
  “quitar sellos de firma electrónica” (y, si quiere, “quitar páginas en blanco”). Entonces lo quitado **a propósito** queda fuera de la cuenta y aparece
  aparte — la elección no cambia la nota; **Mantener todo y convertir de nuevo** lo recupera todo. Las fórmulas, las
  correcciones de caracteres y las palabras pegadas en el original aún pueden bajar la nota sin un error real, y la
  nota no ve texto desordenado ni tablas desarmadas. **Es una ayuda: siga revisando siempre su documento.** En
  escaneados, vale el aviso de confianza del OCR.
- **Vista previa**: muestra el texto ya formateado (títulos, negrita, tablas), como va a quedar.
- **Índice**: lista los títulos del documento; haga clic en uno para ir a él.
- **Correcciones**: muestra lo que Markinho arregló solo (acentos cambiados, letras pegadas…).
- Puede **editar** el texto directamente en la pestaña **Markdown** antes de guardar.
- **Texto tachado**: el tachado suele significar “derogado” o “eliminado”. Cuando el original tiene fragmentos
  tachados, aparece una **franja amarilla** con la elección: **mantener tachado** (predeterminado), **quitar**,
  **mover al final** (con la página), **etiqueta para IA** (“[tachado en el original: …]”) o **texto normal**;
  **Revisar uno por uno…** permite elegir fragmento por fragmento. El valor predeterminado está en Configuración ›
  Salida › Texto tachado. En un PDF el tachado se deduce de una línea dibujada sobre las letras: revíselo. **Copiar
  para IA** y los asistentes (MCP) reciben el tachado con la etiqueta, para que la IA no lo tome como vigente.

## Copiar y mandar a la IA

- **Copiar**: copia el texto para pegarlo en cualquier lugar.
- **Para IA**: prepara el texto para ChatGPT, Claude, Gemini… Quita lo que solo estorba (imágenes, marcas de
  página), mide el tamaño en **tokens** (la "regla" que usan las IA) y, si es demasiado grande, lo divide en
  partes para pegar una por vez.
- **Solo un trozo**: seleccione una parte del texto antes de hacer clic en **Copiar** o **Para IA** — solo esa
  parte se copia.

**Ejemplo:** un informe de 200 páginas no cabe en una conversación. Haga clic en **Para IA**, elija el tamaño
de las partes, copie la Parte 1, péguela en la IA, luego la Parte 2…

Markinho no usa IA ni gasta nada aquí: solo prepara el texto. Quien lo envía es usted, al pegarlo.

## Exportar a Word, PDF y otros formatos

Haga clic en **Exportar…** para convertir el texto en **Word, PDF, HTML, ODT, PowerPoint, EPUB** y otros.

- **Plantilla ABNT**: al exportar a Word puede usar el formato de la norma brasileña ABNT (márgenes, fuente,
  interlineado) — útil para trabajos académicos en Brasil.
- El camino inverso también funciona: abra un `.md` y expórtelo a Word.

**Ejemplo:** convirtió un PDF antiguo, corrigió el texto y quiere un Word editable. **Exportar… › Word**.

## Solo las tablas a Excel

En **Exportar…**, los formatos **Excel — solo las tablas** y **CSV — solo las tablas** sacan solo las tablas
del documento, una por hoja, con los números ya como números (se pueden sumar).

**Ejemplo:** un extracto bancario en PDF se convierte en una hoja de cálculo para filtrar y sumar sus gastos.

## Anonimizar datos personales

Antes de mandar un documento a alguien (o a una IA), puede **ocultar los datos personales**.

- Marque **Anonimizar datos personales** en la configuración y haga clic en **Opciones…**, o use
  **Herramientas › Anonimizar un archivo Markdown…** para un archivo ya guardado.
- Markinho encuentra el **DNI/NIE** de España, el **CUIT/CUIL** de Argentina, la **CURP** de México, el **SSN** de
  EE. UU. y el **CPF, CNPJ y PIS** de Brasil (comprobando que cada número sea válido, para no tocar números
  comunes), además de **tarjetas, correo, dirección, fecha de nacimiento** y **nombres** después de pistas como
  "Sr.", "Sra.", "Don", "Doña", "paciente", "demandado", "nombre:".
- **Nombres sin pista** ("Ayer Maria Souza compareció…", "Hablé con Rosa"): con el paquete extra **Nombres**
  instalado, un modelo de IA que funciona en su propio equipo también encuentra esos nombres (fue entrenado en
  portugués). El nombre completo sale de todo el texto; un nombre de una sola palabra ("Rosa", "Vitória") sale solo
  donde el modelo vio una persona (el color y la ciudad quedan). Unos 2 segundos por página. También puede
  equivocarse: revise siempre.
- **Su lista**: escriba nombres que no encontraría solo, uno por línea. Para separar por tipo, cree
  **etiquetas**: una línea `[EMPRESA]` hace que los nombres de abajo pasen a ser `[EMPRESA 1]`,
  `[EMPRESA 2]`… (o use el botón **Nueva etiqueta…**).
- **Aviso de lo que queda**: si queda algo que todavía ayude a descubrir a la persona (una dirección, una
  edad), Markinho avisa. Quitar solo el nombre no basta.
- **Lista estándar (archivo .txt)**: si trabaja siempre con el mismo cliente o con documentos estándar,
  guarde los nombres que siempre deben salir en un archivo .txt (mismo formato que la lista, con etiquetas) y
  elíjalo en **Elegir lista estándar…**. Vale siempre, junto con el cuadro, que queda para lo que sea
  diferente. Después, **Añadir a la lista estándar** agrega a la lista estándar lo que escribió en el cuadro,
  sin repetir (guardando una copia `.bak` de la versión anterior), y **Guardar en archivo…** guarda solo las
  entradas nuevas en un archivo aparte. Si el archivo desaparece, Markinho avisa y usa solo el cuadro.
- **Olvidar**: en **Ayuda › Olvidar carpetas y listas guardadas…** borra las últimas carpetas usadas y, si
  quiere, la lista de nombres y la elección de la lista estándar (el archivo .txt no se borra).
- **Tabla de correspondencia** (opcional): guarda en un archivo aparte quién es `[PERSONA 1]`, para poder
  deshacerlo después. Guarde ese archivo en un lugar seguro, lejos del documento.

**Ejemplo:** "La paciente María García, DNI 12345678Z, nacida el 5 de marzo de 1980, vive en la Calle Mayor 12"
pasa a ser "La paciente [PERSONA 1], DNI [DNI 1], nacida el [NACIMIENTO 1], vive en la [DIRECCIÓN 1]".

También funciona con documentos de Brasil: "O réu João da Silva, CPF 123.456.789-09, mora na Rua das Flores, 123"
pasa a ser "O réu [PERSONA 1], CPF [CPF 1], mora na [DIRECCIÓN 1]".

**Importante:** la anonimización automática nunca es 100 %. **Revise siempre** el resultado antes de compartir.

## Pegar y convertir

Copie un texto de una página web, de Word o de un correo y haga clic en **Pegar** (o **Ctrl+Shift+V**): se
convierte en Markdown al instante. Si copia una **imagen** (una captura de pantalla), Markinho lee el texto
que contiene.

**Ejemplo:** hizo una captura de una tabla en un sitio web. Cópiela y haga clic en **Pegar**.

## Dividir y unir

- **Dividir por títulos** (Herramientas): corta un documento grande en varios archivos, uno por capítulo.
- **Unir todos en un .md** (Herramientas): lo contrario, junta varios en uno.

**Ejemplo:** unos apuntes de 300 páginas se convierten en 12 archivos, uno por capítulo, para estudiar por
partes.

## Comparar dos versiones

**Herramientas › Comparar dos versiones…** muestra qué cambió entre dos documentos: lo que entró, lo que
salió y lo que se modificó, palabra por palabra.

**Ejemplo:** el proveedor mandó el "contrato revisado". Compárelo con el anterior y vea qué
cambiaron.

## Carpeta vigilada

**Herramientas › Carpeta vigilada…**: elige una carpeta, y cada archivo que llegue a ella se convierte solo
mientras Markinho esté abierto (y lo que llegó con él cerrado se convierte al abrirlo).

**Ejemplo:** apunte a la carpeta donde el escáner guarda los documentos. Cada página escaneada se convierte en
texto automáticamente.

## Usar con asistentes de IA

- **Exportar como skill para IA** (Herramientas): convierte un documento grande (un manual, una norma) en un
  paquete que asistentes como Claude pueden consultar por partes.
- **Asistentes de IA (MCP)** (Herramientas): permite que programas como Claude Desktop, Cursor, VS Code,
  Windsurf, Gemini CLI, Codex o LM Studio conviertan archivos a través de Markinho — solo en las carpetas que usted
  autorice, y solo guardando si lo permite. Elija el asistente y haga clic en **Conectar** (después, cierre y abra
  el asistente). En documentos largos, el asistente lee primero el índice y solo las partes que necesita, lo que
  gasta menos tokens. Marque **Anonimizar siempre lo que lee el asistente** para ocultar CPF, nombres y correos
  antes de que vea el texto. Para asistentes de terminal sin MCP, use **Instrucciones para otros asistentes
  (AGENTS.md)**.
- **Copiar manual para la IA** (en la misma ventana): copia un texto que explica a la IA cómo funciona Markinho y
  cómo conectarse a él. Péguelo en la conversación y pregunte “¿Cómo conecto Markinho aquí?”: explica los pasos
  exactos para su versión, y **el cambio lo hace usted** (el manual le dice que no toque archivos ni ejecute
  comandos). Sirve para cualquier asistente, incluso uno que no está en la lista o cambió de versión — y es lo que
  debe hacer si, después de conectar, el asistente no ve Markinho.
- **Alerta de manipulación de la IA (prompt injection):** si el documento tiene texto que usted no ve (letra
  blanca, oculta, diminuta o detrás de una imagen), frases que dan órdenes a la IA (incluso disfrazadas), enlaces que pueden sacar sus datos o caracteres invisibles, aparece una **franja roja** y la
  conversión de ese archivo **se detiene hasta que usted decida**. Cada alerta tiene su botón **Ignorar esta
  alerta** (si es una falsa alarma, ese fragmento se queda); abajo, **Quitar los fragmentos y continuar** (quita
  los que no ignoró) o **Ignorar todas las alertas y continuar**. **Revisar las alertas** las trae de vuelta.
  Para leer una alerta: **haga clic en el fragmento** y queda marcado en amarillo en el texto; pase el ratón
  para ver el fragmento entero (o haga clic en **ver todo**); haga clic en **Página N** (o en **Ver en el
  original — página N**) para abrir el original en esa página. Antes de eso, nada de ese archivo se guarda, se copia ni
  se entrega a una IA. En un lote, solo se detienen los archivos con alerta; los demás siguen, y al final la
  ventana muestra los listos y los que esperan su decisión. Markinho recuerda la decisión para ese archivo. Para
  quitar siempre, sin preguntar, marque **Quitar texto oculto** en la Configuración. **Markinho no garantiza
  detectar todos los intentos y también puede dar falsas alarmas** — revise el fragmento (botón **Ver en el
  original**) antes de decidir. La alerta viene activada; para desactivarla, desmarque **Alerta de manipulación de la IA** en la Configuración (o la opción `--sem-alerta-ia` en la terminal). Para los
  asistentes de IA (MCP) siempre está activada.
- **Nada entra en Markinho, solo sale:** la IA usa Markinho, pero no puede cambiarlo. Si el archivo de carpetas
  se modifica fuera del programa (por ejemplo, por una IA), Markinho lo ignora y la ventana avisa: revise las
  carpetas y haga clic en **Guardar**.

## Paquetes extra

Algunas funciones que usan pocas personas vienen aparte, para que el instalador sea más pequeño
(**Herramientas › Paquetes extra…**):

- **IA de diseño**: activa el motor Docling, que entiende páginas difíciles (artículos científicos, tablas
  complicadas, varias columnas). La conversión es más lenta; para Word, Excel y PDF simples no hace falta.
- **Idiomas extra del OCR**: leer escaneados en español, francés, alemán, ruso, chino y árabe.
- **Fórmulas y código** (necesita la IA de diseño): convertir ecuaciones en texto editable (LaTeX).
- **Nombres**: en la anonimización, encontrar también nombres de personas sin pista (vea "Anonimizar datos personales").
- **Manuscrito**: leer letra manuscrita antigua en portugués (vea "Documentos escaneados y fotos (OCR)").

Descargue el archivo `.zip` una vez (con el navegador) y haga clic en **Instalar desde un archivo…**. Después
funciona sin internet. El instalador de Windows también ofrece estos paquetes durante la instalación.

**¿Cuál instalar?** En la instalación (Windows) y al abrir el programa por primera vez, Markinho pregunta **qué
tipo de documento va a convertir más** y recomienda el paquete adecuado: escaneados en otros idiomas → Idiomas
del OCR; artículos científicos con fórmulas → IA de diseño y Fórmulas. Para contratos, expedientes e
informes no hace falta ninguno. Puede responder de nuevo en **Herramientas › Asistente inicial**.

**Ejemplo:** convierte artículos de física para estudiar. Responda "Artículos científicos": Markinho activa la
Máxima calidad e indica los paquetes IA de diseño y Fórmulas, que convierten las ecuaciones en texto editable.

## Apariencia y accesibilidad

- **Diseño de la ventana**: **Central** (el predeterminado: menú lateral, franja con documento, cola, velocidad,
  motor y MCP arriba, tarjeta del resultado y pie del lote) o **Clásico** (la ventana de antes, con barra de
  herramientas y los pasos ① ② ③). Los dos tienen **tema claro, oscuro y alto contraste** (negro, blanco y amarillo) o el del sistema.
- Para cambiar rápido: botón **Apariencia** arriba en la ventana (o menú **Ver › Apariencia**). Para todo a la
  vez: **Apariencia y accesibilidad…** — diseño, tema, **fuente**, **tamaño de las letras** (80% a 200%) y
  **espacio entre letras**. Cambia al instante; **Cancelar** vuelve a lo que era y **Volver a lo predeterminado**
  lo deshace todo.
- Atajos: **Ctrl+Alt+=** letras más grandes, **Ctrl+Alt+−** letras más pequeñas (toda la ventana). El texto del
  documento tiene su propio tamaño: **A− / A+** junto a las pestañas (Ctrl + / Ctrl −).
- **Fuentes libres** incluidas en el programa: **Atkinson Hyperlegible** (letras fáciles de distinguir, creada por
  el Braille Institute para baja visión), **OpenDyslexic** (para personas con dislexia) y **JetBrains Mono**
  (letras del mismo ancho). Solo valen dentro de Markinho; no se instala nada en el ordenador.
- **Lectores de pantalla** (NVDA, Narrador, VoiceOver, Orca): todos los botones del menú lateral tienen nombre y
  explicación, se alcanzan con **Tab** y funcionan con Intro/Espacio. La franja de arriba y la tarjeta del
  resultado también reciben el Tab y leen un resumen (por ejemplo, “Documento: contrato.pdf; Cola: 2/3…”). En el
  pie del lote, cada archivo dice su estado con palabras (listo, en la cola, esperando decisión…), no solo con color.

## Privacidad y confidencialidad

- **No necesita acceder a nada fuera de su equipo.** Markinho funciona sin internet, no tiene publicidad y no
  "cuenta" lo que hace. Cuidado solo con las carpetas sincronizadas con la nube (OneDrive, Google Drive…): lo que
  guarde en ellas lo copia el programa de la nube, no Markinho.
- **No busca actualizaciones solo**: de vez en cuando le recuerda revisar la página del proyecto.
- Si hay un problema, **Ayuda › Generar informe de error…** crea un archivo **sin el contenido de sus
  documentos** para que lo envíe, si quiere.
- Al **pegar** un texto en una IA de internet, entonces sí el texto va a ese servicio. Para documentos
  confidenciales, anonimice antes.

## Funciones que pasan desapercibidas

- **PDF con contraseña**: Markinho pide la contraseña en una ventana (y vuelve a pedirla si es incorrecta). En la terminal: `--senha`.
- **PDF incompleto o dañado**: recupera las páginas enteras que pueda leer y avisa cuántas fueron.
- **Solo algunas páginas**: el campo **Páginas (opcional)** (en la pantalla inicial del modo Simple y en el panel
  izquierdo del Completo) acepta `1-3,5`. Vale para PDF, y la revisión de cobertura cuenta solo esas páginas.
- **Documento nuevo**: el botón **Documento nuevo** (o Archivo › Documento nuevo en blanco) abre un Markdown vacío
  para escribir o pegar y luego **Exportar…**.
- **Más formatos**: en la ventana de exportación, Word, PDF, HTML, ODT, EPUB, PowerPoint y RTF van primero; LaTeX,
  Typst, AsciiDoc y los demás formatos menos comunes quedan después del separador **Más formatos**. Word lleva las imágenes.
- **Avisos que no son error** (sin el icono ⚠): Markinho informa lo que vio, por ejemplo *Tablas en las páginas 3, 5*
  (la **IA de diseño** lee mejor las tablas difíciles), *Codificación del archivo: UTF-16* (cualquier texto en UTF-16,
  Windows, cirílico, japonés… sale siempre en **UTF-8**), *Fin de línea: Windows (CRLF)* (el resultado usa LF),
  *Archivo de texto grande* y *Tabla grande* (CSV y Excel con 10 mil filas o más).
- **Informe del lote** (Herramientas): una fila por archivo, con palabras, tablas, páginas leídas por OCR, páginas de
  texto, páginas en blanco quitadas y pasajes ilegibles.
- **Correcciones**: la pestaña muestra el nombre de cada carácter invisible quitado (por ejemplo, «espacio de ancho cero (U+200B)»).
- **Anonimización**: sin el paquete de nombres, Markinho avisa que pueden quedar nombres de personas; un CPF o CNPJ con
  dígito verificador incorrecto también cuenta como riesgo.
- **Terminal**: `--cobertura-minima 98` (falla si la cobertura queda por debajo), `--substituir 'Borrador=>Final'`
  (cambia en el Markdown terminado, con expresión regular, se puede repetir), `--retomar` (continúa un lote detenido) y `--senha`.

## Problemas comunes

- **"Ningún texto reconocido"**: el archivo es escaneado y el OCR está desactivado, o la imagen es muy mala.
  Compruebe en la configuración que el OCR esté activado y pruebe el modo **Máxima calidad**.
- **Letras cambiadas o sin acento**: abra la pestaña **Correcciones** y revise; en escaneados, la calidad de
  la imagen cuenta mucho.
- **La tabla salió desordenada**: pruebe el modo **Máxima calidad** (con el paquete IA de diseño
  acierta más tablas) o exporte **solo las tablas** a Excel.
- **Tardó en abrir la primera vez**: es normal justo después de instalar (el antivirus de Windows revisa los
  archivos). Haga clic una vez y espere la ventanita "Abriendo Markinho…".
- **Ecuaciones**: las de Word, PowerPoint y LibreOffice salen en LaTeX (`$x^2$` dentro del texto,
  `$$…$$` cuando van destacadas). En PDF digital (hecho en la computadora, como artículos de
  LaTeX), Markinho reconoce las fórmulas por las fuentes matemáticas; las grandes, de varias
  líneas, y las de PDF escaneado salen mejor con los paquetes **IA de diseño** y **Fórmulas**.
- **¿Quiere una versión nueva?** **Ayuda › Buscar actualizaciones…** abre la página con las versiones.

## Críticas y sugerencias

Si algo le resultó confuso, echó de menos una función o apareció un error, cuéntenos.

- **Ayuda › Críticas y sugerencias…** abre una ventanita con dos caminos:
  - **GitHub** (necesita una cuenta gratuita): abre un formulario con la versión y el sistema ya completados.
    La conversación es pública y ayuda a otras personas con la misma duda.
  - **Correo**: escriba a **markinhoconverter@gmail.com**, sin cuenta. Puede escribir en español.
- **Informe técnico** (opcional): marque **Incluir el informe técnico** para enviar los errores desde que se
  abrió el programa, con los nombres de archivo cambiados (arquivo1.pdf…). Si hubo un error, ya viene marcado.
  Cuando es demasiado grande para el enlace, Markinho lo copia y avisa: solo pegue con **Ctrl+V**.
- **¿Error con un archivo concreto?** Adjunte una copia **sin datos personales** (en GitHub, arrástrela al
  cuadro de texto; en el correo, como adjunto).
- Solo se incluyen la versión del programa y el sistema (y el informe, si está marcado) — **nunca sus documentos**. No adjunte documentos
  confidenciales; para mostrar un ejemplo, use un archivo sin datos personales.
- Las ideas son muy bienvenidas, pero Markinho no acepta código de otras personas (tiene un único autor).

**Ejemplo:** "Convierto extractos bancarios cada mes y me gustaría que Markinho sumara las columnas" →
**Sugerir una mejora**.
