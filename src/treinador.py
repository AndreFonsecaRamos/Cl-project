"""O treinador: o LLM responde chamando consultas ao grafo.

Cada consulta feita fica registada como evidência da resposta.

    python -m src.treinador "Quantos metros remei de 17 a 23 de novembro de 2025?"
    python -m src.treinador --hoje 2025-11-24 "Como correu a semana passada?"
"""

import argparse
import json
import re
import time
from datetime import date
from pathlib import Path

from src import consultas, llm
from src.baselines.b3 import B3

PROMPT = Path(__file__).resolve().parents[1] / "prompts" / "treinador.md"
AVISO_SEM_CONSULTA = "Ainda não consultaste os dados. Usa as ferramentas antes de responder."
SUSPENSAO = "Não consegui obter os dados do grafo para responder a esta pergunta."

# Consultas que o LLM pode pedir. Todas recebem um período (inicio e fim).
CONSULTAS = {
    "periodo_sessoes": {
        "funcao": consultas.periodo_sessoes,
        "descricao": (
            "Lista as sessões de um período, com data, fim, distância, duração, ritmo/500 m, potência, "
            "FC média e cadência. Um valor null indica que não há leitura."
        ),
    },
    "periodo_volume": {
        "funcao": consultas.periodo_volume,
        "descricao": "Total de metros, de tempo e nº de sessões de um período.",
    },
    "periodo_plano": {
        "funcao": consultas.periodo_plano,
        "descricao": "Lista os treinos planeados num período, com data, descrição, fonte e notas.",
    },
    "periodo_intervalos": {
        "funcao": consultas.periodo_intervalos,
        "descricao": (
            "Lista os intervalos por sessão com distância, duração ativa, ritmo por 500 m, "
            "potência, cadência e FC média, mínima e máxima. variacao_fc_bpm e variacao_potencia_w "
            "são a média do último terço menos a do primeiro, em bpm e watts. "
            "Um valor null indica falta de dados."
        ),
    },
}


def _ferramenta(nome, descricao):
    """Formato que o Ollama espera para mostrar uma consulta ao LLM."""
    dia = {"type": "string", "description": "AAAA-MM-DD, incluído"}
    return {
        "type": "function",
        "function": {
            "name": nome,
            "description": descricao,
            "parameters": {
                "type": "object",
                "properties": {"inicio": dia, "fim": dia},
                "required": ["inicio", "fim"],
            },
        },
    }


# As mesmas consultas, no formato que o Ollama envia ao LLM.
FERRAMENTAS = []
for nome, consulta in CONSULTAS.items():
    FERRAMENTAS.append(_ferramenta(nome, consulta["descricao"]))

# Para o que as consultas acima não dão: uma consulta SPARQL escrita por outra chamada ao LLM
# a partir do esquema do grafo, com o prompt e as regras da B3. Juntar consultas fixas e
# consultas geradas é o que melhor resulta no BYOKG-RAG em perguntas com agregações.
CONSULTA_LIVRE = "consulta_livre"
# Reflexão (como no PoG): uma resposta que diz que falta um dado, sem ter tentado a consulta_livre,
# volta uma vez ao treinador com este aviso.
DIZ_QUE_FALTA = re.compile(r"\b(faltam?|não é possível|não há (dados|registo)|não (está|estão) disponíve|não (contém|contêm|inclui|incluem|fornece|fornecem|regista|registam|devolve|devolvem))", re.IGNORECASE)
AVISO_FALTA = ("Antes de dizeres que um dado falta: as outras consultas não devolvem todas as grandezas do grafo. "
               "Pede-o à consulta_livre, com as datas e as contas de que precisas. Se ela também não o devolver, "
               "responde com o que as outras consultas já mostraram e diz só o que ficou por confirmar.")
FERRAMENTAS.append({
    "type": "function",
    "function": {
        "name": CONSULTA_LIVRE,
        "description": (
            "Só quando nenhuma das outras consultas dá o que precisas (ex.: tabelas de alvos, "
            "segmentos do plano, papel das sessões): escreve uma consulta SPARQL ao grafo a partir "
            "do pedido e devolve a consulta e as linhas do resultado."
        ),
        "parameters": {
            "type": "object",
            "properties": {"pedido": {"type": "string", "description": "O que precisas, em português, com as datas"}},
            "required": ["pedido"],
        },
    },
})


