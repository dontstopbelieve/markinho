# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 dontstopbelieve — Markinho
"""Ferramentas de PDF: deixar pesquisável (OCR), compactar e dar nome pela ABNT NBR 6023.

Tudo roda no computador. O arquivo original nunca é alterado nem substituído: o resultado sai num arquivo novo
(`_pesquisavel`, `_compacto`) com nome livre ao lado. Só pypdf, PDFium, Pillow e Tesseract (já usados no Markinho).
Ideia das funções: o app “Rato de Biblioteca” (código nosso, nada copiado).
"""
from __future__ import annotations

import io
import re
import shutil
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


class PdfToolError(Exception):
    """Erro com mensagem pronta para a pessoa (já traduzida)."""


def free_path(target: Path) -> Path:
    """Nome livre ao lado: nunca substitui um arquivo que já existe."""
    if not target.exists():
        return target
    for n in range(2, 10000):
        cand = target.with_name(f"{target.stem} ({n}){target.suffix}")
        if not cand.exists():
            return cand
    raise PdfToolError(tr("Não há nome livre para {0}.").format(target.name))


def _open_reader(path: Path):
    from pypdf import PdfReader

    try:
        reader = PdfReader(str(path))
        if reader.is_encrypted:
            raise PdfToolError(tr("O PDF está protegido por senha. Tire a senha antes de usar esta ferramenta."))
        n = len(reader.pages)
    except PdfToolError:
        raise
    except Exception as exc:  # noqa: BLE001
        raise PdfToolError(tr("Não foi possível abrir o PDF: {0}").format(exc)) from exc
    if n == 0:
        raise PdfToolError(tr("O PDF não tem páginas."))
    return reader


def _check_pdf(src: Path) -> Path:
    src = Path(src)
    if not src.is_file() or src.suffix.lower() != ".pdf":
        raise PdfToolError(tr("{0} não é um arquivo PDF.").format(src.name))
    return src


# --------------------------------------------------------------------------- #
# PDF pesquisável (OCR)
@dataclass
class SearchableReport:
    path: Path
    pages: int = 0
    ocr_pages: int = 0           # páginas lidas pelo OCR
    kept_pages: int = 0          # páginas que já tinham texto: copiadas sem mudar
    failed: list[int] = field(default_factory=list)

    def summary(self) -> str:
        msg = tr("Páginas: {0}. Lidas pelo OCR: {1}. Já tinham texto: {2}.").format(self.pages, self.ocr_pages,
                                                                                 self.kept_pages)
        if self.failed:
            msg += " " + tr("Sem texto reconhecido nas páginas: {0}.").format(", ".join(map(str, self.failed)))
        return msg


def _page_chars(page) -> int:
    tp = page.get_textpage()
    try:
        return tp.count_chars()
    finally:
        tp.close()


def make_searchable(src: str | Path, dst: str | Path | None = None, lang: str = "auto",
                    progress: Progress | None = None, cancelled: Callable[[], bool] | None = None) -> SearchableReport:
    """Grava uma cópia do PDF com texto selecionável nas páginas escaneadas (as que já têm texto ficam iguais)."""
    import pypdfium2 as pdfium
    from pypdf import PdfReader, PdfWriter

    from . import ocr

    src = _check_pdf(src)
    _open_reader(src)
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
    out = free_path(Path(dst) if dst else src.with_name(src.stem + "_pesquisavel.pdf"))

    reader = PdfReader(str(src))
    writer = PdfWriter()
    doc = pdfium.PdfDocument(str(src))
    rep = SearchableReport(path=out, pages=len(reader.pages))
    try:
        for i, rpage in enumerate(reader.pages):
            if cancelled and cancelled():
                raise PdfToolError(tr("Interrompido por você. Nada foi gravado."))
            if progress:
                progress(i, rep.pages)
            page = doc[i]
            if _page_chars(page) >= TEXT_MIN_CHARS:
                writer.add_page(rpage)
                rep.kept_pages += 1
                continue
            width, height = float(rpage.mediabox.width), float(rpage.mediabox.height)
            img = page.render(scale=OCR_DPI / 72, draw_annots=False).to_pil().convert("RGB")
            try:
                data = pytesseract.image_to_pdf_or_hocr(img, lang=tl, extension="pdf", config=cfg, timeout=ocr.TESS_TIMEOUT)
            except Exception as exc:  # noqa: BLE001
                raise PdfToolError(tr("O OCR falhou na página {0}: {1}").format(i + 1, exc)) from exc
            new = PdfReader(io.BytesIO(data)).pages[0]
            added = writer.add_page(new)
            added.scale_to(width, height)            # o Tesseract não sabe o tamanho real: volta ao da página
            rep.ocr_pages += 1
            try:
                if not added.extract_text().strip():
                    rep.failed.append(i + 1)
            except Exception:  # noqa: BLE001
                pass
        if progress:
            progress(rep.pages, rep.pages)
    finally:
        doc.close()
    tmp = out.with_name(out.name + ".parte")
    try:
        with open(tmp, "wb") as fh:
            writer.write(fh)
        tmp.replace(out)
    finally:
        tmp.unlink(missing_ok=True)
    return rep


