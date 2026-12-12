# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 dontstopbelieve — Markinho
"""Pacotes extras: recursos opcionais que a pessoa instala uma vez e ficam no computador.

* **IA de layout** (~530 MB): modelos do Docling (layout e tabelas). O código do Docling já vem no instalador
  (instalador único, 12/12/2026); sem este pacote o motor Docling fica indisponível e o resto funciona igual.
* **Fórmulas e código** (~640 MB): modelo de fórmulas do Docling; precisa também da IA de layout.
* **Idiomas extras do OCR** (as duas edições, ~90 MB): espanhol, francês, alemão, russo, chinês e árabe
  para o Tesseract (versões rápida e precisa).
* **Nomes** (as duas edições, ~90 MB): modelo que acha nomes de pessoas sem pista para a anonimização
  (``nomes.py``; roda só com NumPy).
* **Manuscrito** (as duas edições, ~11 MB): leitor próprio de letra de mão antiga em português, escolhido no motor
  de OCR (``manuscrito.py``; NumPy + OpenCV).

São publicados como ``Markinho-Pacote-<Nome>-<versão>.zip`` nas Releases. A pessoa escolhe:

* no instalador do Windows (marca a caixinha: ele baixa ou usa o .zip que estiver ao lado), ou
* depois, em Ferramentas › Pacotes extras › Instalar de um arquivo… (ou ``--instalar-pacote arquivo.zip``).

**O Markinho em si nunca baixa nada**: quem baixa é o navegador ou o instalador, antes de haver
documentos. Aqui só se confere e se descompacta um arquivo que já está no computador.

Os arquivos vão para a pasta de modelos do usuário. Docling e Tesseract só aceitam uma pasta: ela é
completada com atalhos para o que vem com o programa (ou com o sistema), sem copiar.

Segurança: o .zip traz ``markinho-pacote.json`` com o SHA-256 e o tamanho de cada arquivo; nada fora da
lista é aceito, os nomes não podem sair das partes do pacote e cada arquivo é conferido enquanto é copiado.
"""
from __future__ import annotations

import hashlib
import json
import os
import shutil
import sys
import zipfile
from dataclasses import dataclass
from pathlib import Path, PurePosixPath
from typing import Callable

from .i18n import tr

MANIFEST = "markinho-pacote.json"
FORMAT = 1
RELEASES = "https://github.com/dontstopbelieve/markinho/releases"
# Cada pacote tem versão própria (Pack.version): só se baixa de novo o que mudou. Todos ficam numa página
# própria das Releases ("catálogo", tag pacotes-<número>), publicada pelo workflow "Pacotes extras".
# Regra (12/12/2026): pacote novo sai sempre junto com uma versão nova do programa, que grava a versão atual de
# cada pacote; mudou um pacote → aumente a versão dele E o número do catálogo, e publique os dois juntos.
# O Markinho não usa a internet: o aviso de pacote antigo compara o instalado com o que esta versão do programa traz.
PACKS_CATALOG = "4"                # 2: Nomes; 3: Manuscrito (11/12/2026); 4: IA de layout (12/12/2026)
PACKS_TAG = f"pacotes-{PACKS_CATALOG}"
PACKS_PAGE = f"{RELEASES}/tag/{PACKS_TAG}"
PACKS_SUMS_URL = f"{RELEASES}/download/{PACKS_TAG}/SHA256SUMS.txt"
MAX_TOTAL = 6 * 1024 ** 3          # nenhum pacote passa de 6 GB descompactado
MAX_FILES = 2000


