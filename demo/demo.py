"""Demonstração: o treinador comparado com as baselines, nas perguntas e nos relatos.

    python -m demo.demo          # com o modelo de RKG_MODELO (por defeito, o de 9B)

Com a opção «t», troca-se entre todos os sistemas e só o treinador.

- Perguntas: o treinador, a B1, a B2 e a B3 respondem à mesma pergunta. Cada resposta
  é marcada ✓ ou ✗ contra a resposta certa, calculada por SPARQL (eval/certas/).
- Relatos: o treinador, a B1 e a B2 classificam as afirmações de um relato. A tabela
  mostra a classe certa e a de cada sistema; as notas mostram os números com que o
  treinador decidiu. No fim, o treinador prescreve o dia seguinte com plano, ajustado a
  esse relato (src/prescricao.py).

As perguntas e os relatos são do conjunto de desenvolvimento. Cada resultado fica em
demo/resultados/; se o LLM falhar, mostra-se o último guardado.
"""

import json
import os
import sys
from datetime import date
from pathlib import Path

from eval import avaliar
from eval.avaliar_extracao import emparelhar
from src import consultas, llm
from src.baselines.b1 import B1
from src.baselines.b2 import B2
from src.conflitos import Classificador
from src.prescricao import Prescritor, proximo_dia_com_plano

PASTA = Path(__file__).resolve().parent
RESULTADOS = PASTA / "resultados"
RAIZ = PASTA.parent

# Perguntas de desenvolvimento que mostram as diferenças entre os sistemas.
PERGUNTAS = [
    "metros_semana_passada",
    "sessoes_metros_marco_2025",
    "volume_planeado_registado_17_23_nov",
    "metros_metades_series_18_fev_2026",
    "fc_repouso_semana",
]
# Relatos de desenvolvimento: uma contradição, verificações nos dados, cansaço entre séries
# e séries sem registo.
RELATOS = ["relato_14", "relato_09", "relato_15", "relato_03"]

SISTEMAS_PERGUNTAS = ["treinador", "b1", "b2", "b3"]
SISTEMAS_RELATOS = ["treinador", "b1", "b2"]

_CORES = {
    "titulo": "1;36",  # ciano, negrito
    "pergunta": "1;33",  # amarelo, negrito
    "certo": "32",  # verde
    "errado": "31",  # vermelho
    "discreto": "2",  # cinzento
}
_COM_COR = sys.stdout.isatty() and "NO_COLOR" not in os.environ


def cor(texto, estilo):
    return f"\033[{_CORES[estilo]}m{texto}\033[0m" if _COM_COR else texto


def marca(certa):
    if certa is None:
        return cor("·", "discreto")
    return cor("✓", "certo") if certa else cor("✗", "errado")


def curto(texto, tamanho):
    texto = " ".join(texto.split())
    return texto if len(texto) <= tamanho else texto[: tamanho - 1] + "…"


class Sistemas:
    """Cria cada sistema uma vez e reutiliza-o (a B2 calcula os vetores ao ser criada)."""

    def __init__(self):
        self.grafo = consultas.carregar_grafo()
        self._criados = {}

    def para_pergunta(self, sistema, hoje):
        chave = (sistema, hoje)
        if chave not in self._criados:
            self._criados[chave] = avaliar.criar(sistema, self.grafo, hoje)
        return self._criados[chave]

    def para_relato(self, sistema):
        chave = (sistema, "relatos")
        if chave not in self._criados:
            criar = {"treinador": lambda: Classificador(self.grafo), "b1": B1, "b2": B2}[sistema]
            self._criados[chave] = criar()
        return self._criados[chave]

    def prescritor(self):
        if "prescritor" not in self._criados:
            self._criados["prescritor"] = Prescritor(self.grafo)
        return self._criados["prescritor"]


def correr(nome, funcao):
    """Corre o sistema e guarda o resultado; se o LLM falhar, devolve o último guardado."""
    ficheiro = RESULTADOS / f"{nome}.json"
    try:
        resultado = funcao()
    except (OSError, RuntimeError, ValueError) as e:
        print(cor(f"  [o LLM falhou: {e}]", "errado"))
        if not ficheiro.exists():
            return None
        print(cor("  (resultado guardado anteriormente)", "discreto"))
        return json.loads(ficheiro.read_text(encoding="utf-8"))
    RESULTADOS.mkdir(exist_ok=True)
    ficheiro.write_text(json.dumps(resultado, ensure_ascii=False, indent=2, default=str), encoding="utf-8")
    return resultado