# --------------------------------------------------------------------------- #
# Compactar
@dataclass
class CompressReport:
    path: Path
    before: int = 0
    after: int = 0
    level: str = ""
    quality: int = 0
    dpi: int = 0
    images: int = 0
    reached: bool = True         # com teto de tamanho: chegou nele?
    smaller: bool = True         # False: já estava otimizado (a cópia é igual ao original)

    def summary(self) -> str:
        mb = lambda n: f"{n / 1_048_576:.2f}".replace(".", ",")  # noqa: E731
        msg = tr("De {0} MB para {1} MB.").format(mb(self.before), mb(self.after))
        if not self.smaller:
            msg = tr("O PDF já estava otimizado: a cópia ficou igual ao original ({0} MB).").format(mb(self.before))
        elif not self.reached:
            msg += " " + tr("Não foi possível chegar ao tamanho pedido sem estragar o arquivo.")
        return msg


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


def _compress_pass(src: Path, dst: Path, quality: int, dpi: int) -> int:
    """Uma passada: reduz as imagens ao `dpi` (nunca amplia) e recodifica em JPEG. Devolve quantas mudou."""
    from PIL import Image
    from pypdf import PdfWriter

    reader = _open_reader(src)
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
                if pil.mode not in ("RGB", "L"):
                    pil = pil.convert("RGB")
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
    with open(dst, "wb") as fh:
        writer.write(fh)
    return changed


def compress(src: str | Path, dst: str | Path | None = None, level: str = "medio", max_mb: float | None = None,
             dpi: int | None = None, progress: Progress | None = None) -> CompressReport:
    """Grava uma cópia menor do PDF. `level`: leve, medio ou forte. `max_mb`: tenta caber nesse tamanho.
    `dpi`: uniformiza a resolução das imagens (só reduz, nunca amplia)."""
    src = _check_pdf(src)
    if level not in LEVELS:
        raise PdfToolError(tr("Nível de compressão desconhecido: {0}.").format(level))
    if dpi is not None and not 30 <= dpi <= 1200:
        raise PdfToolError(tr("O DPI precisa estar entre 30 e 1200."))
    if max_mb is not None and max_mb <= 0:
        raise PdfToolError(tr("O tamanho máximo precisa ser maior que zero."))
    _open_reader(src)
    out = free_path(Path(dst) if dst else src.with_name(src.stem + "_compacto.pdf"))
    q, cap = LEVELS[level]
    steps = [(q, dpi or cap)]
    if max_mb is not None:
        steps += [(qq, min(dd, dpi or dd)) for qq, dd in _EXTRA_STEPS if qq < q]
    before = src.stat().st_size
    limit = int(max_mb * 1_048_576) if max_mb else None
    rep = CompressReport(path=out, before=before, level=level)
    best: Path | None = None
    best_size = before
    tmps: list[Path] = []
    try:
        for n, (qq, dd) in enumerate(steps):
            if progress:
                progress(n, len(steps))
            tmp = out.with_name(f"{out.name}.parte{n}")
            tmps.append(tmp)
            changed = _compress_pass(src, tmp, qq, dd)
            size = tmp.stat().st_size
            if size < best_size:
                best, best_size = tmp, size
                rep.quality, rep.dpi, rep.images = qq, dd, changed
            if limit is None or size <= limit:
                break
        if progress:
            progress(len(steps), len(steps))
        if best is not None:
            best.replace(out)
            rep.after = best_size
        else:
            shutil.copyfile(src, out)               # nada a ganhar: cópia igual, para a pessoa não ficar sem arquivo
            rep.after = before
            rep.smaller = False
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
    text = re.sub(r":\s*", " - ", text)
    text = text.replace('"', "'")
    text = re.sub(r"[?*<>|\x00-\x1f]", "", text)
    text = _BAD.sub("-", text)                          # sobram só “/” e “\”
    text = re.sub(r"\s+", " ", text).strip(" .-")
    return text


def _ellipsis(text: str, limit: int) -> str:
    if len(text) <= limit:
        return text
    cut = text[:limit].rsplit(" ", 1)[0].rstrip(" ,;.-") or text[:limit]
    return cut + "…"


def _edition(raw: str) -> str:
    raw = (raw or "").strip()
    if not raw:
        return ""
    if re.fullmatch(r"\d{1,3}", raw):
        return f"{raw}. ed."
    return raw if "ed" in raw.lower() else f"{raw}. ed."


