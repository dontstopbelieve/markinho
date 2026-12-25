# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 dontstopbelieve — Markinho
"""Motores de conversão para Markdown.

* **Nativo**      – conversores próprios do Markinho (rápido, leve, sem IA; OCR opcional).
* **Pandoc**      – conversor universal; ótimo para DOCX, ODT, EPUB, LaTeX, RST, RTF…
* **Docling**     – IBM/LF AI; IA de layout: ordem de leitura, tabelas, fórmulas, OCR.
* **Marker**      – Datalab; PDF de alta precisão com OCR (Surya), equações e tabelas.
* **MarkItDown**  – Microsoft; rápido e amplo para formatos Office e HTML.
* **PyMuPDF4LLM** – Artifex; PDF → Markdown muito rápido em CPU (licença AGPL).

Os motores opcionais são detectados em tempo de execução: o Markinho só oferece o
que pode ser usado.
"""
from __future__ import annotations

from .errors import CodedError
from .i18n import tr

import importlib.util
import os
import shutil
import subprocess
import sys
import threading
from dataclasses import dataclass, field
from functools import lru_cache
from pathlib import Path
from typing import Any


@dataclass
class Option:
    key: str
    label: str
    kind: str              # "bool", "choice", "text", "int"
    default: Any
    choices: list[tuple[str, str]] = field(default_factory=list)  # (valor, rótulo)
    help: str = ""


class Engine:
    id = ""
    name = ""
    description = ""
    install_hint = ""
    license = ""
    heavy = False          # usa modelos de IA (roda um arquivo por vez)
    options: list[Option] = []

    def available(self) -> tuple[bool, str]:
        return True, ""

    def extensions(self) -> set[str]:
        return set()

    def supports(self, path: Path) -> bool:
        return path.suffix.lower() in self.extensions()

    def convert(self, path: Path, opts: dict[str, Any]) -> str:
        raise NotImplementedError

    def defaults(self) -> dict[str, Any]:
        return {o.key: o.default for o in self.options}


def _has(module: str) -> bool:
    try:
        return importlib.util.find_spec(module) is not None
    except (ImportError, ValueError):
        return False


def _subprocess_flags() -> dict:
    """No Windows, evita abrir uma janela de console a cada chamada ao Pandoc."""
    if sys.platform == "win32":
        return {"creationflags": 0x08000000}   # CREATE_NO_WINDOW
    return {}


