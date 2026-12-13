import json
from datetime import date
from pathlib import Path

from rdflib import Graph, Literal, Namespace
from rdflib.namespace import RDF

if __package__:
    from .convert_tabelas import alvos_para_estimar, data_versao, ler_modelos, nome_tabela
else:
    from convert_tabelas import alvos_para_estimar, data_versao, ler_modelos, nome_tabela

RAIZ = Path(__file__).resolve().parents[1]
# Uma semana por ficheiro, por ordem de data (o nome tem a segunda-feira da semana).
FONTES = sorted((RAIZ / "data" / "raw" / "planos").glob("semana_validada_*.json"))
PASTA_DESTINO = RAIZ / "data" / "generated"
REMO = Namespace("http://example.org/remo#")

def calcular_volume_ergo(ergo, alvos_w):
    prescritos_m = 0
    estimados_m = 0.0
    segmentos_sem_distancia = 0

    for segmento in ergo["segmentos"]:
        if "distancia_m" in segmento:
            prescritos_m += segmento["distancia_m"]
            continue

        # Os alvos são por cadência (2025/26) ou por zona (2024/25).
        alvo = segmento.get("cadencia_rpm", segmento.get("zona"))
        watts = alvos_w.get(str(alvo))
        if watts is None or "duracao_s" not in segmento:
            segmentos_sem_distancia += 1
            continue

        estimados_m += segmento["duracao_s"] * (watts / 2.8) ** (1 / 3)

    repeticoes = ergo["repeticoes"] * ergo.get("blocos", 1)  # 26/12/2025: 2 blocos de 8
    return {
        "prescritos_m": prescritos_m * repeticoes,
        "estimados_m": round(estimados_m * repeticoes),
        "segmentos_sem_distancia": segmentos_sem_distancia * repeticoes,
    }


def alvos_do_dia(dados, dia, modelos):
    """Os watts da tabela em vigor no dia, lidos dos YAML (a fonte única das tabelas).

    O JSON do plano traz uma cópia da tabela, transcrita do plano: tem de coincidir com o
    YAML, com «310+» onde o YAML só tem o mínimo. Sem data de tabela (janeiro de 2025, em
    que não se sabe o dia da mudança), o dia fica sem alvos.
    """
    copia = _tabela_do_dia(dados, dia)
    if copia["data"] is None:
        return {}
    versoes = [v for v in ler_versoes(modelos, dados["modelo_id"]) if data_versao(v) == copia["data"]]
    if len(versoes) != 1:
        raise ValueError(f"Não há tabela {dados['modelo_id']} de {copia['data']} nos YAML (plano de {dia['data']}).")
    versao = versoes[0]
    esperado = {chave: str(watts) for chave, watts in versao["alvos"].items()}
    esperado.update({chave: f"{watts}+" for chave, watts in versao.get("alvos_minimos", {}).items()})
    alvos = copia.get("alvos_w_por_cadencia_rpm") or copia["alvos_w_por_zona"]
    na_copia = {chave: str(watts) for chave, watts in alvos.items()}
    if na_copia != esperado:
        raise ValueError(f"A tabela de {copia['data']} no plano de {dia['data']} não coincide com o YAML.")
    return alvos_para_estimar(versao)


def _tabela_do_dia(dados, dia):
    # Uma tabela dentro do dia substitui a da semana (ex.: 22/12/2025).
    return dia.get("tabela_em_vigor", dados["tabela_em_vigor"])


def ler_versoes(modelos, modelo_id):
    if modelo_id not in modelos:
        raise ValueError(f"O modelo {modelo_id} não está em config/modelos.")
    return modelos[modelo_id]["versoes"]


