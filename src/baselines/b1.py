"""Baseline B1: o mesmo LLM, sem KG.

Lê a exportação do Concept2 (sessoes.json) e cola no prompt uma tabela com
todas as sessões. Usa os mesmos campos que o treinador obtém do KG, para a
única diferença ser o acesso aos dados. Responde numa só chamada.

Exceção, decidida a 9/12/2026: nas perguntas não leva as séries (a periodo_intervalos
do treinador). A tabela das séries tem ~9 000 tokens e o prompt, com ~14 600 sem ela,
passava dos 16 384 do contexto. É o limite de pôr os dados todos no prompt, e fica no
relatório. Nos relatos leva-as, porque só recebe o dia e os 90 dias anteriores.

    python -m src.baselines.b1 "Quantos metros remei de 17 a 23 de novembro de 2025?"
"""

import argparse
import json
import time
from datetime import date, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

from src import llm
from src.baselines import relato
from src.consultas import ESTADO_PLANO, semana_passada
from src.convert_plano import FONTES as PLANOS, alvos_do_dia, calcular_volume_ergo
from src.convert_tabelas import ler_modelos
from src.sessoes_concept2 import fc_media, fim, inicio_estimado

RAIZ = Path(__file__).resolve().parents[2]
PROMPT = RAIZ / "prompts" / "b1.md"
DADOS = RAIZ / "data" / "raw" / "concept2" / "sessoes.json"
LISBOA = ZoneInfo("Europe/Lisbon")
JANELA_RELATO_DIAS = 90  # como a referência do nosso classificador de conflitos
# Nas perguntas, a tabela de sessões com as colunas novas e as séries dos últimos 90 dias passam dos
# 16 384 tokens dos outros sistemas (17 800 a 22 300, medidos no Ollama): a B1 usa uma janela maior.
CONTEXTO_PERGUNTAS = 32768


class B1:
    nome = "b1"

    def __init__(self, hoje=None):
        sessoes = _ler_sessoes()
        self.sessoes = sessoes
        hoje = hoje or date.today()
        inicio_semana_passada, fim_semana_passada = semana_passada(hoje)
        # Nas perguntas, os mesmos dados que o treinador alcança: as sessões com calorias, drag factor e
        # remadas (a consulta livre lá chega) e as séries como a consulta periodo_intervalos as devolve,
        # dos JANELA_RELATO_DIAS antes de hoje, como nos relatos.
        desde = (hoje - timedelta(days=JANELA_RELATO_DIAS)).isoformat()
        series = [s for s in series_do_grafo() if desde <= s["data"][:10] <= hoje.isoformat()]
        self.tabela = (_tabela(sessoes, extras=True)
                       + f"\n\nTabela de séries de {desde} a {hoje.isoformat()} (separador ;):\n"
                       + _tabela_series_grafo(series))
        # O mesmo que a consulta periodo_plano devolve ao treinador para as semanas do plano.
        self.plano = json.dumps(
            {"volume_planeado_total_m": None, "estado_volume_planeado": ESTADO_PLANO, "dias": _ler_plano()},
            ensure_ascii=False,
        )
        self.prompt = PROMPT.read_text(encoding="utf-8").format(
            hoje=hoje.isoformat(),
            sessoes=len(sessoes),
            primeira=sessoes[0]["data"][:10],
            ultima=sessoes[-1]["data"][:10],
            inicio_semana_passada=inicio_semana_passada.isoformat(),
            fim_semana_passada=fim_semana_passada.isoformat(),
            tabela=self.tabela,
            plano=self.plano,
        )

    def responder(self, pergunta):
        inicio = time.perf_counter()
        conversa = [
            {"role": "system", "content": self.prompt},
            {"role": "user", "content": pergunta},
        ]
        mensagem = llm.conversar(conversa, contexto=CONTEXTO_PERGUNTAS)
        return {
            "texto": mensagem.get("content", "").strip(),
            "evidencias": [],
            "chamadas_llm": 1,
            "segundos": round(time.perf_counter() - inicio, 1),
            "erro": None,
        }

    def classificar_relato(self, data, texto, afirmacoes=None):
        """Classifica o relato de um dia com os dados que o nosso classificador usa (src/conflitos.py):
        as sessões e as séries do dia e dos 90 dias anteriores, os aquecimentos confirmados e o
        plano do dia. Com a tabela inteira, o prompt não cabia no contexto."""
        inicio = (data - timedelta(days=JANELA_RELATO_DIAS)).isoformat()
        fim = data.isoformat()
        sessoes = [s for s in self.sessoes if inicio <= s["data"][:10] <= fim]
        series = [s for s in _ler_series() if inicio <= s["data"][:10] <= fim]
        # Com a estrutura das séries, como o classificador a recebe (consulta plano_dia).
        estruturas = _ler_estrutura_planos()
        plano = [{**dia, "estrutura": estruturas.get(dia["data"])} for dia in _ler_plano() if dia["data"] == fim]
        dados = (
            f"Tabela de sessões de {inicio} a {fim} (separador ;):\n{_tabela(sessoes)}\n\n"
            f"Tabela de séries de {inicio} a {fim} (separador ;):\n{_tabela_series(series)}\n\n"
            f"{texto_aquecimentos()}\n\n"
            f"Plano de treino do dia:\n{json.dumps(plano, ensure_ascii=False) if plano else 'Sem plano para este dia.'}"
        )
        return relato.classificar(dados, data, texto, afirmacoes)


