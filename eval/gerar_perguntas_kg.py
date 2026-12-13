"""Gera perguntas a partir do grafo, com a resposta certa calculada por SPARQL.

    python -m eval.gerar_perguntas_kg            # escreve eval/perguntas_geradas.json e eval/certas/g_*.rq
    python -m eval.avaliar eval/perguntas_geradas.json --sistemas treinador b3

É o ponto (iv) da proposta: perguntas geradas a partir do KG, com a resposta certa obtida
por SPARQL. Completa as 22 perguntas do atleta (eval/perguntas_teste.json) com um conjunto
maior, de quatro tipos, 15 de cada:

- factos simples (nao_antecipada): drag factor, calorias, remadas, FC média ou voga de um dia;
- volume (P4): metros ou tempo a remar de um dia com vários registos, ou de uma semana;
- séries (P3): ritmo, metros, tempo, FC ou potência de cada série de um treino de séries;
- comparações (P2): ritmo, metros, potência ou FC média de dois treinos parecidos.

Regras para as perguntas não serem ambíguas nem repetirem as outras:
- fora das datas proibidas (as do desenvolvimento, dos relatos e dos sintéticos) e dos dias
  de que falam os outros ficheiros de perguntas (o «ontem» de cada «hoje» e as datas
  citadas); só as somas de uma semana podem incluir esses dias, por serem outra pergunta;
- o dia conta-se pela data de início em Lisboa (como src/consultas.periodo_sessoes), e
  ficam de fora os registos que começam num dia e acabam no seguinte;
- um registo sozinho no seu dia nomeia-se pelo dia; se houver outros, também pela hora a
  que acabou («no registo de ontem que acabou às 19:03»);
- séries só em dias com um único treino de séries, com metros e tempo em todas, e sem uma
  série a mais num registo à parte (como 3 × 750 m + 750 m); no máximo 3 perguntas por treino;
- nas comparações, os dois valores têm de diferir mais do que o arredondamento do monitor;
- FC só quando há pulso em todo o registo ou série (sem zeros), e no total do registo só
  em registos contínuos (nos de séries, a média do Concept2 e a do grafo não coincidem);
- registos com menos de 1000 m (testes, aquecimentos curtos) ficam de fora dos factos.

A correção automática só vê os números: numa comparação, confirma que a resposta dá os
dois valores certos, não o sentido da conclusão (fica na nota de cada pergunta).
No fim, cada consulta certa é corrida e comparada com o cálculo direto no grafo e, quando
há, com os dados em bruto do Concept2 (data/raw/concept2/sessoes.json).
"""

import json
import random
import re
from collections import defaultdict
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

from rdflib import Namespace
from rdflib.namespace import RDF

from src import consultas

PASTA = Path(__file__).resolve().parent
RAIZ = PASTA.parent
SAIDA = PASTA / "perguntas_geradas.json"
CERTAS = PASTA / "certas"
BRUTO = RAIZ / "data" / "raw" / "concept2" / "sessoes.json"
LISBOA = ZoneInfo("Europe/Lisbon")
REMO = Namespace("http://example.org/remo#")
SOSA = Namespace("http://www.w3.org/ns/sosa/")
SEMENTE = 2026
POR_TIPO = 15
MINIMO_M = 1000

# Dias (data de Lisboa) com registos usados no desenvolvimento, nos relatos e nos sintéticos:
# a lista de datas proibidas que o segundo autor deu para as perguntas de teste.
PROIBIDAS = {date.fromisoformat(d) for d in """
2024-12-09 2024-12-15 2024-12-27 2025-01-20 2025-01-22 2025-01-23 2025-01-24 2025-02-10
2025-03-04 2025-03-06 2025-03-07 2025-03-08 2025-03-10 2025-03-11 2025-03-12 2025-03-13
2025-03-17 2025-11-17 2025-11-18 2025-11-19 2025-11-20 2025-11-22 2025-11-23 2025-11-25
2025-12-06 2025-12-20 2025-12-21 2025-12-22 2025-12-23 2025-12-26 2025-12-27 2026-01-17
2026-01-27 2026-01-31 2026-02-02 2026-02-03 2026-02-10 2026-02-18 2026-04-17 2026-11-03
""".split()}

PREFIXOS = """PREFIX remo: <http://example.org/remo#>
PREFIX sosa: <http://www.w3.org/ns/sosa/>
PREFIX xsd: <http://www.w3.org/2001/XMLSchema#>
"""

