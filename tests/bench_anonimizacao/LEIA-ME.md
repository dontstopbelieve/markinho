# Medição da anonimização (22/12/2026)

Ferramenta de desenvolvimento, fora da suíte de testes e do instalador. Os textos são **sintéticos** (nomes, CPFs, CNPJs e
cartões inventados, com dígito verificador válido); nenhuma pessoa real.

```bash
cd tests/bench_anonimizacao && python gerar.py          # cria dataset.json (220 textos, 700 dados, 250 “iscas”) e dificil.json (180 textos)
python medir.py markinho                                # precisa do pacote extra Nomes para os nomes sem pista
python medir.py markinho dificil                        # conjunto difícil (OCR, tabela, maiúsculas…)
# comparação (só desenvolvimento; instale por conta própria: pip install presidio-analyzer spacy
#             && python -m spacy download pt_core_news_lg):
python medir.py presidio       # Presidio como vem
python medir.py presidio_br    # Presidio + reconhecedores por padrão de texto escritos para CPF/CNPJ/CEP/processo
```

“Vazou” = sobrou o dado (ou qualquer parte do nome) no texto de saída. “Iscas” = números e termos que **não** são dados
pessoais (CPF com dígito errado, artigo de lei…): contam quando foram escondidos sem motivo.

**Limite honesto:** os textos foram escritos por nós, perto do que o Markinho reconhece (pistas como “réu”, “RG”,
“nascido em”). O número dele é, portanto, otimista; texto real é mais bagunçado. Serve para comparar versões e achar
buracos, não como nota final.
