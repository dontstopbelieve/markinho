# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 dontstopbelieve — Markinho
"""Ferramentas de PDF: deixar pesquisável (OCR), compactar e dar nome pela ABNT NBR 6023.

Tudo roda no computador. O arquivo original nunca é alterado nem substituído: o resultado sai num arquivo novo
(`_pesquisavel`, `_compacto`) com nome livre ao lado. Só pypdf, PDFium, Pillow e Tesseract (já usados no Markinho).
Ideia das funções: o app “Rato de Biblioteca” (código nosso, nada copiado).
"""
from __future__ import annotations

import io
import json
import re
import shutil
import unicodedata
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable

from .i18n import tr

Progress = Callable[[int, int], None]

TEXT_MIN_CHARS = 25          # página com pelo menos isto de texto já é “pesquisável”: não passa pelo OCR
OCR_DPI = 300
MIN_IMAGE_PIXELS = 60_000    # imagens menores que isto (ícones, logotipos) ficam como estão

# nível → (qualidade JPEG, DPI máximo das imagens)
LEVELS: dict[str, tuple[int, int]] = {"leve": (85, 300), "medio": (70, 200), "forte": (50, 120)}
# passos extras quando há teto de tamanho e o nível escolhido não bastou
_EXTRA_STEPS = [(40, 100), (35, 80), (30, 60)]


MB = 1_000_000               # 1 MB = 1.000.000 bytes: a leitura mais segura para limite de tribunal e de e-mail


class PdfToolError(Exception):
    """Erro com mensagem pronta para a pessoa (já traduzida)."""


class SignedPdfError(PdfToolError):
    """O PDF tem assinatura digital: a assinatura da cópia deixaria de valer (o original continua válido)."""


def free_path(target: Path) -> Path:
    """Nome livre ao lado: nunca substitui um arquivo que já existe."""
    if not target.exists():
        return target
    for n in range(2, 10000):
        cand = target.with_name(f"{target.stem} ({n}){target.suffix}")
        if not cand.exists():
            return cand
    raise PdfToolError(tr("Não há nome livre para {0}.").format(target.name))


def _open_reader(path: Path, password: str | None = None):
    """Abre o PDF. A senha (se houver) só existe na memória: nunca é gravada."""
    from pypdf import PdfReader

    try:
        reader = PdfReader(str(path))
        if reader.is_encrypted:
            if not password:
                raise PdfToolError(tr("O PDF está protegido por senha. Digite a senha (ela é usada só na memória e "
                                      "nunca é gravada)."))
            if not reader.decrypt(password):
                raise PdfToolError(tr("A senha do PDF está incorreta."))
        n = len(reader.pages)
    except PdfToolError:
        raise
    except Exception as exc:  # noqa: BLE001
        raise PdfToolError(tr("Não foi possível abrir o PDF: {0}").format(exc)) from exc
    if n == 0:
        raise PdfToolError(tr("O PDF não tem páginas."))
    return reader


def _protect(writer, reader, password: str | None) -> None:
    """PDF que tinha senha continua com a mesma senha: a cópia não tira a proteção de ninguém."""
    if reader.is_encrypted and password:
        writer.encrypt(user_password=password, algorithm="AES-256")


def is_pdfa(path: str | Path, password: str | None = None) -> bool:
    """O PDF se declara PDF/A (arquivamento)? A cópia pode deixar de ser."""
    try:
        reader = _open_reader(Path(path), password)
        meta = reader.trailer["/Root"].get("/Metadata")
        return meta is not None and b"pdfaid" in meta.get_object().get_data()
    except Exception:  # noqa: BLE001
        return False


def _pdfa_note(src: Path, password: str | None) -> list[str]:
    if is_pdfa(src, password):
        return [tr("O PDF original era PDF/A: a cópia pode deixar de ser PDF/A.")]
    return []


def _check_pdf(src: Path) -> Path:
    src = Path(src)
    if not src.is_file() or src.suffix.lower() != ".pdf":
        raise PdfToolError(tr("{0} não é um arquivo PDF.").format(src.name))
    return src


def signature_count(path: str | Path, password: str | None = None) -> int:
    """Quantas assinaturas digitais o PDF tem (campos de assinatura preenchidos e certificação /DocMDP).
    Só olha a estrutura do arquivo: não confere certificado nem diz se a assinatura ainda é válida."""
    from pypdf import PdfReader

    try:
        reader = PdfReader(str(path))
        if reader.is_encrypted and not (password and reader.decrypt(password)):
            return 0
        root = reader.trailer["/Root"]
    except Exception:  # noqa: BLE001
        return 0
    count = 0
    try:
        perms = root.get("/Perms")
        if perms is not None and "/DocMDP" in perms.get_object():
            count += 1
        form = root.get("/AcroForm")
        stack = list(form.get_object().get("/Fields", [])) if form is not None else []
        seen: set[int] = set()
        while stack and len(seen) < 5000:                   # limite: arquivo hostil não prende o programa
            ref = stack.pop()
            obj = ref.get_object()
            key = getattr(ref, "idnum", id(obj))
            if key in seen:
                continue
            seen.add(key)
            if obj.get("/FT") == "/Sig":
                value = obj.get("/V")
                if value is not None and "/ByteRange" in value.get_object():
                    count += 1
            stack.extend(obj.get("/Kids", []))
    except Exception:  # noqa: BLE001
        pass
    return count


