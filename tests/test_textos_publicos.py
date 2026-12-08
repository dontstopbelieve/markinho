"""Textos públicos nunca prometem “nada sai do computador” (decidido em 05/12/2026, cautela jurídica): diga
“não precisa acessar nada fora do computador” / “funciona sem internet”."""
import re

PROIBIDO = re.compile(r"nothing is uploaded|nothing leaves|never leaves (?:your|the) (?:computer|machine)|"
                      r"nada sai(?:u)? do computador|nada sale del ordenador", re.I)


def test_skill_e_instrucoes_para_ia():
    from markinho.agent_skill import skill_text

    assert not PROIBIDO.search(skill_text())


def test_creditos():
    from markinho import credits

    textos = [str(v) for c in tuple(credits.INCLUDED) + tuple(credits.INSPIRED_BY) for v in vars(c).values()]
    assert textos
    assert not any(PROIBIDO.search(t) for t in textos)