_TEXTS = {
    "layout": lambda: dict(
        name=tr("IA de layout (Docling)"),
        what=tr("Liga o motor Docling: uma IA que entende a página (ordem de leitura, colunas, tabelas complexas) e "
                "acerta mais em PDFs difíceis. Roda no computador, sem internet."),
        who=tr("Vale a pena para: artigos científicos, relatórios com muitas tabelas, revistas e PDFs com várias "
               "colunas ou leiaute complicado."),
        skip=tr("Dispensável para: Word, Excel, PowerPoint e PDFs simples, que o motor nativo já lê bem, e para "
                "escaneados comuns (o OCR já vem no Markinho). A conversão com o Docling é mais lenta."),
        need=tr("Funciona em todos os sistemas. É preciso para o pacote Fórmulas."),
    ),
    "formulas": lambda: dict(
        name=tr("Fórmulas e código"),
        what=tr("Converte equações em texto editável (LaTeX) e reconhece trechos de código de programação. Usado "
                "pelo motor Docling (IA de layout) quando as opções “Reconhecer fórmulas” ou “Reconhecer código” "
                "estão ligadas."),
        who=tr("Vale a pena para: artigos científicos, teses, apostilas de matemática, física, química e "
               "engenharia, documentação técnica."),
        skip=tr("Dispensável para: contratos, processos, relatórios, planilhas, documentos de escritório em geral. "
                "Sem ele, as fórmulas saem como texto simples ou imagem; o resto do documento não muda."),
        need=tr("Precisa também do pacote IA de layout (motor Docling)."),
    ),
    "idiomas": lambda: dict(
        name=tr("Idiomas extras do OCR"),
        what=tr("Permite ler documentos escaneados, fotos e prints em espanhol (spa), francês (fra), alemão (deu), "
                "russo (rus), chinês simplificado (chi_sim; em colunas verticais: chi_sim_vert) e árabe (ara). "
                "Traz as versões rápida e precisa (modo Máxima qualidade). Depois de instalar, o Markinho reconhece "
                "sozinho o idioma da página; para fixar um, use Configurações › Idiomas do OCR (ex.: por+spa)."),
        who=tr("Vale a pena para: quem recebe documentos escaneados ou fotografados nesses idiomas (contratos "
               "internacionais, imigração, traduções, pesquisa)."),
        skip=tr("Dispensável para: documentos digitais (PDF com texto, Word, Excel…) em qualquer idioma, que não "
                "usam OCR, e para escaneados só em português ou inglês, que já vêm no Markinho."),
        need=tr("Usa o Tesseract (OCR), que já vem no Markinho para Windows, macOS e Linux."),
    ),
    "nomes": lambda: dict(
        name=tr("Nomes (anonimização)"),
        what=tr("Acha nomes de pessoas que aparecem sem pista no texto (“Ontem Maria Souza compareceu…”, “Conversei "
                "com Rosa”), para a anonimização trocar também esses nomes. Roda no computador, sem internet."),
        who=tr("Vale a pena para: quem anonimiza processos, prontuários, relatórios, e-mails e outros textos com "
               "nomes de pessoas antes de mandar para uma IA ou publicar."),
        skip=tr("Dispensável para: quem não usa a anonimização, ou só anonimiza CPF, telefone e outros números. Sem "
                "ele, a anonimização acha nomes só com pista (Sr., réu, paciente…) e os da sua lista."),
        need=tr("Funciona nas duas edições. Leva cerca de 2 segundos por página quando a opção está ligada."),
    ),
    "manuscrito": lambda: dict(
        name=tr("Manuscrito antigo (português)"),
        what=tr("Lê documentos escritos à mão em português dos séculos XVI a XIX (processos, cartas, livros de "
                "registro) escaneados ou fotografados. Devolve a grafia do documento (“naõ”, “Juramto”), sem "
                "modernizar. Para usar, escolha “Manuscrito” em Configurações › Motor de OCR."),
        who=tr("Vale a pena para: historiadores, arquivistas, genealogistas e quem pesquisa em arquivos."),
        skip=tr("Dispensável para: documentos impressos ou digitados, mesmo antigos, e letra de mão atual. O "
                "Tesseract, que já vem no Markinho, lê esses melhor."),
        need=tr("Funciona nas duas edições. Leva de 5 a 10 segundos por página. Confira sempre o resultado: numa "
                "página típica erra cerca de 1 letra a cada 9; em páginas manchadas, mais."),
    ),
}


@dataclass(frozen=True)
class Pack:
    id: str
    file_title: str                  # parte do nome do arquivo: Markinho-Pacote-<file_title>-<versão>.zip
    units: tuple[str, ...]           # o que o pacote instala, relativo à pasta de modelos (pasta ou arquivo)
    size_mb: int
    requires: str                    # "docling", "tesseract" ou "" (nada além do próprio Markinho)
    version: str                     # versão do conteúdo; aumenta só quando o pacote muda

    def _t(self, key: str) -> str:
        return _TEXTS[self.id]()[key]

    name = property(lambda self: self._t("name"))
    what = property(lambda self: self._t("what"))
    who = property(lambda self: self._t("who"))
    skip = property(lambda self: self._t("skip"))
    need = property(lambda self: self._t("need"))

    def file_name(self) -> str:
        return f"Markinho-Pacote-{self.file_title}-{self.version}.zip"

    def url(self) -> str:
        return f"{RELEASES}/download/{PACKS_TAG}/{self.file_name()}"


