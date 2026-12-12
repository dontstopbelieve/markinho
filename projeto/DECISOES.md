# Registro de decisões

Decisões do dono que valem até serem revistas. Nova decisão: acrescente no topo (data, decisão, motivo, o que foi
descartado). Detalhes de cada uma em `HISTORICO.md`, `CLAUDE.md` e `SEGURANCA.md`.

| Data | Decisão | Por quê | Descartado |
|---|---|---|---|
| 12/12/2026 | `MARKINHO_PPOCR`, `MARKINHO_SLANET` e `MARKINHO_TESSDATA_BEST` só valem rodando pelo código-fonte; no programa instalado são ignoradas | Nada de fora escolhe de onde o Markinho carrega modelos (mesmo motivo de `MARKINHO_MODELS`) | Manter as três no programa instalado |
| 12/12/2026 | Um instalador só; modelos do Docling viram pacote “IA de layout”; código do Docling e PyTorch ficam no instalador | Simplificar lançamento, download e atualização | Docling inteiro (com PyTorch) no pacote: programa entraria pela pasta do usuário, um pacote por sistema refeito a toda versão |
| 12/12/2026 | Cada pacote com versão própria; pacote novo só junto com versão nova do programa; aviso de pacote antigo vem no programa | Atualizar só o que mudou, sem internet | Programa consultar a internet para saber de versão nova |
| 12/12/2026 | Cada release traz a versão de tudo o que vai dentro; tudo que a montagem baixa tem commit fixado | Saber exatamente o que cada versão leva; nada entra sem passar pelo portão | Baixar o “mais novo” a cada montagem |
| 12/12/2026 | O programa não baixa modelos: sem botão “Baixar modelos”, sem `--download-models`, sem `MARKINHO_MODELS` | O usuário não dá ordem para o Markinho mudar o próprio funcionamento | Download pedido pela pessoa |
| 12/12/2026 | Privacidade: contato por Gmail (política do Google vale), feito com base na LGPD, quem estiver onde for proibido não usa; data da atualização; “não há o que vender” | Transparência e cautela jurídica | “Pode pedir que apaguem”; direitos de titular para quem escreve |
| 09/12/2026 | Nada que se comunique para fora, inegociável: ONNX Runtime proibido | Telemetria da Microsoft ao importar | RapidOCR, Magika/MarkItDown (dependem dele) |
| 09/12/2026 | Versões travadas e portão para tudo o que vem de fora (`packaging/atualizar`) | O ONNX Runtime 1.29 entrou sozinho com telemetria | Versão mínima (`>=`) sem teste |
| 06/12/2026 | Fontes só SIL OFL 1.1 sem alteração | Licença permissiva para fontes | — |
| 05/12/2026 | Nada entra no Markinho, só sai (a IA usa, nunca muda; MCP nunca sobrescreve; configuração selada) | Segurança contra assistentes e programas de fora | IA mexendo em configuração ou arquivo |
| 05/12/2026 | Com alerta de manipulação da IA, só segue com autorização do usuário | Proteger quem manda documento para IA | Seguir com aviso apenas |
| 05/12/2026 | Textos públicos: “não precisa acessar nada fora do computador”, nunca “nada sai” | Cautela jurídica | Promessa absoluta |
| 05/12/2026 | PDF sai completo por padrão; limpeza (cabeçalhos, carimbos) só se pedir | Não perder conteúdo sem a pessoa saber | Limpeza ligada por padrão |
| 05/12/2026 | A IA só explica os passos (manual para a IA); quem muda é o usuário | Nada entra no Markinho | IA configurando sozinha |
| 01/12/2026 | Autor dos commits é sempre o dono | Único autor, para licença comercial futura | Assinar como “Claude” |
| 27/11/2026 | Interface em português, inglês e espanhol; LEVE juntada à PADRÃO | Alcance e menos edições | Três edições |
| 26/11/2026 | Repositório público | Actions e armazenamento gratuitos (inclusive macOS) | Privado pago |
| 16/11/2026 | Gratuito, “como está”, AGPL-3.0; não aceita código de terceiros | Ninguém fecha o código; manter possível uma licença comercial | Venda; contribuições externas |
| 16/11/2026 | Só componentes de licença permissiva; Marker e PyMuPDF nunca nos instaladores; Pandoc como programa separado | Licença comercial futura | Bibliotecas GPL/AGPL embutidas |
| 13/11/2026 | Nome: Markinho — Conversor Markdown | O nome anterior já era usado | — |
| — | Sem custos: nada de assinatura digital paga, serviços ou planos | Projeto pessoal | Certificado pago |

## Decisões em aberto

- Assinatura digital gratuita (SignPath Foundation para código aberto): inscrever ou não.
