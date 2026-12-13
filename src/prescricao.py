"""Prescrição do treino de um dia: o plano do clube, concretizado e ajustado ao atleta.

O treinador não inventa treinos: vai buscar ao grafo o plano do dia e os watts da tabela
de alvos, e ajusta-o ao último relato do atleta com as regras de
docs/decisoes_prescricao.md. Nunca sobe a carga.

- Contradição no relato: pergunta primeiro e não dá a carga.
- Estado «mal» confirmado, ou FC alta no último treino: watts 5% abaixo da tabela e
  pergunta como está; com as duas coisas (caso grave), também três quartos do volume.
- Lacuna: segue o plano e diz o que ficou por verificar.
- Erro de sensor: a FC desse treino não serve; guia-se pelos watts.
- Sem plano para o dia: não prescreve e pede o plano.

    python -m src.prescricao 2025-02-05 --data-relato 2025-02-04 --relato "Não me estava a sentir tão bem."
"""

import argparse
import json
import time
from datetime import date, timedelta

from rdflib import Literal

from src import consultas
from src.conflitos import Classificador, Dia, estado_fc

REDUCAO_WATTS = 0.05  # atleta mal ou com a FC alta: 5% abaixo da tabela (ponto 12 do atleta)
REDUCAO_TEMPO = 0.75  # caso grave (mal e com a FC alta): também três quartos do volume
DIAS_ATE_AO_PLANO = 3  # o próximo dia com plano, no máximo 3 dias depois do relato


class Prescritor:
    nome = "treinador"

    def __init__(self, grafo=None):
        self.grafo = grafo if grafo is not None else consultas.carregar_grafo()
        self.classificador = Classificador(self.grafo)

    def prescrever(self, dia, data_relato=None, relato=None, classificado=None):
        """A prescrição do dia, ajustada ao relato do último treino (data_relato, relato), se houver.

        classificado: o relato já classificado pelo Classificador (a demo mostra-o antes); sem
        ele, classifica-se aqui.
        """
        inicio = time.perf_counter()
        resultado = {"dia": dia.isoformat(), "relato": None, "chamadas_llm": 0}
        plano = ler_plano(self.grafo, dia)
        if plano is None:
            resultado.update(acao="sem_plano", texto=f"Não tenho o plano de {dia:%d/%m/%Y}. O que marcou o treinador?")
            resultado["segundos"] = round(time.perf_counter() - inicio, 1)
            return resultado

        acao, perguntas, avisos = "seguir", [], []
        if relato and classificado is None:
            classificado = self.classificador.classificar_relato(data_relato, relato)
            resultado["chamadas_llm"] = classificado["chamadas_llm"]
        if classificado is not None:
            resultado["relato"] = classificado
            acao, perguntas, avisos = decidir(classificado, Dia(self.grafo, data_relato))

        linhas = [f"Plano de {dia:%d/%m/%Y}: {plano['descricao']}"]
        if acao == "perguntar":
            linhas.append("Antes de te dar a carga de hoje, preciso de perceber o último treino:")
        else:
            if acao in ("reduzir", "reduzir_mais"):
                plano, como = reduzir(plano, grave=acao == "reduzir_mais")
                linhas.append(f"Hoje, mais leve ({como}):")
            else:
                linhas.append("Hoje:")
            linhas.append(f"  {texto_sessao(plano)}")
        linhas += [f"- {p}" for p in perguntas] + [f"- {a}" for a in avisos]

        resultado.update(acao=acao, texto="\n".join(linhas), plano=plano, perguntas=perguntas, avisos=avisos)
        resultado["segundos"] = round(time.perf_counter() - inicio, 1)
        return resultado


# --- Dados do grafo ---------------------------------------------------------------

def _valor(literal):
    if literal is None:
        return None
    valor = literal.toPython()
    return float(valor) if hasattr(valor, "is_finite") else valor  # Decimal -> float


