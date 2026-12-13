import json
from pathlib import Path
from rdflib import Graph, Namespace, Literal
from rdflib.namespace import RDF
from datetime import timezone
from decimal import Decimal
from zoneinfo import ZoneInfo

if __package__:
    from .convert_tabelas import ler_modelos, tabela_aplicada
    from .remadas import potencia_por_fc, variacoes_intervalos
    from .sessoes_concept2 import fc_media, fc_resumo, fim, inicio_estimado
else:
    from convert_tabelas import ler_modelos, tabela_aplicada
    from remadas import potencia_por_fc, variacoes_intervalos
    from sessoes_concept2 import fc_media, fc_resumo, fim, inicio_estimado

raiz = Path(__file__).resolve().parents[1]
ficheiro = raiz / "data" / "raw" / "concept2" / "sessoes.json"


texto = ficheiro.read_text(encoding="utf-8")
sessoes = json.loads(texto)

remo = Namespace("http://example.org/remo#")
sosa = Namespace("http://www.w3.org/ns/sosa/")
LISBOA = ZoneInfo("Europe/Lisbon")

grafo = Graph()
grafo.bind("remo", remo)
modelos = ler_modelos()


for registo in sessoes:
    # regista no ttl o id da sessão
    sessao = remo[f"sessao_{registo['id']}"]
    # regista no ttl a observação da distância percorrida
    observacao = remo[f"distancia_{registo['id']}"]
    #regista a observação da duração da sessão
    grafo.add((sessao, RDF.type, remo.Sessao))
    grafo.add((observacao, RDF.type, sosa.Observation))
    grafo.add((observacao, sosa.hasFeatureOfInterest, sessao))
    grafo.add((observacao, sosa.observedProperty, remo.distancia))
    grafo.add((observacao, sosa.hasSimpleResult, Literal(registo["distance"])))
    # FC da sessão: o resumo do Concept2 fica sempre em fcResumoConcept2. A fcMedia é o
    # resumo nas sessões contínuas e a média das séries nas sessões com séries, com a cobertura.
    fc_sessao, cobertura_fc = fc_media(registo)
    for prefixo, propriedade, valor in (
        ("fc_resumo", remo.fcResumoConcept2, fc_resumo(registo)),
        ("fc", remo.fcMedia, fc_sessao),
        ("cobertura_fc", remo.coberturaFcPct, cobertura_fc),
    ):
        if valor is None:
            continue
        observacao_fc = remo[f"{prefixo}_{registo['id']}"]
        grafo.add((observacao_fc, RDF.type, sosa.Observation))
        grafo.add((observacao_fc, sosa.hasFeatureOfInterest, sessao))
        grafo.add((observacao_fc, sosa.observedProperty, propriedade))
        grafo.add((observacao_fc, sosa.hasSimpleResult, Literal(valor)))
    #regista voga media da sessão
    voga_media = registo.get("stroke_rate")
    if voga_media is not None and voga_media > 0:
        observacao_voga = remo[f"voga_{registo['id']}"]
        grafo.add((observacao_voga, RDF.type, sosa.Observation))
        grafo.add((observacao_voga, sosa.hasFeatureOfInterest, sessao))
        grafo.add((observacao_voga, sosa.observedProperty, remo.cadenciaMedia))
        grafo.add((observacao_voga, sosa.hasSimpleResult, Literal(voga_media)))
    # regista o fim da sessão (a hora que o Concept2 dá) e o início estimado
    if registo.get("date_utc"):
        inicio = inicio_estimado(registo)
        grafo.add((sessao, remo.dataFim, Literal(fim(registo).astimezone(timezone.utc))))
        grafo.add((sessao, remo.dataInicio, Literal(inicio.astimezone(timezone.utc))))
        # tabela de alvos em vigor no dia (de Lisboa) em que a sessão começou, se for certo qual é
        tabela = tabela_aplicada(modelos, inicio.astimezone(LISBOA).date())
        if tabela is not None:
            grafo.add((sessao, remo.tabelaAplicada, tabela))
    # regista a modalidade da sessão
    if registo["type"] == "rower":
        grafo.add((sessao, remo.modalidade, remo.Ergometro))
    # regista o atleta que realizou a sessão
    grafo.add((sessao, remo.realizadaPor, remo.atleta_A))
    #regista o tipo de sessão
    tipo_treino = registo.get("workout_type")
    if tipo_treino == "JustRow":
        grafo.add((sessao, RDF.type, remo.SessaoContinua))
    elif tipo_treino == "FixedDistanceInterval":
        grafo.add((sessao, RDF.type, remo.SessaoIntervalos))
    elif tipo_treino == "FixedTimeInterval":
        grafo.add((sessao, RDF.type, remo.SessaoIntervalos))
    # a superclasse fica escrita porque o rdflib não a deduz
    elif tipo_treino == "FixedTimeSplits":
        grafo.add((sessao, RDF.type, remo.SessaoContinua))
        grafo.add((sessao, RDF.type, remo.SessaoTempoFixo))
    elif tipo_treino == "FixedDistanceSplits":
        grafo.add((sessao, RDF.type, remo.SessaoContinua))
        grafo.add((sessao, RDF.type, remo.SessaoDistanciaFixa))
    # regista a observação da duração da sessão
    observacao_duracao = remo[f"duracao_{registo['id']}"]
    duracao_segundos = Decimal(registo["time"]) / 10
    #regista o tempo de intervalo
    descanso = registo.get("rest_time")
    if descanso is not None:
        observacao_descanso = remo[f"descanso_{registo['id']}"]
        descanso_segundos = Decimal(descanso) / 10
        grafo.add((observacao_descanso, RDF.type,sosa.Observation))
        grafo.add((observacao_descanso, sosa.hasFeatureOfInterest, sessao))
        grafo.add((observacao_descanso, sosa.observedProperty, remo.tempoDescansoS))
        grafo.add((observacao_descanso, sosa.hasSimpleResult, Literal(descanso_segundos)))
    # regista a distância de descanso, o número de remadas, o drag factor e as calorias
    for campo, propriedade in (
        ("rest_distance", remo.distanciaDescansoM),
        ("stroke_count", remo.numeroRemadas),
        ("drag_factor", remo.dragFactor),
        ("calories_total", remo.caloriasTotais),
    ):
        valor = registo.get(campo)
        if valor is None:
            continue
        observacao_metrica = remo[f"{campo}_{registo['id']}"]
        grafo.add((observacao_metrica, RDF.type, sosa.Observation))
        grafo.add((observacao_metrica, sosa.hasFeatureOfInterest, sessao))
        grafo.add((observacao_metrica, sosa.observedProperty, propriedade))
        grafo.add((observacao_metrica, sosa.hasSimpleResult, Literal(valor)))
    # regista a observação da duração da sessão
    grafo.add((observacao_duracao, RDF.type, sosa.Observation))
    grafo.add((observacao_duracao, sosa.hasFeatureOfInterest, sessao))
    grafo.add((observacao_duracao, sosa.observedProperty, remo.duracaoAtivaS))
    grafo.add((observacao_duracao, sosa.hasSimpleResult, Literal(duracao_segundos)))

    #regista os intervalos do treino
    treino = registo.get("workout") or {}
    intervalos = treino.get("intervals") or []
    ficheiro_remadas = ficheiro.with_name(f"remadas_{registo['id']}.csv")
    variacoes_por_intervalo = variacoes_intervalos(ficheiro_remadas, intervalos)
    for ordem, dados_intervalo in enumerate(intervalos, start=1):
        intervalo = remo[f"intervalo_{registo['id']}_{ordem}"]
        grafo.add((intervalo, RDF.type, remo.Intervalo))
        grafo.add((sessao, remo.temIntervalo, intervalo))
        grafo.add((intervalo, remo.ordemNoTreino, Literal(ordem)))
        #ve o tempo de descanso do intervalo
        descanso_intervalo = dados_intervalo.get("rest_time")
        if descanso_intervalo is not None:
            observacao_descanso = remo[f"descanso_intervalo_{registo['id']}_{ordem}"]
            descanso_segundos = Decimal(descanso_intervalo) / 10
            grafo.add((observacao_descanso, RDF.type,sosa.Observation))
            grafo.add((observacao_descanso, sosa.hasFeatureOfInterest, intervalo))
            grafo.add((observacao_descanso, sosa.observedProperty, remo.tempoDescansoS))
            grafo.add((observacao_descanso, sosa.hasSimpleResult, Literal(descanso_segundos)))
        #ve a distancia dos intevalos
        distancia_intervalo = remo[f"distancia_intervalo_{registo['id']}_{ordem}"]
        grafo.add((distancia_intervalo, RDF.type, sosa.Observation))
        grafo.add((distancia_intervalo, sosa.hasFeatureOfInterest, intervalo))
        grafo.add((distancia_intervalo, sosa.observedProperty, remo.distancia))
        grafo.add((distancia_intervalo, sosa.hasSimpleResult, Literal(dados_intervalo["distance"])))
        #ve o tempo que demorei em cada serie
        duracao_intervalo = remo[f"duracao_intervalo_{registo['id']}_{ordem}"]
        duracao_ativa_segundos = Decimal(dados_intervalo["time"]) / 10
        grafo.add((duracao_intervalo, RDF.type, sosa.Observation))
        grafo.add((duracao_intervalo, sosa.hasFeatureOfInterest, intervalo))
        grafo.add((duracao_intervalo, sosa.observedProperty, remo.duracaoAtivaS))
        grafo.add((duracao_intervalo, sosa.hasSimpleResult, Literal(duracao_ativa_segundos)))
        #regista a voga media da serie
        cadencia = dados_intervalo.get("stroke_rate")
        if cadencia is not None:
            cadencia_intervalo = remo[f"cadencia_intervalo_{registo['id']}_{ordem}"]
            grafo.add((cadencia_intervalo, RDF.type, sosa.Observation))
            grafo.add((cadencia_intervalo, sosa.hasFeatureOfInterest, intervalo))
            grafo.add((cadencia_intervalo, sosa.observedProperty, remo.cadenciaMedia))
            grafo.add((cadencia_intervalo, sosa.hasSimpleResult, Literal(cadencia)))

        # Regista a frequência cardíaca do intervalo quando há leitura.
        fc_intervalo = dados_intervalo.get("heart_rate") or {}
        for campo, propriedade, prefixo in (
            ("average", remo.fcMedia, "fc"),
            ("min", remo.fcMin, "fc_min"),
            ("max", remo.fcMax, "fc_max"),
        ):
            valor_fc = fc_intervalo.get(campo)
            if valor_fc is None or valor_fc <= 0:
                continue
            observacao_fc_intervalo = remo[f"{prefixo}_intervalo_{registo['id']}_{ordem}"]
            grafo.add((observacao_fc_intervalo, RDF.type, sosa.Observation))
            grafo.add((observacao_fc_intervalo, sosa.hasFeatureOfInterest, intervalo))
            grafo.add((observacao_fc_intervalo, sosa.observedProperty, propriedade))
            grafo.add((observacao_fc_intervalo, sosa.hasSimpleResult, Literal(valor_fc)))

        variacao_fc, variacao_potencia = variacoes_por_intervalo.get(ordem, (None, None))
        for prefixo, propriedade, variacao in (
            ("variacao_fc", remo.variacaoFcEntreTercosBpm, variacao_fc),
            ("variacao_potencia", remo.variacaoPotenciaEntreTercosW, variacao_potencia),
        ):
            if variacao is None:
                continue
            observacao_variacao = remo[f"{prefixo}_intervalo_{registo['id']}_{ordem}"]
            grafo.add((observacao_variacao, RDF.type, sosa.Observation))
            grafo.add((observacao_variacao, sosa.hasFeatureOfInterest, intervalo))
            grafo.add((observacao_variacao, sosa.observedProperty, propriedade))
            grafo.add((observacao_variacao, sosa.hasSimpleResult, Literal(variacao)))

    # ve os parciais que a concept manda
    for ordem, dados_parcial in enumerate(treino.get("splits") or [], start=1):
        parcial = remo[f"parcial_{registo['id']}_{ordem}"]
        grafo.add((parcial, RDF.type, remo.Parcial))
        grafo.add((sessao, remo.temParcial, parcial))
        grafo.add((parcial, remo.ordemNoTreino, Literal(ordem)))
        distancia_m = dados_parcial["distance"]
        observacao_distancia = remo[f"distancia_parcial_{registo['id']}_{ordem}"]
        grafo.add((observacao_distancia, RDF.type, sosa.Observation))
        grafo.add((observacao_distancia, sosa.hasFeatureOfInterest, parcial))
        grafo.add((observacao_distancia, sosa.observedProperty, remo.distancia))
        grafo.add((observacao_distancia, sosa.hasSimpleResult, Literal(distancia_m)))
        # ve o tempo que demorei em cada parcial
        duracao_parcial = remo[f"duracao_parcial_{registo['id']}_{ordem}"]
        duracao_parcial_segundos = Decimal(dados_parcial["time"]) / 10
        grafo.add((duracao_parcial, RDF.type, sosa.Observation))
        grafo.add((duracao_parcial, sosa.hasFeatureOfInterest, parcial))
        grafo.add((duracao_parcial, sosa.observedProperty, remo.duracaoAtivaS))
        grafo.add((duracao_parcial, sosa.hasSimpleResult, Literal(duracao_parcial_segundos)))
        #ve o cadencia media de cada parcial
        cadencia_parcial = dados_parcial.get("stroke_rate")
        if cadencia_parcial is not None and cadencia_parcial > 0:
            observacao_cadencia = remo[f"cadencia_parcial_{registo['id']}_{ordem}"]
            grafo.add((observacao_cadencia, RDF.type, sosa.Observation))
            grafo.add((observacao_cadencia, sosa.hasFeatureOfInterest, parcial))
            grafo.add((observacao_cadencia, sosa.observedProperty, remo.cadenciaMedia))
            grafo.add((observacao_cadencia, sosa.hasSimpleResult, Literal(cadencia_parcial)))
        fc_parcial = dados_parcial.get("heart_rate") or {}
        fc_media_parcial = fc_parcial.get("average")
        if fc_media_parcial is not None and fc_media_parcial > 0:
            observacao_fc = remo[f"fc_parcial_{registo['id']}_{ordem}"]
            grafo.add((observacao_fc, RDF.type, sosa.Observation))
            grafo.add((observacao_fc, sosa.hasFeatureOfInterest, parcial))
            grafo.add((observacao_fc, sosa.observedProperty, remo.fcMedia))
            grafo.add((observacao_fc, sosa.hasSimpleResult, Literal(fc_media_parcial)))


