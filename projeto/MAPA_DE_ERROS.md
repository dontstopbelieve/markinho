# Mapa de erros

Cada falha conhecida tem um **código fixo** (não muda entre versões nem entre idiomas), a mensagem e o “o que
fazer”. Aparecem iguais na janela, no `--json` do terminal (`files[].error.code`) e no MCP. Fonte: `markinho/errors.py`
(`hints()`); o teste `tests/test_projeto.py` confere que esta tabela tem todos os códigos.

Código novo: acrescente em `errors.hints()`, na tradução (en/es) e aqui. **Nunca renomeie** um código existente
(quebra o contrato — ver CONTRATO_API.md).

| Código | O que fazer (texto mostrado à pessoa) |
|---|---|
| `arquivo_danificado` | Abra o arquivo no programa de origem, use “Salvar como” e converta a cópia; ou tente outro motor em Configurações › Motor. |
| `arquivo_nao_encontrado` | Confira se o arquivo não foi movido, renomeado ou apagado e adicione-o de novo. |
| `arquivo_recusado_seguranca` | O arquivo parece malicioso ou grande demais para abrir com segurança. Se você confia nele, extraia o conteúdo e converta as partes. |
| `cancelado` | Nada a fazer: a conversão foi interrompida por você. |
| `disco_cheio` | Libere espaço no disco ou escolha outra pasta de saída. |
| `erro_inesperado` | Tente de novo. Se continuar, envie o relatório de erro (Ajuda › Relatório de erro). |
| `falha_na_exportacao` | Tente outro formato ou escolha “Exportador: Nativo (sem Pandoc)” na janela de exportação. |
| `falha_no_motor` | Tente outro motor em Configurações › Motor. Se continuar, envie o relatório de erro (Ajuda › Relatório de erro). |
| `formato_nao_suportado` | Confira a lista de formatos no guia (F1) ou escolha outro motor em Configurações › Motor. |
| `memoria_insuficiente` | Feche outros programas, converta menos páginas por vez ou escolha “Econômico” em Uso do computador. |
| `motor_nao_instalado` | Use o motor Automático ou instale o componente indicado na mensagem. |
| `paginas_invalidas` | Escreva páginas e intervalos assim: 1-3,5,8. |
| `pdf_com_senha` | Digite a senha quando a janela pedir (ou use --senha no terminal). Sem a senha: abra o PDF e salve uma cópia sem proteção (Imprimir › Salvar como PDF). |
| `pdf_escaneado` | Use o motor Automático ou o Nativo, que leem páginas escaneadas com OCR. |
| `saida_invalida` | Escolha outro nome ou outra pasta de saída: a saída não pode ser o arquivo de entrada nem algo que não seja um arquivo comum. |
| `sem_permissao` | Escolha outra pasta de saída ou feche o arquivo, se estiver aberto em outro programa. |
| `tempo_esgotado` | Converta menos páginas por vez ou use o modo Rápido. |

Sem pista nenhuma, o erro vira `erro_inesperado` (`errors.UNKNOWN`); falha dentro de um motor vira `falha_no_motor`
(`errors.classify`). O relatório de erro (Ajuda › Relatório de erro) leva o código e a configuração usada, nunca o
texto do documento.
