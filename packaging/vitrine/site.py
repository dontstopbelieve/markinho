# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 dontstopbelieve — Markinho
"""Gera o site do GitHub Pages (pasta docs/): página principal + páginas por assunto, em inglês, português e
espanhol. Cada página mira uma busca (“pdf to markdown”, “anonimizar documentos LGPD”…). Rodar de novo depois
de mudar os textos:  python packaging/vitrine/site.py"""
from __future__ import annotations

import html
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from markinho.support import PIX_KEY, PIX_PAYLOAD  # noqa: E402  (a mesma chave do programa e do README)

ROOT = Path(__file__).resolve().parents[2] / "docs"
SITE = "https://dontstopbelieve.github.io/markinho/"
REPO = "https://github.com/dontstopbelieve/markinho"
RELEASES = REPO + "/releases"
LANGS = ("en", "pt", "es")
PREFIX = {"en": "", "pt": "pt/", "es": "es/"}
HTML_LANG = {"en": "en", "pt": "pt-BR", "es": "es"}
LANG_NAME = {"en": "English", "pt": "Português", "es": "Español"}

# páginas por assunto: chave → nome do arquivo em cada idioma
SLUGS = {
    "pdf": {"en": "pdf-to-markdown", "pt": "pdf-para-markdown", "es": "pdf-a-markdown"},
    "ocr": {"en": "scanned-pdf-to-text", "pt": "pdf-escaneado-para-texto", "es": "pdf-escaneado-a-texto"},
    "anon": {"en": "anonymize-documents", "pt": "anonimizar-documentos-lgpd", "es": "anonimizar-documentos"},
    "ai": {"en": "documents-for-ai", "pt": "documentos-para-ia", "es": "documentos-para-ia"},
    "bench": {"en": "accuracy-benchmarks", "pt": "resultados-medidos", "es": "resultados-medidos"},
    "local": {"en": "chat-with-documents-locally", "pt": "conversar-com-documentos-localmente",
              "es": "conversar-con-documentos-localmente"},
    "compare": {"en": "markinho-vs-docling-markitdown-marker", "pt": "markinho-vs-docling-markitdown-marker",
                "es": "markinho-vs-docling-markitdown-marker"},
}

# página de privacidade e termos (texto do próprio programa: markinho/privacy.py)
PRIV = {"en": "privacy", "pt": "privacidade", "es": "privacidad"}
PRIV_LABEL = {"en": "Privacy and terms", "pt": "Privacidade e termos", "es": "Privacidad y términos"}
TERMS = {
    "en": "## Terms of use\n\nMarkinho is free software under the **GNU AGPL-3.0** license "
          f"([full text]({REPO}/blob/main/LICENSE)), provided **“as is”, without warranty of any kind**. It is a personal "
          "project: there is no obligation of updates, fixes or support. Always review the result of conversions and "
          "anonymization before using or sharing them. The Windows installer shows the full terms before installing.",
    "pt": "## Termos de uso\n\nO Markinho é software livre sob a licença **GNU AGPL-3.0** "
          f"([texto completo]({REPO}/blob/main/LICENSE)), fornecido **“como está”, sem garantia de qualquer tipo**. É um "
          "projeto pessoal: não há obrigação de atualizações, correções ou suporte. Revise sempre o resultado das "
          "conversões e da anonimização antes de usar ou compartilhar. O instalador do Windows mostra os termos completos "
          "antes de instalar.",
    "es": "## Términos de uso\n\nMarkinho es software libre bajo la licencia **GNU AGPL-3.0** "
          f"([texto completo]({REPO}/blob/main/LICENSE)), ofrecido **“tal cual”, sin garantía de ningún tipo**. Es un "
          "proyecto personal: no hay obligación de actualizaciones, correcciones ni soporte. Revise siempre el resultado de "
          "las conversiones y de la anonimización antes de usarlo o compartirlo. El instalador de Windows muestra los "
          "términos completos antes de instalar.",
}

UI = {
    "en": {
        "nav_features": "Features", "nav_privacy": "Privacy", "nav_faq": "FAQ", "nav_download": "Download",
        "download": "Download free", "github": "View on GitHub",
        "soon": "First release coming soon — click “Watch › Custom › Releases” on GitHub to be notified.",
        "platforms": "Windows · macOS · Linux · English · Português · Español",
        "more": "More about", "home": "Home", "footer": "Free and open source (AGPL-3.0). Made in Brazil. "
        "Markinho is independent and not affiliated with the projects it mentions.",
        "contact": "Feedback", "read_more": "Read more",
        "nav_donate": "Donate", "donate_h": "Support Markinho",
        "donate_p": "Markinho is free and will stay free: no paid version, no ads, no sign-up. If it was useful and you "
                    "want to say thanks, you can donate any amount through Pix (Brazilian instant payment; it needs a "
                    "Brazilian bank app). A donation is optional, unlocks nothing extra and creates no obligation of "
                    "support, fixes or new versions: the project stays “as is”.",
        "donate_key": "Pix key (random)", "donate_cc": "Pix copy and paste", "donate_copy": "Copy", "donate_done": "Copied ✓",
        "donate_note": "The bank app shows the maintainer's name as the recipient — that is how Pix works. Other ways to "
                       "help, with no money: report problems, suggest features and recommend Markinho.",
    },
    "pt": {
        "nav_features": "Recursos", "nav_privacy": "Privacidade", "nav_faq": "Dúvidas", "nav_download": "Baixar",
        "download": "Baixar grátis", "github": "Ver no GitHub",
        "soon": "Primeira versão em breve — clique em “Watch › Custom › Releases” no GitHub para ser avisado.",
        "platforms": "Windows · macOS · Linux · Português · English · Español",
        "more": "Mais sobre", "home": "Início", "footer": "Gratuito e de código aberto (AGPL-3.0). Feito no Brasil. "
        "O Markinho é independente e não é afiliado aos projetos citados.",
        "contact": "Críticas e sugestões", "read_more": "Saiba mais",
        "nav_donate": "Apoiar", "donate_h": "Apoie o Markinho",
        "donate_p": "O Markinho é gratuito e continuará gratuito: sem versão paga, sem anúncios, sem cadastro. Se ele foi "
                    "útil e você quiser agradecer, pode fazer uma doação de qualquer valor por Pix. A doação é opcional, "
                    "não libera nenhum recurso extra e não cria obrigação de suporte, correções ou novas versões: o "
                    "projeto continua “como está”.",
        "donate_key": "Chave Pix (aleatória)", "donate_cc": "Pix copia e cola", "donate_copy": "Copiar", "donate_done": "Copiado ✓",
        "donate_note": "No aplicativo do banco aparece o nome do mantenedor como recebedor — é o padrão do Pix. Outras "
                       "formas de ajudar, sem dinheiro: relatar problemas, sugerir funções e indicar o Markinho.",
    },
    "es": {
        "nav_features": "Funciones", "nav_privacy": "Privacidad", "nav_faq": "Preguntas", "nav_download": "Descargar",
        "download": "Descargar gratis", "github": "Ver en GitHub",
        "soon": "Primera versión muy pronto: pulse “Watch › Custom › Releases” en GitHub para recibir el aviso.",
        "platforms": "Windows · macOS · Linux · Español · English · Português",
        "more": "Más sobre", "home": "Inicio", "footer": "Gratuito y de código abierto (AGPL-3.0). Hecho en Brasil. "
        "Markinho es independiente y no está afiliado a los proyectos que menciona.",
        "contact": "Comentarios", "read_more": "Leer más",
        "nav_donate": "Apoyar", "donate_h": "Apoye a Markinho",
        "donate_p": "Markinho es gratuito y seguirá siéndolo: sin versión de pago, sin anuncios, sin registro. Si le fue "
                    "útil y quiere agradecer, puede donar cualquier monto por Pix (pago instantáneo de Brasil; requiere "
                    "una app de banco brasileño). La donación es opcional, no desbloquea nada extra y no crea obligación "
                    "de soporte, correcciones ni nuevas versiones: el proyecto sigue “tal como está”.",
        "donate_key": "Clave Pix (aleatoria)", "donate_cc": "Pix copiar y pegar", "donate_copy": "Copiar", "donate_done": "Copiado ✓",
        "donate_note": "En la app del banco aparece el nombre del mantenedor como destinatario — es lo normal en Pix. "
                       "Otras formas de ayudar, sin dinero: informar problemas, sugerir funciones y recomendar Markinho.",
    },
}

