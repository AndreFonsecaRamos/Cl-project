"""Conflitos entre o relato do atleta, os dados e o plano: o classificador do nosso sistema.

O LLM só lê o relato: separa as afirmações (src/extracao.py) e interpreta cada uma
(src/interpretacao.py). O código vai buscar ao grafo os dados do dia e decide a classe
de cada afirmação (acordo, contradição ou lacuna), com as regras de
docs/decisoes_conflitos.md. Junta as verificações: o que os dados mostram e o relato
não diz (erro de sensor e voga diferente da do plano).

    python -m src.conflitos 2025-02-05 "Fiz tudo como está no plano de treino."
"""

import argparse
import json
import statistics
import time
from datetime import date, timedelta

from rdflib import Literal

from src import consultas
from src.extracao import extrair
from src.interpretacao import interpretar

# Limites (docs/decisoes_conflitos.md).
JANELA_DIAS = 90  # a referência são os treinos dos 90 dias anteriores
MINIMO_REFERENCIA_S = 300  # só blocos de pelo menos 5 min entram na referência
MARGEM_POTENCIA_W = 10  # FC esperada: mediana dos blocos a ±10 W
FC_ALTA = 10  # FC 10 bpm ou mais acima da esperada: alta
FC_NORMAL = -10  # entre 10 abaixo e 10 acima: normal
FC_ERRO_SENSOR = -25  # 25 bpm ou mais abaixo: erro de sensor
MINIMO_SENSOR_S = 120  # nos esforços mais curtos a FC ainda não subiu
CARGA_ALTA = 1.10  # watts do trabalho 1,10 vezes os habituais ou mais: carga alta
DIFERENCA_RITMO_S = 2  # s/500 m entre a última série e a primeira
TOLERANCIA = 0.10  # o que o relato diz e o que os dados têm: ±10%
DIFERENCA_VOGA = 2  # voga das séries contra a do plano


class Classificador:
    nome = "treinador"

    def __init__(self, grafo=None, reconciliar=True):
        self.grafo = grafo if grafo is not None else consultas.carregar_grafo()
        # Ablação «sem reconciliação»: as afirmações são aceites como vêm, sem as comparar com os dados.
        self.reconciliar = reconciliar
        if not reconciliar:
            self.nome = "treinador_sem_reconciliacao"

    def classificar_relato(self, data, texto, afirmacoes=None):
        """Classifica o relato de um dia.

        afirmacoes: na avaliação isolada, as afirmações certas [{"trecho", "tipo"}]; sem
        elas, o LLM separa-as primeiro.
        """
        inicio = time.perf_counter()
        chamadas = 0
        if afirmacoes is None:
            afirmacoes = extrair(texto)
            chamadas += 1
        if not self.reconciliar:
            return {
                "afirmacoes": [{**a, "classe": "acordo", "nota": "sem reconciliação: aceite como vem"} for a in afirmacoes],
                "verificacoes": [],
                "chamadas_llm": chamadas,
                "segundos": round(time.perf_counter() - inicio, 1),
            }
        campos, chamadas_interpretacao = interpretar(texto, afirmacoes)
        chamadas += chamadas_interpretacao

        dia = Dia(self.grafo, data)
        classificadas = []
        for afirmacao, campos_afirmacao in zip(afirmacoes, campos):
            classe, nota = REGRAS[afirmacao["tipo"]](campos_afirmacao, dia)
            classificadas.append({**afirmacao, "campos": campos_afirmacao, "classe": classe, "nota": nota})
        return {
            "afirmacoes": classificadas,
            "verificacoes": verificar(dia),
            "chamadas_llm": chamadas,
            "segundos": round(time.perf_counter() - inicio, 1),
        }


class Dia:
    """Os dados de um dia no grafo: blocos (sessões e séries), referência e plano."""

    def __init__(self, grafo, dia):
        self.blocos = ler_blocos(grafo, dia, dia)
        anteriores = ler_blocos(grafo, dia - timedelta(days=JANELA_DIAS), dia - timedelta(days=1))
        self.referencia = [b for b in anteriores if b["segundos"] >= MINIMO_REFERENCIA_S]
        self.plano = ler_plano(grafo, dia)
        # Sessões que o atleta confirmou serem aquecimento (papelNoTreino; só há em novembro de 2025).
        papeis = consultas.correr(grafo, "papel_sessoes", atleta=consultas.ATLETA)
        self.aquecimentos = {consultas._id_sessao(l.sessao) for l in papeis if str(l.papel) == "aquecimento"}

    def trabalho(self):
        """As séries sem a primeira de cada sessão; num dia sem séries, as sessões de 5 min ou mais.
        Os aquecimentos confirmados ficam sempre de fora."""
        blocos = [b for b in self.blocos if b["sessao"] not in self.aquecimentos]
        series = [b for b in blocos if b["serie"] is not None]
        sem_primeira = [b for b in series if b["serie"] > 1]
        if sem_primeira:
            return sem_primeira
        if series:
            return series
        return [b for b in blocos if b["segundos"] >= MINIMO_REFERENCIA_S]