# --------------------------------------------------------------------------- #
# Nativo
# --------------------------------------------------------------------------- #
class NativeEngine(Engine):
    id = "native"
    name = tr("Nativo")
    description = (tr("Conversores próprios: rápidos, leves e sem IA. Detecta títulos, tabelas, colunas e "
                   "código em PDFs, extrai imagens e faz OCR local de páginas escaneadas e imagens."))
    license = "MIT"
    options = [
        Option("ocr", tr("OCR (texto em imagens/escaneados)"), "choice", "auto",
               [("auto", tr("Automático: só páginas sem texto")), ("force", tr("Forçar em todas as páginas")),
                ("off", tr("Desligado"))],
               help=tr("“Forçar” refaz o texto por OCR — útil quando o texto embutido no PDF vem com "
                    "caracteres trocados.")),
        Option("ocr_backend", tr("Motor de OCR"), "choice", "auto",
               [("auto", tr("Automático")), ("tesseract", tr("Tesseract (mantém acentos)")),
                ("rapidocr", tr("PP-OCR (letra miúda, mantém acentos)")),
                ("manuscrito", tr("Manuscrito antigo em português (pacote extra)"))]),
        Option("ocr_lang", tr("Idiomas do OCR (Tesseract)"), "text", "auto", help=tr("auto (recomendado): lê em português e inglês e, se o texto for de outro idioma instalado, lê de novo nele. Já vêm: por (português) e eng (inglês); com o pacote extra “Idiomas extras do OCR”: spa, fra, "
                        "deu, rus, chi_sim, chi_sim_vert e ara. Para fixar, junte com +, por exemplo por+spa.")),
        Option("ocr_enhance", tr("OCR: melhorar a imagem antes"), "bool", True,
               help=tr("Tons de cinza, contraste automático, endireita páginas tortas e gira páginas de lado. "
                    "Ajuda em fotos de celular e cópias escuras ou tortas.")),
        Option("ocr_adaptativo", tr("OCR: testar preparos da imagem nas páginas fracas"), "bool", False,
               help=tr("Nas páginas em que a leitura ficou fraca, o Markinho lê de novo com até 3 tratamentos da imagem "
                       "(contraste local, nitidez, fundo uniformizado, preto e branco) e fica com a leitura que o próprio "
                       "OCR devolveu com mais letras confiáveis. Pode levar até 4 vezes mais tempo nessas páginas.")),
        Option("ocr_ilegivel", tr("OCR: trechos que não dá para ler"), "choice", "off",
               [("off", tr("Deixar como o leitor entendeu")), ("palavra", tr("Trocar por [não inteligível]")),
                ("comentario", tr("Manter o texto e marcar com um comentário")),
                ("reler", tr("Reler com outro preparo da imagem e marcar o que sobrar"))],
               help=tr("O que o leitor não consegue ler com confiança pode sair marcado como [não inteligível] em vez de "
                       "palavras erradas. O Markinho nunca completa nem adivinha trechos. Aparece um aviso com as páginas.")),
        Option("ocr_model", tr("OCR: modelo do Tesseract"), "choice", "fast",
               [("fast", tr("Rápido (fast)")), ("best", tr("Mais preciso (best), mais lento"))],
               help=tr("“Mais preciso” usa os modelos best quando instalados (vêm no instalador); "
                    "sem eles, usa os normais.")),
        Option("image_mode", tr("Imagens: ler como"), "choice", "auto",
               [("auto", tr("Automático (texto com títulos)")), ("text", tr("Texto corrido")),
                ("table", tr("Tabela")), ("code", tr("Código (mantém espaços)"))],
               help=tr("Para fotos e prints: diga o que a imagem contém e o OCR monta o resultado certo — "
                    "uma tabela em colunas, código com os espaços preservados ou texto simples.")),
        Option("pdf_layout", tr("PDF: análise de layout (títulos, tabelas)"), "bool", True),
        Option("pdf_columns", tr("PDF: detectar várias colunas"), "bool", True,
               help=tr("Lê cada coluna inteira antes de passar para a próxima (artigos, jornais).")),
        Option("pdf_strip_headers", tr("PDF: remover cabeçalhos/rodapés repetidos"), "bool", False,
               help=tr("Desligado (padrão), o arquivo sai completo. Ligado, tira cabeçalhos, rodapés e números de "
                    "página que se repetem — bom para levar o texto para IA ou para leitura corrida.")),
        Option("pdf_strip_stamps", tr("PDF: remover carimbos de assinatura eletrônica (PJe, SEI…)"), "bool", False,
               help=tr("Tira a faixa vertical “Assinado eletronicamente por…”, códigos verificadores e endereços de "
                    "conferência que se repetem nas margens de cada página.")),
        Option("pdf_strip_blank", tr("PDF: tirar páginas em branco"), "bool", False,
               help=tr("Tira as páginas sem texto e quase todas brancas (folhas em branco de digitalização, versos "
                    "vazios). Página com foto ou desenho fica. Desligado (padrão), todas as páginas ficam.")),
        Option("pdf_margin_top", tr("PDF: ignorar topo da página (%)"), "int", 0,
               help=tr("Corta uma faixa fixa no topo de todas as páginas (0 = não cortar).")),
        Option("pdf_margin_bottom", tr("PDF: ignorar rodapé da página (%)"), "int", 0),
        Option("pdf_page_markers", tr("PDF: marcar início de cada página"), "bool", False),
        Option("pdf_page_markers_visible", tr("PDF: marca de página também visível, como *[página N]*"), "bool", False,
               help=tr("Vale junto com “marcar início de cada página”: além do comentário invisível, escreve uma linha "
                       "legível no começo de cada página.")),
        Option("pdf_merge_tables", tr("PDF: juntar tabelas que continuam na página seguinte"), "bool", True,
               help=tr("Uma tabela longa que quebra entre páginas vira uma tabela só (sem repetir o cabeçalho), "
                       "inteira também nos pedaços para IA.")),
        Option("pdf_table_model", tr("PDF: ler a estrutura das tabelas com modelo"), "bool", True,
               help=tr("Um modelo pequeno, que roda no computador, olha só a área de cada tabela e acerta linhas, "
                       "colunas e células mescladas; o texto vem do próprio PDF. Se o resultado não for confiável, "
                       "fica a tabela lida sem o modelo.")),
        Option("tables_html", tr("Tabelas mescladas viram HTML"), "bool", True,
               help=tr("Tabelas com células mescladas (rowspan/colspan) são gravadas em HTML, que o "
                    "Markdown aceita; sem isso, as células são repetidas numa tabela simples.")),
        Option("pages", tr("Páginas (ex.: 1-3,5)"), "text", "", help=tr("Vazio = todas. Vale para PDF.")),
    ]

    def extensions(self) -> set[str]:
        from .core import supported_extensions

        return set(supported_extensions())

    def convert(self, path: Path, opts: dict[str, Any]) -> str:
        from .core import convert_native

        return convert_native(path, opts)


# --------------------------------------------------------------------------- #
# Pandoc
# --------------------------------------------------------------------------- #
PANDOC_READERS = {
    ".docx": "docx", ".odt": "odt", ".epub": "epub", ".html": "html", ".htm": "html",
    ".xhtml": "html", ".rtf": "rtf", ".tex": "latex", ".latex": "latex", ".rst": "rst",
    ".org": "org", ".textile": "textile", ".wiki": "mediawiki", ".mediawiki": "mediawiki",
    ".dbk": "docbook", ".docbook": "docbook", ".ipynb": "ipynb", ".fb2": "fb2",
    ".opml": "opml", ".csv": "csv", ".tsv": "tsv", ".typ": "typst", ".pptx": "pptx",
    ".xlsx": "xlsx", ".adoc": "asciidoc", ".asciidoc": "asciidoc", ".djot": "djot",
    ".bib": "bibtex", ".md": "markdown", ".markdown": "markdown", ".t2t": "t2t",
    ".muse": "muse", ".jira": "jira", ".pod": "pod", ".man": "man", ".1": "man",
}

