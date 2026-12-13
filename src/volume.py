import argparse
from datetime import date, datetime, time, timezone
from pathlib import Path

from rdflib import Graph, Literal


CONSULTA_VOLUME = """
PREFIX remo: <http://example.org/remo#>
PREFIX sosa: <http://www.w3.org/ns/sosa/>

SELECT (SUM(?distancia) AS ?metros)
       (COUNT(?sessao) AS ?quantidade)
       (GROUP_CONCAT(STR(?sessao); SEPARATOR=" ") AS ?sessoes)
WHERE {
    ?sessao a remo:Sessao ;
        remo:realizadaPor remo:atleta_A ;
        remo:modalidade remo:Ergometro ;
        remo:dataInicio ?data .
    FILTER (?data >= ?inicio && ?data <= ?fim)

    ?observacao a sosa:Observation ;
        sosa:hasFeatureOfInterest ?sessao ;
        sosa:observedProperty remo:distancia ;
        sosa:hasSimpleResult ?distancia .
}
"""


def main():
    parser = argparse.ArgumentParser(description="Consultar o volume de ergómetro registado no grafo.")
    parser.add_argument("inicio", type=date.fromisoformat, help="Primeiro dia em UTC (AAAA-MM-DD)")
    parser.add_argument("fim", type=date.fromisoformat, help="Último dia em UTC (AAAA-MM-DD, inclusive)")
    args = parser.parse_args()
    if args.fim < args.inicio:
        parser.error("A data final deve ser igual ou posterior à inicial.")

    ficheiro = Path(__file__).resolve().parents[1] / "data" / "generated" / "sessoes.ttl"
    if not ficheiro.is_file():
        parser.error("Corre src/convert.py primeiro para gerar sessoes.ttl.")

    grafo = Graph().parse(ficheiro, format="turtle")
    resultado = next(iter(grafo.query(
        CONSULTA_VOLUME,
        initBindings={
            "inicio": Literal(datetime.combine(args.inicio, time.min, tzinfo=timezone.utc)),
            "fim": Literal(datetime.combine(args.fim, time.max, tzinfo=timezone.utc)),
        },
    )))

    print(f"Período em UTC: {args.inicio} a {args.fim}")
    if int(resultado.quantidade) == 0:
        print("Nenhuma sessão de ergómetro registada no período.")
        return

    print(f"Volume de ergómetro registado: {resultado.metros} m ({resultado.quantidade} sessões)")
    print("Sessões no grafo:")
    for sessao in sorted(str(resultado.sessoes).split()):
        print(f"  {sessao}")


if __name__ == "__main__":
    main()
