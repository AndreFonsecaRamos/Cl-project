import json
import os
from contextlib import contextmanager
from tempfile import NamedTemporaryFile
from urllib.error import HTTPError, URLError
from urllib.request import HTTPRedirectHandler, Request, build_opener


class SemRedirecionamento(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def obter_json(url, token, accept="application/json", permitir_404=False):
    pedido = Request(url, headers={"Authorization": f"Bearer {token}", "Accept": accept})
    try:
        with build_opener(SemRedirecionamento()).open(pedido, timeout=30) as resposta:
            return json.load(resposta)
    except HTTPError as erro:
        if erro.code == 404 and permitir_404:
            return None
        raise ValueError(f"HTTP {erro.code} ao consultar {pedido.host}.") from None
    except URLError:
        raise ValueError(f"Falha de ligação a {pedido.host}.") from None


@contextmanager
def ficheiro_temporario(destino):
    destino.parent.mkdir(parents=True, exist_ok=True)
    with NamedTemporaryFile(
        mode="w", encoding="utf-8", newline="", dir=destino.parent, delete=False
    ) as ficheiro:
        nome = ficheiro.name
        try:
            yield ficheiro
            ficheiro.close()
            os.replace(nome, destino)
        finally:
            ficheiro.close()
            if os.path.exists(nome):
                os.unlink(nome)


def guardar_json(destino, dados):
    with ficheiro_temporario(destino) as ficheiro:
        json.dump(dados, ficheiro, ensure_ascii=False, indent=2)
        ficheiro.write("\n")
