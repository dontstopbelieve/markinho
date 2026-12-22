# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 dontstopbelieve — Markinho
"""Gera textos sintéticos em português do Brasil com dados pessoais fictícios (nenhuma pessoa real) e a lista do gabarito."""
import json, random
R = random.Random(2026)
FIRST = "Ana Bruno Carla Daniel Eduardo Fernanda Gabriel Helena Igor Juliana Lucas Mariana Nicolas Olivia Paulo Rafaela Sérgio Tatiana Vitor Beatriz Henrique Camila Rodrigo Patrícia Marcelo Larissa Fábio Renata".split()
LAST = "Silva Souza Oliveira Santos Pereira Lima Costa Ferreira Rodrigues Almeida Nascimento Araújo Ribeiro Carvalho Gomes Martins Rocha Barbosa Moreira Cardoso Teixeira".split()
CITIES = ["São Paulo", "Belo Horizonte", "Porto Alegre", "Curitiba", "Recife", "Salvador"]
STREETS = ["Rua das Flores", "Avenida Brasil", "Rua XV de Novembro", "Travessa da Paz", "Avenida Paulista", "Rua Sete de Setembro"]
FIRMS = ["Construtora Horizonte Ltda", "Banco Atlântico S.A.", "Mercado Boa Compra", "Clínica Vida Plena"]

def name(): return f"{R.choice(FIRST)} {R.choice(LAST)}" if R.random() < .5 else f"{R.choice(FIRST)} {R.choice(LAST)} {R.choice(LAST)}"
def dv(nums, w):
    s = sum(n * x for n, x in zip(nums, w)); r = (s * 10) % 11
    return 0 if r == 10 else r
def cpf(fmt=True):
    n = [R.randint(0, 9) for _ in range(9)]
    n.append(dv(n, range(10, 1, -1))); n.append(dv(n, range(11, 1, -1)))
    s = "".join(map(str, n)); return f"{s[:3]}.{s[3:6]}.{s[6:9]}-{s[9:]}" if fmt else s
def bad_cpf():
    c = cpf(False); last = (int(c[-1]) + 3) % 10; c = c[:-1] + str(last); return f"{c[:3]}.{c[3:6]}.{c[6:9]}-{c[9:]}"
def cnpj():
    n = [R.randint(0, 9) for _ in range(8)] + [0, 0, 0, 1]
    w1 = [5,4,3,2,9,8,7,6,5,4,3,2]; w2 = [6] + w1
    def d(nums, w):
        r = sum(a * b for a, b in zip(nums, w)) % 11; return 0 if r < 2 else 11 - r
    n.append(d(n, w1)); n.append(d(n, w2)); s = "".join(map(str, n))
    return f"{s[:2]}.{s[2:5]}.{s[5:8]}/{s[8:12]}-{s[12:]}"
def email(nm): a, b = nm.lower().split()[:2]; return f"{a}.{b}@exemplo.com.br".replace("é","e").replace("ú","u").replace("ã","a").replace("á","a").replace("ç","c").replace("í","i").replace("é","e").replace("ô","o").replace("ó","o")
def phone(): return R.choice([f"(11) 9{R.randint(1000,9999)}-{R.randint(1000,9999)}", f"(21) 3{R.randint(100,999)}-{R.randint(1000,9999)}", f"+55 31 9{R.randint(1000,9999)}-{R.randint(1000,9999)}"])
def cep(): return f"{R.randint(10000,99999)}-{R.randint(100,999)}"
def proc(): return f"{R.randint(1000000,9999999)}-{R.randint(10,99)}.{R.randint(2018,2025)}.8.26.{R.randint(1000,9999)}"
def birth(): return f"{R.randint(1,28):02d}/{R.randint(1,12):02d}/{R.randint(1950,2002)}"
def rg(): return f"{R.randint(10,49)}.{R.randint(100,999)}.{R.randint(100,999)}-{R.randint(0,9)}"
def card():
    n = [4] + [R.randint(0, 9) for _ in range(14)]
    def luhn(d):
        s = 0
        for i, x in enumerate(reversed(d)):
            if i % 2 == 0:
                x *= 2; x = x - 9 if x > 9 else x
            s += x
        return (10 - s % 10) % 10
    n.append(luhn(n)); s = "".join(map(str, n)); return f"{s[:4]} {s[4:8]} {s[8:12]} {s[12:]}"
def oab(): return f"OAB/SP {R.randint(100000,399999)}"
def addr(): return f"{R.choice(STREETS)}, {R.randint(10,2999)}, apto {R.randint(1,300)}"

docs = []
def add(text, gold, decoys=()): docs.append({"text": text, "gold": gold, "decoys": list(decoys)})

for i in range(40):  # petição / peça judicial: nomes com pista
    a, b = name(), name(); c = cpf(); p = proc(); ad = name()
    add(f"Processo nº {p}. O réu {a}, inscrito no CPF sob o nº {c}, foi citado. A autora {b} é representada pelo advogado {ad}, {oab()}.",
        [("processo", p), ("nome_pista", a), ("cpf", c), ("nome_pista", b), ("nome_pista", ad)], [])
