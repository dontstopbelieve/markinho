# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 dontstopbelieve — Markinho
"""OCR 100% local para imagens e PDFs escaneados.

* **Tesseract** – preserva os acentos do português (recomendado). Usa o executável
  instalado no sistema ou o que vem dentro do instalador do Markinho (Windows).
* **RapidOCR** – só Python (ONNX), não precisa instalar nada, mas o modelo padrão é
  chinês/inglês e costuma perder acentos ("Relatorio" em vez de "Relatório").

`ocr_lines` devolve linhas com posição e altura, para o mesmo montador de
Markdown usado nos PDFs (títulos, colunas, parágrafos).
"""
from __future__ import annotations

from .i18n import tr

import os
import threading
import shutil
import sys
from collections.abc import Mapping
from functools import lru_cache
from pathlib import Path

# Cada Tesseract usa uma linha de execução só. Sem isso, cada um tenta usar todos os núcleos (OpenMP) e,
# com várias conversões ao mesmo tempo (padrão: 4), eles se atropelam e quase param — páginas de 2 s
# levavam 30 min (achado no teste público de 27/11/2026). As conversões em paralelo já usam os núcleos.
# O limite vai SÓ para o Tesseract (ambiente do processo filho): posto no programa inteiro, ele também
# chegava ao PyTorch e o modelo de fórmulas do Docling devolvia tudo vazio, sem erro (achado em 04/12/2026).
_OMP = "OMP_THREAD_LIMIT"


class _TesseractEnv(Mapping):
    """O ambiente atual do programa, mais ``OMP_THREAD_LIMIT=1`` (se a pessoa não escolheu outro valor)."""

    def __getitem__(self, key: str) -> str:
        if key == _OMP:
            return os.environ.get(_OMP) or "1"
        return os.environ[key]

    def __iter__(self):
        yield from os.environ
        if _OMP not in os.environ:
            yield _OMP

    def __len__(self) -> int:
        return len(os.environ) + (_OMP not in os.environ)


TESSERACT_ENV = _TesseractEnv()


def _pytesseract():
    """O pytesseract, já com o ambiente que limita o Tesseract a uma linha de execução."""
    import pytesseract

    pytesseract.pytesseract.environ = TESSERACT_ENV
    return pytesseract


TESS_TIMEOUT = 180       # segundos por página: uma imagem patológica não trava o lote inteiro



class OcrTimeout(RuntimeError):
    """O Tesseract passou do tempo numa imagem (a página fica sem texto, com aviso)."""

    code = "tempo_esgotado"



# PP-OCR (PaddleOCR, Apache-2.0) pelo RapidOCR: detector do próprio RapidOCR + reconhecedor de escrita latina
# (português, espanhol, francês, alemão… com acentos), baixado do Hugging Face no build (~8 MB)
PPOCR_REC = "latin_PP-OCRv5_mobile_rec.onnx"
PPOCR_DICT = "latin_PP-OCRv5_dict.txt"
PPOCR_DET = "PP-OCRv6_small_det.onnx"            # detector oficial da PaddlePaddle (parâmetros no .yml)
PPOCR_DET_CONF = "PP-OCRv6_small_det.yml"
PPOCR_DET_OLD = "PP-OCRv6_det_small.onnx"        # o que vinha do RapidOCR (instalações antigas)
# modelos oficiais (Apache-2.0) em versões fixas, conferidos byte a byte (SHA-256)
_HF = "https://huggingface.co/PaddlePaddle/"
PPOCR_FILES = {
    PPOCR_REC: (_HF + "latin_PP-OCRv5_mobile_rec_onnx/resolve/89d3a50e2c27e2e7cceeab0e944c25c807d5db4f/inference.onnx",
                "7888113072263cb471b93f66dd5e2ad70548dc526fa1ace760d0d973dd121498"),
    "rec.yml": (_HF + "latin_PP-OCRv5_mobile_rec_onnx/resolve/89d3a50e2c27e2e7cceeab0e944c25c807d5db4f/inference.yml",
                "0bbe984570f597af3638e50bdf2e8276f3ab26a61966096538b3b0d1849f5c84"),
    PPOCR_DET: (_HF + "PP-OCRv6_small_det_onnx/resolve/28fe5895c24fd108c19eb3e8479f4ab385fbfc62/inference.onnx",
                "d73e0058b7a8086bbd57f3d10b8bcd4ff95363f67e06e2762b5e814fe9c9410e"),
    PPOCR_DET_CONF: (_HF + "PP-OCRv6_small_det_onnx/resolve/28fe5895c24fd108c19eb3e8479f4ab385fbfc62/inference.yml",
                     "193f435274bf9f0b5f71a929bbfbcf148282df7e633b34e7c373e8f44741b516"),
}


def _bundle_dirs() -> list[Path]:
    dirs = []
    if getattr(sys, "frozen", False):
        dirs.append(Path(getattr(sys, "_MEIPASS", Path(sys.executable).parent)))
        dirs.append(Path(sys.executable).parent)
    dirs.append(Path(__file__).resolve().parent.parent)
    return dirs


_BASE_PREFIX = os.environ.get("TESSDATA_PREFIX")     # o que a pessoa (ou o sistema) definiu antes do Markinho


