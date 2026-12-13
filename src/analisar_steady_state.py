import argparse
import json
from decimal import Decimal
from pathlib import Path

from .remadas import potencia_por_fc

PASTA = Path(__file__).resolve().parents[1] / "data" / "raw" / "concept2"


def fc_concept2_no_bloco(sessao, inicio_s, fim_s):
    inicio = Decimal(str(inicio_s)) * 10
    fim = Decimal(str(fim_s)) * 10
    cursor = duracao = soma_fc = 0
    for parcial in (sessao.get("workout") or {}).get("splits") or []:
        limite = cursor + parcial["time"]
        if limite > inicio and cursor < fim:
            fc = (parcial.get("heart_rate") or {}).get("average")
            if cursor < inicio or limite > fim or not fc or fc <= 0:
                return None
            duracao += parcial["time"]
            soma_fc += fc * parcial["time"]
        cursor = limite
    if duracao == fim - inicio:
        return round(soma_fc / duracao, 2)
    return None


def main():
    parser = argparse.ArgumentParser(description="Calcular watts por bpm num bloco contínuo.")
    parser.add_argument("sessao", type=int, help="Identificador da sessão Concept2")
    parser.add_argument("--inicio", type=float, required=True, help="Início em segundos")
    parser.add_argument("--fim", type=float, required=True, help="Fim em segundos")
    args = parser.parse_args()

    try:
        sessoes = json.loads((PASTA / "sessoes.json").read_text(encoding="utf-8"))
        sessao = next((registo for registo in sessoes if registo["id"] == args.sessao), None)
        if sessao is None:
            raise ValueError("A sessão não consta de sessoes.json.")
        if (sessao.get("workout") or {}).get("intervals"):
            raise ValueError("Escolhe uma sessão contínua.")
        if Decimal(str(args.fim)) * 10 > sessao["time"]:
            raise ValueError("O fim excede a duração da sessão.")
        ficheiro = PASTA / f"remadas_{args.sessao}.csv"
        resultado = potencia_por_fc(ficheiro, args.inicio, args.fim)
    except (OSError, ValueError) as erro:
        parser.exit(1, f"Análise: {erro}\n")

    print(json.dumps({
        "sessao": args.sessao,
        "inicio_s": args.inicio,
        "fim_s": args.fim,
        "fc_resumo_sessao_bpm": (sessao.get("heart_rate") or {}).get("average") or None,
        "fc_parciais_concept2_bpm": fc_concept2_no_bloco(sessao, args.inicio, args.fim),
        **resultado,
    }, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
