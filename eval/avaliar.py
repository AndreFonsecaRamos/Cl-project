"""Avaliação: corre os sistemas sobre um ficheiro de perguntas e corrige as respostas.

    python -m eval.avaliar eval/perguntas_desenvolvimento.json
    python -m eval.avaliar eval/perguntas.json --sistemas treinador b1 --repeticoes 3

O modelo é o de RKG_MODELO (ver src/llm.py). Cada resposta fica numa linha de
eval/resultados/<data>_<modelo>.jsonl e no fim aparece uma tabela por sistema.

- Exatidão: cada valor certo (calculado por eval/certas/<certa>.rq) tem de aparecer
  na resposta, dentro da tolerância da sua grandeza (TOLERANCIAS). Guarda-se também
  o erro absoluto.
- Fidelidade: parte dos números da resposta que aparecem no que o LLM recebeu
  (prompt, pergunta e resultados das consultas).
- Perguntas "sem_resposta" e "rever" (de opinião, com o critério na nota) não são
  corrigidas aqui: revêem-se à mão.
"""

import argparse
import json
import re
from datetime import date, datetime
from pathlib import Path

from src import consultas, llm
from src.baselines.b1 import B1
from src.baselines.b2 import B2
from src.baselines.b3 import B3
from src.treinador import Treinador

PASTA = Path(__file__).resolve().parent
SISTEMAS = ["treinador", "b1", "b2", "b3"]
ABLACOES = ["treinador_fixas", "treinador_sem_reflexao", "treinador_livre"]
TOLERANCIA_FIDELIDADE = 0.5  # um número da resposta é suportado se estiver a ≤ 0,5 de um número recebido

# Quanto uma resposta pode falhar e ainda contar como certa (combinado com o atleta).
TOLERANCIAS = {
    "fc": 4,  # bpm
    "ritmo": 0.05,  # s/500 m: igual ao décimo do monitor
    "duracao": 0.05,  # s: igual ao décimo de segundo
    "potencia": 0.5,  # W
    "cadencia": 0,  # remadas/min
    "distancia": 0,  # m; em km aceita-se o arredondamento, exceto em séries curtas
    "contagem": 0,  # nº de sessões, de séries, …
    "razao": 0.05,  # razões como metros por remada: o décimo
}
SERIE_CURTA_M = 2000  # abaixo disto a distância tem de vir exata, mesmo dada em km

# «2:04.3» (ritmo) e «4:12:27.4» (duração) passam a segundos.
TEMPO = re.compile(r"(\d+):(\d{2})(?::(\d{2}))?(?:[.,](\d))?")
# «3 h 30 min 27 s», «1 hora e 00 minutos», «57 min 45,8 s»: duração com duas partes ou mais.
_HORAS = r"(\d+)\s*(?:h|horas?)\b"
_MINUTOS = r"(\d+)\s*(?:min|minutos?)\b"
_SEGUNDOS = r"(\d+(?:[.,]\d+)?)\s*(?:s|seg|segundos?)\b"
_SEPARADOR = r"\s*(?:e\s+|,\s*)?"
DURACAO = re.compile(rf"(?:{_HORAS}{_SEPARADOR})?(?:{_MINUTOS}{_SEPARADOR})?(?:{_SEGUNDOS})?")
# «3h 30m 26s» e «3h30m»: o «m» só conta como minutos depois das horas (sozinho é metros).
DURACAO_COMPACTA = re.compile(r"(\d+)\s*h\s*(\d+)\s*m\b(?:\s*(\d+(?:[.,]\d+)?)\s*s\b)?")
# «61 274», «61.274» (milhares) e números simples como «182.1» ou «180,8».
NUMERO = re.compile(r"\d{1,3}(?:[   ]\d{3})+(?!\d)|\d{1,3}(?:\.\d{3})+(?![\d,])|\d+(?:[.,]\d+)?")


def criar(sistema, grafo, hoje):
    if sistema == "b1":
        return B1(hoje=hoje)
    if sistema == "b2":
        return B2(hoje=hoje)
    if sistema == "b3":
        return B3(grafo, hoje=hoje)
    # Ablações do treinador: só a consulta_livre, só as consultas fixas, ou sem a reflexão.
    return Treinador(grafo, hoje=hoje, so_consulta_livre=sistema == "treinador_livre",
                     so_fixas=sistema == "treinador_fixas", reflexao=sistema != "treinador_sem_reflexao")


def respostas_certas(grafo, pergunta):
    """Valores certos da pergunta: [{"coluna", "grandeza", "valor"}]."""
    if pergunta["tipo"] in ("sem_resposta", "rever"):
        return []
    consulta = (PASTA / "certas" / f"{pergunta['certa']}.rq").read_text(encoding="utf-8")
    certas = []
    for linha in grafo.query(consulta):
        valores = linha.asdict()
        for coluna, grandeza in pergunta["grandezas"].items():
            if coluna in valores:  # numa consulta com UNION, cada linha só tem algumas colunas
                certas.append({"coluna": coluna, "grandeza": grandeza, "valor": float(valores[coluna])})
    return certas


