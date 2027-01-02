# Rotina de saúde do código

Roteiro em ordem, do mais barato ao mais caro, para fazer uma revisão geral de um programa. Foi montado com o que
funcionou no Markinho (verificação de 02/01/2027) e **vale para qualquer software**: onde aparece Python, troque pela
ferramenta equivalente da sua linguagem. Faça do passo 1 ao 10 sem pular: cada passo barato evita trabalho no seguinte.

**Regra de ouro:** nenhum alarme é corrigido ou ignorado sem antes confirmar se é defeito de verdade. Ferramenta de análise
erra nos dois sentidos.

## Antes de começar
1. Branch limpa e suíte de testes verde. Sem isso você não sabe se o defeito é antigo ou seu.
2. Anote a linha de base: cobertura total, número de testes, tempo da suíte.

## Passos, em ordem

| # | Passo | Ferramenta (exemplo em Python) | O que procurar |
|---|---|---|---|
| 1 | **Erros óbvios** | `pyflakes`, `ruff check --select F,B,E9,PLE` | Nome indefinido, import sobrando, variável nunca usada, `except` que engole tudo, valor mutável como padrão |
| 2 | **Código morto** | `vulture --min-confidence 60`; módulos que ninguém importa | Função sem quem chame, módulo órfão, opção que nenhuma tela usa. Função que só o teste chama: pergunte se ainda faz sentido |
| 3 | **Dependências** | leia o `requirements`; `pip-audit` (falhas conhecidas); conferir licenças | Pacote que ninguém importa, versão com falha de segurança, licença que não combina com a sua |
| 4 | **Segurança estática** | `bandit`; procura de segredos; procura de caracteres invisíveis no código | Senha ou chave no código, `eval`, leitura de XML ou ZIP de fora sem limite, caractere de largura zero ou de direção invertida escondido (ataque “Trojan Source”) |
| 5 | **Testes e cobertura** | `pytest --cov --cov-report=term-missing` | Módulos com pouca cobertura. Regras de negócio precisam de mais (ex.: 90%) que telas. Olhe as linhas que faltam, não só a porcentagem |
| 6 | **Textos e documentos** | teste de traduções; verificador de links; teste que compara documento com código | Tradução faltando ou sobrando, link quebrado, documento que descreve algo que já mudou |
| 7 | **Revisão de defeitos** | revisão humana ou por ferramenta, só nos arquivos que mudaram desde a última revisão | Veja a lista “Onde os defeitos costumam estar” abaixo |
| 8 | **Desempenho** | `cProfile` num caso lento real; medir tempo e memória antes e depois | Trabalho repetido (a mesma leitura feita 4 vezes), cache pequeno demais, laço dentro de laço. Só otimize o que o perfil mostrou |
| 9 | **Corrigir** | um defeito, um teste | O teste novo **precisa falhar sem a correção**. Se não falha, ele não prova nada |
| 10 | **Registrar** | histórico do projeto | O que foi achado, o que foi corrigido, o que ficou como alarme conhecido e por quê |

## Como classificar cada alarme
- **Defeito:** conserta e cria um teste (passo 9).
- **Alarme falso conhecido:** anote o motivo uma vez (ex.: “o import existe só para conferir se o pacote está instalado”) e não
  discuta de novo na próxima rodada.
- **Risco aceito:** só com o motivo e a data no registro de segurança (ex.: “XML lido com limite de tamanho e testado com
  bomba de entidades”). Nunca “aceito” sem teste ou sem escrever por quê.
- **Fora do escopo agora:** vai para a lista de pendências, com dono.

## Onde os defeitos costumam estar (lista para o passo 7)
Padrões que apareceram de verdade no Markinho e aparecem em quase todo programa:
1. **Expressão regular com retrocesso** (`.*?` junto de `\s*`) aplicada a texto de fora: trava com entrada grande ou maliciosa.
   Prefira buscar com `find`/varredura linear ou classes restritas (`[ \t]` no lugar de `\s`). Teste com 20 mil repetições.
2. **Texto de fora numa planilha (CSV):** campo que começa com `=`, `+`, `-`, `@` vira fórmula no Excel. Coloque um apóstrofo na frente.
3. **Marcador temporário dentro do texto** (ex.: `MKMATH0X` para proteger trechos): se o usuário escrever o mesmo texto, quebra ou
   troca por engano. Use uma senha por chamada que não exista no texto e confira o índice antes de usar.
4. **“Cabeçalho” detectado só pelo começo** (`---`): confira o formato inteiro, não só o primeiro caractere.
5. **Lista genérica por prefixo** (“document” descarta “Documentação da API”): compare o valor inteiro ou use padrão com fim (`$`).
6. **Regra que esquece o estado inicial:** “primeira vez” decidido por pasta em vez de por raiz; o que chegou com o programa fechado some.
7. **Desligar não desliga:** parar um monitor sem esvaziar a fila de tarefas; ele continua gravando depois de “desativado”.
8. **Varredura repetida** dentro de laço (O(n²)): calcule uma vez fora do laço.
9. **Cache com teto pequeno demais** ou sem teto: o primeiro não ajuda, o segundo estoura a memória. Meça os dois.
10. **Texto na tela sem tradução** e **arquivo criado sem cabeçalho de licença**: as regras do projeto valem também para o que a ferramenta não vê.
11. **Caractere invisível solto no código:** escreva sempre como escape (`\u200b`).
12. **Erro engolido:** `except Exception: pass` sem comentário. Se for de propósito, diga por quê na linha.

## Metas sugeridas (ajuste ao seu projeto)
- Cobertura total: manter ou subir a cada rodada, nunca cair.
- Regras de negócio (processamento de dados, segurança, exportação): 90% ou mais.
- Telas e integrações com programas de fora: o que dá para testar sem tela ou sem o programa; o resto, conferir à mão antes de cada versão.
- Tempo da suíte completa: avisar quando crescer mais de 25% entre rodadas.

## Com que frequência
- **A cada mudança:** passos 1 e 5 (rápidos, na integração contínua).
- **A cada versão publicada:** passos 1 a 6.
- **A cada 1 a 3 meses ou depois de uma grande mudança:** todos os passos, com revisão de defeitos (7) nos arquivos que mais mudaram.
- **Sempre que uma medição surpreender** (memória, tempo): passo 8 antes de mexer em qualquer coisa.

## Comandos usados no Markinho
```bash
python -m pyflakes markinho tests
vulture markinho --min-confidence 60
ruff check markinho --select F,B,E9,PLE,PLW
bandit -q -r markinho -ll -iii
QT_QPA_PLATFORM=offscreen python -m pytest -q --cov=markinho --cov-report=term-missing:skip-covered
python -m cProfile -o perfil.prof script_que_roda_o_caso_lento.py      # depois: pstats, ordenar por tempo acumulado
```

## Alarmes conhecidos do Markinho (não são defeitos)
- `vulture`/`pyflakes`: atributos do python-docx e openpyxl, ferramentas do MCP registradas por decorador, métodos chamados pelo Qt
  ou pelo HTMLParser, `import x  # noqa: F401` que só confere se o pacote existe, `self_inner` em classes internas do Qt.
- `bandit` B314 (XML do ElementTree): lido com limite de tamanho e testado com bomba de entidades e entidade externa
  (`SEGURANCA.md`, 21/12/2026).
- `ruff` RUF100 (`noqa` sem efeito): o ruff não está configurado no projeto, os `noqa` são do pyflakes.