HOME = {
    "en": {
        "title": "Markinho — Free offline PDF to Markdown converter (Word, Excel, OCR)",
        "desc": "Convert PDF, Word, Excel, PowerPoint and scanned documents to clean Markdown on your own computer. "
                "No cloud, no GPU. OCR, tables to Excel, formulas to LaTeX, personal data anonymization (GDPR/LGPD).",
        "h1": "Convert PDF, Word and scanned documents to clean Markdown — offline",
        "lead": "Markinho turns contracts, reports, court filings and scanned pages into clean, editable text you can "
                "save, paste into ChatGPT or Claude, or export to Word, PDF and Excel. "
                "<b>No internet needed: everything is processed on your computer.</b>",
        "trust": [("Totally free", "No price, no trial, no ads, no “Pro” version, no account. Every feature, "
                   "one installer. Open source (AGPL-3.0)."),
                  ("Private: needs nothing outside", "Works with the internet off. No server, no cloud AI, no "
                   "telemetry, no sign-in. Tested offline on every change."),
                  ("Install only what you need", "One installer that runs on any laptop, no graphics card. The layout AI "
                   "and other extra packs are optional — even from a .zip, offline."),
                  ("As many computers as you want", "No license key, no seat limit, no activation. At home, at the "
                   "office or on every machine in the company.")],
        "more": [("You're in control", "Start simple — drag, drop, four big buttons — and go as deep as you want: "
                  "Fast, Balanced or Maximum quality, engine, OCR, images, file names. Every setting is optional."),
                 ("In your language", "Interface in English, Portuguese and Spanish, switchable in Settings. The optional "
                  "OCR languages pack reads Spanish, French, German, Russian, Chinese and Arabic too."),
                 ("Batches, all at once", "Drop dozens of files or a whole folder and convert everything in one go. "
                  "Batch report, resume where it stopped, and a watched folder that converts by itself.")],
        "pills": ["Totally free", "Works offline", "No sign-up"],
        "stats": [("90", "file types"), ("3", "interface languages"), ("1", "single installer"),
                  ("$0", "price, ads or sign-up")],
        "bento_h": "What Markinho does",
        "more_label": "More",
        "bento": [
            ("Convert", [("📄", "f", 0, "PDF, Word, Excel, PowerPoint, EPUB, HTML, photos…"),
                         ("🔍", "f", 1, "Scans and phone photos, in many languages."),
                         ("📊", "f", 2, "Multi-page tables become one; export to Excel."),
                         ("∑", "f", 3, "Equations become LaTeX, with no AI.")]),
            ("Hide personal data", [("🛡️", "u", 0, "CPF, CNPJ, e-mails and names — only when the check digit matches."),
                                    ("⚖️", "u", 5, "Removes the signature strip; exports to Word in ABNT.")]),
            ("Ready for AI", [("🤖", "f", 6, "Lean text, chunks for RAG, skills, a local MCP server."),
                              ("🔐", "u", 4, "The AI only sees the folders you allow."),
                              ("🚩", "f", 8, "Finds text that tries to give orders to the AI.")]),
            ("Check the result", [("👁️", "f", 5, "The original PDF scrolls along with the text."),
                                  ("📏", "u", 3, "How much of the original reached the text."),
                                  ("🎛️", "f", 7, "Drag and drop, or every option.")]),
        ],
        "unique_h": "Features that are hard to find elsewhere",
        "unique": [("Anonymization that checks the math", "CPF, CNPJ (also the new alphanumeric one), PIS and voter "
                    "IDs are hidden only when the check digit is valid — then a warning lists what still identifies "
                    "the person."),
                   ("Formulas without AI", "Equations in digital PDFs become LaTeX by reading the math fonts, on any "
                    "laptop."),
                   ("Page follows the text", "The original PDF scrolls along with the converted text, side by side."),
                   ("Text coverage score", "Shows how much of the original's text reached the result and what is missing. "
                    "The file comes out complete; if you choose to remove headers and stamps, they are counted apart. "
                    "An aid: always check your document."),
                   ("A guarded MCP server", "AI assistants convert files through Markinho, but only see the folders "
                    "you allow. Export any document as a skill for Claude Code."),
                   ("Court and government PDFs", "Removes, if you want, the PJe/SEI electronic-signature strip and "
                    "verification codes; exports to Word in the Brazilian ABNT standard.")],
        "features_h": "Everything you need to turn documents into text",
        "features": [
            ("90 file types", "PDF, Word, Excel, PowerPoint, legacy .doc/.xls/.ppt, LibreOffice, RTF, HTML, EPUB, "
             "photos and screenshots."),
            ("OCR for scans", "Reads scanned PDFs and phone photos: straightens pages, fixes rotation and detects the "
             "language. Small print gets a second reader."),
            ("Tables that survive", "Multi-page tables become one table; merged cells are kept. Export only the "
             "tables to Excel, with real numbers."),
            ("Formulas in LaTeX", "Equations from Word, PowerPoint and digital PDFs become $LaTeX$ — no AI needed."),
            ("Hide personal data", "Names, IDs, e-mails, phones and addresses become [NAME 1], [PHONE 1]… with a "
             "warning about what still identifies someone. An aid, never 100%: always review."),
            ("Check against the original", "See the original PDF side by side with the text; the pages follow as "
             "you scroll."),
            ("Ready for AI", "Token-friendly text, chunks for RAG, skills for Claude Code, a local MCP server and "
             "JSON output for agents."),
            ("Simple or Full", "Simple mode: drag, drop and four big buttons. Full mode: every engine and option. "
             "Right-click “Convert to Markdown here” on Windows."),
            ("Hidden orders for AI", "Looks for hidden text that tries to give orders to the AI (white or tiny "
             "letters, hidden slides…), shows the passage marked in the text and lets you decide. It does not "
             "catch everything and may raise false alarms."),
        ],
        "compare_h": "Where do your documents go?",
        "compare_cols": ["", "Needs internet?", "Needs a GPU?", "Easy window?", "Anonymizes?"],
        "compare_rows": [["Cloud services (Mistral OCR, GPT-4o, Gemini…)", "yes", "—", "—", "no"],
                         ["Local AI models (olmOCR, Qwen-VL…)", "only to download models", "yes", "no", "no"],
                         ["AI converters (Marker, MinerU)", "only to download models", "better with", "no", "no"],
                         ["Markinho", "no (tested)", "no", "yes", "yes (review it)"]],
        "who_h": "Built with confidential documents in mind",
        "who": ["Lawyers and courts", "Public servants", "Accountants and HR", "Health professionals",
                "Researchers and students", "Obsidian and note-taking", "Developers and AI agents"],
        "quality_h": "Measured, not promised",
        "quality": "On the public olmOCR-bench test, Markinho without AI (any computer) scored 54.2% "
                   "(99.5% in the “not losing text” category) and, with the Layout AI pack running on your "
                   "own computer, 58.7%. On opendataloader-bench, with the Layout AI it scored 0.9185 (our measurement with their "
                   "public scorer). Details in the README.",
        "faq": [
            ("Can I install it on several computers?", "Yes, on as many as you want, at home or at work. There is "
             "no license key, activation or seat limit."),
            ("Is Markinho really free?", "Yes. It is free and open source (AGPL-3.0), with no ads and no paid plan. "
             "Donations are optional."),
            ("Does it need the internet?", "No. Everything is processed on your computer and the conversion tests run on a "
             "machine with no network at all. Markinho does not send documents anywhere on its own: they only reach an "
             "AI service if you paste them there or connect an online assistant."),
            ("Which systems does it run on?", "Windows, macOS (Apple Silicon only, no Intel Macs for now) and Linux (.deb, AppImage). "
             "There is also a command line and a Python library."),
            ("Windows says “Windows protected your PC”. Is it safe?", "The installers are not digitally signed yet "
             "(signing costs money). Click “More info” › “Run anyway”. The source code is public."),
            ("What is Markdown?", "A simple text format with headings, lists and tables that opens anywhere and is the "
             "favorite format of AI assistants, Obsidian and documentation sites."),
            ("Do I need the Layout AI pack?", "Only for difficult PDFs such as scientific papers or table-heavy reports. "
             "Everyday documents and scans work without it."),
        ],
    },
    "pt": {
        "title": "Markinho — Conversor de PDF para Markdown grátis e sem internet (Word, Excel, OCR)",
        "desc": "Converta PDF, Word, Excel, PowerPoint e escaneados em texto limpo (Markdown) no seu computador. Sem "
                "nuvem e sem placa de vídeo. OCR, tabelas para Excel, fórmulas, anonimização de CPF e nomes (LGPD).",
        "h1": "Converta PDF, Word e escaneados em texto limpo — sem internet",
        "lead": "O Markinho transforma contratos, processos, relatórios e páginas escaneadas em texto editável que você "
                "salva, cola no ChatGPT ou no Claude, ou exporta para Word, PDF e Excel. "
                "<b>Não precisa de internet: tudo é processado no seu computador.</b>",
        "trust": [("Totalmente grátis", "Sem preço, sem período de teste, sem anúncios, sem versão “Pro”, sem "
                   "cadastro. Todos os recursos, num instalador só. Código aberto (AGPL-3.0)."),
                  ("Privacidade: não precisa acessar nada de fora", "Funciona com a internet desligada. Sem servidor, sem "
                   "IA na nuvem, sem coleta de dados, sem login. Testado sem internet a cada mudança."),
                  ("Instale só o que precisar", "Um instalador só, que roda em qualquer notebook, sem placa de vídeo. A "
                   "IA de layout e os outros pacotes extras são opcionais — até por .zip, sem internet."),
                  ("Em quantos computadores quiser", "Sem chave de licença, sem limite de máquinas, sem ativação. Em "
                   "casa, no escritório ou em todos os computadores da empresa.")],
        "more": [("Você no controle", "Comece no simples — arrastar, soltar, quatro botões grandes — e vá tão fundo "
                  "quanto quiser: Rápido, Equilibrado ou Máxima qualidade, motor, OCR, imagens, nomes dos arquivos. Toda "
                  "configuração é opcional."),
                 ("No seu idioma", "Interface em português, inglês e espanhol, com troca em Configurações. O pacote "
                  "opcional Idiomas do OCR lê também espanhol, francês, alemão, russo, chinês e árabe."),
                 ("Lotes, todos de uma vez", "Solte dezenas de arquivos ou uma pasta inteira e converta tudo de uma vez, "
                  "poupando tempo. Relatório do lote, continua de onde parou e pasta monitorada que converte sozinha.")],
        "pills": ["Totalmente grátis", "Funciona sem internet", "Sem cadastro"],
        "stats": [("90", "tipos de arquivo"), ("3", "idiomas na interface"), ("1", "instalador só"),
                  ("R$ 0", "preço, anúncios ou cadastro")],
        "bento_h": "O que o Markinho faz",
        "more_label": "Saiba mais",
        "bento": [
            ("Converter", [("📄", "f", 0, "PDF, Word, Excel, PowerPoint, EPUB, HTML, fotos…"),
                           ("🔍", "f", 1, "Escaneados e fotos de celular, em vários idiomas."),
                           ("📊", "f", 2, "Tabela de várias páginas vira uma só; exporte para o Excel."),
                           ("∑", "f", 3, "Equações viram LaTeX, sem IA.")]),
            ("Esconder dados pessoais", [("🛡️", "u", 0, "CPF, CNPJ, e-mails e nomes — só quando o dígito verificador bate."),
                                         ("⚖️", "u", 5, "Tira a faixa de assinatura; exporta para Word em ABNT.")]),
            ("Pronto para IA", [("🤖", "f", 6, "Texto enxuto, blocos para RAG, skills e servidor MCP local."),
                                ("🔐", "u", 4, "A IA só vê as pastas que você autorizar."),
                                ("🚩", "f", 8, "Acha texto que tenta dar ordens à IA.")]),
            ("Conferir o resultado", [("👁️", "f", 5, "O PDF original rola junto com o texto."),
                                      ("📏", "u", 3, "Quanto do original chegou ao texto."),
                                      ("🎛️", "f", 7, "Arrastar e soltar, ou todas as opções.")]),
        ],
        "unique_h": "Recursos difíceis de achar em outros conversores",
        "unique": [("Anonimização que confere a conta", "CPF, CNPJ (inclusive o novo, com letras), PIS e título de "
                    "eleitor só são escondidos quando o dígito verificador bate — e um aviso mostra o que ainda "
                    "identifica a pessoa."),
                   ("Fórmulas sem IA", "Equações de PDF digital viram LaTeX pela leitura das fontes de matemática, em "
                    "qualquer notebook."),
                   ("A página acompanha o texto", "O PDF original rola junto com o texto convertido, lado a lado."),
                   ("Nota de cobertura do texto", "Mostra quanto do texto do original chegou ao resultado e o que faltou. O "
                    "arquivo sai completo; se você escolher tirar cabeçalhos e carimbos, eles são contados à parte. "
                    "Uma ajuda: confira sempre o seu documento."),
                   ("Servidor MCP com tranca", "Assistentes de IA convertem arquivos pelo Markinho, mas só enxergam "
                    "as pastas que você autorizar. Exporte qualquer documento como skill para o Claude Code."),
                   ("PDFs do PJe e do SEI", "Tira, se você quiser, a faixa de assinatura eletrônica e os códigos "
                    "de verificação; exporta para Word no padrão ABNT.")],
        "features_h": "Tudo para transformar documentos em texto",
        "features": [
            ("90 tipos de arquivo", "PDF, Word, Excel, PowerPoint, .doc/.xls/.ppt antigos, LibreOffice, RTF, HTML, "
             "EPUB, fotos e prints."),
            ("OCR para escaneados", "Lê PDFs escaneados e fotos de celular: endireita a página, corrige a rotação e "
             "reconhece o idioma. Letra miúda ganha um segundo leitor."),
            ("Tabelas inteiras", "Tabela que continua na outra página vira uma só; células mescladas continuam "
             "mescladas. Exporte só as tabelas para o Excel, com números de verdade."),
            ("Fórmulas em LaTeX", "Equações do Word, do PowerPoint e de PDFs digitais viram $LaTeX$ — sem IA."),
            ("Esconda dados pessoais", "Nomes, CPF, CNPJ, e-mails, telefones e endereços viram [NOME 1], [CPF 1]… "
             "com aviso do que ainda identifica a pessoa. Uma ajuda, nunca 100%: revise sempre."),
            ("Confira com o original", "Veja o PDF original ao lado do texto; as páginas acompanham a leitura."),
            ("Pronto para IA", "Texto enxuto em tokens, pedaços para RAG, skills para o Claude Code, servidor MCP "
             "local e resposta em JSON para agentes."),
            ("Simples ou Completo", "Modo Simples: arrastar e quatro botões grandes. Completo: todos os motores e "
             "opções. Botão direito “Converter para Markdown aqui” no Windows."),
            ("Ordens escondidas para a IA", "Procura texto escondido que tenta dar ordens à IA (letra branca ou "
             "minúscula, slide oculto…), mostra o trecho marcado no texto e deixa você decidir. Não pega tudo e "
             "pode dar alarme falso."),
        ],
        "compare_h": "Para onde vão os seus documentos?",
        "compare_cols": ["", "Precisa de internet?", "Precisa de placa de vídeo?", "Janela fácil?", "Anonimiza?"],
        "compare_rows": [["Serviços na nuvem (Mistral OCR, GPT-4o, Gemini…)", "sim", "—", "—", "não"],
                         ["Modelos de IA locais (olmOCR, Qwen-VL…)", "só para baixar modelos", "sim", "não", "não"],
                         ["Conversores com IA (Marker, MinerU)", "só para baixar modelos", "melhor com", "não", "não"],
                         ["Markinho", "não (testado)", "não", "sim", "sim (revise)"]],
        "who_h": "Feito pensando em quem lida com documentos sigilosos",
        "who": ["Advocacia e tribunais (PJe, SEI, eproc)", "Servidores públicos", "Contabilidade e RH",
                "Profissionais de saúde", "Pesquisa e estudantes (ABNT)", "Obsidian e anotações",
                "Desenvolvedores e agentes de IA"],
        "quality_h": "Qualidade medida, não prometida",
        "quality": "No teste público olmOCR-bench, o Markinho sem IA (em qualquer computador) tira "
                   "54,2% (99,5% na categoria “não perder texto”) e, com o pacote IA de layout rodando no seu próprio "
                   "computador, 58,7%. No opendataloader-bench, com a IA de layout, tira 0,9185 (medição nossa com o avaliador "
                   "público deles). Detalhes no README.",
        "faq": [
            ("Posso instalar em vários computadores?", "Sim, em quantos quiser, em casa ou no trabalho. Não há chave "
             "de licença, ativação nem limite de máquinas."),
            ("O Markinho é gratuito mesmo?", "Sim. É gratuito e de código aberto (AGPL-3.0), sem propaganda e sem "
             "plano pago. Doação por Pix é opcional."),
            ("Precisa de internet?", "Não. Tudo é processado no seu computador, e os testes de conversão rodam numa máquina sem "
             "rede nenhuma. O Markinho não envia documentos para lugar nenhum por conta própria: eles só chegam a um "
             "serviço de IA se você colar lá ou ligar um assistente on-line."),
            ("Serve para processos do PJe e do SEI?", "Sim. Se você ligar a limpeza, ele tira a faixa “Assinado "
             "eletronicamente por…”, os códigos verificadores e os endereços de conferência, e esconde CPF, nomes e endereços se você pedir."),
            ("O Windows avisou “O Windows protegeu o computador”. É seguro?", "Os instaladores ainda não têm "
             "assinatura digital (que é paga). Clique em “Mais informações” › “Executar assim mesmo”. O código é "
             "público."),
            ("O que é Markdown?", "Um formato de texto simples, com títulos, listas e tabelas, que abre em qualquer "
             "lugar e é o preferido dos assistentes de IA, do Obsidian e de sites de documentação. Se preferir, "
             "exporte para Word."),
            ("Preciso do pacote IA de layout?", "Só para PDFs difíceis, como artigos científicos ou relatórios cheios de "
             "tabelas. Documentos do dia a dia e escaneados funcionam sem ele."),
        ],
    },
    "es": {
        "title": "Markinho — Convertidor gratuito de PDF a Markdown sin internet (Word, Excel, OCR)",
        "desc": "Convierta PDF, Word, Excel, PowerPoint y documentos escaneados en Markdown limpio en su propio equipo. "
                "Sin nube ni tarjeta gráfica. OCR, tablas a Excel, fórmulas y anonimización de datos personales (RGPD).",
        "h1": "Convierta PDF, Word y escaneados en texto limpio — sin internet",
        "lead": "Markinho convierte contratos, informes, expedientes y páginas escaneadas en texto editable que puede "
                "guardar, pegar en ChatGPT o Claude, o exportar a Word, PDF y Excel. "
                "<b>No necesita internet: todo se procesa en su equipo.</b>",
        "trust": [("Totalmente gratis", "Sin precio, sin período de prueba, sin anuncios, sin versión “Pro”, sin "
                   "registro. Todas las funciones, en un solo instalador. Código abierto (AGPL-3.0)."),
                  ("Privacidad: no necesita nada externo", "Funciona sin internet. Sin servidor, sin IA en la nube, "
                   "sin telemetría, sin inicio de sesión. Probado sin conexión en cada cambio."),
                  ("Instale solo lo que necesite", "Un solo instalador, que funciona en cualquier portátil, sin tarjeta "
                   "gráfica. La IA de diseño y los otros paquetes extra son opcionales — incluso desde un "
                   ".zip, sin conexión."),
                  ("En cuantos equipos quiera", "Sin clave de licencia, sin límite de equipos, sin activación. En "
                   "casa, en la oficina o en todos los equipos de la empresa.")],
        "more": [("Usted tiene el control", "Empiece simple — arrastrar, soltar, cuatro botones grandes — y llegue tan "
                  "lejos como quiera: Rápido, Equilibrado o Máxima calidad, motor, OCR, imágenes, nombres de archivo. "
                  "Toda configuración es opcional."),
                 ("En su idioma", "Interfaz en español, portugués e inglés, que se cambia en Configuración. El paquete "
                  "opcional de idiomas del OCR lee también francés, alemán, ruso, chino y árabe."),
                 ("Lotes, todos a la vez", "Suelte decenas de archivos o una carpeta entera y conviértalo todo de una vez, "
                  "ahorrando tiempo. Informe del lote, continúa donde se detuvo y carpeta vigilada que convierte sola.")],
        "pills": ["Totalmente gratis", "Funciona sin internet", "Sin registro"],
        "stats": [("90", "tipos de archivo"), ("3", "idiomas de la interfaz"), ("1", "instalador único"),
                  ("$0", "precio, anuncios o registro")],
        "bento_h": "Lo que hace Markinho",
        "more_label": "Más",
        "bento": [
            ("Convertir", [("📄", "f", 0, "PDF, Word, Excel, PowerPoint, EPUB, HTML, fotos…"),
                           ("🔍", "f", 1, "Escaneados y fotos del móvil, en varios idiomas."),
                           ("📊", "f", 2, "La tabla de varias páginas pasa a ser una; exporte a Excel."),
                           ("∑", "f", 3, "Las ecuaciones pasan a LaTeX, sin IA.")]),
            ("Ocultar datos personales", [("🛡️", "u", 0, "CPF, CNPJ, correos y nombres — solo cuando el dígito verificador coincide."),
                                          ("⚖️", "u", 5, "Quita la franja de firma; exporta a Word en ABNT.")]),
            ("Listo para IA", [("🤖", "f", 6, "Texto ligero, bloques para RAG, skills y servidor MCP local."),
                               ("🔐", "u", 4, "La IA solo ve las carpetas que usted autorice."),
                               ("🚩", "f", 8, "Encuentra texto que intenta dar órdenes a la IA.")]),
            ("Revisar el resultado", [("👁️", "f", 5, "El PDF original se desplaza junto con el texto."),
                                      ("📏", "u", 3, "Cuánto del original llegó al texto."),
                                      ("🎛️", "f", 7, "Arrastrar y soltar, o todas las opciones.")]),
        ],
        "unique_h": "Funciones difíciles de encontrar en otros conversores",
        "unique": [("Anonimización que verifica", "CPF, CNPJ (también el nuevo alfanumérico), PIS y título "
                    "electoral de Brasil solo se ocultan si el dígito verificador es válido — y un aviso muestra lo "
                    "que aún identifica a la persona."),
                   ("Fórmulas sin IA", "Las ecuaciones de PDF digitales pasan a LaTeX leyendo las fuentes "
                    "matemáticas, en cualquier portátil."),
                   ("La página sigue al texto", "El PDF original se desplaza junto con el texto convertido, lado a "
                    "lado."),
                   ("Nota de cobertura del texto", "Muestra cuánto del texto del original llegó al resultado y qué faltó. El "
                    "archivo sale completo; si elige quitar encabezados y sellos, se cuentan aparte. "
                    "Una ayuda: revise siempre su documento."),
                   ("Servidor MCP con candado", "Los asistentes de IA convierten archivos con Markinho, pero solo ven "
                    "las carpetas que usted autorice. Exporte cualquier documento como skill para Claude Code."),
                   ("PDF judiciales de Brasil", "Quita, si usted quiere, la franja de firma electrónica y los "
                    "códigos de verificación del PJe/SEI; exporta a Word con la norma ABNT.")],
        "features_h": "Todo para convertir documentos en texto",
        "features": [
            ("90 tipos de archivo", "PDF, Word, Excel, PowerPoint, .doc/.xls/.ppt antiguos, LibreOffice, RTF, HTML, "
             "EPUB, fotos y capturas."),
            ("OCR para escaneados", "Lee PDF escaneados y fotos del móvil: endereza la página, corrige la rotación y "
             "detecta el idioma."),
            ("Tablas completas", "Una tabla que sigue en la página siguiente se convierte en una sola; las celdas "
             "combinadas se mantienen. Exporte solo las tablas a Excel."),
            ("Fórmulas en LaTeX", "Las ecuaciones de Word, PowerPoint y PDF digitales se convierten en $LaTeX$ — sin "
             "IA."),
            ("Oculte datos personales", "Nombres, documentos de identidad, correos, teléfonos y direcciones se "
             "convierten en [NOMBRE 1], [TELÉFONO 1]… con aviso de lo que aún identifica. Una ayuda, nunca 100 %: "
             "revise siempre."),
            ("Compare con el original", "Vea el PDF original junto al texto; las páginas siguen la lectura."),
            ("Listo para IA", "Texto ligero en tokens, fragmentos para RAG, skills para Claude Code, servidor MCP "
             "local y salida JSON para agentes."),
            ("Simple o Completo", "Modo Simple: arrastrar y cuatro botones grandes. Completo: todos los motores y "
             "opciones. Clic derecho “Convertir a Markdown aquí” en Windows."),
            ("Órdenes ocultas para la IA", "Busca texto oculto que intenta dar órdenes a la IA (letra blanca o "
             "diminuta, diapositiva oculta…), muestra el fragmento marcado en el texto y le deja decidir. No lo "
             "detecta todo y puede dar falsas alarmas."),
        ],
        "compare_h": "¿Adónde van sus documentos?",
        "compare_cols": ["", "¿Necesita internet?", "¿Necesita GPU?", "¿Ventana fácil?", "¿Anonimiza?"],
        "compare_rows": [["Servicios en la nube (Mistral OCR, GPT-4o, Gemini…)", "sí", "—", "—", "no"],
                         ["Modelos de IA locales (olmOCR, Qwen-VL…)", "solo para descargar modelos", "sí", "no", "no"],
                         ["Convertidores con IA (Marker, MinerU)", "solo para descargar modelos", "mejor con", "no", "no"],
                         ["Markinho", "no (probado)", "no", "sí", "sí (revise)"]],
        "who_h": "Pensado para quien maneja documentos confidenciales",
        "who": ["Abogacía y tribunales", "Administración pública", "Contabilidad y RR. HH.", "Profesionales de la salud",
                "Investigación y estudiantes", "Obsidian y notas", "Desarrolladores y agentes de IA"],
        "quality_h": "Calidad medida, no prometida",
        "quality": "En la prueba pública olmOCR-bench, Markinho sin IA (en cualquier equipo) obtiene "
                   "el 54,2% (99,5% en la categoría “no perder texto”) y, con el paquete IA de diseño funcionando en "
                   "su propio equipo, el 58,7%. En opendataloader-bench, con la IA de diseño, obtiene 0,9185 (medición nuestra con "
                   "el evaluador público de ellos). Detalles en el README.",
        "faq": [
            ("¿Puedo instalarlo en varios equipos?", "Sí, en cuantos quiera, en casa o en el trabajo. No hay clave "
             "de licencia, activación ni límite de equipos."),
            ("¿Markinho es realmente gratis?", "Sí. Es gratuito y de código abierto (AGPL-3.0), sin publicidad ni "
             "planes de pago."),
            ("¿Necesita internet?", "No. Todo funciona en su equipo y las pruebas de conversión se ejecutan en una "
             "máquina sin red. Markinho no envía documentos a ningún lugar por su cuenta: solo llegan a un servicio "
             "de IA si usted los pega allí o conecta un asistente en línea."),
            ("¿En qué sistemas funciona?", "Windows, macOS (solo Apple Silicon; por ahora no hay versión para Mac Intel) y Linux (.deb, AppImage). También "
             "tiene línea de comandos y biblioteca de Python."),
            ("Windows dice “Windows protegió su PC”. ¿Es seguro?", "Los instaladores aún no tienen firma digital (que "
             "es de pago). Pulse “Más información” › “Ejecutar de todas formas”. El código es público."),
            ("¿Qué es Markdown?", "Un formato de texto sencillo, con títulos, listas y tablas, que se abre en "
             "cualquier lugar y es el preferido de los asistentes de IA, Obsidian y la documentación."),
            ("¿Necesito el paquete IA de diseño?", "Solo para PDF difíciles, como artículos científicos o informes "
             "llenos de tablas. Los documentos del día a día y los escaneados funcionan sin él."),
        ],
    },
}

