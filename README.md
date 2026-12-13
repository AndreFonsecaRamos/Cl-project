# RowingKG Coach

A rowing coach grounded in a knowledge graph. Knowledge and Language project (MEI, University of
Coimbra, 2026/27), by two students (names removed for submission).

The coach answers questions about an athlete's training through SPARQL queries over an RDF graph
(SOSA vocabulary), checks the athlete's reports against the data and labels each claim as
agreement, contradiction or gap, and prescribes the training week from the club's plans. It is
compared with three baselines: the data in the prompt (B1), vector RAG (B2) and a single generated
SPARQL query (B3).

The report is submitted separately. The index of all evaluation runs, with the status of each
one (final, supporting, superseded), is in `eval/RESULTADOS.md`.

The code, prompts and internal notes are in Portuguese, the athlete's language.

This copy has no personal names. The two coaches are called *treinador 1* (plan `plano1`, season
2024/25) and *treinador 2* (plan `plano2`, season 2025/26). The club's original PDFs and images
are not included because they list other athletes. Their content is already transcribed in
`config/modelos/*.yaml` and `data/raw/planos/semana_validada_*.json`, so the graph can still be
rebuilt from this repository.

## How it was evaluated

All systems use the same local model (qwen3.5:27b, temperature 0) and can reach the same data.

- **Questions.** Three sets kept apart: development (all tuning), validation (25 questions,
  errors analysed and fixed) and a blind test of 22 questions written by the athlete without
  seeing any answer, run once with frozen code. Numerical answers are graded automatically
  against a SPARQL query written by hand, with tolerances set by the athlete; opinion and
  missing-data questions were graded blind by the athlete. To compare the coach with B3 on a
  larger sample, 60 more questions were generated from the graph.
- **Conflicts.** 6 real reports (18 claims labelled agreement, contradiction or gap) and 18
  synthetic reports at the three conflict levels of JUICE (none, substitution, coherent).
  Macro-F1, in the full pipeline and with the claims given.
- **Prescription.** The athlete rated five prescribed weeks from 1 to 5.
- **Ablations.** Fixed queries only, generated query only, and no reconciliation of reports.

## Main results

| | Coach | B3 | B1 | B2 |
|---|---|---|---|---|
| Blind test, correct answers (of 22) | **12** | 6 | 5 | 1 |
| KG-generated questions (of 60) | **54** | 41 | - | - |
| Conflicts, macro-F1 (pipeline) | **0.57** | - | 0.44 | 0.31 |
| Coherent false reports detected (of 6) | **6** | - | 6 | 0 |
| Time per answer, blind test | 42 s | 63 s | 125 s | 15 s |

The difference between the coach and B3 is not significant on the blind test (McNemar, p = 0.07)
but is on the 60 generated questions (p = 0.011), where all of it comes from comparisons between
two sessions. A variant with only the fixed queries ties with the full coach on the blind test.
The athlete rated the weekly prescriptions 4.2/5, and 4.6/5 after the rules he pointed out were
fixed. All results come from a single athlete, who is also an author and the evaluator; the
report discusses this and the other limitations.

## Structure

| Folder or file | Contents |
|---|---|
| `ontologia.ttl` | The `remo:` vocabulary on top of SOSA |
| `data/raw/` | Source data: Concept2 sessions and stroke-by-stroke CSV files, club plans |
| `data/generated/` | The graph in Turtle, built by the converters |
| `config/` | Coaches' target tables, session bank and levels for the weekly prescription |
| `sparql/` | The coach's fixed queries |
| `prompts/` | Prompts of the coach, the baselines and the report reading steps |
| `src/` | Converters, coach, conflict reconciliation, prescription and baselines (`src/baselines/`) |
| `eval/` | Question and report sets, SPARQL gold answers (`eval/certas/`), evaluation scripts |
| `eval/resultados/` | Final and supporting runs (the others are not in the repository) |
| `demo/` | Demo of the coach next to the baselines |
| `docs/` | Report, proposal, literature review and decision notes |

## Requirements