def ler_plano(grafo, dia):
    """O plano do dia no grafo, com os segmentos e os alvos da tabela, ou None."""
    linhas = consultas.correr(grafo, "plano_dia", atleta=consultas.ATLETA, dia=Literal(dia))
    if not linhas:
        return None
    primeira = linhas[0]
    plano = {
        "descricao": str(primeira.descricao),
        "forca": any(l.forca is not None and l.forca.toPython() for l in linhas),
        "agua": primeira.modalidade is not None and str(primeira.modalidade).endswith("RemoNaAgua"),
        "duracao_s": _valor(primeira.duracao_plano),
        "alternativa": _valor(primeira.alternativa),
        "alvos": ler_alvos(grafo, primeira.tabela) if primeira.tabela is not None else {},
        "repeticoes": None,
        "blocos": 1,
        "descanso_s": None,
        "segmentos": [],
    }
    segmentos = [l for l in linhas if l.ordem is not None]
    if segmentos:
        plano["repeticoes"] = segmentos[0].repeticoes.toPython()
        plano["blocos"] = _valor(segmentos[0].blocos) or 1
        plano["descanso_s"] = _valor(segmentos[0].descanso)
        plano["segmentos"] = [
            {"distancia_m": _valor(l.distancia_m), "duracao_s": _valor(l.duracao_s),
             "voga": _valor(l.cadencia), "zona": _valor(l.zona)}
            for l in segmentos
        ]
    return plano


def ler_alvos(grafo, tabela):
    """Os watts da tabela, pela voga («20») ou pela zona («Z4»)."""
    alvos = {}
    for l in consultas.correr(grafo, "alvos_tabela", tabela=tabela):
        chave = str(int(l.cadencia.toPython())) if l.cadencia is not None else str(l.zona)
        alvos[chave] = {
            "watts": _valor(l.watts) if l.watts is not None else _valor(l.minimo),
            "minimo": l.minimo is not None,
            "tolerancia": _valor(l.tolerancia),
        }
    return alvos


def proximo_dia_com_plano(grafo, data):
    """O primeiro dia depois de data que tem plano no grafo (até DIAS_ATE_AO_PLANO dias), ou None."""
    for dias in range(1, DIAS_ATE_AO_PLANO + 1):
        dia = data + timedelta(days=dias)
        if consultas.correr(grafo, "plano_dia", atleta=consultas.ATLETA, dia=Literal(dia)):
            return dia
    return None


# --- Decisão --------------------------------------------------------------------------

def decidir(relato, dia_relato):
    """A ação (seguir, reduzir, reduzir_mais ou perguntar), as perguntas ao atleta e os avisos."""
    perguntas, avisos, por_verificar = [], [], []
    contradicao = sentiu_mal = False
    for a in relato["afirmacoes"]:
        if a["classe"] == "contradicao":
            contradicao = True
            perguntas.append(f"Disseste «{a['trecho']}», mas os dados não batem ({a['nota']}). O que se passou?")
        elif a["classe"] == "lacuna":
            por_verificar.append(f"«{a['trecho']}»")
        elif a["tipo"] == "estado" and a["campos"].get("sentido") == "mal":
            # Mesmo confirmado, sentir-se mal pede que se pergunte e se baixe a carga.
            sentiu_mal = True
            if "Disseste que não estavas bem. Como estás hoje?" not in perguntas:
                perguntas.append("Disseste que não estavas bem. Como estás hoje?")
    if por_verificar:
        avisos.append(f"Fica por verificar nos dados: {', '.join(por_verificar)}.")
    nivel, razao = estado_fc(dia_relato)
    fc_alta = nivel == "alta"
    if fc_alta:
        avisos.append(f"No último treino a FC esteve alta para a potência ({razao}).")
    for v in relato["verificacoes"]:
        if v["classe"] == "erro_sensor":
            avisos.append(f"A FC do último treino parece errada ({v['nota']}): hoje guia-te pelos watts.")
        else:
            perguntas.append(f"No último treino, {v['nota']}. Foi de propósito?")
    if contradicao:
        acao = "perguntar"
    elif sentiu_mal and fc_alta:
        acao = "reduzir_mais"  # caso grave: watts e volume
    elif sentiu_mal or fc_alta:
        acao = "reduzir"
    else:
        acao = "seguir"
    return acao, perguntas, avisos


