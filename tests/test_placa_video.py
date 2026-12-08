"""Placa de vídeo: detectar e contar se é usada (só lê arquivos/registro, nunca executa programas)."""
from markinho import perf


def test_linux_le_arquivos_do_sistema(tmp_path):
    for card, vendor in (("card0", "0x8086"), ("card1", "0x10de")):
        d = tmp_path / "sys/class/drm" / card / "device"
        d.mkdir(parents=True)
        (d / "vendor").write_text(vendor + "\n")
    info = tmp_path / "proc/driver/nvidia/gpus/0000:01:00.0"
    info.mkdir(parents=True)
    (info / "information").write_text("Model: \t NVIDIA GeForce RTX 4070\nIRQ: 130\n")
    gpus = perf._linux_gpus(str(tmp_path) + "/")
    assert ("nvidia", "NVIDIA GeForce RTX 4070") in gpus and ("intel", "") in gpus
    assert perf._linux_gpus(str(tmp_path / "vazio") + "/") == []


def test_texto_para_cada_caso(monkeypatch):
    assert "nenhuma" in perf.gpu_text({"vendor": None, "name": "", "used": False})
    assert "não usada" in perf.gpu_text({"vendor": "nvidia", "name": "RTX 4070", "used": False})
    assert "RTX 4070" in perf.gpu_text({"vendor": "nvidia", "name": "RTX 4070", "used": False})
    assert "pode ser usada" in perf.gpu_text({"vendor": "nvidia", "name": "", "used": None})
    assert "chip" in perf.gpu_text({"vendor": "apple", "name": "", "used": None})


def test_instalador_so_processador_nao_usa_a_placa(monkeypatch):
    monkeypatch.setattr("sys.platform", "linux")
    monkeypatch.setattr(perf, "_linux_gpus", lambda root="/": [("nvidia", "RTX")])
    monkeypatch.setattr(perf, "_torch_build", lambda: "2.5.1+cpu")
    assert perf.gpu_info()["used"] is False
    monkeypatch.setattr(perf, "_torch_build", lambda: "2.5.1")        # PyTorch com placa (instalação pelo pip)
    assert perf.gpu_info()["used"] is None
    monkeypatch.setattr(perf, "_torch_build", lambda: None)           # PADRÃO: sem IA
    assert perf.gpu_info()["used"] is False
    monkeypatch.setattr(perf, "_linux_gpus", lambda root="/": [("amd", "")])
    monkeypatch.setattr(perf, "_torch_build", lambda: "2.5.1")
    assert perf.gpu_info()["used"] is False                           # AMD: o PyTorch daqui não usa


def test_aparece_no_relatorio_de_erro():
    from markinho.diagnostics import system_info

    assert any(line.startswith("Placa de vídeo:") for line in system_info())


def test_ia_segue_o_uso_do_computador(monkeypatch):
    monkeypatch.setattr(perf, "_CHOSEN", 2)
    assert perf.ai_threads() == 2
    monkeypatch.setattr(perf, "_CHOSEN", None)
    monkeypatch.delenv("MARKINHO_WORKERS", raising=False)
    assert perf.ai_threads() == perf.default_workers()


def test_docling_recebe_o_limite_de_nucleos(monkeypatch):
    import pytest

    from markinho.engines import ENGINES

    eng = ENGINES["docling"]
    if not eng.available()[0]:
        pytest.skip("Docling só na edição COMPLETA")
    monkeypatch.setattr(perf, "_CHOSEN", 3)
    eng._cache.clear()
    from docling.datamodel.base_models import InputFormat

    conv = eng._converter({"ocr": False, "tables": False})
    assert conv.format_to_options[InputFormat.PDF].pipeline_options.accelerator_options.num_threads == 3
    monkeypatch.setattr(perf, "_CHOSEN", 1)
    conv2 = eng._converter({"ocr": False, "tables": False})          # mudou o perfil: novo conversor
    assert conv2.format_to_options[InputFormat.PDF].pipeline_options.accelerator_options.num_threads == 1
    eng._cache.clear()
