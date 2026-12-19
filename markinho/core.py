# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 dontstopbelieve — Markinho
"""Núcleo do Markinho: registro dos conversores nativos e a função `convert`.

Fluxo de uma conversão:

    motor (Nativo/Pandoc/Docling/Marker/MarkItDown/PyMuPDF4LLM)
      → imagens viram ativos (pasta, base64 ou nenhuma)
      → descrição das imagens por IA local (opcional, Ollama)
      → texto bruto (`raw_markdown`)
      → correção de caracteres (opcional)
      → perfil de saída + frontmatter YAML  → `markdown`
"""
from __future__ import annotations

from .i18n import tr

import contextvars
import tempfile
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Callable

ConverterFunc = Callable[[Path], str]

# opções do motor nativo e destino das imagens durante uma conversão
_OPTIONS: contextvars.ContextVar[dict[str, Any]] = contextvars.ContextVar("markinho_options", default={})
_SINK: contextvars.ContextVar[Any] = contextvars.ContextVar("markinho_sink", default=None)
# avisos com página (para “revise aqui”), progresso por página e pedido de parada
_NOTES: contextvars.ContextVar[Any] = contextvars.ContextVar("markinho_notes", default=None)
_PROGRESS: contextvars.ContextVar[Any] = contextvars.ContextVar("markinho_progress", default=None)
_PARTIAL: contextvars.ContextVar[Any] = contextvars.ContextVar("markinho_partial", default=None)
_CANCEL: contextvars.ContextVar[Any] = contextvars.ContextVar("markinho_cancel", default=None)
_PAGES: contextvars.ContextVar[Any] = contextvars.ContextVar("markinho_pages", default=None)
_STATS: contextvars.ContextVar[Any] = contextvars.ContextVar("markinho_stats", default=None)

CANCELLED = tr("Conversão interrompida pelo usuário.")
# erros em que outro motor não ajudaria (senha, arquivo ausente, formato recusado, segurança);
# português e inglês, porque a mensagem vem traduzida
_NO_RETRY = ("senha", "não encontrado", "não aceita", "segurança",
             "password", "not found", "does not accept", "security")


INFO = "ℹ "        # avisos só informativos começam com este sinal (não mostram ⚠)


def warn(message: str, pages: list[int] | None = None, info: bool = False) -> None:
    """Registra um aviso da conversão atual; `pages` (1, 2…) são as páginas a revisar.
    `info=True`: só informação (ex.: “carimbos removidos”), sem o ícone de alerta."""
    notes = _NOTES.get()
    if notes is not None:
        text = (INFO if info else "") + message
        for k, (old, old_pages) in enumerate(notes):    # o mesmo aviso de várias páginas vira um só
            if old == text:
                notes[k] = (old, sorted(set(old_pages) | set(pages or [])))
                return
        notes.append((text, sorted(set(pages or []))))


def is_alert(message: str) -> bool:
    return not message.startswith(INFO)


def record_page_starts(starts: list[tuple[int, str]]) -> None:
    """Onde cada página começa no texto (página, trecho inicial) — para o original acompanhar a leitura."""
    box = _PAGES.get()
    if box is not None:
        box[:] = starts


def record_stats(**values: Any) -> None:
    """Números que só o motor sabe (páginas lidas pelo texto do arquivo, por OCR, em branco tiradas…)."""
    box = _STATS.get()
    if box is not None:
        box.update(values)


def report_partial(page: int, text: str) -> None:
    """Texto provisório de uma página já lida (prévia enquanto o resto converte)."""
    cb = _PARTIAL.get()
    if cb is not None:
        try:
            cb(page, text)
        except Exception:  # noqa: BLE001
            pass


def report_progress(done: int, total: int) -> None:
    """Progresso dentro de um arquivo (ex.: página 12 de 80)."""
    cb = _PROGRESS.get()
    if cb is not None:
        try:
            cb(done, total)
        except Exception:  # noqa: BLE001
            pass


def check_cancel() -> None:
    """Interrompe a conversão se o usuário pediu para parar."""
    ev = _CANCEL.get()
    if ev is not None and ev.is_set():
        raise ConversionError(CANCELLED, "cancelado")