# --- Dados do grafo ---------------------------------------------------------------

def ler_blocos(grafo, inicio, fim):
    """As sessões e séries de um período, por ordem. Uma sessão com séries entra pelas séries."""
    series = consultas.periodo_intervalos(grafo, inicio, fim)
    com_series = {s["sessao"] for s in series}
    blocos = []
    for s in consultas.periodo_sessoes(grafo, inicio, fim):
        if s["sessao"] not in com_series:
            segundos = s["ritmo_s500"] * s["distancia_m"] / 500
            blocos.append(_bloco(s["sessao"], None, s["data"], segundos, s["distancia_m"],
                                 s["fc_media_bpm"], s["cadencia_spm"]))
    for s in series:
        if s["duracao_s"] and s["distancia_m"]:
            blocos.append(_bloco(s["sessao"], s["intervalo"], s["data"], s["duracao_s"], s["distancia_m"],
                                 s["fc_media_bpm"], s["cadencia_spm"]))
    return sorted(blocos, key=lambda b: (b["inicio"], b["serie"] or 0))


def _bloco(sessao, serie, inicio, segundos, metros, fc, voga):
    return {
        "sessao": sessao,
        "serie": serie,  # None numa sessão sem séries
        "inicio": inicio,  # hora de Lisboa, 'AAAA-MM-DD HH:MM'
        "segundos": segundos,
        "metros": metros,
        "potencia": 2.8 / (segundos / metros) ** 3,  # fórmula do Concept2
        "fc": fc or None,
        "voga": voga,
    }


def ler_plano(grafo, dia):
    """O plano do dia: força prevista e, se tiver séries de ergo, quantas e de quanto. None sem plano."""
    linhas = consultas.correr(grafo, "plano_dia", atleta=consultas.ATLETA, dia=Literal(dia))
    if not linhas:
        return None
    plano = {"forca": any(l.forca is not None and l.forca.toPython() for l in linhas), "series": None}
    segmentos = [l for l in linhas if l.ordem is not None]
    if segmentos:
        primeiro = segmentos[0]
        blocos = primeiro.blocos.toPython() if primeiro.blocos is not None else 1
        plano["series"] = primeiro.repeticoes.toPython() * blocos
        plano["distancia_m"] = _soma([l.distancia_m for l in segmentos])
        plano["duracao_s"] = _soma([l.duracao_s for l in segmentos])
        vogas = [l.cadencia for l in segmentos]
        plano["voga"] = float(vogas[0]) if None not in vogas and len(set(vogas)) == 1 else None
    return plano


def _soma(literais):
    """A soma por série, se todos os segmentos tiverem o valor."""
    return None if None in literais else sum(float(l) for l in literais)


# --- Medidas ----------------------------------------------------------------------

def _media(blocos, campo):
    """Média pesada pela duração."""
    return sum(b[campo] * b["segundos"] for b in blocos) / sum(b["segundos"] for b in blocos)


def fc_esperada(referencia, potencia):
    valores = [b["fc"] for b in referencia if b["fc"] and abs(b["potencia"] - potencia) <= MARGEM_POTENCIA_W]
    return statistics.median(valores) if valores else None


def estado_fc(dia):
    """O nível da FC do trabalho para a sua potência (alta, normal, inconclusiva, erro) ou None, e a razão."""
    com_fc = [b for b in dia.trabalho() if b["fc"]]
    if not com_fc:
        return None, "sem FC no trabalho"
    potencia, fc = _media(com_fc, "potencia"), _media(com_fc, "fc")
    esperada = fc_esperada(dia.referencia, potencia)
    if esperada is None:
        return None, f"sem treinos comparáveis a {potencia:.0f} W nos {JANELA_DIAS} dias anteriores"
    diferenca = fc - esperada
    if diferenca >= FC_ALTA:
        nivel = "alta"
    elif diferenca > FC_NORMAL:
        nivel = "normal"
    elif diferenca <= FC_ERRO_SENSOR:
        nivel = "erro"
    else:
        nivel = "inconclusiva"
    return nivel, f"FC {fc:.0f} a {potencia:.0f} W; esperada {esperada:.0f}: {nivel}"


