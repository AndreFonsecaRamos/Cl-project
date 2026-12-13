"""Prescrição de uma semana de treino com regras da literatura, e verificação de semanas.

Regras (docs/decisoes_prescricao.md, secção «Prescrição semanal»):
- Pelo menos 80% do tempo em base (Z1/Z2): Seiler & Kjerland 2006; Fiskerstrand & Seiler
  2004 (remadores noruegueses); Treff et al. 2017 (remadores de elite, ~93% em Z1).
- Sessões duras: 1 com até 3 sessões por semana, 2 com até 6, 3 com 7 ou mais; nunca em
  dias seguidos.
- Força: 2 sessões, ou 3 com 8 ou mais sessões de remo (Treff et al. 2017: 2–3 por semana).
- Prova a mais de 30 dias: as sessões duras são de limiar; a 30 dias ou menos, de VO2max.
- O número de sessões é o de dias com treino nas 4 semanas anteriores, a dividir por 4.
- As séries vêm do banco (config/banco_series.yaml), tiradas dos planos do clube; os watts
  da tabela de alvos em vigor. Com o atleta mal, baixam-se os watts; doente, só base, mais
  curta, e sem força.
  Nunca se sobe a carga.

Não usa o LLM: corre em qualquer PC.

    python -m src.semana 2026-12-14 --prova 2027-03-01
    python -m src.semana 2026-12-14 --prova 2026-12-30 --sessoes 7 --estado mal
    python -m src.semana --verificar 2025-11-17      # verifica a semana do plano do clube
"""

import argparse
from datetime import date, timedelta
from pathlib import Path

import yaml
from rdflib import Literal, URIRef

from src import consultas

RAIZ = Path(__file__).resolve().parents[1]
BANCO = RAIZ / "config" / "banco_series.yaml"
NIVEIS = yaml.safe_load((RAIZ / "config" / "niveis.yaml").read_text(encoding="utf-8"))
MODELOS = RAIZ / "config" / "modelos"

MINIMO_BASE = 0.80  # parte mínima do tempo em base
DIAS_PROVA_LIMIAR = 30  # prova a mais de 30 dias: limiar; a 30 ou menos: VO2max
AQUECIMENTO_S = 15 * 60  # aquecimento das sessões duras, em base
DESCANSO_BLOCOS_S = 5 * 60  # entre blocos, quando o plano não diz (confirmado pelo atleta, 12/12/2026)
REDUCAO_WATTS = 0.05  # atleta mal: -5% nos watts
REDUCAO_TEMPO = 0.75  # atleta doente: três quartos do volume, só em base
# Taper (Bosquet et al. 2007): 2 semanas, volume 41–60% abaixo e a descer, sem mudar a
# intensidade nem a frequência. Semana com a prova: 40% do volume; a anterior: 60%.
TAPER = {1: 0.40, 2: 0.60}
VOGA_DURA = 22  # nos planos de 2025/26, um segmento a V22 ou mais conta como duro
ZONAS_BASE = {"Z1", "Z2"}
BASE_CURTA_S = 30 * 60  # base curta: véspera da prova, e o que substitui uma sessão dura com o atleta mal
MAXIMO_CONTINUO_S = 90 * 60  # até onde se alonga uma sessão contínua para chegar aos 80%
DIAS = ["Segunda", "Terça", "Quarta", "Quinta", "Sexta", "Sábado", "Domingo"]


# --- Dados do grafo ---------------------------------------------------------------------

def _valor(literal):
    if literal is None:
        return None
    valor = literal.toPython()
    return float(valor) if hasattr(valor, "is_finite") else valor


def _ate_por_modelo():
    """O último dia em que vale a última tabela de cada modelo (campo «ate» dos YAML)."""
    ate = {}
    for ficheiro in MODELOS.glob("*.yaml"):
        modelo = yaml.safe_load(ficheiro.read_text(encoding="utf-8"))
        if modelo.get("ate"):
            ate[modelo["id"]] = date.fromisoformat(str(modelo["ate"]))
    return ate