TOPICS = {
    "pdf": {
        "img": "resultado",
        "en": {"title": "Convert PDF to Markdown offline — free desktop app | Markinho",
               "desc": "Free PDF to Markdown converter that runs on your computer: headings, tables, columns, images "
                       "and formulas, with no internet needed. Also Word, Excel and PowerPoint to Markdown.",
               "h1": "Convert PDF to Markdown — on your own computer",
               "lead": "Online converters upload your PDF to someone else's server. Markinho converts it locally, "
                       "keeps headings, lists, tables and images, and gives you clean Markdown in seconds.",
               "steps": ["Drag the PDF (or Word, Excel, PowerPoint) onto the window.",
                         "Conversion starts by itself — see the formatted text next to the original.",
                         "Save the .md, copy it, or export to Word, PDF, HTML or Excel."],
               "points": ["Headings, bold, lists and links preserved", "Two-column papers read in the right order",
                          "Tables rebuilt — even when they continue on the next page",
                          "Images extracted to a folder or embedded", "Formulas from LaTeX PDFs become $LaTeX$",
                          "Removes repeated headers, footers and page numbers",
                          "Batch conversion with names you choose, and a right-click menu on Windows"]},
        "pt": {"title": "Converter PDF para Markdown sem internet — programa grátis | Markinho",
               "desc": "Conversor gratuito de PDF para Markdown que roda no seu computador: títulos, tabelas, colunas, "
                       "imagens e fórmulas, sem precisar de internet. Também Word, Excel e PowerPoint para Markdown.",
               "h1": "Converter PDF para Markdown — no seu próprio computador",
               "lead": "Conversores on-line mandam o seu PDF para o servidor de outra empresa. O Markinho converte no "
                       "seu computador, mantém títulos, listas, tabelas e imagens e entrega o Markdown em segundos.",
               "steps": ["Arraste o PDF (ou Word, Excel, PowerPoint) para a janela.",
                         "A conversão começa sozinha — veja o texto formatado ao lado do original.",
                         "Salve o .md, copie, ou exporte para Word, PDF, HTML ou Excel."],
               "points": ["Títulos, negrito, listas e links preservados", "Artigos em duas colunas lidos na ordem certa",
                          "Tabelas reconstruídas — inclusive as que continuam na outra página",
                          "Imagens extraídas para uma pasta ou embutidas", "Fórmulas de PDFs do LaTeX viram $LaTeX$",
                          "Remove cabeçalhos, rodapés e números de página repetidos",
                          "Conversão em lote, com nomes do seu jeito, e botão direito no Windows"]},
        "es": {"title": "Convertir PDF a Markdown sin internet — programa gratuito | Markinho",
               "desc": "Convertidor gratuito de PDF a Markdown que funciona en su equipo: títulos, tablas, columnas, "
                       "imágenes y fórmulas, sin necesidad de internet. También Word, Excel y PowerPoint a Markdown.",
               "h1": "Convertir PDF a Markdown — en su propio equipo",
               "lead": "Los convertidores en línea suben su PDF al servidor de otra empresa. Markinho lo convierte en "
                       "su equipo, mantiene títulos, listas, tablas e imágenes y entrega Markdown en segundos.",
               "steps": ["Arrastre el PDF (o Word, Excel, PowerPoint) a la ventana.",
                         "La conversión empieza sola: vea el texto con formato junto al original.",
                         "Guarde el .md, cópielo o expórtelo a Word, PDF, HTML o Excel."],
               "points": ["Títulos, negritas, listas y enlaces conservados",
                          "Artículos a dos columnas leídos en el orden correcto",
                          "Tablas reconstruidas, incluso las que siguen en la página siguiente",
                          "Imágenes extraídas a una carpeta o incrustadas", "Fórmulas de PDF de LaTeX en $LaTeX$",
                          "Quita encabezados, pies y números de página repetidos",
                          "Conversión por lotes y menú de clic derecho en Windows"]},
    },
    "ocr": {
        "img": "lado_a_lado",
        "en": {"title": "Scanned PDF to text with free offline OCR | Markinho",
               "desc": "Turn scanned PDFs, phone photos and screenshots into editable text with free OCR that runs on "
                       "your computer. Straightens pages, detects the language and flags pages to review.",
               "h1": "Scanned PDF to editable text — free OCR, offline",
               "lead": "Markinho reads scanned documents and photos with OCR on your own computer. No account, no "
                       "page limits, no internet needed.",
               "steps": ["Drop the scanned PDF, photo or screenshot.",
                         "Markinho cleans the image, straightens and rotates pages and reads the text.",
                         "Review the pages it flags, side by side with the original, and save."],
               "points": ["Tesseract plus a second reader (PP-OCR) for small print",
                          "Skewed, sideways and upside-down pages fixed automatically",
                          "Language detected page by page (extra pack: Spanish, French, German, Russian, Chinese, "
                          "Arabic)", "Several pages read at once, one per processor core",
                          "Read a screenshot as a table or as code", "Yellow bar with low-confidence pages to review",
                          "Searchable text for archives, AI and Obsidian"]},
        "pt": {"title": "PDF escaneado para texto com OCR grátis e sem internet | Markinho",
               "desc": "Transforme PDFs escaneados, fotos de celular e prints em texto editável com OCR gratuito que "
                       "roda no seu computador. Endireita páginas, reconhece o idioma e aponta páginas a revisar.",
               "h1": "PDF escaneado para texto editável — OCR grátis, sem internet",
               "lead": "O Markinho lê documentos escaneados e fotos com OCR no seu próprio computador. Sem conta, sem "
                       "limite de páginas e sem precisar de internet. Ótimo para processos, certidões e contratos "
                       "antigos.",
               "steps": ["Solte o PDF escaneado, a foto ou o print.",
                         "O Markinho trata a imagem, endireita e gira as páginas e lê o texto, com acentos.",
                         "Confira as páginas que ele apontar, ao lado do original, e salve."],
               "points": ["Tesseract mais um segundo leitor (PP-OCR) para letra miúda",
                          "Páginas tortas, de lado ou de cabeça para baixo corrigidas sozinhas",
                          "Idioma reconhecido página a página (pacote extra: espanhol, francês, alemão, russo, chinês, "
                          "árabe)", "Várias páginas lidas ao mesmo tempo, uma por núcleo do processador",
                          "Leia um print como tabela ou como código",
                          "Faixa amarela com as páginas de baixa confiança para revisar",
                          "Texto pesquisável para arquivo, IA e Obsidian"]},
        "es": {"title": "PDF escaneado a texto con OCR gratis y sin internet | Markinho",
               "desc": "Convierta PDF escaneados, fotos del móvil y capturas en texto editable con OCR gratuito que "
                       "funciona en su equipo. Endereza páginas, detecta el idioma y señala páginas a revisar.",
               "h1": "PDF escaneado a texto editable — OCR gratis, sin internet",
               "lead": "Markinho lee documentos escaneados y fotos con OCR en su propio equipo. Sin cuenta, sin límite "
                       "de páginas y sin internet.",
               "steps": ["Suelte el PDF escaneado, la foto o la captura.",
                         "Markinho limpia la imagen, endereza y gira las páginas y lee el texto.",
                         "Revise las páginas que señale, junto al original, y guarde."],
               "points": ["Tesseract más un segundo lector (PP-OCR) para letra pequeña",
                          "Páginas torcidas, de lado o al revés corregidas automáticamente",
                          "Idioma detectado página a página (paquete extra con español, francés, alemán, ruso, chino y "
                          "árabe)", "Varias páginas a la vez, una por núcleo del procesador",
                          "Lea una captura como tabla o como código",
                          "Barra amarilla con las páginas de baja confianza"]},
    },
    "anon": {
        "img": "anonimizado",
        "en": {"title": "Anonymize documents offline (GDPR) — hide names, IDs, e-mails | Markinho",
               "desc": "Free tool to anonymize or pseudonymize documents on your own computer: names, ID numbers, "
                       "e-mails, phones and addresses replaced, with a report of what still identifies someone.",
               "h1": "Anonymize documents before sharing them — offline",
               "lead": "Sending a contract or a medical record to an AI or to a colleague? Markinho replaces personal "
                       "data with markers like [NAME 1] and [PHONE 1] on your own computer, using rules — no AI, no "
                       "cloud.",
               "steps": ["Tick “Hide personal data” (or add your own list of names and companies).",
                         "Convert the document: the data is replaced in the whole text.",
                         "Read the warning about what may still identify the person, review and save."],
               "points": ["ID numbers with verified check digits: Brazilian CPF/CNPJ, US SSN, UK National Insurance, "
                          "Spanish DNI/NIE, Argentine CUIT, Mexican CURP, credit cards",
                          "E-mails, phones, addresses, dates of birth (keep only the year), IP addresses",
                          "Names after cues (Mr., Dr., patient, defendant…) and electronic signatures",
                          "Your own list with custom labels: [COMPANY 1], [PLACE 1]…",
                          "Removes author and GPS/camera data from images",
                          "Optional correspondence table to reverse it later, kept apart from the document"],
               "note": "Automatic anonymization is never 100%: always review the result."},
        "pt": {"title": "Anonimizar documentos (LGPD) sem internet — esconder CPF e nomes | Markinho",
               "desc": "Ferramenta gratuita para anonimizar ou pseudonimizar documentos no seu computador: CPF, CNPJ, "
                       "nomes, e-mails, telefones e endereços trocados, com aviso do que ainda identifica a pessoa.",
               "h1": "Anonimize documentos antes de compartilhar — sem internet",
               "lead": "Vai mandar um contrato, um processo ou um prontuário para uma IA ou para um colega? O Markinho "
                       "troca os dados pessoais por marcadores como [NOME 1] e [CPF 1] no seu próprio computador, só "
                       "com regras — sem IA e sem nuvem.",
               "steps": ["Marque “Esconder dados pessoais” (ou acrescente a sua lista de nomes e empresas).",
                         "Converta o documento: os dados são trocados no texto todo.",
                         "Leia o aviso do que ainda pode identificar a pessoa, revise e salve."],
               "points": ["CPF, CNPJ (inclusive o novo, com letras), PIS/NIS, título de eleitor e cartão com dígito "
                          "verificador conferido — números comuns não são apagados",
                          "E-mail, telefone, CEP, endereço, data de nascimento (opção de manter só o ano), processo "
                          "(CNJ), OAB, RG/CNH, placa",
                          "Nomes depois de pistas (Sr., Dra., réu, autor, paciente…) e assinaturas eletrônicas do "
                          "PJe/SEI", "A sua lista, com rótulos seus: [EMPRESA 1], [LOCAL 1]…",
                          "Tira autor dos metadados e GPS/câmera das imagens",
                          "Tabela de correspondência opcional (pseudonimização da LGPD, art. 13 § 4º), guardada à "
                          "parte"],
               "note": "A anonimização automática nunca é 100%: revise sempre o resultado."},
        "es": {"title": "Anonimizar documentos sin internet (RGPD) — ocultar nombres y DNI | Markinho",
               "desc": "Herramienta gratuita para anonimizar o seudonimizar documentos en su equipo: nombres, DNI/NIE, "
                       "CUIT, CURP, correos, teléfonos y direcciones reemplazados, con aviso de lo que aún identifica.",
               "h1": "Anonimice documentos antes de compartirlos — sin internet",
               "lead": "¿Va a enviar un contrato o un historial clínico a una IA o a un colega? Markinho reemplaza los "
                       "datos personales por marcadores como [NOMBRE 1] y [TELÉFONO 1] en su propio equipo, solo con "
                       "reglas: sin IA y sin nube.",
               "steps": ["Marque “Ocultar datos personales” (o añada su lista de nombres y empresas).",
                         "Convierta el documento: los datos se reemplazan en todo el texto.",
                         "Lea el aviso de lo que aún puede identificar a la persona, revise y guarde."],
               "points": ["Documentos con dígito de control verificado: DNI/NIE (España), CUIT/CUIL (Argentina), CURP "
                          "(México), CPF/CNPJ (Brasil), tarjetas de crédito",
                          "Correos, teléfonos, direcciones, fechas de nacimiento (opción de mantener solo el año), IP",
                          "Nombres tras pistas (Sr., Dra., paciente…) y firmas electrónicas",
                          "Su propia lista con etiquetas propias: [EMPRESA 1], [LUGAR 1]…",
                          "Quita el autor de los metadatos y el GPS de las imágenes",
                          "Tabla de correspondencia opcional para revertir, guardada aparte"],
               "note": "La anonimización automática nunca es 100%: revise siempre el resultado."},
    },
    "ai": {
        "img": "resultado",
        "en": {"title": "Prepare documents for ChatGPT, Claude and RAG — offline converter | Markinho",
               "desc": "Turn PDFs and Office files into lean Markdown for ChatGPT, Claude and Gemini, chunks for RAG "
                       "(JSONL), skills for Claude Code and a local MCP server — all processed offline.",
               "h1": "Documents ready for ChatGPT, Claude and RAG",
               "lead": "AI assistants understand Markdown best. Markinho converts your files locally, counts tokens, "
                       "splits long documents into parts that fit, and can hide personal data before anything goes to "
                       "an online assistant.",
               "steps": ["Convert the document (PDF, Word, Excel, scans…).",
                         "Click “Copy for AI”: lean text, token count and parts that fit the chat.",
                         "Or export chunks for RAG, a skill for Claude Code, or let an assistant use Markinho via MCP."],
               "points": ["“Text for AI” profile: no images or comments, fewer tokens",
                          "Chunks for RAG (JSON/JSONL) by heading, page or size — tables never cut in half",
                          "Export as an AI skill: index + one file per chapter (Claude Code, Claude.ai, Codex…)",
                          "Local MCP server for Claude Desktop, Cursor, VS Code, Gemini CLI, Codex and more, limited to authorized folders",
                          "Command line with --json output for AI agents",
                          "Deterministic: nothing is summarized or rewritten"]},
        "pt": {"title": "Documentos prontos para ChatGPT, Claude e RAG — conversor sem internet | Markinho",
               "desc": "Transforme PDFs e arquivos do Office em Markdown enxuto para ChatGPT, Claude e Gemini, pedaços "
                       "para RAG (JSONL), skills para o Claude Code e servidor MCP local — tudo processado sem internet.",
               "h1": "Documentos prontos para ChatGPT, Claude e RAG",
               "lead": "Assistentes de IA entendem melhor o Markdown. O Markinho converte seus arquivos no computador, "
                       "conta os tokens, divide documentos longos em partes que cabem e pode esconder dados pessoais "
                       "antes de qualquer coisa ir para um assistente on-line.",
               "steps": ["Converta o documento (PDF, Word, Excel, escaneado…).",
                         "Clique em “Copiar para IA”: texto enxuto, contagem de tokens e partes que cabem no chat.",
                         "Ou exporte pedaços para RAG, uma skill para o Claude Code, ou deixe um assistente usar o "
                         "Markinho pelo MCP."],
               "points": ["Perfil “Texto para IA”: sem imagens nem comentários, menos tokens",
                          "Pedaços para RAG (JSON/JSONL) por título, página ou tamanho — tabelas nunca cortadas ao "
                          "meio", "Exportar como skill: índice + um arquivo por capítulo (Claude Code, Claude.ai, "
                          "Codex…)", "Servidor MCP local para Claude Desktop, Cursor, VS Code, Gemini CLI, Codex e outros, só nas pastas "
                          "autorizadas", "Terminal com resposta --json para agentes de IA",
                          "Determinístico: nada é resumido nem reescrito"]},
        "es": {"title": "Documentos listos para ChatGPT, Claude y RAG — convertidor sin internet | Markinho",
               "desc": "Convierta PDF y archivos de Office en Markdown ligero para ChatGPT, Claude y Gemini, fragmentos "
                       "para RAG (JSONL), skills para Claude Code y un servidor MCP local, todo procesado sin internet.",
               "h1": "Documentos listos para ChatGPT, Claude y RAG",
               "lead": "Los asistentes de IA entienden mejor Markdown. Markinho convierte sus archivos en su equipo, "
                       "cuenta los tokens, divide documentos largos en partes que caben y puede ocultar datos "
                       "personales antes de enviar nada a un asistente en línea.",
               "steps": ["Convierta el documento (PDF, Word, Excel, escaneado…).",
                         "Pulse “Copiar para IA”: texto ligero, recuento de tokens y partes que caben en el chat.",
                         "O exporte fragmentos para RAG, una skill para Claude Code, o deje que un asistente use "
                         "Markinho por MCP."],
               "points": ["Perfil “Texto para IA”: sin imágenes ni comentarios, menos tokens",
                          "Fragmentos para RAG (JSON/JSONL) por título, página o tamaño; las tablas nunca se cortan",
                          "Exportar como skill: índice + un archivo por capítulo",
                          "Servidor MCP local para Claude Desktop, Cursor, VS Code, Gemini CLI, Codex y otros, limitado a carpetas autorizadas",
                          "Línea de comandos con salida --json para agentes", "Determinista: nada se resume ni reescribe"]},
    },
}

