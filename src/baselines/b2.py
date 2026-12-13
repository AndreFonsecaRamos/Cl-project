"""Baseline B2: RAG vetorial, sem KG.

Cada sessão, cada série e cada dia do plano viram uma frase com um vetor. Para cada
pergunta, só as K frases mais parecidas com ela vão para o prompt. Usa os mesmos campos
que a B1 e que as consultas do treinador (as séries são as da periodo_intervalos).

    python -m src.baselines.b2 "Quantos metros remei a 22 de novembro de 2025?"
"""

import argparse
import time
from datetime import date, datetime
from pathlib import Path

from src import llm
from src.baselines import relato
from src.baselines.b1 import (_ler_estrutura_planos, _ler_plano, _ler_series, _ler_sessoes, series_do_grafo,
                              texto_aquecimentos)
from src.baselines.b2_embeddings import cosseno, embeddings
from src.consultas import semana_passada

PROMPT = Path(__file__).resolve().parents[2] / "prompts" / "b2.md"
K = 10  # sessões por pergunta; na avaliação testar também 5 e 20

MESES = ["janeiro", "fevereiro", "março", "abril", "maio", "junho", "julho",
         "agosto", "setembro", "outubro", "novembro", "dezembro"]
DIAS = ["segunda-feira", "terça-feira", "quarta-feira", "quinta-feira",
        "sexta-feira", "sábado", "domingo"]


class B2:
    nome = "b2"

    def __init__(self, hoje=None):
        hoje = hoje or date.today()
        self.hoje = hoje.isoformat()
        self.semana_passada = semana_passada(hoje)
        self.sessoes = _ler_sessoes()
        # Nas perguntas, os mesmos dados que o treinador alcança: sessões com calorias, drag factor e
        # remadas, e as séries como a consulta periodo_intervalos as devolve.
        self.frases = [_frase(s, extras=True) for s in self.sessoes]
        self.frases += [_frase_serie_grafo(s) for s in series_do_grafo()]
        self.frases += [_frase_plano(dia) for dia in _ler_plano()]
        self.vetores = embeddings(self.frases)
        self.relato_base = None  # as frases dos relatos, como na avaliação dos conflitos
        self.estruturas = None  # frases e vetores da estrutura dos planos, só para os relatos

    def responder(self, pergunta):
        inicio = time.perf_counter()
        escolhidas = self._mais_parecidas(pergunta)
        prompt = PROMPT.read_text(encoding="utf-8").format(
            hoje=self.hoje,
            sessoes=len(self.sessoes),
            primeira=self.sessoes[0]["data"][:10],
            ultima=self.sessoes[-1]["data"][:10],
            inicio_semana_passada=self.semana_passada[0].isoformat(),
            fim_semana_passada=self.semana_passada[1].isoformat(),
            k=K,
            contexto="\n".join(escolhidas),
        )
        conversa = [
            {"role": "system", "content": prompt},
            {"role": "user", "content": pergunta},
        ]
        mensagem = llm.conversar(conversa)
        return {
            "texto": mensagem.get("content", "").strip(),
            "evidencias": [],
            "recuperadas": escolhidas,
            "chamadas_llm": 1,
            "segundos": round(time.perf_counter() - inicio, 1),
            "erro": None,
        }

    def classificar_relato(self, data, texto, afirmacoes=None):
        """Classifica o relato de um dia com as K frases mais parecidas com a data e o relato.

        Nos relatos, a estrutura das séries de cada dia do plano também entra na pesquisa,
        porque o nosso classificador a usa; os aquecimentos confirmados vão sempre, como na B1.
        """
        if self.estruturas is None:
            frases = [_frase_estrutura(dia, e) for dia, e in _ler_estrutura_planos().items()]
            self.estruturas = (frases, embeddings(frases))
        if self.relato_base is None:
            frases = [_frase(s) for s in self.sessoes] + [_frase_serie(s) for s in _ler_series()]
            frases += [_frase_plano(dia) for dia in _ler_plano()]
            self.relato_base = (frases, embeddings(frases))
        consulta = f"{DIAS[data.weekday()]}, {data.day} de {MESES[data.month - 1]} de {data.year}. {texto}"
        escolhidas = self._mais_parecidas(consulta, extra=self.estruturas, base=self.relato_base)
        dados = (
            f"Registos e plano recuperados (as {K} frases mais parecidas com o relato):\n" + "\n".join(escolhidas)
            + f"\n\n{texto_aquecimentos()}"
        )
        resultado = relato.classificar(dados, data, texto, afirmacoes)
        resultado["recuperadas"] = escolhidas
        return resultado

    def _mais_parecidas(self, pergunta, extra=None, base=None):
        """As K frases cujo vetor está mais perto do vetor da pergunta.

        extra: (frases, vetores) a juntar às de sempre (a estrutura dos planos, nos relatos).
        """
        vetor_pergunta = embeddings([pergunta])[0]
        frases, vetores = (list(base[0]), list(base[1])) if base else (list(self.frases), list(self.vetores))
        if extra is not None:
            frases += extra[0]
            vetores += extra[1]
        candidatas = []
        for frase, vetor in zip(frases, vetores):
            candidatas.append({"frase": frase, "semelhanca": cosseno(vetor_pergunta, vetor)})
        candidatas.sort(key=lambda c: c["semelhanca"], reverse=True)
        escolhidas = []
        for c in candidatas[:K]:
            escolhidas.append(c["frase"])
        return escolhidas


