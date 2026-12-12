# Vitrine e divulgação do Markinho

Guia prático do que **só o dono pode fazer** (o ambiente do Claude não tem permissão para mudar as
configurações do repositório) e textos prontos para divulgar. Conferido em 04/12/2026.

> **Ordem recomendada:** 1) ligar o site e arrumar a página do GitHub → 2) publicar a primeira versão
> (Release) → 3) só então divulgar. Divulgar sem instalador para baixar desperdiça a visita.

---

## 1. Configurações do repositório (5 minutos, uma vez só)

### 1.1 Ligar o site (GitHub Pages)
1. Abra https://github.com/dontstopbelieve/markinho/settings/pages
2. Em **Build and deployment › Source**, escolha **Deploy from a branch**.
3. Em **Branch**, escolha **main** e a pasta **/docs**. Clique em **Save**.
4. Em 1–2 minutos o site aparece em https://dontstopbelieve.github.io/markinho/

### 1.2 Descrição, site e tópicos (o que o Google e a busca do GitHub leem)
Na página inicial do repositório, clique na **engrenagem ⚙** ao lado de **About** (à direita):

- **Description** (copie e cole):
  `Convert PDF, Word, Excel, PowerPoint and scanned documents to clean Markdown — works offline. OCR, tables to Excel, formulas to LaTeX, anonymization (LGPD/GDPR), RAG chunks and a local MCP server. Free for Windows, macOS and Linux.`
- **Website**: marque **Use your GitHub Pages website** (ou cole `https://dontstopbelieve.github.io/markinho/`).
- **Topics** (digite um por um, Enter depois de cada):
  `pdf-to-markdown` `markdown` `markdown-converter` `ocr` `docx` `pdf` `offline` `privacy` `lgpd` `gdpr`
  `anonymization` `llm` `rag` `mcp-server` `obsidian` `desktop-app` `pyside6` `document-conversion`
  `tesseract` `windows`
- Deixe marcado **Releases**; desmarque **Packages** e **Deployments** (deixa a lateral limpa).

### 1.3 Imagem de prévia (aparece quando alguém compartilha o link)
1. Abra https://github.com/dontstopbelieve/markinho/settings
2. Em **Social preview › Edit › Upload an image**, escolha `docs/img/social_preview.png`
   (baixe antes: abra o arquivo no GitHub e clique em **Download raw file**).

### 1.4 Ser encontrado pelo Google
1. Entre em https://search.google.com/search-console com sua conta Google (grátis).
2. **Adicionar propriedade › Prefixo do URL** → `https://dontstopbelieve.github.io/markinho/`
3. Verificação: escolha **Tag HTML**, copie só o código que aparece em `content="..."` e me mande —
   eu coloco no site. Depois clique em **Verificar**.
4. Em **Sitemaps**, envie `sitemap.xml`.

---

## 2. Instalar sem o aviso assustador do Windows

Hoje, quem baixa o instalador vê o aviso azul **“O Windows protegeu o computador”** (SmartScreen),
porque o programa não tem assinatura digital. Três caminhos **gratuitos**, do mais fácil ao mais trabalhoso:

| Caminho | Custo | Tira o aviso? | O que exige |
|---|---|---|---|
| **Microsoft Store** | Grátis para pessoa física (a taxa de US$ 19 acabou em 2025) | **Sim** — a loja assina e instala | Conta de desenvolvedor individual; enviar um pacote **MSIX** (a loja assina de graça). **Não** enviar .exe/.msi: a loja exige que eles venham assinados com certificado pago |
| **winget** (`winget install Markinho`) | Grátis | Não sozinho — mas quem instala pelo terminal não vê o aviso do navegador | Um pedido (PR) no repositório `microsoft/winget-pkgs` com o link do instalador da Release |
| **SignPath Foundation** | Grátis para código aberto | **Sim**, para todos os downloads | Projeto com licença aberta (AGPL ok), build automático no GitHub Actions (já temos), verificação em 2 etapas no GitHub, página de política de assinatura e o texto “Free code signing provided by SignPath.io, certificate by SignPath Foundation”. O “editor” que aparece no Windows passa a ser a SignPath Foundation. |

