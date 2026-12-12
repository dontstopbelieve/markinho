# Vitrine: telas, animação e prévia do GitHub

Gera as imagens de `docs/img/` (README e site) a partir da janela **de verdade** do Markinho.

```bash
cd packaging/vitrine && mkdir -p saida && cd saida
pip install reportlab                      # só para criar os PDFs de exemplo (não vai no programa)
python ../amostra.py && python ../amostra_pt.py && python ../amostra_es.py
cd .. && for l in en pt es; do for m in main anon; do QT_QPA_PLATFORM=offscreen python telas.py $l $m; done; done
python gif.py                              # saida/demo_{en,pt,es}.webp (e .gif)
```

- `amostra*.py`: contrato de exemplo (dados fictícios; CPFs com dígito verificador válido).
- `telas.py LÍNGUA [anon]`: abre a janela sem tela, converte o exemplo e salva as telas (Simples, Completo com o
  original ao lado e, com `anon`, o texto anonimizado). **Apaga as configurações salvas do Markinho** deste usuário:
  rode numa máquina de teste.
- `gif.py`: monta a animação com legendas (1000 px de largura, 4 passos).
- `previa.html`: imagem de prévia 1280×640 (Settings › Social preview no GitHub). Copie `markinho.svg` (de
  `packaging/icons/`) e uma tela como `shot.png` para a mesma pasta e tire um print de 1280×640 (Playwright).

Depois copie para `docs/img/` em **WebP sem perda** (as telas reduzidas a 1000 px; `Image.save(..., "WEBP", lossless=True, method=6)`):
metade do tamanho do PNG/GIF, mesma imagem. Só `icon.png` e `social_preview.png` continuam PNG (o GitHub exige).
