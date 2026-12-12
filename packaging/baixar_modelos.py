# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 dontstopbelieve — Markinho
"""Downloads de modelos usados só na montagem dos instaladores e nos testes do CI.

Este arquivo NÃO vai nos instaladores: o Markinho não tem nenhum código que baixe modelos (decidido em 12/12/2026:
o usuário não dá ordem para o programa mudar o próprio funcionamento). Os modelos entram embutidos no instalador
ou em pacotes oficiais, conferidos pelo SHA-256.

Uso no terminal (ambiente de desenvolvimento):  python packaging/baixar_modelos.py ppocr [PASTA]
"""
from __future__ import annotations

import hashlib
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))


# Versões fixas (commit) de tudo o que a montagem baixa de fora. Mudar aqui = item novo no portão
# (packaging/atualizar): testes, rede, licença e benchmarks antes de entrar numa versão do programa.
FIXOS = {
    "docling-layout": ("docling-project/docling-layout-heron", "8f39ad3c0b4c58e9c2d2c84a38465abf757272d8"),
    "docling-tabelas": ("docling-project/docling-models", "fc0f2d45e2218ea24bce5045f58a389aed16dc23"),   # tag v2.3.0
    "docling-formulas": ("docling-project/CodeFormulaV2", "ecedbe111d15c2dc60bfd4a823cbe80127b58af4"),
    "tessdata_fast": ("tesseract-ocr/tessdata_fast", "87416418657359cb625c412a48b6e1d6d41c29bd"),
    "tessdata_best": ("tesseract-ocr/tessdata_best", "e12c65a915945e4c28e237a9b52bc4a8f39a0cec"),
}


def tessdata_url(kind: str, lang: str) -> str:
    """Endereço de um idioma do Tesseract no commit fixado (kind: "fast" ou "best")."""
    repo, commit = FIXOS[f"tessdata_{kind}"]
    return f"https://raw.githubusercontent.com/{repo}/{commit}/{lang}.traineddata"


def fetch_checked(files: dict[str, tuple[str, str | None]], target: Path, label: str) -> Path:
    """Baixa cada arquivo (nome → (endereço, SHA-256)) e confere; arquivo diferente é apagado e a montagem para."""
    import urllib.request

    target.mkdir(parents=True, exist_ok=True)
    for name, (url, sha) in files.items():
        dest = target / name
        if dest.is_file() and (sha is None or hashlib.sha256(dest.read_bytes()).hexdigest() == sha):
            continue
        part = target / (name + ".part")
        urllib.request.urlretrieve(url, part)
        if sha is not None and hashlib.sha256(part.read_bytes()).hexdigest() != sha:
            part.unlink()
            raise RuntimeError(f"{label}: {name} não confere (SHA-256)")
        os.replace(part, dest)
    return target


class online_for_download:
    """Libera, só durante o download da montagem, o acesso que markinho/__init__.py bloqueia (Hugging Face)."""
    KEYS = ("HF_HUB_OFFLINE", "TRANSFORMERS_OFFLINE", "HF_DATASETS_OFFLINE")

    def __enter__(self):
        self.old = {k: os.environ.get(k) for k in self.KEYS}
        for k in self.KEYS:
            os.environ[k] = "0"
        self._flag(False)

    def __exit__(self, *exc):
        for k, v in self.old.items():
            os.environ[k] = v if v is not None else "1"
        self._flag(True)

    @staticmethod
    def _flag(value: bool) -> None:
        const = sys.modules.get("huggingface_hub.constants")
        if const is not None and hasattr(const, "HF_HUB_OFFLINE"):
            const.HF_HUB_OFFLINE = value


def docling(target: Path, *, layout: bool, formula: bool) -> Path:
    """Modelos do Docling nos commits fixados: layout e tabelas (embutidos na COMPLETA) e/ou fórmulas (pacote
    Fórmulas). Cada um vai para a pasta com o nome que o Docling procura (repo com "--")."""
    from docling.models.utils.hf_model_download import download_hf_model

    keys = (["docling-layout", "docling-tabelas"] if layout else []) + (["docling-formulas"] if formula else [])
    target.mkdir(parents=True, exist_ok=True)
    with online_for_download():
        for key in keys:
            repo, commit = FIXOS[key]
            download_hf_model(repo_id=repo, revision=commit, local_dir=target / repo.replace("/", "--"),
                              progress=False)
    return target


def ppocr(target: Path) -> Path:
    """PP-OCR latino oficial (Hugging Face, Apache-2.0) em versões fixas, conferido arquivo por arquivo."""
    import yaml

    from markinho.ocr import PPOCR_DICT, PPOCR_FILES

    fetch_checked(dict(PPOCR_FILES), target, "PP-OCR")
    conf = yaml.safe_load((target / "rec.yml").read_text(encoding="utf-8"))
    (target / PPOCR_DICT).write_text("\n".join(conf["PostProcess"]["character_dict"]), encoding="utf-8")
    return target


def nomes(target: Path) -> Path:
    """Modelo de nomes (pacote Nomes) na versão fixa."""
    from markinho import nomes as mod

    files = {n: (mod.MODEL_URL + n, sha) for n, sha in mod.MODEL_FILES.items()}
    return fetch_checked(files, target, mod.MODEL_REPO)


def slanet(target: Path) -> Path:
    """SLANet-plus (tabelas): baixa, confere e divide em codificador (OpenCV) e pesos do decodificador (NumPy)."""
    from markinho import tablemodel as mod

    files = {n: (mod.MODEL_URL + n, sha) for n, sha in mod.MODEL_FILES.items()}
    fetch_checked(files, target, "SLANet-plus")
    mod.split(target)
    return target


def main(argv: list[str]) -> int:
    if len(argv) < 1 or argv[0] not in ("ppocr",):
        print(__doc__, file=sys.stderr)
        return 2
    from markinho.models import models_dir

    target = Path(argv[1]) if len(argv) > 1 else models_dir() / "ppocr"
    print("PP-OCR latino:", ppocr(target))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