TOPICS["compare"] = {
    "img": "resultado",
    "en": {"title": "Markinho vs Docling, MarkItDown and Marker — which Markdown converter? | Markinho",
           "desc": "Markinho is a free, offline desktop Markdown converter (PDF, Word, Excel, scans, anonymization). "
                   "An honest comparison with Docling, MarkItDown and Marker: what each does best, license, GPU.",
           "h1": "Markinho vs Docling, MarkItDown and Marker",
           "lead": "Markinho (the Markdown converter — not a person's nickname) is a free desktop app that turns PDF, Word, "
                   "Excel, PowerPoint and scanned pages into Markdown on your own computer. Docling, MarkItDown and Marker "
                   "are excellent open-source tools too. This page says what each one is best at, so you can choose.",
           "steps": ["Pick Docling if you build pipelines in Python and need strong layout and table models for PDFs.",
                     "Pick MarkItDown if you need a light, fast Python converter for many file types, mostly Office files.",
                     "Pick Marker if you need high-fidelity PDF layout and equations and have a GPU (check the model license for commercial use).",
                     "Pick Markinho if you want a window, no code: Office files, PDFs, scans, anonymization and export in one app."],
           "points": ["Markinho runs offline on Windows, macOS and Linux, with no GPU and no account",
                      "It also has a command line and a local MCP server for AI assistants",
                      "For hard PDFs it can use Docling's layout AI as an optional extra pack",
                      "It anonymizes personal data (GDPR/LGPD) and exports to Word, PDF, HTML and Excel",
                      "Honest limits: Markinho is newer and less tested by the community than the other three"],
           "table": {"cols": ["Tool", "Made by", "Best at", "How you use it", "License", "GPU"],
                     "rows": [["Markinho", "Independent (Brazil)", "Office files, PDFs, scans and anonymization in one app",
                               "Desktop window, command line, MCP server", "AGPL-3.0", "Not needed"],
                              ["Docling", "IBM Research", "Complex PDFs, tables, RAG pipelines",
                               "Python library and command line", "MIT", "Faster with one"],
                              ["MarkItDown", "Microsoft", "Fast conversion of many formats, mainly Office",
                               "Python library and command line", "MIT", "Not needed"],
                              ["Marker", "Datalab", "High-fidelity PDF layout and equations",
                               "Python library, command line and a web viewer",
                               "Apache-2.0 code; models free for research, personal use and small startups, paid license above a revenue limit",
                               "Recommended"]]},
           "note": "Checked on 22 December 2026; the other projects change, so confirm on their own pages. Markinho is "
                   "independent and not affiliated with them."},
    "pt": {"title": "Markinho × Docling, MarkItDown e Marker — qual conversor de Markdown? | Markinho",
           "desc": "O Markinho é um conversor de Markdown gratuito e offline para o computador (PDF, Word, Excel, "
                   "escaneados, anonimização). Comparação honesta com Docling, MarkItDown e Marker.",
           "h1": "Markinho × Docling, MarkItDown e Marker",
           "lead": "O Markinho (o conversor de Markdown — não é apelido de pessoa) é um programa gratuito que transforma "
                   "PDF, Word, Excel, PowerPoint e páginas escaneadas em Markdown no seu computador. Docling, MarkItDown "
                   "e Marker também são ótimos projetos de código aberto. Esta página diz no que cada um é melhor, "
                   "para você escolher.",
           "steps": ["Escolha o Docling se você monta pipelines em Python e quer bons modelos de layout e tabelas para PDF.",
                     "Escolha o MarkItDown se precisa de um conversor Python leve e rápido para muitos tipos de arquivo, "
                     "principalmente Office.",
                     "Escolha o Marker se precisa de PDF com layout e equações em alta fidelidade e tem GPU (veja a licença dos "
                     "modelos para uso comercial).",
                     "Escolha o Markinho se quer uma janela, sem programar: Office, PDF, escaneados, anonimização e "
                     "exportação num só programa."],
           "points": ["O Markinho funciona sem internet no Windows, macOS e Linux, sem GPU e sem conta",
                      "Também tem linha de comando e servidor MCP local para assistentes de IA",
                      "Para PDFs difíceis, pode usar a IA de layout do Docling como pacote extra opcional",
                      "Anonimiza dados pessoais (LGPD/GDPR) e exporta para Word, PDF, HTML e Excel",
                      "Limite honesto: o Markinho é mais novo e menos testado pela comunidade que os outros três"],
           "table": {"cols": ["Ferramenta", "Feita por", "Melhor em", "Como se usa", "Licença", "GPU"],
                     "rows": [["Markinho", "Independente (Brasil)", "Office, PDF, escaneados e anonimização num só programa",
                               "Janela, linha de comando, servidor MCP", "AGPL-3.0", "Não precisa"],
                              ["Docling", "IBM Research", "PDFs complexos, tabelas, pipelines de RAG",
                               "Biblioteca Python e linha de comando", "MIT", "Mais rápido com uma"],
                              ["MarkItDown", "Microsoft", "Conversão rápida de muitos formatos, principalmente Office",
                               "Biblioteca Python e linha de comando", "MIT", "Não precisa"],
                              ["Marker", "Datalab", "Layout de PDF e equações em alta fidelidade",
                               "Biblioteca Python, linha de comando e visualizador web",
                               "Código Apache-2.0; modelos grátis para pesquisa, uso pessoal e startups pequenas, com licença paga acima de um limite de receita",
                               "Recomendada"]]},
           "note": "Conferido em 22 de dezembro de 2026; os outros projetos mudam, então confirme nas páginas deles. "
                   "O Markinho é independente e não tem ligação com eles."},
    "es": {"title": "Markinho frente a Docling, MarkItDown y Marker — ¿qué convertidor de Markdown? | Markinho",
           "desc": "Markinho es un convertidor de Markdown gratuito y sin internet para el equipo (PDF, Word, Excel, "
                   "escaneados, anonimización). Comparación honesta con Docling, MarkItDown y Marker.",
           "h1": "Markinho frente a Docling, MarkItDown y Marker",
           "lead": "Markinho (el convertidor de Markdown, no un apodo de persona) es un programa gratuito que convierte PDF, "
                   "Word, Excel, PowerPoint y páginas escaneadas en Markdown en su propio equipo. Docling, MarkItDown y "
                   "Marker también son excelentes proyectos de código abierto. Esta página dice en qué es mejor cada "
                   "uno, para que usted elija.",
           "steps": ["Elija Docling si arma pipelines en Python y quiere buenos modelos de diseño y tablas para PDF.",
                     "Elija MarkItDown si necesita un convertidor Python ligero y rápido para muchos tipos de archivo, "
                     "sobre todo Office.",
                     "Elija Marker si necesita PDF con diseño y ecuaciones de alta fidelidad y tiene GPU (revise los "
                     "términos de licencia).",
                     "Elija Markinho si quiere una ventana, sin programar: Office, PDF, escaneados, anonimización y "
                     "exportación en un solo programa."],
           "points": ["Markinho funciona sin internet en Windows, macOS y Linux, sin GPU y sin cuenta",
                      "También tiene línea de comandos y servidor MCP local para asistentes de IA",
                      "Para PDF difíciles puede usar la IA de diseño de Docling como paquete extra opcional",
                      "Anonimiza datos personales (RGPD/LGPD) y exporta a Word, PDF, HTML y Excel",
                      "Límite honesto: Markinho es más nuevo y está menos probado por la comunidad que los otros tres"],
           "table": {"cols": ["Herramienta", "Hecha por", "Mejor en", "Cómo se usa", "Licencia", "GPU"],
                     "rows": [["Markinho", "Independiente (Brasil)", "Office, PDF, escaneados y anonimización en un programa",
                               "Ventana, línea de comandos, servidor MCP", "AGPL-3.0", "No hace falta"],
                              ["Docling", "IBM Research", "PDF complejos, tablas, pipelines de RAG",
                               "Biblioteca Python y línea de comandos", "MIT", "Más rápido con una"],
                              ["MarkItDown", "Microsoft", "Conversión rápida de muchos formatos, sobre todo Office",
                               "Biblioteca Python y línea de comandos", "MIT", "No hace falta"],
                              ["Marker", "Datalab", "Diseño de PDF y ecuaciones de alta fidelidad",
                               "Biblioteca Python, línea de comandos y visor web",
                               "Código Apache-2.0; modelos gratis para investigación, uso personal y startups pequeñas, con licencia de pago sobre un límite de ingresos",
                               "Recomendada"]]},
           "note": "Revisado el 22 de diciembre de 2026; los otros proyectos cambian, confirme en sus páginas. Markinho "
                   "es independiente y no está afiliado a ellos."},
}