def _ler_sessoes():
    registos = json.loads(DADOS.read_text(encoding="utf-8"))
    sessoes = []
    for r in sorted(registos, key=inicio_estimado):
        segundos = r["time"] / 10  # o Concept2 guarda décimos de segundo
        segundos_por_metro = segundos / r["distance"]
        sessoes.append({
            "sessao": r["id"],
            # Hora de Lisboa, como no KG (uma sessão foi registada com o fuso de Madrid).
            # O Concept2 dá a hora do fim; o início é estimado, como no conversor do grafo.
            "data": inicio_estimado(r).astimezone(LISBOA).strftime("%Y-%m-%d %H:%M"),
            "fim": fim(r).astimezone(LISBOA).strftime("%Y-%m-%d %H:%M"),
            "distancia_m": r["distance"],
            "duracao": _tempo(segundos),
            "ritmo": _tempo(500 * segundos_por_metro),
            "potencia_w": round(2.8 / segundos_por_metro ** 3, 1),
            # Como no conversor do grafo: nas sessões com séries, a média das séries.
            "fc_media_bpm": fc_media(r)[0],
            "cadencia_spm": _positivo(r.get("stroke_rate")),
            "calorias": r.get("calories_total"),
            "drag_factor": r.get("drag_factor"),
            "remadas": r.get("stroke_count"),
        })
    return sessoes


_SERIES_DO_GRAFO = None


def series_do_grafo():
    """As séries de todas as sessões, tal como a consulta periodo_intervalos as devolve ao treinador."""
    global _SERIES_DO_GRAFO
    if _SERIES_DO_GRAFO is None:
        from src import consultas
        grafo = consultas.carregar_grafo()
        _SERIES_DO_GRAFO = consultas.periodo_intervalos(grafo, date(2000, 1, 1), date(2100, 1, 1))
    return _SERIES_DO_GRAFO


def _ler_series():
    """As séries de todas as sessões, com os valores que o grafo tem (src/convert.py)."""
    registos = json.loads(DADOS.read_text(encoding="utf-8"))
    series = []
    for r in sorted(registos, key=inicio_estimado):
        intervalos = (r.get("workout") or {}).get("intervals") or []
        for ordem, intervalo in enumerate(intervalos, start=1):
            if not intervalo["distance"]:
                continue
            segundos = intervalo["time"] / 10
            segundos_por_metro = segundos / intervalo["distance"]
            fc = intervalo.get("heart_rate") or {}
            series.append({
                "sessao": r["id"],
                "serie": ordem,
                "data": inicio_estimado(r).astimezone(LISBOA).strftime("%Y-%m-%d %H:%M"),
                "distancia_m": intervalo["distance"],
                "duracao": _tempo(segundos),
                "ritmo": _tempo(500 * segundos_por_metro),
                "potencia_w": round(2.8 / segundos_por_metro ** 3, 1),
                "fc_media_bpm": _positivo(fc.get("average")),
                "fc_max_bpm": _positivo(fc.get("max")),
                "cadencia_spm": _positivo(intervalo.get("stroke_rate")),
            })
    return series


def _ler_estrutura_planos():
    """A estrutura de cada dia do plano, dos mesmos JSON que dão o grafo: as séries de ergo
    (repetições, blocos, descanso e segmentos, com distância, duração, voga e zona) e a força."""
    estruturas = {}
    for plano in PLANOS:
        for dia in json.loads(plano.read_text(encoding="utf-8"))["dias"]:
            prescrito = dia["prescrito"]
            ergo = prescrito.get("opcao_ergo", prescrito)
            estrutura = {"forca_prevista": prescrito.get("forca_prevista", False)}
            if "segmentos" in ergo:
                estrutura.update({
                    "series_ergo": ergo["repeticoes"],
                    "blocos": ergo.get("blocos", 1),
                    "descanso_entre_series_s": ergo.get("descanso_entre_series_s"),
                    "segmentos": [
                        {campo: segmento[campo] for campo in ("distancia_m", "duracao_s", "cadencia_rpm", "zona")
                         if campo in segmento}
                        for segmento in ergo["segmentos"]
                    ],
                })
            estruturas[dia["data"]] = estrutura
    return estruturas


