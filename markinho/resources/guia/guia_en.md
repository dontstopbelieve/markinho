# Markinho guide

This guide shows what each part of Markinho does and when to use it, with an example for each topic.
Click a topic in the list on the side to jump to it.

## What Markinho is and why use it

Markinho turns documents (PDF, Word, Excel, PowerPoint, web pages, photos, scans…) into **Markdown**: plain
text organized with headings, lists and tables, that any program understands.

**What it is for:**

- **To use with AI** (ChatGPT, Claude, Gemini…): AI understands clean text much better than a PDF.
  Example: you have a 40-page contract in PDF and want the AI to summarize the penalty clauses. Convert it
  in Markinho, copy the text and paste it into the AI.
- **To edit and reuse**: the text comes out organized, ready to become a new Word document, a PDF or a page.
- **Confidentially**: **everything is done on your computer**, with no need for the internet. This
  matters for contracts, legal cases, medical records and anything confidential.

## First steps: converting a document

The simplest way, in three steps (the bar at the top of the window shows which step you are on):

1. **Add**: drag the file onto the window, or click **Add**.
2. **Convert**: with **Convert when added** turned on (it comes on), conversion starts by itself. If it is
   off, click **▶ Convert** (or press **F5**).
3. **Save, copy or export**: the text appears on screen. Click **Save .md**, **Copy** or **Export…**.

**Example:** drag `contract.pdf` onto the window → wait for the ✔ in the list → click **Copy** → paste it
into the AI or an e-mail.

**Want to try it first, without using a document of your own?** On the start screen, click **Try it with a
sample**: Markinho opens and converts a fictitious agreement (with an ID number, e-mail, phone and a table, all
made up). You can check the result, copy it, save it and try anonymization freely.

**Simple mode and Full mode** (buttons at the top right): **Simple** shows only the essentials, great for
beginners. **Full** shows the file list, the settings and all the tools. You can switch at any time
(shortcuts **Ctrl+1** and **Ctrl+2**).

## Many files at once

Drag several files (or a whole folder, with **File › Add folder…**). They go into the list on the left and
are converted one by one.

- **Save all**: saves all results at once into a folder you choose.
- **Merge all into one .md** (Tools menu): puts everything in a single file. Useful to send several
  documents to the AI at once.
- **If the computer shuts down halfway**: when you open it again, Markinho offers to continue where it
  stopped, without redoing what was already done.

**Example:** you received 30 invoices in PDF. Drag them all, wait for the conversion, click **Save all** and
pick the folder.

## Windows right-click (without opening the program)

On Windows, right-click a file and choose **Markinho › Convert to Markdown here**. The `.md` file appears in
the same folder, without opening the window. It works with several selected files.

- On **Windows 11**, the menu is under **Show more options**.
- To turn this menu on or off: **Tools › Windows right-click (Markinho menu)**.
- It uses the same settings you left in the window.

**Example:** in your Downloads folder, select five PDFs, right-click › Markinho › Convert to Markdown here.
Done: five `.md` files next to the originals.

## Scanned documents and photos (OCR)

A scanned document is really a **photo** of the text. To turn it into real text, Markinho uses **OCR**
(character recognition), which "reads" the image. This happens automatically when the PDF has no text.

- **Automatic language**: Markinho recognizes whether the page is in Portuguese, English, Spanish, French,
  German, Russian, Chinese or Arabic (the last six need the extra languages pack, see below).
- **Small print**: on clean pages with small letters, Markinho uses a second reader (PP-OCR), which gets
  more right in those cases.
- **Old handwriting**: for handwritten Portuguese documents from the 16th to the 19th century (court records,
  letters, registers), install the **Handwriting** extra pack and choose **Handwriting** in Settings › OCR
  engine. It keeps the document's own spelling ("naõ", "Juramto"), without modernizing it. On a typical page
  it gets about 1 letter in 9 wrong; more on stained pages.
- **How to scan for better reading**: use **24-bit color** (or grayscale), **300 to 400 dpi**, a straight,
  well-lit page, and save as PDF or PNG/TIFF. Do **not** turn it into black and white or “enhance” the image
  beforehand: that erases thin strokes the reader would use. Small print or old paper call for 400 dpi.
- **Passages that cannot be read**: in Settings (or `--opt ocr_ilegivel=...`) you choose what to do with
  low-confidence words: nothing (default), replace them with **[não inteligível]** (unintelligible) or keep the
  text read with a comment `<!-- [não inteligível] -->`. Markinho never invents what it could not read and tells
  you which pages have such passages.