def _refuse_if_signed(src: Path, allow: bool, password: str | None = None) -> int:
    """Recusa PDF assinado (a menos que permitido). Devolve quantas assinaturas o original tem."""
    n = signature_count(src, password)
    if n and not allow:
        raise SignedPdfError(tr("O PDF tem assinatura digital: a assinatura da cópia deixaria de valer (o original "
                                "continua válido). Para gravar mesmo assim, marque “Gravar mesmo assim” (terminal: "
                                "--permitir-assinado)."))
    return n


def _unsigned_name(src: Path, suffix: str, signed: int) -> Path:
    """Nome padrão da cópia. Se o original era assinado, a cópia diz isso no nome, para ninguém a tomar pelo assinado."""
    return src.with_name(src.stem + suffix + ("_sem-assinatura" if signed else "") + ".pdf")


def _unsigned_note(signed: int) -> list[str]:
    if not signed:
        return []
    return [tr("Atenção: o original tinha assinatura digital e esta cópia NÃO a tem. Não use a cópia no lugar do "
               "documento assinado.")]


def _verify(src: Path, out: Path, min_text: float = 0.95, password: str | None = None) -> None:
    """Conferência antes de entregar: a cópia tem as mesmas páginas, do mesmo tamanho, e não perdeu texto."""
    import pypdfium2 as pdfium

    a = pdfium.PdfDocument(str(src), password=password)
    b = pdfium.PdfDocument(str(out), password=password)
    try:
        reason = ""
        if len(a) != len(b):
            reason = tr("número de páginas diferente")
        else:
            chars_a = chars_b = 0
            for i in range(len(a)):
                (wa, ha), (wb, hb) = a[i].get_size(), b[i].get_size()
                if abs(wa - wb) > 1 or abs(ha - hb) > 1:
                    reason = tr("tamanho da página {0} diferente").format(i + 1)
                    break
                chars_a += _page_chars(a[i])
                chars_b += _page_chars(b[i])
            if not reason and chars_b < chars_a * min_text:
                reason = tr("menos texto que o original")
    finally:
        a.close()
        b.close()
    if reason:
        raise PdfToolError(tr("A cópia não passou na conferência com o original ({0}). Ela foi descartada e o "
                              "original está intacto.").format(reason))


# --------------------------------------------------------------------------- #
# PDF pesquisável (OCR)
@dataclass
class SearchableReport:
    path: Path
    pages: int = 0
    ocr_pages: int = 0           # páginas lidas pelo OCR
    kept_pages: int = 0          # páginas que já tinham texto: copiadas sem mudar
    failed: list[int] = field(default_factory=list)
    notes: list[str] = field(default_factory=list)

    def summary(self) -> str:
        msg = tr("Páginas: {0}. Lidas pelo OCR: {1}. Já tinham texto: {2}.").format(self.pages, self.ocr_pages,
                                                                                 self.kept_pages)
        if self.failed:
            msg += " " + tr("Sem texto reconhecido nas páginas: {0}.").format(", ".join(map(str, self.failed)))
        return " ".join([msg, *self.notes])


def _page_chars(page) -> int:
    tp = page.get_textpage()
    try:
        return tp.count_chars()
    finally:
        tp.close()


def _workers() -> int:
    """Quantas páginas lê ao mesmo tempo: núcleos menos dois (o computador continua usável), de 1 a 8."""
    import os

    return max(1, min((os.cpu_count() or 2) - 2, 8))


def _overlay_matrix(ov_w: float, ov_h: float, box: tuple[float, float, float, float], rot: int):
    """Matriz que leva a camada de texto (desenhada na página “em pé”, como se vê) para o espaço da página original,
    que pode ter /Rotate e uma caixa de recorte que não começa em (0, 0)."""
    left, bottom, w, h = box
    dw, dh = (h, w) if rot in (90, 270) else (w, h)
    sx, sy = dw / ov_w, dh / ov_h
    if rot == 90:
        a, b, c, d, e, f = 0, sx, -sy, 0, w, 0
    elif rot == 180:
        a, b, c, d, e, f = -sx, 0, 0, -sy, w, h
    elif rot == 270:
        a, b, c, d, e, f = 0, -sx, sy, 0, 0, h
    else:
        a, b, c, d, e, f = sx, 0, 0, sy, 0, 0
    return (a, b, c, d, e + left, f + bottom)


def _text_layer(pytesseract, img, tl: str, cfg: str, timeout: int) -> bytes:
    """PDF de uma página só com o texto reconhecido, invisível (sem imagem): o Tesseract não refaz a página."""
    return pytesseract.image_to_pdf_or_hocr(img, lang=tl, extension="pdf", config=cfg + " -c textonly_pdf=1",
                                            timeout=timeout)


MAX_RENDER_SIDE = 6000       # pixels: cartaz ou mapa enorme não estoura a memória