**Recomendação:** depois da primeira Release, **(1) Microsoft Store** — é o que mais tranquiliza quem não é
técnico (“baixe na Microsoft Store”); **(2) pedir a SignPath** em paralelo (a análise leva semanas);
**(3) winget** quando a versão estiver estável. Para a Store: https://developer.microsoft.com/store/register
→ **Get started for free** → **Individual developer**. Se a página pedir taxa, você caiu no cadastro antigo:
volte pela página de marketing da Store.

> Atenção à regra “nada de componente proprietário” da SignPath: nossas dependências são todas abertas
> (THIRD_PARTY_LICENSES.md), então atendemos. Quando quiser, eu preparo a página de política de assinatura
> e o ajuste do GitHub Actions.

---

## 3. Textos prontos para divulgar

Regras de ouro: poste **depois** da Release; responda os comentários nas primeiras 2 horas; não poste em
todos os lugares no mesmo dia (um por dia); seja honesto sobre limitações — isso gera confiança.

### 3.1 Hacker News (Show HN) — em inglês, terça a quinta, 9h–11h de Brasília
**Título:** `Show HN: Markinho – Offline PDF/Word/scans to Markdown converter, no GPU`

**Texto:**
```
Hi HN! I built Markinho, a desktop app (Windows/macOS/Linux) that converts PDF, Word, Excel,
PowerPoint, EPUB and scanned documents to clean Markdown – entirely offline, no account, no GPU.

Why: most good converters are either cloud services (not OK for contracts or medical records) or
Python libraries that need a GPU and a terminal. I wanted something my non-technical colleagues
could drag a file into.

What it does:
- Native PDF reader (columns, tables across pages, headers/footers), OCR for scans (Tesseract + PP-OCR)
- Formulas from digital PDFs to LaTeX by reading the math fonts – no AI model
- Anonymization: replaces names, IDs, e-mails, phones with [NAME 1], [CPF 1]… and warns what still identifies someone
- Side-by-side view with the original PDF to check the result
- Chunks for RAG (JSON/JSONL), a local MCP server limited to folders you allow, --json CLI output
- Prompt-injection warning without AI: looks for hidden text (white/tiny letters, hidden slides…) that talks to
  the AI, shows the passage and lets you keep or remove it. Not a guarantee – it misses things and can raise false alarms
- UI in English, Portuguese and Spanish; AGPL-3.0

There's a test that runs the whole conversion with the network blocked on every change.
I measured it on the public olmOCR-bench; numbers and weaknesses are in the README.

https://github.com/dontstopbelieve/markinho
Feedback very welcome – especially documents where it fails.
```

### 3.2 Reddit
**r/ObsidianMD** — título: `I made a free offline app that turns PDFs, Word files and scans into clean Markdown for your vault`
```
Drag a PDF/DOCX/scan in, get Markdown with images in a <name>_assets folder, an Obsidian output
(Obsidian profile), tables preserved and YAML frontmatter. No internet needed – it runs with the
network off. Windows/macOS/Linux, free and open source (AGPL).
Screenshots + download: https://github.com/dontstopbelieve/markinho
Would love to hear which documents break it.
```

**r/LocalLLaMA** — título: `Offline document → Markdown converter with anonymization, RAG chunks and a local MCP server (no GPU)`
```
For people feeding documents to local models: Markinho converts PDF/Office/scans to token-friendly
Markdown on CPU, can anonymize personal data before it reaches any model, outputs RAG chunks
(JSON/JSONL) and has a local MCP server restricted to folders you authorize. It also warns when a
document hides text meant to give orders to the AI (prompt injection) and lets you decide what to do — it
does not catch everything. Optional image descriptions use Ollama only. https://github.com/dontstopbelieve/markinho
```

**r/selfhosted** e **r/opensource** — título: `Markinho: open-source document-to-Markdown converter that works offline (desktop app)`
(use o texto do Show HN, mais curto.)

