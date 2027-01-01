# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 dontstopbelieve — Markinho
"""O arquivo WiX do .msi: um componente por pasta (não por arquivo), sem perder nenhum arquivo.
O WiX só roda no Windows; aqui se confere o XML que ele vai receber."""
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "packaging" / "windows"))

from make_wxs import write_wxs  # noqa: E402

NS = {"w": "http://wixtoolset.org/schemas/v4/wxs"}


def _gera(tmp_path: Path, nomes: list[str]) -> ET.Element:
    app = tmp_path / "Markinho"
    for n in nomes:
        f = app / n
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_bytes(b"x")
    icone, termos = tmp_path / "i.ico", tmp_path / "t.rtf"
    icone.write_bytes(b"x")
    termos.write_text("x")
    out = write_wxs(app, tmp_path / "m.wxs", "1.0.0", icone, termos)
    return ET.parse(out).getroot()


def test_um_componente_por_pasta_com_todos_os_arquivos(tmp_path):
    nomes = ["Markinho.exe", "a.dll", "_internal/x.py", "_internal/y.py", "_internal/torch/lib/z.dll"]
    raiz = _gera(tmp_path, nomes)
    grupo = raiz.find(".//w:ComponentGroup[@Id='AppFiles']", NS)
    comps = grupo.findall("w:Component", NS)
    assert len(comps) == 3                                              # raiz, _internal, _internal\torch\lib
    fontes = sorted(Path(f.get("Source")).relative_to(tmp_path / "Markinho").as_posix()
                    for c in comps for f in c.findall("w:File", NS))
    assert fontes == sorted(nomes)                                      # nenhum arquivo some nem repete
    for c in comps:
        assert [f.get("KeyPath") for f in c.findall("w:File", NS)].count("yes") == 1
    assert {c.get("Subdirectory") for c in comps} == {None, "_internal", "_internal\\torch\\lib"}


def test_guid_estavel_e_sem_repeticao(tmp_path):
    nomes = [f"d{i}/f.txt" for i in range(30)] + ["Markinho.exe"]
    g1 = [c.get("Guid") for c in _gera(tmp_path / "um", nomes).findall(".//w:Component[@Guid]", NS)]
    g2 = [c.get("Guid") for c in _gera(tmp_path / "dois", nomes).findall(".//w:Component[@Guid]", NS)]
    assert g1 == g2 and len(set(g1)) == len(g1)                         # a versão nova troca os mesmos componentes


def test_muitos_arquivos_viram_poucos_componentes(tmp_path):
    nomes = [f"_internal/torch/{i}.py" for i in range(500)] + ["Markinho.exe"]
    comps = _gera(tmp_path, nomes).findall(".//w:ComponentGroup[@Id='AppFiles']/w:Component", NS)
    assert len(comps) == 2
