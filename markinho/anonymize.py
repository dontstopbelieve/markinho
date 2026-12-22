# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 dontstopbelieve — Markinho
"""Anonimização do Markdown convertido: dados pessoais, lista de palavras, metadados e imagens.

Tudo roda no computador, só com regras (nenhum modelo de IA, nada vai para a internet).
Os números com dígito verificador (CPF, CNPJ, PIS, título de eleitor, cartão) só são trocados
quando o dígito confere, para não apagar números que não são documentos.

Segurança: as expressões abaixo têm tamanho limitado ({1,64} etc.) e não usam `.*?` seguido de
espaço/fechamento — texto preparado não consegue travar o programa (ver tests/test_anonymize.py).

Atenção: a anonimização automática nunca é 100%. Trocar nomes por [PESSOA 1] é pseudonimização;
o usuário deve revisar o resultado.
"""
from __future__ import annotations

from .i18n import tr
from .textfix import fold as _fold

import re
from collections import Counter
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable

DISCLAIMER = (tr("O Markinho não se responsabiliza por dados que deixarem de ser encontrados ou que forem trocados "
              "por engano. Cabe a você revisar o arquivo anonimizado antes de qualquer uso ou compartilhamento."))
LIST_HELP = (tr("Maiúsculas, minúsculas e acentos não fazem diferença: “joão”, “JOÃO” e “Joao” são iguais. "
             "Mas cada forma diferente precisa estar na lista: “João da Silva” não esconde “João”, "
             "“Sr. Silva” nem “J. Silva”. Escreva todas as variações, uma por linha (apelidos, sobrenome "
             "sozinho, siglas, plural, erros de digitação comuns). Para que variações virem o mesmo "
             "marcador, use “termo = substituto” (ex.: “João = [PESSOA A]”). Para separar por tipo, crie "
             "rótulos: uma linha “[EMPRESA]” faz os termos de baixo virarem [EMPRESA 1], [EMPRESA 2]…; "
             "sem rótulo, viram [NOME 1], [NOME 2]…"))

# (id, rótulo na interface, marcador, ligado por padrão)
KINDS: list[tuple[str, str, str, bool]] = [
    ("cpf", "CPF", "CPF", True),
    ("cnpj", tr("CNPJ (inclui o novo CNPJ com letras)"), "CNPJ", True),
    ("pis", "PIS/PASEP/NIS", "PIS", True),
    ("titulo", tr("Título de eleitor"), "TÍTULO DE ELEITOR", True),
    ("rg", tr("RG e CNH (quando escritos “RG”/“CNH” antes do número)"), "DOCUMENTO", True),
    ("cartao", tr("Cartão de crédito"), "CARTÃO", True),
    ("email", "E-mail", "E-MAIL", True),
    ("telefone", tr("Telefone"), "TELEFONE", True),
    ("cep", "CEP", "CEP", True),
    ("processo", tr("Número de processo (padrão do CNJ)"), "PROCESSO", True),
    ("oab", tr("Registro na OAB"), "OAB", True),
    ("endereco", tr("Endereço (Rua, Av., Travessa… com número)"), "ENDEREÇO", True),
    ("nascimento", tr("Data de nascimento (depois de “nascido em”, “data de nascimento”…)"), "NASCIMENTO", True),
    ("ssn", tr("SSN — Social Security Number (EUA)"), "SSN", True),
    ("nino", tr("National Insurance Number (Reino Unido)"), "NI", True),
    ("dni", tr("DNI/NIE (Espanha)"), "DNI", True),
    ("cuit", tr("CUIT/CUIL (Argentina)"), "CUIT", True),
    ("curp", tr("CURP (México)"), "CURP", True),
    ("placa", tr("Placa de veículo (quando escrita “placa” antes)"), "PLACA", False),
    ("ip", tr("Endereço IP"), "IP", False),
    ("assinatura", tr("Assinaturas eletrônicas (“Assinado eletronicamente por…”)"), "PESSOA", True),
    ("nomes", tr("Nomes depois de Sr., Dra., réu, autor, paciente, nome:…"), "PESSOA", True),
    ("nomes_ia", tr("Nomes sem pista (“Ontem Maria Souza…”), pelo pacote extra Nomes"), "PESSOA", True),
]
# marcadores no idioma da interface (o texto anonimizado fica legível para quem usa o Markinho em inglês ou
# espanhol); siglas de documentos (CPF, SSN, DNI…) e rótulos criados pela pessoa ficam como estão
MARKER_NAMES = {
    "en": {"PESSOA": "PERSON", "NOME": "NAME", "ENDEREÇO": "ADDRESS", "NASCIMENTO": "BIRTH DATE",
           "TELEFONE": "PHONE", "CARTÃO": "CARD", "DOCUMENTO": "ID", "TÍTULO DE ELEITOR": "VOTER ID",
           "PROCESSO": "CASE", "PLACA": "PLATE", "OCULTO": "HIDDEN", "CEP": "POSTAL CODE"},
    "es": {"PESSOA": "PERSONA", "NOME": "NOMBRE", "ENDEREÇO": "DIRECCIÓN", "NASCIMENTO": "NACIMIENTO",
           "TELEFONE": "TELÉFONO", "E-MAIL": "CORREO", "CARTÃO": "TARJETA", "TÍTULO DE ELEITOR": "TÍTULO ELECTORAL",
           "PROCESSO": "PROCESO", "PLACA": "MATRÍCULA", "CEP": "CÓDIGO POSTAL"},
}


def shown_marker(marker: str) -> str:
    from .i18n import language

    return MARKER_NAMES.get(language(), {}).get(marker, marker)


KIND_LABELS = {k: lbl for k, lbl, _, _ in KINDS}
MARKERS = {k: m for k, _, m, _ in KINDS}
DEFAULT_KINDS = [k for k, _, _, on in KINDS if on]

MODES = [
    ("marcador", tr("Marcador: [CPF], [E-MAIL], [PESSOA]")),
    ("pseudonimo", tr("Pseudônimo numerado: [PESSOA 1], [CPF 2] (o mesmo dado recebe sempre o mesmo número)")),
    ("mascara", tr("Máscara parcial: ***.456.789-**, j***@e***.com, J. S.")),
]