class Treinador:
    nome = "treinador"

    def __init__(self, grafo=None, hoje=None, max_passos=6, so_consulta_livre=False, so_fixas=False,
                 reflexao=True):
        self.grafo = consultas.carregar_grafo() if grafo is None else grafo
        # Ablação: sem as consultas fixas, só com a consulta_livre (SPARQL escrito pelo LLM).
        self.ferramentas = [_com_grandezas(f, self.grafo) for f in FERRAMENTAS]
        # Ablações: só a consulta_livre; só as consultas fixas; sem a reflexão.
        if so_consulta_livre:
            self.nome = "treinador_livre"
            self.ferramentas = [f for f in self.ferramentas if f["function"]["name"] == CONSULTA_LIVRE]
        if so_fixas:
            self.nome = "treinador_fixas"
            self.ferramentas = [f for f in self.ferramentas if f["function"]["name"] != CONSULTA_LIVRE]
        self.reflexao = reflexao
        self.max_passos = max_passos
        dados = consultas.atleta_resumo(self.grafo)
        hoje = hoje or date.today()
        inicio_semana_passada, fim_semana_passada = consultas.semana_passada(hoje)
        self.escritor = B3(self.grafo, hoje)  # escreve e corre a consulta_livre

        self.prompt = PROMPT.read_text(encoding="utf-8").format(
            hoje=hoje.isoformat(),
            sessoes=dados["sessoes"],
            primeira=dados["primeira"],
            ultima=dados["ultima"],
            inicio_semana_passada=inicio_semana_passada.isoformat(),
            fim_semana_passada=fim_semana_passada.isoformat(),
        )

    def responder(self, pergunta):
        """O LLM pede consultas, nós corremo-las e devolvemos-lhe os resultados,
        até ele responder sem pedir mais nada."""
        inicio = time.perf_counter()
        conversa = [
            {"role": "system", "content": self.prompt},
            {"role": "user", "content": pergunta},
        ]
        evidencias = []
        rejeitadas = []
        refletiu = False

        for chamadas in range(1, self.max_passos + 1):
            mensagem = llm.conversar(conversa, self.ferramentas)
            conversa.append(mensagem)

            pedidos = mensagem.get("tool_calls")
            if not pedidos:
                texto = mensagem.get("content", "").strip()
                if self.reflexao and evidencias and not refletiu and self._deve_refletir(texto, evidencias):
                    refletiu = True
                    conversa.append({"role": "user", "content": AVISO_FALTA})
                    continue
                if evidencias:
                    resposta = _resposta(texto, evidencias, chamadas, inicio, rejeitadas=rejeitadas)
                    resposta["reflexao"] = refletiu
                    return resposta
                # Decisão no fim: uma resposta sem nenhuma consulta ao grafo não é aceite.
                # À segunda vez, o treinador suspende em vez de responder.
                rejeitadas.append(texto)
                if len(rejeitadas) == 2:
                    return _resposta(SUSPENSAO, evidencias, chamadas, inicio, rejeitadas=rejeitadas)
                conversa.append({"role": "user", "content": AVISO_SEM_CONSULTA})
                continue

            for pedido in pedidos:
                nome = pedido["function"]["name"]
                argumentos = pedido["function"].get("arguments") or {}
                resultado = self._consultar(nome, argumentos)
                evidencias.append({"ferramenta": nome, "argumentos": argumentos, "resultado": resultado})
                conversa.append({
                    "role": "tool",
                    "tool_name": nome,
                    "content": json.dumps(resultado, ensure_ascii=False),
                })

        erro = f"Sem resposta final ao fim de {self.max_passos} chamadas."
        return _resposta("", evidencias, self.max_passos, inicio, erro, rejeitadas)

    def _deve_refletir(self, texto, evidencias):
        """A resposta diz que falta um dado e a consulta_livre existe, mas ainda não foi tentada."""
        tem_livre = any(f["function"]["name"] == CONSULTA_LIVRE for f in self.ferramentas)
        tentou = any(e["ferramenta"] == CONSULTA_LIVRE for e in evidencias)
        return tem_livre and not tentou and DIZ_QUE_FALTA.search(texto) is not None

    def _consultar(self, nome, argumentos):
        if nome == CONSULTA_LIVRE:
            return self.escritor.consultar(argumentos.get("pedido", ""))
        if nome not in CONSULTAS:
            return {"erro": f"Consulta desconhecida: {nome}"}
        funcao = CONSULTAS[nome]["funcao"]
        try:
            return funcao(self.grafo, **argumentos)
        except (TypeError, ValueError) as e:
            return {"erro": str(e)}


def _com_grandezas(ferramenta, grafo):
    """A consulta_livre com a lista das grandezas medidas que o grafo guarda, para o LLM saber
    que pode pedir as que as outras consultas não devolvem (ex.: calorias, drag factor)."""
    if ferramenta["function"]["name"] != CONSULTA_LIVRE:
        return ferramenta
    grandezas = ", ".join(sorted(str(p).split("#")[-1] for (p,) in grafo.query(
        "PREFIX sosa: <http://www.w3.org/ns/sosa/> SELECT DISTINCT ?p WHERE { ?o sosa:observedProperty ?p }")))
    descricao = ferramenta["function"]["description"] + f" O grafo guarda, de cada sessão ou série: {grandezas}."
    return {**ferramenta, "function": {**ferramenta["function"], "description": descricao}}


def _resposta(texto, evidencias, chamadas, inicio, erro=None, rejeitadas=()):
    return {
        "texto": texto,
        "evidencias": evidencias,
        # A consulta_livre gasta mais uma chamada ao LLM, a que escreve a consulta.
        "chamadas_llm": chamadas + sum(1 for e in evidencias if e["ferramenta"] == CONSULTA_LIVRE),
        "segundos": round(time.perf_counter() - inicio, 1),
        "erro": erro,
        "rejeitadas": list(rejeitadas),  # respostas recusadas por não terem consultado o grafo
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("pergunta")
    parser.add_argument("--hoje", type=date.fromisoformat)
    args = parser.parse_args()

    resposta = Treinador(hoje=args.hoje).responder(args.pergunta)
    print(resposta["texto"] or f"[erro] {resposta['erro']}")
    print(f"\n({resposta['chamadas_llm']} chamadas ao LLM, {resposta['segundos']} s)")
    for e in resposta["evidencias"]:
        print(f"- {e['ferramenta']}({e['argumentos']})")