# --- Perguntas ----------------------------------------------------------------------

def comparar_pergunta(sistemas, pergunta, nomes):
    hoje = date.fromisoformat(pergunta["hoje"])
    print(cor(f"\n> {pergunta['pergunta']}", "pergunta"), cor(f"(hoje: {hoje:%d/%m/%Y})", "discreto"))
    certas = avaliar.respostas_certas(sistemas.grafo, pergunta)
    if certas:
        valores = ", ".join(f"{c['coluna']} = {c['valor']:g}" for c in certas)
        print(cor(f"Resposta certa (SPARQL): {valores}", "discreto"))
    elif pergunta["tipo"] == "sem_resposta":
        print(cor("O grafo não tem estes dados: o certo é dizer que falta ou perguntar.", "discreto"))

    for sistema in nomes:
        print(cor(f"\n[{sistema}]", "titulo"))
        resposta = correr(
            f"{pergunta['id']}_{sistema}",
            lambda: sistemas.para_pergunta(sistema, hoje).responder(pergunta["pergunta"]),
        )
        if resposta is None:
            continue
        certa = avaliar.exatidao(certas, resposta["texto"])["certa"]
        print(f"{marca(certa)} {curto(resposta['texto'], 400)}")
        chamadas = resposta["chamadas_llm"]
        detalhe = f"{chamadas} {'chamada' if chamadas == 1 else 'chamadas'} ao LLM, {resposta['segundos']} s"
        if resposta.get("evidencias"):
            ferramentas = ", ".join(e["ferramenta"] for e in resposta["evidencias"])
            detalhe += f"; consultas: {ferramentas}"
        print(cor(f"  ({detalhe})", "discreto"))


# --- Relatos ------------------------------------------------------------------------

def classes_por_afirmacao(relato, previstas):
    """A classe que o sistema deu a cada afirmação certa (pelo trecho), ou None."""
    classes = [None] * len(relato["afirmacoes"])
    for prevista, par in zip(previstas, emparelhar(relato["texto"], relato["afirmacoes"], previstas)):
        if par is not None and classes[par] is None:
            classes[par] = prevista["classe"]
    return classes


def comparar_relato(sistemas, relato, nomes):
    data = date.fromisoformat(relato["data"])
    print(cor(f"\n> Relato de {data:%d/%m/%Y}:", "pergunta"), relato["texto"])
    afirmacoes = [{"trecho": a["trecho"], "tipo": a["tipo"]} for a in relato["afirmacoes"]]

    resultados = {}
    for sistema in nomes:
        print(cor(f"  a correr {sistema}…", "discreto"))
        resultados[sistema] = correr(
            f"{relato['id']}_{sistema}",
            lambda: sistemas.para_relato(sistema).classificar_relato(data, relato["texto"], afirmacoes),
        )

    colunas = [s for s in nomes if resultados[s]]
    classes = {s: classes_por_afirmacao(relato, resultados[s]["afirmacoes"]) for s in colunas}
    print()
    print(f"{'Afirmação':44} {'certa':12}" + "".join(f"{s:15}" for s in colunas))
    for i, certa in enumerate(relato["afirmacoes"]):
        linha = f"{curto('«' + certa['trecho'] + '»', 43):44} {certa['classe']:12}"
        for s in colunas:
            prevista = classes[s][i] or "—"
            linha += f"{marca(prevista == certa['classe'])} {prevista:13}"
        print(linha)

    certas_verificacoes = sorted(f"{v['tipo']}: {v['classe']}" for v in relato["verificacoes"]) or ["nenhuma"]
    print(cor("\nO que os dados mostram e o relato não diz:", "discreto"))
    print(f"    {'certa':10} {'; '.join(certas_verificacoes)}")
    for s in colunas:
        previstas = sorted(f"{v['tipo']}: {v['classe']}" for v in resultados[s]["verificacoes"]) or ["nenhuma"]
        print(f"  {marca(previstas == certas_verificacoes)} {s:10} {'; '.join(previstas)}")

    if resultados.get("treinador"):
        print(cor("\nComo o treinador decidiu (dados do grafo):", "discreto"))
        for a in resultados["treinador"]["afirmacoes"]:
            print(cor(f"  «{curto(a['trecho'], 40)}» → {a['classe']}: {a['nota']}", "discreto"))
        for v in resultados["treinador"]["verificacoes"]:
            print(cor(f"  {v['tipo']}: {v['classe']}: {v['nota']}", "discreto"))
        mostrar_prescricao(sistemas, data, relato["texto"], resultados["treinador"])


