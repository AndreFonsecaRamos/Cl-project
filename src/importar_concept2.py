import argparse
import csv
import json
import os
from datetime import date
from pathlib import Path
from urllib.parse import urlencode

from .importacao import ficheiro_temporario, guardar_json, obter_json

PASTA = Path(__file__).resolve().parents[1] / "data" / "raw" / "concept2"
API = "https://log.concept2.com/api/users/me/results"
FORMATO = "application/vnd.c2logbook.v1+json"
CAMPOS_REMADA = ("t", "d", "p", "spm", "hr")


def importar(token, inicio=None, fim=None, pasta=PASTA):
    destino = pasta / "sessoes.json"
    sessoes = json.loads(destino.read_text(encoding="utf-8")) if destino.exists() else []
    existentes = {int(sessao["id"]) for sessao in sessoes}
    filtros = {"number": 250}
    if inicio:
        filtros["from"] = inicio.isoformat()
    if fim:
        filtros["to"] = fim.isoformat()

    novas = []
    csv_guardados = 0
    pagina = 1
    while True:
        parametros = urlencode(dict(filtros, page=pagina))
        resposta = obter_json(f"{API}?{parametros}", token, FORMATO)
        for resumo in resposta["data"]:
            identificador = int(resumo["id"])
            url = f"{API}/{identificador}"
            if identificador not in existentes:
                detalhe = obter_json(url, token, FORMATO)["data"]
                novas.append({**resumo, **detalhe})
                existentes.add(identificador)

            caminho_csv = pasta / f"remadas_{identificador}.csv"
            if resumo.get("stroke_data") is not False and not caminho_csv.exists():
                resposta_remadas = obter_json(
                    f"{url}/strokes", token, FORMATO, permitir_404=True
                )
                if resposta_remadas and resposta_remadas["data"]:
                    with ficheiro_temporario(caminho_csv) as ficheiro:
                        escritor = csv.DictWriter(
                            ficheiro, fieldnames=CAMPOS_REMADA, extrasaction="ignore"
                        )
                        escritor.writeheader()
                        escritor.writerows(resposta_remadas["data"])
                    csv_guardados += 1

        paginacao = (resposta.get("meta") or {}).get("pagination") or {}
        if pagina >= paginacao.get("total_pages", 1):
            break
        pagina += 1

    if novas or not destino.exists():
        guardar_json(destino, novas + sessoes)
    return len(novas), csv_guardados


def main():
    parser = argparse.ArgumentParser(description="Importar sessões e remadas do Concept2.")
    parser.add_argument("--inicio", type=date.fromisoformat)
    parser.add_argument("--fim", type=date.fromisoformat)
    args = parser.parse_args()
    if args.inicio and args.fim and args.fim < args.inicio:
        parser.error("--fim deve ser igual ou posterior a --inicio")
    token = os.environ.get("CONCEPT2_ACCESS_TOKEN", "").strip()
    if not token:
        parser.error("Define a variável CONCEPT2_ACCESS_TOKEN.")
    try:
        sessoes, csv_guardados = importar(token, args.inicio, args.fim)
    except (OSError, ValueError, KeyError) as erro:
        parser.exit(1, f"Importação Concept2: {erro}\n")
    print(f"{sessoes} sessões novas e {csv_guardados} CSV de remadas guardados.")


if __name__ == "__main__":
    main()