class ConversionError(Exception):
    """Erro ao converter um arquivo. ``code``: código fixo do erro (errors.py), para a janela, o terminal e a IA."""

    def __init__(self, message: str = "", code: str | None = None) -> None:
        super().__init__(message)
        self._code = code

    @property
    def code(self) -> str:
        """O código dado ao criar; senão, deduzido da causa (``raise … from exc``) ou do próprio texto."""
        from .errors import UNKNOWN, code_of, guess

        if self._code:
            return self._code
        if str(self) == CANCELLED:
            return "cancelado"
        cause = code_of(self.__cause__) if self.__cause__ is not None else UNKNOWN
        return cause if cause != UNKNOWN else guess(self)


@dataclass
class ConversionResult:
    source: Path
    markdown: str                 # texto final (correções, perfil, frontmatter, imagens)
    converter: str                # ex.: "Nativo › PDF", "Pandoc", "Docling"
    seconds: float = 0.0
    raw_markdown: str = ""        # texto como saiu do motor (já com imagens como ativos)
    fix_report: Any = None        # textfix.FixReport ou None
    anon_report: Any = None       # anonymize.AnonReport ou None (anonimização desligada)
    engine: str = "native"
    assets: dict[str, bytes] = field(default_factory=dict)   # "nome_assets/imagem_001.png" -> bytes
    metadata: dict[str, Any] = field(default_factory=dict)
    warnings: list[str] = field(default_factory=list)
    review_pages: list[int] = field(default_factory=list)    # páginas a revisar (OCR fraco, sem texto…)
    page_starts: list[tuple[int, str]] = field(default_factory=list)   # (página, trecho) para rolar junto
    fix: Any = None               # FixOptions usadas
    output: Any = None            # OutputOptions usadas
    coverage: Any = None          # coverage.Coverage (quanto do texto do original está no resultado) ou None
    injection: Any = None         # injection.InjectionReport (possível manipulação da IA) ou None
    injection_decision: str | None = None   # "keep"/"strip" (o usuário autorizou) ou None (falta decidir)
    injection_ignored: set = field(default_factory=set)   # alertas que o usuário ignorou (injection.finding_key)
    struck: list = field(default_factory=list)   # riscado.Struck: trechos riscados (tachados) do original
    comments: list = field(default_factory=list)   # comentarios.Comment: comentários do original
    covered: list = field(default_factory=list)    # tarja.Covered: texto debaixo de tarja preta (PDF)
    revision_notes: list = field(default_factory=list)   # revisoes.notes: alterações controladas / versões
    confirmed: set = field(default_factory=set)    # itens que a pessoa já decidiu (decisoes.KINDS)
    watermarks: list = field(default_factory=list)   # marcas.Watermark: marca d'água do PDF
    attachments: list = field(default_factory=list)  # marcas.Attachment: anexos guardados dentro do PDF
    attachment_md: list | None = None                # anexos convertidos (só quando a pessoa escolhe converter)
    stats: dict[str, Any] = field(default_factory=dict)      # do motor: pages_text, pages_ocr, pages_blank_removed

    @property
    def title(self) -> str:
        for line in self.markdown.splitlines():
            if line.startswith("#"):
                return line.lstrip("#").strip()
        return self.source.stem


@dataclass
class _Converter:
    name: str
    extensions: tuple[str, ...]
    func: ConverterFunc


_REGISTRY: dict[str, _Converter] = {}


def register(name: str, *extensions: str):
    """Decorador para registrar um conversor nativo para uma ou mais extensões."""

    def deco(func: ConverterFunc) -> ConverterFunc:
        conv = _Converter(name, tuple(e.lower() for e in extensions), func)
        for ext in conv.extensions:
            _REGISTRY[ext] = conv
        return func

    return deco


def option(key: str, default: Any = None) -> Any:
    """Lê uma opção do motor nativo dentro de um conversor."""
    return _OPTIONS.get().get(key, default)