- Python 3 (tested with 3.14) and `pip install -r requirements.txt`.
- [Ollama](https://ollama.com) running locally, with the models:

```
ollama pull qwen3.5:27b   # model used for the results in the report
ollama pull qwen3.5:9b    # model used during development
ollama pull bge-m3        # embeddings for baseline B2
```

The model is chosen with the `RKG_MODELO` variable. The default is `qwen3.5:9b`; the results in
the report use `RKG_MODELO=qwen3.5:27b`.

## Building the graph

```
python -m src.convert_tabelas   # target tables: config/modelos/*.yaml -> data/generated/tabelas.ttl
python -m src.convert           # sessions: data/raw/concept2/sessoes.json -> data/generated/sessoes.ttl
python -m src.convert_plano     # plans: data/raw/planos/semana_validada_*.json -> data/generated/plano_*.ttl
```

The generated graph is already in `data/generated/`, so this step is only needed after changing
the data or the converters.

## Using the coach

Questions and reports are written in Portuguese.

```
# questions
python -m src.treinador "Quantos metros remei de 17 a 23 de novembro de 2025?"
python -m src.treinador --hoje 2025-11-24 "Como correu a semana passada?"

# athlete's report: claims and their labels
python -m src.conflitos 2025-02-05 "Fiz tudo como está no plano de treino."

# adjustment of the next session to a report
python -m src.prescricao 2025-02-05 --data-relato 2025-02-04 --relato "Não me estava a sentir tão bem."

# weekly prescription (no LLM) and checking a club week
python -m src.semana 2026-12-14 --prova 2027-03-01
python -m src.semana --verificar 2025-11-17

# the coach and the baselines side by side
python -m demo.demo
```

## Reproducing the evaluation

All commands with `RKG_MODELO=qwen3.5:27b`. Each run writes a file to `eval/resultados/`.

| Evaluation | Command |
|---|---|
| Blind test (22 questions) | `python -m eval.avaliar eval/perguntas_teste.json` |
| Validation (25 questions) | `python -m eval.avaliar eval/perguntas.json` |
| KG-generated questions (60) | `python -m eval.avaliar eval/perguntas_geradas.json --sistemas treinador b3` |
| Ablations on questions | `python -m eval.avaliar eval/perguntas_teste.json --sistemas treinador_fixas treinador_livre` |
| Conflicts, real reports | `python -m eval.avaliar_conflitos --conjunto avaliacao` (pipeline) and `--modo isolada` |
| Conflicts, ablation | `python -m eval.avaliar_conflitos --conjunto avaliacao --sistemas treinador_sem_reconciliacao` |
| Synthetic reports (JUICE levels) | `python -m eval.avaliar_sinteticos` |
| Free query on its own | `python -m eval.avaliar_consulta_livre` |
| Sheet of prescribed weeks | `python -m eval.prescricoes_semana` |

Opinion and missing-data questions are not graded automatically: `python -m eval.rever` builds the
sheet for blind review, and the sheets filled in by the athlete are in `eval/resultados/`, with
their keys kept apart. The generated questions are rebuilt with `python -m eval.gerar_perguntas_kg`.

## Data

The data belong to a single athlete, one of the authors, who gave his consent. They are
pseudonymised in the graph (`remo:atleta_A`) and must not be redistributed.

## Importing new sessions

The importers read their tokens from environment variables (PowerShell examples).

Concept2 Logbook, with an OAuth token with `results:read` access:

```powershell
$env:CONCEPT2_ACCESS_TOKEN = '<Concept2 OAuth token>'
python -m src.importar_concept2 --inicio 2026-11-01 --fim 2026-11-30
python -m src.convert
Remove-Item Env:CONCEPT2_ACCESS_TOKEN
```

The importer adds new sessions to `data/raw/concept2/sessoes.json` and downloads the stroke CSV
files, keeping existing records and local corrections.

TrainingPeaks, with a partner OAuth token with `workouts:read` access:

```powershell
$env:TRAININGPEAKS_ACCESS_TOKEN = '<TrainingPeaks OAuth token>'
python -m src.importar_trainingpeaks --inicio 2026-11-01 --fim 2026-11-30
Remove-Item Env:TRAININGPEAKS_ACCESS_TOKEN
```

The summaries are saved to `data/raw/trainingpeaks/treinos.json`, but they are not added to the
graph.