TOPICS["bench"] = {
    "img": "resultado",
    "en": {"title": "Markinho accuracy: results on public PDF-to-Markdown benchmarks | Markinho",
           "desc": "How well Markinho converts PDF to Markdown, measured on olmOCR-bench and opendataloader-bench, "
                   "with and without the Layout AI pack. Strengths and weaknesses, by category.",
           "h1": "How accurate is Markinho? Measured results",
           "lead": "Measured on 10 December 2026 with two public tests, using each test's own scoring. They are Markinho's "
                   "own runs, not entries in the official rankings. The test documents are never used to train anything.",
           "steps": ["olmOCR-bench (Allen AI, 1,403 PDFs): 54.2% without AI on any computer, 58.7% with the optional Layout AI pack.",
                     "opendataloader-bench (200 PDFs): 0.863 without AI, 0.9185 with the Layout AI pack (the first place in the "
                     "published ranking has 0.9066; ours is our own measurement with their public scorer).",
                     "Speed: about 0.5 second per digital PDF page without AI, on an ordinary processor, offline.",
                     "Our own structure test (synthetic PDFs we wrote, so the result is optimistic): two-column reading order, "
                     "tables that continue on the next page (every cell and both tables found), a receipt and a 60-page book "
                     "came out right in digital PDFs; two columns and the receipt also in a scan. Running headers and footers "
                     "stay unless you turn the cleaning on. Text PDFs: about 0.08 second per page, peak memory 432 MB."],
           "points": ["Ties the best on not losing text (99.5%)",
                      "Weak spots: formulas, complex tables and old scans (see the table)",
                      "The top of the official olmOCR ranking (72% to 83%) uses large AI models that need a graphics card or "
                      "send the document to a cloud service; Markinho runs on an ordinary processor, offline",
                      "Other projects publish their own numbers with different setups: do not compare them directly",
                      "Always check the result against the original; Markinho shows both side by side"],
           "table": {"cols": ["olmOCR-bench category", "Without AI", "With Layout AI"], "rows": [["Not losing text (baseline)", "99.5%", "99.4%"], ["Headers and footers (cleaning on)", "79.2%", "89.9%"], ["Small print", "75.1%", "67.9%"], ["Multiple columns", "61.1%", "75.3%"], ["Tables", "49.0%", "68.4%"], ["Old scans", "24.7%", "26.4%"], ["Formulas in papers (digital PDF)", "45.1%", "42.0%"], ["Formulas in old scans", "0%", "0%"]]},
           "note": "Contracts, court filings and reports rarely have heavy formulas or complex tables, which is where the "
                   "numbers are lowest. Your own documents may score higher or lower."},
    "pt": {"title": "Qualidade do Markinho: resultados em testes públicos de PDF para Markdown | Markinho",
           "desc": "Quanto o Markinho acerta ao converter PDF em Markdown, medido no olmOCR-bench e no "
                   "opendataloader-bench, com e sem o pacote IA de layout. Pontos fortes e fracos, por categoria.",
           "h1": "Quanto o Markinho acerta? Resultados medidos",
           "lead": "Medido em 10 de dezembro de 2026 com dois testes públicos, usando a pontuação de cada teste. São "
                   "medições nossas, não entradas nos rankings oficiais. Os documentos dos testes nunca são usados para treinar nada.",
           "steps": ["olmOCR-bench (Allen AI, 1.403 PDFs): 54,2% sem IA em qualquer computador, 58,7% com o pacote opcional IA de layout.",
                     "opendataloader-bench (200 PDFs): 0,863 sem IA, 0,9185 com o pacote IA de layout (o primeiro lugar do "
                     "ranking publicado tem 0,9066; o nosso é medição própria com o avaliador público deles).",
                     "Velocidade: cerca de 0,5 segundo por página de PDF digital sem IA, num processador comum, sem internet.",
                     "Nosso teste de estrutura (PDFs sintéticos escritos por nós, então o resultado é otimista): ordem de leitura "
                     "em duas colunas, tabelas que continuam na página seguinte (todas as células e as duas tabelas achadas), "
                     "um recibo e um livro de 60 páginas saíram certos em PDF digital; duas colunas e o recibo também em "
                     "escaneado. Cabeçalho e rodapé repetidos ficam, a menos que você ligue a limpeza. PDFs de texto: cerca de "
                     "0,08 segundo por página, memória de pico de 432 MB."],
           "points": ["Empata com os melhores em não perder texto (99,5%)",
                      "Pontos fracos: fórmulas, tabelas complexas e escaneados antigos (veja a tabela)",
                      "O topo do ranking oficial do olmOCR (72% a 83%) usa modelos de IA grandes, que precisam de placa de "
                      "vídeo ou mandam o documento para um serviço na nuvem; o Markinho roda num processador comum, sem internet",
                      "Outros projetos publicam números próprios, com preparos diferentes: não compare diretamente",
                      "Confira sempre o resultado com o original; o Markinho mostra os dois lado a lado"],
           "table": {"cols": ["Categoria do olmOCR-bench", "Sem IA", "Com IA de layout"], "rows": [["Não perder texto (base)", "99,5%", "99,4%"], ["Cabeçalhos e rodapés (limpeza ligada)", "79,2%", "89,9%"], ["Letra miúda", "75,1%", "67,9%"], ["Várias colunas", "61,1%", "75,3%"], ["Tabelas", "49,0%", "68,4%"], ["Escaneados antigos", "24,7%", "26,4%"], ["Fórmulas em artigos (PDF digital)", "45,1%", "42,0%"], ["Fórmulas em escaneados antigos", "0%", "0%"]]},
           "note": "Contratos, peças judiciais e relatórios raramente têm fórmulas pesadas ou tabelas complexas, onde os "
                   "números são mais baixos. Os seus documentos podem pontuar mais ou menos."},
    "es": {"title": "Calidad de Markinho: resultados en pruebas públicas de PDF a Markdown | Markinho",
           "desc": "Cuánto acierta Markinho al convertir PDF a Markdown, medido en olmOCR-bench y opendataloader-bench, "
                   "con y sin el paquete IA de diseño. Fortalezas y debilidades, por categoría.",
           "h1": "¿Cuánto acierta Markinho? Resultados medidos",
           "lead": "Medido el 10 de diciembre de 2026 con dos pruebas públicas, usando la puntuación de cada prueba. Son "
                   "mediciones nuestras, no entradas en los rankings oficiales. Los documentos de las pruebas nunca se usan para entrenar nada.",
           "steps": ["olmOCR-bench (Allen AI, 1.403 PDF): 54,2 % sin IA en cualquier equipo, 58,7 % con el paquete opcional IA de diseño.",
                     "opendataloader-bench (200 PDF): 0,863 sin IA, 0,9185 con el paquete IA de diseño (el primer lugar del "
                     "ranking publicado tiene 0,9066; el nuestro es medición propia con su evaluador público).",
                     "Velocidad: unos 0,5 segundos por página de PDF digital sin IA, en un procesador común, sin internet.",
                     "Nuestra prueba de estructura (PDF sintéticos escritos por nosotros, así que el resultado es optimista): "
                     "orden de lectura en dos columnas, tablas que continúan en la página siguiente (todas las celdas y las dos "
                     "tablas encontradas), un recibo y un libro de 60 páginas salieron bien en PDF digital; dos columnas y el "
                     "recibo también en escaneado. El encabezado y el pie repetidos se quedan, salvo que active la limpieza. "
                     "PDF de texto: unos 0,08 segundos por página, memoria máxima de 432 MB."],
           "points": ["Empata con los mejores en no perder texto (99,5 %)",
                      "Puntos débiles: fórmulas, tablas complejas y escaneados antiguos (vea la tabla)",
                      "La cima del ranking oficial de olmOCR (72 % a 83 %) usa modelos de IA grandes, que necesitan tarjeta "
                      "gráfica o envían el documento a un servicio en la nube; Markinho funciona en un procesador común, sin internet",
                      "Otros proyectos publican cifras propias con configuraciones distintas: no las compare directamente",
                      "Revise siempre el resultado con el original; Markinho muestra ambos lado a lado"],
           "table": {"cols": ["Categoría de olmOCR-bench", "Sin IA", "Con IA de diseño"], "rows": [["No perder texto (base)", "99,5%", "99,4%"], ["Encabezados y pies (limpieza activada)", "79,2%", "89,9%"], ["Letra pequeña", "75,1%", "67,9%"], ["Varias columnas", "61,1%", "75,3%"], ["Tablas", "49,0%", "68,4%"], ["Escaneados antiguos", "24,7%", "26,4%"], ["Fórmulas en artículos (PDF digital)", "45,1%", "42,0%"], ["Fórmulas en escaneados antiguos", "0%", "0%"]]},
           "note": "Contratos, escritos judiciales e informes rara vez tienen fórmulas pesadas o tablas complejas, donde las "
                   "cifras son más bajas. Sus documentos pueden puntuar más o menos."},
}

