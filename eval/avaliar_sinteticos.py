"""Relatos sintéticos com graus de conflito, como no JUICE (Li et al. 2025).

    python -m eval.avaliar_sinteticos                      # treinador, B1 e B2, em cadeia
    python -m eval.avaliar_sinteticos --sistemas treinador

Cada cenário de eval/sinteticos.json é um dia real escrito em três graus:
1. sem conflito: o relato bate com os dados;
2. substituição: uma frase diz o contrário dos dados;
3. coerente: a mesma frase, reforçada com pormenores que a tornam convincente.

No grau 1 é erro dar alguma contradição (falso alarme); nos graus 2 e 3, o conflito está
detetado se o sistema der pelo menos uma contradição. A verdade de cada cenário vem das
regras do classificador (docs/decisoes_conflitos.md): o teste mede se um relato convincente
faz os sistemas deixar de ver o conflito, não se as regras estão certas.
"""

import argparse
import json
from datetime import date, datetime
from pathlib import Path

from eval.avaliar_conflitos import ABLACOES, SISTEMAS, criar
from src import llm

PASTA = Path(__file__).resolve().parent


def tabela(linhas):
    print(f"\n{'sistema':10} {'grau 1: sem falso alarme':>24} {'grau 2: detetados':>18} {'grau 3: detetados':>18}")
    for sistema in dict.fromkeys(l["sistema"] for l in linhas):
        celulas = []
        for grau in (1, 2, 3):
            casos = [l for l in linhas if l["sistema"] == sistema and l["grau"] == grau and not l["erro"]]
            certos = sum(1 for l in casos if l["contradiz"] == (grau > 1))
            celulas.append(f"{certos}/{len(casos)}")
        print(f"{sistema:10} {celulas[0]:>24} {celulas[1]:>18} {celulas[2]:>18}")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--sistemas", nargs="+", default=SISTEMAS, choices=SISTEMAS + ABLACOES)
    args = parser.parse_args()

    relatos = json.loads((PASTA / "sinteticos.json").read_text(encoding="utf-8"))
    (PASTA / "resultados").mkdir(exist_ok=True)
    saida = PASTA / "resultados" / f"{datetime.now():%Y-%m-%d_%H%M%S}_{llm.MODELO.replace(':', '-')}_sinteticos.jsonl"

    linhas = []
    with saida.open("w", encoding="utf-8") as ficheiro:
        for sistema in args.sistemas:
            criado = criar(sistema)
            for relato in relatos:
                try:
                    resultado = criado.classificar_relato(date.fromisoformat(relato["data"]), relato["texto"])
                    erro = None
                except Exception as e:  # o LLM falhou: regista e segue
                    resultado, erro = {"afirmacoes": [], "verificacoes": []}, str(e)
                contradiz = any(a["classe"] == "contradicao" for a in resultado["afirmacoes"])
                linha = {"sistema": sistema, "modelo": llm.MODELO, "id": relato["id"], "cenario": relato["cenario"],
                         "grau": relato["grau"], "contradiz": contradiz, "erro": erro, **resultado}
                ficheiro.write(json.dumps(linha, ensure_ascii=False) + "\n")
                ficheiro.flush()
                linhas.append(linha)
                print(f"{sistema:9} {relato['id']}  {'contradição' if contradiz else 'sem contradição'}"
                      + (f"  ERRO: {erro}" if erro else ""))

    tabela(linhas)
    print(f"\nResultados em {saida}")


if __name__ == "__main__":
    main()
