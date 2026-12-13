"""Avaliação (f) da prescrição semanal: gera semanas com src/semana.py em vários cenários e
escreve uma folha para o atleta dar a cada uma uma nota de 1 a 5.

Não usa o LLM. A folha fica em eval/resultados/<data>_semanas.md.

    python -m eval.prescricoes_semana
"""

import subprocess
import sys
from datetime import datetime
from pathlib import Path

PASTA = Path(__file__).resolve().parent
PROVA = "2026-03-07"  # prova de referência dos cenários
SESSOES = "6"  # o grafo só tem o ergómetro; o atleta faz mais sessões de remo

# (o que o cenário testa, segunda-feira, argumentos de src.semana)
CENARIOS = [
    ("Semana normal, prova a mais de 30 dias (limiar)", "2026-01-12", []),
    ("Atleta mal", "2026-01-19", ["--estado", "mal"]),
    ("Atleta doente", "2026-01-26", ["--estado", "doente"]),
    ("Prova a menos de 30 dias (VO2max)", "2026-02-09", []),
    ("Semana da prova (sábado)", "2026-03-02", []),
]


def main():
    partes = [
        "# Prescrição semanal: folha para o atleta\n",
        "Cada semana foi gerada pelo treinador (src/semana.py) com as regras da literatura, as séries",
        "do banco tiradas dos planos do clube e os watts da tabela em vigor. Para cada uma, dá uma nota",
        "de 1 a 5 (5: era o que um bom treinador mandava; 1: não faria esta semana) e, se quiseres,",
        f"uma frase. Prova de referência: {PROVA}; {SESSOES} sessões de remo por semana.\n",
    ]
    for numero, (descricao, segunda, extra) in enumerate(CENARIOS, 1):
        comando = [sys.executable, "-m", "src.semana", segunda, "--prova", PROVA, "--sessoes", SESSOES, *extra]
        saida = subprocess.run(comando, capture_output=True, text=True, cwd=PASTA.parent).stdout.strip()
        partes += [f"## {numero}. {descricao}\n", "```", saida, "```\n", "**Nota (1 a 5):** \n", "**Comentário:** \n"]
    (PASTA / "resultados").mkdir(exist_ok=True)
    folha = PASTA / "resultados" / f"{datetime.now():%Y-%m-%d_%H%M%S}_semanas.md"
    folha.write_text("\n".join(partes), encoding="utf-8")
    print(f"Folha em {folha}")


if __name__ == "__main__":
    main()
