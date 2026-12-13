"""Revisão à mão dos resultados da avaliação, numa folha de cálculo.

    python -m eval.rever eval/resultados/<corrida>.jsonl           # cria <corrida>_rever.csv
    python -m eval.rever eval/resultados/<corrida>.jsonl --tabela  # tabela com a revisão por cima

A folha abre no Excel, no Numbers ou no VS Code. Em cada linha:
- «rever» diz porque vale a pena olhar para ela (vazia: a correção automática chega);
- «revisao»: escreve «certa» ou «errada» só quando discordas de «certa_auto».
  Nas perguntas sem resposta no grafo, preenche sempre;
- «acao» já vem com uma sugestão (respondeu, perguntou ou falta): corrige-a se estiver errada.
"""

import argparse
import csv
import json
import re
from pathlib import Path

from eval.avaliar import tabela

COLUNAS = ["sistema", "pergunta", "repeticao", "rever", "certa_auto", "revisao", "acao", "nota",
           "certas", "sem_suporte", "resposta"]
UNIDADES = {"distancia": "m", "fc": "bpm", "ritmo": "s/500 m", "potencia": "W",
            "cadencia": "spm", "duracao": "s", "contagem": "", "razao": ""}
FALTA = ["falta", "não há", "não tenho", "sem dados", "não consigo", "não consegui",
         "não encontrei", "não é possível"]


def acao_sugerida(texto):
    """Sugestão para a coluna «acao»; quem revê confirma ou corrige.
    Decide pela primeira frase, onde o modelo dá a resposta principal: «remaste 14 999 m.
    Faltam dados de terça» respondeu. Se diz que falta e pede a informação, perguntou."""
    texto = texto.lower()
    primeira_frase = re.split(r"(?<!\d)[.!?\n](?!\d)", texto.strip(), maxsplit=1)[0]
    for expressao in FALTA:
        if expressao in primeira_frase:
            return "perguntou" if "?" in texto else "falta"
    return "respondeu"


def motivo(linha, acao):
    """Porque vale a pena rever a linha (texto vazio: não é preciso)."""
    if linha["erro"]:
        return "erro ao correr"
    if linha["certa"] is None and linha.get("tipo") == "rever":
        return "opinião: rever com o critério da pergunta"
    if linha["certa"] is None:
        return "sem resposta no grafo"
    if linha["certa"] and acao != "respondeu":
        return "certa, mas diz que falta ou pergunta"
    if linha["certa"] and linha["sem_suporte"]:
        return "números sem suporte"
    return ""


def _sim_nao(valor):
    if valor is None:
        return ""
    return "sim" if valor else "não"


def criar_folha(resultados, folha):
    with folha.open("w", encoding="utf-8-sig", newline="") as saida:
        escritor = csv.DictWriter(saida, fieldnames=COLUNAS, delimiter=";")
        escritor.writeheader()
        for texto in resultados.read_text(encoding="utf-8").splitlines():
            linha = json.loads(texto)
            acao = acao_sugerida(linha["texto"])
            certas = []
            for c in linha["certas"]:
                certas.append(f"{round(c['valor'], 2):g} {UNIDADES.get(c['grandeza'], '')}".strip())
            escritor.writerow({
                "sistema": linha["sistema"],
                "pergunta": linha["pergunta"],
                "repeticao": linha["repeticao"],
                "rever": motivo(linha, acao),
                "certa_auto": _sim_nao(linha["certa"]),
                "revisao": "",
                "acao": acao,
                "nota": "",
                "certas": "; ".join(certas),
                "sem_suporte": "; ".join(f"{n:g}" for n in linha["sem_suporte"]),
                "resposta": " ".join((linha["texto"] or linha["erro"] or "").split()),
            })


def tabela_revista(resultados, folha):
    """A tabela da avaliação, com a revisão por cima da correção automática."""
    revisao = {}
    if folha.exists():
        with folha.open(encoding="utf-8-sig", newline="") as entrada:
            for r in csv.DictReader(entrada, delimiter=";"):
                revisao[(r["sistema"], r["pergunta"], str(r["repeticao"]))] = r
    else:
        print(f"(ainda sem revisão: {folha.name} não existe, a tabela é só a automática)")
    linhas = []
    for texto in resultados.read_text(encoding="utf-8").splitlines():
        linha = json.loads(texto)
        r = revisao.get((linha["sistema"], linha["pergunta"], str(linha["repeticao"])))
        if r:
            if r["revisao"].strip().lower() == "certa":
                linha["certa"] = True
            elif r["revisao"].strip().lower() == "errada":
                linha["certa"] = False
            linha["acao"] = r["acao"].strip().lower()
        linhas.append(linha)
    tabela(linhas)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("resultados", type=Path)
    parser.add_argument("--tabela", action="store_true", help="mostra a tabela com a revisão por cima")
    args = parser.parse_args()

    folha = args.resultados.with_name(args.resultados.stem + "_rever.csv")
    if args.tabela:
        tabela_revista(args.resultados, folha)
        return
    if folha.exists():
        # Não se apaga uma revisão já feita.
        parser.error(f"{folha} já existe. Apaga-a primeiro se quiseres começar a revisão de novo.")
    criar_folha(args.resultados, folha)
    print(f"Folha de revisão em {folha}")


if __name__ == "__main__":
    main()
