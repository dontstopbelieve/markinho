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
    """Modelos do Docling: layout e tabelas (embutidos na COMPLETA) e/ou fórmulas (pacote Fórmulas)."""
    from docling.utils.model_downloader import download_models

    with online_for_download():
        download_models(output_dir=target, progress=False, with_layout=layout, with_tableformer=layout,
                        with_code_formula=formula, with_picture_classifier=False, with_rapidocr=False)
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
