# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 dontstopbelieve — Markinho
"""Preparo adaptativo da imagem para o OCR (decidido em 13/12/2026).

Páginas ruins (letra borrada, contraste fraco, papel manchado) às vezes saem melhores se a imagem for tratada
antes — mas cada tratamento ajuda uma página e atrapalha outra. Aqui a página diz qual usar: o Markinho lê a
original e, se a leitura ficou fraca, **lê de novo** com algumas variantes da imagem e fica com a que o próprio
OCR devolveu com mais letras confiáveis. A escolha usa só o que o leitor respondeu (nunca um gabarito) e nada é
inventado: cada variante é uma leitura real da mesma página. Escrito por nós, só com OpenCV/NumPy.
"""
from __future__ import annotations

NITIDEZ_BAIXA = 60.0       # variância do Laplaciano abaixo disso: imagem borrada
CONTRASTE_BAIXO = 110      # (percentil 98 − percentil 2) abaixo disso: página desbotada
CONF_TESTAR = 78.0         # só testa variantes se a confiança média da leitura original ficou abaixo disso
MAX_TESTES = 3             # no máximo 3 releituras extras por página (custo: até 4× o tempo nas páginas ruins)
GANHO_MINIMO = 1.04        # a variante só vence se tiver 4% mais letras confiáveis que a original

VARIANTES = ("clahe", "nitidez", "binaria", "fundo")


def disponivel() -> bool:
    try:
        import cv2  # noqa: F401
        import numpy  # noqa: F401
    except ImportError:
        return False
    return True


def perfil(img) -> dict:
    """Medidas baratas da página: nitidez (Laplaciano), contraste e quanto o fundo varia de um canto a outro."""
    import cv2
    import numpy as np

    g = np.asarray(img.convert("L"))
    h, w = g.shape
    k = min(1.0, 1200 / max(h, w))
    if k < 1:
        g = cv2.resize(g, None, fx=k, fy=k, interpolation=cv2.INTER_AREA)
    lap = float(cv2.Laplacian(g, cv2.CV_64F).var())
    p2, p98 = np.percentile(g, (2, 98))
    blocos = cv2.resize(g, (4, 4), interpolation=cv2.INTER_AREA).astype(float)
    return {"nitidez": lap, "contraste": float(p98 - p2), "fundo": float(blocos.max() - blocos.min())}


def ordem(p: dict) -> list[str]:
    """Variantes a testar, das mais prováveis de ajudar para as menos, conforme o perfil da página."""
    pri: list[str] = []
    if p["fundo"] > 40 or p["contraste"] < CONTRASTE_BAIXO:
        pri += ["fundo", "clahe"]
    if p["nitidez"] < NITIDEZ_BAIXA:
        pri += ["nitidez"]
    pri += ["binaria", "clahe", "nitidez", "fundo"]
    out: list[str] = []
    for v in pri:
        if v not in out:
            out.append(v)
    return out[:MAX_TESTES]


def preparar(img, nome: str):
    """A imagem tratada (tons de cinza, mesmo tamanho: as posições das linhas continuam valendo)."""
    import cv2
    import numpy as np
    from PIL import Image

    g = np.asarray(img.convert("L"))
    if nome == "clahe":
        g = cv2.createCLAHE(clipLimit=3.0, tileGridSize=(8, 8)).apply(g)
    elif nome == "nitidez":
        fino = cv2.GaussianBlur(g, (0, 0), 2.0)
        g = cv2.addWeighted(g, 1.8, fino, -0.8, 0)
    elif nome == "binaria":
        g = cv2.adaptiveThreshold(g, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C, cv2.THRESH_BINARY, 51, 15)
    elif nome == "fundo":                       # divide pelo fundo estimado: tira manchas e sombras
        fundo = cv2.GaussianBlur(cv2.dilate(g, np.ones((15, 15), np.uint8)), (0, 0), 30)
        g = cv2.divide(g, np.maximum(fundo, 1), scale=255)
        g = cv2.normalize(g, None, 0, 255, cv2.NORM_MINMAX)
    else:
        raise ValueError(nome)
    return Image.fromarray(g)


def evidencia(data: dict) -> float:
    """Quantas letras o leitor leu com confiança, menos meio ponto por letra lida com pouca (só o que ele
    respondeu: palavra a palavra, sem dicionário e sem gabarito)."""
    total = 0.0
    for w, c in zip(data["text"], data["conf"]):
        n = sum(ch.isalnum() for ch in w)
        if not n:
            continue
        c = float(c)
        if c >= 60:
            total += n
        elif 0 <= c < 30:
            total -= 0.5 * n
    return total


def escolher(img, data: dict, conf: float, ler) -> tuple[dict, float, str, float]:
    """Relê a página com variantes e devolve ``(data, conf, nome, conf_original)``. ``ler(imagem)`` devolve
    ``(data, conf)``. Fica com a original quando nenhuma variante ganha por margem clara."""
    if conf >= CONF_TESTAR or not disponivel():
        return data, conf, "original", conf
    melhor = (evidencia(data) * GANHO_MINIMO, data, conf, "original")
    try:
        for nome in ordem(perfil(img)):
            d, c = ler(preparar(img, nome))
            ev = evidencia(d)
            if ev > melhor[0]:
                melhor = (ev, d, c, nome)
    except ImportError:
        pass
    _, d, c, nome = melhor
    return d, c, nome, conf
