# Checklist do projeto

Tudo o que pedem a proposta (`docs/proposta_projeto.tex`) e o enunciado da cadeira (`../project/KL_Project_2026_2027.pdf`), com o estado a 9 dez 2026. Cada linha foi confirmada no código ou nos dados.

`[x]` feito · `[~]` em parte · `[ ]` por fazer · `[-]` trabalho futuro, explicado no relatório

## 0. Plano até à entrega

**12 dez, até congelar (à noite)**
- [x] Pontos 3, 6, 8 (texto do Z3+) e 12 do atleta; dois erros da prescrição semanal (V22 em sessões de base; tabela entre épocas)
- [ ] Ponto 11 do atleta («senti-me mal» também confirmado por watts abaixo da zona): mexe no classificador
- [x] SPARQL gerado como ferramenta do treinador (`consulta_livre`, como no BYOKG-RAG) e esquema da B3 atualizado; perguntas de desenvolvimento no 9B sem mudanças
- [x] Relatos sintéticos com os graus de conflito do JUICE: 6 cenários × 3 graus (`eval/sinteticos.json`, `eval/avaliar_sinteticos.py`)
- [ ] Regra «falta de registo ≠ não treinou» no prompt do treinador
- [ ] Decidir a temperatura (0, ou a recomendada pelo modelo com várias tentativas) e o número de repetições

**12 dez, à noite**
- [ ] Confirmar que os prompts do treinador, da B1, da B2 e da B3 têm as mesmas regras comuns
- [ ] Congelar o código: commit, e não mexer mais no sistema

**Noite de 12 e dia 13 dez**
- [ ] Passar as 25 perguntas da avaliação para `eval/perguntas.json` e escrever as respostas certas em SPARQL
- [ ] Avaliação final no 27B: perguntas (4 sistemas), relatos da avaliação (isolado e em cadeia), relatos sintéticos
- [ ] Revisão à mão das respostas (`eval/rever.py`) e (d) exatidão em função da suspensão
- [ ] Prescrições para o atleta (`python -m eval.prescricoes --conjunto todos`) e as notas dele (f)

**13 dez (entrega do relatório)**
- [ ] Relatório (até 8 páginas IJCAI), com a declaração de uso de IA generativa; os achados estão em `../notas_relatorio.md`

**14, 16 ou 17 dez**
- [ ] Apresentação (~10 min), com a demo (`python -m demo.demo`)

## À espera do atleta

- [x] Os 12 pontos de `docs/decisoes_por_rever_atleta.md`, respondidos a 11/12; falta só a data a partir da qual vale a tabela de janeiro de 2025 (ponto 8)
- [ ] Testar a prescrição (`docs/prescricao.md`)
- [ ] Notas às prescrições da avaliação (f), depois de congelar

## 1. Grafo de conhecimento (O1, Abordagem 1)

- [x] Ontologia `remo:` com SOSA (`ontologia.ttl`), revista pelo atleta a 8/12 (`docs/revisao_ontologia_atleta.md`)
- [x] Conversor Concept2 → RDF (`src/convert.py`): 153 sessões, 143 intervalos
- [x] KG pseudonimizado (`remo:atleta_A`, em `data/atleta.ttl`)
- [x] Conversor (atleta): enriquecimento do grafo com os dados do Concept2
  - Sessões:
    - [x] FC média: o resumo do Concept2 fica em `fcResumoConcept2`; a `fcMedia` é o resumo nas sessões contínuas e, nas sessões com séries, a média da FC das séries pesada pela duração, com a cobertura em `coberturaFcPct` (ponto 2 por rever pelo atleta)
    - [x] Hora: o Concept2 dá a do fim (`dataFim`); `dataInicio` é estimada (fim − duração − descanso)
    - [x] Cadência média (`stroke_rate`)
    - [x] Tipo de treino (`workout_type`) mapeado para `SessaoContinua` (com `SessaoTempoFixo` e `SessaoDistanciaFixa` por baixo) ou `SessaoIntervalos`
    - [x] Tempo total de descanso (`rest_time`), convertido para segundos
    - [x] Distância de descanso (`rest_distance`), nº de remadas, drag factor e calorias
    - FC mínima, máxima e recuperação vêm a 0: não converter
  - Intervalos:
    - [x] FC média, mínima e máxima quando há leituras válidas
    - [x] Descanso (`rest_time`)
  - Parciais:
    - [x] Distância em metros por parcial
    - [x] Tempo, cadência e FC por parcial
  - Remadas:
    - [x] Ler os CSV de remadas para calcular, por intervalo, a variação da FC (bpm) e da potência (W) entre o primeiro e o último terço. O cálculo exige leituras nos dois terços e que o número de séries coincida com o resumo.
    - [x] Guardar as duas variações no grafo e partilhar a função de cálculo com `teste_remadas.py`
    - [x] Recalcular a FC média e a potência média dos blocos contínuos a partir dos CSV, ponderadas pelo tempo das mesmas leituras válidas. Excluir saltos bruscos de FC e exigir pelo menos 80% de cobertura para publicar as médias e o rácio W/bpm.
    - [x] Comparar a FC recalculada com o resumo do Concept2 em 83 treinos contínuos completos: mediana de −3,71 bpm face ao resumo, com FC recalculada mais baixa em 71 treinos. O script `src/analisar_steady_state.py` também compara com os parciais quando cobrem o mesmo período.
    - [~] Guardar no grafo a cobertura e, quando suficiente, as médias e os W/bpm dos blocos definidos manualmente em `config/blocos_continuos.json`: o código existe, mas o ficheiro está vazio, por isso não há nenhum bloco no grafo