MD_FLAVORS = [
    ("gfm", "GitHub (GFM)"),
    ("commonmark_x", tr("CommonMark + extensões")),
    ("markdown", "Pandoc Markdown"),
    ("markdown_strict", "Markdown original (estrito)"),
    ("markdown_mmd", "MultiMarkdown"),
]


@lru_cache(maxsize=1)
def bundled_pandoc() -> str | None:
    """O Pandoc que vem com o Markinho (pacote pypandoc_binary), achado pelo arquivo — sem executá-lo. Abrir o
    programa não roda o Pandoc: no Windows, logo depois de instalar, o antivírus examina cada programa executado
    pela primeira vez (o Pandoc tem mais de 100 MB), e isso atrasava a primeira abertura."""
    try:
        import importlib.util

        spec = importlib.util.find_spec("pypandoc")
    except (ImportError, ValueError):
        return None
    if spec is None or not spec.origin:
        return None
    exe = Path(spec.origin).parent / "files" / ("pandoc.exe" if os.name == "nt" else "pandoc")
    return str(exe) if exe.is_file() else None


@lru_cache(maxsize=1)
def pandoc_path() -> str | None:
    exe = bundled_pandoc() or shutil.which("pandoc")
    if exe:
        return exe
    try:                                   # instalação diferente: deixa o pypandoc procurar (executa o Pandoc)
        import pypandoc

        return pypandoc.get_pandoc_path() or None
    except Exception:  # noqa: BLE001
        return None


def pandoc_reads(fmt: str) -> bool:
    """O Pandoc lê este formato? O incluído (Pandoc 3) lê todos os de PANDOC_READERS, sem precisar perguntar."""
    if not pandoc_path():
        return False
    return (bundled_pandoc() is not None and fmt in PANDOC_READERS.values()) or fmt in pandoc_formats("in")


def pandoc_writes(fmt: str) -> bool:
    """O Pandoc grava este formato? O incluído grava todos os da lista de exportação, sem precisar perguntar."""
    if not pandoc_path():
        return False
    return bundled_pandoc() is not None or fmt in pandoc_formats("out")


def pandoc_version_if_known() -> str:
    """A versão, se já foi perguntada (não executa o Pandoc só para mostrar um número)."""
    return pandoc_version() if pandoc_version.cache_info().currsize else ""


@lru_cache(maxsize=4)
def pandoc_formats(kind: str) -> frozenset[str]:
    exe = pandoc_path()
    if not exe:
        return frozenset()
    flag = "--list-input-formats" if kind == "in" else "--list-output-formats"
    try:
        out = subprocess.run([exe, flag], capture_output=True, text=True, timeout=20, **_subprocess_flags()).stdout
    except (OSError, subprocess.SubprocessError):
        return frozenset()
    return frozenset(out.split())


@lru_cache(maxsize=1)
def pandoc_version() -> str:
    exe = pandoc_path()
    if not exe:
        return ""
    try:
        out = subprocess.run([exe, "--version"], capture_output=True, text=True, timeout=20,
                             **_subprocess_flags()).stdout
        return out.split("\n", 1)[0].replace("pandoc", "").strip()
    except (OSError, subprocess.SubprocessError):
        return ""


def run_pandoc(args: list[str], input_text: str | None = None, timeout: int = 300) -> str:
    exe = pandoc_path()
    if not exe:
        raise CodedError("motor_nao_instalado", tr("Pandoc não encontrado."))
    proc = subprocess.run([exe, *args], input=input_text, capture_output=True, text=True,
                          encoding="utf-8", timeout=timeout, **_subprocess_flags())
    if proc.returncode != 0:
        raise RuntimeError(proc.stderr.strip() or tr('pandoc saiu com código {0}').format(proc.returncode))
    return proc.stdout


