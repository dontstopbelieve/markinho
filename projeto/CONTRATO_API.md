# Contrato da API

O que o Markinho promete a programas e assistentes de IA. Quem usa pode contar com isto entre versões; mudar algo
daqui é **quebrar o contrato** e exige: número novo de `schema` (no `--json`) ou ferramenta nova (no MCP), nota na
release e registro em DECISOES.md. Acrescentar campos ou ferramentas não quebra.

Fontes no código: `markinho/cli_json.py` (terminal), `markinho/mcp_server.py` (MCP), `markinho/errors.py` (erros),
`markinho/ai_manual.py` (`--manual-ia`, o manual que a IA lê, gerado a partir do próprio servidor).

## Terminal com `--json`

`markinho arquivo.pdf [-o saida.md] --json`: no fim, o stdout recebe **só um objeto JSON**; mensagens para pessoas
vão para o stderr.

| Campo | Garantia |
|---|---|
| `schema` | número do formato (hoje **1**); muda só se um campo abaixo mudar de sentido |
| `markinho` | versão do programa |
| `ok` | `true` se nenhum arquivo falhou nem ficou esperando decisão |
| `summary` | contagens por situação: `ok`, `error`, `skipped`, `needs_decision` |
| `files[]` | um item por arquivo, sempre com `source` e `status` (`ok` / `error` / `skipped` / `needs_decision`) |
| item `ok` | `output`, `engine`, `review_pages`, `warnings` e medidas (páginas, palavras, tokens, cobertura…) |
| item `error` | `error` (texto), `error_code` (fixo, ver MAPA_DE_ERROS.md) e `hint` (o que fazer) |
| item `needs_decision` | `output: null`; `injection_alert` (texto escondido que fala com a IA) ou `pending_decisions` (tarja, riscado, comentários…); nada foi gravado |
| item `skipped` | `reason` |

Decida pelos campos e pelos códigos, **nunca pelo texto** (`warnings`, `message` e `hint` seguem o idioma).

### Códigos de saída

| Código | Sentido |
|---|---|
| 0 | tudo certo (pulados contam como certo) |
| 1 | algum arquivo falhou |
| 2 | comando mal escrito (opção inválida) |
| 3 | algum arquivo espera a decisão do usuário sobre o alerta de manipulação da IA (nada foi gravado) |
| 4 | só com `--cobertura-minima N`: algum arquivo ficou com cobertura abaixo de N% (foi gravado; `ok` segue `true`; o JSON traz `coverage_minimum: {minimum, below[]}`) |

## Servidor MCP (`markinho --mcp`)

Só acessa as pastas autorizadas pelo usuário na janela (`mcp.json` selado); gravar exige permissão; nunca
substitui arquivo existente. Documento com alerta devolve `status: needs_decision` e nada do conteúdo.

| Ferramenta | O que faz |
|---|---|
| `markinho_info` | versão, motores, OCR, formatos e pastas autorizadas |
| `list_documents` | lista documentos convertíveis nas pastas autorizadas |
| `convert_document` | converte e devolve o texto inteiro (para documentos longos, prefira `document_outline`) |
| `convert_to_chunks` | converte e divide em pedaços para RAG |
| `document_outline` | sumário com ids das seções, páginas e tamanho em tokens (comece por aqui) |
| `read_section` | lê uma seção pelo id |
| `search_document` | acha trechos sem ler tudo |
| `export_markdown` | grava Markdown em outro formato (só com permissão de gravar, só nas pastas autorizadas) |
| `save_markdown` | converte e salva o `.md` ao lado do original ou numa pasta autorizada |

Parâmetro `decisions` (nas ferramentas de leitura): só aceita decisões que o usuário já tomou na janela; o assistente
não autoriza nada sozinho. `anonymize` pode ser forçado pelo usuário (“sempre anonimizar”) e então o assistente não
desliga.
