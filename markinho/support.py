# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 dontstopbelieve — Markinho
"""Apoie o Markinho: dados do Pix e o agradecimento em marcos de uso.

O agradecimento aparece no máximo uma vez em cada marco de páginas convertidas na janela principal
(`MILESTONES`; depois do último, a cada `STEP` páginas; arquivo sem páginas fixas conta 1), nunca no botão
direito, na pasta monitorada ou durante uma conversão, e some para sempre se a pessoa escolher “Não mostrar
de novo”. A contagem fica só nas configurações do computador.
"""
from __future__ import annotations

PIX_KEY = "1487d3bd-979f-482e-a83a-026329e0b143"
# BR Code (padrão do Banco Central) — nome no código: MARKINHO; o app do banco mostra o nome do recebedor
PIX_PAYLOAD = "00020126580014br.gov.bcb.pix01361487d3bd-979f-482e-a83a-026329e0b1435204000053039865802BR5908MARKINHO6006BRASIL62070503***63047522"
MILESTONES = (100, 500, 1000, 1500, 2000, 2500, 5000, 7000, 10000, 15000, 20000, 25000, 30000)
STEP = 5000                      # depois do último marco: a cada 5.000 páginas


def pix_crc_ok(payload: str = PIX_PAYLOAD) -> bool:
    """Confere o código de checagem (CRC16-CCITT) do Pix copia e cola."""
    body, crc = payload[:-4], payload[-4:]
    value = 0xFFFF
    for b in body.encode():
        value ^= b << 8
        for _ in range(8):
            value = ((value << 1) ^ 0x1021) if value & 0x8000 else (value << 1)
            value &= 0xFFFF
    return f"{value:04X}" == crc


def milestone_for(pages: int) -> int:
    """Maior marco já atingido com `pages` páginas (0 se nenhum)."""
    if pages >= MILESTONES[-1]:
        return pages // STEP * STEP if pages >= MILESTONES[-1] + STEP else MILESTONES[-1]
    return max((m for m in MILESTONES if m <= pages), default=0)


def count_conversion(settings, pages: int = 1) -> int | None:
    """Soma as páginas de uma conversão concluída. Devolve o marco atingido agora ou None."""
    n = int(settings.value("stats/pages", 0) or 0) + max(1, int(pages))
    settings.setValue("stats/pages", n)
    settings.setValue("stats/converted", int(settings.value("stats/converted", 0) or 0) + 1)
    if settings.value("support/never", False, type=bool):
        return None
    m = milestone_for(n)
    if m > int(settings.value("support/page_mark", 0) or 0):
        settings.setValue("support/page_mark", m)
        return m
    return None
