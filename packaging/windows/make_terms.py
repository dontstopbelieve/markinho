# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 dontstopbelieve — Markinho
"""Gera os termos de uso do instalador do Windows (termos.rtf, termos_en.rtf, termos_es.rtf).

O mesmo conteúdo nos três idiomas; o instalador mostra o do idioma escolhido. Rode depois de mudar o texto:
    python packaging/windows/make_terms.py
"""
from __future__ import annotations

from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = "https://github.com/dontstopbelieve/markinho"

TERMS = {
    "pt": {
        "title": "Markinho — Termos de uso",
        "paras": [
            ("Software livre e gratuito.", " O Markinho é distribuído sob a licença GNU Affero General Public "
             "License, versão 3 (AGPL-3.0); o texto completo está no arquivo LICENSE, na pasta de instalação, e o "
             f"código-fonte em {REPO}."),
            ("", "O Markinho é fornecido \"como está\", sem garantias de qualquer tipo. Use por sua conta e risco. "
             "É um projeto pessoal, sem garantia de atualizações ou suporte."),
            ("Funciona sem internet.", " O Markinho foi feito para converter no seu computador, sem precisar "
             "acessar nada fora dele, e não tem função de envio de documentos. A descrição de imagens por IA usa "
             "apenas o Ollama local, se você o tiver instalado. Os pacotes extras opcionais (idiomas do OCR, "
             "fórmulas) só são baixados se você pedir. O que acontece com os arquivos depois de salvos (pastas "
             "sincronizadas com a nuvem, backup, antivírus, e-mail ou serviços de IA onde você colar o texto) "
             "depende do seu computador e de outros programas e fica fora do controle do Markinho."),
            ("Anonimização.", " A opção “Anonimizar dados pessoais” é uma ajuda automática e nunca é 100%. O "
             "Markinho não se responsabiliza por dados que deixarem de ser encontrados ou que forem trocados por "
             "engano; cabe ao usuário revisar o arquivo anonimizado antes de qualquer uso ou compartilhamento."),
        ],
        "third": "Componentes de terceiros incluídos (cada um sob a sua própria licença):",
        "items": [
            "Qt / PySide6 — LGPL-3.0",
            "Pandoc — GPL-2.0 ou posterior (programa separado; código-fonte em pandoc.org)",
            "Tesseract OCR e seus dados de idioma — Apache-2.0",
            "RapidOCR e modelos PP-OCR (PaddleOCR) — Apache-2.0; ONNX Runtime — MIT; OpenCV — Apache-2.0; "
            "NumPy — BSD",
            "pypdf, pdfplumber, python-docx, openpyxl, python-pptx, Beautiful Soup, markdownify, Markdown, ftfy, "
            "mdformat — licenças BSD/MIT/Apache",
            "Python — PSF License",
            "Somente na edição COMPLETA: Docling (MIT) e seus modelos (licenças permissivas), PyTorch (BSD), "
            "Transformers (Apache-2.0), MarkItDown (MIT)",
        ],
        "full": "A lista completa está no arquivo THIRD_PARTY_LICENSES.md, na pasta de instalação.",
        "more": f"Mais informações: {REPO}",
    },
    "en": {
        "title": "Markinho — Terms of use",
        "paras": [
            ("Free and open-source software.", " Markinho is distributed under the GNU Affero General Public "
             "License, version 3 (AGPL-3.0); the full text is in the LICENSE file, in the installation folder, and "
             f"the source code is at {REPO}."),
            ("", "Markinho is provided \"as is\", without warranties of any kind. Use it at your own risk. It is a "
             "personal project, with no guarantee of updates or support."),
            ("Works without internet.", " Markinho was made to convert on your computer, with no need to access "
             "anything outside it, and has no feature that sends documents. AI image description only uses the "
             "local Ollama, if you have it installed. The optional extra packs (OCR languages, formulas) are only "
             "downloaded if you ask. What happens to files after they are saved (folders synced to the cloud, "
             "backups, antivirus, e-mail or AI services where you paste the text) depends on your computer and "
             "other programs and is outside Markinho's control."),
            ("Anonymization.", " The “Anonymize personal data” option is an automatic aid and is never 100%. "
             "Markinho is not responsible for data that is not found or that is replaced by mistake; it is up to "
             "the user to review the anonymized file before any use or sharing."),
        ],
        "third": "Third-party components included (each under its own license):",
        "items": [
            "Qt / PySide6 — LGPL-3.0",
            "Pandoc — GPL-2.0 or later (separate program; source code at pandoc.org)",
            "Tesseract OCR and its language data — Apache-2.0",
            "RapidOCR and PP-OCR models (PaddleOCR) — Apache-2.0; ONNX Runtime — MIT; OpenCV — Apache-2.0; "
            "NumPy — BSD",
            "pypdf, pdfplumber, python-docx, openpyxl, python-pptx, Beautiful Soup, markdownify, Markdown, ftfy, "
            "mdformat — BSD/MIT/Apache licenses",
            "Python — PSF License",
            "COMPLETE edition only: Docling (MIT) and its models (permissive licenses), PyTorch (BSD), "
            "Transformers (Apache-2.0), MarkItDown (MIT)",
        ],
        "full": "The full list is in the THIRD_PARTY_LICENSES.md file, in the installation folder.",
        "more": f"More information: {REPO}",
    },
    "es": {
        "title": "Markinho — Términos de uso",
        "paras": [
            ("Software libre y gratuito.", " Markinho se distribuye bajo la licencia GNU Affero General Public "
             "License, versión 3 (AGPL-3.0); el texto completo está en el archivo LICENSE, en la carpeta de "
             f"instalación, y el código fuente en {REPO}."),
            ("", "Markinho se ofrece \"tal cual\", sin garantías de ningún tipo. Úselo bajo su propia "
             "responsabilidad. Es un proyecto personal, sin garantía de actualizaciones ni soporte."),
            ("Funciona sin internet.", " Markinho se hizo para convertir en su equipo, sin necesidad de acceder a "
             "nada fuera de él, y no tiene ninguna función que envíe documentos. La descripción de imágenes por IA "
             "solo usa el Ollama local, si lo tiene instalado. Los paquetes extra opcionales (idiomas del OCR, "
             "fórmulas) solo se descargan si usted lo pide. Lo que pasa con los archivos después de guardados "
             "(carpetas sincronizadas con la nube, copias de seguridad, antivirus, correo o servicios de IA donde "
             "pegue el texto) depende de su equipo y de otros programas y queda fuera del control de Markinho."),
            ("Anonimización.", " La opción “Anonimizar datos personales” es una ayuda automática y nunca es "
             "100 %. Markinho no se responsabiliza por datos que no se encuentren o que se reemplacen por error; "
             "corresponde al usuario revisar el archivo anonimizado antes de cualquier uso o envío."),
        ],
        "third": "Componentes de terceros incluidos (cada uno bajo su propia licencia):",
        "items": [
            "Qt / PySide6 — LGPL-3.0",
            "Pandoc — GPL-2.0 o posterior (programa aparte; código fuente en pandoc.org)",
            "Tesseract OCR y sus datos de idioma — Apache-2.0",
            "RapidOCR y modelos PP-OCR (PaddleOCR) — Apache-2.0; ONNX Runtime — MIT; OpenCV — Apache-2.0; "
            "NumPy — BSD",
            "pypdf, pdfplumber, python-docx, openpyxl, python-pptx, Beautiful Soup, markdownify, Markdown, ftfy, "
            "mdformat — licencias BSD/MIT/Apache",
            "Python — PSF License",
            "Solo en la edición COMPLETA: Docling (MIT) y sus modelos (licencias permisivas), PyTorch (BSD), "
            "Transformers (Apache-2.0), MarkItDown (MIT)",
        ],
        "full": "La lista completa está en el archivo THIRD_PARTY_LICENSES.md, en la carpeta de instalación.",
        "more": f"Más información: {REPO}",
    },
}

