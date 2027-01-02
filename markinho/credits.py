# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 dontstopbelieve — Markinho
"""Créditos: componentes incluídos (com licença) e projetos que inspiraram ideias.

Regra: componente *incluído* = biblioteca/programa que vai dentro do Markinho → crédito e texto da
licença são obrigatórios. Projeto que *inspirou* = só ideias/funcionalidades (ideias não têm direito
autoral); nenhum código deles foi copiado. Citamos por transparência e agradecimento.
"""
from __future__ import annotations

from .i18n import tr

import importlib.util
from dataclasses import dataclass


@dataclass(frozen=True)
class Credit:
    name: str
    author: str
    license: str
    url: str
    role: str
    module: str = ""        # módulo Python para saber se está nesta instalação ("" = sempre)


INCLUDED: tuple[Credit, ...] = (
    Credit(tr("Python"), tr("Python Software Foundation"), "PSF-2.0", "https://www.python.org", tr("Linguagem do programa")),
    Credit(tr("Pygments"), tr("Georg Brandl e colaboradores"), tr("BSD-2-Clause"), "https://pygments.org",
           tr("Código colorido na visualização e no HTML exportado"), "pygments"),
    Credit(tr("Raleway (fonte)"), tr("The Raleway Project Authors"), "OFL-1.1", "https://github.com/impallari/Raleway",
           tr("Letras “MD” do ícone (convertidas em desenho; a fonte não é instalada)")),
    Credit(tr("Atkinson Hyperlegible (fonte)"), tr("Braille Institute of America"), "OFL-1.1",
           "https://github.com/googlefonts/atkinson-hyperlegible",
           tr("Fonte opcional de leitura fácil (Aparência e acessibilidade), sem alteração")),
    Credit(tr("OpenDyslexic (fonte)"), tr("Abbie Gonzalez"), "OFL-1.1", "https://github.com/antijingoist/opendyslexic",
           tr("Fonte opcional para dislexia (Aparência e acessibilidade), sem alteração; nome reservado do autor")),
    Credit(tr("JetBrains Mono (fonte)"), tr("The JetBrains Mono Project Authors"), "OFL-1.1",
           "https://github.com/JetBrains/JetBrainsMono",
           tr("Letras de mesma largura do modelo Central e fonte opcional, sem alteração")),
    Credit(tr("Lucide (ícones)"), tr("Lucide Icons e colaboradores; Cole Bemis (Feather)"), tr("ISC · MIT (Feather)"),
           "https://lucide.dev", tr("Ícones de traço fino da janela (só os usados, sem alteração)")),
    Credit(tr("Qt / PySide6"), tr("The Qt Company e colaboradores"), "LGPL-3.0", "https://www.qt.io/qt-for-python",
           tr("Interface gráfica e visualizador de PDF"), tr("PySide6")),
    Credit("pypdf", tr("Mathieu Fenniak e colaboradores"), tr("BSD-3-Clause"), "https://github.com/py-pdf/pypdf",
           tr("Leitura de PDF"), "pypdf"),
    Credit(tr("pdfplumber / pdfminer.six"), tr("Jeremy Singer-Vine; Yusuke Shinyama e colaboradores"), "MIT",
           "https://github.com/jsvine/pdfplumber", tr("Análise de layout e tabelas em PDF"), "pdfplumber"),
    Credit(tr("pypdfium2 / PDFium"), tr("pypdfium2-team; Google/Foxit"), tr("Apache-2.0 / BSD-3-Clause"),
           "https://github.com/pypdfium2-team/pypdfium2", tr("Imagens de páginas de PDF"), "pypdfium2"),
    Credit(tr("python-docx / python-pptx"), tr("Steve Canny e colaboradores"), "MIT", "https://github.com/python-openxml",
           tr("Word e PowerPoint"), "docx"),
    Credit("openpyxl", tr("Eric Gazoni, Charlie Clark"), "MIT", "https://openpyxl.readthedocs.io", tr("Excel"), "openpyxl"),
    Credit("xlrd", tr("John Machin, Chris Withers"), "BSD", "https://github.com/python-excel/xlrd", tr("Excel 97-2003"),
           "xlrd"),
    Credit(tr("Beautiful Soup"), tr("Leonard Richardson"), "MIT", "https://www.crummy.com/software/BeautifulSoup/",
           tr("Leitura de HTML"), "bs4"),
    Credit("markdownify", tr("Matthew Tretter e colaboradores"), "MIT",
           "https://github.com/matthewwithanm/python-markdownify", tr("HTML → Markdown"), "markdownify"),
    Credit(tr("Python-Markdown"), tr("Waylan Limberg e colaboradores"), tr("BSD-3-Clause"),
           "https://github.com/Python-Markdown/markdown", tr("Markdown → HTML"), "markdown"),
    Credit("mdformat", tr("Taneli Hukkinen"), "MIT", "https://github.com/hukkin/mdformat", tr("Perfil padronizado"),
           "mdformat"),
    Credit("ftfy", tr("Robyn Speer"), tr("Apache-2.0"), "https://github.com/rspeer/python-ftfy",
           tr("Correção de codificação (mojibake)"), "ftfy"),
    Credit(tr("Pillow"), tr("Jeffrey A. Clark e colaboradores"), "MIT-CMU", "https://python-pillow.org", tr("Imagens"), "PIL"),
    Credit(tr("AnyDoc"), tr("Firecrawl"), "MIT", "https://github.com/firecrawl/anydoc",
           tr("Office antigo (.doc/.xls/.ppt), OpenDocument e RTF"), "anydoc"),
    Credit(tr("MCP Python SDK"), tr("Anthropic e colaboradores (Model Context Protocol)"), "MIT",
           "https://github.com/modelcontextprotocol/python-sdk", tr("Servidor para assistentes de IA"), "mcp"),
    Credit(tr("Pandoc"), tr("John MacFarlane e colaboradores"), tr("GPL-2.0-or-later (programa separado)"),
           "https://pandoc.org", tr("Exportação para ~20 formatos e leitura de ODT, LaTeX, RST…"), "pypandoc"),
    Credit(tr("Tesseract OCR"), tr("Ray Smith, Google e colaboradores"), tr("Apache-2.0"),
           "https://github.com/tesseract-ocr/tesseract", tr("OCR (reconhecimento de texto)"), "pytesseract"),
    Credit(tr("Docling"), tr("IBM Research / LF AI & Data"), tr("MIT (código) · Apache-2.0, CDLA-Permissive-2.0, MIT (modelos)"),
           "https://github.com/docling-project/docling", tr("IA de análise de layout"), "docling"),
    Credit(tr("PyTorch"), tr("Meta e colaboradores"), tr("BSD-3-Clause"), "https://pytorch.org", tr("Execução dos modelos de IA"),
           "torch"),
    Credit(tr("Transformers / Hugging Face Hub"), tr("Hugging Face"), tr("Apache-2.0"), "https://github.com/huggingface",
           tr("Carregamento dos modelos"), "transformers"),
    Credit("PP-OCR (PaddleOCR), OpenCV", "Baidu PaddlePaddle; OpenCV", "Apache-2.0 / Apache-2.0",
           "https://github.com/PaddlePaddle/PaddleOCR",
           tr("OCR de letra miúda (PP-OCR latino, mantém acentos)"), "cv2"),
    Credit("SLANet-plus (PaddleOCR)", "Baidu PaddlePaddle", "Apache-2.0", "https://huggingface.co/PaddlePaddle/SLANet_plus_onnx",
           tr("Estrutura das tabelas de PDF (linhas, colunas e células mescladas)"), "cv2"),
    Credit("anonimato-ner-ptbr (pacote extra Nomes)", "inples-tech (projeto Anonimato)", "Apache-2.0",
           "https://huggingface.co/inples-tech/anonimato-ner-ptbr",
           tr("Nomes sem pista na anonimização; base BERTimbau (MIT, Souza, Nogueira e Lotufo) ajustada com o "
              "LeNER-Br (MIT, Luz de Araujo et al.); pesos convertidos para o NumPy pelo Markinho"), "numpy"),
    Credit("TraPrInq — Portuguese Handwriting 16th–19th c. (pacote extra Manuscrito)",
           "Baudry, Pedro, de Campos, Soares Fatela, Garcia; Arquivo Nacional da Torre do Tombo", "CC-BY-4.0",
           "https://zenodo.org/records/13986218",
           tr("Dados de treino do leitor de manuscrito antigo (modelo próprio do Markinho; linhas recortadas e "
              "sinais de abreviatura trocados pela letra-base no treino)"), "numpy"),
    Credit("pi-heif, libheif, libde265", "Alexander Piskun; Dirk Farin / struktur AG",
           "BSD-3-Clause / LGPL-3.0 / LGPL-3.0", "https://github.com/bigcat88/pillow_heif",
           tr("Leitura de fotos HEIC/HEIF (iPhone)"), "pi_heif"),
)