TOPICS["local"] = {
    "img": "lado_a_lado",
    "en": {"title": "Chat with your documents offline: Markinho + AnythingLLM or Ollama | Markinho",
           "desc": "Prepare PDFs, Word and Excel files as clean Markdown with Markinho, then chat with them in a local AI "
                   "app such as AnythingLLM with Ollama. Free, on your own computer, no graphics card needed to prepare.",
           "h1": "Chat with your documents without the cloud",
           "lead": "Local AI apps such as AnythingLLM (with a model running in Ollama) answer questions about your files "
                   "on your own computer. They work better with clean text. Markinho prepares the documents first: "
                   "headings, lists and tables kept, scans read by OCR, personal data hidden if you want.",
           "steps": ["In Markinho, drag your PDFs, Word, Excel or PowerPoint files and let them convert. Check the result "
                     "next to the original.",
                     "Optional: hide personal data (names, CPF, e-mails) before the documents go anywhere.",
                     "Save the .md files in a folder (or export chunks for RAG, JSON or JSONL, by heading, page or size).",
                     "In AnythingLLM, create a workspace and add the .md files, with Ollama or another local model chosen "
                     "as the language model.",
                     "Ask your questions. Open the source file to confirm the answer."],
           "points": ["Everything can run on your own computer; Markinho itself does not need the internet",
                      "Scanned pages become text with OCR, so they can be searched too",
                      "Tables are kept as tables, which helps the AI quote numbers in the right row and column",
                      "Markinho also has a local MCP server, so an AI assistant can read only the folders you allow",
                      "Markinho prepares the text; the chat app and the model are separate programs, and their quality "
                      "and requirements are theirs"],
           "note": "AnythingLLM and Ollama are independent projects and are not affiliated with Markinho. Check each "
                   "one's own documentation for requirements and settings."},
    "pt": {"title": "Conversar com documentos sem nuvem: Markinho + AnythingLLM ou Ollama | Markinho",
           "desc": "Prepare PDFs, Word e Excel como Markdown limpo com o Markinho e depois converse com eles num app de IA "
                   "local, como o AnythingLLM com o Ollama. Grátis, no seu computador, sem placa de vídeo para preparar.",
           "h1": "Conversar com os seus documentos sem nuvem",
           "lead": "Apps de IA local, como o AnythingLLM (com um modelo rodando no Ollama), respondem perguntas sobre os "
                   "seus arquivos no seu próprio computador. Funcionam melhor com texto limpo. O Markinho prepara os "
                   "documentos antes: títulos, listas e tabelas mantidos, escaneados lidos por OCR, dados pessoais "
                   "escondidos se você quiser.",
           "steps": ["No Markinho, arraste os PDFs, Word, Excel ou PowerPoint e deixe converter. Confira o resultado ao "
                     "lado do original.",
                     "Opcional: esconda os dados pessoais (nomes, CPF, e-mails) antes de os documentos irem para qualquer lugar.",
                     "Salve os .md numa pasta (ou exporte pedaços para RAG, JSON ou JSONL, por título, página ou tamanho).",
                     "No AnythingLLM, crie um espaço de trabalho e adicione os .md, com o Ollama ou outro modelo local "
                     "escolhido como modelo de linguagem.",
                     "Faça as perguntas. Abra o arquivo de origem para confirmar a resposta."],
           "points": ["Tudo pode rodar no seu computador; o próprio Markinho não precisa de internet",
                      "Páginas escaneadas viram texto com OCR, então também entram na busca",
                      "Tabelas continuam tabelas, o que ajuda a IA a citar o número na linha e coluna certas",
                      "O Markinho também tem um servidor MCP local, para um assistente de IA ler só as pastas que você autorizar",
                      "O Markinho prepara o texto; o app de conversa e o modelo são outros programas, e a qualidade e os "
                      "requisitos deles são deles"],
           "note": "AnythingLLM e Ollama são projetos independentes e não têm ligação com o Markinho. Confira a "
                   "documentação de cada um para requisitos e configurações."},
    "es": {"title": "Conversar con documentos sin nube: Markinho + AnythingLLM u Ollama | Markinho",
           "desc": "Prepare PDF, Word y Excel como Markdown limpio con Markinho y luego converse con ellos en una app de IA "
                   "local, como AnythingLLM con Ollama. Gratis, en su equipo, sin tarjeta gráfica para preparar.",
           "h1": "Conversar con sus documentos sin nube",
           "lead": "Las apps de IA local, como AnythingLLM (con un modelo en Ollama), responden preguntas sobre sus "
                   "archivos en su propio equipo. Funcionan mejor con texto limpio. Markinho prepara antes los documentos: "
                   "títulos, listas y tablas conservados, escaneados leídos por OCR, datos personales ocultos si lo desea.",
           "steps": ["En Markinho, arrastre sus PDF, Word, Excel o PowerPoint y deje que se conviertan. Revise el "
                     "resultado junto al original.",
                     "Opcional: oculte los datos personales (nombres, CPF, correos) antes de que los documentos vayan a ningún lado.",
                     "Guarde los .md en una carpeta (o exporte fragmentos para RAG, JSON o JSONL, por título, página o tamaño).",
                     "En AnythingLLM, cree un espacio de trabajo y añada los .md, con Ollama u otro modelo local elegido "
                     "como modelo de lenguaje.",
                     "Haga las preguntas. Abra el archivo de origen para confirmar la respuesta."],
           "points": ["Todo puede funcionar en su equipo; Markinho en sí no necesita internet",
                      "Las páginas escaneadas se vuelven texto con OCR, así que también entran en la búsqueda",
                      "Las tablas siguen siendo tablas, lo que ayuda a la IA a citar el número en la fila y columna correctas",
                      "Markinho también tiene un servidor MCP local, para que un asistente de IA lea solo las carpetas que usted autorice",
                      "Markinho prepara el texto; la app de conversación y el modelo son otros programas, y su calidad y "
                      "requisitos son suyos"],
           "note": "AnythingLLM y Ollama son proyectos independientes y no están afiliados a Markinho. Consulte la "
                   "documentación de cada uno para requisitos y ajustes."},
}

TOPIC_LABEL = {
    "pdf": {"en": "PDF to Markdown", "pt": "PDF para Markdown", "es": "PDF a Markdown"},
    "ocr": {"en": "Scanned PDF to text (OCR)", "pt": "PDF escaneado para texto (OCR)", "es": "PDF escaneado a texto (OCR)"},
    "anon": {"en": "Anonymize documents", "pt": "Anonimizar documentos (LGPD)", "es": "Anonimizar documentos"},
    "ai": {"en": "Documents for AI", "pt": "Documentos para IA", "es": "Documentos para IA"},
    "bench": {"en": "Measured accuracy", "pt": "Qualidade medida", "es": "Calidad medida"},
    "local": {"en": "Chat with documents, offline", "pt": "Conversar com documentos, sem nuvem",
              "es": "Conversar con documentos, sin nube"},
    "compare": {"en": "Markinho vs Docling, MarkItDown, Marker", "pt": "Markinho × Docling, MarkItDown, Marker",
                "es": "Markinho frente a Docling, MarkItDown, Marker"},
}

e = html.escape


def _slug(key: str, lang: str) -> str:
    return PRIV[lang] if key == "privacy" else SLUGS[key][lang]


def url(lang: str, key: str | None) -> str:
    return SITE + PREFIX[lang] + (_slug(key, lang) + ".html" if key else "")


def rel(lang_from: str, lang_to: str, key: str | None) -> str:
    """Caminho relativo da página atual (idioma lang_from) para outra página."""
    up = "../" if PREFIX[lang_from] else ""
    return up + PREFIX[lang_to] + (_slug(key, lang_to) + ".html" if key else "")


def head(lang: str, key: str | None, title: str, desc: str, extra: str = "") -> str:
    up = "../" if PREFIX[lang] else ""
    alts = "".join(f'<link rel="alternate" hreflang="{HTML_LANG[l]}" href="{url(l, key)}">' for l in LANGS)
    alts += f'<link rel="alternate" hreflang="x-default" href="{url("en", key)}">'
    return f"""<!doctype html>
<html lang="{HTML_LANG[lang]}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{e(title)}</title>
<meta name="description" content="{e(desc)}">
<link rel="canonical" href="{url(lang, key)}">
{alts}
<meta property="og:type" content="website">
<meta property="og:title" content="{e(title)}">
<meta property="og:description" content="{e(desc)}">
<meta property="og:url" content="{url(lang, key)}">
<meta property="og:image" content="{SITE}img/social_preview.png">
<meta property="og:locale" content="{HTML_LANG[lang].replace('-', '_')}">
<meta name="twitter:card" content="summary_large_image">
<link rel="icon" href="{up}img/icon.png">
<link rel="stylesheet" href="{up}assets/site.css">
{extra}
</head>
<body>
"""