- [x] Tabelas de alvos: as 7 de `config/modelos/*.yaml` em `data/generated/tabelas.ttl` (`src/convert_tabelas.py`); cada sessão aponta para a tabela em vigor (`tabelaAplicada`), quando é certo qual é
  - [x] Até quando vale a última tabela de cada treinador (`ate` nos YAML): o fim de cada época, confirmado pelo atleta (treinador 1 28/06/2025, treinador 2 04/07/2026)
- [x] Plano de treino em OWL/RDF (`src/convert_plano.py`): as semanas de 17/11 e 22/12/2025 e os 10 dias de 2024/25 com relato, com séries, voga, zona (`zonaPlaneada`) e descanso
- [x] Papel de cada sessão no treino do dia (`papelNoTreino`), onde o atleta o confirmou (semana de 17/11/2025)
- [-] Regras SPARQL que classificam cada sessão numa zona: em 2025/26 só há alvos por voga, e a convenção validada com o atleta diz para não atribuir zona automaticamente

## 2. Treinador (O2, Abordagem 2)

- [x] Ciclo LLM ↔ consultas (`src/treinador.py`), e cada resposta guarda as consultas em que se baseou
- [x] Consultas: `periodo_sessoes`, `periodo_volume`, `periodo_plano`, `periodo_intervalos`, `atleta_resumo`
- [~] SPARQL gerado pelo treinador quando as consultas não chegam (`consulta_livre`, com o prompt e as regras da B3): nas 14 perguntas de desenvolvimento o 9B nunca a usou (10/11, sem mudanças); teste próprio (`eval/avaliar_consulta_livre.py`, 8 pedidos com consulta certa à mão): 9B 5/8 válidas, 2/8 certas. Falta correr no 27B e decidir se fica
- [~] Decisão no fim: responder, perguntar ou suspender; nunca completar com o conhecimento do LLM (L2). Feito: uma resposta sem nenhuma consulta é recusada e, à segunda, o treinador suspende. A verificação pelo próprio modelo não funcionou
- [-] Exploração do grafo passo a passo, como no PoG, e subobjetivos: a primeira versão foi feita e apagada a 4/12 (ver `../notas_relatorio.md`). Também não usamos, e justificamos no relatório: somas feitas a explorar, memória explícita, reflexão, um prompt com JSON por fase
- [x] Prescrever treinos: o plano do clube concretizado com os watts da tabela e ajustado ao último relato, sem nunca subir a carga (`src/prescricao.py`; regras em `docs/decisoes_prescricao.md`; como testar em `docs/prescricao.md`)
- [x] Prescrição semanal com regras da literatura: 80% em base, sessões duras, força e taper (`src/semana.py`, do atleta)
- [~] Regras do prompt: semana de segunda a domingo (feito); falta de registo ≠ não treinou (10 dez)

## 3. Perguntas do atleta (`docs/perguntas.md`)

Os atletas podem fazer perguntas na hora: P1–P5 são exemplos do que o treinador tem de saber fazer, não a lista completa.

- [ ] P1 Zona correta: os blocos contínuos e as tabelas estão no grafo, mas o treinador não lhes chega (SPARQL gerado, 10 dez)
- [~] P2 Evolução: o cálculo de W/bpm existe para blocos contínuos, mas não há nenhum bloco definido; falta escolher os treinos comparáveis
- [~] P3 Gestão no treino: variações da FC e da potência por série; os segmentos do plano estão no grafo, mas o treinador não os recebe
- [x] P4 Volume: realizado e planeado (`periodo_volume`, `periodo_plano`)
- [ ] P5 Zonas bem ajustadas: as tabelas e as datas estão no grafo, mas o treinador não lhes chega (SPARQL gerado, 10 dez)

## 4. Conflitos (O3, Abordagem 3)

- [x] Extrair as afirmações do relato (`src/extracao.py`), em 4 tipos: estado, feito, registo e plano
- [x] Interpretar cada afirmação, um esquema por tipo (`src/interpretacao.py`); o LLM não vê o grafo
- [x] Classificar em acordo, contradição ou lacuna (Pugh et al.) por regras sobre o grafo (`src/conflitos.py`; regras em `docs/decisoes_conflitos.md`), com as verificações (erro de sensor, voga contra o plano)
- [x] Avaliação no desenvolvimento, isolada e em cadeia, no 9B e no 27B (números em `../notas_relatorio.md`)
- [~] Relatos sintéticos com os graus de conflito do JUICE: o treinador no 9B dá 6/6 em cada grau, sem falsos alarmes; falta a corrida no 27B com a B1 e a B2