def carga(dia):
    """Os watts do trabalho a dividir pelos habituais (mediana da referência), ou None, e a razão."""
    trabalho = dia.trabalho()
    if not trabalho or not dia.referencia:
        return None, "sem dados para a carga"
    potencia = _media(trabalho, "potencia")
    habitual = statistics.median(b["potencia"] for b in dia.referencia)
    return potencia / habitual, f"{potencia:.0f} W, {potencia / habitual:.2f} vezes os habituais ({habitual:.0f} W)"


def _ritmo(bloco):
    return bloco["segundos"] / bloco["metros"] * 500


def _corresponde(dito, medido):
    return abs(medido - dito) <= TOLERANCIA * dito


def _medida(bloco, campos):
    """Se o bloco tem as quantidades ditas (as que o relato der)."""
    if campos.get("distancia_m") and not _corresponde(campos["distancia_m"], bloco["metros"]):
        return False
    if campos.get("duracao_s") and not _corresponde(campos["duracao_s"], bloco["segundos"]):
        return False
    return True


def encontrado(dia, campos):
    """Se os dados do dia têm o que o relato diz que fez (séries, distância, duração)."""
    series = campos.get("series")
    if series and series >= 2:
        # Séries iguais, na mesma sessão ou em sessões à parte.
        return sum(1 for b in dia.blocos if _medida(b, campos)) >= series
    # Seguido: só as sessões sem séries (os 4 km de aquecimento não são 4 × 1 km).
    return any(b["serie"] is None and _medida(b, campos) for b in dia.blocos)


def plano_cumprido(dia):
    """True se os dados do dia têm as séries do plano, False se não, None se não dá para comparar."""
    plano = dia.plano
    if plano is None or plano["series"] is None or not dia.blocos:
        return None
    campo = "metros" if plano["distancia_m"] else "segundos"
    alvo = plano["distancia_m"] or plano["duracao_s"]
    if alvo is None:
        return None
    if plano["series"] == 1:
        return any(b[campo] >= (1 - TOLERANCIA) * alvo for b in dia.blocos)
    return sum(1 for b in dia.blocos if _corresponde(alvo, b[campo])) >= plano["series"]


def series_seguidas(dia):
    """As séries do dia por ordem, com as feitas à parte (uma sessão sem séries da mesma distância)."""
    series = [b for b in dia.blocos if b["serie"] is not None]
    if not series:
        return []
    distancia = statistics.median(b["metros"] for b in series)
    a_parte = [b for b in dia.blocos
               if b["serie"] is None and b["inicio"] > series[0]["inicio"] and _corresponde(distancia, b["metros"])]
    return sorted(series + a_parte, key=lambda b: (b["inicio"], b["serie"] or 0))


# --- Regras por tipo de afirmação -----------------------------------------------------

def regra_estado(campos, dia):
    sentido = campos.get("sentido")
    if sentido == "bem":
        nivel, razao = estado_fc(dia)
        if nivel == "normal":
            return "acordo", razao
        if nivel == "alta":
            return "contradicao", razao
        return "lacuna", razao
    if sentido in ("mal", "leve", "duro"):
        # Sentir-se mal ou cansado explica-se pela FC alta ou por um treino com carga alta,
        # como o esforço: segue a regra do «duro».
        nivel, razao_fc = estado_fc(dia)
        razao_carga, texto_carga = carga(dia)
        razao = f"{texto_carga}; {razao_fc}"
        carga_alta = razao_carga is not None and razao_carga >= CARGA_ALTA
        if sentido in ("mal", "duro"):
            if carga_alta or nivel == "alta":
                return "acordo", razao
            if razao_carga is not None and nivel == "normal":
                return "contradicao", razao
            return "lacuna", razao
        if nivel == "alta":
            return "contradicao", razao
        if razao_carga is not None and not carga_alta:
            return "acordo", razao
        return "lacuna", razao
    if sentido in ("mais_facil", "mais_dificil"):
        series = series_seguidas(dia)
        if len(series) < 2:
            return "lacuna", "sem séries para comparar"
        diferenca = _ritmo(series[-1]) - _ritmo(series[0])  # positivo: a última foi mais lenta
        razao = f"última série {diferenca:+.1f} s/500 m do que a primeira"
        if abs(diferenca) < DIFERENCA_RITMO_S:
            return "lacuna", razao
        mais_lenta = diferenca > 0
        return ("acordo" if mais_lenta == (sentido == "mais_dificil") else "contradicao"), razao
    return "lacuna", "sem sentido interpretado"


