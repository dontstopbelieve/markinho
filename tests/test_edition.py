from markinho import edition


def test_source_run_has_no_edition():
    assert edition.current() is None and edition.label() == "código-fonte"
    assert edition.upgrade_hint("docling") == ""


def test_instalador_unico_e_dica_do_pacote(tmp_path, monkeypatch):
    """Um instalador só (12/12/2026): sem edições; o que falta é um pacote extra, nunca outra edição."""
    marker = tmp_path / "edition.txt"
    monkeypatch.setattr(edition, "_marker", lambda: marker)
    marker.write_text("completa")
    assert edition.current() is edition.MARKINHO and edition.label() == "programa instalado"
    assert "IA de layout" in edition.upgrade_hint("docling") and "Pacotes extras" in edition.upgrade_hint("docling")
    assert edition.upgrade_hint("pandoc") == "" and edition.upgrade_hint("ocr") == ""
    marker.write_text("")
    assert edition.current() is None


def test_recursos_do_programa():
    assert list(edition.EDITIONS) == ["markinho"]
    feats = edition.MARKINHO.features
    assert any("OCR" in f for f in feats) and any("Pandoc" in f for f in feats) and any("Docling" in f for f in feats)
    assert not any("COMPLETA" in f or "PADRÃO" in f for f in feats)


def test_modelos_embutidos_no_windows_linux_e_mac(tmp_path, monkeypatch):
    """Versões antigas (COMPLETA) traziam modelos ao lado do programa (Windows/Linux) ou em Markinho.app/Contents/
    Resources (macOS); continuam sendo achados se existirem."""
    import sys

    from markinho import models

    monkeypatch.setenv("MARKINHO_MODELS", str(tmp_path / "de-fora"))   # ignorada: não aponta outra pasta
    monkeypatch.setattr(sys, "frozen", True, raising=False)
    win = tmp_path / "Markinho"
    (win / "models").mkdir(parents=True)
    monkeypatch.setattr(sys, "executable", str(win / "Markinho.exe"))
    assert models.bundled_models_dir() == win / "models"
    mac = tmp_path / "Markinho.app" / "Contents"
    (mac / "MacOS").mkdir(parents=True)
    (mac / "Resources" / "models").mkdir(parents=True)
    monkeypatch.setattr(sys, "executable", str(mac / "MacOS" / "Markinho"))
    assert models.bundled_models_dir() == mac / "Resources" / "models"
    monkeypatch.setattr(sys, "executable", str(tmp_path / "vazio" / "Markinho"))
    assert models.bundled_models_dir() is None
