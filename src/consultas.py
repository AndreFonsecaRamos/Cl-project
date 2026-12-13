"""Corre as consultas de sparql/ e devolve resultados prontos a usar.

Os períodos são dias de Lisboa, ambos incluídos. A conversão para os
instantes UTC que as consultas esperam ([inicio, fim)) é feita aqui.

    python -m src.consultas 2025-11-17 2025-11-23
"""

import sys
from datetime import date, datetime, time, timedelta
from decimal import Decimal
from pathlib import Path
from zoneinfo import ZoneInfo

from rdflib import Graph, Literal, URIRef

RAIZ = Path(__file__).resolve().parents[1]
PASTA_SPARQL = RAIZ / "sparql"
FICHEIROS_GRAFO = [
    RAIZ / "ontologia.ttl",
    RAIZ / "data" / "atleta.ttl",
    RAIZ / "data" / "generated" / "tabelas.ttl",
    RAIZ / "data" / "generated" / "sessoes.ttl",
    # Um ficheiro por semana do plano (python -m src.convert_plano).
    *sorted((RAIZ / "data" / "generated").glob("plano_*.ttl")),
]

LISBOA = ZoneInfo("Europe/Lisbon")
REMO = "http://example.org/remo#"
ATLETA = URIRef(REMO + "atleta_A")
ESTADO_PLANO = (
    "Total indeterminado. Os volumes disponíveis referem-se a dias específicos "
    "e podem depender da escolha do ergómetro."
)


def carregar_grafo():
    grafo = Graph()
    for ficheiro in FICHEIROS_GRAFO:
        grafo.parse(ficheiro)
    return grafo


def correr(grafo, nome, **parametros):
    consulta = (PASTA_SPARQL / f"{nome}.rq").read_text(encoding="utf-8")
    return list(grafo.query(consulta, initBindings=parametros))


def periodo_sessoes(grafo, inicio, fim, atleta=ATLETA):
    a, b = _limites(inicio, fim)
    linhas = correr(grafo, "periodo_sessoes", atleta=atleta, inicio=a, fim=b)
    return [
        {
            "sessao": _id_sessao(l.sessao),
            "data": _hora_local(l.data),
            "fim": _hora_local(l.data_fim),
            "distancia_m": l.distancia_m.toPython(),
            "duracao": _tempo(l.duracao_s),
            "ritmo_s500": round(float(l.ritmo_s500), 2),
            "ritmo": _tempo(l.ritmo_s500),
            "potencia_w": round(float(l.potencia_w), 1),
            # Nas sessões com séries a FC média é decimal (ex.: 159.5), que o JSON não aceita.
            "fc_media_bpm": _numero(l.fc_media_bpm),
            "cadencia_spm": l.cadencia_spm.toPython() if l.cadencia_spm is not None else None,
        }
        for l in linhas
    ]


def periodo_intervalos(grafo, inicio, fim, atleta=ATLETA):
    a, b = _limites(inicio, fim)
    linhas = correr(grafo, "periodo_intervalos", atleta=atleta, inicio=a, fim=b)
    campos = {
        REMO + "distancia": "distancia_m",
        REMO + "duracaoAtivaS": "duracao_s",
        REMO + "cadenciaMedia": "cadencia_spm",
        REMO + "fcMedia": "fc_media_bpm",
        REMO + "fcMin": "fc_min_bpm",
        REMO + "fcMax": "fc_max_bpm",
        REMO + "variacaoFcEntreTercosBpm": "variacao_fc_bpm",
        REMO + "variacaoPotenciaEntreTercosW": "variacao_potencia_w",
    }
    intervalos = {}
    for linha in linhas:
        chave = (linha.sessao, linha.ordem)
        if chave not in intervalos:
            intervalos[chave] = {
                "sessao": _id_sessao(linha.sessao),
                "data": _hora_local(linha.data),
                "intervalo": linha.ordem.toPython(),
                **dict.fromkeys(campos.values()),
            }
        campo = campos.get(str(linha.propriedade))
        if campo is not None and linha.valor is not None:
            intervalos[chave][campo] = round(float(linha.valor), 2)
    # Ritmo e potência de cada série, com as fórmulas de periodo_sessoes.rq.
    for intervalo in intervalos.values():
        intervalo["ritmo"] = intervalo["potencia_w"] = None
        if intervalo["distancia_m"] and intervalo["duracao_s"]:
            segundos_por_metro = intervalo["duracao_s"] / intervalo["distancia_m"]
            intervalo["ritmo"] = _tempo(500 * segundos_por_metro)
            intervalo["potencia_w"] = round(2.8 / segundos_por_metro ** 3, 1)
    return list(intervalos.values())