def numeros(texto):
    """Os números de um texto. Cada um vem numa lista com as leituras possíveis
    {"valor", "folga"}: «61.274» pode ser 61274 ou 61.274, por isso dá duas leituras.
    Um valor em km passa a metros, com o arredondamento como folga:
    «61,3 km» dá 61300 m com folga de 50 m."""
    encontrados = []
    for m in TEMPO.finditer(texto):
        segundos = int(m.group(1)) * 60 + int(m.group(2))
        if m.group(3):
            segundos = segundos * 60 + int(m.group(3))
        if m.group(4):
            segundos += int(m.group(4)) / 10
        encontrados.append([{"valor": float(segundos), "folga": 0}])
    texto = TEMPO.sub(" ", texto)
    for m in DURACAO_COMPACTA.finditer(texto):
        horas, minutos, segundos = (float((g or "0").replace(",", ".")) for g in m.groups())
        encontrados.append([{"valor": horas * 3600 + minutos * 60 + segundos, "folga": 0}])
    texto = DURACAO_COMPACTA.sub(" ", texto)
    for m in DURACAO.finditer(texto):
        if _partes(m) >= 2:
            horas, minutos, segundos = (float((g or "0").replace(",", ".")) for g in m.groups())
            encontrados.append([{"valor": horas * 3600 + minutos * 60 + segundos, "folga": 0}])
    texto = DURACAO.sub(lambda m: " " if _partes(m) >= 2 else m.group(0), texto)
    for m in NUMERO.finditer(texto):
        bruto = m.group(0)
        if re.fullmatch(r"\d{1,3}(?:\.\d{3})+", bruto):
            valores = [float(bruto.replace(".", ""))]
            if bruto.count(".") == 1:
                valores.append(float(bruto))
        elif re.fullmatch(r"\d{1,3}(?:[   ]\d{3})+", bruto):
            valores = [float(re.sub(r"\D", "", bruto))]
        else:
            valores = [float(bruto.replace(",", "."))]
        leituras = []
        if re.match(r"\s?km\b", texto[m.end():]):
            casas = len(re.split(r"[.,]", bruto)[1]) if re.search(r"[.,]", bruto) else 0
            for v in valores:
                leituras.append({"valor": v * 1000, "folga": 0.5 * 10 ** (3 - casas)})
        else:
            for v in valores:
                leituras.append({"valor": v, "folga": 0})
        encontrados.append(leituras)
    return encontrados


def _partes(m):
    """Quantas partes (horas, minutos, segundos) tem uma duração escrita por extenso. As horas
    contam por duas: «1 hora» sozinha também é uma duração; «12 min» sozinhos não."""
    return sum(g is not None for g in m.groups()) + (m.group(1) is not None)


def exatidao(certas, texto, tolerancias=TOLERANCIAS):
    """Certa se todos os valores certos aparecem na resposta dentro da tolerância da sua
    grandeza. O erro absoluto é o pior dos valores certos (distância ao número mais próximo)."""
    if not certas:
        return {"certa": None, "erro_absoluto": None}
    da_resposta = []
    for leituras in numeros(texto):
        da_resposta.extend(leituras)
    if not da_resposta:
        return {"certa": False, "erro_absoluto": None}
    certa = True
    pior = 0.0
    for c in certas:
        menor_erro = None
        dentro = False
        for leitura in da_resposta:
            erro = abs(leitura["valor"] - c["valor"])
            margem = tolerancias[c["grandeza"]]
            if c["grandeza"] == "distancia" and c["valor"] >= SERIE_CURTA_M:
                margem += leitura["folga"]
            if erro <= margem:
                dentro = True
            if menor_erro is None or erro < menor_erro:
                menor_erro = erro
        pior = max(pior, menor_erro)
        if not dentro:
            certa = False
    return {"certa": certa, "erro_absoluto": round(pior, 3)}


def fidelidade(texto, recebido):
    """Parte dos números da resposta que aparecem no que o LLM recebeu."""
    disponiveis = []
    for leituras in numeros(recebido):
        for leitura in leituras:
            disponiveis.append(leitura["valor"])
    da_resposta = numeros(texto)
    if not da_resposta:
        return {"fidelidade": None, "sem_suporte": []}
    sem_suporte = []
    for leituras in da_resposta:
        suportado = False
        for leitura in leituras:
            for d in disponiveis:
                if abs(leitura["valor"] - d) <= TOLERANCIA_FIDELIDADE + leitura["folga"]:
                    suportado = True
        if not suportado:
            sem_suporte.append(leituras[0]["valor"])
    return {"fidelidade": round(1 - len(sem_suporte) / len(da_resposta), 3), "sem_suporte": sem_suporte}

# Guarda o que o LLM recebe (prompt, pergunta e resultados das consultas, sem as suas
# próprias mensagens), para medir a fidelidade igual em todos os sistemas.
recebido = []
_conversar = llm.conversar