@dataclass
class AnonOptions:
    kinds: list[str] = field(default_factory=lambda: list(DEFAULT_KINDS))
    mode: str = "pseudonimo"
    words: str = ""              # uma palavra/expressão por linha; "termo = substituto" é opcional
    metadata: bool = True        # tirar autor, datas, assunto e nome do arquivo do frontmatter
    image_metadata: bool = True  # tirar EXIF/GPS das imagens (sem perder qualidade)
    remove_images: bool = False  # não incluir imagens (fotos, assinaturas escaneadas)
    birth_year: bool = False     # data de nascimento → só o ano (generalização, em vez de esconder tudo)
    save_mapping: bool = False   # gravar a tabela de correspondência ([PESSOA 1] = …) em arquivo separado
    list_file: str = ""          # lista padrão num arquivo .txt (mesmo formato), usada junto com `words`


@dataclass
class AnonReport:
    counts: Counter = field(default_factory=Counter)
    # pseudônimo → formas originais encontradas (só no modo pseudônimo; para a tabela de correspondência)
    mapping: dict[str, list[str]] = field(default_factory=dict)
    list_error: str = ""         # a lista padrão (arquivo) não pôde ser lida: o aviso diz qual e por quê
    # o que ficou no texto e ainda pode ajudar a identificar alguém (tipo → quantidade)
    residual: Counter = field(default_factory=Counter)

    def residual_summary(self) -> str:
        """“Ainda podem identificar alguém: …” — vazio se nada sobrou."""
        if not self.residual:
            return ""
        names = {**{k: lbl.split(" (")[0] for k, lbl in KIND_LABELS.items()}, "idade": tr("Idade"),
                 "nomes_sem_pista": tr("Possíveis nomes sem pista"),
                 "cpf_invalido": tr("CPF com dígito inválido"), "cnpj_invalido": tr("CNPJ com dígito inválido")}
        items = " · ".join(f"{names.get(k, k)}: {n}" for k, n in self.residual.most_common())
        msg = tr("Ainda podem ajudar a identificar alguém (não foram trocados): {0}. Tirar só o nome não basta: "
                 "revise ou marque esses tipos.").format(items)
        if "nomes_sem_pista" in self.residual:
            msg += " " + tr("Para trocar nomes sem pista, instale o pacote extra “Nomes” (Ferramentas › Pacotes extras).")
        return msg

    @property
    def total(self) -> int:
        return sum(self.counts.values())

    def summary(self) -> str:
        if not self.total:
            return tr("nenhum dado pessoal encontrado")
        names = {**{k: lbl.split(" (")[0] for k, lbl in KIND_LABELS.items()}, "lista": tr("Sua lista"),
                 "nomes": tr("Nomes"), "assinatura": tr("Assinaturas")}
        return " · ".join(f"{names.get(k, k)}: {n}" for k, n in self.counts.most_common())


# --------------------------------------------------------------------------- #
# Dígitos verificadores
# --------------------------------------------------------------------------- #
def _digits(s: str) -> str:
    return re.sub(r"\D", "", s)


def valid_cpf(s: str) -> bool:
    d = _digits(s)
    if len(d) != 11 or d == d[0] * 11:
        return False
    for n in (9, 10):
        total = sum(int(d[i]) * (n + 1 - i) for i in range(n))
        if (total * 10 % 11) % 10 != int(d[n]):
            return False
    return True


def valid_cnpj(s: str) -> bool:
    """CNPJ numérico ou alfanumérico (a partir de 2026: letras nas 12 primeiras posições)."""
    c = re.sub(r"[.\-/\s]", "", s.upper())
    if len(c) != 14 or not re.fullmatch(r"[0-9A-Z]{12}\d{2}", c) or c == c[0] * 14:
        return False
    vals = [ord(ch) - 48 for ch in c]
    for n in (12, 13):
        weights = list(range(n - 7, 1, -1)) + list(range(9, 1, -1))
        total = sum(v * w for v, w in zip(vals[:n], weights))
        dv = 0 if total % 11 < 2 else 11 - total % 11
        if dv != vals[n]:
            return False
    return True


def valid_pis(s: str) -> bool:
    d = _digits(s)
    if len(d) != 11 or d == d[0] * 11:
        return False
    total = sum(int(a) * w for a, w in zip(d[:10], (3, 2, 9, 8, 7, 6, 5, 4, 3, 2)))
    dv = 11 - total % 11
    return (0 if dv >= 10 else dv) == int(d[10])


def valid_titulo(s: str) -> bool:
    d = _digits(s)
    if len(d) != 12:
        return False
    uf = int(d[8:10])
    if not 1 <= uf <= 28:
        return False
    r1 = sum(int(a) * w for a, w in zip(d[:8], range(2, 10))) % 11
    dv1 = 0 if r1 == 10 else r1
    if uf in (1, 2) and r1 == 0:
        dv1 = 1
    r2 = (int(d[8]) * 7 + int(d[9]) * 8 + dv1 * 9) % 11
    dv2 = 0 if r2 == 10 else r2
    if uf in (1, 2) and r2 == 0:
        dv2 = 1
    return int(d[10]) == dv1 and int(d[11]) == dv2


def valid_luhn(s: str) -> bool:
    d = _digits(s)
    if not 13 <= len(d) <= 19:
        return False
    total = 0
    for i, ch in enumerate(reversed(d)):
        n = int(ch)
        if i % 2:
            n = n * 2 - 9 if n > 4 else n * 2
        total += n
    return total % 10 == 0


def valid_ssn(s: str) -> bool:
    """SSN dos EUA: área diferente de 000, 666 e 900–999; grupo ≠ 00; série ≠ 0000."""
    d = _digits(s)
    return (len(d) == 9 and d[:3] not in ("000", "666") and d[0] != "9" and d[3:5] != "00"
            and d[5:] != "0000")


def valid_nino(s: str) -> bool:
    """National Insurance (Reino Unido): prefixos que nunca são usados ficam de fora."""
    v = re.sub(r"\s", "", s.upper())
    return len(v) == 9 and v[:2] not in ("BG", "GB", "NK", "KN", "TN", "NT", "ZZ")