OCR_LANGS = ("spa", "fra", "deu", "rus", "chi_sim", "chi_sim_vert", "ara")
PACKS: tuple[Pack, ...] = (
    Pack("layout", "IA-de-layout", ("docling/docling-project--docling-layout-heron",
                                    "docling/docling-project--docling-models"), 530, "docling", "1"),
    Pack("formulas", "Formulas", ("docling/docling-project--CodeFormulaV2",), 640, "docling", "3"),
    Pack("idiomas", "Idiomas-OCR",
         tuple(f"{d}/{x}.traineddata" for d in ("tessdata", "tessdata_best") for x in OCR_LANGS),
         95, "tesseract", "3"),
    Pack("nomes", "Nomes", ("nomes/anonimato-ner-ptbr",), 90, "", "3"),
    Pack("manuscrito", "Manuscrito", ("manuscrito/htr-por",), 11, "", "3"),
)
PACKS_BY_ID = {p.id: p for p in PACKS}


class PackError(Exception):
    """Pacote inválido, corrompido ou que não pode ser instalado (mensagem já traduzida)."""


# ---------------------------------------------------------------- onde ficam os modelos
def models_root() -> Path:
    from .models import models_dir

    return models_dir()


def _bundled() -> Path | None:
    from .models import bundled_models_dir

    b = bundled_models_dir()
    p = b / "docling" if b is not None else None
    return p if p is not None and p.is_dir() else None


def user_docling_dir() -> Path:
    return models_root() / "docling"


def _has(folder: Path) -> bool:
    return folder.is_dir() and any(folder.iterdir())


def _is_link(p: Path) -> bool:
    try:
        return p.is_symlink() or (hasattr(p, "is_junction") and p.is_junction())
    except OSError:
        return False


def _real(p: Path) -> bool:
    """Existe de verdade na pasta do usuário (não é atalho para o que vem com o programa)."""
    return p.exists() and not _is_link(p)


def _present_elsewhere(unit: str) -> bool:
    area, _, rest = unit.partition("/")
    if area == "docling":
        b = _bundled()
        return b is not None and _has(b / rest)
    try:
        from . import ocr

        if area == "tessdata":
            return Path(rest).stem in ocr.base_languages()
        if area == "tessdata_best":
            best = ocr.bundled_best_dir()
            return best is not None and (best / rest).is_file()
    except Exception:  # noqa: BLE001
        return False
    return False


def installed(pack: Pack) -> bool:
    root = models_root()
    return all((root / u).exists() or _present_elsewhere(u) for u in pack.units)


def removable(pack: Pack) -> bool:
    root = models_root()
    return any(_real(root / u) for u in pack.units)


def docling_available() -> bool:
    import importlib.util

    return importlib.util.find_spec("docling") is not None


def tesseract_available() -> bool:
    from . import ocr

    return ocr.tesseract_cmd() is not None


def available(pack: Pack) -> bool:
    if not pack.requires:
        return True
    return docling_available() if pack.requires == "docling" else tesseract_available()


def _link(target: Path, link: Path) -> None:
    """Mostra algo que vem com o programa dentro da pasta do usuário, sem copiar quando possível."""
    is_dir = target.is_dir()
    try:
        os.symlink(target, link, target_is_directory=is_dir)
        return
    except (OSError, NotImplementedError):
        pass
    if is_dir and sys.platform == "win32":
        try:
            import _winapi

            _winapi.CreateJunction(str(target), str(link))     # não precisa de administrador
            return
        except (OSError, ImportError, AttributeError):
            pass
    if not is_dir:
        try:
            os.link(target, link)                              # mesmo disco: não ocupa espaço
            return
        except OSError:
            pass
        shutil.copy2(target, link)
        return
    shutil.copytree(target, link)                              # último recurso: copia


