# Mapa de atualização do Markinho

Tudo o que o Markinho usa de fora (pacotes, modelos, programas, ações do GitHub) e tudo o que é nosso e pode ser
ajustado ou treinado. Nada entra sozinho: **busca → candidato → portão → aprovação do dono → trava**.

Por que existe: até 09/12/2026 as dependências só tinham versão mínima (`>=`); cada montagem pegava a mais nova sem
teste nenhum. Foi assim que o ONNX Runtime 1.29, que manda telemetria para a Microsoft, entrou sem ninguém ver.

## As peças

| Arquivo | O que faz |
|---|---|
| `mapa.json` | Inventário: de onde vem cada item, onde o Markinho usa, quais portões precisa passar, riscos |
| `verificar.py` | Busca versões novas (PyPI, Hugging Face, GitHub) e lista os candidatos. Roda toda segunda no GitHub (`.github/workflows/atualizacoes.yml`) e atualiza uma issue |
| `portao.py` | Testa um candidato: testes, rede, telemetria, licença, qualidade (benchmarks), sem viés de treino. Veredito: APROVADO / SEM GANHO / REPROVADO |
| `travar.py` | Depois do “sim” do dono, grava as versões exatas em `restricoes.txt` |
| `restricoes.txt` | Versões aprovadas; o GitHub instala sempre com `-c packaging/atualizar/restricoes.txt` |
| `../tesseract/VERSAO.md` | Roteiro próprio do Tesseract montado por nós |

## Roteiro para uma versão nova de fora

1. Ler a issue “Atualizações disponíveis” (ou rodar `python packaging/atualizar/verificar.py`).
2. Num ambiente de teste, instalar só o candidato (ex.: `pip install pdfplumber==0.11.11`).
3. `python packaging/atualizar/portao.py --candidato "pdfplumber 0.11.11"` (com `--tipo seguranca` se for correção de
   falha; com `--montado <pasta>` depois de montar o programa).
4. Só seguir se o veredito for **APROVADO**: melhorou pelo menos uma medida e nenhuma piorou além da tolerância
   (correção de segurança pode entrar sem ganho, desde que nada piore).
5. Dono aprova → `portao.py ... --aceitar` (guarda as notas novas como referência) → `python packaging/atualizar/travar.py`
   → commit com o relatório do portão resumido.

## Pacotes extras e versões do programa (regra de 12/12/2026)

- Cada pacote tem **versão própria** (`Pack.version` em `markinho/packs.py`); pacote que não mudou sai igual, byte a byte.
- Mudou um pacote → aumente a versão dele **e** `PACKS_CATALOG`, rode o workflow “Pacotes extras” e **lance junto uma
  versão nova do programa**. Nunca publique pacote sozinho: o programa grava a versão atual de cada pacote, e é assim
  que ele avisa, sem internet, quem tem um pacote mais antigo (uma vez por versão, ao abrir).
- A montagem de uma versão publicada (tag) **para** se algum pacote atual ainda não estiver na página de pacotes.
- Quem atualiza instala o programa por cima: configurações e pacotes ficam na pasta do usuário e são mantidos.
- **Versões de tudo em cada release:** a montagem gera `VERSOES.md` (`packaging/versoes.py`): programas embutidos,
  modelos de IA (repositório @ commit), pacotes atuais (versão e SHA-256) e bibliotecas Python. Vai na pasta do
  programa e na release (`<arquivo>-versoes.md`); as notas da release saem de `packaging/notas_release.md` + pacotes.
- **Nada sem versão fixa:** tudo o que a montagem baixa (Docling, idiomas do Tesseract, PP-OCR, SLANet, Nomes) tem
  commit fixado (`packaging/baixar_modelos.py`, `FIXOS`). Trocar um commit = candidato no portão, como uma biblioteca.

## Roteiro para as nossas ferramentas (ajuste e treino)

Itens `interno:*` do mapa (regra do OCR automático, conferências do modelo de tabelas, modo híbrido, texto dos
gráficos, alerta de IA, anonimização e, no futuro, o treino do Tesseract). Não têm versão de fora: melhoram por ajuste
ou treino nosso, pelo mesmo portão, com duas regras a mais:

- **Nunca treinar nos benchmarks**: `--treino <pasta-dos-dados>` compara o conteúdo (SHA-256) de cada arquivo de treino
  com os dos benchmarks; qualquer repetido reprova.
- **Não ajustar olhando um teste só**: o portão mede em todas as medições configuradas (os dois benchmarks); conferir
  também em PDFs fora da amostra usada para ajustar.

## Configuração local dos benchmarks (fora do repositório)

Benchmarks, PDFs e resultados nunca entram no repositório. O portão lê `~/.config/markinho/bancada.json` (ou o
caminho em `MARKINHO_BANCADA`):

```json
{"tolerancia": 0.002,
 "medicoes": {"odl_nativo": {"comando": "bash /caminho/medir_odl_nativo.sh", "resultado": "/caminho/notas.json"}},
 "referencia": {"odl_nativo": {"geral": 0.8623, "texto": 0.9096, "tabelas": 0.7553, "titulos": 0.7689}},
 "pastas_benchmark": ["/caminho/odl/bench/pdfs", "/caminho/olmbench/data/bench_data/pdfs"]}
```

Cada comando grava um JSON simples (`{"geral": 0.86, ...}`). Sugestão de medições: opendataloader-bench nativo (200) e
COMPLETA (amostra de 40 com tabelas e gráficos), olmOCR-bench por categoria (letra miúda, escaneados, tabelas, várias
colunas). Relatórios do portão vão para `~/.local/share/markinho-dev/relatorios/`.

## Pendências do mapa (o buscador mostra com ⚠)

- Modelos do Docling e idiomas do Tesseract (tessdata) ainda são baixados “da versão do dia”: fixar revisão/commit.
