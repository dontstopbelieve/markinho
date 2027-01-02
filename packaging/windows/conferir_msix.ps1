# Confere o pacote da loja no GitHub: assina uma CÓPIA com um certificado de teste, instala, usa e remove.
# Não use no seu computador: ele passa a confiar no certificado de teste (apagado no fim).
param([Parameter(Mandatory)][string]$Msix)
$ErrorActionPreference = 'Stop'
$data = Get-Content packaging\windows\loja.json -Raw -Encoding utf8 | ConvertFrom-Json
$tmp = Join-Path $env:RUNNER_TEMP 'conferir-msix'
New-Item -ItemType Directory -Force $tmp | Out-Null
$copy = Join-Path $tmp 'teste.msix'
Copy-Item $Msix $copy
$cert = New-SelfSignedCertificate -Type Custom -KeyUsage DigitalSignature -Subject $data.publisher -CertStoreLocation Cert:\CurrentUser\My `
  -TextExtension @('2.5.29.37={text}1.3.6.1.5.5.7.3.3', '2.5.29.19={text}')
Export-Certificate -Cert $cert -FilePath "$tmp\teste.cer" | Out-Null
Import-Certificate -FilePath "$tmp\teste.cer" -CertStoreLocation Cert:\LocalMachine\TrustedPeople | Out-Null
$signtool = Get-ChildItem 'C:\Program Files (x86)\Windows Kits\10\bin\10.*\x64\signtool.exe' | Select-Object -Last 1
& $signtool.FullName sign /fd SHA256 /sha1 $cert.Thumbprint $copy
if ($LASTEXITCODE) { throw 'não consegui assinar a cópia de teste' }
try {
  Add-AppxPackage $copy
  $pkg = Get-AppxPackage $data.name
  if (-not $pkg) { throw 'o pacote não instalou' }
  $cli = "$env:LOCALAPPDATA\Microsoft\WindowsApps\markinho-cli.exe"
  if (-not (Test-Path $cli)) { throw 'o atalho markinho-cli.exe não foi criado' }

  # converte um texto e lê uma imagem (OCR), com o programa instalado pelo pacote
  Set-Content "$tmp\a.html" '<h1>Contrato</h1><p>Texto de teste</p>' -Encoding utf8
  & $cli "$tmp\a.html" -o "$tmp\a.md"
  if ($LASTEXITCODE -or (Get-Content "$tmp\a.md" -Raw) -notmatch '# Contrato') { throw 'a conversão falhou' }
  Copy-Item ocr_teste.png "$tmp\foto.png"
  & $cli "$tmp\foto.png" -o "$tmp\foto.md"
  if ($LASTEXITCODE -or (Get-Content "$tmp\foto.md" -Raw) -notmatch 'Contrato') { throw 'o OCR falhou' }

  # o programa sabe que veio da loja: o conector de IA aponta para o atalho, e não para a pasta do pacote
  $conf = (& $cli --mcp-config claude) -join "`n"
  if ($conf -notmatch 'WindowsApps\\\\markinho-cli\.exe') { throw "conector com o caminho errado: $conf" }
  # a configuração do Claude fica em AppData, que é isolado: tem de recusar e explicar, não fingir que ligou
  $ErrorActionPreference = 'Continue'
  & $cli --mcp-config install-claude *> "$tmp\mcp.txt"
  $code = $LASTEXITCODE
  $ErrorActionPreference = 'Stop'
  if (-not $code) { throw 'o conector disse que ligou, mas a gravação é isolada' }
  $msg = Get-Content "$tmp\mcp.txt" -Raw
  if ($msg -notmatch 'Microsoft Store' -or $msg -match 'Traceback') { throw "recusou sem explicar: $msg" }

  # a janela abre e continua aberta
  Start-Process "shell:AppsFolder\$($pkg.PackageFamilyName)!Markinho"
  Start-Sleep -Seconds 20
  $p = Get-Process Markinho -ErrorAction SilentlyContinue | Where-Object MainWindowHandle -ne 0
  if (-not $p) { throw 'a janela do Markinho não abriu' }
  "Janela: $($p[0].MainWindowTitle)"
  Get-Process Markinho | Stop-Process -Force
  Start-Sleep -Seconds 2
  Remove-AppxPackage $pkg.PackageFullName
  if (Get-AppxPackage $data.name) { throw 'a remoção falhou' }
  "Pacote da loja conferido: $([math]::Round((Get-Item $Msix).Length / 1MB)) MB"
} finally {
  Get-AppxPackage $data.name | Remove-AppxPackage
  Get-ChildItem Cert:\LocalMachine\TrustedPeople, Cert:\CurrentUser\My | Where-Object Thumbprint -eq $cert.Thumbprint | Remove-Item
}
exit 0          # a recusa esperada do conector deixou $LASTEXITCODE em 1
