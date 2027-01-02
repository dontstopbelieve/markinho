"""Botão direito do Windows: “Converter para Markdown aqui” e instância única."""
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path

import pytest
from PySide6.QtCore import QCoreApplication, QSettings

from markinho.quick import convert_here, summary
from markinho.single import Listener, channel_name, forward

EX = Path(__file__).resolve().parent.parent / "exemplos"


def _settings(tmp_path, **values) -> QSettings:
    s = QSettings(str(tmp_path / "markinho.ini"), QSettings.IniFormat)
    for k, v in values.items():
        s.setValue(k.replace("__", "/"), v)
    s.sync()
    return s


def test_convert_here_writes_next_to_original(tmp_path):
    src = shutil.copy(EX / "relatorio.docx", tmp_path / "Relatório Final.docx")
    s = _settings(tmp_path)
    r = convert_here(src, s)
    assert not r.error and r.output == tmp_path / "Relatório Final.md"
    assert r.output.read_text(encoding="utf-8").strip()
    # de novo, sem mudanças: retomar (ligado por padrão) pula e não cria cópia
    r2 = convert_here(src, s)
    assert r2.skipped and r2.unchanged and r2.output == r.output
    assert not (tmp_path / "Relatório Final_2.md").exists()
    assert "sem mudanças" in summary([r, r2])[1] and "não mudou" in summary([r2])[1]
    # arquivo mudou: converte de novo, por cima do mesmo .md
    with open(src, "ab") as f:
        f.write(b"\0")
    r3 = convert_here(src, s)
    assert not r3.error and not r3.skipped and r3.output == r.output
    # retomar desligado: comportamento antigo, não sobrescreve (padrão "acrescentar _2")
    s.setValue("batch/resume", False)
    r4 = convert_here(src, s)
    assert r4.output.name == "Relatório Final_2.md"
    assert summary([r, r4])[1].startswith("2 arquivos convertidos")


def test_convert_here_retoma_o_que_ficou_pela_metade(tmp_path, monkeypatch):
    import markinho.core

    src = shutil.copy(EX / "relatorio.docx", tmp_path / "a.docx")
    s = _settings(tmp_path)
    real = markinho.core.convert

    def cai(*a, **k):
        raise RuntimeError("energia caiu")

    monkeypatch.setattr(markinho.core, "convert", cai)
    assert convert_here(src, s).error
    monkeypatch.setattr(markinho.core, "convert", real)
    r = convert_here(src, s)
    assert not r.error and r.output.name == "a.md"


def test_convert_here_uses_saved_naming_and_skip(tmp_path):
    src = shutil.copy(EX / "relatorio.docx", tmp_path / "relatorio.docx")
    s = _settings(tmp_path, naming__template="{n}_{nome}", naming__conflict="skip", naming__digits=2,
                  batch__resume=False)
    assert convert_here(src, s, index=0).output.name == "01_relatorio.md"
    assert convert_here(src, s, index=1).output.name == "02_relatorio.md"
    again = convert_here(src, s, index=0)
    assert again.skipped and "pulado" in summary([again])[1]


def test_convert_here_errors_are_reported(tmp_path, monkeypatch):
    import markinho.core
    from markinho.core import ConversionError

    s = _settings(tmp_path)
    r = convert_here(tmp_path / "nao_existe.pdf", s)
    assert r.error == "arquivo não encontrado" and r.output is None
    bad = tmp_path / "quebrado.docx"
    bad.write_bytes(b"isto nao e um docx")

    def falha(*a, **k):
        raise ConversionError("nenhum motor conseguiu ler o arquivo")

    monkeypatch.setattr(markinho.core, "convert", falha)
    r = convert_here(bad, s)
    assert r.error and not list(tmp_path.glob("*.md"))
    assert summary([r])[0] == "Markinho: terminou com erros"


def _espera(app, got):
    for _ in range(50):
        app.processEvents()
        if got:
            break


def test_single_instance_forwards_paths(tmp_path, monkeypatch):
    from markinho import models

    monkeypatch.setattr(models, "user_data_dir", lambda: tmp_path / "dados")
    app = QCoreApplication.instance() or QCoreApplication([])
    a, b = tmp_path / "a.pdf", tmp_path / "b.docx"
    a.write_text("x")
    b.write_text("x")
    got: list[str] = []
    name = channel_name(f"teste-{os.getpid()}")
    assert not forward(name, [str(a)], 300)           # ninguém escutando (e sem senha): esta instância segue
    lis = Listener(name, got.extend)
    assert lis.listen()
    assert oct((tmp_path / "dados" / f"{name}.senha").stat().st_mode)[-3:] == "600"
    # quem envia é outro processo, como na vida real (numa thread daqui, a espera dele travava quem recebe)
    code = ("import sys; from pathlib import Path; from markinho import models, single; "
            "models.user_data_dir = lambda: Path(sys.argv[1]); "
            "sys.exit(0 if single.forward(sys.argv[2], sys.argv[3:], 5000) else 1)")
    proc = subprocess.Popen([sys.executable, "-c", code, str(tmp_path / "dados"), name, str(a), str(b),
                             str(tmp_path / "nao.pdf")], cwd=EX.parent)
    fim = time.monotonic() + 30
    while proc.poll() is None and time.monotonic() < fim:
        app.processEvents()
        time.sleep(0.01)
    assert proc.wait(1) == 0
    _espera(app, got)
    lis.server.close()
    assert got == [str(a), str(b)]                     # só arquivos que existem