def valid_dni(s: str) -> bool:
    """DNI/NIE da Espanha: a letra final confere com o número (resto da divisão por 23)."""
    v = re.sub(r"[\s-]", "", s.upper())
    if v[:1] in "XYZ":
        v = str("XYZ".index(v[0])) + v[1:]
    if not re.fullmatch(r"\d{8}[A-Z]", v):
        return False
    return "TRWAGMYFPDXBNJZSQVHLCKE"[int(v[:8]) % 23] == v[8]


def valid_cuit(s: str) -> bool:
    """CUIT/CUIL da Argentina: dígito verificador (módulo 11)."""
    d = _digits(s)
    if len(d) != 11 or d[:2] not in ("20", "23", "24", "25", "26", "27", "30", "33", "34"):
        return False
    total = sum(int(x) * w for x, w in zip(d[:10], (5, 4, 3, 2, 7, 6, 5, 4, 3, 2)))
    dv = 11 - total % 11
    dv = 0 if dv == 11 else 9 if dv == 10 else dv
    return int(d[10]) == dv


_CURP_STATES = set("AS BC BS CC CL CM CS CH DF DG GT GR HG JC MC MN MS NT NL OC PL QT QR SP SL SR TC TS TL VZ YN "
                   "ZS NE".split())


def valid_curp(s: str) -> bool:
    """CURP do México: confere a estrutura (data válida, sexo H/M e código de estado). O dígito final não é
    conferido — na dúvida, é melhor esconder um CURP verdadeiro do que deixar passar."""
    v = s.upper()
    if len(v) != 18 or v[10] not in "HMX" or v[11:13] not in _CURP_STATES:
        return False
    month, day = int(v[6:8]), int(v[8:10])
    return 1 <= month <= 12 and 1 <= day <= 31


def _year_range(v: str) -> bool:
    """'2019-2020' no fim do número: é intervalo de anos, não telefone."""
    m = re.search(r"(\d{4})-(\d{4})$", v)
    return bool(m) and all(1900 <= int(x) <= 2100 for x in m.groups()) and not v.lstrip("(+").startswith("9")


# --------------------------------------------------------------------------- #
# Padrões (todos com tamanho limitado)
# --------------------------------------------------------------------------- #
_UP = "A-ZÀ-ÖØ-Þ"
_LOW = "a-zß-öø-ÿ"
_NAME_WORD = rf"[{_UP}][{_UP}{_LOW}'’]{{1,24}}"
_CONNECTOR = r"(?:d[aeo]s?|e|del|van|von|di)"
_NAME = rf"{_NAME_WORD}(?:[ \t]+(?:{_CONNECTOR}[ \t]+)?{_NAME_WORD}){{0,6}}"

