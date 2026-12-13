"""Avaliação (f): prescrições do treinador para o atleta apreciar.

    python -m eval.prescricoes --conjunto avaliacao

Para cada relato do conjunto, o treinador prescreve o dia seguinte que tem plano (até 3
dias depois), ajustado a esse relato (src/prescricao.py). Guarda as prescrições em
eval/resultados/<data>_<modelo>_prescricoes.jsonl e escreve ao lado uma folha em texto
(…_prescricoes.md) para o atleta dar a cada uma uma nota de 1 a 5.
"""

import argparse
import json
from datetime import date, datetime
from pathlib import Path

from src import llm
from src.prescricao import Prescritor, proximo_dia_com_plano

PASTA = Path(__file__).resolve().parent


def folha(prescricoes):
    """O texto a enviar ao atleta: o relato, o plano e a prescrição de cada caso."""
    linhas = [
        "Para cada caso: o teu relato de um treino, e o que o treinador te prescreveu para o "
        "treino seguinte, a partir do plano. Dá uma nota de 1 a 5 (5: era o que um bom "
        "treinador faria) e, se quiseres, diz o que mudavas.",
    ]
    for numero, p in enumerate(prescricoes, start=1):
        linhas += [
            "",
            f"{numero}. Relato de {p['data_relato']}: {p['texto_relato']}",
            "",
            *p["texto"].splitlines(),
            "",
            "Nota (1 a 5):",
            "O que mudavas:",
        ]
    return "\n".join(linhas) + "\n"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--conjunto", default="avaliacao", choices=["desenvolvimento", "avaliacao", "todos"])
    args = parser.parse_args()

    prescritor = Prescritor()
    relatos = json.loads((PASTA / "relatos.json").read_text(encoding="utf-8"))
    prescricoes = []
    for relato in relatos:
        if args.conjunto != "todos" and relato["conjunto"] != args.conjunto:
            continue
        data = date.fromisoformat(relato["data"])
        dia = proximo_dia_com_plano(prescritor.grafo, data)
        if dia is None:
            print(f"{relato['id']}  sem plano nos dias seguintes")
            continue
        resultado = prescritor.prescrever(dia, data, relato["texto"])
        prescricoes.append({"relato": relato["id"], "data_relato": relato["data"], "texto_relato": relato["texto"],
                            "modelo": llm.MODELO, **resultado})
        print(f"{relato['id']}  {dia}  {resultado['acao']}  {resultado['segundos']} s")

    (PASTA / "resultados").mkdir(exist_ok=True)
    nome = f"{datetime.now():%Y-%m-%d_%H%M%S}_{llm.MODELO.replace(':', '-')}_prescricoes"
    with (PASTA / "resultados" / f"{nome}.jsonl").open("w", encoding="utf-8") as ficheiro:
        for p in prescricoes:
            ficheiro.write(json.dumps(p, ensure_ascii=False, default=str) + "\n")
    (PASTA / "resultados" / f"{nome}.md").write_text(folha(prescricoes), encoding="utf-8")
    print(f"\nPrescrições em eval/resultados/{nome}.jsonl; folha para o atleta em {nome}.md")


if __name__ == "__main__":
    main()
