# Pendências do Markinho

Lista curta do que falta, lida no início de cada sessão. **Mantenha curta**: item concluído vai para
`HISTORICO.md` (com os detalhes); ideias para depois ficam em `IDEIAS.md`. (Reorganizada em 08/12/2026.)

## Onde paramos

Instaladores PADRÃO e COMPLETA gerados (Windows, Linux, macOS). **Falta**: o dono testar no Windows (e, se
possível, num Mac) → publicar a v1.0.0. Mac: só Apple Silicon (passou no Actions em 12/12; falta teste num Mac de verdade); Mac Intel fora por enquanto (sem PyTorch para Intel).

## Agora (antes de publicar)

- **Roteiro da v1.0.0 (01/01/2027):** (1) `pacotes-4` já existe com o pacote IA de layout: não precisa rodar “Pacotes extras” de novo;
  (2) ensaio do `release.yml` com `windows,linux` (não publica: o job `release` só roda em etiqueta) para validar o `.msi` por pasta;
  (3) no Windows, cronometrar instalar e desinstalar o `.exe` e o `.msi`, conferir que `C:\Program Files\Markinho` some e testar
  atualizar por cima pelo `.msi`; (4) se possível, testar o `.dmg` num Mac Apple Silicon; (5) só então criar a etiqueta `v1.0.0`.

- **Antes da próxima versão:** rodar o workflow “Pacotes extras” (publica `pacotes-4` com o pacote IA de layout) e só
  depois criar a etiqueta da versão (instalador único, 12/12/2026).

- [ ] **Busca opcional**: variação de som “Marquinho” nas classes 9 e 42.
- [ ] **Registro da marca “Markinho” no INPI** (opcional; tem taxa, com desconto para pessoa física
      e microempresa). O subtítulo “Conversor Markdown” é descritivo e não se registra.
- [ ] **Revisão jurídica dos avisos** (16/11/2026): o aviso “O Markinho não se responsabiliza…” da
      anonimização (janela, painel, termos de uso do instalador, PRIVACIDADE.md) e o “como está” dos
      termos; sem venda, o risco é menor, mas vale (opcional) um advogado revisar antes de divulgar.
      Também revisar PRIVACIDADE.md (LGPD).
- [ ] **Instaladores: falta** terminar o teste no computador do dono (Windows) e, se possível, num Mac de verdade.
- [ ] **Mac: dois problemas de montagem (12/12/2026) — correção feita, falta rodar o Actions** (não são do Tesseract):
      (1) Apple Silicon: o OpenCV 5.0.0.93 trazia ~100 bibliotecas de vídeo e rede e a conferência `sem_telemetria` parava a
      montagem. Agora o job do Mac usa o 5.1.0.95 (só 16 bibliotecas, as já justificadas em `rede_permitida.txt`);
      preço: o Markinho no Mac pede **macOS 15 ou mais novo** (README avisa). Testes de PP-OCR/tabelas passam com ele no Linux.
      (2) Mac Intel: a `cryptography` 49+ não tem mais pacote para Intel (só Apple Silicon), então o pip compilava e ligava
      à libssl do sistema, diferente da juntada pelo PyInstaller. O job do Mac Intel usa a 48.0.1 (última universal).
      **Mac Intel fora dos instaladores (decidido em 12/12/2026)**: o `torch` 2.15.0 não tem pacote para Intel (o PyTorch parou
      de publicar; o último, 2.2.2, exige numpy antigo). Voltar só se achar outro caminho ou criarmos algo próprio.
      A troca do OpenCV é só no job do Mac (`release.yml`, passo “Dependências”); `restricoes.txt` não mudou.
      Conferir: Actions > Instaladores > Run workflow > Sistemas `macos` + Mac Intel. Se passar, passar a trava dessas
      duas versões pelo portão (`packaging/atualizar`) para o `travar.py` não desfazer.
      PADRÃO e COMPLETA (Windows e Linux) geradas sem erros em 29/11/2026 (execução 46304505800).
      **macOS gerado em 02/12/2026** (execução 46773109132): PADRÃO e COMPLETA, Apple (arm64) e Intel, com os 4
      testes do Actions aprovados (assinatura, abre, converte, OCR). Falta testar num Mac de verdade.
      Antes disso, várias rodadas ficaram sem máquina Mac no GitHub (falta de capacidade, não erro do Markinho).
      Histórico: o macOS nunca tinha sido gerado (todas as rodadas o deixaram de fora). Preparado em 01/12/2026: modelos da COMPLETA
      em `Markinho.app/Contents/Resources/models` (na pasta MacOS estragariam a assinatura → “app danificado”),
      nova assinatura local depois de embutir, e teste automático no Actions (assinatura, --version, --engines,
      exportar PDF, PP-OCR). Rodar: Actions > Instaladores > Run workflow > Sistemas: `macos`.
