"""Testa a consulta_livre do treinador: o LLM escreve uma consulta SPARQL para um pedido e o
resultado é comparado com o de uma consulta certa, escrita à mão.

O treinador chama esta ferramenta quando as consultas fixas não dão o que precisa. Quem escreve a
consulta é o código da B3 (B3.consultar), com o mesmo prompt e as mesmas regras. Os pedidos são
sobre o que as consultas fixas não dão: tabelas de alvos, segmentos do plano, papel das sessões,
cobertura e resumo da FC.

Uma consulta gerada é válida se corre sem erro, e certa se o resultado tem todos os valores que a
consulta certa devolve.

Uso: python -m eval.avaliar_consulta_livre
     RKG_MODELO=qwen3.5:27b python -m eval.avaliar_consulta_livre
"""
import json
import time
from datetime import date, datetime
from pathlib import Path

from src import consultas, llm
from src.baselines.b3 import B3

PASTA = Path(__file__).parent
HOJE = date(2026, 1, 1)  # depois de todas as datas dos pedidos

PREFIXOS = """PREFIX remo: <http://example.org/remo#>
PREFIX sosa: <http://www.w3.org/ns/sosa/>
PREFIX xsd: <http://www.w3.org/2001/XMLSchema#>
"""
ALVOS = "{ ?alvo remo:potenciaAlvo ?watts } UNION { ?alvo remo:potenciaAlvoMinima ?watts }"


def dia(inicio, fim):
    """FILTER das sessões que começam entre os dois dias (fim exclusivo; em novembro, Lisboa = UTC)."""
    return (f'FILTER (?inicio >= "{inicio}T00:00:00Z"^^xsd:dateTime '
            f'&& ?inicio < "{fim}T00:00:00Z"^^xsd:dateTime)')


# Cada consulta certa devolve só os valores que a resposta tem de ter.
PEDIDOS = [
    {"id": "tabela_aplicada_20_nov",
     "pedido": "Os watts-alvo de cada voga na tabela de alvos aplicada às sessões de 20 de novembro de 2025",
     "certa": f"""SELECT DISTINCT ?watts WHERE {{
         ?sessao remo:tabelaAplicada ?tabela ; remo:dataInicio ?inicio . {dia("2025-11-20", "2025-11-21")}
         ?tabela remo:temAlvo ?alvo . {ALVOS} }}"""},
    {"id": "tabela_em_vigor_23_dez",
     "pedido": "A tabela de alvos em vigor a 23 de dezembro de 2025, com a voga e os watts de cada alvo",
     "certa": f"""SELECT ?voga ?watts WHERE {{
         remo:tabela_plano2_2025-12-23 remo:temAlvo ?alvo . ?alvo remo:cadenciaAlvo ?voga . {ALVOS} }}"""},
    {"id": "tabela_janeiro_2025",
     "pedido": "Os watts-alvo de cada zona na tabela de alvos de janeiro de 2025",
     "certa": f"""SELECT ?zona ?watts WHERE {{
         remo:tabela_plano1_2025-01 remo:temAlvo ?alvo . ?alvo remo:codigoZona ?zona . {ALVOS} }}"""},
    {"id": "segmentos_21_nov",
     "pedido": "Os segmentos planeados do treino de 21 de novembro de 2025, por ordem, com a distância "
               "ou a duração e a voga de cada um, e o descanso entre séries",
     "certa": """SELECT ?distancia ?duracao ?voga ?descanso WHERE {
         ?plano remo:dataPlaneada "2025-11-21"^^xsd:date ; ?ligacao ?opcao .
         ?opcao remo:temSegmentoPlaneado ?segmento .
         OPTIONAL { ?opcao remo:descansoPlaneadoS ?descanso }
         OPTIONAL { ?segmento remo:distanciaPlaneadaM ?distancia }
         OPTIONAL { ?segmento remo:duracaoPlaneadaS ?duracao }
         OPTIONAL { ?segmento remo:cadenciaPlaneadaSpm ?voga } }"""},
    {"id": "segmentos_26_dez",
     "pedido": "Os segmentos planeados do treino de 26 de dezembro de 2025, com a duração e a voga de cada um",
     "certa": """SELECT ?duracao ?voga WHERE {
         ?plano remo:dataPlaneada "2025-12-26"^^xsd:date ; ?ligacao ?opcao .
         ?opcao remo:temSegmentoPlaneado ?segmento .
         ?segmento remo:duracaoPlaneadaS ?duracao ; remo:cadenciaPlaneadaSpm ?voga }"""},
    {"id": "papel_22_nov",
     "pedido": "O papel no treino (aquecimento, trabalho principal ou suplemento) e a distância de cada "
               "sessão de 22 de novembro de 2025",
     "certa": f"""SELECT ?papel ?distancia WHERE {{
         ?sessao remo:papelNoTreino ?papel ; remo:dataInicio ?inicio . {dia("2025-11-22", "2025-11-23")}
         ?obs sosa:hasFeatureOfInterest ?sessao ; sosa:observedProperty remo:distancia ;
              sosa:hasSimpleResult ?distancia }}"""},
    {"id": "cobertura_fc_nov",
     "pedido": "A cobertura da FC, em percentagem, e o início de cada sessão com séries em novembro de 2025",
     "certa": f"""SELECT ?inicio ?cobertura WHERE {{
         ?obs sosa:observedProperty remo:coberturaFcPct ; sosa:hasSimpleResult ?cobertura ;
              sosa:hasFeatureOfInterest ?sessao .
         ?sessao remo:dataInicio ?inicio . {dia("2025-11-01", "2025-12-01")} }}"""},
    {"id": "fc_resumo_20_nov",
     "pedido": "A FC média e a FC do resumo Concept2 de cada sessão de 20 de novembro de 2025",
     "certa": f"""SELECT ?fc WHERE {{
         ?sessao a remo:Sessao ; remo:dataInicio ?inicio . {dia("2025-11-20", "2025-11-21")}
         ?obs sosa:hasFeatureOfInterest ?sessao ; sosa:observedProperty ?grandeza ; sosa:hasSimpleResult ?fc .
         FILTER (?grandeza IN (remo:fcMedia, remo:fcResumoConcept2)) }}"""},
]