def _cleanup_notes(sink, md: str) -> list[str]:
    """Avisos da limpeza das imagens (informativos) e dos links disfarçados (⚠: golpe do login falso)."""
    from .safety import deceptive_links

    out = []
    n = sink.cleaned.get("meta", 0)
    if n:
        out.append(INFO + (tr("1 imagem tinha dados escondidos (localização GPS, câmera, data): retirados, sem perder "
                              "qualidade.") if n == 1 else
                           tr("{0} imagens tinham dados escondidos (localização GPS, câmera, data): retirados, sem "
                              "perder qualidade.").format(n)))
    n = sink.cleaned.get("svg", 0) + sink.cleaned.get("svg_removed", 0)
    if n:
        out.append(INFO + (tr("1 imagem SVG tinha código ou links para fora: retirados (o desenho continua).")
                           if n == 1 else
                           tr("{0} imagens SVG tinham código ou links para fora: retirados (o desenho continua).")
                           .format(n)))
    bad = deceptive_links(md)
    if bad:
        from urllib.parse import urlsplit

        text, url = bad[0]
        host = urlsplit(url).hostname or url
        msg = (tr("1 link disfarçado: o texto mostra “{0}”, mas leva a {1}. É um golpe comum (página falsa de login); "
                  "não clique sem conferir.") if len(bad) == 1 else
               tr("{2} links disfarçados: o texto mostra um site e o link leva a outro (ex.: “{0}” leva a {1}). É um "
                  "golpe comum (página falsa de login); não clique sem conferir."))
        out.append(msg.format(text[:80], host, len(bad)))
    return out


def current_sink():
    """Destino das imagens da conversão atual (`assets.AssetSink`) ou None."""
    return _SINK.get()


def supported_extensions() -> list[str]:
    """Extensões aceitas pelo motor nativo."""
    _ensure_loaded()
    return sorted(_REGISTRY)


def _ensure_loaded() -> None:
    if not _REGISTRY:
        from . import converters  # noqa: F401  (registra os conversores)


def native_name(ext: str) -> str:
    _ensure_loaded()
    conv = _REGISTRY.get(ext.lower())
    return conv.name if conv else ext


def convert_native(path: Path, opts: dict[str, Any] | None = None) -> str:
    _ensure_loaded()
    conv = _REGISTRY.get(path.suffix.lower())
    if conv is None:
        raise ConversionError(tr("Formato não suportado pelo motor nativo: '{0}'").format(path.suffix or path.name),
                              "formato_nao_suportado")
    token = _OPTIONS.set(dict(opts or {}))
    try:
        return conv.func(path)
    finally:
        _OPTIONS.reset(token)


def convert(path: str | Path, engine: str = "auto", engine_options: dict[str, Any] | None = None,
            fix: Any = None, output: Any = None, fallback: bool | None = None,
            progress: Callable[[int, int], None] | None = None, cancel: Any = None,
            partial: Callable[[int, str], None] | None = None, password: str | None = None) -> ConversionResult:
    """Converte `path` para Markdown.

    engine:          "auto" ou o id de um motor (veja `engines.ENGINES`).
    engine_options:  opções do motor (veja `engines.ENGINES[id].options`).
    fix:             `textfix.FixOptions` para corrigir caracteres, ou None.
    output:          `postprocess.OutputOptions` (imagens, frontmatter, perfil, descrição).
    fallback:        se o motor falhar, tenta os outros motores leves que leem o formato
                     (padrão: sim no modo automático).
    progress:        função (feitas, total) chamada a cada página (motor nativo).
    cancel:          `threading.Event`; quando ligado, a conversão para na próxima página.
    partial:         função (página, texto provisório) chamada a cada página lida (PDF nativo).
    password:        senha de um PDF protegido (o Markinho converte uma cópia temporária sem a proteção).
    """
    if password is not None and Path(path).suffix.lower() == ".pdf":
        return _convert_protected_pdf(path, password, engine, engine_options, fix, output, fallback, progress,
                                      cancel, partial)
    from .engines import ENGINES

    missing = None
    if engine != "auto" and engine in ENGINES and not ENGINES[engine].available()[0]:
        # motor escolhido não instalado (ex.: PyMuPDF4LLM, que não vem no Markinho): usa o melhor disponível
        missing, engine, engine_options = ENGINES[engine].name, "auto", None
    if fallback is None:
        fallback = engine == "auto"
    t_prog, t_cancel, t_part = _PROGRESS.set(progress), _CANCEL.set(cancel), _PARTIAL.set(partial)
    try:
        try:
            result = _convert_with_fallback(path, engine, engine_options, fix, output, fallback)
        except ConversionError as exc:
            result = _convert_truncated_pdf(path, exc, engine, engine_options, fix, output, fallback)
        if missing:
            result.warnings.insert(0, tr("O motor {0} não está instalado; o arquivo foi convertido com {1}. Para "
                                         "não ver mais este aviso, escolha outro motor nas configurações.")
                                   .format(missing, result.converter))
        return result
    finally:
        from .pdfreader import forget

        forget()                    # leitura do PDF guardada nesta conversão sai da memória (e o arquivo é solto)
        _PROGRESS.reset(t_prog)
        _CANCEL.reset(t_cancel)
        _PARTIAL.reset(t_part)