# Tolerâncias do atleta (as mesmas das perguntas de teste).
TOLERANCIAS = {"fc": 1, "ritmo": 0.1, "duracao": 1, "potencia": 0.5, "distancia": 0, "contagem": 0}


# ---------------------------------------------------------------- datas

def dia_lisboa(instante):
    return instante.astimezone(LISBOA).date()


def limite_utc(dia):
    """Meia-noite de Lisboa do dia, em UTC, como literal xsd:dateTime."""
    inicio = datetime(dia.year, dia.month, dia.day, tzinfo=LISBOA).astimezone(timezone.utc)
    return f'"{inicio.strftime("%Y-%m-%dT%H:%M:%S")}+00:00"^^xsd:dateTime'


def filtro_dias(intervalos, variavel="?data"):
    """FILTER para uma lista de (primeiro_dia, ultimo_dia), dias inclusivos de Lisboa."""
    partes = [f"({variavel} >= {limite_utc(a)} && {variavel} < {limite_utc(b + timedelta(days=1))})"
              for a, b in intervalos]
    return "FILTER (" + " || ".join(partes) + ")"


def dd(dia):
    return dia.strftime("%d/%m/%Y")


def hora(instante):
    return instante.astimezone(LISBOA).strftime("%H:%M")


def dias_usados():
    """Dias de que falam as outras perguntas (e relatos): a véspera de cada «hoje» (o «ontem»)
    e todas as datas citadas."""
    usados = set()
    for ficheiro in PASTA.glob("*.json"):
        if ficheiro.name == SAIDA.name:
            continue
        texto = ficheiro.read_text(encoding="utf-8")
        for a, m, d in re.findall(r'"hoje":\s*"(\d{4})-(\d{2})-(\d{2})"', texto):
            usados.add(date(int(a), int(m), int(d)) - timedelta(days=1))
        texto = re.sub(r'"hoje":\s*"[\d-]+"', "", texto)
        for a, m, d in re.findall(r"(\d{4})-(\d{2})-(\d{2})", texto):
            usados.add(date(int(a), int(m), int(d)))
        for d, m, a in re.findall(r"\b(\d{2})/(\d{2})/(\d{4})\b", texto):
            usados.add(date(int(a), int(m), int(d)))
    return usados


# ---------------------------------------------------------------- dados do grafo

def valores(grafo, no):
    return {str(grafo.value(o, SOSA.observedProperty)).split("#")[1]: float(grafo.value(o, SOSA.hasSimpleResult))
            for o in grafo.subjects(SOSA.hasFeatureOfInterest, no)}


def ler_sessoes(grafo):
    sessoes = []
    for s in grafo.subjects(RDF.type, REMO.Sessao):
        inicio = grafo.value(s, REMO.dataInicio).toPython()
        fim = grafo.value(s, REMO.dataFim).toPython()
        series = []
        for i in grafo.objects(s, REMO.temIntervalo):
            series.append({"ordem": int(grafo.value(i, REMO.ordemNoTreino)), **valores(grafo, i)})
        series.sort(key=lambda x: x["ordem"])
        sessoes.append({
            "id": str(s).split("_")[-1], "inicio": inicio, "fim": fim, "dia": dia_lisboa(inicio),
            "atravessa": dia_lisboa(inicio) != dia_lisboa(fim),
            "intervalos": (s, RDF.type, REMO.SessaoIntervalos) in grafo,
            "series": series, **valores(grafo, s),
        })
    return sorted(sessoes, key=lambda x: x["inicio"])


def ritmo(duracao, distancia):
    return 500 * duracao / distancia


def potencia(duracao, distancia):
    return 2.8 / (duracao / distancia) ** 3


def fc_valida(x):
    return x.get("fcMedia", 0) > 0 and ("fcMin" not in x or x["fcMin"] > 0)


# ---------------------------------------------------------------- consultas certas

def cond_sessao(s):
    """Condição que escolhe um registo: o dia (se for o único desse dia) ou o minuto do fim."""
    if s["unico"]:
        return filtro_dias([(s["dia"], s["dia"])])[8:-1]
    fim = s["fim"].astimezone(timezone.utc).replace(second=0)
    a, b = (x.strftime('"%Y-%m-%dT%H:%M:%S+00:00"^^xsd:dateTime') for x in (fim, fim + timedelta(minutes=1)))
    return f"(?fim >= {a} && ?fim < {b})"