def valores(linhas):
    """Os valores de todas as linhas, com os números escritos da mesma maneira (100.0 = 100)."""
    vistos = set()
    for linha in linhas:
        for valor in linha.values():
            try:
                vistos.add(f"{float(valor):g}")
            except ValueError:
                vistos.add(valor.split("#")[-1])
    return vistos


def main():
    grafo = consultas.carregar_grafo()
    escritor = B3(grafo, HOJE)
    (PASTA / "resultados").mkdir(exist_ok=True)
    saida = PASTA / "resultados" / f"{datetime.now():%Y-%m-%d_%H%M%S}_{llm.MODELO.replace(':', '-')}_consulta_livre.jsonl"
    validas = certas = 0
    with open(saida, "w", encoding="utf-8") as ficheiro:
        for caso in PEDIDOS:
            esperados = valores({str(k): str(v) for k, v in linha.asdict().items()}
                                for linha in grafo.query(PREFIXOS + caso["certa"]))
            assert esperados, f"a consulta certa de {caso['id']} não devolve nada"
            inicio = time.time()
            gerada = escritor.consultar(caso["pedido"])
            obtidos = valores(gerada.get("linhas", []))
            valida = "erro" not in gerada
            certa = valida and esperados <= obtidos
            validas += valida
            certas += certa
            print(f"{caso['id']:24} {'válida' if valida else 'inválida':9} {'certa' if certa else '-':6}"
                  f" {gerada.get('erro', '')[:90]}")
            ficheiro.write(json.dumps({"modelo": llm.MODELO, "id": caso["id"], "pedido": caso["pedido"],
                                       "valida": valida, "certa": certa,
                                       "segundos": round(time.time() - inicio, 1),
                                       "faltam": sorted(esperados - obtidos), **gerada},
                                      ensure_ascii=False) + "\n")
    print(f"\nVálidas: {validas}/{len(PEDIDOS)}   Certas: {certas}/{len(PEDIDOS)}\nResultados em {saida}")


if __name__ == "__main__":
    main()
