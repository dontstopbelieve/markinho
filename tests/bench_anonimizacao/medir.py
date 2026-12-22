# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 dontstopbelieve — Markinho
"""Mede quanto dado pessoal sobra (vazou) e quanto texto comum foi escondido sem motivo (exagero), por sistema."""
import json, sys, re, unicodedata, collections
system = sys.argv[1]
which = sys.argv[2] if len(sys.argv) > 2 else "dataset"          # dataset | dificil
docs = json.load(open(which + ".json", encoding="utf-8"))

def norm(s): return unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode().lower()
def digits(s): return re.sub(r"\D", "", s)

if system == "markinho":
    sys.path.insert(0, str(__import__("pathlib").Path(__file__).resolve().parents[2]))
    from markinho.anonymize import anonymize, AnonOptions
    def run(t):
        out, _ = anonymize(t, AnonOptions()); return out
elif system.startswith("presidio"):
    from presidio_analyzer import AnalyzerEngine, PatternRecognizer, Pattern
    from presidio_analyzer.nlp_engine import NlpEngineProvider
    nlp = NlpEngineProvider(nlp_configuration={"nlp_engine_name": "spacy", "models": [{"lang_code": "pt", "model_name": "pt_core_news_lg"}]}).create_engine()
    an = AnalyzerEngine(nlp_engine=nlp, supported_languages=["pt"])
    if system == "presidio_br":      # com reconhecedores por padrão de texto (sem dígito verificador) que um usuário escreveria
        for ent, rx in (("BR_CPF", r"\b\d{3}\.?\d{3}\.?\d{3}-?\d{2}\b"), ("BR_CNPJ", r"\b\d{2}\.\d{3}\.\d{3}/\d{4}-\d{2}\b"),
                        ("BR_CEP", r"\b\d{5}-\d{3}\b"), ("BR_PROC", r"\b\d{7}-\d{2}\.\d{4}\.\d\.\d{2}\.\d{4}\b")):
            an.registry.add_recognizer(PatternRecognizer(supported_entity=ent, supported_language="pt", patterns=[Pattern(ent, rx, 0.6)]))
    def run(t):
        res = an.analyze(text=t, language="pt")
        res = sorted(res, key=lambda r: (-r.start, r.end))
        out = t; taken = []
        for r in sorted(an.analyze(text=t, language="pt"), key=lambda r: r.start):
            if any(r.start < e and r.end > s for s, e in taken): continue
            taken.append((r.start, r.end))
        for s, e in sorted(taken, reverse=True): out = out[:s] + "[X]" + out[e:]
        return out
else: raise SystemExit("sistema?")

STOP = {"da", "de", "do", "dos", "das", "e"}
NEUTRAL = ["São Paulo", "Belo Horizonte", "Porto Alegre", "Curitiba", "Recife", "Salvador", "Construtora Horizonte Ltda",
           "Banco Atlântico S.A.", "Mercado Boa Compra", "Clínica Vida Plena"]


def leaked(kind, val, out):
    for w in NEUTRAL:                      # cidades e empresas que ficam de propósito não contam como nome vazado
        out = out.replace(w, " ")
    out = re.sub(r"\[[^\]]*\]", " ", out)    # marcadores como [NASCIMENTO 1] também não
    o = norm(out)
    if kind.startswith("nome"):
        toks = [norm(w) for w in val.split() if norm(w) not in STOP and len(w) > 2]
        return any(re.search(rf"\b{re.escape(t)}\b", o) for t in toks)        # sobrou qualquer parte do nome
    if kind in ("cpf", "cnpj", "cep", "cartao", "telefone"):
        d = digits(val); return d in digits(out) or norm(val) in o
    return norm(val) in o

stat = collections.defaultdict(lambda: [0, 0]); over = [0, 0]
for d in docs:
    out = run(d["text"])
    for kind, val in d["gold"]:
        stat[kind][0] += 1
        if leaked(kind, val, out): stat[kind][1] += 1
    for dec in d["decoys"]:
        over[0] += 1
        if norm(dec) not in norm(out): over[1] += 1
tot = sum(v[0] for v in stat.values()); lk = sum(v[1] for v in stat.values())
print(f"== {system} ({which})")
for k, (n, l) in sorted(stat.items()): print(f"{k:16s} {n:4d}  achou {100*(n-l)/n:5.1f}%  vazou {l}")
print(f"{'TOTAL':16s} {tot:4d}  achou {100*(tot-lk)/tot:5.1f}%  vazou {lk}")
print(f"escondido sem motivo (decoys): {over[1]} de {over[0]}")