_PATTERNS: list[tuple[str, re.Pattern, Callable[[str], bool] | None]] = [
    ("processo", re.compile(r"(?<![\d.])\d{7}-\d{2}\.\d{4}\.\d\.\d{2}\.\d{4}(?!\d|\.\d)"), None),
    ("email", re.compile(r"(?<![\w.+-])[\w.+-]{1,64}@[A-Za-z0-9-]{1,63}(?:\.[A-Za-z0-9-]{1,63}){1,6}"), None),
    ("cnpj", re.compile(r"(?<![\w./-])[0-9A-Z]{2}\.?[0-9A-Z]{3}\.?[0-9A-Z]{3}/?[0-9A-Z]{4}-?\d{2}(?![\w/-])"),
     valid_cnpj),
    ("cartao", re.compile(r"(?<![\d.-])\d{4}(?:[ -]?\d{4}){2}[ -]?\d{1,7}(?![\d-])"), valid_luhn),
    ("titulo", re.compile(r"(?<![\d.])\d{4}[ .]?\d{4}[ .]?\d{4}(?![\d.])"), valid_titulo),
    ("ssn", re.compile(r"(?<![\d-])\d{3}-\d{2}-\d{4}(?![\d-])|\b(?i:ssn|social[ \t]+security[ \t]+(?:number|no\.?))"
                       r"[: \t#]{1,4}(?P<v>\d{9})(?!\d)"), valid_ssn),
    ("nino", re.compile(r"\b[A-CEGHJ-PR-TW-Z][A-CEGHJ-NPR-TW-Z][ \t]?\d{2}[ \t]?\d{2}[ \t]?\d{2}[ \t]?[A-D]\b"),
     valid_nino),
    ("dni", re.compile(r"\b(?:\d{8}|[XYZ]\d{7})-?[A-Z]\b"), valid_dni),
    ("cuit", re.compile(r"(?<![\d-])\d{2}-\d{8}-\d(?![\d-])"), valid_cuit),
    ("curp", re.compile(r"\b[A-Z][AEIOUX][A-Z]{2}\d{6}[HM][A-Z]{2}[B-DF-HJ-NP-TV-Z]{3}[A-Z\d]\d\b"), valid_curp),
    ("cpf", re.compile(r"(?<![\d./-])\d{3}[ \t]?\.?[ \t]?\d{3}[ \t]?\.?[ \t]?\d{3}[ \t]?-?[ \t]?\d{2}(?![\d/-])"), valid_cpf),
    ("pis", re.compile(r"(?<![\d./-])\d{3}\.?\d{5}\.?\d{2}-?\d(?![\d/-])"), valid_pis),
    ("telefone", re.compile(r"(?<![\w+(])(?:\+55[ \t]?\(?\d{2}\)?[ \t]?9?\d{4}[- \t]?\d{4}"
                            r"|\(\d{2}\)[ \t]?9?\d{4}[- \t]?\d{4}"
                            r"|\d{2}[ \t]9?\d{4}-\d{4}"
                            r"|9\d{4}-\d{4})(?![\d-])"
                            r"|\b(?i:cel(?:ular)?|fone|tel(?:efone)?|whats(?:app)?)[:.]?[ \t]{0,3}(?P<v>\d{10,11})(?!\d)"),
     lambda v: not _year_range(v)),
    ("cep", re.compile(r"(?<![\d.-])\d{2}\.?\d{3}-\d{3}(?![\d-])|\bCEP[: \t]{1,3}(?P<v>\d{8})(?!\d)"), None),
    ("oab", re.compile(r"\bOAB[ \t]?/?[ \t]?[A-Z]{2}[ \t]?(?:n[º°o.]{1,2}[ \t]?)?\d{1,3}\.?\d{3}(?:-?[A-Z])?(?!\d)"
                       r"|\b\d{1,3}\.?\d{3}[ \t]?(?:-[ \t]?)?OAB[ \t]?/[ \t]?[A-Z]{2}\b"), None),
    ("rg", re.compile(r"\b(?:RG|CNH|R\.G\.)(?:[ \t]?(?:n[º°o.]{1,2}|:|-)){0,2}[ \t]{0,3}"
                      r"(?P<v>\d{1,2}\.?\d{3}\.?\d{3}(?:-?[\dXx]{1,2})?)(?![\d])"), None),
    ("nascimento", re.compile(r"(?i:nas?cid[oa]s?[ \t]+(?:em|a|no[ \t]+dia|el)|data[ \t]+de[ \t]+nascimento|dt\.?[ \t]+nasc\.?"
                              r"|\bnasc\.|\bd\.[ \t]?n\.|born[ \t]+(?:on|in)?|date[ \t]+of[ \t]+birth|\bd\.?o\.?b\.?"
                              r"|fecha[ \t]+de[ \t]+nacimiento|f\.[ \t]?nac\.)[ \t]{0,3}[:\-–]?[ \t]{0,3}"
                              r"(?P<v>\d{1,2}[/.-]\d{1,2}[/.-](?:\d{4}|\d{2})(?!\d)"
                              r"|\d{1,2}º?[ \t]+de[ \t]+[A-Za-zçÇ]{3,9}[ \t]+de[ \t]+\d{4}"
                              r"|[A-Z][a-z]{2,8}\.?[ \t]+\d{1,2}(?:st|nd|rd|th)?,?[ \t]+\d{4}"
                              r"|\d{1,2}(?:st|nd|rd|th)?[ \t]+[A-Z][a-z]{2,8}\.?,?[ \t]+\d{4})"), None),
    # logradouro com número: “Rua das Flores, 123”, “Av. Brasil nº 45, apto 12” (palavras com tamanho limitado)
    ("endereco", re.compile(r"(?<![\w])(?P<v>(?i:rua|r\.|avenida|av\.|travessa|tv\.|trav\.|alameda|al\.|praça|pça\.?"
                            r"|rodovia|rod\.|estrada|estr\.|largo|viela|beco|quadra|qd\."
                            r"|calle|c/|avda\.|carrera|cra\.|paseo|plaza|camino|ronda)[ \t]{1,3}"
                            r"(?:[^\W\d_][\w'’.ªº-]{0,29}[ \t]{1,2}){0,7}[^\W\d_][\w'’.ªº-]{0,29}"
                            r"[ \t]{0,2},?[ \t]{0,3}(?:n[º°o.]{1,2}[ \t]{0,2})?\d{1,5}[A-Za-z]?(?![\d/.,]\d)"
                            r"(?:[ \t]{0,3}[,–-][ \t]{0,3}(?i:apto|ap\.|apartamento|casa|bloco|bl\.|sala|conj\.?|conjunto"
                            r"|lote|lt\.|piso|puerta|depto\.?)[ \t]{0,3}[\w-]{1,8}){0,2})"
                            # inglês: número antes do nome da rua — “42 Oak Street”, “221B Baker St., Apt 4”
                            r"|\b(?P<en>\d{1,5}[A-Z]?[ \t]+(?:[A-Z][\w'’.-]{0,29}[ \t]+){1,5}(?:Street|St\.|Avenue|Ave\.|Road"
                            r"|Rd\.|Boulevard|Blvd\.|Lane|Ln\.|Drive|Court|Ct\.|Way|Place|Pl\.|Terrace|Highway|Hwy\.)"
                            r"(?:[ \t]+(?:N|S|E|W|NE|NW|SE|SW)\b)?(?:,?[ \t]+(?:Apt|Suite|Unit)\.?[ \t]*#?[\w-]{1,6})?)"),
     None),
    ("placa", re.compile(r"\b[Pp]laca[: \t]{1,3}(?P<v>[A-Z]{3}-?\d[A-Z0-9]\d{2})\b"), None),
    ("ip", re.compile(r"(?<![\d.])(?:(?:25[0-5]|2[0-4]\d|1?\d?\d)\.){3}(?:25[0-5]|2[0-4]\d|1?\d?\d)(?![\d.])"), None),
]

_SIGNATURE = re.compile(r"(?i:assinad[oa]|firmad[oa])[ \t]+(?i:eletronicamente|digitalmente)[ \t]+(?i:por):?[ \t]*"
                        rf"(?P<name>{_NAME})")
_HINTS = (r"Sr|Sra|Srta|Dr|Dra|Prof|Profa|réu|ré|autora?|requerentes?|requerid[oa]|reclamante|reclamad[oa]|"
          r"paciente|advogad[oa]|testemunha|nome|cliente|contratante|contratad[oa]|interessad[oa]|"
          r"impetrante|exequente|executad[oa]|apelante|apelad[oa]|agravante|agravad[oa]|menor|"
          r"servidora?|funcionária?|empregad[oa]|aluna?|candidata?|"
          r"Mr|Mrs|Ms|Miss|patient|defendant|plaintiff|claimant|witness|applicant|employee|name|client|"
          r"Don|Doña|Dña|señora?|demandad[oa]|demandante|testigo|nombre|alumn[oa]|emplead[oa]")
_NAMED = re.compile(rf"(?<![\w])(?i:{_HINTS})(?:\.|:|,)?[ \t]{{1,3}}(?P<name>{_NAME})")
_STOP = {"de", "da", "do", "das", "dos", "e", "o", "a", "os", "as", "que", "em", "no", "na", "por", "para",
         "presidente", "juiz", "juíza", "relator", "relatora", "doutor", "doutora", "senhor", "senhora",
         "ministério", "estado", "município", "união", "fazenda", "justiça", "tribunal", "público", "pública"}

