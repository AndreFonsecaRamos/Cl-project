import csv
from statistics import mean


def variacao_entre_tercos(amostras, duracao):
    inicio = [valor for tempo, valor in amostras if tempo * 3 <= duracao]
    fim = [valor for tempo, valor in amostras if tempo * 3 > 2 * duracao]
    if inicio and fim:
        return mean(fim) - mean(inicio)
    return None


def potencia_por_ritmo(ritmo):
    return 2.8 / ((ritmo / 10) / 500) ** 3


def potencia_por_fc(ficheiro, inicio_s, fim_s, cobertura_minima=0.8, lacuna_maxima_s=10):
    """Calcula W/bpm num bloco contínuo com tempo em segundos."""
    if not 0 <= inicio_s < fim_s:
        raise ValueError("O início deve ser não negativo e anterior ao fim.")
    if not 0 < cobertura_minima <= 1 or not lacuna_maxima_s > 0:
        raise ValueError("A cobertura deve estar entre 0 e 1 e a lacuna deve ser positiva.")

    tempo_valido = soma_watts = soma_fc = 0.0
    anterior = None
    saltos_fc = 0
    with ficheiro.open(encoding="utf-8-sig", newline="") as entrada:
        linhas = csv.DictReader(entrada)
        if not {"t", "p", "hr"}.issubset(linhas.fieldnames or ()):
            raise ValueError("O CSV deve ter as colunas t, p e hr.")
        for linha in linhas:
            tempo = int(linha["t"]) / 10
            ritmo = _leitura_positiva(linha["p"])
            fc = _leitura_positiva(linha["hr"])
            if anterior is not None:
                tempo_anterior, ritmo_anterior, fc_anterior = anterior
                intervalo = tempo - tempo_anterior
                if intervalo < 0:
                    raise ValueError("O CSV tem reinícios de tempo. Escolhe uma sessão contínua.")
                duracao = min(fim_s, tempo) - max(inicio_s, tempo_anterior)
                # Só conta o tempo entre duas remadas com leituras válidas.
                if (
                    duracao > 0 and intervalo <= lacuna_maxima_s
                    and ritmo and fc and ritmo_anterior and fc_anterior
                ):
                    # Descarta transições bruscas sem inventar valores de FC.
                    if abs(fc - fc_anterior) >= 12 and abs(fc - fc_anterior) > 5 * intervalo:
                        saltos_fc += 1
                    else:
                        tempo_valido += duracao
                        soma_watts += potencia_por_ritmo(ritmo_anterior) * duracao
                        soma_fc += fc_anterior * duracao
            anterior = tempo, ritmo, fc

    cobertura = tempo_valido / (fim_s - inicio_s)
    if cobertura < cobertura_minima:
        return {
            "cobertura_percentual": round(100 * cobertura, 2),
            "saltos_fc_excluidos": saltos_fc,
            "potencia_media_w": None,
            "fc_media_bpm": None,
            "watts_por_bpm": None,
        }
    return {
        "cobertura_percentual": round(100 * cobertura, 2),
        "saltos_fc_excluidos": saltos_fc,
        "potencia_media_w": round(soma_watts / tempo_valido, 2),
        "fc_media_bpm": round(soma_fc / tempo_valido, 2),
        "watts_por_bpm": round(soma_watts / soma_fc, 3),
    }


def variacoes_intervalos(ficheiro, intervalos):
    if not intervalos or not ficheiro.is_file():
        return {}

    series = [[]]
    tempo_anterior = distancia_anterior = 0
    with ficheiro.open(encoding="utf-8-sig", newline="") as entrada:
        linhas = csv.DictReader(entrada)
        if not {"t", "d"}.issubset(linhas.fieldnames or ()):
            return {}
        for linha in linhas:
            try:
                tempo = int(linha["t"])
                distancia = int(linha["d"])
            except (TypeError, ValueError):
                # Sem estes campos não podemos identificar as séries em segurança.
                return {}
            if tempo < tempo_anterior and distancia < distancia_anterior:
                series.append([])
            tempo_anterior, distancia_anterior = tempo, distancia
            series[-1].append((tempo, distancia, linha))

    if len(series) != len(intervalos):
        return {}

    variacoes = {}
    for ordem, (serie, intervalo) in enumerate(zip(series, intervalos), start=1):
        duracao = intervalo["time"]
        distancia_maxima = intervalo["distance"] * 10
        fc = []
        potencia = []
        for tempo, distancia, linha in serie:
            if not (0 <= tempo <= duracao and 0 < distancia <= distancia_maxima):
                continue
            leitura_fc = _leitura_positiva(linha.get("hr"))
            ritmo = _leitura_positiva(linha.get("p"))
            if leitura_fc is not None:
                fc.append((tempo, leitura_fc))
            if ritmo is not None:
                potencia.append((tempo, potencia_por_ritmo(ritmo)))
        variacoes[ordem] = (
            variacao_entre_tercos(fc, duracao),
            variacao_entre_tercos(potencia, duracao),
        )
    return variacoes


def _leitura_positiva(valor):
    try:
        leitura = int(valor or 0)
    except ValueError:
        return None
    return leitura if leitura > 0 else None