def mostrar_prescricao(sistemas, data, texto, classificado):
    """A prescrição do dia seguinte com plano, ajustada ao relato já classificado."""
    dia = proximo_dia_com_plano(sistemas.grafo, data)
    print(cor("\nPrescrição do treinador para o treino seguinte:", "titulo"))
    if dia is None:
        print("Não há plano no grafo para os dias seguintes: não prescrevo.")
        return
    print(sistemas.prescritor().prescrever(dia, data, texto, classificado)["texto"])


def relato_livre(sistemas):
    """Um relato escrito na hora: só o treinador, que separa as afirmações sozinho."""
    data = date.fromisoformat(input("Data do treino (AAAA-MM-DD): ").strip())
    texto = input("Relato: ").strip()
    resultado = correr("relato_livre_treinador", lambda: sistemas.para_relato("treinador").classificar_relato(data, texto))
    if resultado is None:
        return
    for a in resultado["afirmacoes"]:
        print(f"\n«{a['trecho']}» ({a['tipo']}) → {cor(a['classe'], 'titulo')}")
        print(cor(f"  {a['nota']}", "discreto"))
    for v in resultado["verificacoes"]:
        print(f"\n{v['tipo']}: {cor(v['classe'], 'titulo')}")
        print(cor(f"  {v['nota']}", "discreto"))
    mostrar_prescricao(sistemas, data, texto, resultado)


# --- Menu ---------------------------------------------------------------------------

def main():
    perguntas = {p["id"]: p for p in json.loads((RAIZ / "eval" / "perguntas_desenvolvimento.json").read_text(encoding="utf-8"))}
    relatos = {r["id"]: r for r in json.loads((RAIZ / "eval" / "relatos.json").read_text(encoding="utf-8"))}
    itens = [("pergunta", perguntas[i]) for i in PERGUNTAS] + [("relato", relatos[i]) for i in RELATOS]
    sistemas = Sistemas()
    so_treinador = False

    while True:
        modo = "só o treinador" if so_treinador else "todos os sistemas"
        nomes_perguntas = ["treinador"] if so_treinador else SISTEMAS_PERGUNTAS
        nomes_relatos = ["treinador"] if so_treinador else SISTEMAS_RELATOS
        print(cor(f"\n=== RowingKG Coach: demonstração ({llm.MODELO}, {modo}) ===", "titulo"))
        print("Perguntas:")
        for numero, (tipo, item) in enumerate(itens, start=1):
            if tipo == "relato" and itens[numero - 2][0] == "pergunta":
                print("Relatos:")
            texto = item["pergunta"] if tipo == "pergunta" else f"{item['data']}: {item['texto']}"
            print(f"  {numero}. {curto(texto, 80)}")
        print("  p. Escrever uma pergunta")
        print("  r. Escrever um relato (só o treinador)")
        print(f"  t. Trocar para {'todos os sistemas' if so_treinador else 'só o treinador'}")
        print("  0. Sair")
        escolha = input("Escolha: ").strip().lower()

        if escolha == "0":
            break
        if escolha == "t":
            so_treinador = not so_treinador
        elif escolha == "p":
            texto = input("Pergunta: ").strip()
            if texto:
                livre = {"id": "pergunta_livre", "pergunta": texto, "hoje": date.today().isoformat(), "tipo": "rever"}
                comparar_pergunta(sistemas, livre, nomes_perguntas)
        elif escolha == "r":
            relato_livre(sistemas)
        elif escolha.isdigit() and 1 <= int(escolha) <= len(itens):
            tipo, item = itens[int(escolha) - 1]
            if tipo == "pergunta":
                comparar_pergunta(sistemas, item, nomes_perguntas)
            else:
                comparar_relato(sistemas, item, nomes_relatos)
        else:
            print(cor("Opção inválida.", "errado"))


if __name__ == "__main__":
    main()