def _convert_truncated_pdf(path, exc, *args) -> ConversionResult:
    """PDF “danificado” que na verdade foi cortado no meio: converte as páginas inteiras que sobraram e avisa."""
    path = Path(path)
    if path.suffix.lower() != ".pdf" or exc.code != "arquivo_danificado":
        raise exc
    from .pdfrecover import recover

    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        got = recover(path, Path(tmp) / path.name)
        if got is None:
            raise exc
        copy, n = got
        try:
            result = _convert_with_fallback(copy, *args)
        except ConversionError:
            raise exc from None
    result.source = path
    if "source_sha256" in result.metadata:
        from .batch import file_hash

        result.metadata["source_sha256"] = file_hash(path)
    result.warnings.insert(0, tr("O PDF está incompleto (o arquivo foi cortado). Recuperei {0} páginas inteiras; o que "
                                 "vinha depois delas se perdeu. Baixe ou copie o arquivo de novo para ter tudo.").format(n))
    return result


def _convert_protected_pdf(path, password, *args) -> ConversionResult:
    """PDF com senha: abre com a senha que a pessoa deu, grava uma cópia sem proteção numa pasta temporária (que some
    no fim) e converte a cópia. O arquivo original não é tocado e a senha não é guardada em lugar nenhum."""
    from pypdf import PdfReader, PdfWriter

    path = Path(path)
    reader = PdfReader(str(path))
    if not reader.is_encrypted:                 # a mesma senha vale para um lote: PDF sem proteção segue normal
        return convert(path, *args)
    try:
        ok = reader.decrypt(password)
    except Exception as exc:  # noqa: BLE001
        raise ConversionError(tr("Senha incorreta."), "pdf_com_senha") from exc
    if not ok:
        raise ConversionError(tr("Senha incorreta."), "pdf_com_senha")
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        copy = Path(tmp) / path.name
        writer = PdfWriter(clone_from=reader)
        with open(copy, "wb") as fh:
            writer.write(fh)
        (engine, engine_options, fix, output, fallback, progress, cancel, partial) = args
        result = convert(copy, engine, engine_options, fix, output, fallback, progress, cancel, partial)
    result.source = path
    if "source_sha256" in result.metadata:
        from .batch import file_hash

        result.metadata["source_sha256"] = file_hash(path)
    return result


def _convert_with_fallback(path, engine, engine_options, fix, output, fallback) -> ConversionResult:
    from .engines import ENGINES, pick_engine

    try:
        return _convert_once(path, engine, engine_options, fix, output)
    except ConversionError as exc:
        msg = f"{exc} {exc.__cause__ or ''}".lower()      # a causa original (da biblioteca) também conta
        if not fallback or any(k in msg for k in _NO_RETRY) or str(exc) == CANCELLED:
            raise
        first = engine if engine != "auto" else None
        try:
            first = first or pick_engine(Path(path)).id
        except RuntimeError:
            raise exc from None
        for alt in ENGINES.values():
            if alt.id == first or alt.heavy or not alt.available()[0] or not alt.supports(Path(path)):
                continue
            try:
                r = _convert_once(path, alt.id, None, fix, output)
            except ConversionError:
                continue
            import logging

            # o detalhe técnico fica no registro (relatório de erro), não na tela
            logging.getLogger(__name__).info("%s falhou em %s: %s", first, Path(path).suffix, exc)
            r.warnings.insert(0, tr("{0} não conseguiu abrir este arquivo (talvez esteja danificado ou num formato "
                                    "pouco comum); ele foi convertido com {1}. Confira o resultado.")
                              .format(ENGINES[first].name, alt.name))
            return r
        raise