class PandocEngine(Engine):
    id = "pandoc"
    name = "Pandoc"
    description = (tr("Conversor universal de documentos. Excelente para DOCX, ODT, EPUB, LaTeX, RST, RTF, "
                   "Jupyter e dezenas de outros formatos. Não lê PDF."))
    install_hint = tr("pip install pypandoc_binary   (já inclui o Pandoc)")
    license = tr("GPL-2.0 (programa separado)")
    options = [
        Option("flavor", tr("Dialeto Markdown"), "choice", "gfm", MD_FLAVORS),
        Option("wrap", tr("Quebra de linha"), "choice", "none",
               [("none", tr("Não quebrar")), ("auto", tr("Quebrar em 72 colunas")), ("preserve", tr("Preservar original"))]),
        Option("toc", tr("Gerar sumário"), "bool", False),
    ]

    def available(self) -> tuple[bool, str]:
        if pandoc_path():
            return True, f"Pandoc {pandoc_version_if_known()}".strip()
        from .edition import upgrade_hint

        return False, upgrade_hint("pandoc") or tr("Pandoc não encontrado.")

    def extensions(self) -> set[str]:
        return {ext for ext, fmt in PANDOC_READERS.items() if pandoc_reads(fmt)}

    def convert(self, path: Path, opts: dict[str, Any]) -> str:
        reader = PANDOC_READERS[path.suffix.lower()]
        flavor = opts.get("flavor", "gfm")
        # --sandbox: o documento não lê outros arquivos do computador (\\input do LaTeX, include do RST/Org…)
        args = [str(path), "-f", reader, "-t", flavor, f"--wrap={opts.get('wrap', 'none')}", "--sandbox"]
        if opts.get("toc"):
            args += ["--toc", "-s"]
        if opts.get("_extract_images") and opts.get("_tmpdir"):
            # as imagens vão para uma pasta temporária; o núcleo as transforma em ativos
            args.append(f"--extract-media={opts['_tmpdir']}")
        return run_pandoc(args)


# --------------------------------------------------------------------------- #
# Docling
# --------------------------------------------------------------------------- #
def docling_layers(opts: dict) -> dict:
    """Arquivo completo por padrão: o Docling guarda cabeçalho e rodapé à parte (“furniture”) e só os exporta
    se pedirmos. Com a limpeza ligada, fica só o corpo (o jeito do próprio Docling)."""
    if opts.get("pdf_strip_headers", False):
        return {}
    try:
        from docling_core.types.doc import ContentLayer
    except ImportError:
        return {}
    return {"included_content_layers": {ContentLayer.BODY, ContentLayer.FURNITURE}}


class _TameSubprocess:
    """``subprocess`` para o Tesseract do Docling: uma linha de execução (vários Tesseracts juntos com OpenMP
    disputavam o processador e não terminavam nunca) e tempo máximo por imagem; estourou = o Docling pula aquele
    trecho, como faz quando o Tesseract falha, em vez de travar o documento."""

    def __getattr__(self, name: str):
        return getattr(subprocess, name)

    @staticmethod
    def run(*args, **kwargs):
        from .ocr import TESS_TIMEOUT, TESSERACT_ENV

        kwargs.setdefault("env", dict(TESSERACT_ENV))
        kwargs.setdefault("timeout", TESS_TIMEOUT)
        try:
            return subprocess.run(*args, **kwargs)
        except subprocess.TimeoutExpired as exc:
            raise subprocess.CalledProcessError(-9, exc.cmd, stderr=b"timeout") from exc


def tame_docling_tesseract() -> bool:
    """Liga o :class:`_TameSubprocess` no módulo do Docling que chama o Tesseract. Devolve se conseguiu."""
    try:
        from docling.models.stages.ocr import tesseract_ocr_cli_model as mod
    except Exception:  # noqa: BLE001  - outra versão do Docling
        try:
            from docling.models import tesseract_ocr_cli_model as mod
        except Exception:  # noqa: BLE001
            return False
    if not isinstance(getattr(mod, "subprocess", None), _TameSubprocess):
        mod.subprocess = _TameSubprocess()
    return True