def reduzir(plano, grave=False):
    """Watts 5% abaixo da tabela (ponto 12 do atleta); nos casos graves, também três quartos do
    volume: menos repetições, ou uma sessão contínua mais curta. Nunca sobe a carga."""
    alvos = {chave: {**alvo, "watts": alvo["watts"] * (1 - REDUCAO_WATTS)} for chave, alvo in plano["alvos"].items()}
    plano = {**plano, "alvos": alvos}
    como = "watts 5% abaixo da tabela" if alvos else "mais leve do que o habitual"
    if not grave:
        return plano, como
    if plano["repeticoes"] and plano["repeticoes"] > 1:
        plano["repeticoes"] = max(1, round(plano["repeticoes"] * REDUCAO_TEMPO))
    elif plano["duracao_s"]:
        plano["duracao_s"] = round(plano["duracao_s"] * REDUCAO_TEMPO / 300) * 300
    return plano, como + " e três quartos do volume"


# --- Texto ----------------------------------------------------------------------------

def _tempo(segundos):
    """90 -> '1 min 30 s'; 1500 -> '25 min'; 45 -> '45 s'."""
    minutos, resto = divmod(round(segundos), 60)
    if not minutos:
        return f"{resto} s"
    return f"{minutos} min {resto} s" if resto else f"{minutos} min"


def texto_alvo(alvo):
    if alvo["minimo"]:
        return f"{alvo['watts']:.0f} W ou mais"
    tolerancia = f" ± {alvo['tolerancia']:.0f}" if alvo["tolerancia"] else ""
    return f"{alvo['watts']:.0f}{tolerancia} W"


def texto_segmento(segmento, alvos):
    partes = []
    if segmento["distancia_m"]:
        partes.append(f"{segmento['distancia_m']:.0f} m")
    elif segmento["duracao_s"]:
        partes.append(_tempo(segmento["duracao_s"]))
    if segmento["voga"]:
        partes.append(f"a V{segmento['voga']:.0f}")
    if segmento["zona"]:
        partes.append(f"em {segmento['zona']}")
    chave = f"{segmento['voga']:.0f}" if segmento["voga"] else segmento["zona"]
    if chave in alvos:
        partes.append(f"({texto_alvo(alvos[chave])})")
    elif chave and chave.endswith("+") and chave[:-1] in alvos:
        # «Z3+» não tem número: é acima da Z3 (ponto 8 do atleta).
        partes.append(f"(acima de {chave[:-1]}, mais de {alvos[chave[:-1]]['watts']:.0f} W)")
    elif chave and alvos:
        partes.append("(sem alvo na tabela)")
    return " ".join(partes)


def texto_sessao(plano):
    partes = []
    if plano["segmentos"]:
        serie = " + ".join(texto_segmento(s, plano["alvos"]) for s in plano["segmentos"])
        sessao = f"{plano['repeticoes']} × {serie}" if plano["repeticoes"] > 1 else serie
        if plano["blocos"] > 1:
            sessao = f"{plano['blocos']} blocos de {sessao}"
        if plano["descanso_s"]:
            sessao += f", com {_tempo(plano['descanso_s'])} de descanso"
        if plano["alternativa"]:
            sessao = f"No ergómetro (alternativa à água): {sessao}"
        partes.append(sessao)
    elif plano["agua"] and plano["duracao_s"]:
        partes.append(f"Na água, {_tempo(plano['duracao_s'])}, como no plano")
    if plano["forca"]:
        partes.append("Treino de força, como no plano")
    return ". ".join(partes) + "." if partes else "Como no plano."


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("dia", type=date.fromisoformat)
    parser.add_argument("--data-relato", type=date.fromisoformat)
    parser.add_argument("--relato")
    args = parser.parse_args()
    resultado = Prescritor().prescrever(args.dia, args.data_relato, args.relato)
    print(resultado["texto"])
    print(f"\n({resultado['chamadas_llm']} chamadas ao LLM, {resultado['segundos']} s)")
