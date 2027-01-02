# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 dontstopbelieve — Markinho
"""Pacote MSIX para a Microsoft Store, a partir da pasta do programa (a loja assina depois de aprovar).

Normalmente é chamado por: python packaging/build.py msix   (só no Windows: usa makepri e makeappx do Windows SDK)
Passo a passo do envio: packaging/windows/LOJA.md
"""
from __future__ import annotations

import json
import subprocess
from pathlib import Path
from xml.sax.saxutils import escape, quoteattr

HERE = Path(__file__).resolve().parent
ICON = HERE.parent / "icons" / "markinho.svg"
EXAMPLE_PUBLISHER = "CN=00000000-0000-0000-0000-000000000000"
# cópia desmontada do modelo do python-docx, que ele não usa (usa o default.docx ao lado): traz um
# “[Content_Types].xml”, nome que o formato MSIX não aceita
SKIP = "default-docx-template"
CLI_ALIAS = "markinho-cli.exe"                   # o mesmo nome de markinho/winshell.py (cli_exe)
# nome do arquivo → lado em pixels; “targetsize” é o ícone da barra de tarefas e do Explorador
IMAGES = {"StoreLogo.scale-100.png": 50, "StoreLogo.scale-200.png": 100,
          "Square150x150Logo.scale-100.png": 150, "Square150x150Logo.scale-200.png": 300,
          "Square44x44Logo.scale-100.png": 44, "Square44x44Logo.scale-200.png": 88,
          **{f"Square44x44Logo.targetsize-{n}{alt}.png": n for n in (16, 24, 32, 48, 256)
             for alt in ("", "_altform-unplated")}}


def store_data() -> dict[str, str]:
    return json.loads((HERE / "loja.json").read_text(encoding="utf-8"))


def msix_version(v: str) -> str:
    """Quatro números; o último é da loja e vai sempre 0."""
    parts = [p for p in v.split(".") if p.isdigit()][:3]
    return ".".join((parts + ["0", "0", "0"])[:3] + ["0"])


def manifest(version: str, data: dict[str, str]) -> str:
    from markinho.winshell import DOC_EXTS, MD_EXTS

    types = "".join(f"<uap:FileType>.{x}</uap:FileType>" for x in DOC_EXTS + MD_EXTS)
    return f'''<?xml version="1.0" encoding="utf-8"?>
<Package xmlns="http://schemas.microsoft.com/appx/manifest/foundation/windows10"
         xmlns:uap="http://schemas.microsoft.com/appx/manifest/uap/windows10"
         xmlns:uap5="http://schemas.microsoft.com/appx/manifest/uap/windows10/5"
         xmlns:desktop4="http://schemas.microsoft.com/appx/manifest/desktop/windows10/4"
         xmlns:rescap="http://schemas.microsoft.com/appx/manifest/foundation/windows10/restrictedcapabilities"
         IgnorableNamespaces="uap uap5 desktop4 rescap">
  <Identity Name={quoteattr(data["name"])} Publisher={quoteattr(data["publisher"])}
            Version="{msix_version(version)}" ProcessorArchitecture="x64" />
  <Properties>
    <DisplayName>Markinho</DisplayName>
    <PublisherDisplayName>{escape(data["publisher_display_name"])}</PublisherDisplayName>
    <Logo>Assets\\StoreLogo.png</Logo>
  </Properties>
  <Dependencies>
    <TargetDeviceFamily Name="Windows.Desktop" MinVersion="10.0.19041.0" MaxVersionTested="10.0.26100.0" />
  </Dependencies>
  <Resources>
    <Resource Language="pt-BR" />
    <Resource Language="en-US" />
    <Resource Language="es-ES" />
  </Resources>
  <Applications>
    <Application Id="Markinho" Executable="Markinho.exe" EntryPoint="Windows.FullTrustApplication">
      <uap:VisualElements DisplayName="Markinho" Description="Conversor Markdown" BackgroundColor="transparent"
                          Square150x150Logo="Assets\\Square150x150Logo.png" Square44x44Logo="Assets\\Square44x44Logo.png" />
      <Extensions>
        <uap:Extension Category="windows.fileTypeAssociation">
          <uap:FileTypeAssociation Name="markinho">
            <uap:SupportedFileTypes>{types}</uap:SupportedFileTypes>
          </uap:FileTypeAssociation>
        </uap:Extension>
      </Extensions>
    </Application>
    <Application Id="MarkinhoCli" Executable="markinho-cli.exe" EntryPoint="Windows.FullTrustApplication"
                 desktop4:Subsystem="console" desktop4:SupportsMultipleInstances="true">
      <uap:VisualElements DisplayName="Markinho (terminal)" Description="Markinho" BackgroundColor="transparent"
                          AppListEntry="none"
                          Square150x150Logo="Assets\\Square150x150Logo.png" Square44x44Logo="Assets\\Square44x44Logo.png" />
      <Extensions>
        <uap5:Extension Category="windows.appExecutionAlias" Executable="markinho-cli.exe"
                        EntryPoint="Windows.FullTrustApplication">
          <uap5:AppExecutionAlias desktop4:Subsystem="console">
            <uap5:ExecutionAlias Alias="{CLI_ALIAS}" />
          </uap5:AppExecutionAlias>
        </uap5:Extension>
      </Extensions>
    </Application>
  </Applications>
  <Capabilities>
    <rescap:Capability Name="runFullTrust" />
  </Capabilities>
</Package>
'''