# regista as métricas dos blocos contínuos escolhidos no ficheiro de configuração
config_blocos = raiz / "config" / "blocos_continuos.json"
blocos = json.loads(config_blocos.read_text(encoding="utf-8"))
sessoes_por_id = {registo["id"]: registo for registo in sessoes}
for bloco in blocos:
    identificador = bloco["sessao"]
    inicio_s = bloco["inicio_s"]
    fim_s = bloco["fim_s"]
    registo_bloco = sessoes_por_id.get(identificador)
    if registo_bloco is None:
        raise ValueError(f"Sessão {identificador} da configuração não encontrada.")
    if (registo_bloco.get("workout") or {}).get("intervals"):
        raise ValueError(f"A sessão {identificador} da configuração tem intervalos.")
    if fim_s * 10 > registo_bloco["time"]:
        raise ValueError(f"O bloco da sessão {identificador} excede a duração da sessão.")

    caminho_remadas = ficheiro.with_name(f"remadas_{identificador}.csv")
    metricas = potencia_por_fc(caminho_remadas, inicio_s, fim_s)
    sufixo = f"{identificador}_{inicio_s}_{fim_s}"
    bloco_rdf = remo[f"bloco_continuo_{sufixo}"]
    grafo.add((bloco_rdf, RDF.type, remo.BlocoContinuo))
    grafo.add((remo[f"sessao_{identificador}"], remo.temBlocoContinuo, bloco_rdf))
    grafo.add((bloco_rdf, remo.inicioBlocoS, Literal(inicio_s)))
    grafo.add((bloco_rdf, remo.fimBlocoS, Literal(fim_s)))
    for campo, propriedade in (
        ("potencia_media_w", remo.potenciaMediaW),
        ("fc_media_bpm", remo.fcMedia),
        ("watts_por_bpm", remo.potenciaPorFc),
        ("cobertura_percentual", remo.coberturaPotenciaFcPct),
    ):
        valor = metricas[campo]
        if valor is None:
            continue
        observacao_bloco = remo[f"bloco_{campo}_{sufixo}"]
        grafo.add((observacao_bloco, RDF.type, sosa.Observation))
        grafo.add((observacao_bloco, sosa.hasFeatureOfInterest, bloco_rdf))
        grafo.add((observacao_bloco, sosa.observedProperty, propriedade))
        grafo.add((observacao_bloco, sosa.hasSimpleResult, Literal(valor)))


saida = raiz / "data" / "generated" / "sessoes.ttl"
grafo.serialize(destination=saida, format="turtle")
print(f"Guardado em {saida}")