# imagens e caminhos não podem ser alterados (o link quebraria)
# só o ENDEREÇO das imagens é protegido; o texto alternativo (descrição) também é anonimizado
_PROTECT = re.compile(r"(?P<alt>!\[[^\]\n]{0,500}\])\([^)\n]{0,2000}\)|\bsrc[ \t]*=[ \t]*\"[^\"\n]{0,2000}\"|\bsrc[ \t]*=[ \t]*'[^'\n]{0,2000}'"
                      r"|data:[\w/+.-]{1,40};base64,[A-Za-z0-9+/=]+")
# marcador que nenhuma regra consegue encontrar (caracteres de uso privado do Unicode, sem dígitos)
_MARK_OPEN, _MARK_CLOSE, _MARK_DIGIT0 = "\ue000", "\ue001", 0xE100
_MARK_RE = re.compile("\ue000([\ue100-\ue109]+)\ue001")
# depois de uma pista, um rótulo seguido de dois-pontos ("Nome Completo: João") não é o nome
_NAME_AFTER_COLON = re.compile(rf"[ \t]{{0,3}}:[ \t]{{0,3}}(?P<name>{_NAME})")




class _Replacer:
    def __init__(self, opts: AnonOptions):
        self.opts = opts
        self.report = AnonReport()
        self.numbers: dict[tuple[str, str], int] = {}
        self.next: Counter = Counter()

    def token(self, kind: str, value: str, marker: str | None = None) -> str:
        self.report.counts[kind] += 1
        marker = marker or MARKERS.get(kind, "OCULTO")
        if kind == "nascimento" and self.opts.birth_year:      # generalização: fica só o ano
            year = re.findall(r"\d{4}|\d{2}$", value)
            return year[-1] if year else f"[{marker}]"
        mode = self.opts.mode
        if mode == "mascara":
            return mask(kind, value)
        shown = shown_marker(marker)
        if mode == "pseudonimo":
            key = (marker, _fold(re.sub(r"[\s.\-/()]", "", value)) if kind != "nomes" else _fold(value))
            if key not in self.numbers:
                self.next[marker] += 1
                self.numbers[key] = self.next[marker]
            tok = f"[{shown} {self.numbers[key]}]"
            seen = self.report.mapping.setdefault(tok, [])
            if value not in seen and len(seen) < 20:
                seen.append(value)
            return tok
        return f"[{shown}]"


# máscara parcial (auditoria PYA, 09/12/2026): o que já identifica sozinho fica todo escondido
_MASK_ALL = ("endereco", "nascimento", "cep", "placa", "ip")
_MASK_LAST4 = ("cartao", "processo")


def mask(kind: str, value: str) -> str:
    """Máscara parcial: mostra só parte do dado (nunca o bastante para reconhecer a pessoa sozinho)."""
    if kind == "email":
        user, _, dom = value.partition("@")
        host, dot, tld = dom.rpartition(".")
        dom = (host[:1] + "***" + dot + tld) if host else "***"
        return (user[:1] + "***@" + dom) if user else "***@" + dom
    if kind in ("nomes", "assinatura", "lista"):
        parts = [p for p in re.split(r"\s+", value) if p and p.lower() not in _STOP]
        return " ".join(p[0].upper() + "." for p in parts) or "***"
    if kind == "endereco":
        first = value.split(maxsplit=1)[0] if value.split() else ""
        return (first + " ***") if first.rstrip(".").isalpha() else "***"
    out, digits = [], [i for i, ch in enumerate(value) if ch.isalnum()]
    if kind in _MASK_ALL:
        keep: set[int] = set()
    elif kind in _MASK_LAST4:
        keep = set(digits[-4:]) if len(digits) > 8 else set()
    else:
        keep = set(digits[3:-2]) if len(digits) > 6 else set()
    for i, ch in enumerate(value):
        out.append(ch if (not ch.isalnum() or i in keep) else "*")
    return "".join(out)


_LABEL_LINE = re.compile(r"^\[[ \t]*(?P<label>[^\[\]\d=]{1,40}?)[ \t]*\]$")


def clean_label(label: str) -> str:
    """Rótulo criado pela pessoa: maiúsculas, sem colchetes nem números (“empresa” → “EMPRESA”)."""
    label = re.sub(r"[\[\]\d=]", "", label or "").strip().upper()
    return re.sub(r"\s+", " ", label)[:40]


def _word_list(text: str) -> list[tuple[str, str | None, str]]:
    """Linhas da lista → (termo, substituto fixo ou None, rótulo). Uma linha “[EMPRESA]” abre um rótulo novo:
    os termos de baixo viram [EMPRESA 1], [EMPRESA 2]… (antes de qualquer rótulo, [NOME 1]…)."""
    items: list[tuple[str, str | None, str]] = []
    label = "NOME"
    for line in (text or "").splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        m = _LABEL_LINE.match(line)
        if m:
            label = clean_label(m.group("label")) or "NOME"
            continue
        term, sep, sub = line.partition("=")
        term = term.strip()
        if len(term) >= 2:
            items.append((term, sub.strip() if sep else None, label))
    return sorted(items, key=lambda t: -len(t[0]))


MAX_LIST_BYTES = 2_000_000   # lista padrão: texto puro; mais que isso não é uma lista de nomes


