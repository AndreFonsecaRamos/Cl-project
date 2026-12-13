"""Corrige outra vez as respostas de uma corrida com o corretor atual, sem voltar a chamar o LLM.

Serve para quando o corretor muda (por exemplo, passa a ler «3h 30m 26s»): recalcula a
exatidão de cada resposta e escreve <corrida>_recorrigida.jsonl ao lado, com a mesma tabela.
A fidelidade fica a da corrida original (precisa do que o LLM recebeu, que não se guarda).

    python -m eval.recorrigir eval/resultados/<corrida>.jsonl eval/perguntas.json
"""

import argparse
import json
from pathlib import Path

from src import consultas
from eval.avaliar import TOLERANCIAS, exatidao, respostas_certas


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("corrida", type=Path)
    parser.add_argument("perguntas", type=Path)
    args = parser.parse_args()

    perguntas = json.loads(args.perguntas.read_text(encoding="utf-8"))
    tolerancias = TOLERANCIAS
    if isinstance(perguntas, dict):
        tolerancias = {**TOLERANCIAS, **perguntas["tolerancias"]}
        perguntas = perguntas["perguntas"]
    por_id = {p["id"]: p for p in perguntas}
    grafo = consultas.carregar_grafo()

    linhas = [json.loads(texto) for texto in args.corrida.read_text(encoding="utf-8").splitlines() if texto.strip()]
    for linha in linhas:
        nova = exatidao(respostas_certas(grafo, por_id[linha["pergunta"]]), linha["texto"], tolerancias)
        if nova["certa"] != linha["certa"]:
            print(f"{linha['sistema']:10} {linha['pergunta']:28} {linha['certa']} -> {nova['certa']}")
        linha.update(nova)
    saida = args.corrida.with_name(args.corrida.stem + "_recorrigida.jsonl")
    saida.write_text("".join(json.dumps(l, ensure_ascii=False) + "\n" for l in linhas), encoding="utf-8")

    print(f"\n{'sistema':10} exatidão")
    for sistema in dict.fromkeys(l["sistema"] for l in linhas):
        corrigidas = [l for l in linhas if l["sistema"] == sistema and l["certa"] is not None]
        print(f"{sistema:10} {sum(l['certa'] for l in corrigidas)}/{len(corrigidas)}")
    print(f"\nResultados em {saida}")


if __name__ == "__main__":
    main()
