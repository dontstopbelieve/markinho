# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 dontstopbelieve — Markinho
"""Anonimização com documentos de outros países (SSN, NI, DNI/NIE, CUIT/CUIL, CURP), datas e endereços em inglês e
espanhol, e marcadores no idioma da interface. Os exemplos dos guias são conferidos aqui (o guia não pode mentir)."""
import time

import pytest

from markinho import i18n
from markinho.anonymize import (AnonOptions, anonymize, valid_cuit, valid_curp, valid_dni, valid_nino,
                                valid_ssn)


@pytest.fixture
def idioma():
    yield i18n.set_language_for_tests
    i18n.set_language_for_tests("pt")


def test_validadores():
    assert valid_ssn("123-45-6789") and not valid_ssn("000-12-3456") and not valid_ssn("666-12-3456")
    assert not valid_ssn("912-34-5678") and not valid_ssn("123-00-4567") and not valid_ssn("123-45-0000")
    assert valid_nino("AB 12 34 56 C") and not valid_nino("GB123456A")
    assert valid_dni("12345678Z") and not valid_dni("12345678A") and valid_dni("X1234567L")
    assert valid_cuit("20-12345678-6") and not valid_cuit("20-12345678-5") and not valid_cuit("99-12345678-6")
    assert valid_curp("BADD110313HCMLNS09") and valid_curp("HEGG560427MVZRRL05")
    assert not valid_curp("BADD111313HCMLNS09") and not valid_curp("BADD110313HXXLNS09")   # mês 13; estado XX


def test_exemplo_do_guia_em_ingles(idioma):
    idioma("en")
    md, _ = anonymize("Patient John Smith, SSN 123-45-6789, born on March 5, 1980, lives at 42 Oak Street",
                      AnonOptions())
    assert md == "Patient [PERSON 1], SSN [SSN 1], born on [BIRTH DATE 1], lives at [ADDRESS 1]"
    md, _ = anonymize("O réu João da Silva, CPF 123.456.789-09, mora na Rua das Flores, 123", AnonOptions())
    assert md == "O réu [PERSON 1], CPF [CPF 1], mora na [ADDRESS 1]"


def test_exemplo_do_guia_em_espanhol(idioma):
    idioma("es")
    md, _ = anonymize("La paciente María García, DNI 12345678Z, nacida el 5 de marzo de 1980, vive en la Calle "
                      "Mayor 12", AnonOptions())
    assert md == ("La paciente [PERSONA 1], DNI [DNI 1], nacida el [NACIMIENTO 1], vive en la [DIRECCIÓN 1]")
    md, _ = anonymize("O réu João da Silva, CPF 123.456.789-09, mora na Rua das Flores, 123", AnonOptions())
    assert md == "O réu [PERSONA 1], CPF [CPF 1], mora na [DIRECCIÓN 1]"


def test_exemplo_do_guia_em_portugues():
    md, _ = anonymize("O réu João da Silva, CPF 123.456.789-09, mora na Rua das Flores, 123", AnonOptions())
    assert md == "O réu [PESSOA 1], CPF [CPF 1], mora na [ENDEREÇO 1]"


def test_outros_documentos_e_siglas(idioma):
    idioma("en")
    md, _ = anonymize("Mr. Smith's NI number is AB 12 34 56 C. CUIT 20-12345678-6.", AnonOptions())
    assert "[NI 1]" in md and "[CUIT 1]" in md and "NI number" in md         # a sigla não vira parte do nome


def test_numeros_comuns_nao_sao_trocados():
    texto = ("Pedido 912-34-5678, código 12345678A, nota 20-12345678-5, versão 1.2.3 e telefone interno 1234.")
    md, rep = anonymize(texto, AnonOptions(kinds=["ssn", "dni", "cuit", "nino", "curp"]))
    assert md == texto and not rep.counts


def test_endereco_em_ingles_nao_trava():
    ruim = ("12 " + "Abcdef " * 3000 + "\n") * 3 + "5 " + "Street " * 3000
    t = time.perf_counter()
    anonymize(ruim, AnonOptions())
    assert time.perf_counter() - t < 5
