# Teste de estrutura de PDF (28/12/2026)

Mede se o Markinho mantém a **estrutura** em PDFs difíceis: duas colunas, cabeçalho e rodapé repetidos, tabela com
célula mesclada e tabela que continua na página seguinte, recibo (texto disperso), página escaneada e livro longo.
Métricas automáticas (sem IA como juiz): ordem das cláusulas, títulos e níveis, células de tabela, palavras do recibo,
segundos por página e pico de memória.

```
python tests/bench_pdf_estrutura/gerar.py pasta
python tests/bench_pdf_estrutura/medir.py pasta --json resultado.json
```

## Resultado (28/12/2026, 2 núcleos, sem pacotes extras)

| Caso | Resultado |
|---|---|
| Duas colunas, PDF digital | 24/24 cláusulas, ordem certa, 2/2 títulos com níveis certos |
| Duas colunas, escaneado (OCR) | 24/24 cláusulas, ordem certa, 100% das frases inteiras (antes do suavizamento: 87,5%, “mês” saía “més”) |
| Cabeçalho/rodapé | corpo 100%; as 4 linhas repetidas **ficam** no padrão e saem com `pdf_strip_headers` |
| Tabelas (célula mesclada + continuação) | 100% das células; 2 tabelas, como esperado |
| Recibo digital e escaneado | 100% das palavras |
| Livro de texto, 60 páginas | 0,08 s por página; pico de 432 MB; 60/60 capítulos |

## O que este teste achou

- **Defeito real, corrigido:** o realce de imagem do OCR (`ocr.enhance`) cortava 1% das cores dos dois lados; numa
  página com pouca tinta (recibo, formulário) isso apagava o texto e a página saía vazia. Agora só corta o lado claro.
  Teste: `tests/test_ocr.py`.
- **Segundo ajuste:** a página escaneada passou a ser desenhada com suavização (`antialias`) antes do OCR. No olmOCR-bench
  (160 páginas): letra miúda 66,3% → 70,4% (6 páginas melhores, nenhuma pior); escaneado antigo 21,3% → 20,7% (−3 de 526).
- Meus primeiros PDFs tinham erros (colunas sobrepostas, texto fora da página): o teste só vale com o gerador corrigido.

## Limites (leia antes de citar números)

- Os PDFs são **sintéticos e escritos por nós**: o resultado é otimista e serve para achar defeitos e acompanhar a
  evolução. **Não compara com outras ferramentas** e não deve virar "melhor que X".
- Não cobre PDF de verdade com ruído, fórmulas, letra manuscrita nem tabela sem linhas.
- O pico de memória é do processo inteiro (inclui o Python e as bibliotecas).