def periodo_volume(grafo, inicio, fim, atleta=ATLETA):
    a, b = _limites(inicio, fim)
    l = correr(grafo, "periodo_volume", atleta=atleta, inicio=a, fim=b)[0]
    return {
        "inicio": _dia(inicio).isoformat(),
        "fim": _dia(fim).isoformat(),
        "sessoes": l.sessoes.toPython(),
        "distancia_m": l.total_distancia_m.toPython(),
        "duracao": _tempo(l.total_duracao_s),
    }


def periodo_plano(grafo, inicio, fim, atleta=ATLETA):
    inicio, fim = _dia(inicio), _dia(fim)
    if fim < inicio:
        raise ValueError(f"O fim ({fim}) é anterior ao início ({inicio}).")

    linhas = correr(
        grafo,
        "periodo_plano",
        atleta=atleta,
        inicio=Literal(inicio),
        fim=Literal(fim),
    )
    dias = [
        {
            "data": linha.data.toPython().isoformat(),
            "descricao": str(linha.descricao),
            "fonte": str(linha.fonte),
            "nota": str(linha.nota) if linha.nota is not None else None,
            "volume_ergo": {
                "prescritos_m": linha.prescritos_m.toPython(),
                "estimados_m": linha.estimados_m.toPython(),
                "segmentos_sem_distancia": linha.segmentos_sem_distancia.toPython(),
                "alternativa": linha.alternativa.toPython(),
            } if linha.prescritos_m is not None else None,
        }
        for linha in linhas
    ]
    return {
        "volume_planeado_total_m": None,
        "estado_volume_planeado": (
            ESTADO_PLANO if dias else "Sem entradas do plano para este período."
        ),
        "dias": dias,
    }

def atleta_resumo(grafo, atleta=ATLETA):
    l = correr(grafo, "atleta_resumo", atleta=atleta)[0]
    return {
        "sessoes": l.sessoes.toPython(),
        "primeira": _hora_local(l.primeira)[:10],
        "ultima": _hora_local(l.ultima)[:10],
    }


def semana_passada(hoje):
    """Segunda e domingo da semana completa anterior à de hoje."""
    segunda_desta_semana = hoje - timedelta(days=hoje.weekday())
    return segunda_desta_semana - timedelta(days=7), segunda_desta_semana - timedelta(days=1)


def _dia(valor):
    return date.fromisoformat(valor) if isinstance(valor, str) else valor


def _limites(inicio, fim):
    inicio, fim = _dia(inicio), _dia(fim)
    if fim < inicio:
        raise ValueError(f"O fim ({fim}) é anterior ao início ({inicio}).")
    a = datetime.combine(inicio, time.min, tzinfo=LISBOA)
    b = datetime.combine(fim + timedelta(days=1), time.min, tzinfo=LISBOA)
    return Literal(a), Literal(b)


def _numero(literal):
    if literal is None:
        return None
    valor = literal.toPython()
    return float(valor) if isinstance(valor, Decimal) else valor


def _id_sessao(uri):
    return str(uri).removeprefix(REMO + "sessao_")


def _hora_local(literal):
    return literal.toPython().astimezone(LISBOA).strftime("%Y-%m-%d %H:%M")


def _tempo(segundos):
    """124.82 -> '2:04.8'; 15147.4 -> '4:12:27.4'."""
    segundos = round(float(segundos), 1)
    minutos, resto = divmod(segundos, 60)
    horas, minutos = divmod(int(minutos), 60)
    if horas:
        return f"{horas}:{minutos:02d}:{resto:04.1f}"
    return f"{minutos}:{resto:04.1f}"


if __name__ == "__main__":
    inicio, fim = sys.argv[1], sys.argv[2]
    grafo = carregar_grafo()
    for sessao in periodo_sessoes(grafo, inicio, fim):
        print(sessao)
    print(periodo_volume(grafo, inicio, fim))