def merge_into(user: Path, base: Path) -> bool:
    """Completa a pasta do usuário com atalhos para o que está em `base` e falta nela.

    Docling e Tesseract só aceitam uma pasta de modelos: assim o pacote e o que vem com o programa (ou do
    sistema) aparecem juntos. Atalhos quebrados (programa reinstalado em outro lugar) são refeitos."""
    try:
        if base.resolve() == user.resolve():
            return True
        for item in base.iterdir():
            dest = user / item.name
            if _is_link(dest) and not dest.exists():
                try:
                    dest.unlink()
                except OSError:
                    os.rmdir(dest)
            if not dest.exists() and not dest.is_symlink():
                _link(item, dest)
    except OSError:
        return False
    return True


def merged_docling_dir() -> Path | None:
    """Pasta única de modelos para o Docling: a do programa ou, com pacote extra, a do usuário (juntada)."""
    bundled, user = _bundled(), user_docling_dir()
    if not _has(user):
        return bundled
    if bundled is None:
        return user
    return user if merge_into(user, bundled) else bundled


def merged_tessdata(base: Path | None, sub: str = "tessdata") -> Path | None:
    """Pasta de idiomas do Tesseract com o pacote extra junto; None se o pacote não estiver instalado."""
    user = models_root() / sub
    if not (user.is_dir() and any(_real(f) for f in user.glob("*.traineddata"))):
        return None
    if base is not None and base.is_dir() and not merge_into(user, base):
        return None
    return user


def _refresh_ocr() -> None:
    try:
        from . import ocr

        ocr.refresh()
    except Exception:  # noqa: BLE001
        pass


# ---------------------------------------------------------------- criar (usado pelo build)
def build_pack(pack: Pack, models: Path, out_dir: Path) -> Path:
    """Gera o .zip do pacote a partir de uma pasta de modelos (com docling/, tessdata/…). Sempre igual."""
    files: dict[str, dict] = {}
    entries: list[tuple[str, Path]] = []
    for unit in pack.units:
        src = models / unit
        if src.is_file():
            found = [src]
        elif _has(src):
            # sem rascunhos do download (.cache/huggingface, .locks…): só os arquivos do modelo
            found = sorted(p for p in src.rglob("*") if p.is_file()
                           and not any(part.startswith(".") for part in p.relative_to(src).parts))
        else:
            raise PackError(tr("modelo não encontrado: {0}").format(src))
        for f in found:
            arc = f.relative_to(models).as_posix()
            files[arc] = {"sha256": _sha256(f), "tamanho": f.stat().st_size}
            entries.append((arc, f))
    manifest = {"formato": FORMAT, "pacote": pack.id, "versao": pack.version, "arquivos": files}
    out_dir.mkdir(parents=True, exist_ok=True)
    target = out_dir / pack.file_name()
    tmp = target.with_name(".~" + target.name)
    with zipfile.ZipFile(tmp, "w", zipfile.ZIP_STORED, allowZip64=True) as zf:   # modelos não comprimem
        def add(name: str) -> zipfile.ZipInfo:
            zi = zipfile.ZipInfo(name, date_time=(2026, 1, 1, 0, 0, 0))
            zi.external_attr = 0o644 << 16
            return zi
        zf.writestr(add(MANIFEST), json.dumps(manifest, indent=1, sort_keys=True, ensure_ascii=False))
        for arc, f in entries:
            with f.open("rb") as src_fh, zf.open(add(arc), "w", force_zip64=True) as dst:
                shutil.copyfileobj(src_fh, dst, 1024 * 1024)
    os.replace(tmp, target)
    return target


def _sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


# ---------------------------------------------------------------- conferir e instalar
def _unit_of(name: str, pack: Pack) -> str | None:
    """A qual parte do pacote o arquivo pertence (None = nome não permitido)."""
    if "\\" in name or ":" in name or name.startswith("/"):
        return None
    parts = PurePosixPath(name).parts
    if any(p in ("", ".", "..") for p in parts):
        return None
    for unit in pack.units:
        if name == unit or name.startswith(unit + "/"):
            return unit
    return None


