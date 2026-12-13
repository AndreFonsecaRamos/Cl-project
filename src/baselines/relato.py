"""Classificação de um relato pelas baselines.

O LLM separa as afirmações e compara-as com os dados numa só chamada: é ele que
arbitra os conflitos (no nosso sistema, quem compara é o código). O prompt junta:
- prompts/extracao.md: as mesmas regras do nosso extrator;
- prompts/relato_regras.md: as classes, as verificações e as regras do atleta,
  iguais para todas as baselines;
- os dados de cada baseline (a tabela da B1, as frases recuperadas pela B2, …).
"""

import json
import time
from pathlib import Path

from src import llm
from src.extracao import TIPOS

PROMPTS = Path(__file__).resolve().parents[2] / "prompts"
CLASSES = ["acordo", "contradicao", "lacuna"]

# Esquema que a resposta do LLM tem de seguir (o Ollama obriga). A nota vem antes da
# classe para o LLM escrever a razão antes de decidir.
ESQUEMA = {
    "type": "object",
    "properties": {
        "afirmacoes": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "trecho": {"type": "string"},
                    "tipo": {"type": "string", "enum": TIPOS},
                    "nota": {"type": "string"},
                    "classe": {"type": "string", "enum": CLASSES},
                },
                "required": ["trecho", "tipo", "nota", "classe"],
            },
        },
        "verificacoes": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "tipo": {"type": "string", "enum": ["sensor", "plano"]},
                    "nota": {"type": "string"},
                    "classe": {"type": "string", "enum": ["erro_sensor", "contradicao"]},
                },
                "required": ["tipo", "nota", "classe"],
            },
        },
    },
    "required": ["afirmacoes", "verificacoes"],
}


def classificar(dados, data, texto, afirmacoes=None):
    """Classifica o relato de um dia (data) com os dados de uma baseline (texto do prompt).

    afirmacoes: na avaliação isolada, as afirmações certas [{"trecho", "tipo"}]; o LLM
    só as classifica, sem as separar.
    """
    inicio = time.perf_counter()
    prompt = "\n".join([
        (PROMPTS / "extracao.md").read_text(encoding="utf-8"),
        (PROMPTS / "relato_regras.md").read_text(encoding="utf-8").format(data=data.isoformat()),
        dados,
    ])
    pedido = texto
    if afirmacoes is not None:
        linhas = [
            texto,
            "",
            "As afirmações já estão separadas. Usa exatamente estes trechos e tipos e classifica cada uma:",
        ]
        for afirmacao in afirmacoes:
            linhas.append(f"- «{afirmacao['trecho']}» ({afirmacao['tipo']})")
        pedido = "\n".join(linhas)
    conversa = [
        {"role": "system", "content": prompt},
        {"role": "user", "content": pedido},
    ]
    resposta = json.loads(llm.conversar(conversa, formato=ESQUEMA, max_tokens=llm.MAX_TOKENS_JSON)["content"])
    return {
        "afirmacoes": resposta["afirmacoes"],
        "verificacoes": resposta["verificacoes"],
        "chamadas_llm": 1,
        "segundos": round(time.perf_counter() - inicio, 1),
    }
