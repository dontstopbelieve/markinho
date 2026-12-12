## Escolha a edição

| Edição | O que traz |
|---|---|
| **PADRÃO** | Motor nativo (PDF, Word, Excel, PowerPoint, HTML, EPUB…), OCR (português e inglês, idioma reconhecido sozinho; PP-OCR para letra miúda) para escaneados e fotos, Pandoc (21 formatos de exportação), anonimização de dados pessoais, só as tabelas para Excel/CSV, correção de caracteres, imagens, pedaços para IA, skill para assistentes de IA, servidor MCP, botão direito no Windows, guia de uso (F1) |
| **COMPLETA** | PADRÃO + IA de layout (Docling, funciona offline) + MarkItDown |

**Qual escolher?**
- **PADRÃO** (recomendada): para quase tudo — arquivos digitais, escaneados, fotos de documentos e prints, exportação para 21 formatos.
- **COMPLETA**: PDFs difíceis (artigos, tabelas complicadas, fórmulas), com IA de layout que funciona sem internet. Instalador grande e conversão mais lenta.

As duas edições: interface em português, inglês e espanhol. Tudo roda no seu computador: não precisa acessar nada fora dele (funciona sem internet).

Para mudar de edição, instale a outra por cima: as configurações são mantidas.
**Pacotes extras (opcionais):** Idiomas do OCR (espanhol, francês, alemão, russo, chinês e árabe), Nomes
(anonimização), Manuscrito antigo (as duas edições) e Fórmulas e código (COMPLETA) ficam na página de pacotes
(link e versões no fim desta página).
O instalador do Windows pergunta que tipo de documento você mais vai converter e marca os pacotes que ajudam;
nos outros sistemas, o assistente da primeira abertura recomenda o pacote e abre Ferramentas › Pacotes extras.

## Escolha o arquivo

| Sistema | Arquivo |
|---|---|
| Windows | `Markinho-<Edição>-…-windows-x64-setup.exe` (recomendado) · `.msi` (empresas) · `-portatil.zip` / `-portatil.exe` |
| macOS | `Markinho-<Edição>-…-macos-arm64.dmg` (Apple Silicon) ou `…-macos-x64.dmg` (Intel). Na 1ª vez: botão direito > Abrir |
| Linux | `markinho-<edição>_…_amd64.deb` (`sudo apt install ./arquivo.deb`) · `.AppImage` · `.tar.gz` |
| Python | `pip install "markinho[padrao]"` ou `"markinho[completa]"` a partir do `.whl` |

## Conferir o arquivo baixado (opcional)

O arquivo `SHA256SUMS.txt` traz a "impressão digital" de cada instalador. Para conferir no
Windows, abra o PowerShell na pasta do download e rode `Get-FileHash .\nome-do-arquivo` —
o resultado deve ser igual ao da lista. No Linux/macOS: `sha256sum -c SHA256SUMS.txt --ignore-missing`.

Software livre (AGPL-3.0), fornecido "como está", sem garantia. Projeto pessoal, sem garantia de
atualizações ou suporte.
