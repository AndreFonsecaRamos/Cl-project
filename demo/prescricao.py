"""Para testar a prescrição entre nós: escolher um dia com plano, escrever um relato
inventado do treino anterior e ver a decisão, a prescrição e os dados em que se baseou.

    python -m demo.prescricao

Os relatos inventados servem para experimentar cada regra de docs/decisoes_prescricao.md
(por exemplo: «Estava muito cansado», «Treinei sem cinta», «Correu tudo bem»).
"""

from datetime import date, timedelta

from demo.demo import cor
from src import consultas
from src.prescricao import Prescritor, ler_plano, texto_alvo


def mostrar_plano(plano):
    print(cor("\nO plano no grafo:", "titulo"))
    print(f"  {plano['descricao']}")
    if plano["segmentos"]:
        blocos = f"{plano['blocos']:.0f} blocos de " if plano["blocos"] > 1 else ""
        print(cor(f"  {blocos}{plano['repeticoes']} repetições; descanso {plano['descanso_s']} s; segmentos:", "discreto"))
        for s in plano["segmentos"]:
            print(cor(f"    {s}", "discreto"))
    if plano["alvos"]:
        alvos = ", ".join(f"{chave}: {texto_alvo(alvo)}" for chave, alvo in plano["alvos"].items())
        print(cor(f"  Tabela de alvos: {alvos}", "discreto"))
    else:
        print(cor("  Sem tabela de alvos para este dia.", "discreto"))
    print(cor(f"  Força: {'sim' if plano['forca'] else 'não'}; água: {'sim' if plano['agua'] else 'não'}", "discreto"))


def mostrar_relato(classificado):
    print(cor("\nO relato, classificado contra os dados desse dia:", "titulo"))
    for a in classificado["afirmacoes"]:
        print(f"  «{a['trecho']}» ({a['tipo']}, {a['campos']}) → {cor(a['classe'], 'pergunta')}")
        print(cor(f"    {a['nota']}", "discreto"))
    for v in classificado["verificacoes"]:
        print(f"  {v['tipo']} → {cor(v['classe'], 'pergunta')}: {v['nota']}")
    if not classificado["afirmacoes"] and not classificado["verificacoes"]:
        print(cor("  (nada)", "discreto"))


def ultimo_treino(grafo, dia):
    """O último dia com sessões na semana antes do dia (ou a véspera, se não houver)."""
    sessoes = consultas.periodo_sessoes(grafo, dia - timedelta(days=7), dia - timedelta(days=1))
    return date.fromisoformat(sessoes[-1]["data"][:10]) if sessoes else dia - timedelta(days=1)


def testar_dia(prescritor, dia):
    sugerido = ultimo_treino(prescritor.grafo, dia)
    while True:
        entrada = input(f"\nData do último treino (Enter: {sugerido}): ").strip()
        data_relato = date.fromisoformat(entrada) if entrada else sugerido
        relato = input("Relato desse treino (Enter: sem relato): ").strip() or None
        resultado = prescritor.prescrever(dia, data_relato, relato)
        if "plano" in resultado:
            mostrar_plano(ler_plano(prescritor.grafo, dia))  # o original; a prescrição pode reduzi-lo
        if resultado["relato"]:
            mostrar_relato(resultado["relato"])
        print(cor(f"\nDecisão: {resultado['acao']}", "titulo"))
        print(resultado["texto"])
        print(cor(f"({resultado['chamadas_llm']} chamadas ao LLM, {resultado['segundos']} s)", "discreto"))
        if input("\nOutro relato para o mesmo dia? (s/N) ").strip().lower() != "s":
            return


def main():
    prescritor = Prescritor()
    dias = consultas.periodo_plano(prescritor.grafo, date(2024, 1, 1), date(2026, 12, 31))["dias"]
    while True:
        print(cor("\n=== Testar a prescrição: dias com plano no grafo ===", "titulo"))
        for numero, dia in enumerate(dias, start=1):
            print(f"  {numero:2}. {dia['data']}  {dia['descricao'][:70]}")
        print("   0. Sair")
        escolha = input("Dia a prescrever: ").strip()
        if escolha == "0":
            return
        if escolha.isdigit() and 1 <= int(escolha) <= len(dias):
            testar_dia(prescritor, date.fromisoformat(dias[int(escolha) - 1]["data"]))


if __name__ == "__main__":
    main()
