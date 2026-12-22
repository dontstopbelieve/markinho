# Distribuição gratuita (winget, Homebrew, Flathub)

Preparado em 22/12/2026. **Nada daqui é enviado sozinho**: cada item é um pedido ao repositório de outra entidade, feito
só pelo dono depois que a release v1.0.0 existir (as modelos abaixo precisam do endereço e do SHA-256 dos instaladores
publicados; o `SHA256SUMS.txt` da release já traz os valores). Custo: nenhum, em todos.
Por que: as IAs citam páginas desses catálogos; hoje o Markinho não aparece em nenhum.

## winget (Windows)
1. Fazer fork de `microsoft/winget-pkgs` e rodar `winget install wingetcreate`, depois
   `wingetcreate new <endereço do instalador .exe da release>`; ele baixa, calcula o SHA-256 e gera os 3 arquivos.
2. Conferir o que o modelo `winget.yaml` abaixo pede e abrir o pedido (PR) no GitHub.
3. Aviso: o instalador ainda não é assinado; o filtro do winget pode demorar ou recusar (SmartScreen). Se recusar,
   entra na fila “assinatura digital gratuita” (SignPath), já em PENDENCIAS.md.

```yaml
# manifests/d/dontstopbelieve/Markinho/1.0.0/dontstopbelieve.Markinho.installer.yaml (modelo; preencher <...>)
PackageIdentifier: dontstopbelieve.Markinho
PackageVersion: 1.0.0
InstallerType: inno
Installers:
  - Architecture: x64
    InstallerUrl: <endereço do instalador .exe na release>
    InstallerSha256: <SHA-256 do SHA256SUMS.txt>
ManifestType: installer
ManifestVersion: 1.6.0
```
Os outros dois arquivos (`.yaml` de versão e `.locale.en-US.yaml`) levam: nome “Markinho — Markdown Converter”,
publicador `dontstopbelieve`, licença `AGPL-3.0-only`, página `https://dontstopbelieve.github.io/markinho/`, descrição
curta igual à do repositório, tags: markdown, pdf, ocr, offline, converter.

## Homebrew (Mac)
Um “cask” próprio (repositório `dontstopbelieve/homebrew-markinho`, a criar pelo dono, com um arquivo `Casks/markinho.rb`):
```ruby
cask "markinho" do
  version "1.0.0"
  sha256 "<SHA-256 do .dmg do SHA256SUMS.txt>"
  url "<endereço do .dmg na release>"
  name "Markinho"
  desc "Offline Markdown converter for PDF, Word, Excel and scanned documents"
  homepage "https://dontstopbelieve.github.io/markinho/"
  app "Markinho.app"
end
```
Uso: `brew tap dontstopbelieve/markinho && brew install --cask markinho`. Entrar no catálogo oficial exige
projeto com mais uso (estrelas/idade) e app assinado: ver depois da release.

## Flathub (Linux)
Exige um manifesto Flatpak e aceita só construção a partir do código-fonte, o que pede trabalho próprio (o Markinho usa
PyInstaller). Deixar para depois da v1.0.0 e só se houver pedido de usuários.

## Microsoft Store
O app PII Shield e o CK OCRmyPDF estão nela. Conferir se a conta de desenvolvedor tem custo e se pede assinatura antes
de decidir (regra 4: sem custos).