INSPIRED_BY: tuple[Credit, ...] = (
    Credit("Notepad++", "Don Ho", "—", "https://notepad-plus-plus.org",
           tr("Ideia: reconhecer a codificação do arquivo de texto (UTF-16, páginas de código do Windows, "
              "japonês, chinês…) e mostrá-la ao usuário (nada do código deles)")),
    Credit("lgpd-skills", "goul4rt", "—", "https://github.com/goul4rt/lgpd-skills",
           tr("Ideias para a anonimização: avisar o que ainda identifica a pessoa, generalizar a data de "
              "nascimento e guardar a tabela da pseudonimização à parte (nada do código ou dos textos deles)")),
    Credit(tr("OCRia-nano-1 / LiteParse"), tr("LlamaIndex"), "—", "https://huggingface.co/llamaindex/OCRia-nano-1",
           tr("Ideias: escolher o reconhecimento por escrita da linha (idioma automático do OCR) e usar o PP-OCR "
              "em vez do Tesseract onde ele lê melhor (nada do código ou dos modelos deles)")),
    Credit(tr("dots.ocr"), tr("rednote-hilab"), "—", "https://github.com/rednote-hilab/dots.ocr",
           tr("Comparação no olmOCR-bench que mostrou onde melhorar: cabeçalhos/rodapés por faixa e colunas pelos "
              "corredores entre as palavras (nada do código ou do modelo deles)")),
    Credit(tr("CLI-Anything"), tr("HKUDS (Universidade de Hong Kong)"), "—", "https://github.com/HKUDS/CLI-Anything",
           tr("Ideia do resumo em JSON no terminal (--json) para assistentes de IA, com códigos de saída fixos "
              "(nada do código deles)")),
    Credit(tr("Rato de Biblioteca"), tr("projeto Rato de Biblioteca"), "—", "https://ratodebiblioteca.com.br",
           tr("Ideia das Ferramentas de PDF: deixar o PDF escaneado pesquisável, compactar com teto de tamanho e "
              "dar nome pela ABNT NBR 6023 (nada do código deles)")),
    Credit("unslop", tr("Damir Sokolovsky (@heydamir)"), "CC-BY-4.0", "https://github.com/heydamir/unslop",
           tr("Auditoria do “visual de IA” das janelas: ícones no lugar de emojis, um selo só, menos negrito, texto "
              "como folha de papel (só as ideias; nada do código ou dos textos deles)")),
    Credit("BentoPDF", "alam00000", "AGPL-3.0", "https://github.com/alam00000/bentopdf",
           tr("Ideia da página inicial do site: selos na primeira tela, faixa de números e recursos em cartões com "
              "ícone (nada do código, dos textos ou do desenho deles)")),
    Credit("Skills for Real Engineers", "Matt Pocock", "MIT", "https://github.com/mattpocock/skills",
           tr("Ideia de uso: em bug difícil, ter antes um comando curto que reproduza o erro e só então procurar a "
              "causa (nada do código ou dos textos deles)")),
    Credit("document2markdown", "theoriginalpebkac", "MIT", "https://github.com/theoriginalpebkac/document2markdown",
           tr("Ideia de uso: sair com código de erro quando a fidelidade da conversão fica baixa, para scripts "
              "pararem (nada do código ou dos textos deles)")),
    Credit("DESIGN.md", tr("Google Labs"), "Apache-2.0", "https://github.com/google-labs-code/design.md",
           tr("Ideia de conferir automaticamente o contraste das cores dos temas da janela (mínimo 4,5:1, como no verificador deles); o cálculo é nosso (nada do código deles)")),
    Credit(tr("SoMark / OXR"), tr("SoMark (Shanghai Shoukou Technology)"), "—", "https://github.com/SoMarkAI",
           tr("Ideias de uso: selo de “funciona sem internet”, sumário clicável, texto aparecendo enquanto "
           "converte, ler imagem como tabela/código e comparar versões (nada do código ou do modelo deles)")),
    Credit("OSIRIS", "carbon-evolution", "MIT", "https://github.com/carbon-evolution/osiris",
           tr("Ideia do modelo Central da janela: menu lateral, faixa de informações no alto e rótulos em letras de "
              "mesma largura (só a ideia visual; nada do código deles)")),
    Credit("REA (Reverse Engineer Anything)", "morluto", "MIT", "https://github.com/morluto/rea",
           tr("Ideia de conferir, sem executar, quais bibliotecas do programa montado são capazes de acessar a rede (lendo as importações de cada arquivo); código nosso")),
    Credit("markitdown", tr("Microsoft"), "MIT", "https://github.com/microsoft/markitdown",
           tr("A ideia original: converter vários formatos para Markdown pensando em IA")),
    Credit(tr("Docling"), tr("IBM Research"), "MIT", "https://github.com/docling-project/docling",
           tr("Análise de layout, tabelas e o acervo de documentos usado nos nossos testes")),
    Credit(tr("Marker"), tr("Datalab"), "Apache-2.0", "https://github.com/datalab-to/marker",
           tr("Remoção de cabeçalhos/rodapés e modos de OCR (não incluído no Markinho)")),
    Credit(tr("Pandoc"), tr("John MacFarlane"), "GPL-2.0", "https://pandoc.org", tr("Conversão entre dezenas de formatos")),
    Credit(tr("PyMuPDF4LLM"), tr("Artifex"), "AGPL-3.0", "https://github.com/pymupdf/pymupdf4llm",
           tr("PDF → Markdown rápido em CPU (não incluído no Markinho)")),
    Credit(tr("Unstructured"), tr("Unstructured Technologies"), tr("Apache-2.0"), "https://github.com/Unstructured-IO/unstructured",
           tr("Divisão em pedaços (chunking) para RAG — implementação própria")),
    Credit(tr("AnyDoc"), tr("Firecrawl"), "MIT", "https://github.com/firecrawl/anydoc", tr("Modelo único de documento")),
    Credit("file2markdown", tr("file2markdown.ai"), "—", "https://www.file2markdown.ai",
           tr("Uso por assistentes de IA via MCP — aqui, sem internet")),
    Credit("book-to-skill", "virgiliojr94", "MIT", "https://github.com/virgiliojr94/book-to-skill",
           tr("Exportar um documento como skill para IA (índice + um arquivo por capítulo) — implementação própria, sem IA")),
    Credit("PhantomLint", tr("Toby Murray (Univ. de Melbourne)"), "—", "https://arxiv.org/abs/2508.17884",
           tr("Alerta de prompt injection: desenhar a página e conferir se cada palavra aparece (artigo de pesquisa; nada do código)")),
    Credit("OWASP LLM Prompt Injection Prevention Cheat Sheet", "OWASP", "CC BY-SA 4.0",
           "https://cheatsheetseries.owasp.org/cheatsheets/LLM_Prompt_Injection_Prevention_Cheat_Sheet.html",
           tr("Alerta de prompt injection: disfarces (letras embaralhadas, base64, letras de outros alfabetos) e links que levam dados para fora")),
    Credit("Calibre-Web-Automated", "crocodilestick", "GPL-3.0", "https://github.com/crocodilestick/Calibre-Web-Automated",
           tr("Ideias: pasta monitorada com subpastas e lista só do que pede conferência (nada do código ou dos textos deles)")),
)

