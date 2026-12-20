# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 dontstopbelieve — Markinho
"""A saída nunca destrói o original nem um destino que não seja arquivo comum; erros de gravação são mapeados."""
import contextlib
import errno
import io
import json

import pytest

from markinho import batch
from markinho.errors import CodedError


def _cli(args):
    from markinho.__main__ import cli
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        code = cli(args)
    return code, out.getvalue(), err.getvalue()


def test_saida_igual_a_entrada_e_recusada(tmp_path):
    f = tmp_path / "nota.txt"
    f.write_text("original\n", encoding="utf-8")
    code, _, err = _cli([str(f), "-o", str(f)])
    assert code == 1 and "saida_invalida" in err and f.read_text(encoding="utf-8") == "original\n"


def test_saida_igual_a_entrada_em_lote_com_overwrite(tmp_path):
    f = tmp_path / "a.md"
    f.write_text("# a\n\ntexto\n", encoding="utf-8")
    code, _, err = _cli([str(f), str(tmp_path / "b.md"), "-o", str(tmp_path) + "/", "--se-existir", "overwrite",
                         "--nome", "{nome}"])
    assert code == 1 and f.read_text(encoding="utf-8") == "# a\n\ntexto\n"


def test_destino_que_nao_e_arquivo_comum_nao_e_substituido(tmp_path):
    d = tmp_path / "pasta"
    d.mkdir()
    with pytest.raises(OSError):
        batch.atomic_write(d, "x")
    assert d.is_dir()


def test_erro_de_gravacao_vira_codigo_e_lote_segue(tmp_path):
    a = tmp_path / "a.txt"
    a.write_text("um texto simples para converter\n", encoding="utf-8")
    pai_e_arquivo = tmp_path / "arq"
    pai_e_arquivo.write_text("x", encoding="utf-8")
    code, out, err = _cli([str(a), "-o", str(pai_e_arquivo / "x.md"), "--json"])
    d = json.loads(out)
    assert code == 1 and d["files"][0]["error_code"] == "saida_invalida" and "Traceback" not in err


def test_disco_cheio_tem_codigo_proprio(tmp_path, monkeypatch):
    a = tmp_path / "a.txt"
    a.write_text("um texto simples para converter\n", encoding="utf-8")

    def cheio(*_a, **_k):
        raise OSError(errno.ENOSPC, "No space left on device")
    monkeypatch.setattr(batch, "atomic_write", cheio)
    code, out, _ = _cli([str(a), "-o", str(tmp_path / "s.md"), "--json"])
    assert code == 1 and json.loads(out)["files"][0]["error_code"] == "disco_cheio"
    assert CodedError  # o código existe no mapa (conferido também por test_projeto)


def test_arquivo_gravado_segue_o_umask_e_mantem_o_modo_de_quem_ja_existia(tmp_path):
    import os
    import stat
    if os.name == "nt":
        pytest.skip("permissões POSIX")
    novo = tmp_path / "novo.md"
    batch.atomic_write(novo, "x")
    assert stat.S_IMODE(novo.stat().st_mode) == 0o666 & ~batch._UMASK        # não mais 0600
    velho = tmp_path / "velho.md"
    velho.write_text("a")
    os.chmod(velho, 0o640)
    batch.atomic_write(velho, "b")
    assert stat.S_IMODE(velho.stat().st_mode) == 0o640


def test_ctrl_c_nao_despeja_traceback(monkeypatch, capsys):
    import markinho.__main__ as m

    def para(_argv):
        raise KeyboardInterrupt
    monkeypatch.setattr(m, "cli", para)
    monkeypatch.setattr("sys.argv", ["markinho", "a.pdf"])
    assert m.main() == 130
    assert "Traceback" not in capsys.readouterr().err


def test_pasta_como_entrada_explica_o_que_fazer(tmp_path):
    code, _, err = _cli([str(tmp_path)])
    assert code == 1 and "é uma pasta" in err


def test_nome_ocupado_por_outra_conversao_nao_e_sobrescrito(tmp_path):
    from markinho import batch
    alvo = tmp_path / "a.md"
    batch.atomic_write(alvo, "primeira", new_only=True)
    with pytest.raises(FileExistsError):
        batch.atomic_write(alvo, "segunda", new_only=True)
    assert alvo.read_text() == "primeira"
    assert not list(tmp_path.glob(".~*"))           # nenhum temporário sobra


def test_lote_pega_o_proximo_nome_se_outro_ocupou(tmp_path, monkeypatch):
    from markinho import batch
    real = batch.atomic_write
    visto = {"n": 0}

    def fake(path, data, new_only=False):
        if new_only and visto["n"] == 0:             # outro processo “chega primeiro” ao nome escolhido
            visto["n"] += 1
            real(path, "de outro", new_only=False)
        return real(path, data, new_only=new_only)

    monkeypatch.setattr(batch, "atomic_write", fake)
    a, b = tmp_path / "a.txt", tmp_path / "b.txt"
    a.write_text("texto a")
    b.write_text("texto b")
    out = tmp_path / "saida"
    code, _, _ = _cli([str(a), str(b), "-o", str(out)])
    assert code == 0
    textos = sorted(p.read_text() for p in out.glob("*.md"))
    assert any("de outro" in t for t in textos) and any("texto a" in t for t in textos)
    assert len(textos) == 3


def test_substituir_com_regex(tmp_path):
    a = tmp_path / "a.txt"
    a.write_text("Rascunho 12 e Rascunho 7\n", encoding="utf-8")
    out = tmp_path / "a.md"
    code, _, err = _cli([str(a), "-o", str(out), "--substituir", r"Rascunho (\d+)=>Final-\1", "--substituir", "e=>E"])
    assert code == 0 and "Final-12 E Final-7" in out.read_text(encoding="utf-8")
    assert "trocas feitas" in err
    with pytest.raises(SystemExit):
        _cli([str(a), "-o", str(out), "--substituir", "sem separador"])
    with pytest.raises(SystemExit):
        _cli([str(a), "-o", str(out), "--substituir", "(=>x"])