- **Always review**: OCR can get letters wrong, especially on old, stained or crooked paper. Markinho warns
  you when the reading was weak and tells you which pages to check.

**Example:** you photographed a book page with your phone. Drag the photo (JPG, PNG or HEIC, the iPhone format) onto the window: the
text appears, ready to copy.

## Quality, speed and engines

The settings have three **modes**:

- **Fast**: for many digital files (that already have text). Does not read scans.
- **Balanced** (default): the best for most documents.
- **Maximum quality**: slower, for difficult PDFs (complicated tables, scientific papers). With the **Layout AI**
  pack installed, it uses an AI that runs on your computer.

**Engines** are the different conversion "machines". Leave it on **Automatic**: Markinho picks the best one
for each file. Engines that do not come with Markinho appear greyed out in the list.

**Computer usage** (Settings › Advanced options › Performance): **Light** uses half of the processor and leaves
the computer free for other things; **Balanced** (default) uses all but one core; **Maximum** uses the whole
processor and finishes large batches and scans sooner. In **Custom** you choose the numbers.

**Example:** converting a 300-page scanned case file at the end of the day? Choose **Maximum** and let it run.

## Checking the result

- **View original side by side**: shows the original PDF next to the text. As you scroll the text, the
  original follows to the right page. Great for checking a table or a number.
- **Text coverage** (Tools › Text coverage…): when the original carries its text inside (digital PDF, Word,
  PowerPoint, spreadsheets), Markinho shows how many of its words appeared in the result — for example **98.7%** —
  and lists the passages that were missing, with the page. **By default the file comes out complete:** headers,
  footers, page numbers and stamps stay and count in the score. If you prefer to remove them (good for continuous
  reading or for sending to an AI), click **Remove repeated parts and convert again** in the same window or, in
  Settings › Engine, turn on “remove repeated headers/footers” and “remove electronic signature stamps” (and, if you like, “remove blank pages”). What was
  removed **on purpose** is then left out of the count and shown separately — the choice does not change the score; **Keep
  everything and convert again** brings it all back. Formulas, character corrections and words glued together in
  the original can still lower the score without a real error, and the score does not see reordered text or broken
  tables. **It is an aid: always keep checking your document.** For scans, see the OCR confidence warning.
- **Preview**: shows the text already formatted (headings, bold, tables), as it will look.
- **Outline**: lists the document headings; click one to jump to it.
- **Fixes**: shows what Markinho fixed by itself (swapped accents, letters stuck together…).
- You can **edit** the text directly in the **Markdown** tab before saving.
- **Struck-through text**: strikethrough usually means “revoked” or “removed”. When the original has struck
  passages, a **yellow bar** offers: **keep struck through** (default), **remove**, **move to the end** (with the
  page), **label for AI** (“[struck through in the original: …]”) or **plain text**; **Check one by one…** lets you
  choose passage by passage. The default is in Settings › Output › Struck-through text. In a PDF the strikethrough is
  inferred from a line drawn over the letters: please check. **Copy for AI** and AI assistants (MCP) get struck text
  with the label, so the AI does not take it as valid.

## Copying and sending to AI

- **Copy**: copies the text to paste anywhere.
- **For AI**: prepares the text for ChatGPT, Claude, Gemini… It removes what only gets in the way (images,
  page marks), measures the size in **tokens** (the "ruler" AIs use) and, if it is too big, splits it into
  parts to paste one at a time.
- **Just a piece**: select part of the text before clicking **Copy** or **For AI** — only that part goes.

**Example:** a 200-page report does not fit in one chat. Click **For AI**, choose the part size, copy Part 1,
paste it into the AI, then Part 2…

Markinho does not use AI or spend anything here: it only prepares the text. You are the one who sends it,
when you paste.

## Exporting to Word, PDF and other formats

Click **Export…** to turn the text into **Word, PDF, HTML, ODT, PowerPoint, EPUB** and others.

- **ABNT template**: when exporting to Word you can use the Brazilian ABNT formatting (margins, font,
  spacing) — useful for academic work in Brazil.
- The reverse also works: open a `.md` file and export it to Word.

**Example:** you converted an old PDF, fixed the text and want an editable Word file. **Export… › Word**.

## Tables only, to Excel

In **Export…**, the formats **Excel — tables only** and **CSV — tables only** take just the tables of the
document, one per sheet, with numbers already as numbers (you can add them up).

**Example:** a bank statement in PDF becomes a spreadsheet for you to filter and add up your expenses.

## Anonymizing personal data

Before sending a document to someone (or to an AI), you can **hide the personal data**.

