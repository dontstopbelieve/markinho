# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 dontstopbelieve — Markinho
"""Proteções de 12/12/2026: SVG sem código, fotos sem GPS mesmo sem anonimizar, imagem gigante recusada com mensagem
clara e aviso de link disfarçado (golpe do login falso). Tudo com réplicas feitas no teste."""
import io

import pytest
from PIL import Image

from markinho import convert
from markinho.assets import AssetSink, clean_image, clean_svg
from markinho.errors import CodedError, code_of
from markinho.safety import deceptive_links, open_image_checked

SVG_MAU = (b'<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" onload="alert(1)">'
           b'<script>alert(2)</script><a xlink:href="javascript:alert(3)"><rect width="10" height="10"/></a>'
           b'<image href="http://exemplo.invalid/rastreio.png"/><foreignObject><p>x</p></foreignObject>'
           b'<style>@import url(http://exemplo.invalid/a.css);</style></svg>')


def test_svg_perde_o_codigo_e_mantem_o_desenho():
    out = clean_svg(SVG_MAU)
    txt = out.decode()
    for bad in ("script", "onload", "javascript", "exemplo.invalid", "foreignObject", "@import"):
        assert bad not in txt
    assert "<rect" in txt
    limpo = b'<svg xmlns="http://www.w3.org/2000/svg"><rect width="5" height="5"/></svg>'
    assert clean_image(limpo, ".svg") == (limpo, "")                      # sem nada perigoso: intacto


@pytest.mark.parametrize("bad", [b"<svg><unclosed", b'<!DOCTYPE svg [<!ENTITY a "x">]><svg>&a;</svg>', b"<html/>"])
def test_svg_estranho_fica_de_fora(bad):
    assert clean_image(bad, ".svg") == (None, "svg_removed")
    sink = AssetSink("doc")
    assert "SVG retirada" in sink.add(bad, ".svg") and not sink.files


def _jpeg_com_gps() -> bytes:
    im = Image.new("RGB", (8, 8), "red")
    exif = Image.Exif()
    exif[0x8825] = {1: "S", 2: (23.0, 33.0, 0.0)}                     # GPSInfo
    exif[0x010F] = "Câmera de teste"
    buf = io.BytesIO()
    im.save(buf, "JPEG", exif=exif.tobytes())
    return buf.getvalue()


def test_foto_sem_gps_mesmo_sem_anonimizar():
    data = _jpeg_com_gps()
    assert Image.open(io.BytesIO(data)).getexif()
    sink = AssetSink("doc")
    ref = sink.add(data, ".jpg")
    saved = sink.files[ref[ref.index("(") + 1:-1]]
    assert not Image.open(io.BytesIO(saved)).getexif()
    assert Image.open(io.BytesIO(saved)).size == (8, 8) and sink.cleaned["meta"] == 1


def test_imagem_gigante_recusada_com_mensagem_clara(tmp_path, monkeypatch):
    from markinho import safety

    p = tmp_path / "grande.png"
    Image.new("L", (400, 300)).save(p)
    monkeypatch.setattr(safety, "MAX_IMAGE_PIXELS", 100_000)
    with pytest.raises(CodedError) as e:
        open_image_checked(p).close()
    assert code_of(e.value) == "arquivo_recusado_seguranca" and "400 × 300" in str(e.value)
    monkeypatch.setattr(Image, "MAX_IMAGE_PIXELS", 1000)                # a biblioteca recusa antes de nós
    with pytest.raises(CodedError):
        open_image_checked(p).close()


def test_links_disfarcados():
    md = ("[www.bb.com.br](https://bb-login.netlify.app/x) · [site oficial](https://www.gov.br) · "
          "[www.gov.br/receita](https://www.gov.br/receita/a) · [stf.jus.br](https://portal.stf.jus.br/) · "
          "[https://exemplo.com](https://outro.org/?a=1) · [contato@x.com](https://x.com) · [a.b](ftp://c.d)")
    assert deceptive_links(md) == [("www.bb.com.br", "https://bb-login.netlify.app/x"),
                                    ("https://exemplo.com", "https://outro.org/?a=1")]


def test_conversao_avisa_link_disfarcado_e_gps(tmp_path):
    import base64

    foto = base64.b64encode(_jpeg_com_gps()).decode()
    f = tmp_path / "golpe.md"
    f.write_text("# Aviso\n\nAtualize seus dados em [www.seubanco.com.br](https://seubanco-login.example.net/entrar)."
                 f"\n\n![foto](data:image/jpeg;base64,{foto})\n", encoding="utf-8")
    r = convert(f, "native")
    texto = "\n".join(r.warnings)
    assert "link disfarçado" in texto and "seubanco-login.example.net" in texto
    assert "GPS" in texto
