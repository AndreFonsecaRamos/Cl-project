"""Interpretação das afirmações de um relato: os campos que o classificador compara.

O LLM recebe o relato e as afirmações já separadas (trecho e tipo) e preenche, para
cada uma, os campos do seu tipo (prompts/interpretacao.md). Não vê o grafo: só lê o
relato. Quem compara com os dados é o código, em src/conflitos.py.

Há uma chamada por tipo, com um esquema só com os campos desse tipo: com todos os
campos num esquema só, o modelo de 9B deixava de fora o que importava e preenchia o
resto ao acaso.
"""

import json
from pathlib import Path

from src import llm

PROMPT = Path(__file__).resolve().parents[1] / "prompts" / "interpretacao.md"

SENTIDOS = ["bem", "mal", "leve", "duro", "mais_facil", "mais_dificil"]
QUANTIDADES = {"series": {"type": "integer"}, "distancia_m": {"type": "number"}, "duracao_s": {"type": "number"}}

# Os campos de cada tipo e os obrigatórios.
CAMPOS = {
    "estado": ({"sentido": {"type": "string", "enum": SENTIDOS}}, ["sentido"]),
    "feito": (QUANTIDADES, []),
    "registo": ({
        "o_que": {"type": "string", "enum": ["nao_registado", "partido", "falha_sensor"]},
        "parte": {"type": "string", "enum": ["aquecimento", "series", "sessao"]},
    }, ["o_que"]),
    "plano": ({
        "o_que": {"type": "string", "enum": ["cumpriu", "falhou", "mudou_atleta", "mudou_treinador", "forca", "objetivo"]},
        **QUANTIDADES,
    }, ["o_que"]),
}


def esquema(tipo):
    """Esquema que a resposta do LLM tem de seguir para as afirmações de um tipo (o Ollama obriga)."""
    campos, obrigatorios = CAMPOS[tipo]
    item = {
        "type": "object",
        "properties": {"trecho": {"type": "string"}, **campos},
        "required": ["trecho", *obrigatorios],
    }
    return {
        "type": "object",
        "properties": {"afirmacoes": {"type": "array", "items": item}},
        "required": ["afirmacoes"],
    }


def interpretar(texto, afirmacoes):
    """Os campos de cada afirmação [{"trecho", "tipo"}], pela mesma ordem, e as chamadas ao LLM."""
    campos = [None] * len(afirmacoes)
    chamadas = 0
    for tipo in CAMPOS:
        indices = [i for i, a in enumerate(afirmacoes) if a["tipo"] == tipo]
        if not indices:
            continue
        linhas = [texto, "", f"Afirmações do tipo {tipo}:"]
        for numero, i in enumerate(indices, start=1):
            linhas.append(f"{numero}. «{afirmacoes[i]['trecho']}»")
        conversa = [
            {"role": "system", "content": PROMPT.read_text(encoding="utf-8")},
            {"role": "user", "content": "\n".join(linhas)},
        ]
        resposta = llm.conversar(conversa, formato=esquema(tipo), max_tokens=llm.MAX_TOKENS_JSON)
        chamadas += 1
        interpretadas = json.loads(resposta["content"])["afirmacoes"]
        if len(interpretadas) != len(indices):
            raise ValueError(f"O LLM interpretou {len(interpretadas)} afirmações de {tipo} em vez de {len(indices)}.")
        for i, interpretada in zip(indices, interpretadas):
            del interpretada["trecho"]  # só serviu para o LLM manter a ordem
            # Um 0 é o modelo a dizer que o trecho não tem o número.
            campos[i] = {chave: valor for chave, valor in interpretada.items() if valor != 0}
    return campos, chamadas