def _convert_once(path: str | Path, engine: str = "auto", engine_options: dict[str, Any] | None = None,
                  fix: Any = None, output: Any = None) -> ConversionResult:
    from .assets import AssetSink, absorb_images, html_images_to_markdown, set_alt_texts
    from .engines import pick_engine
    from .postprocess import OutputOptions, extract_metadata

    path = Path(path)
    out = output or OutputOptions()
    if path.is_dir():
        raise ConversionError(tr('{0} é uma pasta. No terminal, liste os arquivos (ex.: {0}/*.pdf); na janela, use '
                                 '“Escolher pasta”.').format(path), "arquivo_nao_encontrado")
    if not path.is_file():
        raise ConversionError(tr('Arquivo não encontrado: {0}').format(path), "arquivo_nao_encontrado")
    from .safety import UnsafeFileError, check_zip

    try:
        check_zip(path)
    except UnsafeFileError as exc:
        raise ConversionError(tr('Arquivo recusado por segurança: {0}. Ele não foi aberto.').format(exc),
                              "arquivo_recusado_seguranca") from None
    try:
        eng = pick_engine(path, engine)
    except RuntimeError as exc:
        from .errors import classify

        raise ConversionError(str(exc), classify(exc, "formato_nao_suportado")) from exc
    opts = eng.defaults()
    opts.update(engine_options or {})
    sink = AssetSink(path.stem, enabled=out.images != "none")
    start = time.perf_counter()
    warnings: list[str] = []
    with tempfile.TemporaryDirectory(prefix="markinho_") as tmp:
        opts["_extract_images"] = sink.enabled
        opts["_tmpdir"] = tmp
        notes: list[tuple[str, list[int]]] = []
        pages: list[tuple[int, str]] = []
        token = _SINK.set(sink)
        t_notes = _NOTES.set(notes)
        t_pages = _PAGES.set(pages)
        stats: dict[str, Any] = {}
        t_stats = _STATS.set(stats)
        try:
            raw = eng.convert(path, opts)
        except ImportError as exc:
            raise ConversionError(tr("Dependência ausente para o motor {0}: {1}. Instale com: {2}").format(
                eng.name, exc.name, eng.install_hint or "pip install -r requirements.txt"),
                "motor_nao_instalado") from exc
        except ConversionError:
            raise
        except Exception as exc:  # noqa: BLE001
            from .errors import classify, reason

            code = classify(exc)
            msg = tr('{0} falhou ao converter {1}: {2}').format(eng.name, path.name, reason(exc, code))
            if eng.heavy and any(k in f"{type(exc).__name__} {exc}" for k in
                                 ("403", "Proxy", "Connect", "Timeout", "resolve", "HfHub", "LocalEntryNotFound")):
                msg += (tr(' — Os modelos de IA do {0} não estão neste computador, e o Markinho não os baixa. Instale o pacote extra “IA de layout” em Ferramentas › Pacotes extras.').format(eng.name))
            raise ConversionError(msg, code) from exc
        finally:
            _SINK.reset(token)
            _NOTES.reset(t_notes)
            _PAGES.reset(t_pages)
            _STATS.reset(t_stats)
        raw = html_images_to_markdown(raw)
        if sink.enabled:
            raw = absorb_images(raw, sink, [path.parent, Path(tmp)])
    raw = normalize(raw)

    if out.describe_images and sink.files:
        from .describe import describe_all

        model = out.ollama_model
        if not model:
            from .describe import vision_models

            models = vision_models(out.ollama_url)
            model = models[0] if models else ""
        if model:
            alts, errs = describe_all(sink.files, model, out.ollama_url)
            raw = set_alt_texts(raw, alts)
            warnings += [tr('Descrição de imagens: {0}').format(e) for e in errs]
        else:
            warnings.append(tr("Descrição de imagens: Ollama não encontrado ou sem modelo de visão "
                            "(ex.: ollama pull qwen2.5vl:3b)."))

    warnings += _cleanup_notes(sink, raw)

    label = eng.name
    if eng.id == "native":
        label = tr("Nativo") + f" › {native_name(path.suffix)}"
    review = sorted({p for _, pages in notes for p in pages})
    warnings = [m for m, _ in notes] + warnings
    cov = _coverage(path, raw, opts) if getattr(out, "coverage", True) else None
    if cov is not None:
        from .coverage import summary

        warnings.append(summary(cov) if cov.alert else INFO + summary(cov))
        if cov.alert and cov.unit == "page":
            review = sorted(set(review) | set(cov.missing_pages))
    inj = _injection(path, raw) if getattr(out, "injection", True) else None
    decision = None
    if inj is not None and inj.alert:
        warnings.insert(0, inj.summary())
        review = sorted(set(review) | set(inj.pages))
        decision, ignored = _prior_decision(path, out)
    else:
        ignored = set()
    from . import comentarios, revisoes, tarja

    rev_notes = revisoes.notes(path)
    for note in rev_notes:
        if path.suffix.lower() == ".doc":                 # .doc: o excluído pode ter vindo junto — revisar
            warnings.insert(0, note)
        else:
            warnings.append(INFO + note)
    covered = tarja.find(path) if path.suffix.lower() == ".pdf" else []
    from . import marcas

    is_pdf = path.suffix.lower() == ".pdf"
    wms = marcas.watermarks(path) if is_pdf else []
    atts = marcas.attachments(path) if is_pdf and getattr(out, "attachments", "fora") != "nunca" else []
    result = ConversionResult(path, raw, label, 0.0, raw_markdown=raw, engine=eng.id, assets=dict(sink.files),
                              metadata={**extract_metadata(path), **provenance(path)}, warnings=warnings, review_pages=review,
                              page_starts=list(pages), coverage=cov, injection=inj, injection_decision=decision,
                              injection_ignored=ignored, stats=dict(stats), comments=comentarios.extract(path),
                              covered=covered, revision_notes=rev_notes, watermarks=wms, attachments=atts)
    finalize_result(result, fix, out)
    result.seconds = time.perf_counter() - start
    from .pdfreader import forget

    forget()                                   # a leitura do PDF reaproveitada nesta conversão sai da memória
    return result