## 5. Decisão sob incerteza (O3, Abordagem 4)

- [~] Escolher: prescrever, consultar o KG, perguntar ou suspender. Na prescrição, por regras: seguir, reduzir, perguntar, ou não prescrever sem plano
- [~] Prescrever carga a mais é o erro mais grave: a prescrição nunca sobe a carga e, com uma contradição, pergunta antes
- [-] Incerteza pela concordância entre respostas e pelos dados em falta (Jiang et al.)

## 6. Baselines e ablações (O4)

- [x] B1: LLM sem KG (`src/baselines/b1.py`), com o plano e os mesmos campos das consultas do treinador. Nos relatos recebe a janela do classificador (o dia e os 90 dias anteriores), com as séries e a estrutura do plano do dia. Nas perguntas fica sem séries: não cabem no contexto (23 650 tokens para 16 384), um limite da abordagem que vai para o relatório
- [x] B2: RAG vetorial (`src/baselines/b2.py`, `bge-m3`, k = 10) sobre as sessões, as séries e o plano; nos relatos, também a estrutura do plano de cada dia
- [x] B3: uma única consulta SPARQL gerada pelo LLM (`src/baselines/b3.py`)
  - [x] Esquema em `prompts/b3_consulta.md` com os campos novos (tabelas de alvos, segmentos do plano, `tabelaAplicada`, `papelNoTreino`, `fcResumoConcept2`, `coberturaFcPct`); a B3 fica com 4/11 no 9B, como antes
- [x] B1 e B2 classificam os relatos com as mesmas regras do treinador (`src/baselines/relato.py`, `prompts/relato_regras.md`)
- [-] Ablações (sem SPARQL, sem exploração do grafo, sem reconciliação de conflitos): sem exploração não se aplica, porque o treinador não explora; a B1 mede o sistema sem KG nem SPARQL

## 7. Avaliação (O4)

- [~] Perguntas da avaliação (atleta): 25 em `docs/perguntas_avaliacao_candidatas.json` (P1 4, P2 4, P3 3, P4 3, P5 2, não antecipadas 5, sem resposta 4), cada uma com o seu «hoje»; nunca corridas nem usadas para afinar. Falta passá-las para `eval/perguntas.json` e escrever as respostas certas em SPARQL (11 dez)
- [x] Perguntas de desenvolvimento, separadas das da avaliação: 14 em `eval/perguntas_desenvolvimento.json`
- [x] Relatos: 20 em `eval/relatos.json` (14 de desenvolvimento, 6 de avaliação), com as classes certas revistas pelo atleta
- [x] Scripts sem interação: `eval/avaliar.py` (perguntas), `eval/avaliar_conflitos.py` (relatos), `eval/avaliar_extracao.py`, `eval/prescricoes.py`; correm no Mac do segundo autor com o modelo de 27B
- [~] (a) Exatidão: exact match e erro absoluto (automático; as «sem resposta» revêem-se à mão)
- [~] (b) Fidelidade: % de números da resposta que estão no que o LLM recebeu (não mede frases sem números)
- [x] (c) Conflitos: precisão, recall e F1 por classe, isolado e em cadeia (`eval/metricas_conflitos.py`)
- [ ] (d) Exatidão em função da taxa de suspensão (11 dez, depois da revisão à mão)
- [x] (e) Eficiência: chamadas e tempo por resposta
- [~] (f) Apreciação de prescrições pelo atleta: `eval/prescricoes.py` gera a folha; falta correr depois de congelar e as notas dele

## 8. Dados (Dados i–iv)

- [x] (i) Treinos do atleta no Concept2 (153 sessões, ~859 km)
- [x] Importador do Concept2 Logbook (`src/importar_concept2.py`): sessões e CSV de remadas, pela API
- [~] Importador do TrainingPeaks (`src/importar_trainingpeaks.py`): descarrega os resumos pela API; pô-los no grafo e evitar duplicados com o Concept2 fica como trabalho futuro
- [-] (i) Outros atletas da SDN-AAC (opcional)
- [-] (ii) Ficheiros de teste do rowingdata (licença MIT), para o trabalho ser reprodutível
- [~] (iii) Plano do clube: PDFs em `data/raw/planos/` e leitura em `docs/planos.md`; no grafo, as semanas de 17/11 e 22/12/2025 e os dias de 2024/25 com relato
- [x] (iv) 20 relatos reais do atleta, revistos com ele a 7/12 e 9/12
- [x] (iv) Relatos com conflitos injetados: os 18 sintéticos do JUICE (`eval/sinteticos.json`)

## 9. Checkpoints

- [x] 19 nov: ontologia, conversor, KG e primeiras perguntas de avaliação
- [x] 3 dez (adiado uma semana): treinador a responder sobre o KG, deteção de conflitos, baselines B1, B2 e B3, primeiros resultados

## 10. Entregas da cadeira (enunciado)

- [ ] Relatório final: artigo com até 8 páginas IJCAI, a 12 dez 2026
- [ ] Declarar no relatório o uso de IA generativa
- [ ] Apresentação final, obrigatória (~10 min), a 14, 16 ou 17 dez 2026