class DoclingEngine(Engine):
    id = "docling"
    name = "Docling"
    description = (tr("IA de análise de layout (IBM / LF AI & Data). Ordem de leitura, tabelas complexas, "
                   "fórmulas, código e OCR para PDFs escaneados e imagens. Mais lento; baixa modelos na 1ª vez."))
    install_hint = "pip install docling"
    license = "MIT"
    heavy = True
    options = [
        Option("ocr", tr("OCR (texto em imagens/escaneados)"), "bool", True),
        Option("force_ocr", tr("Forçar OCR em todas as páginas"), "bool", False,
               help=tr("Ignora o texto embutido no PDF e reconhece tudo por OCR — útil quando o "
                    "texto do PDF tem caracteres trocados.")),
        Option("ocr_lang", tr("Idiomas do OCR (EasyOCR)"), "text", "pt,en",
               help=tr("Códigos separados por vírgula. Só vale quando o OCR do Docling é o EasyOCR.")),
        Option("tables", tr("Estrutura de tabelas (TableFormer)"), "bool", True),
        Option("table_accurate", tr("Tabelas: modo preciso"), "bool", True),
        Option("formulas", tr("Reconhecer fórmulas (LaTeX)"), "bool", False),
        Option("code", tr("Reconhecer blocos de código"), "bool", False),
        Option("pdf_chart_text", tr("PDF: texto dos gráficos"), "bool", True,
               help=tr("Números, datas e rótulos que o PDF guarda dentro de gráficos e diagramas entram logo depois "
                       "da imagem. Só a área da figura é lida, sem OCR.")),
        Option("toc_as_text", tr("Sumário em linhas, não em tabela"), "bool", True,
               help=tr("Quando o sumário do documento vira tabela, ele volta a ser linhas de texto, como no "
                       "original.")),
        Option("pdf_strip_headers", tr("PDF: remover cabeçalhos/rodapés repetidos"), "bool", False,
               help=tr("Desligado (padrão), o arquivo sai completo. Ligado, tira cabeçalhos, rodapés e números de "
                    "página que se repetem — bom para levar o texto para IA ou para leitura corrida.")),
    ]
    _cache: dict[tuple, Any] = {}
    _lock = threading.Lock()

    FALLBACK_EXTS = {".pdf", ".docx", ".pptx", ".xlsx", ".html", ".htm", ".xhtml", ".md", ".csv", ".png",
                     ".jpg", ".jpeg", ".tif", ".tiff", ".bmp", ".webp", ".adoc", ".asciidoc"}

    def available(self) -> tuple[bool, str]:
        if _has("docling"):
            from .packs import PACKS_BY_ID, installed

            if not installed(PACKS_BY_ID["layout"]):      # código no instalador; modelos no pacote IA de layout
                return False, tr("Faltam os modelos do Docling: instale o pacote extra “IA de layout” em "
                                 "Ferramentas › Pacotes extras.")
            try:
                from importlib.metadata import version

                return True, f"Docling {version('docling')}"
            except Exception:  # noqa: BLE001
                return True, tr("Docling instalado")
        from .edition import upgrade_hint

        return False, upgrade_hint("docling") or tr("Docling não está instalado.")

    _exts: set[str] | None = None

    def extensions(self) -> set[str]:
        """Extensões lidas da versão instalada do Docling (cada versão aceita formatos novos).

        Importar o Docling leva segundos; por isso a lista exata só é lida quando ele já
        foi carregado (após a 1ª conversão). Antes disso, vale uma lista conservadora."""
        if DoclingEngine._exts is None and "docling.datamodel.base_models" in sys.modules:
            try:
                from docling.datamodel.base_models import FormatToExtensions

                DoclingEngine._exts = {"." + e.lower().lstrip(".") for lst in FormatToExtensions.values()
                                       for e in lst} or None
            except Exception:  # noqa: BLE001
                pass
        return DoclingEngine._exts or set(self.FALLBACK_EXTS)

    def _converter(self, opts: dict[str, Any]):
        from docling.datamodel.base_models import InputFormat
        from docling.datamodel.pipeline_options import PdfPipelineOptions, TableFormerMode
        from docling.document_converter import DocumentConverter, ImageFormatOption, PdfFormatOption

        from .safety import onnx_no_telemetry

        onnx_no_telemetry()                        # o Docling pode usar o ONNX Runtime (OCR, modelos)
        key = tuple(sorted((k, str(v)) for k, v in opts.items() if not k.startswith("_tmp")))
        with self._lock:
            if key in self._cache:
                return self._cache[key]
            po = PdfPipelineOptions()
            from .models import docling_artifacts

            local = docling_artifacts()
            if local is None:
                # sem os modelos no computador o Docling iria buscá-los na internet: o Markinho não deixa
                raise RuntimeError(tr("Faltam os modelos do Docling: instale o pacote extra “IA de layout” em "
                                      "Ferramentas › Pacotes extras."))
            po.artifacts_path = str(local)          # modelos embutidos ou de pacote oficial: funciona offline
            if hasattr(po, "enable_remote_services"):
                po.enable_remote_services = False   # nunca usar serviços remotos (APIs de IA na nuvem)
            po.do_ocr = bool(opts.get("ocr", True))
            po.do_table_structure = bool(opts.get("tables", True))
            if po.do_table_structure:
                po.table_structure_options.mode = (
                    TableFormerMode.ACCURATE if opts.get("table_accurate", True) else TableFormerMode.FAST)
            want_formulas = bool(opts.get("formulas"))
            want_code = bool(opts.get("code"))
            if (want_formulas or want_code) and local is not None and not any(local.glob("*CodeFormula*")):
                # o modelo de fórmulas (~600 MB) é outro pacote extra: segue sem ele e avisa
                from .core import warn

                warn(tr("O pacote extra “Fórmulas e código” não está instalado: as fórmulas e o código saem como "
                        "texto comum. Para instalar: Ferramentas › Pacotes extras."))
                want_formulas = want_code = False
            po.do_formula_enrichment = want_formulas
            po.do_code_enrichment = want_code
            if opts.get("_extract_images"):
                po.generate_picture_images = True
                po.images_scale = 2.0
            # OCR: só o mesmo Tesseract do Markinho (mantém acentos, não baixa nada). Sem ele, o Docling cairia no
            # RapidOCR/EasyOCR, que baixam modelos da internet: aí fica sem OCR
            from .ocr import tesseract_cmd, tesseract_languages

            cmd = tesseract_cmd()
            if not cmd and po.do_ocr:
                po.do_ocr = False
            if cmd and po.do_ocr:
                try:
                    from docling.datamodel.pipeline_options import TesseractCliOcrOptions

                    have = set(tesseract_languages())
                    langs = [x for x in ("por", "eng") if x in have] or ["eng"]
                    po.ocr_options = TesseractCliOcrOptions(lang=langs, tesseract_cmd=cmd)
                    tame_docling_tesseract()
                except Exception:  # noqa: BLE001  - versão do Docling sem essa opção
                    pass
            if hasattr(po.ocr_options, "force_full_page_ocr"):
                po.ocr_options.force_full_page_ocr = bool(opts.get("force_ocr"))
            conv = DocumentConverter(format_options={
                InputFormat.PDF: PdfFormatOption(pipeline_options=po),
                InputFormat.IMAGE: ImageFormatOption(pipeline_options=po),
            })
            self._cache.clear()
            self._cache[key] = conv
            return conv

    def convert(self, path: Path, opts: dict[str, Any]) -> str:
        result = self._converter(opts).convert(str(path))
        doc = result.document
        math = False
        if path.suffix.lower() == ".pdf" and opts.get("pdf_math", True):
            # fórmulas no meio do texto: o Docling deixa como texto comum; as fontes de matemática do PDF dizem
            # onde estão (o mesmo reconhecedor do motor nativo). Também preenche as destacadas sem leitura.
            try:
                from .pdfmath import enrich_docling

                math = enrich_docling(doc, path) > 0
            except Exception:  # noqa: BLE001  - PDF que o pdfplumber não abre: fica o resultado do Docling
                math = False
        try:
            from docling_core.types.doc import ImageRefMode

            mode = ImageRefMode.EMBEDDED if opts.get("_extract_images") else ImageRefMode.PLACEHOLDER
            md = doc.export_to_markdown(image_mode=mode, **docling_layers(opts))
        except Exception:  # noqa: BLE001
            md = doc.export_to_markdown()
        if path.suffix.lower() == ".pdf" and opts.get("pdf_chart_text", True):
            # gráficos e diagramas: o texto que o PDF guarda dentro da figura (eixos, valores, rótulos) vem logo
            # depois da imagem; só a área da figura é lida, sem OCR nem modelo novo
            try:
                from .figtext import insert_after_images, picture_texts

                md = insert_after_images(md, picture_texts(doc, path, docling_layers(opts).get(
                    "included_content_layers")))
            except Exception:  # noqa: BLE001  - fica o resultado do Docling
                pass
        if opts.get("toc_as_text", True):
            try:
                from .figtext import toc_tables_to_lines

                md = toc_tables_to_lines(md)
            except Exception:  # noqa: BLE001  - fica o resultado do Docling
                pass
        if math:
            from .pdfmath import unescape_math

            md = unescape_math(md)
        return md


