"""Métricas dos conflitos: precisão, recall e F1 por classe.

    python -m eval.metricas_conflitos eval/resultados/<corrida>.jsonl

A corrida tem uma linha por relato, com o que o sistema classificou:

    {"relato": "relato_07",
     "afirmacoes": [{"trecho": "Fiz 4 km de aquecimento", "classe": "lacuna"}, ...],
     "verificacoes": [{"tipo": "sensor", "classe": "erro_sensor"}, ...]}

As respostas certas estão em eval/relatos.json. Só contam os relatos que estão na corrida.

Afirmações (acordo, contradicao, lacuna): cada afirmação do sistema emparelha com a
certa com que o seu trecho mais se sobrepõe, como em avaliar_extracao.py. Na avaliação
isolada, o sistema recebe as afirmações certas e devolve os mesmos trechos; em cadeia,
recebe as do extrator. O cálculo é o mesmo.
- Precisão de uma classe: das afirmações que o sistema pôs nessa classe, parte que
  emparelha com uma certa da mesma classe.
- Recall de uma classe: das certas dessa classe, parte com alguma afirmação do sistema
  emparelhada e na mesma classe.

Verificações (contradicao, erro_sensor; o que o relato não diz): não têm trecho, por
isso comparam-se por tipo e classe dentro de cada relato. Ainda não se confirma que
falam da mesma série.
"""

import argparse
import json
from pathlib import Path

from eval.avaliar_extracao import emparelhar

PASTA = Path(__file__).resolve().parent
CLASSES = ["acordo", "contradicao", "lacuna"]
CLASSES_VERIFICACAO = ["contradicao", "erro_sensor"]


def nova_contagem(classes):
    contagem = {}
    for classe in classes:
        contagem[classe] = {"previstas": 0, "previstas_certas": 0, "certas": 0, "certas_achadas": 0}
    return contagem


def contar_afirmacoes(relato, previstas, contagem, confusao):
    """Soma à contagem (por classe) e à confusão (certa -> prevista) as afirmações de um relato."""
    certas = relato["afirmacoes"]
    pares = emparelhar(relato["texto"], certas, previstas)

    for prevista, par in zip(previstas, pares):
        classe = prevista["classe"]
        if classe in contagem:
            contagem[classe]["previstas"] += 1
            if par is not None and certas[par]["classe"] == classe:
                contagem[classe]["previstas_certas"] += 1
        certa = "inventada" if par is None else certas[par]["classe"]
        confusao[(certa, classe)] = confusao.get((certa, classe), 0) + 1

    for i, certa in enumerate(certas):
        contagem[certa["classe"]]["certas"] += 1
        classes_previstas = []
        for prevista, par in zip(previstas, pares):
            if par == i:
                classes_previstas.append(prevista["classe"])
        if certa["classe"] in classes_previstas:
            contagem[certa["classe"]]["certas_achadas"] += 1
        if not classes_previstas:
            chave = (certa["classe"], "não encontrada")
            confusao[chave] = confusao.get(chave, 0) + 1


def contar_verificacoes(relato, previstas, contagem):
    """Soma à contagem as verificações de um relato, emparelhadas por tipo e classe."""
    certas = relato["verificacoes"]
    chaves = set()
    for verificacao in certas + previstas:
        chaves.add((verificacao["tipo"], verificacao["classe"]))
    for tipo, classe in chaves:
        if classe not in contagem:
            continue
        n_previstas = sum(1 for v in previstas if v["tipo"] == tipo and v["classe"] == classe)
        n_certas = sum(1 for v in certas if v["tipo"] == tipo and v["classe"] == classe)
        acertos = min(n_previstas, n_certas)
        contagem[classe]["previstas"] += n_previstas
        contagem[classe]["previstas_certas"] += acertos
        contagem[classe]["certas"] += n_certas
        contagem[classe]["certas_achadas"] += acertos


def metricas(contagem):
    """Precisão, recall e F1 de cada classe (None quando não há com que calcular)."""
    resultado = {}
    for classe, c in contagem.items():
        precisao = c["previstas_certas"] / c["previstas"] if c["previstas"] else None
        recall = c["certas_achadas"] / c["certas"] if c["certas"] else None
        if recall is not None and not c["previstas"]:
            f1 = 0.0  # classe que existe nas certas mas o sistema nunca previu: conta como 0 na média
        elif precisao is None or recall is None:
            f1 = None
        elif precisao + recall == 0:
            f1 = 0.0
        else:
            f1 = 2 * precisao * recall / (precisao + recall)
        resultado[classe] = {**c, "precisao": precisao, "recall": recall, "f1": f1}
    return resultado


def avaliar(linhas):
    """Métricas de uma corrida (lista de linhas, uma por relato)."""
    relatos = {}
    for relato in json.loads((PASTA / "relatos.json").read_text(encoding="utf-8")):
        relatos[relato["id"]] = relato

    afirmacoes = nova_contagem(CLASSES)
    verificacoes = nova_contagem(CLASSES_VERIFICACAO)
    confusao = {}
    for linha in linhas:
        relato = relatos[linha["relato"]]
        contar_afirmacoes(relato, linha["afirmacoes"], afirmacoes, confusao)
        contar_verificacoes(relato, linha.get("verificacoes", []), verificacoes)

    por_classe = metricas(afirmacoes)
    f1s = [m["f1"] for m in por_classe.values() if m["f1"] is not None]
    return {
        "relatos": len(linhas),
        "afirmacoes": por_classe,
        "f1_macro": sum(f1s) / len(f1s) if f1s else None,
        "confusao": confusao,
        "verificacoes": metricas(verificacoes),
    }


def mostrar(resultado):
    def numero(valor):
        return "-" if valor is None else f"{valor:.2f}"

    def tabela(por_classe):
        print(f"{'classe':12} {'previstas':>9} {'certas':>7} {'precisão':>9} {'recall':>7} {'F1':>5}")
        for classe, m in por_classe.items():
            print(f"{classe:12} {m['previstas']:>9} {m['certas']:>7} {numero(m['precisao']):>9} "
                  f"{numero(m['recall']):>7} {numero(m['f1']):>5}")

    print(f"Afirmações ({resultado['relatos']} relatos)")
    tabela(resultado["afirmacoes"])
    print(f"F1 médio das classes: {numero(resultado['f1_macro'])}")

    colunas = CLASSES + ["não encontrada"]
    print("\nConfusão (linhas: certa; colunas: prevista)")
    print(f"{'':12}" + "".join(f"{c:>16}" for c in colunas))
    for certa in CLASSES + ["inventada"]:
        print(f"{certa:12}" + "".join(f"{resultado['confusao'].get((certa, c), 0):>16}" for c in colunas))

    print("\nVerificações (o que o relato não diz)")
    tabela(resultado["verificacoes"])


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("corrida", type=Path)
    args = parser.parse_args()
    linhas = []
    with args.corrida.open(encoding="utf-8") as ficheiro:
        for texto in ficheiro:
            if texto.strip():
                linhas.append(json.loads(texto))
    mostrar(avaliar(linhas))


if __name__ == "__main__":
    main()