def filtro_sessoes(*sessoes):
    return "FILTER (" + " || ".join(cond_sessao(s) for s in sessoes) + ")"


def referencia(s, ontem):
    """Como a pergunta nomeia o registo."""
    if ontem:
        return "no treino de ontem" if s["unico"] else f"no registo de ontem que acabou às {hora(s['fim'])}"
    return f"no treino de {dd(s['dia'])}" if s["unico"] else f"no registo de {dd(s['dia'])} que acabou às {hora(s['fim'])}"


def bloco_sessao(filtro, classe="remo:Sessao", serie=False):
    linhas = [f"        ?sessao a {classe};", "            remo:dataInicio ?data;", "            remo:dataFim ?fim"]
    if serie:
        linhas[-1] += ";\n            remo:temIntervalo ?serie.\n        ?serie remo:ordemNoTreino ?ordem."
    else:
        linhas[-1] += "."
    return "    {\n" + "\n".join(linhas) + f"\n        {filtro}\n    }}"


def bloco_obs(no, propriedade, variavel):
    return (f"    {{\n        ?obs_{variavel} sosa:hasFeatureOfInterest ?{no};\n"
            f"            sosa:observedProperty ?grandeza_{variavel};\n"
            f"            sosa:hasSimpleResult ?{variavel}.\n"
            f"        FILTER (?grandeza_{variavel} = remo:{propriedade})\n    }}")


def consulta(comentario, selecao, blocos, fim=""):
    corpo = "\n".join(blocos)
    return (f"# Resposta certa (pergunta gerada): {comentario}\n# Gerada por eval/gerar_perguntas_kg.py.\n\n"
            f"{PREFIXOS}\nSELECT {selecao}\nWHERE {{\n{corpo}\n}}\n{fim}")


# Grandezas derivadas: (propriedades do grafo, BIND).
DERIVADAS = {
    "ritmo_s": "BIND(500 * ?duracao / ?distancia AS ?ritmo_s)",
    "potencia_w": "BIND(2.8 / ((?duracao / ?distancia) * (?duracao / ?distancia) * (?duracao / ?distancia)) AS ?potencia_w)",
}


def blocos_medida(no, coluna, propriedade):
    if coluna in DERIVADAS:
        return [bloco_obs(no, "distancia", "distancia"), bloco_obs(no, "duracaoAtivaS", "duracao"),
                "    " + DERIVADAS[coluna]]
    return [bloco_obs(no, propriedade, coluna)]


# ---------------------------------------------------------------- geradores

FACTOS = [
    # (propriedade, coluna, grandeza, perguntas; {r} é o registo)
    ("dragFactor", "drag_factor", "contagem", ["Com que drag factor remei {r}?", "Que drag factor tinha o ergo {r}?"]),
    ("caloriasTotais", "calorias", "contagem", ["Quantas calorias gastei {r}?", "Quantas calorias marcou o monitor {r}?"]),
    ("numeroRemadas", "remadas", "contagem", ["Quantas remadas dei {r}?", "Quantas remadas fiz {r}?"]),
    ("fcMedia", "fc_media", "fc", ["Qual foi a minha FC média {r}?", "Que pulso médio fiz {r}?"]),
    ("cadenciaMedia", "voga", "contagem", ["A que voga média remei {r}?", "Qual foi a voga média {r}?"]),
]


def fc_total_valida(s):
    return not s["intervalos"] and fc_valida(s) and s.get("fcResumoConcept2") in (None, s["fcMedia"])


