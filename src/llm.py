"""Cliente mínimo do Ollama (/api/chat), só com a biblioteca padrão.

O modelo muda-se com a variável de ambiente RKG_MODELO.
"""

import json
import os
import urllib.request

URL = os.environ.get("OLLAMA_URL", "http://localhost:11434")
MODELO = os.environ.get("RKG_MODELO", "qwen3.5:9b")
CONTEXTO = 16384  # tokens; fixo para não depender da versão do Ollama (o prompt da B1 nas perguntas tem ~14 600)
MAX_TOKENS_JSON = 4000  # respostas em JSON (extração e relatos); a mais longa vista tinha ~1600


def conversar(mensagens, ferramentas=None, modelo=MODELO, pensar=False, formato=None, max_tokens=None,
              contexto=CONTEXTO):
    """Envia a conversa e devolve a mensagem do modelo (pode trazer tool_calls).

    formato: esquema JSON que a resposta tem de seguir (opcional).
    contexto: tamanho da janela de contexto em tokens (a B1 precisa de mais, porque põe os dados no prompt).
    max_tokens: máximo de tokens da resposta (opcional). Com temperatura 0, o modelo pode
    entrar num ciclo e repetir texto sem fim; se a resposta chegar ao máximo, dá erro.
    """
    corpo = {
        "model": modelo,
        "messages": mensagens,
        "stream": False,
        "think": pensar,
        "options": {"temperature": 0, "seed": 0, "num_ctx": contexto},
    }
    if ferramentas:
        corpo["tools"] = ferramentas
    if formato:
        corpo["format"] = formato
    if max_tokens:
        corpo["options"]["num_predict"] = max_tokens
    pedido = urllib.request.Request(
        f"{URL}/api/chat",
        data=json.dumps(corpo).encode("utf-8"),
        headers={"Content-Type": "application/json"},
    )
    with urllib.request.urlopen(pedido, timeout=600) as resposta:
        dados = json.loads(resposta.read())
    if max_tokens and dados.get("done_reason") == "length":
        raise RuntimeError(f"Resposta cortada ao fim de {max_tokens} tokens (o modelo não parou).")
    return dados["message"]


if __name__ == "__main__":
    print(conversar([{"role": "user", "content": "Responde só: olá"}])["content"])
