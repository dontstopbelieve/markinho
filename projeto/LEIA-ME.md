# Documentos do projeto

Referências fixas do Markinho, num lugar só. Ficam fora de `docs/` (que é o site público) e são conferidas por
testes (`tests/test_projeto.py`): se o código mudar e o documento não, o teste avisa.

| Documento | Para que serve |
|---|---|
| [DESIGN_SYSTEM.md](DESIGN_SYSTEM.md) | Cores, letras, ícones, avisos e como escrever os textos da tela |
| [CONTRATO_API.md](CONTRATO_API.md) | O que o Markinho promete a programas e assistentes: `--json`, códigos de saída, ferramentas do MCP |
| [MAPA_DAS_CHAVES.md](MAPA_DAS_CHAVES.md) | Configurações salvas, variáveis de ambiente, arquivos na pasta do usuário e a chave do selo |
| [MAPA_DE_ERROS.md](MAPA_DE_ERROS.md) | Cada erro conhecido: código fixo e o que fazer |
| [PLANO_DE_TESTES.md](PLANO_DE_TESTES.md) | O que roda sozinho e o que conferir à mão antes de cada versão |
| [DECISOES.md](DECISOES.md) | Decisões tomadas: data, o quê, por quê, o que foi descartado |
| [PLANO_DE_VOLTA.md](PLANO_DE_VOLTA.md) | O que fazer se uma versão sair com defeito |
| [ROTINA_DE_SAUDE_DO_CODIGO.md](ROTINA_DE_SAUDE_DO_CODIGO.md) | Roteiro em ordem para revisar o código (serve também para outros programas) |

Outros documentos que continuam valendo: `CLAUDE.md` (regras do projeto), `PENDENCIAS.md` (o que falta),
`HISTORICO.md` (o que foi feito), `SEGURANCA.md` (verificações de segurança), `packaging/atualizar/LEIA-ME.md`
(como entra uma versão nova de algo de fora).
