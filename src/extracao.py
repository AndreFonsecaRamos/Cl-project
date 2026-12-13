"""Extração das afirmações de um relato do atleta.

O LLM recebe só o texto do relato (sem o grafo nem o plano) e devolve cada
afirmação com o excerto copiado do texto e o tipo.

    python -m src.extracao "Tinha as pernas pesadas. Remei 10 km em dois blocos."
"""

import argparse
import json
from pathlib import Path

from src import llm

PROMPT = Path(__file__).resolve().parents[1] / "prompts" / "extracao.md"
TIPOS = ["estado", "feito", "registo", "plano"]

# Esquema que a resposta do LLM tem de seguir (o Ollama obriga).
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
                },
                "required": ["trecho", "tipo"],
            },
        },
    },
    "required": ["afirmacoes"],
}


def extrair(texto):
    """Afirmações do relato: [{"trecho", "tipo"}]."""
    conversa = [
        {"role": "system", "content": PROMPT.read_text(encoding="utf-8")},
        {"role": "user", "content": texto},
    ]
    resposta = llm.conversar(conversa, formato=ESQUEMA, max_tokens=llm.MAX_TOKENS_JSON)
    afirmacoes = json.loads(resposta["content"])["afirmacoes"]
    for afirmacao in afirmacoes:
        afirmacao["trecho"] = afirmacao["trecho"].strip()
    return afirmacoes


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("texto")
    args = parser.parse_args()
    print(json.dumps(extrair(args.texto), ensure_ascii=False, indent=2))
