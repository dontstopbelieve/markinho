from markinho import edition


def test_source_run_has_no_edition():
    assert edition.current() is None and edition.label() == "código-fonte"
    assert edition.upgrade_hint("docling") == ""


def test_marker_and_hints(tmp_path, monkeypatch):
    marker = tmp_path / "edition.txt"
    monkeypatch.setattr(edition, "_marker", lambda: marker)
    marker.write_text("padrao")
    assert edition.current() is edition.PADRAO
    assert edition.upgrade_hint("pandoc") == "" and "COMPLETA" in edition.upgrade_hint("docling")
    marker.write_text("completa")
    assert edition.upgrade_hint("docling") == ""


def test_editions_are_cumulative():
    assert set(edition.PADRAO.features) < set(edition.COMPLETA.features)
    assert list(edition.EDITIONS) == ["padrao", "completa"]
    assert any("OCR" in f for f in edition.PADRAO.features) and any("Pandoc" in f for f in edition.PADRAO.features)


def test_modelos_embutidos_no_windows_linux_e_mac(tmp_path, monkeypatch):
    """COMPLETA: modelos ao lado do programa (Windows/Linux) ou em Markinho.app/Contents/Resources (macOS)."""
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
