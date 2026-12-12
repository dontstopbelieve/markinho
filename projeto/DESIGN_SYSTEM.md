# Design system do Markinho

Regras da aparência e dos textos da janela. O código é a fonte: `markinho/appearance.py` (cores, fontes, limites),
`markinho/gui_simple.py` (folha de estilo comum), `markinho/icons.py` (ícones), `markinho/gui_central.py` (modelo
Central). Mudou uma regra aqui → mude o código, e vice-versa.

## Princípios

1. **Quem usa não é técnico.** Toda tela tem de ser entendida por quem nunca ouviu falar em Markdown.
2. **O documento é da pessoa.** Nada de texto do documento em nomes acessíveis, relatórios de erro ou registros.
3. **Acessível por padrão.** Todo botão tem nome para leitor de tela; tamanho e espaçamento valem para a janela toda.
4. **Sem emojis na janela.** Ícones são os do Lucide (ISC/MIT), desenhados na cor do tema.

## Modelos da janela

| Modelo (`ui/template`) | Como é |
|---|---|
| `central` (padrão) | Menu lateral (NavRail), faixa de informações no alto (TopStrip), cartão do resultado (ResultCard), rodapé do lote (LotStrip) |
| `classico` | Barra de ferramentas e barra de etapas (a janela antiga) |

Modos: **Simples** (abre assim; poucas opções) e **Completo** (todas as opções). A troca fica no cabeçalho.

## Cores

Nomes das cores (as mesmas chaves nos dois modelos e nos três temas). Valores em `appearance.CENTRAL_LIGHT`,
`CENTRAL_DARK` e `HIGH_CONTRAST`.

| Chave | Uso |
|---|---|
| `bg` | fundo da janela |
| `card` / `panel` | fundo de cartões e painéis |
| `line` | contornos e divisórias |
| `text` / `muted` | texto principal / texto secundário (dicas) |
| `blue` / `blue2` / `on_blue` | ação principal (Converter, Salvar), ao passar o mouse, texto sobre o azul |
| `sel` / `hover` | item selecionado / mouse em cima |
| `ok` | deu certo (✔) |
| `warn_bg` / `warn_line` / `warn_text` | aviso amarelo (revisar páginas, cobertura baixa, riscado…) |
| `drop` | área de soltar arquivos |

**Vermelho** só para o alerta de manipulação da IA (faixa `InjectionPanel`): é o único aviso que bloqueia.

Temas (`theme`): `system`, `light`, `dark`, `contrast` (alto contraste: preto, branco e amarelo, contornos brancos).
Regra: texto e fundo com contraste suficiente para leitura (WCAG AA) nos temas claro e escuro; o alto contraste vai além.

## Letras

| Configuração | Valores |
|---|---|
| Fonte (`ui/font`) | `system`, `atkinson` (Atkinson Hyperlegible), `opendyslexic`, `jetbrains` (JetBrains Mono; também nos rótulos do Central) — todas SIL OFL 1.1, sem alteração, em `markinho/resources/fonts/` |
| Tamanho (`ui/font_scale`) | 80% a 200% (fora disso, volta ao limite) |
| Espaço entre letras (`ui/letter_spacing`) | 0% a 30% |

Valor estranho no arquivo de configurações → volta ao padrão (nunca quebra a janela).

## Tipos de aviso

| Tipo | Aparência | Quando |
|---|---|---|
| Informação | texto comum, sem ícone (`core.warn(..., info=True)`) | algo útil, nada a fazer |
| Aviso amarelo | ⚠ + cores `warn_*` | revisar: páginas, cobertura < 97%, texto riscado, comentários de fora, pacote antigo |
| Alerta vermelho | faixa vermelha que bloqueia | texto escondido que fala com a IA: nada é gravado sem a decisão da pessoa |
| Erro | mensagem + linha “o que fazer” (`errors.user_text`) | a conversão falhou; ver MAPA_DE_ERROS.md |

## Como escrever os textos da tela

- Português do Brasil simples; frases curtas; diga **o que fazer**, não só o que deu errado.
- Sem jargão: “impressão digital (SHA-256)”, “pasta de saída”, “página escaneada” — não “hash”, “output dir”, “raster”.
- Nada de “(s)”: escreva no plural ou reescreva (“2 arquivos”, “os arquivos”).
- Caminhos de menu com ›: “Ferramentas › Pacotes extras”.
- Todo texto novo passa por `tr("texto literal")` e ganha tradução em `locale/en.json` e `locale/es.json`
  (o teste `test_i18n` acusa). Números com `i18n.num()` (1.000 / 1,000).
- Nunca decida nada comparando texto traduzido; use códigos.
- Textos públicos: “não precisa acessar nada fora do computador” / “funciona sem internet” — nunca “nada sai”.

## Acessibilidade

- Nome acessível em todo botão, campo e faixa (`tests/test_aparencia.py` confere no Central e no Clássico).
- Os nomes acessíveis têm só nome de arquivo, números e estados — nunca o texto do documento.
- Atalhos: F1 abre o guia. Toda função nova precisa ser alcançável pelo teclado.