def _frase(s, extras=False):
    """Uma sessão em texto corrido (fica mais perto das perguntas do que a linha da tabela).
    extras: também calorias, drag factor e remadas (nas perguntas)."""
    data = datetime.strptime(s["data"], "%Y-%m-%d %H:%M")
    fim = datetime.strptime(s["fim"], "%Y-%m-%d %H:%M")
    dia = DIAS[data.weekday()]
    mes = MESES[data.month - 1]
    fc = "sem FC" if s["fc_media_bpm"] is None else f"FC média {s['fc_media_bpm']} bpm"
    cadencia = "sem cadência" if s["cadencia_spm"] is None else f"cadência {s['cadencia_spm']}"
    return (
        f"Sessão {s['sessao']}, {dia}, {data.day} de {mes} de {data.year}, das {data:%H:%M} às {fim:%H:%M}: "
        f"{s['distancia_m']} m em {s['duracao']}, ritmo {s['ritmo']} por 500 m, {s['potencia_w']} W, "
        f"{fc}, {cadencia}"
        + (f", {s['calorias']} calorias, drag factor {s['drag_factor']}, {s['remadas']} remadas." if extras else ".")
    )


def _frase_serie_grafo(s):
    """Uma série em texto corrido, com os campos que a consulta periodo_intervalos devolve ao treinador."""
    data = datetime.strptime(s["data"], "%Y-%m-%d %H:%M")
    fc = ("sem FC" if s["fc_media_bpm"] is None
          else f"FC média {s['fc_media_bpm']} bpm (mínima {s['fc_min_bpm']}, máxima {s['fc_max_bpm']})")
    variacoes = (f"variação do primeiro para o último terço: FC {s['variacao_fc_bpm']} bpm, "
                 f"potência {s['variacao_potencia_w']} W")
    return (
        f"Série {s['intervalo']} da sessão {s['sessao']}, {DIAS[data.weekday()]}, {data.day} de "
        f"{MESES[data.month - 1]} de {data.year}: {s['distancia_m']} m em {s['duracao_s']} s, ritmo {s['ritmo']} "
        f"por 500 m, {s['potencia_w']} W, {fc}, cadência {s['cadencia_spm']}; {variacoes}."
    )


def _frase_serie(s):
    """Uma série em texto corrido, com os mesmos campos da tabela de séries da B1."""
    data = datetime.strptime(s["data"], "%Y-%m-%d %H:%M")
    fc = "sem FC" if s["fc_media_bpm"] is None else f"FC média {s['fc_media_bpm']} bpm, máxima {s['fc_max_bpm']}"
    cadencia = "sem cadência" if s["cadencia_spm"] is None else f"cadência {s['cadencia_spm']}"
    return (
        f"Série {s['serie']} da sessão {s['sessao']}, {DIAS[data.weekday()]}, {data.day} de {MESES[data.month - 1]} "
        f"de {data.year}: {s['distancia_m']} m em {s['duracao']}, ritmo {s['ritmo']} por 500 m, {s['potencia_w']} W, "
        f"{fc}, {cadencia}."
    )


def _frase_estrutura(dia, estrutura):
    """A estrutura de um dia do plano em texto corrido, com os campos da B1."""
    data = date.fromisoformat(dia)
    frase = f"Estrutura do plano de {DIAS[data.weekday()]}, {data.day} de {MESES[data.month - 1]} de {data.year}: "
    if "segmentos" in estrutura:
        segmentos = " + ".join(
            ", ".join(f"{campo} {valor}" for campo, valor in segmento.items()) for segmento in estrutura["segmentos"]
        )
        blocos = f"{estrutura['blocos']} blocos de " if estrutura["blocos"] > 1 else ""
        frase += f"{blocos}{estrutura['series_ergo']} séries de ergo de [{segmentos}]"
        if estrutura["descanso_entre_series_s"]:
            frase += f", descanso {estrutura['descanso_entre_series_s']} s"
        frase += "; "
    return frase + ("com treino de força." if estrutura["forca_prevista"] else "sem treino de força.")


def _frase_plano(p):
    """Um dia do plano em texto corrido, com os campos da consulta periodo_plano."""
    data = date.fromisoformat(p["data"])
    frase = (
        f"Plano para {DIAS[data.weekday()]}, {data.day} de {MESES[data.month - 1]} de {data.year}: "
        f"{p['descricao'].rstrip('.')}. Fonte: {p['fonte']}."
    )
    if p["nota"]:
        frase += f" Nota: {p['nota']}"
    v = p["volume_ergo"]
    if v:
        alternativa = "é alternativa" if v["alternativa"] else "não é alternativa"
        frase += (
            f" Ergómetro: {v['prescritos_m']} m prescritos, {v['estimados_m']} m estimados, "
            f"{v['segmentos_sem_distancia']} segmentos sem distância, {alternativa}."
        )
    return frase


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("pergunta")
    parser.add_argument("--hoje", type=date.fromisoformat)
    args = parser.parse_args()

    resposta = B2(hoje=args.hoje).responder(args.pergunta)
    print(resposta["texto"])
    print(f"\n(1 chamada ao LLM, {resposta['segundos']} s)")