def make_searchable(src: str | Path, dst: str | Path | None = None, lang: str = "auto",
                    progress: Progress | None = None, cancelled: Callable[[], bool] | None = None,
                    allow_signed: bool = False, password: str | None = None) -> SearchableReport:
    """Grava uma cópia do PDF com texto selecionável nas páginas escaneadas.

    A página original continua exatamente como está (nenhuma imagem é refeita): o texto reconhecido entra por cima,
    invisível. Páginas que já têm texto são copiadas sem OCR. As páginas escaneadas são lidas em paralelo."""
    import collections
    from concurrent.futures import ThreadPoolExecutor

    import pypdfium2 as pdfium
    from pypdf import PdfReader, PdfWriter
    from pypdf import Transformation

    from . import ocr

    src = _check_pdf(src)
    _open_reader(src, password)
    signed = _refuse_if_signed(src, allow_signed, password)
    cmd = ocr.tesseract_cmd()
    if not cmd:
        raise PdfToolError(tr("O Tesseract (OCR) não foi encontrado neste computador."))
    pytesseract = ocr._pytesseract()
    pytesseract.pytesseract.tesseract_cmd = cmd
    tl = ocr._tess_lang(lang)
    best = ocr.tessdata_best_dir()
    cfg = "--psm 3"
    if best and all((Path(best) / f"{x}.traineddata").is_file() for x in tl.split("+")):
        cfg += " " + ocr._tessdata_arg(best)
    out = free_path(Path(dst) if dst else _unsigned_name(src, "_pesquisavel", signed))
    _check_disk(src, out.parent)

    reader = _open_reader(src, password)
    writer = PdfWriter()
    doc = pdfium.PdfDocument(str(src), password=password)
    total = len(reader.pages)
    rep = SearchableReport(path=out, pages=total, notes=_pdfa_note(src, password) + _unsigned_note(signed))
    workers = _workers()
    window = workers * 2                      # páginas na fila ao mesmo tempo (limita a memória)
    pending: collections.deque = collections.deque()
    done = 0
    ex = ThreadPoolExecutor(max_workers=workers)

    def finish(i, rpage, fut) -> None:
        nonlocal done
        added = writer.add_page(rpage)
        if fut is None:
            rep.kept_pages += 1
        else:
            try:
                data = fut.result()
            except Exception as exc:  # noqa: BLE001
                raise PdfToolError(tr("O OCR falhou na página {0}: {1}").format(i + 1, exc)) from exc
            layer = PdfReader(io.BytesIO(data)).pages[0]
            box = rpage.cropbox
            ctm = _overlay_matrix(float(layer.mediabox.width), float(layer.mediabox.height),
                                  (float(box.left), float(box.bottom), float(box.width), float(box.height)),
                                  rpage.rotation % 360)
            added.merge_transformed_page(layer, Transformation(ctm=ctm))
            rep.ocr_pages += 1
            try:
                if not layer.extract_text().strip():
                    rep.failed.append(i + 1)
            except Exception:  # noqa: BLE001
                pass
        done += 1
        if progress:
            progress(done, total)

    def drain(limit: int) -> None:
        while pending and (len(pending) > limit or pending[0][2] is None or pending[0][2].done()):
            finish(*pending.popleft())

    try:
        for i, rpage in enumerate(reader.pages):
            if cancelled and cancelled():
                raise PdfToolError(tr("Interrompido por você. Nada foi gravado."))
            page = doc[i]
            if _page_chars(page) >= TEXT_MIN_CHARS:
                pending.append((i, rpage, None))
            else:
                w, h = page.get_size()
                scale = min(OCR_DPI / 72, MAX_RENDER_SIDE / max(w, h, 1.0))
                img = page.render(scale=scale, draw_annots=False, grayscale=True).to_pil()
                pending.append((i, rpage, ex.submit(_text_layer, pytesseract, img, tl, cfg, ocr.TESS_TIMEOUT)))
            drain(window)
        drain(0)
    finally:
        ex.shutdown(wait=False, cancel_futures=True)
        doc.close()
    tmp = out.with_name(out.name + ".parte")
    try:
        with open(tmp, "wb") as fh:
            writer.write(fh)
        if reader.is_encrypted and password:          # a proteção entra num segundo passo: cifrar durante a fusão perde texto
            from pypdf import PdfReader as _R

            w2 = PdfWriter(clone_from=_R(str(tmp)))
            _protect(w2, reader, password)
            with open(tmp, "wb") as fh:
                w2.write(fh)
        _verify(src, tmp, password=password)
        tmp.replace(out)
    finally:
        tmp.unlink(missing_ok=True)
    return rep