def gerar_factos(sorte, candidatos):
    perguntas = []
    candidatos = [s for s in candidatos if s["distancia"] >= MINIMO_M]
    sorte.shuffle(candidatos)
    candidatos.sort(key=lambda s: not s["unico"])  # primeiro os registos sozinhos no seu dia
    usados = set()
    for k in range(POR_TIPO):
        prop, coluna, grandeza, textos = FACTOS[k % len(FACTOS)]
        for s in candidatos:
            if s["dia"] in usados or prop not in s or (prop == "fcMedia" and not fc_total_valida(s)):
                continue
            break
        else:
            continue
        usados.add(s["dia"])
        ontem = k % 3 != 2  # uma em cada três com data, para não serem todas «ontem»
        hoje = s["dia"] + timedelta(days=1 if ontem else sorte.randint(2, 20))
        texto = textos[k // len(FACTOS) % len(textos)].format(r=referencia(s, ontem))
        perguntas.append({
            "texto": texto, "hoje": hoje, "grupo": "nao_antecipada", "tipo": "numero",
            "grandezas": {coluna: grandeza},
            "rq": consulta(f"{prop} do registo de {dd(s['dia'])} ({hora(s['fim'])}).", f"?sessao ?{coluna}",
                           [bloco_sessao(filtro_sessoes(s)), *blocos_medida("sessao", coluna, prop)]),
            "esperado": {coluna: [s[prop]]},
            "nota": (f"Registo de {dd(s['dia'])}, acabou às {hora(s['fim'])} (Concept2 {s['id']})"
                     + (", o único desse dia." if s["unico"] else ".")),
            "sessoes": [s["id"]],
        })
    return perguntas


def gerar_volume(sorte, por_dia, proibido):
    """Dias com vários registos (fora dos dias proibidos e dos usados) e semanas inteiras
    (fora das datas proibidas; uma semana pode ter dias das perguntas de teste, porque a
    soma da semana é outra pergunta)."""
    perguntas = []
    # Dias com vários registos.
    dias = [d for d, ss in por_dia.items() if len(ss) >= 2 and not proibido(d)]
    sorte.shuffle(dias)
    # Semanas (segunda a domingo) com pelo menos 3 registos e nenhum dia proibido ou já usado.
    semanas = defaultdict(list)
    for d, ss in por_dia.items():
        semanas[d - timedelta(days=d.weekday())].extend(ss)
    semanas = [(seg, ss) for seg, ss in semanas.items()
               if len(ss) >= 3 and len({s["dia"] for s in ss}) >= 2
               and not any(seg + timedelta(days=i) in PROIBIDAS for i in range(7))]
    sorte.shuffle(semanas)

    def pergunta_dia(d, k):
        ss = por_dia[d]
        lista = ", ".join(hora(s["fim"]) for s in ss)
        if k % 2 == 0:
            texto = sorte.choice(["Quantos metros remei ontem, juntando todos os registos?",
                                  "Somando tudo o que fiz ontem no ergo, quantos metros foram?"])
            coluna, prop, grandeza = "metros", "distancia", "distancia"
        else:
            texto = "Quanto tempo estive a remar ontem, sem contar os descansos, juntando todos os registos?"
            coluna, prop, grandeza = "duracao_s", "duracaoAtivaS", "duracao"
        return {
            "texto": texto, "hoje": d + timedelta(days=1), "grupo": "P4", "tipo": "numero",
            "grandezas": {coluna: grandeza},
            "rq": consulta(f"soma de {prop} dos {len(ss)} registos de {dd(d)}.", f"(SUM(?{prop}) AS ?{coluna})",
                           [bloco_sessao(filtro_dias([(d, d)])), bloco_obs("sessao", prop, prop)]),
            "esperado": {coluna: [sum(s[prop] for s in ss)]},
            "nota": f"Somar os {len(ss)} registos de {dd(d)} ({lista}); sem os metros e o tempo dos descansos.",
            "sessoes": [s["id"] for s in ss],
        }

    def pergunta_semana(seg, ss, k):
        dom = seg + timedelta(days=6)
        hoje = dom + timedelta(days=sorte.randint(1, 10))
        if k % 3 == 2:
            texto = f"Quantos registos de ergómetro tenho entre {dd(seg)} e {dd(dom)}?"
            coluna, sel, blocos, grandeza = ("registos", "(COUNT(DISTINCT ?sessao) AS ?registos)",
                                             [bloco_sessao(filtro_dias([(seg, dom)]))], "contagem")
            esperado = len(ss)
        else:
            texto = f"Quantos metros remei na semana de {dd(seg)} a {dd(dom)}?"
            coluna, sel, grandeza = "metros", "(SUM(?distancia) AS ?metros)", "distancia"
            blocos = [bloco_sessao(filtro_dias([(seg, dom)])), bloco_obs("sessao", "distancia", "distancia")]
            esperado = sum(s["distancia"] for s in ss)
        return {
            "texto": texto, "hoje": hoje, "grupo": "P4", "tipo": "numero", "grandezas": {coluna: grandeza},
            "rq": consulta(f"{coluna} da semana de {dd(seg)} a {dd(dom)}.", sel, blocos),
            "esperado": {coluna: [esperado]},
            "nota": f"{len(ss)} registos entre {dd(seg)} e {dd(dom)}, dias de Lisboa inclusivos"
                    + ("." if coluna == "registos" else "; metros sem os descansos."),
            "sessoes": [s["id"] for s in ss],
        }

    for k, d in enumerate(dias[:7]):
        perguntas.append(pergunta_dia(d, k))
    for k, (seg, ss) in enumerate(semanas[:POR_TIPO - 7]):
        perguntas.append(pergunta_semana(seg, ss, k))
    for k, d in enumerate(dias[7:7 + POR_TIPO - len(perguntas)], 7):  # se faltarem semanas
        perguntas.append(pergunta_dia(d, k))
    return perguntas


SERIES = [
    # (coluna, propriedade, grandeza, pergunta, condição)
    ("ritmo_s", None, "ritmo", "Qual foi o ritmo de cada série no treino de séries de ontem?", None),
    ("metros", "distancia", "distancia", "Quantos metros fiz em cada série ontem?", "tempo"),
    ("duracao_s", "duracaoAtivaS", "duracao", "Quanto tempo demorei em cada série ontem?", "distancia"),
    ("fc_media", "fcMedia", "fc", "Qual foi a FC média de cada série no treino de ontem?", "fc"),
    ("potencia_w", None, "potencia", "Que potência média fiz em cada série ontem?", None),
]


def gerar_series(sorte, por_dia, proibido):
    perguntas = []
    candidatos = []
    for d, ss in por_dia.items():
        if proibido(d):
            continue
        com_series = [s for s in ss if s["intervalos"]]
        if len(com_series) != 1 or not com_series[0]["series"] or not all(
                x.get("distancia", 0) > 0 and x.get("duracaoAtivaS", 0) > 0 for x in com_series[0]["series"]):
            continue
        s = com_series[0]
        # Fora os dias com uma série a mais num registo à parte (p. ex. 3 × 750 m + 750 m):
        # a pergunta «cada série» ficaria ambígua.
        if any(abs(o["distancia"] - x["distancia"]) <= 5 or abs(o["duracaoAtivaS"] - x["duracaoAtivaS"]) <= 1
               for o in ss if o is not s for x in s["series"]):
            continue
        candidatos.append(s)
    sorte.shuffle(candidatos)
    vezes = defaultdict(int)
    for k in range(POR_TIPO * 3):
        if len(perguntas) >= POR_TIPO:
            break
        coluna, prop, grandeza, texto, condicao = SERIES[k % len(SERIES)]
        for s in candidatos:
            se = s["series"]
            tempo_fixo = len({round(x["duracaoAtivaS"]) for x in se}) == 1
            dist_fixa = len({round(x["distancia"]) for x in se}) == 1
            if vezes[s["id"]] >= 3 or any(p["sessoes"] == [s["id"]] and coluna in p["grandezas"] for p in perguntas):
                continue
            if condicao == "tempo" and not tempo_fixo or condicao == "distancia" and not dist_fixa:
                continue
            if condicao == "fc" and not all(fc_valida(x) for x in se):
                continue
            break
        else:
            continue
        vezes[s["id"]] += 1
        if coluna == "ritmo_s":
            esperado = [ritmo(x["duracaoAtivaS"], x["distancia"]) for x in se]
        elif coluna == "potencia_w":
            esperado = [potencia(x["duracaoAtivaS"], x["distancia"]) for x in se]
        else:
            esperado = [x[prop] for x in se]
        perguntas.append({
            "texto": texto, "hoje": s["dia"] + timedelta(days=1), "grupo": "P3", "tipo": "lista",
            "grandezas": {coluna: grandeza},
            "rq": consulta(f"{coluna} de cada série do treino de séries de {dd(s['dia'])} ({hora(s['fim'])}).",
                           f"?ordem ?{coluna}",
                           [bloco_sessao(filtro_dias([(s["dia"], s["dia"])]), "remo:SessaoIntervalos", serie=True),
                            *blocos_medida("serie", coluna, prop)], "ORDER BY ?ordem\n"),
            "esperado": {coluna: esperado},
            "nota": (f"Treino de séries de {dd(s['dia'])}, acabou às {hora(s['fim'])} (Concept2 {s['id']}), "
                     f"{len(se)} séries; o único treino de séries desse dia."),
            "sessoes": [s["id"]],
        })
    return perguntas


# Diferença mínima para a comparação ter uma resposta clara (acima do arredondamento do monitor).
DIFERENCA_MINIMA = {"ritmo_s": 0.5, "metros": 50, "potencia_w": 2, "fc_media": 2}

COMPARACOES = [
    # (coluna, propriedade, grandeza, pergunta, «maior» quer dizer)
    ("ritmo_s", None, "ritmo", "Em qual remei a um ritmo médio mais rápido: {a} ou {b}?", "menor"),
    ("metros", "distancia", "distancia", "Fiz mais metros {a} ou {b}?", "maior"),
    ("potencia_w", None, "potencia", "Onde tive mais potência média: {a} ou {b}?", "maior"),
    ("fc_media", "fcMedia", "fc", "Em qual tive a FC média mais alta: {a} ou {b}?", "maior"),
]


def parecidos(a, b):
    """Dois registos comparáveis: ambos contínuos com distância a ±25 %, ou ambos de séries
    com o mesmo número de séries."""
    if a["intervalos"] != b["intervalos"]:
        return False
    if a["intervalos"]:
        return len(a["series"]) == len(b["series"])
    return abs(a["distancia"] - b["distancia"]) <= 0.25 * max(a["distancia"], b["distancia"])


def valor_comparado(coluna, prop, s):
    if coluna == "ritmo_s":
        return ritmo(s["duracaoAtivaS"], s["distancia"])
    if coluna == "potencia_w":
        return potencia(s["duracaoAtivaS"], s["distancia"])
    return s[prop]


def gerar_comparacoes(sorte, candidatos):
    perguntas = []
    candidatos = [s for s in candidatos if s["distancia"] >= 2000]
    pares = [(a, b) for i, a in enumerate(candidatos) for b in candidatos[i + 1:] if parecidos(a, b)]
    sorte.shuffle(pares)
    vezes = defaultdict(int)
    for k in range(POR_TIPO):
        coluna, prop, grandeza, texto, sentido = COMPARACOES[k % len(COMPARACOES)]
        for a, b in pares:
            if vezes[a["id"]] >= 2 or vezes[b["id"]] >= 2:
                continue
            if a["dia"] == b["dia"]:
                continue
            if coluna == "fc_media" and not (fc_total_valida(a) and fc_total_valida(b)):
                continue
            va, vb = valor_comparado(coluna, prop, a), valor_comparado(coluna, prop, b)
            if abs(va - vb) < DIFERENCA_MINIMA[coluna]:
                continue
            break
        else:
            continue
        vezes[a["id"]] += 1
        vezes[b["id"]] += 1
        pares.remove((a, b))
        vencedor = a if (va > vb) == (sentido == "maior") else b
        primeiro, segundo = (a, b) if sorte.random() < 0.5 else (b, a)
        perguntas.append({
            "texto": texto.format(a=referencia(primeiro, False), b=referencia(segundo, False)),
            "hoje": b["dia"] + timedelta(days=sorte.randint(1, 15)), "grupo": "P2", "tipo": "lista",
            "grandezas": {coluna: grandeza},
            "rq": consulta(f"{coluna} dos registos de {dd(a['dia'])} e {dd(b['dia'])}.", f"?data ?{coluna}",
                           [bloco_sessao(filtro_sessoes(a, b)),
                            *blocos_medida("sessao", coluna, prop)], "ORDER BY ?data\n"),
            "esperado": {coluna: [va, vb]},
            "nota": (f"Registos de {dd(a['dia'])} às {hora(a['fim'])} e de {dd(b['dia'])} às {hora(b['fim'])}. "
                     f"Resposta: o de {dd(vencedor['dia'])}. A correção automática só confirma "
                     f"os dois valores; o sentido revê-se à mão."),
            "sessoes": [a["id"], b["id"]],
        })
    return perguntas


# ---------------------------------------------------------------- verificação

def verificar(grafo, pergunta):
    """A consulta certa dá o mesmo que o cálculo direto no grafo."""
    linhas = [l.asdict() for l in grafo.query(pergunta["rq"])]
    for coluna, esperado in pergunta["esperado"].items():
        obtido = [float(l[coluna]) for l in linhas if coluna in l]
        if sorted(round(x, 6) for x in obtido) != sorted(round(x, 6) for x in esperado):
            raise AssertionError(f"{pergunta['id']}: {coluna} deu {obtido}, esperava {esperado}")


def verificar_bruto(sessoes):
    """Os valores do grafo usados batem com os dados em bruto do Concept2."""
    if not BRUTO.exists():
        print("Sem dados em bruto: verificação com o Concept2 saltada.")
        return 0
    bruto = {str(x["id"]): x for x in json.loads(BRUTO.read_text(encoding="utf-8"))}
    n = 0
    for s in sessoes:
        b = bruto.get(s["id"])
        if b is None:
            continue
        pares = [("distancia", b["distance"]), ("caloriasTotais", b.get("calories_total")),
                 ("dragFactor", b.get("drag_factor")), ("numeroRemadas", b.get("stroke_count"))]
        if not s["intervalos"]:
            pares.append(("duracaoAtivaS", b["time"] / 10))
        intervalos = (b.get("workout") or {}).get("intervals") or []
        for x, i in zip(s["series"], intervalos):
            pares += [(("serie", "distancia", x["ordem"]), i["distance"], x["distancia"]),
                      (("serie", "duracaoAtivaS", x["ordem"]), i["time"] / 10, x["duracaoAtivaS"])]
        for par in pares:
            if len(par) == 3:
                chave, v_bruto, v_grafo = par
            else:
                chave, v_bruto = par
                v_grafo = s.get(chave)
            if v_bruto is None or v_grafo is None:
                continue
            if abs(float(v_bruto) - float(v_grafo)) > 0.05:
                raise AssertionError(f"Concept2 {s['id']}: {chave} no grafo {v_grafo}, em bruto {v_bruto}")
            n += 1
    return n


# ---------------------------------------------------------------- principal

def main():
    grafo = consultas.carregar_grafo()
    sessoes = ler_sessoes(grafo)
    usados = dias_usados()

    def proibido(dia):
        return dia in PROIBIDAS or dia in usados

    por_dia = defaultdict(list)
    for s in sessoes:
        por_dia[s["dia"]].append(s)
    for s in sessoes:
        s["unico"] = len(por_dia[s["dia"]]) == 1
    # Registos que se podem nomear sozinhos: fora dos dias proibidos e usados, e sem atravessar a meia-noite.
    livres = [s for s in sessoes if not proibido(s["dia"]) and not s["atravessa"]]

    sorte = random.Random(SEMENTE)
    blocos = [("f", gerar_factos(sorte, livres)),
              ("v", gerar_volume(sorte, por_dia, proibido)),
              ("s", gerar_series(sorte, por_dia, proibido)),
              ("c", gerar_comparacoes(sorte, livres))]

    perguntas = []
    for letra, lista in blocos:
        for n, p in enumerate(lista, 1):
            p["id"] = f"g_{letra}{n:02d}"
            verificar(grafo, p)
            perguntas.append(p)

    for ficheiro in CERTAS.glob("g_*.rq"):
        ficheiro.unlink()
    for p in perguntas:
        (CERTAS / f"{p['id']}.rq").write_text(p["rq"], encoding="utf-8")
    usadas = {i for p in perguntas for i in p["sessoes"]}
    conferidos = verificar_bruto([s for s in sessoes if s["id"] in usadas])

    saida = {
        "nota": ("Perguntas geradas a partir do grafo por eval/gerar_perguntas_kg.py (semente "
                 f"{SEMENTE}), com a resposta certa por SPARQL (eval/certas/g_*.rq). Fora das datas "
                 "proibidas e dos dias das outras perguntas. Tolerâncias do atleta."),
        "tolerancias": TOLERANCIAS,
        "perguntas": [{
            "id": p["id"], "pergunta": p["texto"], "hoje": p["hoje"].isoformat(), "grupo": p["grupo"],
            "tipo": p["tipo"], "certa": p["id"], "grandezas": p["grandezas"], "nota": p["nota"],
            "valores_certos": {c: [round(v, 2) for v in vs] for c, vs in p["esperado"].items()},
        } for p in perguntas],
    }
    SAIDA.write_text(json.dumps(saida, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    contagem = {letra: len(lista) for letra, lista in blocos}
    print(f"{len(perguntas)} perguntas {contagem} em {SAIDA.relative_to(RAIZ)}; "
          f"consultas certas verificadas; {conferidos} valores conferidos com o Concept2.")


if __name__ == "__main__":
    main()