def tabela_em_vigor(grafo, dia, atleta=consultas.ATLETA):
    """(tabela, modelo, aviso): a tabela mais recente até ao dia, e um aviso se já não valer.

    Uma tabela de que só se sabe o mês conta a partir do mês seguinte (do lado seguro).
    """
    tabelas = []
    for l in consultas.correr(grafo, "tabelas_atleta", atleta=atleta):
        if l.desde is not None:
            desde = l.desde.toPython()
        else:
            ano, mes = (int(x) for x in str(l.mes)[:7].split("-"))
            desde = date(ano + mes // 12, mes % 12 + 1, 1)
        tabelas.append((desde, l.tabela, str(l.modelo).rsplit("modelo_", 1)[-1]))
    validas = sorted((t for t in tabelas if t[0] <= dia), key=lambda t: t[0])
    if not validas:
        return None, None, "Não há nenhuma tabela de alvos deste atleta até esta data."
    desde, tabela, modelo = validas[-1]
    aviso = None
    # Só a última tabela de cada modelo tem fim («ate»): entre épocas, a do treinador
    # anterior já não vale.
    ultima_do_modelo = max(t[0] for t in tabelas if t[2] == modelo)
    ate = _ate_por_modelo().get(modelo)
    if desde == ultima_do_modelo and ate and dia > ate:
        aviso = (f"A última tabela ({desde:%d/%m/%Y}) só valia até {ate:%d/%m/%Y}. Os watts são "
                 "os dela, como referência: pede ao treinador a tabela nova.")
    return tabela, modelo, aviso


def ler_alvos(grafo, tabela):
    """Os watts da tabela, pela voga («20») ou pela zona («Z4»)."""
    alvos = {}
    for l in consultas.correr(grafo, "alvos_tabela", tabela=tabela):
        chave = str(int(l.cadencia.toPython())) if l.cadencia is not None else str(l.zona)
        alvos[chave] = {"watts": _valor(l.watts) if l.watts is not None else _valor(l.minimo),
                        "minimo": l.minimo is not None}
    return alvos


def sessoes_por_semana(grafo, segunda, atleta=consultas.ATLETA):
    """Dias com treino nas 4 semanas antes da segunda, a dividir por 4 (arredondado)."""
    sessoes = consultas.periodo_sessoes(grafo, segunda - timedelta(days=28), segunda - timedelta(days=1), atleta)
    dias = {str(s["data"])[:10] for s in sessoes}
    return round(len(dias) / 4)


# --- Séries e tempos --------------------------------------------------------------------

def alvo(segmento, alvos, fator=1.0):
    """(watts para estimar o tempo, texto do alvo), ou None se a tabela não tiver alvo."""
    for chave in (str(segmento["voga"]) if segmento.get("voga") else None, segmento.get("zona")):
        if chave and chave in alvos:
            a = alvos[chave]
            watts = a["watts"] * fator
            if a.get("faixa"):  # alvos do teste de lactato: uma faixa de watts
                baixo, alto, mmol = a["faixa"]
                if baixo is None:
                    return watts, f"abaixo de {alto * fator:.0f} W, {mmol}"
                if alto is None:
                    return watts, f"acima de {baixo * fator:.0f} W, {mmol}"
                return watts, f"{baixo * fator:.0f}–{alto * fator:.0f} W, {mmol}"
            return watts, f"{watts:.0f} W ou mais" if a["minimo"] else f"{watts:.0f} W"
    zona = segmento.get("zona") or ""
    if zona == "max" and alvos:  # «max»: ao máximo; para estimar o tempo, o alvo mais alto
        watts = max(a["watts"] for a in alvos.values())
        return watts, "ao máximo"
    if zona.endswith("+") and zona[:-1] in alvos:  # «Z3+»: acima da Z3, sem número fixo
        watts = alvos[zona[:-1]]["watts"] * fator
        return watts, f"acima de {zona[:-1]}, mais de {watts:.0f} W"
    return None


def alvos_lactato(w2, w4):
    """Alvos por nível (chaves «N1».. «N5») a partir dos watts a 2 e a 4 mmol/L."""
    f = NIVEIS["lactato_fatores_estimativa"]
    faixas = {1: (None, w2, "< 2 mmol"), 2: (None, w2, "< 2 mmol"),
              3: (w2, w4, "2–4 mmol"), 4: (w4, None, "> 4 mmol"), 5: (w4, None, "> 4 mmol")}
    estimativa = {1: w2 * f[1], 2: w2 * f[2], 3: (w2 + w4) / 2, 4: w4 * f[4], 5: w4 * f[5]}
    return {f"N{n}": {"watts": estimativa[n], "minimo": False, "faixa": faixas[n]} for n in range(1, 6)}


def niveis_do_modelo(modelo):
    """{chave: nível} do modelo de zonas; «lactato» são os níveis N1–N5."""
    if modelo == "lactato":
        return {f"N{n}": n for n in range(1, 6)}
    return {str(k): v for k, v in NIVEIS["modelos"].get(modelo, {}).items()}


def traduzir_segmento(segmento, alvos, modelo):
    """O segmento escrito no alvo da tabela do atleta, pelo nível; None se não houver.

    Se a tabela já tem o alvo do segmento (a mesma voga ou zona), fica como está. Senão, vê o
    nível e a posição dentro do nível no modelo de origem da série, e escolhe o alvo do mesmo
    nível, na mesma posição, no modelo do atleta.
    """
    if segmento.get("zona") == "max" or alvo(segmento, alvos):
        return dict(segmento)
    origem = "voga" if segmento.get("voga") else "zona"
    modelo_origem = NIVEIS["origem_das_series"][origem]
    chave = str(segmento.get("voga") or segmento.get("zona"))
    niveis_origem = niveis_do_modelo(modelo_origem)
    if chave not in niveis_origem:
        return None
    nivel = niveis_origem[chave]
    mesmo_nivel = [k for k, n in niveis_origem.items() if n == nivel]
    posicao = mesmo_nivel.index(chave) / (len(mesmo_nivel) - 1) if len(mesmo_nivel) > 1 else 0.5
    destino = sorted((k for k, n in niveis_do_modelo(modelo).items() if n == nivel and k in alvos),
                     key=lambda k: alvos[k]["watts"])
    if not destino:
        return None
    nova = destino[round(posicao * (len(destino) - 1))]
    traduzido = {k: v for k, v in segmento.items() if k not in ("voga", "zona")}
    if nova.isdigit():
        traduzido["voga"] = int(nova)
    else:
        traduzido["zona"] = nova
    return traduzido


def traduzir_serie(serie, alvos, modelo):
    """A série com os alvos da tabela do atleta, ou None se algum segmento não tiver alvo."""
    if "partes" in serie:
        partes = [traduzir_serie(p, alvos, modelo) for p in serie["partes"]]
        return None if None in partes else {**serie, "partes": partes}
    segmentos = [traduzir_segmento(s, alvos, modelo) for s in serie["segmentos"]]
    if None in segmentos:
        return None
    juntos = []  # dois segmentos seguidos que ficaram com o mesmo alvo passam a um só
    for seg in segmentos:
        anterior = juntos[-1] if juntos else None
        mesmo = anterior and all(anterior.get(k) == seg.get(k) for k in ("voga", "zona", "dura"))
        unidade = next((k for k in ("distancia_m", "duracao_s") if seg.get(k) and anterior and anterior.get(k)), None)
        if mesmo and unidade:
            anterior[unidade] += seg[unidade]
        else:
            juntos.append(dict(seg))
    return {**serie, "segmentos": juntos}


def nivel_do_segmento(segmento, alvos, modelo):
    """O nível (1 a 5) do segmento no modelo de zonas do atleta, ou None."""
    if segmento.get("zona") == "max":
        return 5
    chave = str(segmento.get("voga")) if segmento.get("voga") and str(segmento["voga"]) in alvos else segmento.get("zona")
    return niveis_do_modelo(modelo).get(str(chave))


def rotulo_nivel(segmento, alvos, modelo, escala):
    """O nível do segmento na escala que o atleta escolheu (ex.: «Limiar»), ou None."""
    nivel = nivel_do_segmento(segmento, alvos, modelo)
    return NIVEIS["escalas"][escala][nivel - 1] if nivel else None


def marcar_duros(serie, alvos, modelo):
    """Marca como duros os segmentos de nível 3 ou mais (limiar, VO2max, máximo), também
    dentro de uma sessão de base: assim o tempo em zona bate com o rótulo e com a
    verificação dos planos do clube (VOGA_DURA)."""
    if "partes" in serie:
        return {**serie, "partes": [marcar_duros(p, alvos, modelo) for p in serie["partes"]]}
    segmentos = [dict(s, dura=True) if (nivel_do_segmento(s, alvos, modelo) or 0) >= 3 else s
                 for s in serie["segmentos"]]
    return {**serie, "segmentos": segmentos}


def compativel(serie, alvos):
    if "partes" in serie:
        return all(compativel(p, alvos) for p in serie["partes"])
    return all(alvo(s, alvos) for s in serie["segmentos"])


def duracao_segmento(segmento, watts):
    """Segundos do segmento; pela distância, com a velocidade do Concept2 (W = 2,80 v³)."""
    if segmento.get("duracao_s"):
        return segmento["duracao_s"]
    return segmento["distancia_m"] / (watts / 2.80) ** (1 / 3)


def tempos(serie, alvos, fator=1.0, aquecimento_s=0):
    """(segundos em base, segundos duros) de uma sessão com esta série."""
    if "partes" in serie:  # várias séries seguidas, cada uma com o descanso depois dela
        base, duro = aquecimento_s, 0
        for parte in serie["partes"]:
            b, d = tempos(parte, alvos, fator)
            base, duro = base + b + parte.get("descanso_depois_s", 0), duro + d
        return base, duro
    repeticoes = serie.get("repeticoes", 1) * serie.get("blocos", 1)
    base = aquecimento_s + (repeticoes - 1) * serie.get("descanso_s", 0)
    base += (serie.get("blocos", 1) - 1) * DESCANSO_BLOCOS_S
    duro = 0
    for segmento in serie["segmentos"]:
        watts = alvo(segmento, alvos, fator)[0]
        segundos = duracao_segmento(segmento, watts) * repeticoes
        if segmento.get("dura"):
            duro += segundos
        else:
            base += segundos
    return base, duro


def reduzir_tempo(serie, fator=REDUCAO_TEMPO):
    """Uma parte do volume (por omissão, três quartos): menos repetições, ou mais curta."""
    if "partes" in serie:
        return {**serie, "partes": [reduzir_tempo(p, fator) for p in serie["partes"]]}
    serie = {**serie, "segmentos": [dict(s) for s in serie["segmentos"]]}
    if serie.get("repeticoes", 1) > 1:
        # +0,25 e truncar, e não round(): round(1,5) dá 2 e o volume não descia (2 × … com fator ¾).
        serie["repeticoes"] = max(1, int(serie["repeticoes"] * fator + 0.25))
    else:
        for s in serie["segmentos"]:
            if s.get("duracao_s"):
                s["duracao_s"] = max(300, round(s["duracao_s"] * fator / 300) * 300)
            if s.get("distancia_m"):
                s["distancia_m"] = max(100, round(s["distancia_m"] * fator / 100) * 100)
    return serie


def _tempo(segundos):
    minutos, resto = divmod(round(segundos), 60)
    if not minutos:
        return f"{resto} s"
    return f"{minutos} min {resto} s" if resto else f"{minutos} min"


def texto_serie(serie, alvos, fator=1.0, modelo=None, escala="ut"):
    if "partes" in serie:
        textos = []
        for parte in serie["partes"]:
            texto = texto_serie(parte, alvos, fator, modelo, escala)
            if parte.get("descanso_depois_s"):
                texto += f" ({_tempo(parte['descanso_depois_s'])} de descanso)"
            textos.append(texto)
        return "; depois ".join(textos)
    partes = []
    for s in serie["segmentos"]:
        volume = f"{s['distancia_m']:.0f} m" if s.get("distancia_m") else _tempo(s["duracao_s"])
        if s.get("voga") and str(s["voga"]) in alvos:
            intensidade = f"a V{s['voga']}"
        elif s.get("voga"):
            intensidade = f"a V{s['voga']} em {s.get('zona')}"
        elif s.get("zona") == "max" or modelo == "lactato":
            intensidade = ""
        else:
            intensidade = f"em {s.get('zona')}"
        rotulo = rotulo_nivel(s, alvos, modelo, escala) if modelo else None
        detalhe = f"{rotulo}, {alvo(s, alvos, fator)[1]}" if rotulo else alvo(s, alvos, fator)[1]
        partes.append(f"{volume} {intensidade} ({detalhe})".replace("  ", " "))
    for tamanho in range(1, len(partes) // 2 + 1):  # 500 m + 500 m + 500 m + 500 m -> 2 × (500 m + 500 m)
        if len(partes) % tamanho == 0 and partes == partes[:tamanho] * (len(partes) // tamanho):
            vezes = len(partes) // tamanho
            partes = [f"{vezes} × ({' + '.join(partes[:tamanho])})"] if tamanho > 1 else [f"{vezes} × {partes[0]}"]
            break
    texto = " + ".join(partes)
    if serie.get("repeticoes", 1) > 1:
        simples = len(partes) == 1 and "×" not in partes[0]
        texto = f"{serie['repeticoes']} × {texto}" if simples else f"{serie['repeticoes']} × ({texto})"
    if serie.get("blocos", 1) > 1:
        texto = f"{serie['blocos']} blocos de {texto}"
    if serie.get("descanso_s") and serie.get("repeticoes", 1) * serie.get("blocos", 1) > 1:
        texto += f", {_tempo(serie['descanso_s'])} de descanso"
    return texto


# --- Montar a semana --------------------------------------------------------------------

def n_duras(sessoes):
    return 1 if sessoes <= 3 else 2 if sessoes <= 6 else 3


def n_forca(sessoes):
    return 3 if sessoes >= 8 else 2


def dias_duros(duras):
    return {1: [2], 2: [2, 5], 3: [1, 3, 5]}[duras]


def montar(sessoes, tipo_duro, alvos, estado="bem", rodar=0, modelo=None, escala="ut", dias_prova=None):
    """A semana: lista de sessões {dia, tipo, serie, base_s, duro_s, texto}, e os avisos.

    rodar: por onde começar no banco (a semana do ano), para as semanas variarem.
    """
    banco = yaml.safe_load(BANCO.read_text(encoding="utf-8"))
    fator = 1 - REDUCAO_WATTS if estado in ("mal", "doente") else 1.0
    def traduzidas(series):
        if modelo is None:
            return [s for s in series if compativel(s, alvos)]
        prontas = [t for t in (traduzir_serie(s, alvos, modelo) for s in series) if t and compativel(t, alvos)]
        return [marcar_duros(s, alvos, modelo) for s in prontas]
    base_ok = traduzidas(banco["base"])
    duras_ok = traduzidas(banco[tipo_duro])
    avisos = []
    if not base_ok or not duras_ok:
        raise ValueError(f"O banco não tem séries de base ou de {tipo_duro} com alvos nesta tabela.")

    duras = n_duras(sessoes)
    em_dias_duros = dias_duros(duras)
    livres = [d for d in range(7) if d not in em_dias_duros]
    if sessoes - duras <= len(livres) - 1:
        livres = livres[:-1]  # com poucas sessões, o domingo fica livre
    dias_base = [livres[i % len(livres)] for i in range(sessoes - duras)]

    semana = []
    for i, dia in enumerate(em_dias_duros):
        semana.append({"dia": dia, "tipo": tipo_duro, "serie": duras_ok[(i + rodar) % len(duras_ok)], "aquecimento_s": AQUECIMENTO_S})
    for i, dia in enumerate(dias_base):
        semana.append({"dia": dia, "tipo": "base", "serie": base_ok[(i + rodar) % len(base_ok)], "aquecimento_s": 0})
    if estado == "doente":
        # Doente: sem sessões duras nem força (resposta do atleta a 12/12). As duras passam a
        # base curta, as de base ficam contínuas e com três quartos do tempo.
        continua = next((b for b in base_ok if b.get("repeticoes", 1) == 1 and "partes" not in b), base_ok[0])
        curta = reduzir_tempo(continua, BASE_CURTA_S / max(tempos(continua, alvos, fator)[0], 1))
        for s in semana:
            if s["tipo"] == tipo_duro:
                s.update(tipo="base", serie=curta, aquecimento_s=0)
                continue
            s["serie"] = reduzir_tempo(s["serie"])
            base_s, duro_s = tempos(s["serie"], alvos, fator)
            if duro_s > 0:
                minutos = min(round((base_s + duro_s) / 300) * 5, MAXIMO_CONTINUO_S // 60)
                s["serie"] = {**continua, "segmentos": [dict(continua["segmentos"][0], duracao_s=minutos * 60)]}
        avisos.append("Estavas doente: só base, com três quartos do volume, watts 5% abaixo da tabela e sem "
                      "força. Se a meio da semana já estiveres bem, gera o resto da semana com --estado mal.")
    elif estado == "mal":
        avisos.append("Estavas mal: watts 5% abaixo da tabela.")

    for s in semana:
        s["base_s"], s["duro_s"] = tempos(s["serie"], alvos, fator, s["aquecimento_s"])
    # Atleta mal ou doente: não se acrescenta volume para chegar aos 80% (resposta do atleta a
    # 12/12). Primeiro, as sessões de base com minutos de limiar passam a contínuas com o mesmo
    # tempo; se não chegar, a sessão dura mais pesada passa a base curta (30 min contínuos).
    if estado in ("mal", "doente"):
        continua = next((b for b in base_ok if b.get("repeticoes", 1) == 1 and "partes" not in b), base_ok[0])
        for x in semana:
            if parte_base(semana) >= MINIMO_BASE:
                break
            if x["tipo"] == "base" and x["duro_s"] > 0:
                minutos = min(round((x["base_s"] + x["duro_s"]) / 300) * 5, MAXIMO_CONTINUO_S // 60)
                segmento = dict(continua["segmentos"][0], duracao_s=minutos * 60)
                x["serie"] = {**continua, "segmentos": [segmento]}
                x["base_s"], x["duro_s"] = tempos(x["serie"], alvos, fator)
        curta = reduzir_tempo(continua, BASE_CURTA_S / max(tempos(continua, alvos, fator)[0], 1))
        while parte_base(semana) < MINIMO_BASE and any(x["tipo"] == tipo_duro for x in semana):
            mais_dura = max((x for x in semana if x["tipo"] == tipo_duro), key=lambda x: x["duro_s"])
            mais_dura.update(tipo="base", serie=curta, aquecimento_s=0)
            mais_dura["base_s"], mais_dura["duro_s"] = tempos(curta, alvos, fator)
            avisos.append(f"Para ficar nos 80% em base sem acrescentar volume, a sessão dura de "
                          f"{DIAS[mais_dura['dia']].lower()} passou a base curta.")
    # Abaixo dos 80% em base, alonga as sessões contínuas de base, 10 min de cada vez.
    while parte_base(semana) < MINIMO_BASE:
        continuas = [s for s in semana if s["tipo"] == "base" and "partes" not in s["serie"] and s["serie"].get("repeticoes", 1) == 1
                     and s["serie"]["segmentos"][0].get("duracao_s", MAXIMO_CONTINUO_S) < MAXIMO_CONTINUO_S]
        if not continuas:
            # Sem mais base para alongar: troca a sessão mais dura por uma série mais curta do mesmo tipo.
            mais_dura = max((x for x in semana if x["tipo"] == tipo_duro), key=lambda x: x["duro_s"])
            # Uma série que ainda não esteja na semana, para não repetir a mesma.
            usadas = {x["serie"].get("id") for x in semana if x["tipo"] == tipo_duro and x is not mais_dura}
            livres = [serie for serie in duras_ok if serie.get("id") not in usadas] or duras_ok
            alternativas = sorted(((tempos(serie, alvos, fator, AQUECIMENTO_S), serie) for serie in livres),
                                  key=lambda t: t[0][1])
            (base_s, duro_s), serie = alternativas[0]
            if duro_s >= mais_dura["duro_s"]:
                # Última hipótese: uma sessão de base com séries passa a contínua, para se poder alongar.
                com_series = [x for x in semana if x["tipo"] == "base" and x["serie"].get("repeticoes", 1) > 1]
                continua = next((b for b in base_ok if b.get("repeticoes", 1) == 1 and "partes" not in b), None)
                if not com_series or continua is None:
                    avisos.append("Não consegui chegar aos 80% em base com as séries do banco.")
                    break
                com_series[0].update(serie=continua)
                com_series[0]["base_s"], com_series[0]["duro_s"] = tempos(continua, alvos, fator, 0)
                continue
            mais_dura.update(serie=serie, base_s=base_s, duro_s=duro_s)
            continue
        s = min(continuas, key=lambda x: x["base_s"])
        segmento = dict(s["serie"]["segmentos"][0], duracao_s=s["serie"]["segmentos"][0]["duracao_s"] + 600)
        s["serie"] = {**s["serie"], "segmentos": [segmento], "nome": f"{_tempo(segmento['duracao_s'])} contínuos"}
        s["base_s"], s["duro_s"] = tempos(s["serie"], alvos, fator, 0)

    # Sem força com o atleta doente e nas semanas de taper (atleta, 12/12/2026).
    sem_forca = estado == "doente" or (dias_prova is not None and dias_prova // 7 + 1 in TAPER)
    forca = [] if sem_forca else [d for d in [0, 3, 4, 1, 6, 2, 5] if d not in em_dias_duros][:n_forca(sessoes)]
    for dia in forca:
        semana.append({"dia": dia, "tipo": "forca", "serie": None, "base_s": 0, "duro_s": 0})

    # Taper: nas 2 semanas antes da prova, menos volume com a mesma intensidade e frequência.
    semanas_ate_prova = None if dias_prova is None else dias_prova // 7 + 1
    if semanas_ate_prova in TAPER:
        volume = TAPER[semanas_ate_prova]
        for s in semana:
            if s["tipo"] != "forca":
                s["serie"] = reduzir_tempo(s["serie"], volume)
                s["aquecimento_s"] = min(s["aquecimento_s"], AQUECIMENTO_S)
                s["base_s"], s["duro_s"] = tempos(s["serie"], alvos, fator, s["aquecimento_s"])
        frequencia = "as mesmas sessões até à véspera" if semanas_ate_prova == 1 else "o mesmo número de sessões"
        avisos.append(f"Taper: prova a {dias_prova} dias, {volume:.0%} do volume habitual, com os mesmos watts "
                      f"e {frequencia} (Bosquet et al. 2007), sem força. Na véspera, só base curta.")
        if semanas_ate_prova == 1:
            dia_prova = dias_prova
            continua = next((b for b in base_ok if b.get("repeticoes", 1) == 1 and "partes" not in b), base_ok[0])
            curta = reduzir_tempo(continua, BASE_CURTA_S / max(tempos(continua, alvos, fator)[0], 1))
            mantidas = []
            for s in semana:
                if s["dia"] >= dia_prova:
                    continue  # no dia da prova e depois, nada
                if s["dia"] == dia_prova - 1:
                    if s["tipo"] == "forca":
                        continue  # véspera: sem força
                    if s["tipo"] != "base" or s["duro_s"] > 0:  # véspera: só base curta, contínua
                        s.update(tipo="base", serie=curta, aquecimento_s=0)
                        s["base_s"], s["duro_s"] = tempos(curta, alvos, fator)
                mantidas.append(s)
            semana = mantidas
            semana.append({"dia": dia_prova, "tipo": "prova", "serie": None, "base_s": 0, "duro_s": 0})
    for s in semana:
        if s["tipo"] == "prova":
            s["texto"] = "PROVA"
            continue
        s["texto"] = "Treino de força (como no plano do clube)" if s["tipo"] == "forca" else (
            (f"Aquecimento 15 min em {NIVEIS['escalas'][escala][0]}, depois " if s["aquecimento_s"] else "")
            + texto_serie(s["serie"], alvos, fator, modelo, escala))
    semana.sort(key=lambda s: (s["dia"], s["tipo"] == "forca"))
    return semana, avisos


# --- Verificar --------------------------------------------------------------------------

def parte_base(semana):
    base = sum(s["base_s"] for s in semana)
    duro = sum(s["duro_s"] for s in semana)
    return base / (base + duro) if base + duro else 1.0


def verificar(semana, estado="bem", taper=False):
    """As regras, uma a uma: [(cumpre, texto)]. Doente ou em taper, sem força."""
    # Dia duro: o de uma sessão de limiar ou VO2max (semana gerada) ou, nos planos do clube,
    # um dia com tempo duro. Uns minutos de nível 3 numa sessão de base contam para os 80%,
    # mas não fazem dela um dia duro.
    duras = sorted({s["dia"] for s in semana
                    if s["tipo"] in ("limiar", "vo2") or (s["tipo"] == "remo" and s["duro_s"] > 0)})
    remo = len([s for s in semana if s["tipo"] not in ("forca", "prova")])
    forca = len([s for s in semana if s["tipo"] == "forca"])
    semana_de_prova = any(s["tipo"] == "prova" for s in semana)
    seguidas = [f"{DIAS[a]} e {DIAS[b]}" for a, b in zip(duras, duras[1:]) if b - a == 1]
    pct = parte_base(semana)
    return [
        (pct >= MINIMO_BASE, f"{pct:.0%} do tempo em base (mínimo 80%)"),
        (len(duras) <= n_duras(remo), f"{len(duras)} dia(s) com trabalho duro (máximo {n_duras(remo)} para {remo} sessões de remo)"),
        (not seguidas, "dias duros seguidos: " + ", ".join(seguidas) if seguidas else "sem dias duros seguidos"),
        (forca == 0 if estado == "doente" or taper else 2 <= forca <= 3 or (semana_de_prova and forca <= 3),
         f"{forca} sessão(ões) de força ("
         + ("nenhuma, doente" if estado == "doente" else "nenhuma, taper" if taper
            else "até 3, semana de prova" if semana_de_prova else "2 a 3") + ")"),
    ]


def semana_do_plano(grafo, segunda, atleta=consultas.ATLETA):
    """A semana do plano do clube no grafo, no mesmo formato, e os dias sem estrutura."""
    semana, sem_estrutura = [], []
    for d in range(7):
        dia = segunda + timedelta(days=d)
        linhas = consultas.correr(grafo, "plano_dia", atleta=atleta, dia=Literal(dia))
        if not linhas:
            continue
        p = linhas[0]
        alvos = ler_alvos(grafo, p.tabela) if p.tabela is not None else {}
        if any(l.forca is not None and l.forca.toPython() for l in linhas):
            semana.append({"dia": d, "tipo": "forca", "base_s": 0, "duro_s": 0})
        segmentos = [l for l in linhas if l.ordem is not None]
        if segmentos:
            serie = {
                "repeticoes": int(_valor(segmentos[0].repeticoes) or 1),
                "blocos": int(_valor(segmentos[0].blocos) or 1),
                "descanso_s": _valor(segmentos[0].descanso) or 0,
                "segmentos": [],
            }
            for l in segmentos:
                voga, zona = _valor(l.cadencia), _valor(l.zona)
                serie["segmentos"].append({
                    "duracao_s": _valor(l.duracao_s), "distancia_m": _valor(l.distancia_m),
                    "voga": int(voga) if voga else None, "zona": str(zona) if zona else None,
                    "dura": bool((voga and voga >= VOGA_DURA) or (zona and str(zona) not in ZONAS_BASE)),
                })
            if not compativel(serie, alvos):
                sem_estrutura.append(f"{DIAS[d]} (sem alvos para estimar o tempo)")
                continue
            base, duro = tempos(serie, alvos)
            if duro:
                base += AQUECIMENTO_S  # o plano raramente põe o aquecimento nas séries
            semana.append({"dia": d, "tipo": "remo", "base_s": base, "duro_s": duro})
        elif p.duracao_plano is not None:
            semana.append({"dia": d, "tipo": "remo", "base_s": _valor(p.duracao_plano), "duro_s": 0})
        elif not any(s["dia"] == d for s in semana):
            sem_estrutura.append(f"{DIAS[d]} («{p.descricao}»)")
    return semana, sem_estrutura


# --- Linha de comandos ------------------------------------------------------------------

def _imprimir_verificacao(semana, estado="bem", taper=False):
    for cumpre, texto in verificar(semana, estado, taper):
        print(f"  [{'ok' if cumpre else 'falha'}] {texto}")


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("segunda", type=date.fromisoformat, nargs="?", help="segunda-feira da semana")
    parser.add_argument("--prova", type=date.fromisoformat, help="data da próxima prova")
    parser.add_argument("--sessoes", type=int, help="sessões de remo por semana (por omissão, as do grafo)")
    parser.add_argument("--estado", choices=["bem", "mal", "doente"], default="bem")
    parser.add_argument("--atleta", default="atleta_A", help="o atleta no grafo (por omissão, atleta_A)")
    parser.add_argument("--escala", choices=sorted(NIVEIS["escalas"]), default="ut",
                        help="como ver os níveis: ut (UT2, UT1, Limiar, VO2max, Máximo) ou zonas (Z1–Z5)")
    parser.add_argument("--lactato", metavar="W2,W4",
                        help="watts a 2 e a 4 mmol/L de um teste de lactato; dispensa a tabela")
    parser.add_argument("--verificar", type=date.fromisoformat, metavar="SEGUNDA",
                        help="verificar a semana do plano do clube que começa nesta segunda")
    args = parser.parse_args()
    grafo = consultas.carregar_grafo()
    atleta = URIRef(consultas.REMO + args.atleta)

    if args.verificar:
        segunda = args.verificar - timedelta(days=args.verificar.weekday())
        semana, sem_estrutura = semana_do_plano(grafo, segunda, atleta)
        print(f"Plano do clube, semana de {segunda:%d/%m/%Y}:")
        for s in semana:
            if s["tipo"] != "forca":
                print(f"  {DIAS[s['dia']]}: {_tempo(s['base_s'])} em base, {_tempo(s['duro_s'])} duro")
        if len({s["dia"] for s in semana}) < 5:
            print("  Atenção: esta semana tem poucos dias no grafo; a verificação é parcial.")
        if sem_estrutura:
            print("  Fora da conta (sem séries no grafo): " + "; ".join(sem_estrutura))
        _imprimir_verificacao(semana)
        return

    if args.segunda is None:
        parser.error("indica a segunda-feira da semana, ou --verificar")
    segunda = args.segunda - timedelta(days=args.segunda.weekday())
    if args.prova is None:
        print("Quando é a tua próxima prova? Corre outra vez com --prova AAAA-MM-DD.")
        return
    dias_prova = (args.prova - segunda).days
    if dias_prova < 0:
        print("Essa prova já passou. Quando é a próxima?")
        return
    tipo_duro = "limiar" if dias_prova > DIAS_PROVA_LIMIAR else "vo2"

    sessoes = args.sessoes
    if not sessoes:
        sessoes = sessoes_por_semana(grafo, segunda, atleta)
        if sessoes < 3:
            # O grafo só tem o ergómetro: os treinos na água não contam aqui.
            print(f"No grafo há {sessoes} treino(s) por semana nas 4 semanas antes (só ergómetro). "
                  "Quantas sessões de remo fazes por semana? Corre outra vez com --sessoes N.")
            return
    sessoes = min(max(sessoes, 3), 10)

    if args.lactato:
        w2, w4 = (float(x) for x in args.lactato.split(","))
        if not 0 < w2 < w4:
            parser.error("--lactato: os watts a 2 mmol têm de ser menores do que os a 4 mmol")
        alvos, modelo, aviso = alvos_lactato(w2, w4), "lactato", None
        origem_alvos = f"teste de lactato ({w2:.0f} W a 2 mmol, {w4:.0f} W a 4 mmol)"
    else:
        tabela, modelo, aviso = tabela_em_vigor(grafo, segunda, atleta)
        if tabela is None:
            print(aviso + " Indica os watts de um teste de lactato com --lactato W2,W4.")
            return
        if modelo not in NIVEIS["modelos"]:
            print(f"O modelo de zonas «{modelo}» não está em config/niveis.yaml: diz a que nível pertence cada alvo.")
            return
        alvos = ler_alvos(grafo, tabela)
        origem_alvos = str(tabela).rsplit("#", 1)[-1]
    semana, avisos = montar(sessoes, tipo_duro, alvos, args.estado, rodar=segunda.isocalendar()[1],
                            modelo=modelo, escala=args.escala, dias_prova=dias_prova)

    print(f"Semana de {segunda:%d/%m/%Y}: {sessoes} sessões de remo, prova a {dias_prova} dias, "
          f"sessões duras de {'limiar' if tipo_duro == 'limiar' else 'VO2max'}.")
    print(f"Alvos: {origem_alvos}")
    for d in range(7):
        do_dia = [s for s in semana if s["dia"] == d]
        textos = [s["texto"] for s in do_dia] or ["Livre"]
        print(f"  {DIAS[d]}: " + " | ".join(textos))
    for a in avisos + ([aviso] if aviso else []):
        print(f"- {a}")
    print("Verificação:")
    _imprimir_verificacao(semana, args.estado, taper=dias_prova // 7 + 1 in TAPER)


if __name__ == "__main__":
    main()