def _check_disk(src: Path, folder: Path, factor: float = 2.5) -> None:
    """Recusa antes de começar se a pasta de destino não tem espaço para a cópia (e a parte temporária)."""
    try:
        free = shutil.disk_usage(folder).free
    except OSError:
        return
    need = int(src.stat().st_size * factor)
    if free < need:
        raise PdfToolError(tr("Não há espaço livre suficiente na pasta de destino: precisa de uns {0} MB e há {1} MB.")
                           .format(need // 1_000_000, free // 1_000_000))


# --------------------------------------------------------------------------- #
# Compactar
MIN_GAIN = 0.10              # uma imagem só é trocada se a nova ficar pelo menos 10% menor
MIN_FILE_GAIN = 0.02         # a cópia só nasce se o arquivo inteiro ficar pelo menos 2% menor


@dataclass
class CompressReport:
    path: Path | None            # None: nada foi gravado (já estava otimizado ou já cabia no teto)
    before: int = 0
    after: int = 0
    level: str = ""
    quality: int = 0
    dpi: int = 0
    images: int = 0
    reached: bool = True         # com teto de tamanho: chegou nele?
    fits_already: bool = False   # com teto de tamanho: o original já cabia
    limit_mb: float | None = None
    grew: bool = False           # a cópia ficou maior (só quando a pessoa pediu DPI ou cinza)
    notes: list[str] = field(default_factory=list)

    def summary(self) -> str:
        from .i18n import language

        comma = language() in ("pt", "es")                 # vírgula decimal só nos idiomas que a usam
        mb = lambda n: f"{n / MB:.2f}".replace(".", ",") if comma else f"{n / MB:.2f}"  # noqa: E731
        if self.path is None:
            if self.fits_already:
                return tr("O PDF já cabe em {0} MB ({1} MB): nada foi gravado.").format(
                    f"{self.limit_mb:g}".replace(".", ",") if comma else f"{self.limit_mb:g}", mb(self.before))
            return tr("O PDF já estava otimizado ({0} MB): nada foi gravado.").format(mb(self.before))
        msg = tr("De {0} MB para {1} MB.").format(mb(self.before), mb(self.after))
        if self.grew:
            msg += " " + tr("O arquivo cresceu, porque você pediu DPI ou cinza.")
        elif not self.reached:
            msg += " " + tr("Não foi possível chegar ao tamanho pedido sem estragar o arquivo.")
        return " ".join([msg, *self.notes])


def _is_plain_image(obj) -> bool:
    """Só mexe em imagem comum: sem máscara/transparência (perderia o fundo) e que não seja preto e branco."""
    try:
        if "/SMask" in obj or "/Mask" in obj or obj.get("/ImageMask"):
            return False
        if obj.get("/BitsPerComponent", 8) == 1 and obj.get("/ColorSpace") == "/DeviceGray":
            return False
    except Exception:  # noqa: BLE001
        return False
    return True


def _raw_size(obj) -> int:
    data = getattr(obj, "_data", None)
    return len(data) if isinstance(data, (bytes, bytearray)) else 0


def _compress_pass(src: Path, dst: Path, quality: int, dpi: int, gray: bool = False,
                   password: str | None = None) -> int:
    """Uma passada: reduz as imagens ao `dpi` (nunca amplia) e recodifica em JPEG, só onde ganha ao menos 10%.
    Devolve quantas imagens mudou."""
    from PIL import Image
    from pypdf import PdfWriter

    reader = _open_reader(src, password)
    writer = PdfWriter(clone_from=reader)
    changed = 0
    for page in writer.pages:
        pw = max(float(page.mediabox.width), 1.0) / 72
        ph = max(float(page.mediabox.height), 1.0) / 72
        try:
            images = list(page.images)
        except Exception:  # noqa: BLE001
            continue
        for im in images:
            try:
                obj = im.indirect_reference.get_object()
                if not _is_plain_image(obj):
                    continue
                pil = im.image
                if pil.width * pil.height < MIN_IMAGE_PIXELS or pil.mode in ("1", "RGBA", "LA"):
                    continue
                # a imagem ocupa, no máximo, a página: o DPI real nunca é menor que este (erra para o lado seguro)
                eff = max(pil.width / pw, pil.height / ph)
                scale = min(1.0, dpi / eff) if eff > 0 else 1.0
                if scale < 1.0:
                    pil = pil.resize((max(1, round(pil.width * scale)), max(1, round(pil.height * scale))),
                                     Image.LANCZOS)
                if gray and pil.mode != "L":
                    pil = pil.convert("L")
                elif pil.mode not in ("RGB", "L"):
                    pil = pil.convert("RGB")
                trial = io.BytesIO()
                pil.save(trial, "JPEG", quality=quality)
                old = _raw_size(obj)
                if old and trial.tell() > old * (1 - MIN_GAIN):
                    continue                                     # não ganha o bastante: a imagem fica como está
                im.replace(pil, quality=quality)
                changed += 1
            except Exception:  # noqa: BLE001 — uma imagem estranha não derruba o arquivo: fica como estava
                continue
    writer.compress_identical_objects()                 # os padrões já juntam iguais e tiram objetos sem uso (6.x e 7.x)
    for page in writer.pages:
        try:
            page.compress_content_streams()
        except Exception:  # noqa: BLE001
            pass
    _protect(writer, reader, password)
    with open(dst, "wb") as fh:
        writer.write(fh)
    return changed


def compress(src: str | Path, dst: str | Path | None = None, level: str = "medio", max_mb: float | None = None,
             dpi: int | None = None, gray: bool = False, allow_signed: bool = False,
             progress: Progress | None = None, password: str | None = None) -> CompressReport:
    """Grava uma cópia menor do PDF (ou nada, se não houver o que ganhar). `level`: leve, medio ou forte.
    `max_mb`: tenta caber nesse tamanho (1 MB = 1.000.000 bytes). `dpi`: uniformiza a resolução das imagens (só
    reduz, nunca amplia). `gray`: imagens em tons de cinza. Antes de entregar, a cópia é conferida com o original."""
    src = _check_pdf(src)
    if level not in LEVELS:
        raise PdfToolError(tr("Nível de compressão desconhecido: {0}.").format(level))
    if dpi is not None and not 30 <= dpi <= 1200:
        raise PdfToolError(tr("O DPI precisa estar entre 30 e 1200."))
    if max_mb is not None and max_mb <= 0:
        raise PdfToolError(tr("O tamanho máximo precisa ser maior que zero."))
    _open_reader(src, password)
    signed = _refuse_if_signed(src, allow_signed, password)
    before = src.stat().st_size
    limit = int(max_mb * MB) if max_mb else None
    rep = CompressReport(path=None, before=before, after=before, level=level, limit_mb=max_mb,
                         notes=_pdfa_note(src, password) + _unsigned_note(signed))
    forced = dpi is not None or gray                    # a pessoa pediu uma mudança específica: entrega mesmo se crescer
    if limit is not None and before <= limit and not forced:
        rep.fits_already = True
        return rep
    out = free_path(Path(dst) if dst else _unsigned_name(src, "_compacto", signed))
    _check_disk(src, out.parent)
    q, cap = LEVELS[level]
    steps = [(q, dpi or cap)]
    if limit is not None:
        steps += [(qq, min(dd, dpi or dd)) for qq, dd in _EXTRA_STEPS if qq < q]
    smallest: Path | None = None
    smallest_size = 0
    tmps: list[Path] = []
    try:
        for n, (qq, dd) in enumerate(steps):
            if progress:
                progress(n, len(steps))
            tmp = out.with_name(f"{out.name}.parte{n}")
            tmps.append(tmp)
            changed = _compress_pass(src, tmp, qq, dd, gray, password)
            size = tmp.stat().st_size
            if smallest is None or size < smallest_size:
                smallest, smallest_size = tmp, size
                rep.quality, rep.dpi, rep.images = qq, dd, changed
            if limit is None or size <= limit:
                break
        if progress:
            progress(len(steps), len(steps))
        if smallest is None or (smallest_size > before * (1 - MIN_FILE_GAIN) and not forced):
            return rep                                  # nada a ganhar: não nasce cópia
        _verify(src, smallest, password=password)
        smallest.replace(out)
        rep.path, rep.after = out, smallest_size
        rep.grew = smallest_size >= before
        rep.reached = limit is None or rep.after <= limit
    finally:
        for t in tmps:
            t.unlink(missing_ok=True)
    return rep


# --------------------------------------------------------------------------- #
# Nome pela ABNT NBR 6023
MODELS = ("enxuto", "medio", "completo")
MAX_NAME = 150               # nomes muito longos dão erro em nuvem e no Windows
_PARTICLES = {"de", "da", "do", "das", "dos", "e", "di", "del", "van", "von"}
_SUFFIXES = {"filho", "filha", "junior", "júnior", "jr", "jr.", "neto", "neta", "sobrinho", "sobrinha"}
_BAD = re.compile(r'[<>:"/\\|?*\x00-\x1f]')


@dataclass
class Reference:
    autor: str = ""              # “Maria da Silva; João Souza” (ou já “SILVA, Maria; SOUZA, João”)
    titulo: str = ""
    ano: str = ""
    subtitulo: str = ""
    edicao: str = ""
    local: str = ""
    editora: str = ""


def _author(raw: str) -> tuple[str, str]:
    """(SOBRENOME, Nome) de um autor escrito como “Nome Sobrenome” ou “Sobrenome, Nome”."""
    raw = " ".join(raw.split())
    if not raw:
        return "", ""
    if "," in raw:
        sur, _, given = raw.partition(",")
        return sur.strip().upper(), given.strip()
    parts = raw.split()
    if len(parts) == 1:
        return parts[0].upper(), ""
    i = len(parts) - 1
    while i > 1 and parts[i].lower() in _SUFFIXES:          # “Silva Filho”, “Souza Neto”
        i -= 1
    return " ".join(parts[i:]).upper(), " ".join(parts[:i])


def _authors(raw: str) -> list[tuple[str, str]]:
    return [a for a in (_author(x) for x in re.split(r"\s*[;\n]\s*|\s+e\s+(?=[A-ZÀ-Ý])", raw or "")) if a[0]]


def _clean(text: str) -> str:
    """Tira o que a nuvem e o Windows recusam e deixa o nome legível: dois-pontos viram “ -”."""
    text = unicodedata.normalize("NFC", text)                  # o macOS às vezes entrega o acento “solto”
    text = re.sub(r":\s*", " - ", text)
    text = text.replace('"', "'")
    text = re.sub(r"[?*<>|\x00-\x1f]", "", text)
    text = _BAD.sub("-", text)                          # sobram só “/” e “\”
    text = re.sub(r"\s+", " ", text).strip(" .-")
    return text


_RESERVED = re.compile(r"^(?:CON|PRN|AUX|NUL|COM[1-9]|LPT[1-9])(?:\..*)?$|^desktop\.ini$", re.I)


def _forbidden(name: str) -> bool:
    return bool(_RESERVED.match(name)) or name.startswith("~$") or "_vti_" in name or name.lower().endswith(".lock")


def _cut(text: str, limit: int) -> str:
    if len(text) <= limit:
        return text
    cut = text[:limit - 1].rsplit(" ", 1)[0].rstrip(" ,;.-") or text[:limit - 1]
    return cut + "…"


def _year(raw: str) -> str:
    """Ano como a NBR 6023 pede: [ca. 1995] (incerto, o “?” é proibido em nome de arquivo), [199-] (década)."""
    raw = (raw or "").strip()
    if not raw:
        return "[s.d.]"
    m = re.fullmatch(r"(?:c(?:a|irca)?\.?\s*)?\[?(\d{4})\??\]?", raw, re.I)
    if m and (raw.endswith("?") or raw.lower().startswith("c") or raw.startswith("[")):
        return f"[ca. {m.group(1)}]"
    if re.fullmatch(r"\[?\d{3}-\]?", raw) or re.fullmatch(r"\[?\d{2}--\]?", raw):
        return "[" + raw.strip("[]") + "]"
    return raw


def _edition(raw: str) -> str:
    raw = (raw or "").strip()
    if not raw:
        return ""
    if re.fullmatch(r"\d{1,3}", raw):
        return f"{raw}. ed."
    return raw if "ed" in raw.lower() else f"{raw}. ed."


def _compose(ref: Reference, model: str) -> str:
    authors = _authors(ref.autor)
    year = _year(ref.ano)
    title = ref.titulo.strip() + (f": {ref.subtitulo.strip()}" if ref.subtitulo.strip() else "")
    if model == "enxuto":
        who = ""
        if authors:
            who = authors[0][0]
            if len(authors) > 1:
                who += " et al."
        head = f"{who} ({year})" if who else f"({year})"
        return f"{head} - {ref.titulo.strip()}"
    if len(authors) > 3:                                      # a ABNT lista até três; acima, o primeiro e “et al.”
        who = f"{authors[0][0]}, {authors[0][1]}".rstrip(", ") + " et al."
    else:
        who = "; ".join(f"{s}, {g}".rstrip(", ") for s, g in authors)
    parts = [who + "." if who else "", title + "."]
    if model == "medio":
        parts.append(f"{year}.")
    else:
        ed = _edition(ref.edicao)
        if ed:
            parts.append(ed)
        parts.append(f"{ref.local.strip() or '[S. l.]'}: {ref.editora.strip() or '[s. n.]'}, {year}.")
    return " ".join(p for p in parts if p)


WIN_PATH = 255               # o Explorer do Windows costuma parar em 260 no caminho inteiro (com folga)
MAX_BYTES = 255              # um nome de arquivo tem, no máximo, 255 bytes em UTF-8 (importa para o grego e o latim)


def abnt_name_info(ref: Reference, model: str = "medio", folder: str | Path | None = None,
                   max_chars: int = MAX_NAME) -> tuple[str, list[str]]:
    """(nome sem a extensão, avisos). Nada é cortado em silêncio: cada corte ou ajuste vira um aviso.
    Com `folder`, o caminho inteiro também precisa caber (limite do Windows)."""
    if model not in MODELS:
        raise PdfToolError(tr("Modelo de nome desconhecido: {0}.").format(model))
    if not ref.titulo.strip():
        raise PdfToolError(tr("Preencha pelo menos o título."))
    notes: list[str] = []
    name = _clean(_compose(ref, model))
    limit = max_chars
    if folder is not None:
        room = WIN_PATH - len(str(Path(folder))) - 1 - len(".pdf")
        if room < 20:
            raise PdfToolError(tr("O caminho da pasta já é longo demais para um nome de arquivo (limite do Windows)."))
        if room < limit:
            limit = room
            notes.append(tr("O nome foi limitado para o caminho inteiro caber no Windows ({0} caracteres).").format(WIN_PATH))
    if len(name) > limit:
        name = _cut(name, limit)
        notes.append(tr("O nome foi encurtado para {0} caracteres (termina em “…”).").format(limit))
    while len((name + ".pdf").encode("utf-8")) > MAX_BYTES:        # nome com letras acentuadas ou gregas pesa mais em bytes
        name = _cut(name, len(name) - 5)
        if "bytes" not in " ".join(notes):
            notes.append(tr("O nome foi encurtado para caber em 255 bytes."))
    if _forbidden(name):
        name = "_" + name
        notes.append(tr("O nome é reservado pelo Windows ou pela nuvem: ganhou um “_” no começo."))
    return name, notes


def abnt_name(ref: Reference, model: str = "medio") -> str:
    """Nome de arquivo (sem a extensão) na lógica da ABNT NBR 6023. Modelos: enxuto, medio, completo."""
    return abnt_name_info(ref, model)[0]


def history_path() -> Path:
    from .models import user_data_dir

    return user_data_dir() / "pdf_historico.json"


MAX_HISTORY = 1000


def _read_history() -> list[dict]:
    try:
        data = json.loads(history_path().read_text(encoding="utf-8"))
        return [e for e in data if isinstance(e, dict) and "de" in e and "para" in e] if isinstance(data, list) else []
    except (OSError, ValueError):
        return []


def _write_history(entries: list[dict]) -> None:
    path = history_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".parte")
    tmp.write_text(json.dumps(entries[-MAX_HISTORY:], ensure_ascii=False, indent=1), encoding="utf-8")
    tmp.replace(path)


def rename_by_abnt(src: str | Path, ref: Reference, model: str = "medio", move: bool = False,
                   notes: list[str] | None = None) -> Path:
    """Dá ao PDF o nome da ABNT. Por padrão grava uma CÓPIA (o original fica como está); `move` renomeia o próprio
    arquivo e anota no histórico (dá para desfazer). Nunca substitui um arquivo que já existe. Os avisos
    (nome encurtado etc.) entram em `notes`, se a lista for dada."""
    src = _check_pdf(src)
    name, found = abnt_name_info(ref, model, src.resolve().parent)
    if notes is not None:
        notes.extend(found)
    target = free_path(src.with_name(name + ".pdf"))
    if target.resolve() == src.resolve():
        return src
    if move:
        src.rename(target)
        from datetime import datetime

        _write_history([*_read_history(), {"de": str(src), "para": str(target), "em": datetime.now().isoformat(timespec="seconds")}])
    else:
        shutil.copyfile(src, target)
    return target


def undo_rename() -> tuple[Path, Path]:
    """Desfaz a última renomeação feita com `move`: devolve (nome atual desfeito, nome de volta).
    Se o arquivo mudou de lugar ou o nome antigo já está em uso, não adivinha: avisa."""
    entries = _read_history()
    if not entries:
        raise PdfToolError(tr("Não há renomeação para desfazer."))
    last = entries[-1]
    now, before = Path(last["para"]), Path(last["de"])
    if not now.exists():
        _write_history(entries[:-1])
        raise PdfToolError(tr("O arquivo {0} não está mais onde foi renomeado; nada foi desfeito.").format(now.name))
    if before.exists():
        raise PdfToolError(tr("Já existe um arquivo com o nome antigo ({0}); nada foi desfeito.").format(before.name))
    now.rename(before)
    _write_history(entries[:-1])
    return now, before


# --------------------------------------------------------------------------- #
# Perfis de compactação (nome livre; sem limites de tribunais embutidos: variam e mudam)
def profiles_path() -> Path:
    from .models import user_data_dir

    return user_data_dir() / "pdf_perfis.json"


def load_profiles() -> dict[str, dict]:
    try:
        data = json.loads(profiles_path().read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return {str(k): v for k, v in data.items() if isinstance(v, dict)} if isinstance(data, dict) else {}


def save_profile(name: str, level: str = "medio", max_mb: float | None = None, dpi: int | None = None,
                 gray: bool = False) -> None:
    name = " ".join((name or "").split())
    if not name or len(name) > 60:
        raise PdfToolError(tr("Dê ao perfil um nome de 1 a 60 caracteres."))
    if level not in LEVELS:
        raise PdfToolError(tr("Nível de compressão desconhecido: {0}.").format(level))
    profiles = load_profiles()
    profiles[name] = {"nivel": level, "teto": max_mb, "dpi": dpi, "cinza": bool(gray)}
    path = profiles_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".parte")
    tmp.write_text(json.dumps(profiles, ensure_ascii=False, indent=1), encoding="utf-8")
    tmp.replace(path)


def delete_profile(name: str) -> bool:
    profiles = load_profiles()
    if name not in profiles:
        return False
    del profiles[name]
    path = profiles_path()
    tmp = path.with_name(path.name + ".parte")
    tmp.write_text(json.dumps(profiles, ensure_ascii=False, indent=1), encoding="utf-8")
    tmp.replace(path)
    return True


# --------------------------------------------------------------------------- #
# Terminal: markinho pdf pesquisavel|compactar|nome ARQUIVO…
def _targets(files: list[str], output: str | None, suffix: str) -> list[tuple[Path, Path | None]]:
    """(entrada, saída) de cada arquivo. `-o` é um arquivo (1 entrada) ou uma pasta (várias)."""
    src = [Path(f) for f in files]
    if not output:
        return [(s, None) for s in src]
    out = Path(output)
    if len(src) == 1 and out.suffix.lower() == ".pdf":
        return [(src[0], out)]
    out.mkdir(parents=True, exist_ok=True)
    return [(s, out / (s.stem + suffix)) for s in src]


def _password(args) -> str | None:
    """Senha do PDF: pedida no terminal (não aparece na tela nem no histórico) ou, em script, de MARKINHO_PDF_SENHA."""
    import getpass
    import os

    if not getattr(args, "senha", False):
        return None
    return os.environ.get("MARKINHO_PDF_SENHA") or getpass.getpass(tr("Senha do PDF: "))


def cli(argv: list[str]) -> int:
    import argparse
    import sys

    ap = argparse.ArgumentParser(prog="markinho pdf", description=tr(
        "Ferramentas de PDF: deixa pesquisável (OCR), compacta e dá nome pela ABNT. O original nunca é alterado "
        "(salvo --mover) nem substituído."))
    sub = ap.add_subparsers(dest="acao", required=True)

    def common(sp, files: str = "+") -> None:
        sp.add_argument("arquivos", nargs=files, metavar="ARQUIVO.pdf")
        sp.add_argument("-o", "--output", help=tr("arquivo de saída (1 entrada) ou pasta (várias)"))
        sp.add_argument("--permitir-assinado", action="store_true",
                        help=tr("grava mesmo se o PDF tiver assinatura digital (a assinatura da cópia deixa de valer)"))
        sp.add_argument("--senha", action="store_true",
                        help=tr("pergunta a senha do PDF (ou usa MARKINHO_PDF_SENHA); ela nunca é gravada"))

    a = sub.add_parser("pesquisavel", help=tr("grava uma cópia do PDF escaneado com texto selecionável (OCR)"))
    common(a)
    a.add_argument("--idioma", default="auto", help=tr("idiomas do OCR, ex.: por+eng (padrão: auto)"))
    b = sub.add_parser("compactar", help=tr("grava uma cópia menor do PDF"))
    common(b, "*")
    b.add_argument("--nivel", choices=list(LEVELS), default=None, help=tr("nível de compressão (padrão: medio)"))
    b.add_argument("--teto", type=float, metavar="MB", help=tr("tenta caber neste tamanho, em MB (1 MB = 1.000.000 bytes)"))
    b.add_argument("--dpi", type=int, help=tr("uniformiza as imagens neste DPI (só reduz, nunca amplia)"))
    b.add_argument("--cinza", action="store_true", help=tr("imagens em tons de cinza"))
    b.add_argument("--perfil", help=tr("usa um perfil salvo (as opções que você escrever valem mais)"))
    b.add_argument("--salvar-perfil", metavar="NOME", help=tr("guarda estas opções com este nome e sai"))
    c = sub.add_parser("nome", help=tr("dá ao PDF o nome da ABNT NBR 6023"))
    c.add_argument("arquivo", metavar="ARQUIVO.pdf")
    c.add_argument("--autor", default="", help=tr("autores, separados por “;” (ex.: “Maria da Silva; João Souza”)"))
    c.add_argument("--titulo", required=True)
    c.add_argument("--subtitulo", default="")
    c.add_argument("--ano", default="", help=tr("ano; “1995?” vira [ca. 1995] e “199-” fica [199-]"))
    c.add_argument("--edicao", default="")
    c.add_argument("--local", default="")
    c.add_argument("--editora", default="")
    c.add_argument("--modelo", choices=list(MODELS), default="medio", help=tr("enxuto, medio ou completo (padrão: medio)"))
    c.add_argument("--mover", action="store_true", help=tr("renomeia o próprio arquivo, em vez de gravar uma cópia"))
    c.add_argument("--so-mostrar", action="store_true", help=tr("só mostra o nome, sem gravar nada"))
    sub.add_parser("desfazer", help=tr("desfaz a última renomeação feita com --mover"))
    sub.add_parser("perfis", help=tr("lista os perfis de compactação salvos"))
    args = ap.parse_args(argv)
    try:
        if args.acao == "desfazer":
            now, before = undo_rename()
            print(tr("{0} voltou a se chamar {1}.").format(now.name, before.name))
            return 0
        if args.acao == "perfis":
            for name, p in sorted(load_profiles().items()):
                print(f"{name}: --nivel {p.get('nivel')}" + (f" --teto {p['teto']}" if p.get("teto") else "")
                      + (f" --dpi {p['dpi']}" if p.get("dpi") else "") + (" --cinza" if p.get("cinza") else ""))
            return 0
        if args.acao == "nome":
            ref = Reference(args.autor, args.titulo, args.ano, args.subtitulo, args.edicao, args.local, args.editora)
            if args.so_mostrar:
                name, notes = abnt_name_info(ref, args.modelo, Path(args.arquivo).resolve().parent)
                print(name + ".pdf")
                for n in notes:
                    print("  " + n, file=sys.stderr)
                return 0
            notes: list[str] = []
            print(rename_by_abnt(args.arquivo, ref, args.modelo, move=args.mover, notes=notes))
            for n in notes:
                print("  " + n, file=sys.stderr)
            return 0
        if args.acao == "compactar":
            prof = load_profiles().get(args.perfil) if args.perfil else None
            if args.perfil and prof is None:
                raise PdfToolError(tr("Não há perfil chamado “{0}”.").format(args.perfil))
            prof = prof or {}
            level = args.nivel or prof.get("nivel") or "medio"
            teto = args.teto if args.teto is not None else prof.get("teto")
            dpi = args.dpi if args.dpi is not None else prof.get("dpi")
            gray = args.cinza or bool(prof.get("cinza"))
            if args.salvar_perfil:
                save_profile(args.salvar_perfil, level, teto, dpi, gray)
                print(tr("Perfil “{0}” salvo.").format(args.salvar_perfil))
                return 0
        if not args.arquivos:
            raise PdfToolError(tr("Diga pelo menos um arquivo PDF."))
        password = _password(args)
        code = 0
        for src, dst in _targets(args.arquivos, args.output, "_pesquisavel.pdf" if args.acao == "pesquisavel"
                                 else "_compacto.pdf"):
            try:
                if args.acao == "pesquisavel":
                    rep = make_searchable(src, dst, args.idioma, allow_signed=args.permitir_assinado, password=password)
                else:
                    rep = compress(src, dst, level, teto, dpi, gray, args.permitir_assinado, password=password)
                print(f"{rep.path or Path(src).name}\n  {rep.summary()}")
            except PdfToolError as exc:
                print(tr("erro: {0}: {1}").format(Path(src).name, exc), file=sys.stderr)
                code = 1
        return code
    except PdfToolError as exc:
        print(tr("erro: {0}").format(exc), file=sys.stderr)
        return 1
