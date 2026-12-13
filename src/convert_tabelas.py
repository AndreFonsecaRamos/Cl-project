"""Converte as tabelas de alvos (config/modelos/*.yaml) em data/generated/tabelas.ttl.

Os YAML são a única fonte das tabelas. Os planos e as sessões só apontam para
elas, pelo nome que nome_tabela() lhes dá.

    python -m src.convert_tabelas
"""

from datetime import date, timedelta
from pathlib import Path

import yaml
from rdflib import Graph, Literal, Namespace
from rdflib.namespace import RDF, XSD

RAIZ = Path(__file__).resolve().parents[1]
PASTA_MODELOS = RAIZ / "config" / "modelos"
DESTINO = RAIZ / "data" / "generated" / "tabelas.ttl"
REMO = Namespace("http://example.org/remo#")


def ler_modelos():
    """Os modelos de treino dos YAML, pelo seu id (ex.: 'plano2')."""
    modelos = {}
    for ficheiro in sorted(PASTA_MODELOS.glob("*.yaml")):
        modelo = yaml.safe_load(ficheiro.read_text(encoding="utf-8"))
        datas = [_primeiro_dia(versao) for versao in modelo["versoes"]]
        if datas != sorted(datas):
            raise ValueError(f"As versões de {ficheiro.name} não estão por ordem de data.")
        modelos[modelo["id"]] = modelo
    return modelos


def data_versao(versao):
    """'2025-11-14', ou o mês ('2025-01') quando a fonte só diz o mês (o nome da tabela fica
    o mesmo mesmo que depois se confirme o dia)."""
    return versao.get("mes") or versao["desde"]


def nome_tabela(modelo_id, data):
    return REMO[f"tabela_{modelo_id}_{data}"]


def alvos_para_estimar(versao):
    """Watts por cadência ou zona. Um mínimo («310+») entra com o valor mínimo."""
    return {**versao["alvos"], **versao.get("alvos_minimos", {})}


def tabela_aplicada(modelos, dia):
    """A tabela em vigor num dia de Lisboa, ou None se não houver ou não for certo qual é.

    Cada versão vale do seu dia até à véspera da versão seguinte do mesmo modelo, e a
    última até ao dia «ate» do modelo. Uma versão de que só se sabe o mês deixa esse mês
    sem tabela, porque não se sabe em que dia substituiu a anterior.
    """
    em_vigor = []
    for modelo in modelos.values():
        versoes = modelo["versoes"]
        for versao, seguinte in zip(versoes, versoes[1:] + [None]):
            inicio = date.fromisoformat(versao["desde"]) if "desde" in versao else _mes_seguinte(versao["mes"])
            if seguinte is None:
                fim = date.fromisoformat(modelo["ate"]) + timedelta(days=1)
            else:
                fim = _primeiro_dia(seguinte)
            if inicio <= dia < fim:
                em_vigor.append(nome_tabela(modelo["id"], data_versao(versao)))
    # Duas tabelas de modelos diferentes no mesmo dia: não se sabe qual vale.
    return em_vigor[0] if len(em_vigor) == 1 else None


def converter_tabelas(modelos):
    grafo = Graph()
    grafo.bind("remo", REMO)
    for modelo in modelos.values():
        uri_modelo = REMO[f"modelo_{modelo['id']}"]
        grafo.add((uri_modelo, RDF.type, REMO.ModeloTreino))
        grafo.add((uri_modelo, REMO.descricao, Literal(f"{modelo['nome']}. {modelo['descricao']}")))
        grafo.add((uri_modelo, REMO.tipoModelo, Literal(modelo["tipo"])))

        for versao in modelo["versoes"]:
            data = data_versao(versao)
            tabela = nome_tabela(modelo["id"], data)
            grafo.add((tabela, RDF.type, REMO.TabelaAlvos))
            grafo.add((tabela, REMO.pertenceModelo, uri_modelo))
            grafo.add((tabela, REMO.paraAtleta, REMO[modelo["atleta"]]))
            grafo.add((tabela, REMO.fonte, Literal(versao["fonte"])))
            if "desde" in versao:
                grafo.add((tabela, REMO.vigenteDesde, Literal(date.fromisoformat(versao["desde"]))))
            if "mes" in versao:
                grafo.add((tabela, REMO.mesReferencia, Literal(versao["mes"], datatype=XSD.gYearMonth)))
            if "nota" in versao:
                grafo.add((tabela, REMO.ressalva, Literal(versao["nota"])))

            alvos = [(chave, watts, REMO.potenciaAlvo) for chave, watts in versao["alvos"].items()]
            alvos += [(chave, watts, REMO.potenciaAlvoMinima) for chave, watts in versao.get("alvos_minimos", {}).items()]
            tolerancias = versao.get("tolerancias_w", {})
            for chave, watts, propriedade in alvos:
                alvo = REMO[f"tabela_{modelo['id']}_{data}_{_sufixo(chave)}"]
                grafo.add((tabela, REMO.temAlvo, alvo))
                grafo.add((alvo, propriedade, Literal(watts)))
                if modelo["tipo"] == "alvos_por_cadencia":
                    grafo.add((alvo, RDF.type, REMO.AlvoCadencia))
                    grafo.add((alvo, REMO.cadenciaAlvo, Literal(int(chave))))
                else:
                    grafo.add((alvo, RDF.type, REMO.ZonaTreino))
                    grafo.add((alvo, REMO.codigoZona, Literal(chave)))
                    if chave in tolerancias:
                        grafo.add((alvo, REMO.toleranciaPotenciaW, Literal(tolerancias[chave])))
    return grafo


def _primeiro_dia(versao):
    """O primeiro dia possível da versão (o dia 1 do mês, se só se souber o mês)."""
    return date.fromisoformat(versao["desde"] if "desde" in versao else f"{versao['mes']}-01")


def _mes_seguinte(mes):
    """'2025-01' -> 1 de fevereiro de 2025."""
    ano, numero = map(int, mes.split("-"))
    return date(ano + numero // 12, numero % 12 + 1, 1)


def _sufixo(chave):
    """'18' -> '18'; 'Z3+' -> 'z3_mais'; 'Z5-' -> 'z5_menos'."""
    return str(chave).lower().replace("+", "_mais").replace("-", "_menos")


if __name__ == "__main__":
    converter_tabelas(ler_modelos()).serialize(destination=DESTINO, format="turtle")
    print(f"Guardado em {DESTINO}")
