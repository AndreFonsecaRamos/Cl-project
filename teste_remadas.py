import csv
from pathlib import Path
from statistics import pstdev
from src.remadas import potencia_por_ritmo, variacao_entre_tercos


ficheiro = Path(__file__).resolve().parent / "data" / "raw" / "concept2" / "remadas_122419462.csv"
duracao_serie = 7124  # décimos de segundo
distancia_serie = 30000  # decímetros

primeira_serie = []
frequencias_cardiacas = []
tempo_anterior = distancia_anterior = 0

with ficheiro.open(encoding="utf-8", newline="") as entrada:
    for linha in csv.DictReader(entrada):
        tempo = int(linha["t"])
        distancia = int(linha["d"])
        ritmo = int(linha["p"])

        if tempo < tempo_anterior and distancia < distancia_anterior:
            break

        if tempo <= duracao_serie and 0 < distancia <= distancia_serie:
            if ritmo > 0:
                potencia = potencia_por_ritmo(ritmo)
                primeira_serie.append((tempo, distancia, potencia))
            fc = int(linha.get("hr") or 0)
            if fc > 0:
                frequencias_cardiacas.append((tempo, fc))

        tempo_anterior = tempo
        distancia_anterior = distancia

potencias = [potencia for _, _, potencia in primeira_serie]
variacao_potencia = variacao_entre_tercos(
    [(tempo, potencia) for tempo, _, potencia in primeira_serie], duracao_serie
)
variacao_fc = variacao_entre_tercos(frequencias_cardiacas, duracao_serie)

print(f"Primeira serie: {len(primeira_serie)} remadas")
print(f"Desvio-padrao da potencia: {pstdev(potencias):.2f} W")
if variacao_potencia is not None:
    print(f"Diferenca entre o ultimo e o primeiro terco: {variacao_potencia:+.2f} W")
if variacao_fc is None:
    print("FC: faltam leituras no primeiro ou no ultimo terco.")
else:
    print(f"Diferenca de FC entre o ultimo e o primeiro terco: {variacao_fc:+.2f} bpm")

# Z2, Z3 e Z4 são rótulos do exemplo de prescrição.
print("\nDivisao por quilometro com o plano de exemplo")
for inicio_m, fim_m, zona in [(0, 1000, "Z2"), (1000, 2000, "Z3"), (2000, 3000, "Z4")]:
    remadas = [
        potencia
        for _, distancia, potencia in primeira_serie
        if inicio_m * 10 < distancia <= fim_m * 10
    ]
    print(f"{zona} ({inicio_m}-{fim_m} m): {len(remadas)} remadas")
