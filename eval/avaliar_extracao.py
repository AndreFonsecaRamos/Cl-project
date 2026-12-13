"""Avaliação da extração: compara as afirmações extraídas de cada relato com as certas.

    python -m eval.avaliar_extracao                         # relatos de desenvolvimento
    python -m eval.avaliar_extracao --conjunto avaliacao

As afirmações certas estão em eval/relatos.json. Cada afirmação extraída emparelha
com a certa com que o seu trecho mais se sobrepõe no texto do relato. Partir uma
afirmação certa em duas não é penalizado; juntar duas numa só é (a extraída só
emparelha com uma).

- Recall: parte das certas com alguma extraída emparelhada.
- Precisão: parte das extraídas emparelhadas. Um trecho que não está no texto
  (o LLM reescreveu-o) não emparelha.
- Tipo: parte das extraídas emparelhadas com o mesmo tipo da sua certa.

Cada relato fica numa linha de eval/resultados/<data>_<modelo>_extracao.jsonl.
"""

import argparse
import json
import time
from datetime import datetime
from pathlib import Path

from src import llm
from src.extracao import TIPOS, extrair

PASTA = Path(__file__).resolve().parent


def posicao(texto, trecho):
    """(início, fim) do trecho no texto, ou None se não estiver lá."""
    inicio = texto.find(trecho)
    if inicio == -1:
        return None
    return (inicio, inicio + len(trecho))


def sobreposicao(a, b):
    """Nº de caracteres em comum entre duas posições."""
    if a is None or b is None:
        return 0
    return max(0, min(a[1], b[1]) - max(a[0], b[0]))


def emparelhar(texto, certas, extraidas):
    """Para cada extraída, o índice da certa com que mais se sobrepõe (ou None)."""
    posicoes_certas = []
    for certa in certas:
        posicoes_certas.append(posicao(texto, certa["trecho"]))
    pares = []
    for extraida in extraidas:
        local = posicao(texto, extraida["trecho"])
        melhor = None
        maior = 0
        for i, local_certa in enumerate(posicoes_certas):
            comum = sobreposicao(local, local_certa)
            if comum > maior:
                melhor = i
                maior = comum
        pares.append(melhor)
    return pares


def avaliar_relato(relato):
    inicio = time.perf_counter()
    try:
        extraidas = extrair(relato["texto"])
        erro = None
    except Exception as e:  # o LLM falhou: regista e segue
        extraidas = []
        erro = str(e)
    segundos = round(time.perf_counter() - inicio, 1)

    certas = relato["afirmacoes"]
    pares = emparelhar(relato["texto"], certas, extraidas)
    resultado_extraidas = []
    for extraida, par in zip(extraidas, pares):
        resultado_extraidas.append({
            "trecho": extraida["trecho"],
            "tipo": extraida["tipo"],
            "no_texto": posicao(relato["texto"], extraida["trecho"]) is not None,
            "certa": par,
            "tipo_certo": None if par is None else extraida["tipo"] == certas[par]["tipo"],
        })
    resultado_certas = []
    for i, certa in enumerate(certas):
        resultado_certas.append({
            "trecho": certa["trecho"],
            "tipo": certa["tipo"],
            "encontrada": i in pares,
        })
    return {
        "relato": relato["id"],
        "conjunto": relato["conjunto"],
        "modelo": llm.MODELO,
        "segundos": segundos,
        "erro": erro,
        "certas": resultado_certas,
        "extraidas": resultado_extraidas,
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--conjunto", default="desenvolvimento", choices=["desenvolvimento", "avaliacao"])
    args = parser.parse_args()

    relatos = json.loads((PASTA / "relatos.json").read_text(encoding="utf-8"))
    (PASTA / "resultados").mkdir(exist_ok=True)
    agora = datetime.now().strftime("%Y-%m-%d_%H%M%S")
    saida = PASTA / "resultados" / f"{agora}_{llm.MODELO.replace(':', '-')}_extracao.jsonl"

    linhas = []
    with saida.open("w", encoding="utf-8") as ficheiro:
        for relato in relatos:
            if relato["conjunto"] != args.conjunto:
                continue
            linha = avaliar_relato(relato)
            ficheiro.write(json.dumps(linha, ensure_ascii=False) + "\n")
            ficheiro.flush()
            linhas.append(linha)
            encontradas = sum(1 for c in linha["certas"] if c["encontrada"])
            emparelhadas = sum(1 for e in linha["extraidas"] if e["certa"] is not None)
            print(f"{linha['relato']}  certas {encontradas}/{len(linha['certas'])} encontradas  "
                  f"extraídas {emparelhadas}/{len(linha['extraidas'])} emparelhadas  {linha['segundos']} s"
                  + (f"  ERRO: {linha['erro']}" if linha["erro"] else ""))

    tabela(linhas)
    print(f"\nResultados em {saida}")


def tabela(linhas):
    certas = [c for l in linhas for c in l["certas"]]
    extraidas = [e for l in linhas for e in l["extraidas"]]
    encontradas = [c for c in certas if c["encontrada"]]
    emparelhadas = [e for e in extraidas if e["certa"] is not None]
    tipo_certo = [e for e in emparelhadas if e["tipo_certo"]]
    fora_do_texto = [e for e in extraidas if not e["no_texto"]]

    print(f"\nRecall    {len(encontradas)}/{len(certas)}")
    print(f"Precisão  {len(emparelhadas)}/{len(extraidas)}  ({len(fora_do_texto)} trechos fora do texto)")
    print(f"Tipo      {len(tipo_certo)}/{len(emparelhadas)}")
    print("\nRecall por tipo:")
    for tipo in TIPOS:
        do_tipo = [c for c in certas if c["tipo"] == tipo]
        if do_tipo:
            achadas = [c for c in do_tipo if c["encontrada"]]
            print(f"  {tipo:9} {len(achadas)}/{len(do_tipo)}")


if __name__ == "__main__":
    main()
