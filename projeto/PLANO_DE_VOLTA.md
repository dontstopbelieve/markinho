# Plano de volta

O que fazer se uma versão sair com defeito. O Markinho não se atualiza sozinho: cada pessoa instalou porque baixou.
Então “voltar” é: parar de oferecer a versão ruim, avisar e oferecer a anterior.

## O que fica e o que muda ao voltar

| Item | Ao instalar a versão anterior por cima |
|---|---|
| Configurações (QSettings) | ficam; valor que a versão antiga não conhece é ignorado |
| Pacotes extras (`models/`) | ficam; se a versão antiga traz uma versão menor do pacote, ele continua funcionando (o aviso só olha “mais antigo”) |
| `mcp.json`, `alertas.json`, `mcp.key` | ficam (o selo não depende da versão) |
| Lotes em andamento (`lotes/`) | o registro tem a configuração; se não for aceito, o lote recomeça do zero |

Regra para não quebrar a volta: **nunca mudar o formato de um arquivo da pasta do usuário de um jeito que a versão
anterior não leia.** Mudou o formato → campo novo com valor padrão, ou arquivo novo.

## Passo a passo

1. **Confirmar o defeito** (relatório de erro, issue, e-mail) e o tamanho: perde dados? só incomoda? só um sistema?
2. **Parar de oferecer a versão ruim**: no GitHub, editar a release e marcar como “pre-release” (sai de “Latest”);
   marcar a anterior como “Latest”. Não apagar a ruim (quem já baixou confere pelo SHA-256).
3. **Avisar**: no topo das notas da release ruim, “Esta versão tem um defeito: … Instale a X.Y anterior por cima.”;
   no site (`docs/`) e no README, se o defeito for grave.
4. **Desfazer no código**: `git revert` do commit que causou (nunca reescrever o histórico publicado), testes,
   e sair uma versão de correção com número novo (ex.: 1.5.1). Nunca republicar com o mesmo número.
5. **Pacote com defeito**: aumentar a versão do pacote (com o conteúdo bom) e do catálogo, e lançar junto uma versão
   do programa; o aviso de pacote antigo leva as pessoas ao pacote certo.
6. **Defeito de segurança**: além dos passos acima, registrar em `SEGURANCA.md` e dizer nas notas o que a pessoa deve
   fazer (ex.: apagar arquivos gerados, desligar o MCP).
7. **Registrar** em `HISTORICO.md` e, se mudar alguma regra, em `DECISOES.md`.

## Antes de publicar (para a volta ser fácil)

- A versão anterior continua nas Releases (nunca apagar).
- O plano de testes à mão (PLANO_DE_TESTES.md) inclui **instalar por cima** e **voltar para a anterior por cima**.