def abnt_name(ref: Reference, model: str = "medio") -> str:
    """Nome de arquivo (sem a extensão) na lógica da ABNT NBR 6023. Modelos: enxuto, medio, completo."""
    if model not in MODELS:
        raise PdfToolError(tr("Modelo de nome desconhecido: {0}.").format(model))
    if not ref.titulo.strip():
        raise PdfToolError(tr("Preencha pelo menos o título."))
    authors = _authors(ref.autor)
    year = ref.ano.strip() or "[s.d.]"
    title = ref.titulo.strip() + (f": {ref.subtitulo.strip()}" if ref.subtitulo.strip() else "")
    if model == "enxuto":
        who = ""
        if authors:
            who = authors[0][0]
            if len(authors) > 1:
                who += " et al."
        head = f"{who} ({year})" if who else f"({year})"
        name = f"{head} - {ref.titulo.strip()}"
    else:
        if len(authors) > 3:                                  # a ABNT lista até três; acima, o primeiro e “et al.”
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
        name = " ".join(p for p in parts if p)
    return _ellipsis(_clean(name), MAX_NAME)


def rename_by_abnt(src: str | Path, ref: Reference, model: str = "medio", move: bool = False) -> Path:
    """Dá ao PDF o nome da ABNT. Por padrão grava uma CÓPIA (o original fica como está); `move` renomeia o próprio arquivo."""
    src = _check_pdf(src)
    target = free_path(src.with_name(abnt_name(ref, model) + ".pdf"))
    if target.resolve() == src.resolve():
        return src
    if move:
        src.rename(target)
    else:
        shutil.copyfile(src, target)
    return target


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


def cli(argv: list[str]) -> int:
    import argparse
    import sys

    ap = argparse.ArgumentParser(prog="markinho pdf", description=tr(
        "Ferramentas de PDF: deixa pesquisável (OCR), compacta e dá nome pela ABNT. O original nunca é alterado "
        "(salvo --mover) nem substituído."))
    sub = ap.add_subparsers(dest="acao", required=True)
    a = sub.add_parser("pesquisavel", help=tr("grava uma cópia do PDF escaneado com texto selecionável (OCR)"))
    a.add_argument("arquivos", nargs="+", metavar="ARQUIVO.pdf")
    a.add_argument("-o", "--output", help=tr("arquivo de saída (1 entrada) ou pasta (várias)"))
    a.add_argument("--idioma", default="auto", help=tr("idiomas do OCR, ex.: por+eng (padrão: auto)"))
    b = sub.add_parser("compactar", help=tr("grava uma cópia menor do PDF"))
    b.add_argument("arquivos", nargs="+", metavar="ARQUIVO.pdf")
    b.add_argument("-o", "--output", help=tr("arquivo de saída (1 entrada) ou pasta (várias)"))
    b.add_argument("--nivel", choices=list(LEVELS), default="medio", help=tr("nível de compressão (padrão: medio)"))
    b.add_argument("--teto", type=float, metavar="MB", help=tr("tenta caber neste tamanho, em MB"))
    b.add_argument("--dpi", type=int, help=tr("uniformiza as imagens neste DPI (só reduz, nunca amplia)"))
    c = sub.add_parser("nome", help=tr("dá ao PDF o nome da ABNT NBR 6023"))
    c.add_argument("arquivo", metavar="ARQUIVO.pdf")
    c.add_argument("--autor", default="", help=tr("autores, separados por “;” (ex.: “Maria da Silva; João Souza”)"))
    c.add_argument("--titulo", required=True)
    c.add_argument("--subtitulo", default="")
    c.add_argument("--ano", default="")
    c.add_argument("--edicao", default="")
    c.add_argument("--local", default="")
    c.add_argument("--editora", default="")
    c.add_argument("--modelo", choices=list(MODELS), default="medio", help=tr("enxuto, medio ou completo (padrão: medio)"))
    c.add_argument("--mover", action="store_true", help=tr("renomeia o próprio arquivo, em vez de gravar uma cópia"))
    c.add_argument("--so-mostrar", action="store_true", help=tr("só mostra o nome, sem gravar nada"))
    args = ap.parse_args(argv)
    try:
        if args.acao == "nome":
            ref = Reference(args.autor, args.titulo, args.ano, args.subtitulo, args.edicao, args.local, args.editora)
            if args.so_mostrar:
                print(abnt_name(ref, args.modelo) + ".pdf")
                return 0
            print(rename_by_abnt(args.arquivo, ref, args.modelo, move=args.mover))
            return 0
        code = 0
        for src, dst in _targets(args.arquivos, args.output, "_pesquisavel.pdf" if args.acao == "pesquisavel"
                                 else "_compacto.pdf"):
            try:
                if args.acao == "pesquisavel":
                    rep = make_searchable(src, dst, args.idioma)
                else:
                    rep = compress(src, dst, args.nivel, args.teto, args.dpi)
                print(f"{rep.path}\n  {rep.summary()}")
            except PdfToolError as exc:
                print(tr("erro: {0}: {1}").format(Path(src).name, exc), file=sys.stderr)
                code = 1
        return code
    except PdfToolError as exc:
        print(tr("erro: {0}").format(exc), file=sys.stderr)
        return 1