DISCLAIMER = (
    tr("O Markinho é um projeto independente. Não é afiliado, patrocinado nem endossado pelos projetos e "
    "empresas citados; seus nomes e marcas pertencem aos respectivos donos. Os projetos listados como "
    "inspiração contribuíram com ideias — o código do Markinho foi escrito do zero, sem copiar código "
    "deles. Os componentes incluídos são usados conforme suas licenças, cujos textos acompanham o programa.")
)


def _present(module: str) -> bool:
    if not module:
        return True
    try:
        return importlib.util.find_spec(module) is not None
    except (ImportError, ValueError):
        return False


def included_here() -> list[tuple[Credit, bool]]:
    """Componentes e se estão presentes nesta instalação."""
    return [(c, _present(c.module)) for c in INCLUDED]


# --------------------------------------------------------------------------- #
# Textos completos das licenças
# --------------------------------------------------------------------------- #
_LICENSE_NAMES = ("licen", "copying", "notice", "copyright", "authors")


def _bundled_licenses_dir():
    import sys
    from pathlib import Path

    for base in (Path(getattr(sys, "_MEIPASS", "")), Path(__file__).resolve().parent.parent):
        d = base / "licenses"
        if d.is_dir():
            return d
    return None


def license_files() -> list[tuple[str, str, str]]:
    """(componente, arquivo, texto). No programa instalado vem da pasta licenses/ embutida; rodando pelo
    código-fonte, lê os arquivos de licença das bibliotecas instaladas."""
    from pathlib import Path

    out: list[tuple[str, str, str]] = []
    d = _bundled_licenses_dir()
    if d is not None:
        for f in sorted(d.rglob("*")):
            if f.is_file():
                rel = f.relative_to(d)
                comp = rel.parts[1] if rel.parts[0] == "third_party" and len(rel.parts) > 2 else rel.stem
                out.append((comp, str(rel), f.read_text(encoding="utf-8", errors="replace")))
    if any(r[1].startswith("third_party") for r in out):
        return out
    from importlib.metadata import distributions

    for dist in sorted(distributions(), key=lambda x: (x.metadata.get("Name") or "").lower()):
        for f in dist.files or []:
            name = Path(str(f)).name.lower()
            if any(k in name for k in _LICENSE_NAMES) and not name.endswith((".py", ".pyc")):
                try:
                    out.append((dist.metadata.get("Name") or "?", str(f), f.read_text(encoding="utf-8")))
                except (OSError, UnicodeDecodeError, TypeError):
                    continue
    return out