# --------------------------------------------------------------------------- #
# Marker
# --------------------------------------------------------------------------- #
class MarkerEngine(Engine):
    id = "marker"
    name = "Marker"
    description = (tr("PDF → Markdown de alta precisão (Datalab). OCR com Surya, equações em LaTeX, "
                   "tabelas, remoção de cabeçalhos/rodapés. Melhor com GPU; baixa modelos na 1ª vez."))
    install_hint = tr("pip install marker-pdf      (outros formatos: pip install marker-pdf[full])")
    license = tr("Apache-2.0 (código) + licença própria dos modelos (restrição comercial)")
    heavy = True
    options = [
        Option("force_ocr", tr("Forçar OCR em todas as páginas"), "bool", False,
               help=tr("Refaz todo o texto por OCR. Use quando o texto do PDF vem com caracteres trocados.")),
        Option("disable_ocr", tr("Desativar OCR (só texto embutido)"), "bool", False),
        Option("strip_existing_ocr", tr("Descartar OCR antigo do PDF e refazer"), "bool", False),
        Option("paginate_output", tr("Separar páginas no resultado"), "bool", False),
        Option("keep_headers_footers", tr("Manter cabeçalhos e rodapés"), "bool", False),
        Option("page_range", tr("Páginas (ex.: 0,5-10)"), "text", "", help=tr("Numeração começa em 0.")),
        Option("use_llm", tr("Melhorar com LLM"), "bool", False,
               help=tr("Usa um LLM para tabelas e matemática. Para não usar a internet, configure o "
                    "Ollama conforme a documentação do Marker.")),
    ]
    _models = None
    _lock = threading.Lock()

    EXTS_PDF = {".pdf", ".png", ".jpg", ".jpeg", ".tif", ".tiff", ".bmp", ".webp", ".gif"}
    EXTS_FULL = {".docx", ".pptx", ".xlsx", ".html", ".htm", ".epub", ".odt", ".ods", ".odp"}

    def available(self) -> tuple[bool, str]:
        if _has("marker"):
            return True, tr("Marker instalado")
        return False, tr("Marker não está instalado (não incluído no Markinho: os modelos têm restrição de uso comercial).")

    def extensions(self) -> set[str]:
        return self.EXTS_PDF | self.EXTS_FULL

    def convert(self, path: Path, opts: dict[str, Any]) -> str:
        from marker.converters.pdf import PdfConverter
        from marker.models import create_model_dict
        from marker.output import text_from_rendered

        with self._lock:
            if MarkerEngine._models is None:
                MarkerEngine._models = create_model_dict()
        config: dict[str, Any] = {"output_format": "markdown"}
        for key in ("force_ocr", "disable_ocr", "strip_existing_ocr", "paginate_output",
                    "keep_headers_footers", "use_llm"):
            if opts.get(key):
                config[key] = True
        if not opts.get("_extract_images"):
            config["disable_image_extraction"] = True
        if str(opts.get("page_range", "")).strip():
            config["page_range"] = str(opts["page_range"]).strip()
        try:
            from marker.config.parser import ConfigParser

            parser = ConfigParser(config)
            converter = PdfConverter(config=parser.generate_config_dict(), artifact_dict=MarkerEngine._models,
                                     processor_list=parser.get_processors(), renderer=parser.get_renderer(),
                                     llm_service=parser.get_llm_service() if config.get("use_llm") else None)
        except Exception:  # noqa: BLE001  - API mais simples (versões antigas/novas)
            converter = PdfConverter(artifact_dict=MarkerEngine._models, config=config)
        rendered = converter(str(path))
        text, _, images = text_from_rendered(rendered)
        tmp = opts.get("_tmpdir")
        if images and tmp:
            # o Marker devolve as imagens à parte (nome -> PIL); grava para o núcleo absorver
            for name, img in images.items():
                try:
                    img.save(Path(tmp) / name)
                except Exception:  # noqa: BLE001
                    pass
        return text