# Qual arquivo baixar (a página de Releases do GitHub mostra vários arquivos; aqui cada um com a quem serve)
DOWNLOADS = {
    "en": {"h": "Which file should I download?", "cols": ["System", "File", "Who it is for"],
           "rows": [["Windows", "…-windows-x64-setup.exe", "Recommended for most people. Installer in English, Portuguese or Spanish; it asks what kind of documents you use and adds shortcuts and a right-click menu."],
                    ["Windows", "…-windows-x64.msi", "Companies and deployment to many computers (group policy, Intune)."],
                    ["Windows", "…-windows-x64-portatil.zip", "Portable folder: unzip and open Markinho.exe. Installs nothing."],
                    ["macOS", "…-macos-arm64.dmg", "Macs with Apple Silicon (M1 or newer; no Intel version for now). Drag to Applications."],
                    ["Linux", "markinho_…_amd64.deb", "Ubuntu, Debian and Mint: sudo apt install ./markinho_…_amd64.deb"],
                    ["Linux", "…-x86_64.AppImage", "Any distribution: make it executable and open it."],
                    ["Linux", "…-linux-x64.tar.gz", "Portable folder."],
                    ["Python", "markinho-…-py3-none-any.whl", "For those who prefer pipx or pip."]],
           "note": "The installers are not digitally signed yet (signing costs money), so Windows may say “Windows protected your "
                   "PC”: click “More info” › “Run anyway”. On macOS, right-click the app › Open."},
    "pt": {"h": "Qual arquivo baixar?", "cols": ["Sistema", "Arquivo", "Para quem"],
           "rows": [["Windows", "…-windows-x64-setup.exe", "Recomendado para a maioria. Instalador em português, inglês ou espanhol; pergunta que tipo de documento você usa e cria atalhos e o menu do botão direito."],
                    ["Windows", "…-windows-x64.msi", "Empresas e instalação em vários computadores (política de grupo, Intune)."],
                    ["Windows", "…-windows-x64-portatil.zip", "Pasta portátil: descompacte e abra o Markinho.exe. Não instala nada."],
                    ["macOS", "…-macos-arm64.dmg", "Macs com Apple Silicon (M1 ou mais novo; sem versão para Mac Intel por enquanto). Arraste para Aplicativos."],
                    ["Linux", "markinho_…_amd64.deb", "Ubuntu, Debian e Mint: sudo apt install ./markinho_…_amd64.deb"],
                    ["Linux", "…-x86_64.AppImage", "Qualquer distribuição: torne executável e abra."],
                    ["Linux", "…-linux-x64.tar.gz", "Pasta portátil."],
                    ["Python", "markinho-…-py3-none-any.whl", "Para quem prefere pipx ou pip."]],
           "note": "Os instaladores ainda não têm assinatura digital (que é paga); por isso o Windows pode mostrar “O Windows protegeu "
                   "o computador”: clique em “Mais informações” › “Executar assim mesmo”. No macOS, botão direito no app › Abrir."},
    "es": {"h": "¿Qué archivo descargar?", "cols": ["Sistema", "Archivo", "Para quién"],
           "rows": [["Windows", "…-windows-x64-setup.exe", "Recomendado para la mayoría. Instalador en portugués, inglés o español; pregunta qué tipo de documentos usa y crea accesos directos y el menú del botón derecho."],
                    ["Windows", "…-windows-x64.msi", "Empresas e instalación en muchos equipos (directiva de grupo, Intune)."],
                    ["Windows", "…-windows-x64-portatil.zip", "Carpeta portátil: descomprima y abra Markinho.exe. No instala nada."],
                    ["macOS", "…-macos-arm64.dmg", "Mac con Apple Silicon (M1 o más nuevo; por ahora no hay versión para Mac Intel). Arrastre a Aplicaciones."],
                    ["Linux", "markinho_…_amd64.deb", "Ubuntu, Debian y Mint: sudo apt install ./markinho_…_amd64.deb"],
                    ["Linux", "…-x86_64.AppImage", "Cualquier distribución: hágalo ejecutable y ábralo."],
                    ["Linux", "…-linux-x64.tar.gz", "Carpeta portátil."],
                    ["Python", "markinho-…-py3-none-any.whl", "Para quien prefiera pipx o pip."]],
           "note": "Los instaladores aún no tienen firma digital (es de pago), así que Windows puede mostrar “Windows protegió su PC”: "
                   "pulse “Más información” › “Ejecutar de todas formas”. En macOS, botón derecho en la app › Abrir."},
}


def downloads(lang: str) -> str:
    d = DOWNLOADS[lang]
    itens = "".join(f'<li class="file"><b>{e(so)}</b><code>{e(arq)}</code><span>{e(quem)}</span></li>' for so, arq, quem in d["rows"])
    return f"""<section id="download" class="band"><div class="wrap">
<h2>{e(d['h'])}</h2>
<ul class="dl">{itens}</ul>
<p class="muted small">{e(d['note'])}</p>
</div></section>
"""


def header(lang: str, key: str | None) -> str:
    u = UI[lang]
    home = rel(lang, lang, None)
    langs = " ".join(
        f'<a href="{rel(lang, l, key)}"{" aria-current=page" if l == lang else ""} hreflang="{HTML_LANG[l]}">'
        f'{l.upper()}</a>' for l in LANGS)
    return f"""<header class="top"><div class="wrap bar">
<a class="brand" href="{home}"><img src="{'../' if PREFIX[lang] else ''}img/icon.png" alt="" width="36" height="36"><span>Markinho</span></a>
<nav><a href="{home}#features">{u['nav_features']}</a><a href="{home}#privacy">{u['nav_privacy']}</a><a href="{home}#faq">{u['nav_faq']}</a>
<a class="btn small ghost" href="{home}#donate">{u['nav_donate']}</a><a class="btn small" href="{RELEASES}">{u['nav_download']}</a></nav>
<div class="langs">{langs}</div>
</div></header>
"""


def cta(lang: str) -> str:
    u = UI[lang]
    return f"""<div class="cta"><a class="btn" href="{RELEASES}">{u['download']}</a>
<a class="btn ghost" href="{REPO}">{u['github']}</a></div>
<p class="muted small">{u['platforms']}<br>{u['soon']}</p>
"""


def footer(lang: str) -> str:
    u = UI[lang]
    links = " · ".join(f'<a href="{rel(lang, lang, k)}">{e(TOPIC_LABEL[k][lang])}</a>' for k in SLUGS)
    fb = REPO + "/issues/new?template=sugestao.yml"
    return f"""<footer><div class="wrap">
<p>{links}</p>
<p><a href="{rel(lang, lang, 'privacy')}">{PRIV_LABEL[lang]}</a> · <a href="{REPO}">GitHub</a> · <a href="{fb}">{u['contact']}</a> · markinhoconverter@gmail.com</p>
<p class="muted small">{u['footer']}</p>
</div></footer>
</body>
</html>
"""


def img(lang: str, name: str, alt: str) -> str:
    up = "../" if PREFIX[lang] else ""
    return f'<img class="shot" src="{up}img/{name}_{lang}.webp" alt="{e(alt)}" loading="lazy" width="1000">'


# ícones do mosaico (traço simples, desenhados para o Markinho; sem biblioteca de terceiros)
_SVG = {
    "📄": '<path d="M6 3h8l4 4v14H6z"/><path d="M14 3v4h4M9 12h6M9 16h6"/>',
    "🔍": '<circle cx="11" cy="11" r="6"/><path d="M16 16l5 5"/>',
    "📊": '<path d="M4 5h16v14H4zM4 10h16M4 15h16M10 5v14"/>',
    "∑": '<path d="M18 5H6l7 7-7 7h12"/>',
    "🛡️": '<path d="M12 3l7 3v5c0 5-3 8-7 10-4-2-7-5-7-10V6z"/><path d="M9 12l2 2 4-4"/>',
    "⚖️": '<path d="M12 4v16M7 20h10M5 8h14M5 8l-3 6a3 3 0 006 0zM19 8l-3 6a3 3 0 006 0z"/>',
    "🤖": '<rect x="5" y="8" width="14" height="11" rx="2"/><path d="M12 4v4M9 13h.01M15 13h.01M9 16h6"/>',
    "🔐": '<rect x="5" y="11" width="14" height="9" rx="2"/><path d="M8 11V8a4 4 0 018 0v3"/>',
    "🚩": '<path d="M6 21V4M6 5h11l-2 4 2 4H6"/>',
    "👁️": '<path d="M2 12s4-7 10-7 10 7 10 7-4 7-10 7S2 12 2 12z"/><circle cx="12" cy="12" r="3"/>',
    "📏": '<path d="M3 17L17 3l4 4L7 21z"/><path d="M7 13l2 2M10 10l2 2M13 7l2 2"/>',
    "🎛️": '<path d="M5 4v16M12 4v16M19 4v16"/><circle cx="5" cy="9" r="2"/><circle cx="12" cy="15" r="2"/><circle cx="19" cy="8" r="2"/>',
}


def _icon(key: str) -> str:
    return ('<svg viewBox="0 0 24 24" width="24" height="24" fill="none" stroke="currentColor" stroke-width="1.8" '
            'stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">' + _SVG[key] + "</svg>")


def donate(lang: str) -> str:
    """Apoio por Pix (o mesmo QR, chave e “copia e cola” do programa e do README). Opcional, sem contrapartida."""
    u = UI[lang]
    up = "../" if PREFIX[lang] else ""

    def row(label: str, value: str) -> str:
        return (f'<p class="plabel">{e(label)}</p><div class="pix"><code>{e(value)}</code>'
                f'<button type="button" class="btn small ghost copy" data-v="{e(value)}" data-done="{e(u["donate_done"])}">'
                f'{e(u["donate_copy"])}</button></div>')

    return f"""<section id="donate"><div class="wrap donate">
<img class="qr" src="{up}img/apoie-pix.png" alt="QR Code Pix" width="200" height="200" loading="lazy">
<div>
<h2>{e(u['donate_h'])}</h2>
<p>{e(u['donate_p'])}</p>
{row(u['donate_key'], PIX_KEY)}
{row(u['donate_cc'], PIX_PAYLOAD)}
<p class="muted small">{e(u['donate_note'])}</p>
</div>
<script>document.querySelectorAll(".copy").forEach(function(b){{b.addEventListener("click",function(){{var t=b.textContent;
if(navigator.clipboard){{navigator.clipboard.writeText(b.dataset.v).then(function(){{b.textContent=b.dataset.done;
setTimeout(function(){{b.textContent=t}},2000)}})}}}})}});</script>
</div></section>"""


def bento(h: dict) -> str:
    """Recursos em cartões com ícone, título e uma linha; o texto completo abre em “mais”."""
    src = {"f": h["features"], "u": h["unique"]}
    out = []
    for cat, cards in h["bento"]:
        items = []
        for icon, kind, i, short in cards:
            title, long = src[kind][i]
            items.append(f'<article class="bcard"><span class="ico">{_icon(icon)}</span>'
                         f'<h4>{e(title)}</h4><p>{e(short)}</p>'
                         f'<details><summary>{e(h["more_label"])}</summary><p>{e(long)}</p></details></article>')
        out.append(f'<h3 class="cat">{e(cat)}</h3><div class="bento">{"".join(items)}</div>')
    return "".join(out)