- [x] **Pacotes publicados** (11/12/2026): página `pacotes-3` com Fórmulas, Idiomas, Nomes e Manuscrito (workflow
      disparado daqui pela API do GitHub). Instalador do Windows com as caixinhas dos quatro pacotes (Nomes e
      Manuscrito entram no tipo “Um pouco de tudo”; teste confere que todo pacote do programa tem caixinha).
- [x] **OCR adaptativo (decidido em 13/12/2026, ideia do dono; leitura de literatura, texto do dono)** — feitos 1, 2 e 3. **MEDIDO (13/12/2026, olmOCR-bench old_scans, 98 págs.): original 21,5% · só fundo 22,4% · ampliada 22,1% · nitidez 21,9% · binária 19,8% · clahe 18,3% · ESCOLHA AUTOMÁTICA 21,3% · teto (oráculo) 25,5%. A escolha pela evidência do OCR (palavras válidas) não achou o teto: sem ganho real, por isso `ocr_adaptativo` ficou DESLIGADO também no “Máxima qualidade”. Antes do 4, achar um seletor melhor ou desistir.** **Item 5 conferido (13/12/2026): sem o que consertar no olmOCR-bench** — dos 177 testes de ordem dos escaneados antigos, 15 passam e os outros 162 falham por “texto não encontrado” (leitura errada, sobretudo cartas manuscritas da Biblioteca do Congresso), nenhum por ordem trocada; só com Tesseract (sem PP-OCR instalado aqui). Não fazer a junção de colunas sem um documento real de várias colunas que prove o defeito. **Kraken 7.3 + PP-OCRv6 (14/12/2026): 26,4% contra 21,5% do Tesseract (ver HISTORICO.md), mas 5,8 GB de ambiente, lento e com dados de treino que incluem o IAM (não comercial): bloqueado pela regra 1. **Retreinar só com dados livres: NÃO FAZER (decidido pelo dono em 20/12/2026)** — só iForal e FONDUE-MLT-CAT são CC-BY em português, não cobrem o old_scans, e o ambiente de 5,8 GB e a lentidão ficariam (levantamento no HISTORICO.md).** **Votação entre as 6 leituras (testada em 14/12/2026, sem refazer OCR, 10 s): 113 → 116 de 526 (21,5% → 22,1%), dentro do ruído, e custaria 6× o OCR: não implementar.** **Item 4 ENCERRADO pelo dono em 20/12/2026** (nenhum critério de escolha passou do ruído; `ocr_adaptativo` fica desligado; só reabrir com fotos ruins de verdade). **Outros critérios de escolha (20/12/2026, sobre as mesmas 98 páginas, sem refazer OCR): fração de palavras válidas 22,6% (119); trocar só se o ganho passar de 20 palavras válidas 22,6% (119); passar de 10, 22,1%; contra 21,5% (113) do original, 22,4% do “só fundo” (118) e teto de 25,5% (134), que só 13 das 98 páginas alcançam. Tudo dentro do ruído (526 testes ≈ ±1,8 ponto) e escolhido olhando o próprio conjunto: não vale adotar. Recomendação: encerrar o item 4 e deixar `ocr_adaptativo` desligado; só reabrir com um conjunto de fotos ruins de verdade (celular, sombra), que o olmOCR-bench não tem.** Ordem:
      (1) trecho sem confiança sai como `[não inteligível]` (nunca inventar texto), com alerta e escolha do usuário:
      na palavra, como comentário ao lado ou reler; opção desligada no começo, medir e decidir o padrão; registro por
      página (preparo usado e confiança); (2) guia de digitalização (cor 24 bits, 300–400 dpi, sem binarizar);
      (3) cascata adaptativa: perfil da página (nitidez, contraste, ruído, inclinação) decide se testa variantes de imagem;
      automática no “Máxima qualidade”, nos outros modos o usuário decide; escolha só pelo que o OCR devolveu;
      (4) mais variantes: Sauvola, Niblack, canal de cor, fundo uniformizado; (5) colunas coladas em escaneado (conferir antes
      com o PP-OCR instalado) com medida própria. **Depois, a ver:** (6) inclinação/curvatura local (dewarp);
      (7) Tesseract de tipografia antiga (abaixo); (8) DocRes como pacote extra (licença do código e dos pesos, tamanho,
      tempo). **Fora:** correção de OCR por LLM e “adivinhar” trechos (a literatura avisa que altera a grafia; regra 2).
      Experimento de apoio: `treino/experimento_preparo.py` (escolha automática × teto, no olmOCR-bench).
