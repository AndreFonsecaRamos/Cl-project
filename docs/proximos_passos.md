# Próximos passos até à entrega (domingo, 13/12/2026)

Estado a 11/12/2026, 18:30. Entrega do relatório no domingo; apresentação a 14, 16 ou 17/12.

## O que mudou hoje (11/12)

- **As 12 decisões estão respondidas** pelo atleta, no fim de `docs/decisoes_por_rever_atleta.md`
  (secção «Respostas do atleta, 11/12/2026»). Cinco pedem mudanças no código: 2, 3, 8, 11 e 12.
- **Prescrição semanal nova** (`src/semana.py`, sem LLM): semana inteira com 80% em base,
  2–3 sessões duras, 2–3 de força, limiar ou VO2max conforme a data da prova, taper nas 2
  semanas antes, vários atletas e modelos de zonas, teste de lactato. Regras e referências em
  `docs/decisoes_prescricao.md` (secção «Prescrição semanal»).
- Ficheiros novos: `src/semana.py`, `config/banco_series.yaml` (28 séries dos planos do treinador 2
  e do treinador 1), `config/niveis.yaml`, `sparql/tabelas_atleta.rq`. Alterado:
  `docs/decisoes_prescricao.md`, `docs/decisoes_por_rever_atleta.md`.

## Atleta

### Hoje / amanhã de manhã
- [ ] Rever os ficheiros novos e fazer **commit e push** (os 4 novos e os 2 docs alterados)
- [ ] Avisar o segundo autor (mandar-lhe esta lista)
- [ ] Confirmar no `config/banco_series.yaml` os descansos marcados «a confirmar»
      (`vo2_4x1000_v30`, `vo2_8x1_z5`)
- [ ] Confirmar na prescrição semanal: V22 conta como duro, −5% nos watts com o atleta mal,
      5 min entre blocos, véspera da prova com 30 min de base e sem força
- [ ] Experimentar: `python -m src.semana 2026-12-14 --prova 2027-03-01 --sessoes 6`
      (antes: `.\.venv\Scripts\Activate.ps1` e `pip install -r requirements.txt`)

### Sábado
- [ ] **Avaliar as prescrições semanais (métrica f):** gerar 6 semanas e dar nota a cada uma
      (1–5) e dizer o que mudava:
  - [ ] base, prova longe: `python -m src.semana 2025-11-24 --prova 2026-03-01 --sessoes 6`
  - [ ] VO2max, prova a 3 semanas: `python -m src.semana 2025-11-24 --prova 2025-12-15 --sessoes 7`
  - [ ] taper, prova a 12 dias: `python -m src.semana 2025-11-24 --prova 2025-12-06 --sessoes 7`
  - [ ] semana da prova: `python -m src.semana 2025-11-24 --prova 2025-11-29 --sessoes 7`
  - [ ] doente, tabelas do treinador 1: `python -m src.semana 2025-02-17 --prova 2025-04-01 --sessoes 6 --estado doente`
  - [ ] lactato: `python -m src.semana 2026-12-14 --prova 2027-03-01 --sessoes 6 --lactato 200,250`
- [ ] Notas às prescrições diárias (f), depois de o segundo autor congelar o código e gerar a folha
      (`python -m eval.prescricoes --conjunto todos`)
- [ ] Relatório: a tua parte (dados, conversor, ontologia, prescrição semanal) e a secção da
      prescrição semanal com a tabela de regras, a tabela dos níveis, o resultado do
      `--verificar` (semana de 17/11/2025: 82% em base, cumpre as regras) e as 5 referências

## Segundo autor

### Código (antes de congelar)
- [ ] **Ponto 2:** `coberturaFcPct` remada a remada nas sessões (hoje só apanha séries inteiras
      sem FC; usar o cálculo que já existe para os blocos contínuos)
- [x] **Ponto 3:** datas `ate` nos YAML: plano1 `2025-06-28`, plano2 `2026-07-04`; sem tabela
      entre as duas épocas; voltar a gerar `tabelas.ttl` e `sessoes.ttl`
- [~] **Ponto 8:** (o texto do Z3+ está feito; falta a data da tabela de janeiro) tabela de janeiro de 2025 só a partir dos treinos que pedem as zonas extra;
      Z3+ = «acima de Z3, mais de X W» na prescrição diária (já feito assim em `src/semana.py`)
- [ ] **Ponto 11:** «senti-me mal» também confirmado por watts abaixo da zona
- [x] **Ponto 12:** na prescrição diária, baixar os watts em vez de tirar uma série; nos casos
      graves, watts e tempo
- [ ] Ligar o relato à prescrição semanal: o classificador decide `--estado` (mal/doente) em
      vez de ser escrito à mão (usa o LLM: correr no Mac)
- [ ] Opção «semana» na demo (`demo/prescricao.py`) para a apresentação
- [ ] Atualizar a checklist (`docs/checklist.md`): entrega no domingo, prescrição semanal feita

### Avaliação
- [ ] Passar as 25 perguntas de `docs/perguntas_avaliacao_candidatas.json` para
      `eval/perguntas.json`, com as respostas certas em SPARQL (`eval/certas/`) — combinar com o
      atleta quem faz
- [ ] Confirmar que os prompts do treinador, da B1, da B2 e da B3 têm as mesmas regras comuns
- [ ] **Congelar o código** (commit) e correr a avaliação final no 27B: perguntas (4 sistemas),
      relatos (isolado e em cadeia), relatos sintéticos
- [ ] Revisão à mão (`eval/rever.py`) e (d) exatidão em função da suspensão

## Juntos

- [ ] Relatório (até 8 páginas IJCAI) com a declaração de uso de IA generativa
- [ ] Trabalho futuro no relatório: progressão de carga entre semanas, testes de lactato e força
      no grafo, escolher séries pelo histórico do atleta, n.º de sessões só conta o ergómetro,
      cobertura remada a remada (se não ficar feita)
- [ ] Apresentação (~10 min) com a demo, para 14, 16 ou 17/12

## Referências novas (prescrição semanal)

- Fiskerstrand & Seiler (2004), Scand J Med Sci Sports 14:303–310
- Seiler & Kjerland (2006), Scand J Med Sci Sports 16:49–56
- Stöggl & Sperlich (2015), Front Physiol 6:295
- Treff et al. (2017), Front Physiol 8:515
- Bosquet et al. (2007), Med Sci Sports Exerc 39(8):1358–1365