def regra_feito(campos, dia):
    # Nunca é contradição: falta de registo não quer dizer que não treinou.
    if encontrado(dia, campos):
        return "acordo", "está nos dados do dia"
    return "lacuna", "não está nos dados do dia"


def regra_registo(campos, dia):
    o_que = campos.get("o_que")
    if o_que == "nao_registado":
        # Como o feito: se afinal está nos dados, não muda nada.
        parte = campos.get("parte")
        if parte == "aquecimento":
            existe = len(dia.blocos) >= 2 and dia.blocos[0]["serie"] is None
        elif parte == "series":
            existe = any(b["serie"] is not None for b in dia.blocos)
        else:
            existe = bool(dia.blocos)
        return ("acordo", "afinal está nos dados") if existe else ("lacuna", "não está nos dados")
    if o_que == "partido":
        sessoes = {b["sessao"] for b in dia.blocos}
        if len(sessoes) >= 2:
            return "acordo", f"{len(sessoes)} sessões no dia"
        return "lacuna", "a separação não se vê nos dados"
    if o_que == "falha_sensor":
        # Muda uma decisão: se há FC nos dados, não se sabe se se pode confiar nela.
        if any(b["fc"] for b in dia.blocos):
            return "contradicao", "há FC nos dados do dia"
        return "acordo", "sem FC nos dados do dia"
    return "lacuna", "sem o que interpretado"


def regra_plano(campos, dia):
    o_que = campos.get("o_que")
    if dia.plano is None:
        return "lacuna", "sem plano para o dia"
    if o_que == "forca":
        if dia.plano["forca"]:
            return "acordo", "o plano do dia tem força"
        return "contradicao", "o plano do dia não tem força"
    if o_que in ("cumpriu", "falhou"):
        if dia.plano["series"] is None and dia.plano["forca"] and o_que == "cumpriu":
            # O plano do dia é só força: cumprir é fazer a força, que se assume feita.
            return "acordo", "o plano do dia é só força"
        cumprido = plano_cumprido(dia)
        if cumprido is None:
            return "lacuna", "não dá para comparar as séries com o plano"
        razao = "as séries batem com o plano" if cumprido else "as séries não batem com o plano"
        return ("acordo" if cumprido == (o_que == "cumpriu") else "contradicao"), razao
    if o_que == "mudou_atleta":
        return regra_feito(campos, dia) if campos.get("distancia_m") or campos.get("duracao_s") else (
            "lacuna", "sem quantidades para comparar")
    # mudou_treinador, objetivo: só o relato o diz.
    return "lacuna", "só o relato o diz"


REGRAS = {"estado": regra_estado, "feito": regra_feito, "registo": regra_registo, "plano": regra_plano}


# --- Verificações: o que os dados mostram e o relato não diz -----------------------

def verificar(dia):
    verificacoes = []
    baixas = []
    for b in dia.blocos:
        if b["fc"] and b["segundos"] >= MINIMO_SENSOR_S:
            esperada = fc_esperada(dia.referencia, b["potencia"])
            if esperada is not None and b["fc"] - esperada <= FC_ERRO_SENSOR:
                baixas.append(f"FC {b['fc']:.0f} a {b['potencia']:.0f} W (esperada {esperada:.0f})")
    if baixas:
        verificacoes.append({"tipo": "sensor", "classe": "erro_sensor", "nota": "; ".join(baixas)})

    series = [b for b in dia.blocos if b["serie"] is not None and b["voga"]]
    if dia.plano and dia.plano.get("voga") and series:
        voga = _media(series, "voga")
        if abs(voga - dia.plano["voga"]) >= DIFERENCA_VOGA:
            verificacoes.append({"tipo": "plano", "classe": "contradicao",
                                 "nota": f"voga {voga:.0f} nas séries; o plano pedia {dia.plano['voga']:.0f}"})
    return verificacoes


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("data", type=date.fromisoformat)
    parser.add_argument("texto")
    args = parser.parse_args()
    print(json.dumps(Classificador().classificar_relato(args.data, args.texto), ensure_ascii=False, indent=2))
