"""Avaliação dos conflitos: corre os sistemas sobre os relatos e mede-os por classe.

    python -m eval.avaliar_conflitos --sistemas treinador b1 b2        # em cadeia, desenvolvimento
    python -m eval.avaliar_conflitos --sistemas treinador --modo isolada

- Em cadeia: o sistema separa as afirmações sozinho.
- Isolada: o sistema recebe as afirmações certas (trecho e tipo) e só as classifica.

Cada relato fica numa linha de eval/resultados/<data>_<modelo>_conflitos.jsonl, no
formato que metricas_conflitos.py lê; no fim aparecem as métricas de cada sistema.
O treinador é o nosso classificador (src/conflitos.py). A B3 ainda não classifica relatos.
"""

import argparse
import json
from datetime import date, datetime
from pathlib import Path

from eval.metricas_conflitos import avaliar, mostrar
from src import llm
from src.baselines.b1 import B1
from src.baselines.b2 import B2
from src.conflitos import Classificador

PASTA = Path(__file__).resolve().parent
SISTEMAS = ["treinador", "b1", "b2"]
ABLACOES = ["treinador_sem_reconciliacao"]


def criar(sistema):
    if sistema == "treinador":
        return Classificador()
    if sistema == "treinador_sem_reconciliacao":
        return Classificador(reconciliar=False)
    if sistema == "b1":
        return B1()
    return B2()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--sistemas", nargs="+", default=SISTEMAS, choices=SISTEMAS + ABLACOES)
    parser.add_argument("--modo", default="cadeia", choices=["cadeia", "isolada"])
    parser.add_argument("--conjunto", default="desenvolvimento", choices=["desenvolvimento", "avaliacao"])
    args = parser.parse_args()

    relatos = []
    for relato in json.loads((PASTA / "relatos.json").read_text(encoding="utf-8")):
        if relato["conjunto"] == args.conjunto:
            relatos.append(relato)
    (PASTA / "resultados").mkdir(exist_ok=True)
    agora = datetime.now().strftime("%Y-%m-%d_%H%M%S")
    saida = PASTA / "resultados" / f"{agora}_{llm.MODELO.replace(':', '-')}_conflitos.jsonl"

    linhas_por_sistema = {}
    with saida.open("w", encoding="utf-8") as ficheiro:
        for sistema in args.sistemas:
            criado = criar(sistema)
            linhas_por_sistema[sistema] = []
            for relato in relatos:
                afirmacoes = None
                if args.modo == "isolada":
                    afirmacoes = []
                    for certa in relato["afirmacoes"]:
                        afirmacoes.append({"trecho": certa["trecho"], "tipo": certa["tipo"]})
                try:
                    resultado = criado.classificar_relato(date.fromisoformat(relato["data"]), relato["texto"], afirmacoes)
                    resultado["erro"] = None
                except Exception as e:  # o LLM falhou: regista e segue
                    resultado = {"afirmacoes": [], "verificacoes": [], "chamadas_llm": None, "segundos": None,
                                 "erro": str(e)}
                linha = {
                    "sistema": sistema,
                    "modelo": llm.MODELO,
                    "modo": args.modo,
                    "relato": relato["id"],
                    "conjunto": relato["conjunto"],
                    **resultado,
                }
                ficheiro.write(json.dumps(linha, ensure_ascii=False) + "\n")
                ficheiro.flush()
                linhas_por_sistema[sistema].append(linha)
                print(f"{sistema:9} {relato['id']}  {len(linha['afirmacoes'])} afirmações  "
                      f"{len(linha['verificacoes'])} verificações  {linha['segundos']} s"
                      + (f"  ERRO: {linha['erro']}" if linha["erro"] else ""))

    for sistema, linhas in linhas_por_sistema.items():
        print(f"\n===== {sistema} ({args.modo})")
        mostrar(avaliar(linhas))
    print(f"\nResultados em {saida}")


if __name__ == "__main__":
    main()