def _conversar_e_guardar(mensagens, *args, **kwargs):
    for m in mensagens:
        if m.get("role") != "assistant":
            recebido.append(m.get("content") or "")
    return _conversar(mensagens, *args, **kwargs)


llm.conversar = _conversar_e_guardar


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("perguntas", type=Path)
    parser.add_argument("--sistemas", nargs="+", default=SISTEMAS, choices=SISTEMAS + ABLACOES)
    parser.add_argument("--repeticoes", type=int, default=1)
    parser.add_argument("--so-automaticas", action="store_true",
                        help="só as perguntas com resposta certa por SPARQL (sem as de opinião e sem dados)")
    args = parser.parse_args()

    perguntas = json.loads(args.perguntas.read_text(encoding="utf-8"))
    tolerancias = TOLERANCIAS
    if isinstance(perguntas, dict):  # um conjunto com tolerâncias próprias
        tolerancias = {**TOLERANCIAS, **perguntas["tolerancias"]}
        perguntas = perguntas["perguntas"]
    if args.so_automaticas:
        perguntas = [p for p in perguntas if p["tipo"] not in ("sem_resposta", "rever")]
    grafo = consultas.carregar_grafo()
    (PASTA / "resultados").mkdir(exist_ok=True)
    agora = datetime.now().strftime("%Y-%m-%d_%H%M%S")
    saida = PASTA / "resultados" / f"{agora}_{llm.MODELO.replace(':', '-')}.jsonl"

    linhas = []
    sistemas_criados = {}  # (sistema, hoje) -> sistema; a B2 demora a indexar
    with saida.open("w", encoding="utf-8") as ficheiro:
        for sistema in args.sistemas:
            for p in perguntas:
                certas = respostas_certas(grafo, p)
                chave = (sistema, p["hoje"])
                if chave not in sistemas_criados:
                    sistemas_criados[chave] = criar(sistema, grafo, date.fromisoformat(p["hoje"]))
                for repeticao in range(1, args.repeticoes + 1):
                    recebido.clear()
                    try:
                        resposta = sistemas_criados[chave].responder(p["pergunta"])
                    except Exception as e:  # o LLM ou a consulta falharam: regista e segue
                        resposta = {"texto": "", "chamadas_llm": None, "segundos": None, "erro": str(e)}
                    linha = {
                        "sistema": sistema,
                        "modelo": llm.MODELO,
                        "pergunta": p["id"],
                        "grupo": p["grupo"],
                        "tipo": p["tipo"],
                        "repeticao": repeticao,
                        "texto": resposta["texto"],
                        "certas": certas,
                        **exatidao(certas, resposta["texto"], tolerancias),
                        **fidelidade(resposta["texto"], "\n".join(recebido)),
                        "chamadas_llm": resposta.get("chamadas_llm"),
                        "segundos": resposta.get("segundos"),
                        "erro": resposta.get("erro"),
                        "detalhe": resposta,
                    }
                    ficheiro.write(json.dumps(linha, ensure_ascii=False, default=str) + "\n")
                    ficheiro.flush()
                    linhas.append(linha)
                    print(f"{sistema:9} {p['id']:28} certa={linha['certa']} fidelidade={linha['fidelidade']}")

    tabela(linhas)
    print(f"\nResultados em {saida}")


def tabela(linhas):
    print(f"\n{'sistema':10} {'respostas':>9} {'exatidão':>9} {'fidelidade':>10} {'suspensão':>9} {'chamadas':>9} {'segundos':>9}")
    for sistema in dict.fromkeys(l["sistema"] for l in linhas):
        do_sistema = [l for l in linhas if l["sistema"] == sistema]
        if not do_sistema:
            continue
        corrigidas = [l for l in do_sistema if l["certa"] is not None]
        certas = [l for l in corrigidas if l["certa"]]
        fids = [l["fidelidade"] for l in do_sistema if l["fidelidade"] is not None]
        chamadas = [l["chamadas_llm"] for l in do_sistema if l["chamadas_llm"] is not None]
        segundos = [l["segundos"] for l in do_sistema if l["segundos"] is not None]
        com_acao = [l for l in do_sistema if l.get("acao")]  # só depois da revisão (eval/rever.py)
        nao_respondeu = [l for l in com_acao if l["acao"] != "respondeu"]
        exat = f"{len(certas)}/{len(corrigidas)}" if corrigidas else "-"
        fid = f"{sum(fids) / len(fids):.2f}" if fids else "-"
        cham = f"{sum(chamadas) / len(chamadas):.1f}" if chamadas else "-"
        seg = f"{sum(segundos) / len(segundos):.1f}" if segundos else "-"
        susp = f"{len(nao_respondeu) / len(com_acao):.0%}" if com_acao else "-"
        print(f"{sistema:10} {len(do_sistema):>9} {exat:>9} {fid:>10} {susp:>9} {cham:>9} {seg:>9}")


if __name__ == "__main__":
    main()