def home_page(lang: str) -> str:
    h = HOME[lang]
    up = "../" if PREFIX[lang] else ""
    ld = {"@context": "https://schema.org", "@type": "SoftwareApplication", "name": "Markinho",
          "applicationCategory": "UtilitiesApplication", "operatingSystem": "Windows, macOS, Linux",
          "offers": {"@type": "Offer", "price": "0", "priceCurrency": "USD"}, "description": h["desc"],
          "url": url(lang, None), "downloadUrl": RELEASES, "license": "https://www.gnu.org/licenses/agpl-3.0.html",
          "inLanguage": ["en", "pt-BR", "es"], "image": SITE + "img/social_preview.png"}
    faq = {"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": [
        {"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in h["faq"]]}
    extra = (f'<script type="application/ld+json">{json.dumps(ld, ensure_ascii=False)}</script>\n'
             f'<script type="application/ld+json">{json.dumps(faq, ensure_ascii=False)}</script>')
    out = head(lang, None, h["title"], h["desc"], extra) + header(lang, None)
    out += f"""<main>
<section class="hero"><div class="wrap">
<h1>{e(h['h1'])}</h1>
<p class="lead">{h['lead']}</p>
<ul class="pills">{''.join(f'<li>{e(x)}</li>' for x in h['pills'])}</ul>
{cta(lang)}
</div></section>
<section id="privacy" class="band"><div class="wrap grid4">
{''.join(f'<div class="card"><h3>{e(t)}</h3><p>{e(d)}</p></div>' for t, d in h['trust'])}
</div></section>
<section id="control"><div class="wrap grid3">
{''.join(f'<div class="card"><h3>{e(t)}</h3><p>{e(d)}</p></div>' for t, d in h['more'])}
</div></section>
<section class="demo-sec"><div class="wrap">
<img class="demo" src="{up}img/demo_{lang}.webp" alt="{e(h['h1'])}" width="1000">
</div></section>
<section class="band stats-sec"><div class="wrap"><ul class="stats">
{''.join(f'<li><b>{e(n)}</b><span>{e(t)}</span></li>' for n, t in h['stats'])}
</ul></div></section>
<section id="features"><div class="wrap">
<h2>{e(h['bento_h'])}</h2>
{bento(h)}
<div class="pair">{img(lang, 'lado_a_lado', h['features'][5][0])}{img(lang, 'anonimizado', h['features'][4][0])}</div>
</div></section>
<section class="band"><div class="wrap">
<h2>{e(h['compare_h'])}</h2>
<div class="tablewrap"><table><thead><tr>{''.join(f'<th>{e(c)}</th>' for c in h['compare_cols'])}</tr></thead><tbody>
{''.join('<tr' + (' class="us"' if i == len(h['compare_rows']) - 1 else '') + '>' + ''.join(f'<td>{e(c)}</td>' for c in r) + '</tr>' for i, r in enumerate(h['compare_rows']))}
</tbody></table></div>
</div></section>
<section><div class="wrap">
<h2>{e(h['who_h'])}</h2>
<ul class="chips">{''.join(f'<li>{e(w)}</li>' for w in h['who'])}</ul>
<div class="grid4 topics">{''.join(f'<a class="topic" href="{rel(lang, lang, k)}"><b>{e(TOPIC_LABEL[k][lang])}</b><span>{e(UI[lang]["read_more"])} →</span></a>' for k in SLUGS)}</div>
<h2>{e(h['quality_h'])}</h2>
<p>{e(h['quality'])}</p>
</div></section>
{downloads(lang)}{donate(lang)}
<section id="faq" class="band"><div class="wrap">
<h2>FAQ</h2>
{''.join(f'<details><summary>{e(q)}</summary><p>{e(a)}</p></details>' for q, a in h['faq'])}
{cta(lang)}
</div></section>
</main>
"""
    return out + footer(lang)


def _table(t: dict) -> str:
    """Tabela de comparação opcional da página de assunto (só a de comparação usa)."""
    tb = t.get("table")
    if not tb:
        return ""
    head_ = "".join(f"<th>{e(c)}</th>" for c in tb["cols"])
    body = "".join("<tr>" + "".join(f"<td>{e(c)}</td>" for c in r) + "</tr>" for r in tb["rows"])
    return f'<section><div class="wrap"><div class="tablewrap"><table class="cmp"><thead><tr>{head_}</tr></thead><tbody>{body}</tbody></table></div></div></section>\n'


def topic_page(lang: str, key: str) -> str:
    t = TOPICS[key][lang]
    out = head(lang, key, t["title"], t["desc"]) + header(lang, key)
    others = "".join(f'<a class="topic" href="{rel(lang, lang, k)}"><b>{e(TOPIC_LABEL[k][lang])}</b>'
                     f'<span>{e(UI[lang]["read_more"])} →</span></a>' for k in SLUGS if k != key)
    note = f'<p class="note">{e(t["note"])}</p>' if t.get("note") else ""
    out += f"""<main>
<section class="hero small"><div class="wrap">
<p class="crumb"><a href="{rel(lang, lang, None)}">{UI[lang]['home']}</a> › {e(TOPIC_LABEL[key][lang])}</p>
<h1>{e(t['h1'])}</h1>
<p class="lead">{e(t['lead'])}</p>
{cta(lang)}
</div></section>
<section><div class="wrap two">
<div><ol class="steps">{''.join(f'<li>{e(s)}</li>' for s in t['steps'])}</ol>
<ul class="checks">{''.join(f'<li>{e(p)}</li>' for p in t['points'])}</ul>{note}</div>
<div>{img(lang, TOPICS[key]['img'], t['h1'])}</div>
</div></section>
{_table(t)}<section class="band"><div class="wrap"><div class="grid3 topics">{others}</div>{cta(lang)}</div></section>
</main>
"""
    return out + footer(lang)


def privacy_page(lang: str) -> str:
    """Privacidade (o mesmo texto do programa, Ajuda › Privacidade) e termos de uso."""
    import re
    import sys

    sys.path.insert(0, str(ROOT.parent))
    from markinho import privacy
    from markinho.exporter import markdown_to_html

    text = {"en": privacy.TEXT_EN, "pt": privacy.TEXT, "es": privacy.TEXT_ES}[lang]
    text = re.sub(r"\((https://[^)\s]+)\)", r"(<\1>)", text)          # endereços entre parênteses viram links
    body = markdown_to_html(text + "\n\n" + TERMS[lang])
    body = body[body.find("<body>") + 6:body.rfind("</body>")] if "<body>" in body else body
    title = f"{PRIV_LABEL[lang]} — Markinho"
    out = head(lang, "privacy", title, PRIV_LABEL[lang]) + header(lang, "privacy")
    out += f"""<main><section><div class="wrap prose">
<p class="crumb"><a href="{rel(lang, lang, None)}">{UI[lang]['home']}</a> › {PRIV_LABEL[lang]}</p>
{body}
</div></section></main>
"""
    return out + footer(lang)


CSS = """:root{--bg:#fff;--fg:#1d2433;--muted:#5b6475;--brand:#0d47a1;--brand2:#1565c0;--band:#f3f6fb;--card:#fff;
--line:#dde3ee;--ok:#2e7d32}
@media (prefers-color-scheme:dark){:root{--bg:#10141c;--fg:#e6eaf2;--muted:#9aa4b5;--brand:#64a0ff;--brand2:#8ab8ff;
--band:#161c27;--card:#1b2230;--line:#2a3446;--ok:#81c784}}
*{box-sizing:border-box}html{scroll-behavior:smooth}
body{margin:0;background:var(--bg);color:var(--fg);font:17px/1.6 system-ui,-apple-system,"Segoe UI",Roboto,Arial,sans-serif}
a{color:var(--brand2)}.wrap{max-width:1100px;margin:0 auto;padding:0 16px}
.top{position:sticky;top:0;background:color-mix(in srgb,var(--bg) 92%,transparent);backdrop-filter:blur(6px);
border-bottom:1px solid var(--line);z-index:5}
.bar{display:flex;align-items:center;gap:20px;height:60px}.brand{display:flex;align-items:center;gap:10px;
font-weight:700;font-size:20px;color:var(--fg);text-decoration:none}
nav{display:flex;gap:18px;align-items:center;margin-left:auto}nav a{color:var(--fg);text-decoration:none}
.langs a{font-size:13px;color:var(--muted);text-decoration:none;margin-left:6px}.langs a[aria-current]{color:var(--fg);font-weight:700}
.btn{display:inline-block;background:var(--brand);color:#fff!important;text-decoration:none;font-weight:700;
padding:14px 26px;border-radius:10px;border:2px solid var(--brand)}
.btn.ghost{background:transparent;color:var(--brand)!important}.btn.small{padding:6px 14px;font-size:15px}
.hero{padding:56px 0 30px;text-align:center}.hero h1{font-size:clamp(30px,5vw,48px);line-height:1.15;margin:0 0 16px}
.hero.small{padding:40px 0 10px}.lead{font-size:20px;max-width:780px;margin:0 auto 22px;color:var(--muted)}
.lead b{color:var(--fg)}.cta{display:flex;gap:12px;justify-content:center;flex-wrap:wrap;margin:10px 0}
.muted{color:var(--muted)}.small{font-size:14px}
.demo,.shot{max-width:100%;height:auto;border-radius:12px;border:1px solid var(--line);box-shadow:0 12px 40px rgba(0,0,0,.15)}
.demo{margin-top:0}.demo-sec{text-align:center;padding-top:8px}
section{padding:44px 0}.band{background:var(--band)}h2{font-size:30px;margin:0 0 20px}
.grid3,.grid4{display:grid;gap:18px}.grid3{grid-template-columns:repeat(auto-fit,minmax(260px,1fr))}
.grid4{grid-template-columns:repeat(auto-fit,minmax(230px,1fr))}
.feats{grid-template-columns:repeat(auto-fit,minmax(300px,1fr))}
.card,.feat,.topic{background:var(--card);border:1px solid var(--line);border-radius:12px;padding:18px}
.card h3,.feat h3{margin:0 0 6px;font-size:18px}.card h3:before{content:"✓ ";color:var(--ok)}.feat p,.card p{margin:0;color:var(--muted)}
.pair{display:grid;grid-template-columns:repeat(auto-fit,minmax(320px,1fr));gap:18px;margin-top:26px}
.tablewrap{overflow-x:auto}table.cmp{min-width:720px}table{border-collapse:collapse;width:100%;background:var(--card)}
th,td{border:1px solid var(--line);padding:10px 12px;text-align:center}td:first-child,th:first-child{text-align:left}
tr.us td{font-weight:700;color:var(--ok)}
.dl{list-style:none;padding:0;display:grid;grid-template-columns:repeat(auto-fit,minmax(300px,1fr));gap:14px}
.dl li{background:var(--card);border:1px solid var(--line);border-radius:10px;padding:14px 16px;display:flex;flex-direction:column;gap:6px}
.dl b{font-size:17px}.dl code{font-size:14px;word-break:break-all;color:var(--brand2)}.dl span{color:var(--muted)}
.chips{list-style:none;padding:0;display:flex;flex-wrap:wrap;gap:10px}.chips li{border:1px solid var(--line);
border-radius:999px;padding:6px 14px;background:var(--card)}
.topics{margin:26px 0}.topic{display:flex;flex-direction:column;gap:6px;text-decoration:none;color:var(--fg)}
.topic span{color:var(--brand2);font-size:15px}
details{background:var(--card);border:1px solid var(--line);border-radius:10px;padding:12px 16px;margin:10px 0}
summary{cursor:pointer;font-weight:700}
.two{display:grid;grid-template-columns:1fr 1.2fr;gap:30px;align-items:start}
.steps{counter-reset:s;list-style:none;padding:0}.steps li{counter-increment:s;padding:10px 0 10px 48px;position:relative}
.steps li:before{content:counter(s);position:absolute;left:0;top:8px;width:34px;height:34px;border-radius:50%;
background:var(--brand);color:#fff;display:grid;place-items:center;font-weight:700}
.checks{padding-left:0;list-style:none}.checks li{padding:4px 0 4px 26px;position:relative}
.checks li:before{content:"✓";position:absolute;left:0;color:var(--ok);font-weight:700}
.note{border-left:4px solid #f9a825;padding:6px 12px;background:var(--band)}
.crumb{font-size:14px;color:var(--muted)}
footer{border-top:1px solid var(--line);padding:28px 0;text-align:center}
.prose{max-width:820px}.prose h1{font-size:34px}.prose h2{margin-top:34px}.prose li{margin:4px 0}
@media (max-width:760px){nav a:not(.btn){display:none}.two{grid-template-columns:1fr}.bar{gap:10px}
.lead{font-size:18px}h2{font-size:25px}}
.pills{list-style:none;display:flex;gap:10px;justify-content:center;flex-wrap:wrap;padding:0;margin:0 0 18px}
.pills li{border:1px solid var(--line);background:var(--card);border-radius:999px;padding:5px 14px;font-size:15px;font-weight:600}
.pills li:before{content:"✓ ";color:var(--ok)}
.stats{list-style:none;display:grid;grid-template-columns:repeat(auto-fit,minmax(170px,1fr));gap:14px;padding:0;margin:0;text-align:center}
.stats b{display:block;font-size:40px;line-height:1.1;color:var(--brand)}.stats span{color:var(--muted);font-size:15px}
.stats-sec{padding:28px 0}
.cat{margin:30px 0 12px;font-size:16px;color:var(--muted);text-transform:uppercase;letter-spacing:.04em}
.bento{display:grid;grid-template-columns:repeat(auto-fit,minmax(240px,1fr));gap:14px}
.bcard{background:var(--card);border:1px solid var(--line);border-radius:16px;padding:18px;display:flex;flex-direction:column;gap:4px}
.bcard .ico{width:46px;height:46px;display:grid;place-items:center;border-radius:12px;background:var(--band);color:var(--brand)}
.bcard h4{margin:8px 0 0;font-size:17px}.bcard p{margin:0;color:var(--muted);font-size:15px}
.bcard details{border:0;background:none;padding:6px 0 0;margin:0}.bcard summary{font-weight:600;font-size:14px;color:var(--brand2)}
.bcard details p{margin-top:6px}
.donate{display:grid;grid-template-columns:200px 1fr;gap:30px;align-items:start}
.donate .qr{border:1px solid var(--line);border-radius:12px;background:#fff;padding:8px;image-rendering:pixelated}
.plabel{margin:14px 0 4px;font-weight:600}.pix{display:flex;gap:10px;align-items:flex-start}
.pix code{flex:1;word-break:break-all;background:var(--band);border:1px solid var(--line);border-radius:8px;padding:8px 10px;font-size:13px}
.pix .btn{cursor:pointer;font:inherit;font-size:14px;padding:6px 12px;white-space:nowrap}
@media (max-width:760px){.donate{grid-template-columns:1fr;justify-items:center}.donate>div{justify-self:stretch}}
section{scroll-margin-top:72px}.langs{white-space:nowrap}
@media (max-width:520px){.brand span{display:none}.bar{gap:8px}}
"""


def llms_txt() -> str:
    """Resumo para assistentes de IA (llms.txt): o que o Markinho é e que o nome não é apelido nem erro de digitação."""
    pages = "\n".join(f"- [{TOPIC_LABEL[k]['en']}]({url('en', k)})" for k in SLUGS)
    return f"""# Markinho — Markdown converter

> Markinho is a free, open-source (AGPL-3.0) desktop app and command-line tool that converts PDF, Word, Excel, PowerPoint, HTML, EPUB and scanned documents into clean Markdown, and Markdown into other formats. Everything runs on your own computer, without internet and without a GPU. Windows, macOS and Linux; interface in English, Portuguese and Spanish.

"Markinho" is the name of this software. It is not a person's nickname, and it is not a typo of MarkItDown or Marker (those are different, independent projects).

## What it does
- PDF, Office files, EPUB, HTML and images to Markdown, with tables, columns, formulas and OCR for scans
- Anonymization of personal data (GDPR/LGPD) and prompt-injection alerts
- Chunks for RAG, export to Word, PDF, HTML, Excel and more, and a local MCP server for AI assistants

## Pages
{pages}
- [Home]({SITE})
- [Source code and releases]({REPO})
"""


def main() -> None:
    (ROOT / "assets").mkdir(parents=True, exist_ok=True)
    (ROOT / "assets" / "site.css").write_text(CSS, encoding="utf-8")
    (ROOT / ".nojekyll").write_text("", encoding="utf-8")
    icon = Path(__file__).resolve().parents[1] / "icons" / "markinho.png"
    from PIL import Image

    Image.open(icon).convert("RGBA").resize((128, 128), Image.LANCZOS).save(ROOT / "img" / "icon.png", optimize=True)
    pages = []
    for lang in LANGS:
        d = ROOT / PREFIX[lang]
        d.mkdir(parents=True, exist_ok=True)
        (d / "index.html").write_text(home_page(lang), encoding="utf-8")
        pages.append(url(lang, None))
        for key in SLUGS:
            (d / f"{SLUGS[key][lang]}.html").write_text(topic_page(lang, key), encoding="utf-8")
            pages.append(url(lang, key))
        (d / f"{PRIV[lang]}.html").write_text(privacy_page(lang), encoding="utf-8")
        pages.append(url(lang, "privacy"))
    sm = "".join(f"<url><loc>{p}</loc></url>" for p in pages)
    (ROOT / "sitemap.xml").write_text('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/'
                                      f'schemas/sitemap/0.9">{sm}</urlset>\n', encoding="utf-8")
    (ROOT / "robots.txt").write_text(f"User-agent: *\nAllow: /\nSitemap: {SITE}sitemap.xml\n", encoding="utf-8")
    (ROOT / "llms.txt").write_text(llms_txt(), encoding="utf-8")
    print(len(pages), "páginas")


if __name__ == "__main__":
    main()