@lru_cache(maxsize=1)
def tesseract_cmd() -> str | None:
    """Caminho do executável do Tesseract (embutido, no PATH ou no local padrão do Windows)."""
    exe = "tesseract.exe" if os.name == "nt" else "tesseract"
    candidates = [d / "tesseract" / exe for d in _bundle_dirs()]
    found = shutil.which("tesseract")
    if found:
        candidates.append(Path(found))
    if os.name == "nt":
        for env in ("ProgramFiles", "ProgramFiles(x86)", "LOCALAPPDATA"):
            base = os.environ.get(env)
            if base:
                candidates.append(Path(base) / "Tesseract-OCR" / exe)
                candidates.append(Path(base) / "Programs" / "Tesseract-OCR" / exe)
    for c in candidates:
        if c.is_file():
            base = base_tessdata(str(c))
            from .packs import merged_tessdata

            merged = merged_tessdata(base)        # pacote "Idiomas extras do OCR" instalado: pasta juntada
            if merged is not None:
                os.environ["TESSDATA_PREFIX"] = str(merged)
            elif base is not None:
                os.environ["TESSDATA_PREFIX"] = str(base)
            return str(c)
    return None


@lru_cache(maxsize=4)
def base_tessdata(cmd: str) -> Path | None:
    """Pasta de idiomas que vem com o Tesseract (embutido, do sistema ou indicada pela pessoa)."""
    if _BASE_PREFIX and Path(_BASE_PREFIX).is_dir():
        return Path(_BASE_PREFIX)
    local = Path(cmd).parent / "tessdata"
    if local.is_dir():
        return local
    import re
    import subprocess

    env = {k: v for k, v in os.environ.items() if k != "TESSDATA_PREFIX"}
    try:
        out = subprocess.run([cmd, "--list-langs"], capture_output=True, text=True, timeout=20, env=env,
                             creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    except (OSError, subprocess.SubprocessError):
        return None
    m = re.search(r'"([^"\n]+)"', (out.stdout or "") + (out.stderr or ""))
    if m and Path(m.group(1)).is_dir():
        return Path(m.group(1))
    return None


def base_languages() -> set[str]:
    """Idiomas que já vêm com o Tesseract, sem contar os do pacote extra."""
    cmd = tesseract_cmd()
    base = base_tessdata(cmd) if cmd else None
    return {f.stem for f in base.glob("*.traineddata")} if base else set()


def dev_env(name: str) -> str | None:
    """Variável de pasta de modelos: só vale rodando pelo código-fonte (desenvolvimento, testes, benchmarks).
    No programa instalado é ignorada: o Markinho não recebe ordem de fora sobre de onde carregar modelos."""
    if getattr(sys, "frozen", False):
        return None
    return os.environ.get(name)


def bundled_best_dir() -> Path | None:
    env = dev_env("MARKINHO_TESSDATA_BEST")
    cands = ([Path(env)] if env else []) + [d / "tesseract" / "tessdata_best" for d in _bundle_dirs()]
    for c in cands:
        if c.is_dir() and any(c.glob("*.traineddata")):
            return c
    return None


_CJK = "\u3000-\u303f\u3040-\u30ff\u3400-\u4dbf\u4e00-\u9fff\uf900-\ufaff\uff00-\uffef"
_CJK_GAP = None


def cjk_join(text: str) -> str:
    """Chinês e japonês não separam palavras com espaço: tira os espaços que o OCR põe entre esses caracteres."""
    global _CJK_GAP
    if not any("\u3000" <= ch <= "\uffef" for ch in text):
        return text
    if _CJK_GAP is None:
        import re

        _CJK_GAP = re.compile(f"(?<=[{_CJK}]) +(?=[{_CJK}])")
    return _CJK_GAP.sub("", text)


def refresh() -> None:
    """Depois de instalar ou remover um pacote de idiomas: procura os idiomas de novo."""
    for f in (tesseract_cmd, tessdata_best_dir, tesseract_languages, _has_osd, base_tessdata, _rapid):
        f.cache_clear()


@lru_cache(maxsize=1)
def tessdata_best_dir() -> str | None:
    """Pasta com os modelos "best" (mais precisos e mais lentos), se instalada.

    Vem no instalador em ``tesseract/tessdata_best``; em outros
    sistemas pode ser indicada pela variável MARKINHO_TESSDATA_BEST."""
    from .packs import merged_tessdata

    bundled = bundled_best_dir()
    merged = merged_tessdata(bundled, "tessdata_best")
    if merged is not None:
        return str(merged)
    return str(bundled) if bundled is not None else None


@lru_cache(maxsize=1)
def _has_osd() -> bool:
    cmd = tesseract_cmd()
    if not cmd:
        return False
    try:
        pytesseract = _pytesseract()

        pytesseract.pytesseract.tesseract_cmd = cmd
        return "osd" in pytesseract.get_languages(config="")
    except Exception:  # noqa: BLE001
        return False


@lru_cache(maxsize=1)
def tesseract_languages() -> tuple[str, ...]:
    cmd = tesseract_cmd()
    if not cmd:
        return ()
    try:
        pytesseract = _pytesseract()

        pytesseract.pytesseract.tesseract_cmd = cmd
        return tuple(sorted(set(pytesseract.get_languages(config="")) - {"osd"}))
    except Exception:  # noqa: BLE001
        return ()


def _has_module(name: str) -> bool:
    import importlib.util

    try:
        return importlib.util.find_spec(name) is not None
    except (ImportError, ValueError):
        return False


def available_backends() -> list[str]:
    out = []
    if tesseract_cmd() and _has_module("pytesseract"):
        out.append("tesseract")
    # PP-OCR só com os modelos no computador (nunca baixa nada)
    if ppocr_ready():
        out.append("rapidocr")
    if manuscript_ready():              # pacote extra Manuscrito: só quando a pessoa escolhe (nunca no automático)
        out.append("manuscrito")
    return out


def manuscript_ready() -> bool:
    """Leitor de manuscrito antigo (pacote extra) instalado e OpenCV para achar as linhas."""
    from . import manuscrito

    return manuscrito.available() and _opencv_ok()


def describe_status() -> str:
    av = available_backends()
    if not av:
        from .edition import upgrade_hint

        return upgrade_hint("ocr") or tr("Nenhum OCR instalado. Instale o Tesseract (com o idioma português).")
    parts = []
    if "tesseract" in av:
        langs = tesseract_languages()
        parts.append("Tesseract (" + (", ".join(langs) if langs else "idiomas?") + ")")
    if "rapidocr" in av:
        parts.append("PP-OCR")
    if "manuscrito" in av:
        parts.append(tr("Manuscrito"))
    return tr("OCR disponível: ") + "; ".join(parts)


def pick_backend(choice: str = "auto") -> str | None:
    av = available_backends()
    if choice in av:
        return choice
    return av[0] if av and choice == "auto" else None


def _tess_lang(lang: str) -> str:
    """Usa só os idiomas pedidos que estão instalados (evita erro do Tesseract). “auto” começa por por+eng."""
    if lang.strip().lower() == AUTO_LANG:
        lang = "por+eng"
    have = set(tesseract_languages())
    want = [x for x in lang.replace(",", "+").split("+") if x.strip()]
    ok = [x for x in want if x in have] or (["por"] if "por" in have else ["eng"] if "eng" in have else [])
    return "+".join(ok) or "eng"


def ppocr_dir() -> Path | None:
    """Pasta com o reconhecedor latino do PP-OCR (embutido no programa ou baixado pelo usuário)."""
    from .models import models_dir

    env = dev_env("MARKINHO_PPOCR")
    cands = ([Path(env)] if env else []) + [d / "ppocr" for d in _bundle_dirs()] + [models_dir() / "ppocr"]
    for c in cands:
        if (c / PPOCR_REC).is_file() and (c / PPOCR_DICT).is_file():
            return c
    return None


def _ppocr_det() -> Path | None:
    d = ppocr_dir()
    if d is None:
        return None
    for name in (PPOCR_DET, PPOCR_DET_OLD):
        if (d / name).is_file():
            return d / name
    return None


def _opencv_ok() -> bool:
    """O PP-OCR roda no OpenCV 5 ou mais novo (o motor que lê estes modelos)."""
    try:
        import cv2
    except ImportError:
        return False
    return int(cv2.__version__.split(".")[0]) >= 5


def ppocr_ready() -> bool:
    """PP-OCR latino pronto: OpenCV 5 e os modelos no computador (nunca baixa nada)."""
    return ppocr_dir() is not None and _ppocr_det() is not None and _opencv_ok()


@lru_cache(maxsize=1)
def _rapid():
    """PP-OCR pronto para usar (markinho.ppocr: OpenCV + NumPy, sem ONNX Runtime e sem RapidOCR)."""
    from .ppocr import PPOCR

    d = ppocr_dir()
    det = _ppocr_det()
    conf = d / PPOCR_DET_CONF if det is not None and det.name == PPOCR_DET else None
    return PPOCR(det, d / PPOCR_REC, d / PPOCR_DICT, det_conf=conf)


def skew_angle(gray, limit: float = 10.0, step: float = 1.0) -> float:
    """Inclinação (graus) de uma página escaneada torta, só com o Pillow.

    Gira uma cópia reduzida e fica com o ângulo em que as linhas de texto ficam mais
    "nítidas" na projeção horizontal (variação entre linhas vizinhas). Busca grossa (de ``step`` em ``step`` graus,
    até ±``limit``) e depois fina, de 0,25° em 0,25° em volta do melhor ângulo."""
    from PIL import Image

    small = gray.convert("L")
    small.thumbnail((900, 900))
    ink = small.point(lambda v: 255 if v < 140 else 0)       # texto branco sobre preto
    if not ink.getbbox():
        return 0.0

    def score(angle: float) -> float:
        r = ink.rotate(angle, resample=Image.BILINEAR, fillcolor=0)
        col = r.resize((1, r.height), Image.BOX)
        prof = list(col.get_flattened_data() if hasattr(col, "get_flattened_data") else col.getdata())
        return sum((prof[i + 1] - prof[i]) ** 2 for i in range(len(prof) - 1))

    n = int(limit / step)
    base = score(0.0)
    best_a, best_s = 0.0, base
    for k in range(-n, n + 1):
        a = k * step
        if a:
            sc = score(a)
            if sc > best_s:
                best_a, best_s = a, sc
    # só endireita quando a melhora é clara (evita girar páginas já retas por ruído)
    if not best_s > base * 1.05:
        return 0.0
    center = best_a
    for k in range(-3, 4):                                   # busca fina: 0,25° de precisão
        a = center + k * step / 4
        if a and abs(a) <= limit:
            sc = score(a)
            if sc > best_s:
                best_a, best_s = a, sc
    return best_a


def enhance(img):
    """Prepara a imagem para o OCR: tons de cinza, contraste automático e página endireitada.

    Ajuda em fotos de celular e cópias escuras, desbotadas ou tortas; o tamanho não muda, então
    as posições das linhas continuam valendo."""
    from PIL import Image, ImageOps

    # só corta 1% do lado claro: numa página com pouca tinta (recibo, formulário), cortar também o lado escuro
    # comia todo o texto e a página virava branca (achado no teste de estrutura, 28/12/2026)
    gray = ImageOps.autocontrast(img.convert("L"), cutoff=(0, 1))
    angle = skew_angle(gray)
    if angle:
        gray = gray.rotate(angle, resample=Image.BICUBIC, fillcolor=255)
    return gray


def _tessdata_arg(folder: str) -> str:
    """`--tessdata-dir` sem aspas: no Windows o pytesseract mantém as aspas como parte do caminho
    (“Error opening data file "C:\\…\\tessdata_best"/por.traineddata”). Caminho com espaço usa o
    nome curto do Windows (ex.: C:\\PROGRA~1\\…), que não tem espaços."""
    if os.name == "nt":
        if " " in folder:
            try:
                import ctypes

                buf = ctypes.create_unicode_buffer(1024)
                if ctypes.windll.kernel32.GetShortPathNameW(folder, buf, 1024):
                    folder = buf.value
            except Exception:  # noqa: BLE001
                pass
        return f"--tessdata-dir {folder}"
    import shlex

    return f"--tessdata-dir {shlex.quote(folder)}"


def _option(key: str, default):
    try:
        from .core import option

        return option(key, default)
    except Exception:  # noqa: BLE001
        return default


def _tess_data(img, lang: str, config: str):
    pytesseract = _pytesseract()

    try:
        data = pytesseract.image_to_data(img, lang=lang, config=config, output_type=pytesseract.Output.DICT,
                                         timeout=TESS_TIMEOUT)
    except RuntimeError as exc:                   # o pytesseract avisa o tempo esgotado com RuntimeError
        if "timeout" not in str(exc).lower():
            raise
        raise OcrTimeout(tr("O OCR demorou mais de {0} s numa página e foi interrompido.").format(TESS_TIMEOUT)) from exc
    confs = [float(c) for w, c in zip(data["text"], data["conf"]) if w.strip() and float(c) >= 0]
    return data, (sum(confs) / len(confs) if confs else 0.0)


SMALL_TEXT_PX = 20       # altura típica das palavras abaixo disso: letra pequena para o Tesseract
TARGET_TEXT_PX = 30      # altura boa para ele ler (ampliação até 2×)
UPSCALE_GAIN = 1.0       # a leitura ampliada só fica se a confiança média subir mais que isso


def small_text_scale(data: dict) -> float:
    """Quanto ampliar a página para a letra ficar no tamanho bom para o Tesseract (1 = não precisa)."""
    hs = sorted(int(h) for w, h, c in zip(data.get("text", []), data.get("height", []), data.get("conf", []))
                if str(w).strip() and len(str(w).strip()) >= 3 and float(c) > 0)
    if len(hs) < 8:
        return 1.0
    h = hs[len(hs) // 2]
    if h <= 0 or h >= SMALL_TEXT_PX:
        return 1.0
    return min(2.0, TARGET_TEXT_PX / h)


def upscale(img, scale: float):
    """Ampliada sem distorcer (Lanczos, a mesma proporção) e com realce suave de nitidez (letra embaçada)."""
    from PIL import Image, ImageFilter

    big = img.resize((max(1, int(img.width * scale)), max(1, int(img.height * scale))), Image.LANCZOS)
    return big.filter(ImageFilter.UnsharpMask(radius=1.2, percent=70, threshold=3))


def scale_data(data: dict, k: float) -> dict:
    """Posições das palavras da leitura ampliada de volta para a imagem original."""
    out = dict(data)
    for key in ("left", "top", "width", "height"):
        if key in data:
            out[key] = [int(round(v * k)) for v in data[key]]
    return out


AUTO_LANG = "auto"
# escrita detectada pelo Tesseract (OSD) → idioma do pacote “Idiomas extras do OCR”
_SCRIPT_LANG = {"cyrillic": "rus", "arabic": "ara", "han": "chi_sim", "hans": "chi_sim", "hant": "chi_sim"}
# palavras muito comuns e típicas de cada idioma (para escolher entre os de escrita latina)
_STOPWORDS = {
    "por": "não uma os do da em é ao são também pelo pela à às dos das nas nos você foram está".split(),
    "eng": "the and of to is that for with was are this from have which be by".split(),
    "spa": "el los del y una es más pero sus las muy también está fueron entre sobre".split(),
    "fra": "le les des et est une du au pas qui dans sur avec ce sont nous vous leur".split(),
    "deu": "der die und das ist nicht mit den ein eine zu von auf sich dem des im".split(),
}


def guess_latin_language(text: str) -> str | None:
    """Idioma de escrita latina mais provável pelo texto lido (só se a diferença for clara)."""
    import re

    tokens = re.findall(r"[^\W\d_]+", text.lower())
    if len(tokens) < 15:
        return None
    counts = {lang: sum(1 for t in tokens if t in set(words)) for lang, words in _STOPWORDS.items()}
    ranked = sorted(counts.items(), key=lambda kv: kv[1], reverse=True)
    (best, hits), hits2 = ranked[0], ranked[1][1]
    if hits >= 6 and hits >= 1.5 * max(hits2, 1):
        return best
    return None


def _auto_language(img, data: dict, conf: float) -> str | None:
    """Com o idioma “auto”: depois de ler em por+eng, diz se vale reler em outro idioma instalado."""
    have = set(tesseract_languages())
    text = " ".join(t for t in data["text"] if t.strip())
    script = None
    if conf < 65 and _has_osd():                       # leitura ruim: talvez seja outro alfabeto
        try:
            pytesseract = _pytesseract()

            osd = pytesseract.image_to_osd(img, config="--psm 0", output_type=pytesseract.Output.DICT)
            script = str(osd.get("script", "")).lower()
        except Exception:  # noqa: BLE001
            script = None
    if script and script in _SCRIPT_LANG:
        lang = _SCRIPT_LANG[script]
        if lang in have:
            return lang if lang == "chi_sim" else f"{lang}+eng"
        from .core import warn

        warn(tr("Há texto em outro alfabeto (cirílico, árabe ou chinês), mas esse idioma do OCR não está "
                "instalado: instale o pacote extra “Idiomas extras do OCR” em Ferramentas › Pacotes extras."))
        return None
    lang = guess_latin_language(text)
    if lang and lang not in ("por", "eng"):
        if lang in have:
            return f"{lang}+eng"
        from .core import warn

        warn(tr("O texto parece estar em outro idioma (espanhol, francês ou alemão), que o OCR ainda não tem: "
                "instale o pacote extra “Idiomas extras do OCR” em Ferramentas › Pacotes extras."))
    return None


def ocr_lines(img, backend: str = "auto", lang: str = "por+eng", enhance_img: bool | None = None,
              model: str | None = None) -> list[dict]:
    """Reconhece o texto de uma imagem PIL. Devolve linhas com text, x0, x1, top, bottom
    e height, em pixels da imagem. Com a opção ``ocr_ilegivel`` ligada, o que o leitor não conseguiu ler sai como
    ``[não inteligível]`` (``unclear`` conta os trechos da linha).

    ``enhance_img`` (opção ``ocr_enhance``) trata a imagem antes; ``model`` (opção ``ocr_model``)
    escolhe ``fast`` ou ``best`` (modelos mais precisos, se instalados)."""
    mark = ilegivel_mode()
    return [mark_line(ln, mark) for ln in _ocr_lines(img, backend, lang, enhance_img, model)]


def _ocr_lines(img, backend: str = "auto", lang: str = "por+eng", enhance_img: bool | None = None,
               model: str | None = None) -> list[dict]:
    be = pick_backend(backend)
    if be is None:
        raise RuntimeError(describe_status())
    if img.mode not in ("RGB", "L"):
        img = img.convert("RGB")
    if be == "manuscrito":
        from . import manuscrito

        return manuscrito.page_lines(img)
    if be == "tesseract":
        pytesseract = _pytesseract()

        pytesseract.pytesseract.tesseract_cmd = tesseract_cmd()
        if enhance_img is None:
            enhance_img = bool(_option("ocr_enhance", True))
        if model is None:
            model = str(_option("ocr_model", "fast"))
        if enhance_img:
            img = enhance(img)
        best = tessdata_best_dir() if model == "best" else None

        def config_for(tl: str) -> str:
            if best:
                have = {f.stem for f in Path(best).glob("*.traineddata")}
                if all(x in have for x in tl.split("+")):
                    return "--psm 3 " + _tessdata_arg(best)
            return "--psm 3"

        def read(tl: str, im=None):
            im = img if im is None else im
            cfg = config_for(tl)
            try:
                return (*_tess_data(im, tl, cfg), cfg)
            except Exception:  # noqa: BLE001 — modelos “best” com problema: usa os normais em vez de falhar
                if "--tessdata-dir" not in cfg:
                    raise
                return (*_tess_data(im, tl, "--psm 3"), "--psm 3")

        tl = _tess_lang(lang)
        tried_pp = False
        # automático, página limpa com letra miúda → quem lê é o PP-OCR. Para decidir, o Tesseract lê só uma
        # faixa do meio da página (antes lia a página inteira só para isso: ~30% do tempo da página limpa).
        if backend == "auto" and not tl.startswith(("rus", "ara", "chi")) and img.height >= 600 and ppocr_ready():
            y0, y1 = int(img.height * SAMPLE_BAND[0]), int(img.height * SAMPLE_BAND[1])
            sample = _lines_from_data(read(tl, img.crop((0, y0, img.width, y1)))[0], dy=y0)
            if prefer_ppocr(sample, img.height):
                try:
                    pp = _rapid_lines(img)
                except Exception:  # noqa: BLE001 — se o PP-OCR falhar, segue com o Tesseract
                    pp = []
                in_band = sum(ln["chars"] for ln in pp if y0 <= (ln["top"] + ln["bottom"]) / 2 <= y1)
                if in_band >= 0.7 * sum(ln["chars"] for ln in sample):     # leu a faixa tão bem quanto
                    return pp
                tried_pp = True
        data, conf, config = read(tl)
        preparo, conf_antes = "original", conf
        if adaptativo():                               # página fraca: relê com variantes e fica com a melhor leitura
            from . import preparo as _prep

            data, conf, preparo, conf_antes = _prep.escolher(img, data, conf, lambda im: read(tl, im)[:2])
        if lang.strip().lower() == AUTO_LANG:          # idioma automático: relê no idioma certo, se instalado
            alt = _auto_language(img, data, conf)
            if alt and alt != tl:
                data2, conf2, config2 = read(alt)
                if conf2 >= conf - 5 or alt.startswith(("rus", "ara", "chi")):
                    data, conf, config, tl = data2, conf2, config2, alt
        # letra miúda: a altura das palavras lidas diz o tamanho da letra; pequena para o Tesseract, a página é
        # ampliada (Lanczos: sem distorcer) com um realce suave de nitidez e lida de novo — fica a mais confiante
        scale = small_text_scale(data)
        if scale > 1 and os.environ.get("MARKINHO_OCR_UPSCALE", "1") != "0":
            try:
                data2, conf2 = _tess_data(upscale(img, scale), tl, config)
            except OcrTimeout:
                data2, conf2 = None, 0.0
            if data2 is not None and conf2 > conf + UPSCALE_GAIN:
                data, conf = scale_data(data2, 1 / scale), conf2
        # página de lado ou de cabeça para baixo: leitura ruim → detecta a orientação e refaz
        if enhance_img and conf < 60 and _has_osd():
            try:
                osd = pytesseract.image_to_osd(img, output_type=pytesseract.Output.DICT)
                rot = int(osd.get("rotate", 0))
            except Exception:  # noqa: BLE001
                rot = 0
            if rot:
                turned = img.rotate(-rot, expand=True)
                data2, conf2 = _tess_data(turned, tl, config)
                if conf2 > conf:
                    data = data2
        lines = _lines_from_data(data, mark=ilegivel_mode())
        if preparo != "original":
            for ln in lines:
                ln["preparo"], ln["conf_antes"] = preparo, conf_antes
        # automático: página limpa com letra miúda → o PP-OCR latino lê melhor (medido no olmOCR-bench)
        if backend == "auto" and not tried_pp and not tl.startswith(("rus", "ara", "chi")) \
                and prefer_ppocr(lines, img.height) and ppocr_ready():
            try:
                pp = _rapid_lines(img)
            except Exception:  # noqa: BLE001 — se o PP-OCR falhar, fica a leitura do Tesseract
                pp = []
            if sum(ln["chars"] for ln in pp) >= 0.7 * sum(ln["chars"] for ln in lines):
                return pp
        return lines
    return _rapid_lines(img)


SAMPLE_BAND = (0.35, 0.65)        # faixa da página que o Tesseract lê para decidir o leitor no automático


ILEGIVEL = "[não inteligível]"
ILEGIVEL_PALAVRA = 40       # palavra do Tesseract com confiança abaixo disso não é lida: sai marcada
ILEGIVEL_LINHA = 45         # leitores que só dão a confiança da linha (PP-OCR, manuscrito): linha abaixo disso é marcada


def adaptativo() -> bool:
    """Preparo adaptativo da imagem (opção ``ocr_adaptativo``; também ligado por ``ocr_ilegivel=reler``)."""
    return bool(_option("ocr_adaptativo", False)) or str(_option("ocr_ilegivel", "off")) == "reler"


def ilegivel_mode() -> str | None:
    """Opção ``ocr_ilegivel``: None (desligada), "palavra" (troca o trecho pelo marcador) ou "comentario" (mantém o
    texto lido e acrescenta o marcador como comentário). Nada é inventado: o que não se lê fica sinalizado."""
    v = str(_option("ocr_ilegivel", "off"))
    return "palavra" if v == "reler" else v if v in ("palavra", "comentario") else None


def mark_words(words: list[str], confs: list[float], mark: str | None) -> tuple[list[str], int]:
    """Aplica o marcador às palavras de baixa confiança (só palavras de 2+ letras/números, não pontuação solta).
    Marcadores vizinhos viram um só. Devolve (palavras, quantos trechos ficaram sinalizados)."""
    if not mark:
        return words, 0
    out: list[str] = []
    n = 0
    for w, c in zip(words, confs):
        if c < ILEGIVEL_PALAVRA and sum(ch.isalnum() for ch in w) >= 2:
            if mark == "comentario":
                out.append(f"{w} <!-- {ILEGIVEL} -->")
                n += 1
            elif not out or out[-1] != ILEGIVEL:
                out.append(ILEGIVEL)
                n += 1
        else:
            out.append(w)
    return out, n


def mark_line(ln: dict, mark: str | None) -> dict:
    """Marca uma linha inteira de leitor sem confiança por palavra (PP-OCR, manuscrito)."""
    if not mark or "unclear" in ln or ln.get("conf", 100.0) >= ILEGIVEL_LINHA or not ln["text"].strip():
        return ln
    text = ILEGIVEL if mark == "palavra" else f"{ln['text']} <!-- {ILEGIVEL} -->"
    return dict(ln, text=text, unclear=1)


def _lines_from_data(data: dict, dy: int = 0, mark: str | None = None) -> list[dict]:
    """Palavras do Tesseract agrupadas em linhas (``dy``: deslocamento vertical, para uma faixa recortada;
    ``mark``: ver ``mark_words``)."""
    groups: dict[tuple, list[int]] = {}
    for i, word in enumerate(data["text"]):
        if not word.strip() or float(data["conf"][i]) < 0:
            continue
        key = (data["block_num"][i], data["par_num"][i], data["line_num"][i])
        groups.setdefault(key, []).append(i)
    lines = []
    for idxs in groups.values():
        x0 = min(data["left"][i] for i in idxs)
        x1 = max(data["left"][i] + data["width"][i] for i in idxs)
        top = min(data["top"][i] for i in idxs) + dy
        bottom = max(data["top"][i] + data["height"][i] for i in idxs) + dy
        # altura típica das palavras (ignora letras como "g" e "j" esticando a caixa)
        heights = sorted(data["height"][i] for i in idxs)
        confs = [float(data["conf"][i]) for i in idxs]
        words, unclear = mark_words([data["text"][i] for i in idxs], confs, mark)
        lines.append({"text": cjk_join(" ".join(words)), "x0": x0, "x1": x1,
                      "top": top, "bottom": bottom, "height": heights[len(heights) // 2],
                      "conf": sum(confs) / len(confs), "chars": sum(len(data["text"][i]) for i in idxs),
                      "unclear": unclear})
    return lines


def prefer_ppocr(lines: list[dict], image_height: int) -> bool:
    """Regra do OCR automático, tirada do olmOCR-bench (121 páginas escaneadas): o PP-OCR ganha em página
    limpa (Tesseract já confiante, ≥ 75%) com letra pequena (altura típica < 2,4% da página). Em papel velho
    e manchado o Tesseract é melhor ou igual — fica com ele."""
    useful = [ln for ln in lines if ln["chars"] >= 3]
    if len(useful) < 3 or image_height <= 0:
        return False
    import statistics

    conf = statistics.mean(ln["conf"] for ln in useful)
    height = statistics.median(ln["height"] for ln in useful)
    return conf >= 75 and 0 < height / image_height < 0.024


_RAPID_LOCK = threading.Lock()


def _rapid_lines(img) -> list[dict]:
    import numpy as np

    # um PP-OCR por vez: ele já usa todos os núcleos numa página; vários ao mesmo tempo só disputam o processador
    # (medido: 3 juntos ficam mais lentos que um por vez). Os Tesseracts, de um núcleo cada, seguem em paralelo.
    with _RAPID_LOCK:
        items = [(ln.box, ln.text, ln.score) for ln in _rapid()(np.array(img.convert("RGB")))]
    lines = []
    for box, text, conf in items:
        xs = [p[0] for p in box]
        ys = [p[1] for p in box]
        lines.append({"text": text, "x0": min(xs), "x1": max(xs), "top": min(ys), "bottom": max(ys),
                      "height": max(ys) - min(ys), "conf": float(conf) * 100 if float(conf) <= 1 else float(conf),
                      "chars": len(text)})
    return lines


def ocr_words(img, backend: str = "auto", lang: str = "por+eng") -> list[dict]:
    """Palavras com posição (para ler a imagem como tabela). RapidOCR devolve trechos em vez de palavras."""
    be = pick_backend(backend)
    if be is None:
        raise RuntimeError(describe_status())
    if img.mode not in ("RGB", "L"):
        img = img.convert("RGB")
    if be != "tesseract":
        return ocr_lines(img, backend, lang)
    pytesseract = _pytesseract()

    pytesseract.pytesseract.tesseract_cmd = tesseract_cmd()
    if _option("ocr_enhance", True):
        img = enhance(img)
    data, _conf = _tess_data(img, _tess_lang(lang), "--psm 6")
    out = []
    for i, w in enumerate(data["text"]):
        if w.strip() and float(data["conf"][i]) >= 0:
            out.append({"text": w, "x0": data["left"][i], "x1": data["left"][i] + data["width"][i],
                        "top": data["top"][i], "bottom": data["top"][i] + data["height"][i],
                        "height": data["height"][i]})
    return out


def words_to_table(words: list[dict]) -> list[list[str]]:
    """Agrupa palavras em linhas (pela altura) e colunas (pelos espaços grandes, alinhados entre linhas)."""
    if not words:
        return []
    hs = sorted(max(1, w["bottom"] - w["top"]) for w in words)
    h = hs[len(hs) // 2]
    rows: list[list[dict]] = []
    for w in sorted(words, key=lambda w: (w["top"] + w["bottom"]) / 2):
        cy = (w["top"] + w["bottom"]) / 2
        if rows and abs(cy - rows[-1][0]["_cy"]) <= h * 0.6:
            rows[-1].append(w)
        else:
            w = dict(w)
            rows.append([w])
        rows[-1][0].setdefault("_cy", cy)
    cells_by_row = []
    for r in rows:
        r.sort(key=lambda w: w["x0"])
        cells, cur = [], [r[0]]
        for w in r[1:]:
            if w["x0"] - cur[-1]["x1"] > h * 1.2:          # espaço grande: nova célula
                cells.append(cur)
                cur = [w]
            else:
                cur.append(w)
        cells.append(cur)
        cells_by_row.append([(c[0]["x0"], " ".join(x["text"] for x in c)) for c in cells])
    starts = sorted(x for row in cells_by_row for x, _ in row)
    anchors: list[float] = []
    for x in starts:                                         # início das colunas, alinhado entre linhas
        if not anchors or x - anchors[-1] > h * 2:
            anchors.append(x)
    table = []
    for row in cells_by_row:
        line = [""] * len(anchors)
        for x, text in row:
            k = max(i for i, a in enumerate(anchors) if a <= x + h * 2)
            line[k] = (line[k] + " " + text).strip()
        table.append(line)
    return table


def ocr_code(img, backend: str = "auto", lang: str = "por+eng") -> str:
    """Texto mantendo espaços e quebras de linha (código, terminal)."""
    be = pick_backend(backend)
    if be is None:
        raise RuntimeError(describe_status())
    if be != "tesseract":
        return "\n".join(ln["text"] for ln in sorted(ocr_lines(img, backend, lang), key=lambda ln: ln["top"]))
    pytesseract = _pytesseract()

    pytesseract.pytesseract.tesseract_cmd = tesseract_cmd()
    if img.mode not in ("RGB", "L"):
        img = img.convert("RGB")
    data, _conf = _tess_data(img, _tess_lang(lang), "--psm 6 -c preserve_interword_spaces=1")
    words = [i for i, w in enumerate(data["text"]) if w.strip() and float(data["conf"][i]) >= 0]
    if not words:
        return ""
    # passo de um caractere (fonte de código é monoespaçada): cada palavra vai para a sua coluna
    long_words = [i for i in words if len(data["text"][i]) >= 3] or words
    cw = sorted(data["width"][i] / max(0.65, len(data["text"][i]) - 0.35)
                for i in long_words)[len(long_words) // 2] or 1
    groups: dict[tuple, list[int]] = {}
    for i in words:
        groups.setdefault((data["block_num"][i], data["par_num"][i], data["line_num"][i]), []).append(i)
    lines = sorted(groups.values(), key=lambda ix: min(data["top"][i] for i in ix))
    left = min(data["left"][i] for i in words)
    hs = sorted(data["height"][i] for i in words)
    lh = hs[len(hs) // 2] or 1
    out, prev_bottom = [], None
    for ix in lines:
        ix.sort(key=lambda i: data["left"][i])
        top = min(data["top"][i] for i in ix)
        if prev_bottom is not None and top - prev_bottom > lh * 1.2:
            out.append("")                                   # linha em branco entre blocos
        text = ""
        for i in ix:
            col = max(0, round((data["left"][i] - left) / cw))
            text += " " * max(1 if text else 0, col - len(text)) + data["text"][i]
        out.append(text.rstrip())
        prev_bottom = max(data["top"][i] + data["height"][i] for i in ix)
    return "\n".join(out)


def ocr_segments(img, backend: str = "auto", lang: str = "por+eng", scale: float = 1.0) -> list[dict]:
    """Linhas do OCR no formato de "segmento" do montador de PDF (coordenadas em pontos)."""
    segs = []
    for ln in ocr_lines(img, backend, lang):
        segs.append({"kind": "line", "text": ln["text"], "x0": ln["x0"] * scale, "x1": ln["x1"] * scale,
                     "top": ln["top"] * scale, "bottom": ln["bottom"] * scale,
                     # tamanho da fonte ~ altura da caixa da linha
                     "size": round(max(ln["height"] * scale * 0.95, 1), 1), "bold": False, "mono": False,
                     "conf": ln.get("conf", 100.0), "chars": ln.get("chars", len(ln["text"])),
                     "unclear": ln.get("unclear", 0), "preparo": ln.get("preparo"),
                     "conf_antes": ln.get("conf_antes")})
    return segs


def mean_confidence(segs: list[dict]) -> float | None:
    """Confiança média do OCR (0–100), ponderada pelo número de letras de cada linha."""
    total = sum(s.get("chars", 0) for s in segs if "conf" in s)
    if not total:
        return None
    return sum(s["conf"] * s.get("chars", 0) for s in segs if "conf" in s) / total
