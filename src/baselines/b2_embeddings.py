"""Vetores (embeddings) para a B2.

Precisa do modelo no Ollama: ollama pull bge-m3
"""

import json
import math
import time
import urllib.error
import urllib.request

from src.llm import URL

MODELO = "bge-m3"  # multilingue: as perguntas são em português


def embeddings(textos, modelo=MODELO, tentativas=5):
    """Devolve um vetor por cada texto, pela mesma ordem.

    Depois de trocar de modelo em memória, o Ollama às vezes falha o primeiro pedido
    (erro 400, «connection reset»); por isso tenta outra vez, com pausas cada vez maiores.
    """
    corpo = {"model": modelo, "input": textos}
    pedido = urllib.request.Request(
        f"{URL}/api/embed",
        data=json.dumps(corpo).encode("utf-8"),
        headers={"Content-Type": "application/json"},
    )
    for tentativa in range(1, tentativas + 1):
        try:
            with urllib.request.urlopen(pedido, timeout=600) as resposta:
                return json.loads(resposta.read())["embeddings"]
        except urllib.error.HTTPError:
            if tentativa == tentativas:
                raise
            time.sleep(2 * tentativa)


def cosseno(a, b):
    """Semelhança entre dois vetores: perto de 1 = muito parecidos."""
    produto = 0
    for x, y in zip(a, b):
        produto += x * y
    return produto / (_tamanho(a) * _tamanho(b))


def _tamanho(vetor):
    soma = 0
    for x in vetor:
        soma += x * x
    return math.sqrt(soma)