- [x] **Tesseract para tipografia antiga e datilografia** (13/12/2026, pedido do dono) — **medido e DESCARTADO em 14/12/2026**
      (detalhes no HISTORICO.md). Caderno e script ficam em `treino/` para o caso de um dia querer outra rodada.
- [x] **Manuscrito, 2ª rodada no Kaggle — NÃO FAZER (decidido pelo dono em 20/12/2026: esforço grande para um nicho pequeno; prioridade passa a ser tabelas).** Fica guardado, sem uso (11/12/2026): caderno `treino/markinho_htr_por_v2.ipynb` pronto e conferido
      aqui em miniatura (14 páginas, CPU): o leitor continua da 1ª rodada (pesos do repositório, SHA-256 fixo), com
      recortes imperfeitos, conferência por páginas separadas, alfabeto sem letras raras; achador de linhas novo (U-Net
      16-32-64-128, marca os 40% do meio de cada linha); saída só `markinho_htr_por_v2.zip` (pesos.npz no mesmo formato
      de hoje + linhas.npz + json). Exportação conferida contra o PyTorch. Quando o dono mandar o zip: rodar o achador
      no NumPy (`manuscrito.py`), medir nas mesmas 210 páginas (hoje 19,5%; com linhas à mão 8,6%) e só trocar se
      melhorar.
- [ ] **Ao lançar:** tirar do topo do README o aviso “Versão em preparação”.
- [ ] **Publicar a versão** (tag `v1.0.0` → Releases; a release já sai com `SHA256SUMS.txt`): depois de testar os instaladores e
      decidir a licença.
- [ ] **Auditoria completa** com a skill da Cloudflare — opcional, antes do lançamento.
      https://github.com/cloudflare/security-audit-skill — focar em: servidor MCP (injeção de
      instruções vinda de documentos), arquivos maliciosos (ZIP-bomba, imagens gigantes, XML do
      EPUB, expressões regulares lentas), HTML exportado com `<script>`, cadeia de suprimentos do
      GitHub Actions. É a operação mais cara: muitos agentes.

## Mais tarde (detalhes em IDEIAS.md)

- [ ] Aparência e acessibilidade — o que falta
- [ ] Depois da 1ª versão — ideias da análise dos concorrentes (06/12/2026)
- [ ] opendataloader-bench
- [ ] Protocolo de conferência (ideia do dono, 08/12/2026)
- [ ] Depois da 1ª versão — Áudio e vídeo → Markdown (pacote extra “Transcrição”)
- [ ] Depois da 1ª versão — Pandoc como pacote extra “Exportação extra”
- [ ] Velocidade, próximos passos (medidos, ainda não feitos):
- [ ] CLI-Hub
- [ ] Doações — GitHub Sponsors
- [ ] Ser mais conhecido (teste com ChatGPT, Gemini e Perplexity em 22/12/2026: 0 citações em 20 perguntas; nenhum conhece
      o nome, leem como apelido ou erro de digitação). Feito: página “Markinho × Docling, MarkItDown, Marker” e `llms.txt`.
      Falta (dono): release v1.0.0; tópicos do repositório (markdown, pdf-to-markdown, document-conversion, ocr, offline,
      rag, anonymization, lgpd, gdpr, mcp-server — feito pelo dono em 22/12); winget/Homebrew: modelos em
      `packaging/distribuicao/` (após a release); Google Search Console e Bing Webmaster com o `sitemap.xml`; depois da
      release, listas “awesome”, autores dos blogs citados pelo Gemini e Zenodo (DOI). Repetir as 24 perguntas em 1–2 meses.
- [ ] Assinatura digital gratuita
- [~] Idiomas

## Limitações conhecidas
- ~~PDF em árabe/hebraico na ordem visual~~ e ~~fonte sem tradução (“(cid:N)”)~~: resolvidos em 11/12/2026 (ver
  HISTORICO). Resta: fonte sem tradução com OCR desligado continua ilegível (o Markinho avisa). “(cid:N)” das fontes
  de símbolos do TeX resolvido em 11/12/2026 (273 → 56 páginas com sobra no olmOCR-bench); o que sobra vem de
  outras fontes (ex.: Cambria) e continua.
- ~~No macOS e no AppImage/tar.gz do Linux, o OCR com acentos precisa do Tesseract instalado à parte~~: resolvido em
  12/12/2026 (Tesseract próprio embutido em todos os instaladores; ver HISTORICO).
- ~~RTF convertido pelo AnyDoc pode perder o nível dos títulos~~: resolvido em 11/12/2026 (estilo só com o nome,
  “Heading 1”/“Título 2”, ganha o nível; ver HISTORICO).