def read_manifest(zf: zipfile.ZipFile) -> tuple[Pack, dict]:
    from .safety import read_zip_member

    try:
        data = json.loads(read_zip_member(zf, MANIFEST, 4 * 1024 * 1024).decode("utf-8"))
    except KeyError as exc:
        raise PackError(tr("este arquivo não é um pacote extra do Markinho")) from exc
    except (ValueError, UnicodeDecodeError) as exc:
        raise PackError(tr("a lista de conteúdo do pacote está danificada")) from exc
    if not isinstance(data, dict) or data.get("formato") != FORMAT:
        raise PackError(tr("pacote de um formato que esta versão do Markinho não conhece; atualize o Markinho"))
    pack = PACKS_BY_ID.get(str(data.get("pacote")))
    if pack is None:
        raise PackError(tr("pacote desconhecido: {0}").format(data.get("pacote")))
    files = data.get("arquivos")
    if not isinstance(files, dict) or not files or len(files) > MAX_FILES:
        raise PackError(tr("a lista de conteúdo do pacote está danificada"))
    total = 0
    for name, info in files.items():
        if _unit_of(name, pack) is None or not isinstance(info, dict):
            raise PackError(tr("o pacote tem um nome de arquivo não permitido: {0}").format(name))
        size, sha = info.get("tamanho"), info.get("sha256")
        if not isinstance(size, int) or size < 0 or not isinstance(sha, str) or len(sha) != 64:
            raise PackError(tr("a lista de conteúdo do pacote está danificada"))
        total += size
    if total > MAX_TOTAL:
        raise PackError(tr("o pacote é grande demais"))
    return pack, data


OFFICIAL_FILE = "pacotes-oficiais.txt"        # gravado pelo build (packaging/build.py), com o SHA-256 publicado


def official_sums() -> dict[str, str]:
    """SHA-256 → nome dos pacotes oficiais, gravados no programa na hora do build. Vazio rodando do código."""
    out: dict[str, str] = {}
    try:
        text = (Path(__file__).resolve().parent / "resources" / OFFICIAL_FILE).read_text(encoding="utf-8")
    except OSError:
        return out
    for line in text.splitlines():
        parts = line.split()
        if len(parts) == 2 and len(parts[0]) == 64:
            out[parts[0].lower()] = parts[1].lstrip("*")
    return out


def zip_sha256(path: Path | str) -> str:
    try:
        return _sha256(Path(path))
    except OSError as exc:
        raise PackError(tr("não foi possível abrir o arquivo: {0}").format(exc)) from exc


def is_official(path: Path | str) -> bool:
    """O .zip é exatamente um dos pacotes publicados nas Releases (nada feito por outra pessoa ou por uma IA)."""
    return zip_sha256(path) in official_sums()


def install_from_zip(path: Path | str, progress: Callable[[int, int], None] | None = None,
                     check_version: str | None = None) -> Pack:
    """Confere e instala um pacote .zip na pasta de modelos do usuário. Devolve o pacote instalado."""
    path = Path(path)
    try:
        zf = zipfile.ZipFile(path)
    except (OSError, zipfile.BadZipFile) as exc:
        raise PackError(tr("não foi possível abrir o arquivo: {0}").format(exc)) from exc
    with zf:
        pack, data = read_manifest(zf)
        if not available(pack):
            raise PackError(pack.need)
        if check_version and data.get("versao") != check_version:
            raise PackError(tr("pacote da versão {0}; esta é a {1}").format(data.get("versao"), check_version))
        files = data["arquivos"]
        names = {i.filename for i in zf.infolist() if not i.is_dir()}
        if names - set(files) - {MANIFEST}:
            raise PackError(tr("o pacote tem arquivos fora da lista de conteúdo"))
        if set(files) - names:
            raise PackError(tr("faltam arquivos no pacote (download incompleto?)"))
        total = sum(v["tamanho"] for v in files.values())
        root = models_root()
        root.mkdir(parents=True, exist_ok=True)
        stage = root / f".instalando-{pack.id}"
        shutil.rmtree(stage, ignore_errors=True)
        done = 0
        try:
            for name in sorted(files):
                info = files[name]
                dest = stage.joinpath(*PurePosixPath(name).parts)
                dest.parent.mkdir(parents=True, exist_ok=True)
                h, n = hashlib.sha256(), 0
                with zf.open(name) as src, dest.open("wb") as out:
                    while chunk := src.read(1024 * 1024):
                        n += len(chunk)
                        if n > info["tamanho"]:
                            raise PackError(tr("arquivo do pacote maior do que o esperado: {0}").format(name))
                        h.update(chunk)
                        out.write(chunk)
                        done += len(chunk)
                        if progress:
                            progress(done, total)
                if n != info["tamanho"] or h.hexdigest() != info["sha256"]:
                    raise PackError(tr("o pacote está danificado (conferência falhou em {0}); baixe-o de novo")
                                    .format(name))
            for unit in sorted({_unit_of(n, pack) for n in files}):
                final = root / unit
                final.parent.mkdir(parents=True, exist_ok=True)
                if _is_link(final) or final.is_file():
                    final.unlink()
                elif final.exists():
                    shutil.rmtree(final)
                os.replace(stage / unit, final)
        except zipfile.BadZipFile as exc:
            raise PackError(tr("o pacote está danificado; baixe-o de novo")) from exc
        finally:
            shutil.rmtree(stage, ignore_errors=True)
    _write_record(pack, str(data.get("versao") or ""))
    _refresh_ocr()
    return pack


