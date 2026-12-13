"""Valores de uma sessão do Concept2 que não vêm prontos no registo.

O grafo (src/convert.py) e as baselines B1 e B2 (src/baselines/b1.py) usam estas
funções, para os quatro sistemas verem os mesmos valores.
"""

from datetime import datetime, timedelta, timezone
from decimal import Decimal


def fim(registo):
    """A hora do registo, em UTC. É a hora do fim da sessão, não a do início."""
    data = datetime.fromisoformat(registo["date_utc"])
    return data if data.tzinfo else data.replace(tzinfo=timezone.utc)


def inicio_estimado(registo):
    """O fim menos o tempo de trabalho e o de descanso registados, em UTC.

    O descanso da sessão já é a soma do das séries. As pausas que o monitor não conta
    ficam de fora, por isso é uma estimativa.
    """
    decimos = registo["time"] + (registo.get("rest_time") or 0)
    return fim(registo) - timedelta(seconds=round(decimos / 10))


def fc_resumo(registo):
    """A FC média do resumo do Concept2, tal como vem; 0 quer dizer sem leitura."""
    valor = (registo.get("heart_rate") or {}).get("average")
    return valor if valor is not None and valor > 0 else None


def fc_media(registo):
    """(FC média, cobertura em %) da sessão.

    Sessão contínua: o resumo do Concept2, sem cobertura. Sessão com séries: só os períodos
    de trabalho, isto é, a FC média de cada série pesada pela duração da série; a cobertura
    é a parte da duração da sessão que tem séries com FC.
    """
    intervalos = (registo.get("workout") or {}).get("intervals") or []
    if not intervalos:
        return fc_resumo(registo), None
    com_fc = []
    for intervalo in intervalos:
        fc = (intervalo.get("heart_rate") or {}).get("average")
        if fc is not None and fc > 0:
            com_fc.append((intervalo["time"], fc))
    if not com_fc:
        return None, None
    tempo_com_fc = sum(tempo for tempo, _ in com_fc)
    media = sum(tempo * fc for tempo, fc in com_fc) / tempo_com_fc
    cobertura = 100 * tempo_com_fc / registo["time"]
    return Decimal(f"{media:.1f}"), Decimal(f"{cobertura:.1f}")