- Tick **Anonymize personal data** in the settings and click **Options…**, or use
  **Tools › Anonymize a Markdown file…** for a file you already saved.
- Markinho finds **US Social Security Numbers (SSN)** and **UK National Insurance numbers**, Spanish **DNI/NIE**,
  Argentine **CUIT/CUIL**, Mexican **CURP** and Brazilian **CPF, CNPJ, PIS** (checking that each number is
  valid, so ordinary numbers are not touched), plus **card numbers, e-mail, address, date of birth** and
  **names** after hints such as "Mr.", "Mrs.", "patient", "defendant", "name:".
- **Names without hints** ("Yesterday Maria Souza showed up…", "I talked to Rosa"): with the **Names** extra
  pack installed, an AI model that runs on your own computer also finds these names (it was trained on
  Portuguese). A full name is removed everywhere; a one-word name ("Rosa", "Vitória") is removed only where the
  model saw a person (the color and the city stay). About 2 seconds per page. It can also make mistakes: always review.
- **Your list**: write names it would not find by itself, one per line. To separate by type, create
  **labels**: a line `[COMPANY]` makes the names below it become `[COMPANY 1]`, `[COMPANY 2]`… (or use the
  **New label…** button).
- **Warning about what is left**: if something remains that could still help find the person (an address,
  an age), Markinho warns you. Removing only the name is not enough.
- **Standard list (.txt file)**: if you always work with the same client or with standard documents, keep
  the names that must always be removed in a .txt file (same format as the list, with labels) and choose it
  in **Choose standard list…**. It always applies, together with the box, which is left for whatever is
  different. Later, **Add to the standard list** adds what you wrote in the box to the standard list without
  duplicates (keeping a `.bak` copy of the previous version), and **Save to file…** saves only the new entries
  in a separate file. If the file goes missing, Markinho warns you and uses only the box.
- **Forget**: in **Help › Forget saved folders and lists…** you erase the last folders used and, if you want,
  the list of names and the choice of standard list (the .txt file is not deleted).
- **Mapping table** (optional): keeps, in a separate file, who `[PERSON 1]` is, so you can undo it later.
  Keep that file somewhere safe, away from the document.

**Example:** "Patient John Smith, SSN 123-45-6789, born on March 5, 1980, lives at 42 Oak Street" becomes
"Patient [PERSON 1], SSN [SSN 1], born on [BIRTH DATE 1], lives at [ADDRESS 1]".

It also works with Brazilian documents: "O réu João da Silva, CPF 123.456.789-09, mora na Rua das Flores, 123"
becomes "O réu [PERSON 1], CPF [CPF 1], mora na [ADDRESS 1]".

**Important:** automatic anonymization is never 100%. **Always review** the result before sharing.

## Paste and convert

Copy text from a web page, Word or an e-mail and click **Paste** (or **Ctrl+Shift+V**): it becomes Markdown
right away. If you copy an **image** (a screenshot), Markinho reads the text in it.

**Example:** you took a screenshot of a table on a website. Copy it and click **Paste**.

## Splitting and merging

- **Split by headings** (Tools): cuts a big document into several files, one per chapter.
- **Merge all into one .md** (Tools): the opposite, joins several into one.

**Example:** a 300-page handout becomes 12 files, one per chapter, to study in parts.

## Comparing two versions

**Tools › Compare two versions…** shows what changed between two documents: what was added, removed and
altered, word by word.

**Example:** the supplier sent the "revised contract". Compare it with the previous one and see what
they changed.

## Watched folder

**Tools › Watched folder…**: you choose a folder, and every file that lands in it is converted by itself
while Markinho is open (and what arrived while it was closed is converted when you open it).

**Example:** point it to the folder where your scanner saves documents. Each scanned page becomes text
automatically.

## Using with AI assistants

- **Export as AI skill** (Tools): turns a big document (a manual, a regulation) into a package that
  assistants like Claude can consult in parts.
- **AI assistants (MCP)** (Tools): lets programs such as Claude Desktop, Cursor, VS Code, Windsurf, Gemini CLI,
  Codex or LM Studio convert files through Markinho — only in the folders you authorize, and only saving if you
  allow it. Pick the assistant and click **Connect** (then close and reopen the assistant). In long documents, the
  assistant reads the outline first and only the parts it needs, which uses fewer tokens. Check **Always anonymize
  what the assistant reads** to hide CPF, names and e-mails before it sees the text. For terminal assistants without
  MCP, use **Instructions for other assistants (AGENTS.md)**.
