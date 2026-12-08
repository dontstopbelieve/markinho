"""Títulos no PDF nativo (melhoria medida no opendataloader-bench, 08/12/2026): negrito “-Medi” das fontes Nimbus,
título curto em negrito terminado em “:” e título numerado colado no começo do parágrafo."""
from pathlib import Path

import pytest

from markinho.core import convert
from markinho.pdf import _BOLD_RE

pytest.importorskip("reportlab")

TEXT = ("Este é um parágrafo comum do relatório, com várias palavras para formar uma linha inteira de texto e "
        "mais algumas para quebrar a linha e continuar logo abaixo, como acontece no corpo do documento.")


def test_negrito_medi_das_fontes_nimbus():
    for font in ("NimbusRomNo9L-Medi", "ABCDEF+NimbusRomNo9L-MediItal", "NimbusSanL-Bold", "Arial-BoldMT"):
        assert _BOLD_RE.search(font), font
    for font in ("NimbusRomNo9L-Regu", "Roboto-Medium", "Inter-Medium", "Montserrat-MediumItalic"):
        assert not _BOLD_RE.search(font), font                 # “Medium” de outras famílias não é negrito


def _doc(target: Path) -> Path:
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.styles import ParagraphStyle
    from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer

    body = ParagraphStyle("b", fontName="Helvetica", fontSize=10, leading=13)
    bold = ParagraphStyle("h", fontName="Helvetica-Bold", fontSize=10, leading=13)
    story = [
        Paragraph("Procedimento:", bold), Spacer(1, 4), Paragraph(TEXT, body), Spacer(1, 10),
        Paragraph("Esta frase inteira em negrito tem palavras demais para ser um rótulo:", bold), Spacer(1, 4),
        Paragraph(TEXT, body), Spacer(1, 10),
        Paragraph("<b>4.2 Resultados Principais</b> O texto do parágrafo começa na mesma linha do título e " + TEXT,
                  body), Spacer(1, 10),
        Paragraph("<b>Estudo dos dados.</b> Abertura em negrito sem número continua sendo parágrafo, " + TEXT, body),
        Spacer(1, 10), Paragraph("6: end while", bold), Spacer(1, 4), Paragraph(TEXT, body),
    ]
    SimpleDocTemplate(str(target), pagesize=A4).build(story)
    return target


def test_titulos_novos(tmp_path):
    md = convert(_doc(tmp_path / "relatorio.pdf"), "native").markdown
    heads = [ln for ln in md.splitlines() if ln.startswith("#")]
    assert any(h.endswith(" Procedimento:") for h in heads)                       # rótulo curto em negrito
    assert not any("palavras demais" in h for h in heads)                         # frase longa com “:” não
    assert any(h.endswith(" 4.2 Resultados Principais") for h in heads)           # colado no parágrafo
    assert not any("O texto do parágrafo" in h for h in heads)                    # o resto não vai junto
    assert "O texto do parágrafo começa na mesma linha do título" in " ".join(md.split())   # nada some
    assert not any("Estudo dos dados" in h for h in heads)                        # sem número: só destaque
    assert not any("end while" in h for h in heads)                               # linha de algoritmo
    flat = " ".join(md.split())
    assert flat.index("4.2 Resultados Principais") < flat.index("O texto do parágrafo")   # ordem mantida