def _coverage(path: Path, raw: str, opts: dict | None = None) -> Any:
    """Cobertura do texto; nunca derruba a conversão (só a parada pedida pelo usuário passa)."""
    from .coverage import check

    try:
        return check(path, raw, opts)
    except ConversionError:
        raise
    except Exception:  # noqa: BLE001
        import logging

        logging.getLogger(__name__).debug("cobertura não medida para %s", path.name, exc_info=True)
        return None


def _prior_decision(path: Path, out: Any) -> tuple[str | None, set]:
    """Decisão já tomada pelo usuário (e os alertas que ele ignorou): “tirar sempre” nas configurações ou a
    decisão lembrada para este arquivo."""
    from .injection import STRIP, remembered

    if getattr(out, "strip_hidden", False):
        return STRIP, set()
    try:
        got = remembered(path)
    except Exception:  # noqa: BLE001 - sem decisão lembrada: o usuário decide agora
        got = None
    return (got[0], set(got[1])) if got else (None, set())


def _injection(path: Path, raw: str) -> Any:
    """Alerta de prompt injection; nunca derruba a conversão."""
    from .injection import check

    try:
        return check(path, raw)
    except Exception:  # noqa: BLE001
        import logging

        logging.getLogger(__name__).debug("alerta de IA não verificado para %s", path.name, exc_info=True)
        return None