def _ler_aquecimentos():
    """As sessões que o atleta confirmou serem aquecimento, dos mesmos JSON que dão o
    papelNoTreino do grafo."""
    aquecimentos = []
    for plano in PLANOS:
        for dia in json.loads(plano.read_text(encoding="utf-8"))["dias"]:
            for registo in dia.get("registos_concept2", []):
                if registo.get("papel") == "aquecimento":
                    aquecimentos.append(registo["concept2_id"])
    return aquecimentos


def texto_aquecimentos():
    sessoes = ", ".join(str(s) for s in _ler_aquecimentos())
    return f"Sessões que o atleta confirmou serem aquecimento: {sessoes}."


def _ler_plano():
    """Os dias do plano, lidos dos mesmos JSON que o conversor põe no grafo, com os campos
    da consulta periodo_plano.
    Ficam de fora as sessões associadas a cada dia e a confirmação do atleta."""
    dias = []
    modelos = ler_modelos()
    for plano in PLANOS:
        dados = json.loads(plano.read_text(encoding="utf-8"))
        for dia in dados["dias"]:
            prescrito = dia["prescrito"]
            ergo = prescrito.get("opcao_ergo", prescrito)
            volume_ergo = None
            if "segmentos" in ergo:
                # Como no conversor: os watts da tabela em vigor no dia, lidos dos YAML.
                volume = calcular_volume_ergo(ergo, alvos_do_dia(dados, dia, modelos))
                volume_ergo = {
                    "prescritos_m": volume["prescritos_m"],
                    "estimados_m": volume["estimados_m"],
                    "segmentos_sem_distancia": volume["segmentos_sem_distancia"],
                    "alternativa": "opcao_ergo" in prescrito,
                }
            dias.append({
                "data": dia["data"],
                "descricao": prescrito["descricao"],
                "fonte": prescrito["fonte"],
                "nota": prescrito.get("ambiguidade_opcao_agua"),
                "volume_ergo": volume_ergo,
            })
    return dias


def _positivo(valor):
    return valor if valor is not None and valor > 0 else None


def _tabela(sessoes, extras=False):
    """Tabela das sessões. extras: também calorias, drag factor e remadas (nas perguntas)."""
    cabecalho = "sessao;data;fim;distancia_m;duracao;ritmo_500m;potencia_w;fc_media_bpm;cadencia_spm"
    linhas = [cabecalho + (";calorias;drag_factor;remadas" if extras else "")]
    for s in sessoes:
        fc = "" if s["fc_media_bpm"] is None else s["fc_media_bpm"]
        cadencia = "" if s["cadencia_spm"] is None else s["cadencia_spm"]
        linha = f"{s['sessao']};{s['data']};{s['fim']};{s['distancia_m']};{s['duracao']};{s['ritmo']};{s['potencia_w']};{fc};{cadencia}"
        if extras:
            linha += ";" + ";".join("" if s[c] is None else str(s[c]) for c in ("calorias", "drag_factor", "remadas"))
        linhas.append(linha)
    return "\n".join(linhas)


CAMPOS_SERIE = ["sessao", "data", "intervalo", "distancia_m", "duracao_s", "ritmo", "potencia_w", "cadencia_spm",
                "fc_media_bpm", "fc_min_bpm", "fc_max_bpm", "variacao_fc_bpm", "variacao_potencia_w"]


def _tabela_series_grafo(series):
    """As séries como a consulta periodo_intervalos as devolve ao treinador, numa tabela."""
    linhas = [";".join(CAMPOS_SERIE)]
    for s in series:
        linhas.append(";".join("" if s.get(c) is None else str(s[c]) for c in CAMPOS_SERIE))
    return "\n".join(linhas)


def _tabela_series(series):
    linhas = ["sessao;serie;data;distancia_m;duracao;ritmo_500m;potencia_w;fc_media_bpm;fc_max_bpm;cadencia_spm"]
    for s in series:
        valores = [s["sessao"], s["serie"], s["data"], s["distancia_m"], s["duracao"], s["ritmo"], s["potencia_w"],
                   s["fc_media_bpm"], s["fc_max_bpm"], s["cadencia_spm"]]
        linhas.append(";".join("" if v is None else str(v) for v in valores))
    return "\n".join(linhas)


def _tempo(segundos):
    """124.82 -> '2:04.8'; 15147.4 -> '4:12:27.4'."""
    segundos = round(float(segundos), 1)
    minutos, resto = divmod(segundos, 60)
    horas, minutos = divmod(int(minutos), 60)
    if horas:
        return f"{horas}:{minutos:02d}:{resto:04.1f}"
    return f"{minutos}:{resto:04.1f}"


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("pergunta")
    parser.add_argument("--hoje", type=date.fromisoformat)
    args = parser.parse_args()

    resposta = B1(hoje=args.hoje).responder(args.pergunta)
    print(resposta["texto"])
    print(f"\n(1 chamada ao LLM, {resposta['segundos']} s)")