# --------------------------------------------------------------------------- #
# MarkItDown (Microsoft)
# --------------------------------------------------------------------------- #
class MarkItDownEngine(Engine):
    id = "markitdown"
    name = "MarkItDown"
    description = (tr("Conversor da Microsoft, rápido e com suporte amplo a Office (DOCX, XLSX, PPTX), HTML, "
                   "PDF simples, Outlook (.msg), EPUB, CSV, JSON, XML e ZIP. Sem IA."))
    install_hint = "pip install markitdown[all]"
    license = "MIT"
    EXTS = {".docx", ".xlsx", ".xls", ".pptx", ".pdf", ".html", ".htm", ".csv", ".json", ".xml", ".zip",
            ".epub", ".msg", ".ipynb", ".txt", ".md", ".rss", ".atom"}

    def available(self) -> tuple[bool, str]:
        if _has("markitdown"):
            try:
                from importlib.metadata import version

                return True, f"MarkItDown {version('markitdown')}"
            except Exception:  # noqa: BLE001
                return True, "MarkItDown instalado"
        from .edition import upgrade_hint

        return False, upgrade_hint("markitdown") or tr("MarkItDown não está instalado.")

    def extensions(self) -> set[str]:
        return self.EXTS

    def convert(self, path: Path, opts: dict[str, Any]) -> str:
        from .safety import onnx_no_telemetry

        onnx_no_telemetry()                        # instalado à parte: o Magika dele usa o ONNX Runtime
        from markitdown import MarkItDown

        md = MarkItDown(enable_plugins=False)
        try:
            result = md.convert(str(path), keep_data_uris=bool(opts.get("_extract_images")))
        except TypeError:   # versões sem keep_data_uris
            result = md.convert(str(path))
        return result.text_content or ""


# --------------------------------------------------------------------------- #
# PyMuPDF4LLM (Artifex)
# --------------------------------------------------------------------------- #
class PyMuPDF4LLMEngine(Engine):
    id = "pymupdf4llm"
    name = "PyMuPDF4LLM"
    description = (tr("PDF → Markdown muito rápido em CPU, sem modelos pesados: títulos por fonte, tabelas, "
                   "colunas e imagens. Atenção: licença AGPL-3.0 (uso comercial fechado exige licença)."))
    install_hint = "pip install pymupdf4llm"
    license = "AGPL-3.0"
    options = [
        Option("pages", tr("Páginas (ex.: 1-3,5)"), "text", ""),
        Option("page_chunks_markers", tr("Marcar início de cada página"), "bool", False),
    ]
    EXTS = {".pdf", ".xps", ".epub", ".mobi", ".fb2", ".cbz", ".svg"}

    def available(self) -> tuple[bool, str]:
        if _has("pymupdf4llm"):
            return True, "PyMuPDF4LLM instalado"
        return False, tr("PyMuPDF4LLM não está instalado (não incluído no Markinho: licença AGPL).")

    def extensions(self) -> set[str]:
        return self.EXTS

    def convert(self, path: Path, opts: dict[str, Any]) -> str:
        import pymupdf4llm

        kwargs: dict[str, Any] = {"show_progress": False}
        spec = str(opts.get("pages", "")).strip()
        if spec:
            import pymupdf

            from .pdf import parse_pages

            with pymupdf.open(str(path)) as doc:
                kwargs["pages"] = parse_pages(spec, doc.page_count)
        if opts.get("_extract_images") and opts.get("_tmpdir"):
            kwargs.update(write_images=True, image_path=opts["_tmpdir"])
        import contextlib
        import io

        with contextlib.redirect_stdout(io.StringIO()):   # a biblioteca imprime diagnósticos
            if opts.get("page_chunks_markers"):
                chunks = pymupdf4llm.to_markdown(str(path), page_chunks=True, **kwargs)
                return "\n\n".join(f"<!-- Página {c['metadata'].get('page', i + 1)} -->\n\n{c['text']}"
                                   for i, c in enumerate(chunks))
            return pymupdf4llm.to_markdown(str(path), **kwargs)


