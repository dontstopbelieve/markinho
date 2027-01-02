# Publicar o Markinho na Microsoft Store

A loja instala sem o aviso azul do Windows, assina o pacote de graça e atualiza o programa sozinha.
O `.exe` do GitHub continua existindo, sem assinatura.

## O que o dono faz (uma vez)

1. Entre em **https://storedeveloper.microsoft.com** e escolha **Individual**. Pedem documento oficial e selfie.
   O cadastro de pessoa física é gratuito: **se aparecer cobrança ou pedido de cartão, pare** (é o cadastro antigo).
2. No Partner Center, crie um aplicativo e **reserve o nome Markinho**.
3. Abra **Gerenciamento do produto > Identidade do produto** e passe ao Claude os três valores:
   `Package/Identity/Name`, `Package/Identity/Publisher` e `Package/Properties/PublisherDisplayName`.
   Não são segredo. Eles vão em `packaging/windows/loja.json`.

## A cada versão

1. Actions > **Instaladores** > Run workflow (sistemas: `windows`). Baixe o arquivo **loja-microsoft** e extraia o `.msix`.
2. No Partner Center, comece um envio, mande o `.msix` e envie para análise. O número da versão tem de ser maior que o anterior.

## Respostas para o formulário

- **Por que usa `runFullTrust`?** “Markinho is a classic desktop application (Python/Qt). It reads the documents the user
  chooses, in any folder, and starts its bundled OCR program. It works offline and has no telemetry.”
- **Política de privacidade:** https://dontstopbelieve.github.io/markinho/privacy.html
- **Preço:** gratuito. **Categoria:** Produtividade.
- **Apoio por Pix:** a política 10.8 da loja trata de doações. A nossa é voluntária e não dá nada em troca, mas leia o texto
  atual antes de enviar; se a análise reclamar, escondemos a janela de apoio só na versão da loja.

## O que muda na versão da loja

O Windows isola o que o programa grava no registro e em `AppData`. Por isso, só nela (`winshell.store_package`):

- não há menu “Markinho” no botão direito; os documentos ganham o Markinho em **Abrir com**;
- o conector de IA usa o atalho `markinho-cli.exe` do Windows; nos assistentes que guardam a configuração em `AppData`
  (Claude Desktop, VS Code) a pessoa copia e cola a configuração;
- não aparece o lembrete de atualização;
- as configurações e os pacotes extras não são compartilhados com a versão `.exe`, e saem junto na desinstalação.
