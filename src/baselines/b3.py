"""Baseline B3: o LLM traduz a pergunta numa única consulta SPARQL, sem explorar o grafo.

Primeiro o LLM escreve a consulta (vê só o esquema, sem exemplos de consultas);
depois corremo-la e o LLM responde com o resultado. Não há segunda tentativa.

    python -m src.baselines.b3 "Quantos metros remei de 17 a 23 de novembro de 2025?"
"""

import argparse
import json
import re
import threading
import time
from datetime import date
from pathlib import Path

from src import consultas, llm

PROMPTS = Path(__file__).resolve().parents[2] / "prompts"
TEMPO_LIMITE = 20  # segundos; algumas consultas «naturais» demoram ~80 s no rdflib
MAX_LINHAS = 50  # para o resultado não encher o prompt


class B3:
    nome = "b3"

    def __init__(self, grafo=None, hoje=None):
        self.grafo = consultas.carregar_grafo() if grafo is None else grafo
        dados = consultas.atleta_resumo(self.grafo)
        hoje = hoje or date.today()
        inicio_semana_passada, fim_semana_passada = consultas.semana_passada(hoje)
        self.contexto = {
            "hoje": hoje.isoformat(),
            "sessoes": dados["sessoes"],
            "primeira": dados["primeira"],
            "ultima": dados["ultima"],
            "inicio_semana_passada": inicio_semana_passada.isoformat(),
            "fim_semana_passada": fim_semana_passada.isoformat(),
        }

    def responder(self, pergunta):
        inicio = time.perf_counter()
        consulta = self._escrever_consulta(pergunta)
        resultado = self._correr(consulta)
        prompt = (PROMPTS / "b3.md").read_text(encoding="utf-8").format(
            **self.contexto,
            consulta=consulta,
            max_linhas=MAX_LINHAS,
            resultado=json.dumps(resultado, ensure_ascii=False, indent=1),
        )
        conversa = [
            {"role": "system", "content": prompt},
            {"role": "user", "content": pergunta},
        ]
        mensagem = llm.conversar(conversa)
        return {
            "texto": mensagem.get("content", "").strip(),
            "evidencias": [],
            "consulta": consulta,
            "resultado": resultado,
            "chamadas_llm": 2,
            "segundos": round(time.perf_counter() - inicio, 1),
            "erro": None,
        }

    def consultar(self, pedido):
        """Escreve a consulta para o pedido e corre-a: {"consulta", "linhas"} ou {"consulta", "erro"}.
        O treinador usa-a como ferramenta (consulta_livre), com o mesmo prompt e as mesmas regras."""
        consulta = self._escrever_consulta(pedido)
        return {"consulta": consulta, **self._correr(consulta)}

    def _escrever_consulta(self, pergunta):
        prompt = (PROMPTS / "b3_consulta.md").read_text(encoding="utf-8").format(**self.contexto)
        conversa = [
            {"role": "system", "content": prompt},
            {"role": "user", "content": pergunta},
        ]
        texto = llm.conversar(conversa).get("content", "")
        bloco = re.search(r"```(?:sparql)?\s*(.*?)```", texto, re.DOTALL)
        if bloco:
            return bloco.group(1).strip()
        return texto.strip()

    def _correr(self, consulta):
        """Corre a consulta no grafo, no máximo TEMPO_LIMITE segundos."""
        resultado = {}

        def correr_no_grafo():
            try:
                resultado["linhas"] = _linhas(self.grafo.query(consulta))
            except Exception as e:
                resultado["erro"] = f"Consulta inválida: {e}"

        tarefa = threading.Thread(target=correr_no_grafo, daemon=True)
        tarefa.start()
        tarefa.join(TEMPO_LIMITE)
        if tarefa.is_alive():
            return {"erro": f"A consulta passou de {TEMPO_LIMITE} s."}
        return resultado


def _linhas(resultado):
    """Resultado do rdflib -> lista de dicionários {coluna: valor}, no máximo MAX_LINHAS."""
    linhas = []
    for linha in resultado:
        if len(linhas) == MAX_LINHAS:
            break
        valores = {}
        for coluna, valor in linha.asdict().items():
            valores[coluna] = str(valor)
        linhas.append(valores)
    return linhas


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("pergunta")
    parser.add_argument("--hoje", type=date.fromisoformat)
    args = parser.parse_args()

    resposta = B3(hoje=args.hoje).responder(args.pergunta)
    print(resposta["consulta"])
    print(resposta["resultado"])
    print()
    print(resposta["texto"])
    print(f"\n(2 chamadas ao LLM, {resposta['segundos']} s)")
