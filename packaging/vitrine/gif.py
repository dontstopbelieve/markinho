# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 dontstopbelieve — Markinho
from PIL import Image, ImageDraw, ImageFont
import sys
V = str(__import__('pathlib').Path(__file__).resolve().parent / 'saida') + '/'
CAP = {
 "en": ["1  Drop a PDF, Word, Excel or scanned file", "2  Clean, editable text in seconds", "3  Check it against the original, side by side", "4  Hide names, IDs, e-mails and phones (LGPD/GDPR)"],
 "es": ["1  Suelte un PDF, Word, Excel o escaneado", "2  Texto limpio y editable en segundos", "3  Compárelo con el original, lado a lado", "4  Oculte nombres, documentos, correos y teléfonos"],
 "pt": ["1  Solte um PDF, Word, Excel ou escaneado", "2  Texto limpo e editável em segundos", "3  Confira com o original, lado a lado", "4  Esconda nomes, CPF, e-mails e telefones (LGPD)"],
}
FR = ["1_simples_vazio.png", "3_simples_pronto.png", "6_lado_a_lado.png", "7_anonimizado.png"]
bold = ImageFont.truetype("/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf", 26)
small = ImageFont.truetype("/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf", 18)
def build(lang):
    W = 1000; frames = []
    for i, (f, cap) in enumerate(zip(FR, CAP[lang])):
        im = Image.open(V + f"telas_{lang}/" + f).convert("RGB")
        im = im.resize((W, round(im.height * W / im.width)), Image.LANCZOS)
        band = 62
        out = Image.new("RGB", (W, im.height + band), "#0d47a1")
        out.paste(im, (0, band))
        d = ImageDraw.Draw(out)
        d.text((24, band / 2), cap, font=bold, fill="white", anchor="lm")
        d.text((W - 24, band / 2), "Markinho", font=small, fill="#bbdefb", anchor="rm")
        # pontinhos de progresso
        for k in range(4):
            x = W - 190 + k * 14
            d.ellipse((x, band / 2 - 4, x + 8, band / 2 + 4), fill="white" if k == i else "#5c85c9")
        frames.append(out)
    pal = [f.quantize(colors=128, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE) for f in frames]
    pal[0].save(V + f"demo_{lang}.gif", save_all=True, append_images=pal[1:], duration=[2200, 3000, 3200, 3600], loop=0, optimize=True)
    # site e README usam WebP sem perda (~60% do GIF, mesma imagem); o GIF fica para quem só aceita GIF
    pal[0].convert("RGBA").save(V + f"demo_{lang}.webp", save_all=True, append_images=[f.convert("RGBA") for f in pal[1:]],
                                duration=[2200, 3000, 3200, 3600], loop=0, lossless=True, method=6)
    frames[1].save(V + f"tela_{lang}.png")
for l in ("en", "pt", "es"): build(l)