def finalize_result(result: ConversionResult, fix: Any = None, output: Any = None) -> ConversionResult:
    """(Re)gera o texto final a partir do bruto — rápido, sem reconverter o arquivo."""
    from .postprocess import OutputOptions, finalize
    from .textfix import fix_text

    result.fix = fix
    result.output = output or result.output or OutputOptions()
    text = result.raw_markdown
    if fix is None:
        result.fix_report = None
    else:
        text, result.fix_report = fix_text(text, fix)
    out, meta, hide = result.output, result.metadata, False
    # riscado (tachado): lista os trechos (para o aviso) e aplica a escolha — padrão: mantém ~~texto~~
    from . import riscado

    pdf_guess = result.source.suffix.lower() == ".pdf"          # no PDF o riscado é deduzido de um traço
    result.struck = riscado.find(text, certain=not pdf_guess, page_starts=result.page_starts)
    # tarja preta: o texto que continuava no arquivo debaixo do retângulo sai (padrão) — quem tarjou queria esconder
    from . import comentarios, tarja

    for key in ("tarja_note", "comments_note", "wm_note", "at_note"):
        prev = result.stats.pop(key, None)
        if prev in result.warnings:
            result.warnings.remove(prev)
    if result.covered:
        tmode = getattr(out, "tarja", tarja.DEFAULT)
        if tmode != "manter":
            text = tarja.strip(text, result.covered)
        note = tarja.summary(result.covered) + " — " + tarja.mode_label(tmode)
        result.warnings.append(note)
        result.stats["tarja_note"] = note
    if result.comments:
        cmode = getattr(out, "comments", comentarios.DEFAULT)
        anon = getattr(out, "anon", None)
        text = comentarios.apply(text, result.comments, cmode,
                                 with_author=not (anon is not None and getattr(anon, "metadata", False)))
        note = INFO + comentarios.summary(result.comments) + " — " + comentarios.mode_label(cmode)
        result.warnings.append(note)
        result.stats["comments_note"] = note
    from . import marcas

    if result.watermarks or result.attachments:
        at_mode = getattr(out, "attachments", "fora")
        if at_mode == "converter" and result.attachments and result.attachment_md is None:
            result.attachment_md = marcas.convert_attachments(result.attachments)
        text = marcas.apply(text, result.watermarks, getattr(out, "watermark", "aviso"),
                            result.attachment_md if at_mode == "converter" else None)
        for key, msg in (("wm_note", marcas.summary_wm(result.watermarks)),
                         ("at_note", marcas.summary_at(result.attachments))):
            if msg:
                result.warnings.append(INFO + msg)
                result.stats[key] = INFO + msg
    old_note = result.stats.pop("struck_note", None)
    if old_note in result.warnings:
        result.warnings.remove(old_note)
    if result.struck:
        mode = getattr(out, "struck", riscado.DEFAULT)
        text = riscado.apply(text, mode, getattr(out, "struck_items", None), page_starts=result.page_starts)
        note = INFO + riscado.summary(result.struck) + " — " + riscado.mode_label(mode)
        result.warnings.append(note)
        result.stats["struck_note"] = note
    if getattr(out, "strip_hidden", False) or getattr(result, "injection_decision", None) == "strip":
        from .injection import strip

        from .injection import remaining

        text = strip(text, remaining(result.injection, getattr(result, "injection_ignored", None)))
    result.anon_report = None
    anon = getattr(out, "anon", None)
    if anon is not None:
        import dataclasses

        from .anonymize import anonymize, clean_metadata, strip_image_metadata

        text, result.anon_report = anonymize(text, anon)
        if result.anon_report.list_error and result.anon_report.list_error not in result.warnings:
            result.warnings.append(result.anon_report.list_error)
        if result.anon_report.residual:
            msg = result.anon_report.residual_summary()
            if msg not in result.warnings:
                result.warnings.append(msg)
        if anon.image_metadata:
            result.assets = {k: strip_image_metadata(v) for k, v in result.assets.items()}
        if anon.remove_images:
            out = dataclasses.replace(out, images="none")
        if anon.metadata:
            meta, hide = clean_metadata(meta), True
            result.metadata = clean_metadata(result.metadata)   # pedaços para RAG e --json também sem autor/datas
    if out.images == "base64" and out.profile != "llm":
        from .postprocess import big_base64_note

        note = big_base64_note(text, result.assets)
        if note:
            result.warnings.append(INFO + note)
    result.markdown = finalize(normalize(text), out, result.assets, meta,
                               result.source, result.converter, hide_source=hide)
    return result


def provenance(path: Path) -> dict[str, Any]:
    """De onde veio o texto (para RAG): impressão digital do original, data dele e da conversão. Com isso dá para
    trocar os pedaços antigos quando o documento muda, em vez de misturar versões."""
    import datetime as dt

    from .batch import file_hash

    out: dict[str, Any] = {"converted_at": dt.datetime.now().replace(microsecond=0).isoformat()}
    try:
        out["source_sha256"] = file_hash(path)
        out["source_modified"] = dt.datetime.fromtimestamp(path.stat().st_mtime).replace(microsecond=0).isoformat()
    except OSError:
        pass
    return out


def normalize(md: str) -> str:
    """Remove espaços no fim das linhas, excesso de linhas em branco e garante
    linha em branco antes de tabelas."""
    lines = [ln.rstrip() for ln in md.replace("\r\n", "\n").replace("\r", "\n").split("\n")]
    out: list[str] = []
    blank = 0
    in_code = False
    for ln in lines:
        if ln.lstrip().startswith(("```", "~~~")):
            in_code = not in_code
        if not in_code and ln.startswith("|") and out and out[-1] and not out[-1].startswith("|"):
            out.append("")
            blank = 1
        blank = blank + 1 if not ln else 0
        if blank <= 1 or in_code:
            out.append(ln)
    return "\n".join(out).strip() + "\n"