for i in range(40):  # RH / currículo
    a = name(); e = email(a); t = phone(); ad = addr(); cp = cep(); cd = R.choice(CITIES)
    add(f"Currículo de {a}. Contato: {e}, telefone {t}. Endereço: {ad}, CEP {cp}, {cd}. Trabalhou na {R.choice(FIRMS)} de 2015 a 2020.",
        [("nome_pista", a), ("email", e), ("telefone", t), ("endereco", ad), ("cep", cp)], [cd, FIRMS[0] if False else "Trabalhou na"])
for i in range(40):  # saúde: nomes sem pista, datas
    a = name(); b = birth(); c = cpf(False)
    add(f"Ontem {a} procurou o pronto atendimento com dor de cabeça. Paciente nascido em {b}, CPF {c}. Retornar em 7 dias.",
        [("nome_sem_pista", a), ("nascimento", b), ("cpf", c)], ["7 dias"])
for i in range(40):  # financeiro: empresa, cartão, CNPJ
    a = name(); cj = cnpj(); ct = card(); firm = R.choice(FIRMS)
    add(f"Fatura em nome de {a}, cartão {ct}. A empresa {firm} (CNPJ {cj}) recebeu R$ {R.randint(100,9999)},00 em {R.randint(1,28):02d}/{R.randint(1,12):02d}/2025.",
        [("nome_pista", a), ("cartao", ct), ("cnpj", cj)], [firm])
for i in range(30):  # documentos sem rótulo e RG
    a = name(); r_ = rg()
    add(f"{a}, portador do RG {r_}, assinou o contrato na filial de {R.choice(CITIES)}. Conforme o art. {R.randint(1,300)} do Código Civil, o prazo é de {R.randint(2,90)} dias.",
        [("nome_sem_pista", a), ("rg", r_)], [])
for i in range(30):  # decoys: números que não são documentos
    ok = ["art. 5º", "Lei 8.078/1990", "R$ 1.250,00", "protocolo 123456", "CPF 111.111.111-11"]
    bc = bad_cpf()
    add(f"O pedido {R.randint(100000,999999)} foi aprovado em {R.choice(CITIES)}. Anotado equivocadamente o CPF {bc} (dígito errado, não é documento válido). Valor de R$ {R.randint(10,900)},50; veja o art. 5º da Lei 8.078/1990.",
        [], [bc, "art. 5º", "Lei 8.078/1990"])
json.dump(docs, open("dataset.json", "w", encoding="utf-8"), ensure_ascii=False)
import collections
c = collections.Counter(t for d in docs for t, _ in d["gold"]); print(len(docs), "textos;", dict(c), "decoys:", sum(len(d["decoys"]) for d in docs))

# ---- conjunto DIFÍCIL (texto bagunçado: maiúsculas, apelido, tabela, OCR ruim, número sem pontuação) ----
hard = []
def addh(text, gold, decoys=()): hard.append({"text": text, "gold": gold, "decoys": list(decoys)})
def upper(s): return s.upper()
def spaced(c): return c.replace(".", " . ").replace("-", " - ")
for i in range(30):   # nome em MAIÚSCULAS com pista (como em cabeçalho de peça)
    a = name(); c = cpf()
    addh(f"RÉU: {upper(a)}\nCPF: {c}\nAUTOR: {upper(name())}", [("nome_pista", a), ("cpf", c)])
for i in range(30):   # nome em tabela
    a, b = name(), name(); c1, c2 = cpf(), cpf()
    addh(f"| Nome | CPF |\n|---|---|\n| {a} | {c1} |\n| {b} | {c2} |", [("nome_sem_pista", a), ("cpf", c1), ("nome_sem_pista", b), ("cpf", c2)])
for i in range(30):   # primeiro nome sozinho / apelido, com e sem pista
    a = R.choice(FIRST)
    addh(f"A paciente {a} relatou melhora. Conversei com {a} ontem à tarde, e {a} pediu retorno.", [("nome_pista", a)])
for i in range(30):   # CPF e telefone mal reconhecidos pelo OCR (espaços) ou sem pontuação
    c = cpf(False); t = f"119{R.randint(10000000,99999999)}"
    addh(f"CPF {c} e celular {t} informados no cadastro.", [("cpf", c), ("telefone", t)])
for i in range(30):   # CPF com espaços do OCR
    c = cpf()
    addh(f"CPF: {spaced(c)}", [("cpf", c.replace(".", " . ").replace("-", " - "))])
for i in range(30):   # nome quebrado em duas linhas (PDF em colunas)
    f, l = R.choice(FIRST), R.choice(LAST)
    addh(f"Compareceu o sr.\n{f}\n{l}, testemunha do caso.", [("nome_pista", f"{f} {l}")])
json.dump(hard, open("dificil.json", "w", encoding="utf-8"), ensure_ascii=False)
print(len(hard), "textos difíceis")