def write_images(out: Path) -> None:
    from PySide6.QtGui import QImage, QPainter
    from PySide6.QtSvg import QSvgRenderer

    svg = QSvgRenderer(str(ICON))
    out.mkdir(parents=True, exist_ok=True)
    for name, side in IMAGES.items():
        img = QImage(side, side, QImage.Format_ARGB32_Premultiplied)
        img.fill(0)
        p = QPainter(img)
        svg.render(p)
        p.end()
        if not img.save(str(out / name)):
            raise SystemExit(f"não consegui gravar {name}")


def mapping(app: Path, layout: Path) -> str:
    """Lista do makeappx (arquivo no disco → caminho no pacote): não precisa copiar a pasta do programa."""
    files = [(f, f.relative_to(base)) for base in (app, layout) for f in sorted(base.rglob("*"))
             if f.is_file() and SKIP not in f.parts]
    return "[Files]\n" + "".join(f'"{f}" "{str(rel).replace("/", chr(92))}"\n' for f, rel in files)


def _sdk_tool(name: str) -> str:
    bins = Path(r"C:\Program Files (x86)\Windows Kits\10\bin")
    found = sorted(bins.glob(f"10.*/x64/{name}"), key=lambda p: [int(n) for n in p.parts[-3].split(".")])
    if not found:
        raise SystemExit(f"{name} não encontrado: instale o Windows SDK")
    return str(found[-1])


def build(app: Path, work: Path, target: Path, version: str) -> Path:
    data = store_data()
    layout = work / "layout"
    write_images(layout / "Assets")
    man = layout / "AppxManifest.xml"
    man.write_text(manifest(version, data), encoding="utf-8")
    config = work / "priconfig.xml"
    makepri = _sdk_tool("makepri.exe")
    subprocess.run([makepri, "createconfig", "/cf", str(config), "/dq", "pt-BR", "/o"], check=True)
    subprocess.run([makepri, "new", "/pr", str(layout), "/cf", str(config), "/mn", str(man),
                    "/of", str(layout / "resources.pri"), "/o"], check=True)
    files = work / "arquivos.txt"
    files.write_text(mapping(app, layout), encoding="utf-8")
    target.parent.mkdir(parents=True, exist_ok=True)
    r = subprocess.run([_sdk_tool("makeappx.exe"), "pack", "/f", str(files), "/p", str(target), "/o"],
                       stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    if r.returncode:                          # a saída normal tem uma linha por arquivo: só interessa se der erro
        raise SystemExit("makeappx falhou:\n" + r.stdout.decode("utf-8", "replace")[-3000:])
    if data["publisher"] == EXAMPLE_PUBLISHER:
        print("AVISO: pacote só para teste. Preencha packaging/windows/loja.json antes de enviar à loja (LOJA.md)")
    return target