- **Copy manual for the AI** (same window): copies a text that explains to the AI how Markinho works and how to
  connect to it. Paste it into the chat and ask “How do I connect Markinho here?”: it explains the exact steps for
  its version, and **you make the change** (the manual tells it not to edit files or run commands). Works with any
  assistant, even one not on the list or that changed version — and it is what to do if, after connecting, the
  assistant does not see Markinho.
- **AI manipulation alert (prompt injection):** if the document has text you cannot see (white, hidden, tiny
  or behind a picture), phrases giving orders to an AI (even disguised), links that could send your data out or invisible characters, a **red bar** appears and conversion of
  that file **stops until you decide**. Each alert has its own **Ignore this alert** button
  (if it is a false alarm, that passage stays); below, **Remove the passages and continue** (removes the ones you
  did not ignore) or **Ignore all alerts and continue**. **Review the alerts** brings them all back.
  To read an alert: **click the passage** and it is highlighted in yellow in the text; hover to see the whole
  passage (or click **see all**); click **Page N** (or **View in the original — page N**) to open the original
  at that page. Until then nothing from that file is saved, copied or given to an AI. In a batch, only
  the files with an alert stop; the others carry on, and at the end the window shows which are ready and which are
  waiting for you. Markinho remembers the decision for that file. To always remove without asking, check **Remove
  hidden text** in Settings. **Markinho does not guarantee it catches every attempt, and it may also raise false
  alarms** — check the passage (**View in the original** button) before deciding. The alert comes on; to turn it
  off, uncheck **AI manipulation alert** in Settings (or the `--sem-alerta-ia` option in the
  terminal). For AI assistants (MCP) it is always on.
- **Nothing goes into Markinho, it only gives out:** the AI uses Markinho but cannot change it. If the folders
  file is changed outside the program (for example, by an AI), Markinho ignores it and the window warns you: check
  the folders and click **Save**.

## Extra packs

Some features used by few people come separately, to keep the installer smaller (**Tools › Extra packs…**):

- **Layout AI**: turns on the Docling engine, which understands difficult pages (scientific papers, complicated
  tables, several columns). Conversion gets slower; not needed for Word, Excel and simple PDFs.
- **OCR extra languages**: reading scans in Spanish, French, German, Russian, Chinese and Arabic.
- **Formulas and code** (needs Layout AI): turning equations into editable text (LaTeX).
- **Names**: in anonymization, also find people's names without hints (see "Anonymizing personal data").
- **Handwriting**: reading old Portuguese handwriting (see "Scanned documents and photos (OCR)").

Download the `.zip` file once (in your browser) and click **Install from a file…**. After that it works
offline. The Windows installer also offers these packs during installation.

**Which one to install?** During installation (Windows) and when you first open the program, Markinho asks
**what kind of document you will convert the most** and recommends the right pack: scans in other languages →
OCR languages; scientific papers with formulas → Layout AI and Formulas. Contracts, case files and reports
need none. You can answer again in **Tools › Setup assistant**.

**Example:** you convert physics papers to study. Answer "Scientific papers": Markinho turns on Maximum quality
and points you to the Layout AI and Formulas packs, which turn equations into editable text.

## Appearance and accessibility

- **Window layout**: **Central** (the default: side menu, a strip with document, queue, speed, engine and MCP at
  the top, result card and batch footer) or **Classic** (the previous window, with toolbar and steps ① ② ③).
  Both have a **light, dark and high-contrast theme** (black, white and yellow) or the system's.
- To switch quickly: the **Appearance** button at the top of the window (or **View › Appearance**). For
  everything at once: **Appearance and accessibility…** — layout, theme, **font**, **letter size** (80% to 200%)
  and **space between letters**. Changes apply right away; **Cancel** goes back and **Back to default** undoes all.
- Shortcuts: **Ctrl+Alt+=** larger letters, **Ctrl+Alt+−** smaller letters (the whole window). The document text
  has its own size too: **A− / A+** next to the tabs (Ctrl + / Ctrl −).
- **Free fonts** included with the program: **Atkinson Hyperlegible** (easy-to-tell-apart letters, made by the
  Braille Institute for low vision), **OpenDyslexic** (for people with dyslexia) and **JetBrains Mono**
  (same-width letters). They apply only inside Markinho; nothing is installed on the computer.
- **Screen readers** (NVDA, Narrator, VoiceOver, Orca): every side-menu button has a name and a description, is
  reached with **Tab** and works with Enter/Space. The top strip and the result card also take Tab focus and read
  a summary (for example, “Document: contract.pdf; Queue: 2/3…”). In the batch footer, each file says its state
  in words (ready, queued, waiting for a decision…), not only by color.