def test_single_instance_recusa_ordens_de_fora(tmp_path, monkeypatch):
    """Outro programa conecta no canal sem a senha (ou com comandos): o Markinho ignora."""
    import json

    from PySide6.QtNetwork import QLocalSocket

    from markinho import models
    from markinho.single import accept_paths

    monkeypatch.setattr(models, "user_data_dir", lambda: tmp_path / "dados")
    app = QCoreApplication.instance() or QCoreApplication([])
    a = tmp_path / "a.pdf"
    a.write_text("x")
    got: list[str] = []
    name = channel_name(f"intruso-{os.getpid()}")
    lis = Listener(name, got.extend)
    assert lis.listen()
    for msg in ({"paths": [str(a)]}, {"paths": [str(a)], "token": "0" * 64}):
        sock = QLocalSocket()
        sock.connectToServer(name)
        assert sock.waitForConnected(1000)
        sock.write((json.dumps(msg) + "\n").encode())
        sock.waitForBytesWritten(1000)
        sock.disconnectFromServer()
        for _ in range(20):
            app.processEvents()
    lis.server.close()
    assert got == []
    tok = lis.token
    assert accept_paths({"paths": [str(a)], "token": tok}, tok) == [str(a)]
    assert accept_paths({"paths": [str(a)], "token": tok, "cmd": "convert"}, tok) is None   # nenhum outro comando
    assert accept_paths({"paths": "x", "token": tok}, tok) is None
    assert accept_paths({"paths": ["--limpar", 3, str(a)], "token": tok}, tok) == [str(a)]
    assert accept_paths([], tok) is None and accept_paths({"paths": []}, "") is None


@pytest.mark.skipif(sys.platform == "win32", reason="isolamento das configurações usa XDG")
def test_quick_command_end_to_end(tmp_path):
    src = shutil.copy(EX / "relatorio.docx", tmp_path / "relatorio.docx")
    env = dict(os.environ, QT_QPA_PLATFORM="offscreen", XDG_CONFIG_HOME=str(tmp_path / "cfg"), MARKINHO_QUIET="1")
    p = subprocess.run([sys.executable, "-m", "markinho", "--converter-aqui", str(src)], env=env,
                       capture_output=True, text=True, timeout=120)
    assert p.returncode == 0, p.stderr
    assert (tmp_path / "relatorio.md").is_file()


@pytest.mark.skipif(sys.platform == "win32", reason="isolamento das configurações usa XDG")
def test_quick_many_files_at_once(tmp_path):
    """Seleção múltipla: o Windows abre uma instância por arquivo, quase ao mesmo tempo."""
    files = [shutil.copy(EX / "relatorio.docx", tmp_path / f"doc{i}.docx") for i in range(5)]
    env = dict(os.environ, QT_QPA_PLATFORM="offscreen", XDG_CONFIG_HOME=str(tmp_path / "cfg"), MARKINHO_QUIET="1")
    procs = [subprocess.Popen([sys.executable, "-m", "markinho", "--converter-aqui", str(f)], env=env,
                              stdout=subprocess.PIPE, stderr=subprocess.PIPE) for f in files]
    for p in procs:
        out, err = p.communicate(timeout=180)
        assert p.returncode == 0, err.decode("utf-8", "replace")[-3000:]
    assert sorted(x.name for x in tmp_path.glob("*.md")) == [f"doc{i}.md" for i in range(5)]


def test_senha_do_canal_com_varias_instancias_juntas(tmp_path, monkeypatch):
    """Seleção múltipla: várias instâncias gravando a senha do canal ao mesmo tempo não podem cair
    (antes, o arquivo temporário era o mesmo para todas e uma delas parava com erro)."""
    import threading

    from markinho import single

    monkeypatch.setattr(single, "token_path", lambda name: tmp_path / "dados" / f"{name}.senha")
    errors, tokens = [], []

    def write():
        try:
            for _ in range(30):
                tokens.append(single._new_token("canal"))
        except Exception as exc:  # noqa: BLE001
            errors.append(exc)

    threads = [threading.Thread(target=write) for _ in range(8)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    assert not errors
    assert (tmp_path / "dados" / "canal.senha").read_text(encoding="ascii") in tokens
    assert not list((tmp_path / "dados").glob("*.tmp"))                  # nenhum temporário esquecido
    # sem conseguir gravar (pasta sem permissão, disco cheio…), a instância segue sem cair
    monkeypatch.setattr(single, "token_path", lambda name: tmp_path / "arquivo" / "x" / "canal.senha")
    (tmp_path / "arquivo").write_text("não é pasta")
    assert len(single._new_token("canal")) == 64


def test_convert_to_chosen_target_and_export(tmp_path):
    from markinho.quick import default_target, export_one

    src = shutil.copy(EX / "relatorio.docx", tmp_path / "relatorio.docx")
    s = _settings(tmp_path)
    assert default_target(Path(src), s) == tmp_path / "relatorio.md"
    dest = tmp_path / "escolhido" / "meu nome.md"
    r = convert_here(src, s, target=dest)
    assert not r.error and r.output == dest and dest.read_text(encoding="utf-8").strip()
    out = export_one(dest, "html", tmp_path / "saida.html")
    assert not out.error and "<h1" in (tmp_path / "saida.html").read_text(encoding="utf-8")
    abnt = export_one(dest, "docx", tmp_path / "abnt.docx", {"template": "abnt", "number_sections": True})
    assert not abnt.error and (tmp_path / "abnt.docx").stat().st_size > 1000
    assert "não encontrado" in export_one(tmp_path / "x.md", "html", tmp_path / "y.html").error


def test_convert_here_reports_page_progress(tmp_path):
    import sys

    sys.path.insert(0, str(Path(__file__).parent))
    from make_pdf import make_pdf

    pdf = make_pdf(tmp_path / "longo.pdf", pages=4)
    seen = []
    r = convert_here(pdf, _settings(tmp_path), progress=lambda d, t: seen.append((d, t)))
    assert not r.error and seen and seen[-1] == (4, 4)
