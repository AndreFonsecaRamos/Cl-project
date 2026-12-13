import argparse
import json
import os
from datetime import date, timedelta
from pathlib import Path

from .importacao import guardar_json, obter_json

DESTINO = Path(__file__).resolve().parents[1] / "data" / "raw" / "trainingpeaks" / "treinos.json"
API = "https://api.trainingpeaks.com/v2/workouts"


def importar(token, inicio, fim, destino=DESTINO):
    if fim < inicio:
        raise ValueError("A data final deve ser igual ou posterior à inicial.")
    anteriores = json.loads(destino.read_text(encoding="utf-8")) if destino.exists() else []
    treinos = {int(treino["Id"]): treino for treino in anteriores}
    recebidos = set()
    cursor = inicio
    while cursor <= fim:
        limite = cursor + timedelta(days=min(44, (fim - cursor).days))
        for treino in obter_json(f"{API}/{cursor.isoformat()}/{limite.isoformat()}", token):
            identificador = int(treino["Id"])
            treinos[identificador] = treino
            recebidos.add(identificador)
        if limite == fim:
            break
        cursor = limite + timedelta(days=1)
    guardar_json(destino, list(treinos.values()))
    return len(recebidos)


def main():
    parser = argparse.ArgumentParser(description="Importar resumos do calendário TrainingPeaks.")
    parser.add_argument("--inicio", type=date.fromisoformat, required=True)
    parser.add_argument("--fim", type=date.fromisoformat, required=True)
    args = parser.parse_args()
    token = os.environ.get("TRAININGPEAKS_ACCESS_TOKEN", "").strip()
    if not token:
        parser.error("Define a variável TRAININGPEAKS_ACCESS_TOKEN.")
    try:
        total = importar(token, args.inicio, args.fim)
    except (OSError, ValueError, KeyError) as erro:
        parser.exit(1, f"Importação TrainingPeaks: {erro}\n")
    print(f"{total} treinos importados para {DESTINO}.")


if __name__ == "__main__":
    main()