# ---------------------------------------------------------------- versão instalada × versão desta versão do programa
RECORDS = ".pacotes"                 # <pasta de modelos>/.pacotes/<id>.json: a versão de cada pacote instalado


def _record_path(pack: Pack) -> Path:
    return models_root() / RECORDS / f"{pack.id}.json"


def _write_record(pack: Pack, version: str) -> None:
    p = _record_path(pack)
    try:
        p.parent.mkdir(parents=True, exist_ok=True)
        tmp = p.with_name(p.name + ".tmp")
        tmp.write_text(json.dumps({"pacote": pack.id, "versao": version}), encoding="utf-8")
        os.replace(tmp, p)
    except OSError:
        pass


def installed_version(pack: Pack) -> str | None:
    """Versão do pacote instalado na pasta do usuário; None se não está lá ou foi instalado antes do registro."""
    if not removable(pack):
        return None
    try:
        data = json.loads(_record_path(pack).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    v = data.get("versao") if isinstance(data, dict) else None
    return v if isinstance(v, str) and v else None


def _vkey(v: str) -> tuple[int, ...]:
    try:
        return tuple(int(x) for x in v.split("."))
    except ValueError:
        return (0,)


def outdated(pack: Pack) -> bool:
    """O pacote instalado é mais antigo que o que esta versão do Markinho traz (sem internet: a lista vem no programa)."""
    v = installed_version(pack)
    return v is not None and _vkey(v) < _vkey(pack.version)


def outdated_packs() -> list[Pack]:
    return [pk for pk in PACKS if outdated(pk)]


def version_text(pack: Pack) -> str:
    """Situação do pacote para mostrar na janela e no terminal."""
    if not installed(pack):
        return tr("Não instalado")
    v = installed_version(pack)
    if v is None:
        return tr("Instalado") if not removable(pack) else tr("Instalado (versão não registrada)")
    if outdated(pack):
        return tr("Instalado: versão {0}. Esta versão do Markinho traz a versão {1}; baixe a nova na página de "
                  "pacotes.").format(v, pack.version)
    return tr("Instalado: versão {0} (atual)").format(v)


def uninstall(pack: Pack) -> bool:
    """Remove um pacote da pasta do usuário (o que vem com o programa não é tocado)."""
    removed = False
    root = models_root()
    for unit in pack.units:
        p = root / unit
        if _real(p):
            shutil.rmtree(p) if p.is_dir() else p.unlink()
            removed = True
    try:
        _record_path(pack).unlink()
    except OSError:
        pass
    _refresh_ocr()
    return removed


# ---- pacotes sugeridos pelo tipo de documento (assistente inicial; o instalador do Windows faz o mesmo) ----
DOC_KINDS = ("dia_a_dia", "idiomas", "cientificos", "tudo")
_KIND_PACKS = {"dia_a_dia": (), "idiomas": ("idiomas",), "cientificos": ("layout", "formulas"),
               "tudo": ("layout", "idiomas", "formulas", "nomes", "manuscrito")}


def suggestions(kind: str) -> list[tuple[Pack, str]]:
    """Pacotes que ajudam esse tipo de documento e a situação de cada um: ``ok`` (já instalado), ``falta``
    (dá para instalar) ou ``indisponivel`` (falta algo que o pacote usa; rodando pelo código-fonte sem o Docling)."""
    out = []
    for pid in _KIND_PACKS.get(kind, ()):
        pk = PACKS_BY_ID[pid]
        if installed(pk):
            out.append((pk, "ok"))
        elif not available(pk):
            out.append((pk, "indisponivel"))
        else:
            out.append((pk, "falta"))
    return out