def read_list_file(path: str | Path) -> str:
    """Lê uma lista em .txt (UTF-8, com ou sem BOM; ou o padrão do Bloco de Notas antigo, Windows-1252)."""
    p = Path(path)
    if p.stat().st_size > MAX_LIST_BYTES:
        raise ValueError(tr("arquivo grande demais para uma lista ({0} MB no máximo)").format(MAX_LIST_BYTES // 1_000_000))
    data = p.read_bytes()
    try:
        return data.decode("utf-8-sig")
    except UnicodeDecodeError:
        return data.decode("cp1252", errors="replace")


def combined_words(opts: "AnonOptions") -> tuple[str, str]:
    """Lista padrão (arquivo) + lista da janela. Devolve (texto, erro). Termos da janela sem rótulo
    continuam [NOME…]: um “[NOME]” separa as duas listas."""
    words = opts.words or ""
    path = (getattr(opts, "list_file", "") or "").strip()
    if not path:
        return words, ""
    try:
        base = read_list_file(path)
    except (OSError, ValueError) as exc:
        reason = str(exc) if isinstance(exc, ValueError) else tr("não foi encontrado ou não pôde ser aberto")
        return words, tr("A lista padrão “{0}” não foi usada: {1}. Só a lista da janela foi aplicada.").format(
            Path(path).name, reason)
    return (base.rstrip("\n") + "\n[NOME]\n" + words) if words.strip() else base, ""


def _sections(text: str) -> tuple[list[str], dict[str, list[str]]]:
    """Lista → (comentários do começo, {rótulo: linhas na ordem}); “NOME” é o grupo sem rótulo."""
    head: list[str] = []
    groups: dict[str, list[str]] = {"NOME": []}
    label, started = "NOME", False
    for raw in (text or "").splitlines():
        line = raw.strip()
        if not line:
            continue
        if line.startswith("#"):
            if not started:
                head.append(line)
            continue
        started = True
        m = _LABEL_LINE.match(line)
        if m:
            label = clean_label(m.group("label")) or "NOME"
            groups.setdefault(label, [])
            continue
        groups.setdefault(label, []).append(line)
    return head, groups


def _term_key(line: str) -> str:
    return _fold(line.partition("=")[0].strip())


def _render(head: list[str], groups: dict[str, list[str]]) -> str:
    out = list(head)
    if groups.get("NOME"):
        if head:
            out.append("")
        out += groups["NOME"]
    for label, lines in groups.items():
        if label == "NOME" or not lines:
            continue
        out += ["", f"[{label}]", *lines]
    return "\n".join(out).strip("\n") + ("\n" if out else "")


def merge_lists(base: str, extra: str) -> str:
    """Junta `extra` à lista `base`, cada termo no seu rótulo, sem repetir (maiúsculas e acentos não contam).
    Os comentários do começo da `base` ficam."""
    head, groups = _sections(base)
    seen = {label: {_term_key(x) for x in lines} for label, lines in groups.items()}
    for label, lines in _sections(extra)[1].items():
        dest = groups.setdefault(label, [])
        known = seen.setdefault(label, set())
        for line in lines:
            k = _term_key(line)
            if k and k not in known:
                dest.append(line)
                known.add(k)
    return _render(head, groups)


def new_terms(base: str, current: str) -> str:
    """Só o que está em `current` e não está em `base` (no mesmo rótulo): as entradas novas."""
    have = {label: {_term_key(x) for x in lines} for label, lines in _sections(base)[1].items()}
    groups: dict[str, list[str]] = {"NOME": []}
    for label, lines in _sections(current)[1].items():
        for line in lines:
            if _term_key(line) not in have.get(label, set()):
                groups.setdefault(label, []).append(line)
    return _render([], groups)


def count_terms(text: str) -> int:
    return len(_word_list(text))


def list_labels(text: str) -> list[str]:
    """Rótulos usados na lista, na ordem em que aparecem (para mostrar na janela)."""
    out: list[str] = []
    for _term, _sub, label in sorted(_word_list(text), key=lambda t: (text or "").find(t[0])):
        if label not in out:
            out.append(label)
    return out


def _term_re(term: str) -> re.Pattern:
    """Termo da lista: sem diferenciar maiúsculas e acentos, palavra inteira."""
    parts = []
    for ch in term:
        base = _fold(ch)
        if ch.isspace():
            parts.append(r"[ \t]+")
        elif base.isalpha() and len(base) == 1:
            variants = {c for c in (ch, ch.lower(), ch.upper(), base, base.upper())}
            variants |= {c for c in "àáâãäåèéêëìíîïòóôõöùúûüçñ" if _fold(c) == base}
            variants |= {c.upper() for c in list(variants)}
            parts.append("[" + "".join(sorted(re.escape(v) for v in variants)) + "]")
        else:
            parts.append(re.escape(ch))
    return re.compile(r"(?<![\w])" + "".join(parts) + r"(?![\w])")


def anonymize(md: str, opts: AnonOptions) -> tuple[str, AnonReport]:
    """Troca dados pessoais do texto conforme `opts`. Devolve (texto, relatório)."""
    rep = _Replacer(opts)
    kinds = set(opts.kinds)

    # protege imagens/caminhos
    kept: list[str] = []

    def keep(m: re.Match) -> str:
        alt = m.group("alt") or ""              # o texto da imagem continua visível (e é anonimizado)
        kept.append(m.group(0)[len(alt):])
        n = "".join(chr(_MARK_DIGIT0 + int(d)) for d in str(len(kept) - 1))
        return f"{alt}{_MARK_OPEN}{n}{_MARK_CLOSE}"

    text = _PROTECT.sub(keep, md)

    # 1) lista do usuário (primeiro: o usuário sabe o que quer esconder): lista padrão (arquivo) + a da janela
    words, rep.report.list_error = combined_words(opts)
    for i, (term, sub, label) in enumerate(_word_list(words)):
        def repl_word(m: re.Match, sub=sub, label=label) -> str:
            if sub:
                rep.report.counts["lista"] += 1
                return sub
            return rep.token("lista", m.group(0), label)
        text = _term_re(term).sub(repl_word, text)

    # 2) números e endereços
    for kind, pat, check in _PATTERNS:
        if kind not in kinds:
            continue

        def repl(m: re.Match, kind=kind, check=check) -> str:
            whole = m.group(0)
            g = "v" if "v" in m.re.groupindex and m.group("v") is not None else 0
            core = m.group(g)
            if check and not check(core):
                return whole
            a, b = m.start(g) - m.start(), m.end(g) - m.start()
            return whole[:a] + rep.token(kind, core) + whole[b:]
        text = pat.sub(repl, text)

    # 3) nomes: assinaturas e pistas ("réu Fulano"); cada nome encontrado é trocado no texto todo
    names: list[str] = []
    signed: set[str] = set()
    if "assinatura" in kinds:
        signed = {m.group("name") for m in _SIGNATURE.finditer(text)}
        names += list(signed)
    if "nomes" in kinds:
        for m in _NAMED.finditer(text):
            label = _NAME_AFTER_COLON.match(text, m.end())
            words = (label or m).group("name").split()
            # para na primeira sigla (“NI”, “CPF”, “SSN”) e tira o possessivo do inglês (“Smith's” → Smith)
            for k, w in enumerate(words):
                if w.isupper() and len(w) <= 4 and k > 0:
                    words = words[:k]
                    break
            words = [re.sub(r"['’]s$", "", w) for w in words]
            while words and words[-1].lower() in _STOP:
                words.pop()
            if words and words[0].lower() not in _STOP and (len(words) >= 2 or len(words[0]) >= 4):
                names.append(" ".join(words))
    single: dict[str, str] = {}
    if "nomes_ia" in kinds:                      # pacote “Nomes”: o modelo acha nomes sem pista
        names_ia, single, text = _model_names(text)
        names += names_ia
    if opts.mode == "pseudonimo":               # numera na ordem em que aparecem no texto
        for name in sorted(set(names), key=lambda n: _fold(text).find(_fold(n))):
            key = ("PESSOA", _fold(name))
            if key not in rep.numbers:
                rep.next["PESSOA"] += 1
                rep.numbers[key] = rep.next["PESSOA"]
    for name in sorted(set(names), key=len, reverse=True):
        kind = "assinatura" if name in signed else "nomes"
        text = _term_re(name).sub(lambda m, kind=kind: rep.token(kind, m.group(0), "PESSOA"), text)
    for mark, name in single.items():           # nome de uma palavra só: só onde o modelo achou a pessoa
        text = text.replace(mark, rep.token("nomes", name, "PESSOA"))

    rep.report.residual = residual_risks(text, kinds)
    if "nomes_ia" in kinds and not _names_pack_ready():       # sem o pacote “Nomes”, nome sem pista fica: conta os possíveis
        n = len(possible_names(text))
        if n:
            rep.report.residual["nomes_sem_pista"] = n
    text = _MARK_RE.sub(lambda m: kept[int("".join(str(ord(c) - _MARK_DIGIT0) for c in m.group(1)))], text)
    return text, rep.report


_SINGLE_OPEN, _SINGLE_CLOSE, _SINGLE_DIGIT0 = "\ue002", "\ue003", 0xE200


def _model_names(text: str) -> tuple[list[str], dict[str, str], str]:
    """Nomes achados pelo modelo do pacote “Nomes” (sem ele, nada muda). Nome com duas palavras ou mais vai para a
    troca no texto todo, como os nomes com pista. Nome de uma palavra só (“Rosa”, “Vitória”) é trocado só onde o
    modelo achou a pessoa: em outro ponto pode ser a cor, a cidade, a flor. Devolve (nomes, marcas, texto)."""
    from . import nomes

    finder = nomes.finder()
    if finder is None:
        return [], {}, text
    try:
        from .core import check_cancel
    except ImportError:                          # pragma: no cover
        check_cancel = None
    found: list[str] = []
    single: dict[str, str] = {}
    out, last = [], 0
    for a, b in finder.find(text, check_cancel):
        value = text[a:b].strip(" \t.,;:!?()[]{}\"'“”‘’-–—")
        a = text.find(value, a) if value else a
        b = a + len(value)
        if (len(value) < 2 or not value[0].isalpha() or not value[0].isupper() and not value[0].islower()
                or any(c in value for c in "[]\ue000\ue001") or value.lower() in _STOP):
            continue
        words = value.split()
        if len(words) >= 2:
            found.append(value)
        else:
            mark = f"{_SINGLE_OPEN}{''.join(chr(_SINGLE_DIGIT0 + int(d)) for d in str(len(single)))}{_SINGLE_CLOSE}"
            single[mark] = value
            out.append(text[last:a])
            out.append(mark)
            last = b
    out.append(text[last:])
    return found, single, "".join(out)


# idade de uma pessoa: “45 anos de idade”, “idade: 45”, “com 45 anos”
_AGE = re.compile(r"\b\d{1,3}[ \t]+anos[ \t]+de[ \t]+idade\b|(?i:\bidade)[ \t]{0,2}:?[ \t]{0,2}\d{1,3}\b"
                  r"|(?i:\bcom)[ \t]+\d{1,3}[ \t]+anos\b")
# os tipos que, sobrando sozinhos, ainda ajudam a achar a pessoa (o erro clássico: tirar o nome e deixar o resto)
_QUASI = ("cpf", "rg", "titulo", "pis", "email", "telefone", "endereco", "nascimento", "cep", "placa", "cartao")


_CPF_FORMATTED = re.compile(r"(?<![\d./-])\d{3}\.\d{3}\.\d{3}-\d{2}(?![\d/-])")
_CNPJ_FORMATTED = re.compile(r"(?<![\w./-])\d{2}\.\d{3}\.\d{3}/\d{4}-\d{2}(?![\w/-])")


def _names_pack_ready() -> bool:
    from . import nomes

    return nomes.available()


_CAPWORD = r"[A-ZÁÀÂÃÉÊÍÓÔÕÚÇ][a-záàâãéêíóôõúç]{1,}"
_NAME_RUN = re.compile(rf"\b{_CAPWORD}(?:[ \t]+(?:d[aeo]s?)[ \t]+{_CAPWORD}|[ \t]+{_CAPWORD})+")


def possible_names(text: str) -> set[str]:
    """Sequências de 2 ou mais palavras com inicial maiúscula (“João Pedro de Souza Lima”) que ficaram no texto: podem
    ser nomes de pessoas que o Markinho não trocou por falta de pista. Estimativa — títulos e nomes de lugares entram."""
    found: set[str] = set()
    for line in text.splitlines():
        if line.lstrip().startswith("#"):                       # título de seção não é nome de gente
            continue
        for m in _NAME_RUN.finditer(line):
            caps = [w for w in m.group(0).split() if w.lower() not in _STOP]
            if len(caps) >= 2:
                found.add(" ".join(m.group(0).split()))
    return found


def residual_risks(text: str, kinds: set[str]) -> Counter:
    """Depois de anonimizar: conta o que ficou no texto e ainda pode identificar alguém (tipos desmarcados e
    idades). Os marcadores já colocados ([CPF 1]…) não contam."""
    out: Counter = Counter()
    for kind, pat, check in _PATTERNS:
        if kind in kinds or kind not in _QUASI:
            continue
        for m in pat.finditer(text):
            g = "v" if "v" in m.re.groupindex and m.group("v") is not None else 0
            if check is None or check(m.group(g)):
                out[kind] += 1
    for kind, pat, check in (("cpf", _CPF_FORMATTED, valid_cpf), ("cnpj", _CNPJ_FORMATTED, valid_cnpj)):
        if kind in kinds:                      # escrito como CPF/CNPJ mas com dígito errado (erro de digitação): ficou
            n = sum(1 for m in pat.finditer(text) if not check(m.group(0)))
            if n:
                out[kind + "_invalido"] = n
    n = len(_AGE.findall(text))
    if n:
        out["idade"] = n
    return out


def write_mapping(md_path, report: AnonReport):
    """Grava “<nome>.correspondencia.csv” ao lado do Markdown: pseudônimo → dado original. É o que a LGPD chama
    de informação adicional da pseudonimização (art. 13, § 4º): guarde em local seguro, separado do documento.
    Devolve o caminho, ou None se não havia o que gravar."""
    import csv
    import io
    from pathlib import Path

    if not report.mapping:
        return None
    md_path = Path(md_path)
    target = md_path.with_name(md_path.stem + ".correspondencia.csv")
    buf = io.StringIO()
    w = csv.writer(buf, delimiter=";")
    w.writerow([tr("Marcador"), tr("Dado original")])

    def safe(v: str) -> str:                     # planilha nunca executa fórmula vinda do documento
        return "'" + v if v[:1] in ("=", "+", "-", "@", "\t", "\r") else v

    for tok in sorted(report.mapping, key=lambda t: (re.sub(r"\s*\d+\]$", "", t), int(re.findall(r"\d+", t)[-1]))):
        for v in report.mapping[tok]:
            w.writerow([tok, safe(v)])
    from .batch import atomic_write

    atomic_write(target, "\ufeff" + buf.getvalue())
    return target


# --------------------------------------------------------------------------- #
# Metadados e imagens
# --------------------------------------------------------------------------- #
def strip_image_metadata(data: bytes) -> bytes:
    """Tira EXIF/GPS/XMP/comentários de JPEG e PNG sem recompactar (sem perder qualidade)."""
    try:
        if data[:2] == b"\xff\xd8":
            return _strip_jpeg(data)
        if data[:8] == b"\x89PNG\r\n\x1a\n":
            return _strip_png(data)
        if data[:4] == b"RIFF" and data[8:12] == b"WEBP":
            return _strip_webp(data)
    except Exception:  # noqa: BLE001 - arquivo estranho: devolve como está
        pass
    return data


def _strip_jpeg(data: bytes) -> bytes:
    out = bytearray(data[:2])
    i = 2
    while i + 4 <= len(data):
        if data[i] != 0xFF:
            break
        marker = data[i + 1]
        if marker == 0xDA:                       # início da imagem: copia o resto
            out += data[i:]
            return bytes(out)
        size = int.from_bytes(data[i + 2:i + 4], "big")
        seg = data[i:i + 2 + size]
        # APP1 (EXIF/XMP), APP2..APP15 exceto ICC (APP2 "ICC_PROFILE"), COM (comentário)
        # APP14 "Adobe" é mantido: diz como ler as cores (sem ele, JPEG CMYK sai com cores trocadas)
        keep_seg = seg[4:15] == b"ICC_PROFILE" or (marker == 0xEE and seg[4:9] == b"Adobe")
        drop = marker == 0xFE or (0xE1 <= marker <= 0xEF and not keep_seg)
        if not drop:
            out += seg
        i += 2 + size
    return data


def _strip_png(data: bytes) -> bytes:
    out = bytearray(data[:8])
    i = 8
    while i + 12 <= len(data):
        n = int.from_bytes(data[i:i + 4], "big")
        kind = data[i + 4:i + 8]
        chunk = data[i:i + 12 + n]
        if kind not in (b"tEXt", b"iTXt", b"zTXt", b"eXIf", b"tIME"):
            out += chunk
        i += 12 + n
        if kind == b"IEND":
            return bytes(out)
    return data


def _strip_webp(data: bytes) -> bytes:
    out = bytearray()
    i = 12
    while i + 8 <= len(data):
        kind = data[i:i + 4]
        n = int.from_bytes(data[i + 4:i + 8], "little")
        chunk = data[i:i + 8 + n + (n & 1)]
        if kind not in (b"EXIF", b"XMP "):
            out += chunk
        i += 8 + n + (n & 1)
    body = b"WEBP" + bytes(out)
    if len(out) and data[12:16] == b"VP8X":     # avisa que não há mais EXIF/XMP
        flags = body[12] & ~0x0C
        body = body[:12] + bytes([flags]) + body[13:]
    return b"RIFF" + len(body).to_bytes(4, "little") + body


def clean_metadata(meta: dict) -> dict:
    """Só o que não identifica ninguém: número de páginas/slides/planilhas, a impressão digital do original e a data
    da conversão (a data do arquivo sai: pode dizer quando a pessoa o criou)."""
    return {k: v for k, v in (meta or {}).items() if k in ("pages", "slides", "sheets", "source_sha256",
                                                             "converted_at")}


_PRIVATE_KEYS = {"author", "autor", "authors", "creator", "subject", "keywords", "created", "modified",
                 "source", "lastmodifiedby", "last_modified_by", "company", "manager", "date"}


def strip_frontmatter_private(md: str) -> str:
    """Num .md que já tem frontmatter (---), tira os campos que identificam pessoas ou o arquivo."""
    if not md.startswith("---\n"):
        return md
    end = md.find("\n---", 4)
    if end < 0:
        return md
    out, skipping = [], False
    for line in md[4:end].split("\n"):
        if line[:1] in (" ", "\t", "-") and skipping:
            continue
        key = line.split(":", 1)[0].strip().lower()
        skipping = ":" in line and key in _PRIVATE_KEYS
        if not skipping:
            out.append(line)
    if not any(line.strip() for line in out):
        return md[end + 4:].lstrip("\n")
    return "---\n" + "\n".join(out) + md[end:]