FILES = {"pt": "termos.rtf", "en": "termos_en.rtf", "es": "termos_es.rtf"}


def rtf_escape(text: str) -> str:
    """Texto → RTF: barras e chaves escapadas, letras fora do ASCII como \\uN? (o RTF só aceita ASCII)."""
    out = []
    for ch in text:
        if ch in "\\{}":
            out.append("\\" + ch)
        elif ord(ch) < 128:
            out.append(ch)
        else:
            code = ord(ch)
            out.append(f"\\u{code if code < 32768 else code - 65536}?")
    return "".join(out)


def build(lang: str) -> str:
    t = TERMS[lang]
    parts = ["{\\rtf1\\ansi\\ansicpg1252\\deff0{\\fonttbl{\\f0 Segoe UI;}}\\f0\\fs20",
             "{\\b " + rtf_escape(t["title"]) + "}\\par\\par"]
    for bold, rest in t["paras"]:
        head = ("{\\b " + rtf_escape(bold) + "}") if bold else ""
        parts.append(head + rtf_escape(rest) + "\\par\\par")
    parts.append("{\\b " + rtf_escape(t["third"]) + "}\\par")
    for item in t["items"]:
        parts.append("\\bullet  " + rtf_escape(item) + "\\par")
    parts.append("\\par" + rtf_escape(t["full"]) + "\\par\\par")
    parts.append(rtf_escape(t["more"]) + "\\par")
    parts.append("}")
    return "\n".join(parts) + "\n"


def main() -> None:
    for lang, name in FILES.items():
        (HERE / name).write_text(build(lang), encoding="ascii")
        print("→", HERE / name)


if __name__ == "__main__":
    main()
