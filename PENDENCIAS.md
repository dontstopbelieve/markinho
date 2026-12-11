# Pendências do Markinho

Lista curta do que falta, lida no início de cada sessão. **Mantenha curta**: item concluído vai para
`HISTORICO.md` (com os detalhes); ideias para depois ficam em `IDEIAS.md`. (Reorganizada em 08/12/2026.)

## Onde paramos

Instaladores PADRÃO e COMPLETA gerados (Windows, Linux, macOS). **Falta**: o dono testar no Windows (e, se
possível, num Mac) → publicar a v3.0.0.

## Agora (antes de publicar)

- [ ] **Busca opcional**: variação de som “Marquinho” nas classes 9 e 42.
- [ ] **Registro da marca “Markinho” no INPI** (opcional; tem taxa, com desconto para pessoa física
      e microempresa). O subtítulo “Conversor Markdown” é descritivo e não se registra.
- [ ] **Revisão jurídica dos avisos** (16/11/2026): o aviso “O Markinho não se responsabiliza…” da
      anonimização (janela, painel, termos de uso do instalador, PRIVACIDADE.md) e o “como está” dos
      termos; sem venda, o risco é menor, mas vale (opcional) um advogado revisar antes de divulgar.
      Também revisar PRIVACIDADE.md (LGPD).
- [ ] **Instaladores: falta** terminar o teste no computador do dono (Windows) e, se possível, num Mac de verdade.
      PADRÃO e COMPLETA (Windows e Linux) geradas sem erros em 29/11/2026 (execução 46304505800).
      **macOS gerado em 02/12/2026** (execução 46773109132): PADRÃO e COMPLETA, Apple (arm64) e Intel, com os 4
      testes do Actions aprovados (assinatura, abre, converte, OCR). Falta testar num Mac de verdade.
      Antes disso, várias rodadas ficaram sem máquina Mac no GitHub (falta de capacidade, não erro do Markinho).
      Histórico: o macOS nunca tinha sido gerado (todas as rodadas o deixaram de fora). Preparado em 01/12/2026: modelos da COMPLETA
      em `Markinho.app/Contents/Resources/models` (na pasta MacOS estragariam a assinatura → “app danificado”),
      nova assinatura local depois de embutir, e teste automático no Actions (assinatura, --version, --engines,
      exportar PDF, PP-OCR). Rodar: Actions > Instaladores > Run workflow > Sistemas: `macos`.
- [ ] **Publicar os pacotes de novo** (11/12/2026): entraram os pacotes **Nomes** e **Manuscrito** e a página virou
      `pacotes-3`. Antes da próxima versão, rodar **Actions › Pacotes extras › Run workflow** (sem isso, os instaladores
      saem sem a opção dos pacotes). Depois, pôr as caixinhas dos pacotes Nomes e Manuscrito no instalador do Windows
      (`markinho.iss`, como a de idiomas).
- [ ] **Manuscrito, 2ª rodada no Kaggle** (11/12/2026): no caderno, recortes “imperfeitos” (bordas, contraste, borrado,
      espessura), conferência por página inteira, 40 épocas, alfabeto sem letras árabes/gregas e apagar a pasta
      `linhas` no fim. Depois, achar as linhas com um modelo treinado (linhas de base do PAGE XML) em vez das regras:
      página inteira hoje 19,5% de erro × 8,6% com as linhas desenhadas à mão. Modelo novo → `manuscrito.convert`,
      atualizar `SOURCE_SHA256` e medir de novo nas mesmas 210 páginas.
- [ ] **Ao lançar:** tirar do topo do README o aviso “Versão em preparação”.
- [ ] **Publicar a versão** (tag `v3.0.0` → Releases; a release já sai com `SHA256SUMS.txt`): depois de testar os instaladores e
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
- [ ] Testes de regressão com réplicas falsas
- [ ] README
- [ ] Assinatura digital gratuita
- [ ] Anonimização — nomes sem pista (COMPLETA)
- [~] Idiomas

## Limitações conhecidas
- ~~PDF em árabe/hebraico na ordem visual~~ e ~~fonte sem tradução (“(cid:N)”)~~: resolvidos em 11/12/2026 (ver
  HISTORICO). Resta: fonte sem tradução com OCR desligado continua ilegível (o Markinho avisa); “(cid:N)” solto de
  fontes de símbolos (µ, Δ…) em meio a texto bom continua.
- No macOS e no AppImage/tar.gz do Linux, o OCR com acentos precisa do Tesseract instalado à parte.
- RTF convertido pelo AnyDoc pode perder o nível dos títulos.
