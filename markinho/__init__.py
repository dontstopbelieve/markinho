# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 dontstopbelieve — Markinho
"""Markinho — Conversor Markdown: documentos (PDF, DOCX, XLSX, PPTX, HTML, CSV…) para Markdown e vice-versa."""
import os as _os

# O ONNX Runtime (PP-OCR, tabelas, Magika do MarkItDown, Docling) envia telemetria para a Microsoft já ao ser
# importado e grava um identificador em ~/.cache/Microsoft. Esta variável desliga as duas coisas; precisa valer
# antes de qualquer importação dele, por isso fica aqui e não pode ser desligada por fora (ver SEGURANCA.md).
_os.environ["ORT_DISABLE_TELEMETRY"] = "1"
# Bibliotecas de IA (Hugging Face, Transformers, Docling): nunca procurar nada na internet nem mandar estatística.
# O programa não baixa modelos; só a montagem dos instaladores baixa (packaging/baixar_modelos.py, fora do programa).
for _k in ("HF_HUB_OFFLINE", "TRANSFORMERS_OFFLINE", "HF_DATASETS_OFFLINE", "HF_HUB_DISABLE_TELEMETRY",
           "DO_NOT_TRACK", "DISABLE_TELEMETRY", "HF_HUB_DISABLE_IMPLICIT_TOKEN"):
    _os.environ[_k] = "1"
from .core import ConversionResult, ConversionError, convert, supported_extensions

__version__ = "3.0.0"
__all__ = ["convert", "ConversionResult", "ConversionError", "supported_extensions"]
