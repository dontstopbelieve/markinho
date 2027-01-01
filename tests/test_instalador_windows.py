# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 dontstopbelieve — Markinho
"""Confere o roteiro do instalador do Windows (Inno Setup) sem compilar: o Inno só roda no Windows e, no
GitHub, a etapa dele segue mesmo se falhar — então um erro de digitação aqui sumiria em silêncio."""
import re
from pathlib import Path

ISS = (Path(__file__).resolve().parent.parent / "packaging" / "windows" / "markinho.iss").read_text(encoding="utf-8")
LANGS = ("brazilianportuguese", "english", "spanish")


def test_toda_mensagem_existe_nos_tres_idiomas():
    usadas = set(re.findall(r"\{cm:(\w+)", ISS)) | set(re.findall(r"CustomMessage\('(\w+)'\)", ISS))
    assert usadas
    for nome in sorted(usadas):
        for lang in LANGS:
            assert re.search(rf"^{lang}\.{nome}=", ISS, re.M), f"{lang}.{nome} faltando"


def test_tipos_de_documento():
    tipos = set(re.findall(r'^Name: "(\w+)"; Description: "\{cm:Type\w+\}"', ISS, re.M))
    assert {"diaadia", "idiomas", "ciencia", "tudo", "escolher"} <= tipos
    usados = set()
    for linha in re.findall(r"^Name: .*Types: ([^;\n]+)", ISS, re.M):
        linha = re.sub(r"\{#T(Idi|Cien)\}", lambda m: "idiomas " if m.group(1) == "Idi" else "ciencia ", linha)
        usados |= set(linha.split())
    assert usados <= tipos, usados - tipos
    checks = set(re.findall(r"SetupTypeIs\('(\w+)'\)", ISS))
    assert checks and checks <= tipos
    assert "function SetupTypeIs(" in ISS


def test_tipo_de_documento_combina_com_o_programa():
    from markinho.packs import DOC_KINDS

    gravados = set(re.findall(r'ValueName: "doc_kind"; ValueData: "(\w+)"', ISS))
    assert gravados == set(DOC_KINDS)


def test_todo_pacote_do_programa_tem_caixinha_no_instalador():
    from markinho.packs import PACKS

    for pk in PACKS:
        key = pk.id.capitalize()                 # mesmo nome que packaging/build.py passa ao Inno (/DPack<Key>…)
        assert f"#ifdef Pack{key}File" in ISS and f"defined(Pack{key}File)" in ISS, key
        assert re.search(rf'^Name: "{pk.id}"; Description: "{{cm:Comp{key},', ISS, re.M), key
        assert f"PickZip('{pk.id}', '{{#Pack{key}File}}'" in ISS and f"InstallZip(Zip{key});" in ISS, key


def test_desinstalador_apaga_as_pastas_grandes_de_uma_vez():
    """O Inno apaga arquivo por arquivo (dezenas de milhares com PyTorch/Docling = muitos minutos): as pastas internas
    saem antes, num só “rd /s /q”, e só no passo de desinstalar."""
    assert "procedure ApagarPastaRapido(const Pasta: string);" in ISS
    assert "rd /s /q" in ISS
    passo = ISS.split("procedure CurUninstallStepChanged")[1]
    antes = passo.split("usPostUninstall")[0]
    assert "CurUninstallStep = usUninstall" in antes
    assert "ApagarPastaRapido(ExpandConstant('{app}\\_internal'))" in antes
    assert "ApagarPastaRapido(ExpandConstant('{app}\\models'))" in antes
    # nunca as pastas do usuário (configurações, pacotes extras, histórico)
    pascal = ISS.split("procedure ApagarPastaRapido")[1].split("procedure CurUninstallStepChanged")[0]
    assert "{userappdata}" not in pascal and "{localappdata}" not in pascal and "{app}'" not in antes


def test_spec_deixa_de_fora_o_que_o_programa_nunca_abre():
    """Cabeçalhos C++ do PyTorch (77% dos arquivos dele) e bibliotecas de importação não entram no instalador."""
    import ast

    fonte = (Path(__file__).resolve().parent.parent / "packaging" / "markinho.spec").read_text(encoding="utf-8")
    no = next(n for n in ast.walk(ast.parse(fonte)) if isinstance(n, ast.Assign)
              and getattr(n.targets[0], "id", "") == "UNUSED_FILES")
    rx = eval(compile(ast.Expression(no.value), "spec", "eval"), {"re": re})
    assert rx.search("torch/include/ATen/ATen.h") and rx.search("torch/lib/torch_cpu.lib")
    assert not rx.search("torch/lib/torch_cpu.dll") and not rx.search("torch/nn/modules/linear.py")
    assert not rx.search("markinho/include_tudo.py") and not rx.search("numpy/_core/include/x.h")
    assert "UNUSED_FILES.search(b[0]" in fonte and "UNUSED_FILES.search(d[0]" in fonte      # nos binários e nos dados