def converter_plano(dados, modelos):
    grafo = Graph()
    grafo.bind("remo", REMO)
    atleta = REMO[dados["atleta"]]
    for dia in dados["dias"]:
        data_planeada = date.fromisoformat(dia["data"])
        plano = REMO[f"plano_{dados['atleta']}_{data_planeada}"]
        prescrito = dia["prescrito"]
        data_tabela = _tabela_do_dia(dados, dia)["data"]
        alvos_w = alvos_do_dia(dados, dia, modelos)
        grafo.add((plano, RDF.type, REMO.PlanoTreino))
        grafo.add((plano, REMO.paraAtleta, atleta))
        grafo.add((plano, REMO.dataPlaneada, Literal(data_planeada)))
        grafo.add((plano, REMO.descricao, Literal(prescrito["descricao"])))
        grafo.add((plano, REMO.fonte, Literal(prescrito["fonte"])))
        if data_tabela is not None:
            grafo.add((plano, REMO.tabelaAlvosPlaneada, nome_tabela(dados["modelo_id"], data_tabela)))

        for campo, propriedade in (
            ("forca_prevista", REMO.forcaPrevista),
            ("ambiguidade_opcao_agua", REMO.notaPlano),
            ("duracao_s", REMO.duracaoPlaneadaS),
            ("intensidade", REMO.intensidadePlaneada),
        ):
            if campo in prescrito:
                grafo.add((plano, propriedade, Literal(prescrito[campo])))
        if prescrito.get("modalidade") == "agua":
            grafo.add((plano, REMO.modalidadePlaneada, REMO.RemoNaAgua))
        # O papel de cada sessão no treino do dia, confirmado pelo atleta (só há na semana de 17/11/2025).
        for registo in dia.get("registos_concept2", []):
            if "papel" in registo:
                sessao = REMO[f"sessao_{registo['concept2_id']}"]
                grafo.add((sessao, REMO.papelNoTreino, Literal(registo["papel"])))

        # Guarda a estrutura explícita do ergo e mantém as restantes opções na descrição.
        ergo = prescrito.get("opcao_ergo", prescrito)
        if "segmentos" not in ergo:
            continue
        opcao = REMO[f"opcao_ergo_{dados['atleta']}_{data_planeada}"]
        grafo.add((plano, REMO.temOpcaoPlaneada, opcao))
        grafo.add((opcao, RDF.type, REMO.OpcaoPlaneada))
        # Segmentos sem opção de ergo num dia de água (ex.: 22/12/2025) são de água.
        if "opcao_ergo" not in prescrito and prescrito.get("modalidade") == "agua":
            grafo.add((opcao, REMO.modalidadePlaneada, REMO.RemoNaAgua))
        else:
            grafo.add((opcao, REMO.modalidadePlaneada, REMO.Ergometro))
        grafo.add((opcao, REMO.repeticoesPlaneadas, Literal(ergo["repeticoes"])))
        if "blocos" in ergo:
            grafo.add((opcao, REMO.blocosPlaneados, Literal(ergo["blocos"])))
        if "descanso_entre_series_s" in ergo:  # o 22/12/2025 não indica descanso
            grafo.add((opcao, REMO.descansoPlaneadoS, Literal(ergo["descanso_entre_series_s"])))
        volume = calcular_volume_ergo(ergo, alvos_w)

        grafo.add((opcao, REMO.volumePrescritoM, Literal(volume["prescritos_m"])))
        grafo.add((opcao, REMO.volumeEstimadoM, Literal(volume["estimados_m"])))
        grafo.add((
            opcao,
            REMO.segmentosSemDistancia,
            Literal(volume["segmentos_sem_distancia"]),
        ))
        grafo.add((opcao, REMO.eAlternativa, Literal("opcao_ergo" in prescrito)))
        for ordem, dados_segmento in enumerate(ergo["segmentos"], start=1):
            segmento = REMO[f"segmento_ergo_{dados['atleta']}_{data_planeada}_{ordem}"]
            grafo.add((opcao, REMO.temSegmentoPlaneado, segmento))
            grafo.add((segmento, RDF.type, REMO.SegmentoPlaneado))
            grafo.add((segmento, REMO.ordemNoTreino, Literal(ordem)))
            # A intensidade «max» de um segmento (24/01/2025) fica só no JSON e na descrição.
            for campo, propriedade in (
                ("distancia_m", REMO.distanciaPlaneadaM),
                ("duracao_s", REMO.duracaoPlaneadaS),
                ("cadencia_rpm", REMO.cadenciaPlaneadaSpm),
                ("zona", REMO.zonaPlaneada),
            ):
                if campo in dados_segmento:
                    grafo.add((segmento, propriedade, Literal(dados_segmento[campo])))
    return grafo


if __name__ == "__main__":
    modelos = ler_modelos()
    for fonte in FONTES:
        dados = json.loads(fonte.read_text(encoding="utf-8"))
        destino = PASTA_DESTINO / f"plano_{dados['semana']['inicio']}.ttl"
        converter_plano(dados, modelos).serialize(destination=destino, format="turtle")
        print(f"Guardado em {destino}")