# --------------------------------------------------------------------------- #
# AnyDoc (Firecrawl)
# --------------------------------------------------------------------------- #
class AnyDocEngine(Engine):
    id = "anydoc"
    name = "AnyDoc"
    description = (tr("Conversor em Rust (Firecrawl), muito rápido. Lê Word/Excel/PowerPoint antigos (.doc, .xls, "
                   ".ppt), OpenDocument (.odt/.ods/.odp), RTF, EPUB, além de DOCX/XLSX/PPTX e PDF com texto. "
                   "Notas de rodapé, equações e notas do apresentador. Roda no seu computador (o OCR hospedado nunca é usado)."))
    install_hint = "pip install firecrawl-anydoc"
    license = "MIT"
    options = [
        Option("tables_html", tr("Tabelas mescladas viram HTML"), "bool", True),
    ]

    def available(self) -> tuple[bool, str]:
        if _has("anydoc"):
            from .anydoc_engine import version

            return True, f"AnyDoc {version()}".strip()
        return False, tr("AnyDoc não está instalado.")

    def extensions(self) -> set[str]:
        from .anydoc_engine import EXTENSIONS

        return set(EXTENSIONS)

    def convert(self, path: Path, opts: dict[str, Any]) -> str:
        from .anydoc_engine import convert
        from .core import current_sink

        try:
            return convert(path, opts, current_sink())
        except Exception as exc:  # noqa: BLE001
            if type(exc).__name__ == "NeedsOcrError":
                raise CodedError("pdf_escaneado", tr("o PDF não tem texto (é escaneado). Use o motor Nativo, que faz "
                                                     "OCR local, ou o Docling.")) from exc
            if type(exc).__name__ == "EncryptedError":
                raise CodedError("pdf_com_senha", tr("o arquivo está protegido por senha.")) from exc
            raise


# --------------------------------------------------------------------------- #
# Registro
# --------------------------------------------------------------------------- #
ENGINES: dict[str, Engine] = {e.id: e for e in (
    NativeEngine(), AnyDocEngine(), PandocEngine(), DoclingEngine(), MarkerEngine(), MarkItDownEngine(),
    PyMuPDF4LLMEngine())}

AUTO = "auto"
# ordem de preferência do modo automático (sem IA por padrão: é mais rápido)
_AUTO_ORDER = ["native", "anydoc", "pandoc", "markitdown", "docling", "marker", "pymupdf4llm"]
# formatos que o motor nativo não lê: o AnyDoc (rápido, leve) vem primeiro; sem ele, o Pandoc
_ANYDOC_FIRST = {".doc", ".docm", ".dot", ".dotx", ".ppt", ".pps", ".pot", ".pptm", ".ppsx", ".ppsm",
                 ".xlsb", ".odt", ".ods", ".odp", ".rtf"}
_AUTO_PREFER = {".tex": "pandoc", ".latex": "pandoc", ".ipynb": "pandoc", ".msg": "markitdown",
                **{e: "anydoc" for e in _ANYDOC_FIRST}}
_IMAGE_EXTS = {".png", ".jpg", ".jpeg", ".tif", ".tiff", ".bmp", ".webp", ".gif", ".heic", ".heif"}


def available_engines() -> list[Engine]:
    return [e for e in ENGINES.values() if e.available()[0]]


def pick_engine(path: Path, engine_id: str = AUTO) -> Engine:
    """Escolhe o motor para o arquivo. Em modo automático, usa o melhor disponível que suporta a extensão."""
    ext = path.suffix.lower()
    if engine_id != AUTO:
        eng = ENGINES[engine_id]
        ok, why = eng.available()
        if not ok:
            raise CodedError("motor_nao_instalado", tr('{0}: {1} Instale com: {2}').format(eng.name, why, eng.install_hint))
        if not eng.supports(path):
            raise CodedError("formato_nao_suportado", tr("O motor {0} não aceita arquivos '{1}'.").format(eng.name, ext))
        return eng
    order = list(_AUTO_ORDER)
    pref = _AUTO_PREFER.get(ext)
    if ext in _IMAGE_EXTS:
        from .ocr import available_backends

        # imagem: OCR leve se houver; senão, Docling (que traz OCR próprio)
        pref = "native" if available_backends() else "docling"
    if pref:
        order.remove(pref)
        order.insert(0, pref)
    for eid in order:
        eng = ENGINES[eid]
        if eng.available()[0] and eng.supports(path):
            return eng
    raise CodedError("formato_nao_suportado",
                     tr("Nenhum motor disponível converte arquivos '{0}'.").format(ext or path.name))


def all_input_extensions() -> list[str]:
    exts: set[str] = set()
    for e in available_engines():
        exts |= e.extensions()
    return sorted(exts)