**r/brdev** — título: `Fiz um conversor de PDF/Word/escaneado para Markdown que roda sem internet (e esconde CPF)`
```
Projeto pessoal, gratuito e de código aberto: o Markinho converte PDF, Word, Excel, PowerPoint e
páginas escaneadas em texto limpo (Markdown), tudo no seu computador. Tem OCR, tabelas para Excel,
fórmulas em LaTeX e anonimização (CPF, CNPJ com dígito verificador, nomes, e-mails…) pensando na LGPD.
Também avisa quando o documento esconde texto para dar ordens à IA (prompt injection): mostra o trecho e
você decide se mantém ou tira — não pega tudo e pode dar alarme falso.
Lê bem documentos do PJe e do SEI. Interface em português. Sem versão paga, sem
limite de computadores e sem chave de licença.
https://dontstopbelieve.github.io/markinho/pt/
Críticas são muito bem-vindas.
```

### 3.3 TabNews (pt) — título: `Markinho: conversor de documentos para Markdown que funciona sem internet`
Use o texto do r/brdev e acrescente um parágrafo contando **por que** fez o programa e o que aprendeu
(o TabNews valoriza a história). Inclua a animação `docs/img/demo_pt.webp` (se o site pedir GIF, gere com `python packaging/vitrine/gif.py`).

### 3.4 LinkedIn (pt)
```
Lancei o Markinho, um programa gratuito que transforma PDFs, documentos do Word e páginas escaneadas
em texto limpo — sem precisar de internet: tudo é feito no seu computador.

Para quem trabalha com contratos, processos e prontuários, isso faz diferença: dá para levar o
conteúdo para o ChatGPT ou o Claude depois de esconder CPF, nomes e endereços, tudo no próprio computador.

✔ Totalmente grátis — sem versão paga, sem cadastro
✔ Privacidade: não precisa acessar nada fora do seu computador
✔ Instale só o que precisar (um instalador só, pacotes opcionais como a IA de layout)
✔ Instale em quantos computadores quiser — sem chave, sem limite
✔ Você no controle: do modo simples (arrastar e soltar) às configurações avançadas
✔ No seu idioma: português, inglês e espanhol (e o OCR lê mais 6 idiomas com o pacote extra)
✔ Lotes: dezenas de arquivos ou uma pasta inteira, todos de uma vez
✔ Recursos difíceis de achar: anonimização que confere o dígito do CPF/CNPJ, fórmulas sem IA,
  PDF original rolando junto com o texto, limpeza de PDFs do PJe/SEI e Word no padrão ABNT
✔ Aviso de ordens escondidas para a IA: mostra o trecho suspeito e você decide (não pega tudo)
✔ Windows, macOS e Linux, em português, inglês e espanhol
Baixe em: https://dontstopbelieve.github.io/markinho/pt/
#LGPD #privacidade #InteligenciaArtificial #produtividade #codigoaberto
```

### 3.5 Diretórios (cadastro único, trazem visitas por anos)
- **AlternativeTo** (https://alternativeto.net) — cadastre como alternativa a *Adobe Acrobat (export)*,
  *Marker*, *Docling*, *MarkItDown*. Categoria: *Document converter*. Licença: Open Source. Plataformas: Windows, Mac, Linux.
- **Product Hunt** — lançar numa terça; tagline: `Turn any document into clean Markdown — offline`.
  Use `social_preview.png` e as telas de `docs/img/`.
- **Servidores MCP**: abrir PR em `punkpeye/awesome-mcp-servers` (seção *File Systems* ou *Data Platforms*)
  e cadastrar no registro oficial do MCP (registry.modelcontextprotocol.io). Linha sugerida:
  `[Markinho](https://github.com/dontstopbelieve/markinho) – Offline document → Markdown converter (PDF, Office, scans with OCR, anonymization); only reads folders you authorize.`
- **Listas “awesome”**: `awesome-markdown`, `awesome-obsidian`, `awesome-privacy`, `awesome-selfhosted`
  (esta exige versão publicada e pacote Linux — já temos .deb/AppImage).

### 3.6 Palavras-chave que o site e o README já cobrem
pdf to markdown · convert pdf to markdown offline · scanned pdf to text · docx to markdown ·
anonymize documents · LGPD · GDPR · pdf para markdown · converter pdf escaneado em texto ·
anonimizar documentos · pdf a markdown · documentos para IA / ChatGPT / Claude · RAG · MCP server

Fontes conferidas em 04/12/2026: signpath.org/terms · about.signpath.io/product/open-source ·
blogs.windows.com (registro gratuito para desenvolvedor individual, 10/09/2025) ·
learn.microsoft.com/windows/package-manager/package/repository
