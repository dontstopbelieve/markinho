## O que vem no Markinho

**Um instalador só**, gratuito, em português, inglês e espanhol: motor nativo (PDF, Word, Excel, PowerPoint, HTML,
EPUB…), OCR para escaneados e fotos (português e inglês, idioma reconhecido sozinho; PP-OCR para letra miúda),
Pandoc (21 formatos de exportação), anonimização de dados pessoais, só as tabelas para Excel/CSV, correção de
caracteres, imagens, pedaços para IA, skill para assistentes de IA, servidor MCP, botão direito no Windows e guia
de uso (F1). Tudo roda no seu computador: não precisa acessar nada fora dele (funciona sem internet).

**Pacotes extras (opcionais)**, na página de pacotes (link e versões no fim desta página):
- **IA de layout** (~530 MB): liga o motor Docling para PDFs difíceis (artigos, tabelas complicadas, várias colunas).
- **Fórmulas e código** (~640 MB, com a IA de layout): equações em texto editável (LaTeX).
- **Idiomas do OCR**: escaneados em espanhol, francês, alemão, russo, chinês e árabe.
- **Nomes**: na anonimização, acha nomes de pessoas sem pista.
- **Manuscrito antigo**: letra de mão antiga em português.

O instalador do Windows pergunta que tipo de documento você mais vai converter e marca os pacotes que ajudam;
nos outros sistemas, o assistente da primeira abertura recomenda os pacotes e abre Ferramentas › Pacotes extras.

**Para atualizar:** instale por cima. Configurações e pacotes são mantidos (inclusive vindo das antigas edições
PADRÃO e COMPLETA).

## Escolha o arquivo

| Sistema | Arquivo |
|---|---|
| Windows | `Markinho-…-windows-x64-setup.exe` (recomendado) · `.msi` (empresas) · `-portatil.zip` |
| macOS | `Markinho-…-macos-arm64.dmg` (só Apple Silicon: M1, M2, M3…; sem versão para Mac Intel por enquanto). Na 1ª vez: botão direito > Abrir |
| Linux | `markinho_…_amd64.deb` (`sudo apt install ./arquivo.deb`) · `.AppImage` · `.tar.gz` |
| Python | `pip install "markinho[completa]"` a partir do `.whl` |

Os instaladores **não têm assinatura digital** (que é paga). Por isso o Windows pode mostrar “O Windows protegeu o
computador”: clique em **Mais informações** › **Executar assim mesmo**. No macOS: botão direito no app › **Abrir**.

## Conferir o arquivo baixado (opcional)

O arquivo `SHA256SUMS.txt` traz a "impressão digital" de cada instalador. Para conferir no
Windows, abra o PowerShell na pasta do download e rode `Get-FileHash .\nome-do-arquivo` —
o resultado deve ser igual ao da lista. No Linux/macOS: `sha256sum -c SHA256SUMS.txt --ignore-missing`.

Software livre (AGPL-3.0), fornecido "como está", sem garantia. Projeto pessoal, sem garantia de
atualizações ou suporte.