## Privacy and confidentiality

- **It needs nothing outside your computer.** Markinho works without internet, has no ads and does not
  "count" what you do. Just be careful with folders synced to the cloud (OneDrive, Google Drive…): whatever you
  save there is copied by the cloud program, not by Markinho.
- It **does not check for updates by itself**: from time to time it reminds you to look at the project page.
- If something goes wrong, **Help › Create error report…** creates a file **without the content of your
  documents** for you to send, if you want.
- When you **paste** text into an online AI, then yes, the text goes to that service. For confidential
  documents, anonymize first.

## Features that go unnoticed

- **Password-protected PDF**: Markinho asks for the password in a window (and asks again if it is wrong). In the terminal: `--senha`.
- **Incomplete or damaged PDF**: it recovers the whole pages it can read and tells you how many.
- **Only some pages**: the **Pages (optional)** field (on the Simple mode start screen and in the left panel of Complete
  mode) accepts `1-3,5`. It applies to PDF, and the coverage check counts only those pages.
- **New document**: the **New document** button (or File › New blank document) opens an empty Markdown to write or
  paste into, then **Export…**.
- **More formats**: in the export window, Word, PDF, HTML, ODT, EPUB, PowerPoint and RTF come first; LaTeX, Typst,
  AsciiDoc and the other less common formats are after the **More formats** separator. Word keeps the images.
- **Notices that are not errors** (no ⚠ icon): Markinho tells you what it saw, for example *Tables on pages 3, 5*
  (the **Layout AI** reads hard tables better), *File encoding: UTF-16* (any text in UTF-16, Windows, Cyrillic,
  Japanese… always comes out as **UTF-8**), *Line ending: Windows (CRLF)* (the result uses LF), *Large text file* and
  *Large table* (CSV and Excel with 10 thousand rows or more).
- **Batch report** (Tools): one row per file, with words, tables, pages read by OCR, text pages, blank pages removed
  and unreadable passages.
- **Corrections**: the tab shows the name of each invisible character removed (for example, “zero-width space (U+200B)”).
- **Anonymization**: without the names pack, Markinho warns that people's names may remain; a CPF or CNPJ with a wrong
  check digit also counts as a risk.
- **Terminal**: `--cobertura-minima 98` (fails if coverage is below), `--substituir 'Draft=>Final'` (replaces in the
  finished Markdown, with a regular expression, can be repeated), `--retomar` (continues a stopped batch) and `--senha`.

## Common problems

- **"No text recognized"**: the file is a scan and OCR is off, or the image is too poor. Check in the
  settings that OCR is on and try **Maximum quality** mode.
- **Wrong or missing accents**: open the **Fixes** tab and check; for scans, image quality matters a lot.
- **The table came out messy**: try **Maximum quality** (with the Layout AI pack it gets more
  tables right) or export **tables only** to Excel.
- **It took long to open the first time**: that is normal right after installing (Windows antivirus checks
  the files). Click once and wait for the small "Opening Markinho…" window.
- **Equations**: those from Word, PowerPoint and LibreOffice come out in LaTeX (`$x^2$` inside the text,
  `$$…$$` when displayed). In digital PDFs (made on a computer, like LaTeX papers),
  Markinho recognizes formulas by their math fonts; large multi-line ones and those in scanned PDFs
  come out better with the **Layout AI** and **Formulas** packs.
- **Want a new version?** **Help › Check for updates…** opens the page with the versions.

## Feedback and suggestions

If something was confusing, a feature was missing or an error showed up, tell us.

- **Help › Feedback and suggestions…** opens a small window with two ways:
  - **GitHub** (needs a free account): opens a form with the version and system already filled in. The
    conversation is public and helps other people with the same question.
  - **E-mail**: write to **markinhoconverter@gmail.com**, no account needed. English is fine.
- **Technical report** (optional): tick **Include the technical report** to send the errors since the program
  was opened, with file names replaced (arquivo1.pdf…). If there was an error, it comes already ticked. When
  it is too big for the link, Markinho copies it and tells you: just paste with **Ctrl+V**.
- **Error with a specific file?** Attach a copy **without personal data** (on GitHub, drag it into the text
  box; in the e-mail, as an attachment).
- Only the program version and the system (and the report, if ticked) go along — **never your documents**. Do not attach confidential
  documents; to show an example, use a file without personal data.
- Ideas are very welcome, but Markinho does not accept code from other people (it has a single author).

**Example:** "I convert bank statements every month and wish Markinho added up the columns" → **Suggest an
improvement**.
