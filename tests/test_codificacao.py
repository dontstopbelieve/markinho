# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 dontstopbelieve — Markinho
from markinho import convert
from markinho.codificacao import decode

TXT = "Ação rápida: coração e pão.\nSegunda linha com mais texto em português.\n"


def test_utf8_e_ascii():
    assert decode("olá".encode())[1:] == ("UTF-8", True)
    assert decode(b"abc")[1] == "ASCII"


def test_utf16_com_e_sem_marca():
    assert decode(TXT.encode("utf-16"))[0] == TXT
    assert decode(TXT.encode("utf-16-le"))[0] == TXT
    assert decode(TXT.encode("utf-16-be"))[0] == TXT
    assert decode(TXT.encode("utf-32"))[0] == TXT
    assert decode(TXT.encode("utf-8-sig"))[1] == "UTF-8 com marca"


def test_windows_1252_e_outras():
    assert decode(TXT.encode("cp1252"))[0:3:2] == (TXT, True)
    ru = "Привет, мир! Это проверка кодировки текста."
    assert decode(ru.encode("cp1251"))[0] == ru
    jp = "これは日本語のテキストです。文字コードの確認をします。"
    assert decode(jp.encode("shift_jis"))[0] == jp


def test_conversao_mostra_a_codificacao(tmp_path):
    f = tmp_path / "a.txt"
    f.write_bytes(TXT.encode("utf-16"))
    r = convert(f)
    assert TXT.strip() in r.markdown
    assert any("UTF-16" in w for w in r.warnings)
    g = tmp_path / "b.txt"
    g.write_text(TXT, encoding="utf-8")
    assert not any("Codificação" in w for w in convert(g).warnings)


def test_mais_extensoes_de_codigo(tmp_path):
    for ext, lang in ((".kt", "kotlin"), (".ps1", "powershell"), (".swift", "swift"), (".diff", "diff")):
        f = tmp_path / f"x{ext}"
        f.write_text("linha 1\n", encoding="utf-8")
        assert f"```{lang}" in convert(f).markdown
