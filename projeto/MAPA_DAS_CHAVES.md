# Mapa das chaves

Tudo o que o Markinho guarda ou lê fora do próprio código: configurações, variáveis de ambiente, arquivos na pasta
do usuário e a única chave secreta. O Markinho **não usa chave de serviço nenhuma** (não tem conta, servidor nem
internet). O teste `tests/test_projeto.py` confere que todo grupo de configuração e toda variável `MARKINHO_*`
usados no código estão nesta página.

## Chave secreta

| Arquivo | Para que serve | Regras |
|---|---|---|
| `mcp.key` (pasta de dados) | Sela (HMAC-SHA256) o `mcp.json` e o `alertas.json`: mexido por fora = selo inválido = nenhuma pasta autorizada / decisão esquecida | Criada pelo Markinho, permissão só do usuário; nunca vai para relatório de erro, diagnóstico nem repositório (`markinho/selo.py`) |

## Arquivos na pasta de dados do usuário

Pasta: Windows `%LOCALAPPDATA%\Markinho`; macOS `~/Library/Application Support/Markinho`; Linux
`~/.local/share/markinho` (`models.user_data_dir`). O servidor MCP nunca enxerga estas pastas (`protected_dirs`).

| Caminho | O que guarda |
|---|---|
| `mcp.json` | pastas autorizadas para o servidor MCP, permissão de gravar, “sempre anonimizar” (selado) |
| `alertas.json` | decisões do usuário sobre alertas de manipulação da IA, por SHA-256 do documento (selado) |
| `pdf_historico.json`, `pdf_perfis.json` | últimas 1.000 renomeações de PDF (para desfazer) e perfis de compactação; só nomes de arquivo e opções, nunca senha |
| `lotes/` | registro para retomar lotes (SHA-256 do conteúdo e do caminho, sem nomes); apagado no fim do lote |
| `models/` | pacotes extras instalados (conferidos pelo SHA-256 ao instalar) |
| `models/.pacotes/<id>.json` | versão de cada pacote instalado (aviso de pacote antigo) |

## Configurações salvas (QSettings)

Ficam nas configurações do usuário do sistema (Registro no Windows, `.plist` no macOS, `.config` no Linux).
Valor estranho → padrão. Ajuda › Esquecer pastas e listas guardadas… apaga pastas e listas.
O relatório de erro só leva grupos seguros (`diagnostics._SAFE_PREFIXES`), nunca `anon/words` nem caminhos.

| Grupo | O que guarda |
|---|---|
| `ai/` | “Copiar para IA”: limite e tamanho personalizado das partes |
| `anon/` | anonimização: ligada, modo, tipos de dado, lista de palavras, arquivo da lista, metadados, imagens, tabela de correspondência, aviso já lido |
| `batch/` | lote pendente para retomar |
| `compare` | última pasta da comparação de versões |
| `dir/` | últimas pastas por tipo de janela |
| `engine` | motor escolhido |
| `export/` | exportação: formato, modelo, referência, pedaços para RAG |
| `fix/` | correção de caracteres: ligada e cada correção |
| `last_dir` / `out_dir` | última pasta aberta / pasta de saída |
| `migr/` | marcas de migração de configurações antigas |
| `mode` | modo de qualidade (rápido / equilibrado / qualidade) |
| `naming/` | padrão do nome de saída, numeração, conflito, extensão |
| `opt/` | opções por motor (`opt/<motor>/<opção>`) |
| `out/` | resultado: perfil, frontmatter, imagens, cobertura, alerta de IA, texto escondido, riscado, descrição de imagens, perguntas |
| `packs/` | última versão do programa em que os pacotes foram conferidos |
| `perf/` | uso do computador: perfil e número de trabalhadores |
| `queue/` | fila: converter ao soltar, conversões ao mesmo tempo |
| `quick/` | botão direito: mostrar progresso |
| `skill/` | pasta onde a skill para IA foi instalada |
| `stats/` | quantos documentos já foram convertidos (só o número) |
| `support/` | agradecimento já mostrado / não mostrar mais |
| `theme` | tema |
| `ui/` | janela: modelo, modo, idioma, fonte, tamanho, espaçamento, painéis, primeira abertura |
| `updates/` | lembrete de atualização (sem internet): primeira vez visto, último lembrete, não lembrar |
| `watch/` | pasta monitorada: ligada, pasta, saída |

## Variáveis de ambiente

Regra (“nada entra no Markinho”): variável de fora só **restringe** ou ajuda em testes; nenhuma dá poder novo. O
servidor MCP ignora as de fora, menos `MARKINHO_MCP_*` e `MARKINHO_LANG` (`mcp_server.KEEP_ENV`).

| Variável | O que faz |
|---|---|
| `MARKINHO_LANG` | idioma da interface (`pt`, `en`, `es`) |
| `MARKINHO_MCP_FOLDERS` | restringe as pastas do MCP (nunca amplia além das autorizadas na janela) |
| `MARKINHO_MCP_ALLOW_WRITE` | restringe a gravação pelo MCP |
| `MARKINHO_MCP_ANONYMIZE` | obriga o MCP a anonimizar |
| `MARKINHO_WORKERS` | quantas páginas de OCR ao mesmo tempo |
| `MARKINHO_MULTI` | `1` permite várias janelas (sem instância única) |
| `MARKINHO_QUIET` | `1` não mostra avisos que pedem clique (testes e automação) |
| `MARKINHO_SKIP_WELCOME` | `1` não mostra o assistente da primeira abertura |
| `MARKINHO_DEBUG` | `1` registra detalhes no terminal |
| `MARKINHO_OCR_UPSCALE` | `0` desliga a ampliação de letra miúda no OCR |
| `MARKINHO_PDF_READER` | leitor de PDF experimental (`pdfium`); padrão `pdfminer` |
| `MARKINHO_PDF_SENHA` | senha de PDF protegido para `markinho pdf …` em script (sem ela o terminal pergunta; nunca é gravada) |
| `MARKINHO_PPOCR` | pasta dos modelos do PP-OCR (desenvolvimento e benchmarks) |
| `MARKINHO_SLANET` | pasta do modelo de tabelas (desenvolvimento, CI e benchmarks) |
| `MARKINHO_TESSDATA_BEST` | pasta dos idiomas “best” do Tesseract |

**Decidido em 12/12/2026:** `MARKINHO_PPOCR`, `MARKINHO_SLANET` e `MARKINHO_TESSDATA_BEST` só valem rodando pelo
código-fonte (desenvolvimento, CI e benchmarks); no programa instalado são ignoradas (`ocr.dev_env`).

Variáveis que o Markinho **define** (não lê de fora): `HF_HUB_OFFLINE`, `TRANSFORMERS_OFFLINE`, `HF_DATASETS_OFFLINE`,
`HF_HUB_DISABLE_TELEMETRY`, `DO_NOT_TRACK`, `DISABLE_TELEMETRY`, `HF_HUB_DISABLE_IMPLICIT_TOKEN`,
`ORT_DISABLE_TELEMETRY` (todas = 1, em `markinho/__init__.py`); `OMP_THREAD_LIMIT=1` só no ambiente do Tesseract.

Variáveis só da montagem (`packaging/`, não lidas pelo programa): `MARKINHO_EDITION`, `MARKINHO_VERSION`,
`MARKINHO_ONEFILE`, `MARKINHO_SKIP_MODELS`, `MARKINHO_KEEP_GPU`.
