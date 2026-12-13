# Prescrição semanal: o que foi feito no código (11/12/2026)

Relatório técnico do trabalho de 11/12/2026, para os dois autores. As regras de treino e
as referências estão também em `docs/decisoes_prescricao.md` (secção «Prescrição semanal»).

## 1. Porquê

Até aqui, o treinador (`src/prescricao.py`) só **adaptava o dia seguinte** do plano do clube
ao último relato. Não prescrevia um plano. O atleta pediu que o treinador prescrevesse uma
**semana inteira** com regras de treino fundamentadas: pelo menos 80% em base, 2–3 sessões
duras e 2–3 de força conforme o número de treinos, limiar ou VO2max conforme a data da prova,
e taper antes da prova. Também pediu que funcionasse para atletas com modelos de zonas
diferentes.

Decisões de desenho:
- **Sem LLM.** São regras, por isso corre em qualquer PC em cerca de 1 s e o resultado é
  verificável. Encaixa na ideia do projeto: o LLM não inventa treinos.
- **As séries vêm dos planos do clube** (banco de séries com a fonte de cada uma), e não são
  geradas.
- **Não mexe no que já existia.** `src/prescricao.py`, o treinador, as baselines e a avaliação
  ficam iguais. É um módulo novo que só usa `src/consultas.py` e o grafo.

## 2. Ficheiros

| Ficheiro | Novo / alterado | Para que serve |
|---|---|---|
| `src/semana.py` | novo (≈600 linhas) | Monta a semana, traduz séries entre modelos de zonas, faz o taper, verifica as regras, linha de comandos |
| `config/banco_series.yaml` | novo | 28 séries (8 base, 9 limiar, 11 VO2max) tiradas dos planos do treinador 2 e do treinador 1, com a fonte |
| `config/niveis.yaml` | novo | Escala comum de 5 níveis: a que nível pertence cada alvo de cada modelo; nomes das escalas; fatores do lactato |
| `sparql/tabelas_atleta.rq` | novo | Lista as tabelas de alvos de um atleta, com a data (ou só o mês) e o modelo |
| `docs/decisoes_prescricao.md` | alterado | Secção «Prescrição semanal»: regras, níveis, taper, primeiro resultado, referências |
| `docs/decisoes_por_rever_atleta.md` | alterado | Secção «Respostas do atleta, 11/12/2026» com as 12 respostas |
| `docs/proximos_passos.md` | novo | Checklist até à entrega, dividida por autor 1, autor 2 e juntos |

Não foi alterado nenhum ficheiro de código já existente, nem os YAML dos modelos, nem o grafo.

## 3. Como se usa

```
python -m src.semana SEGUNDA --prova DATA [--sessoes N] [--estado bem|mal|doente]
                     [--atleta atleta_A] [--escala ut|zonas] [--lactato W2,W4]
python -m src.semana --verificar SEGUNDA
```

| Opção | O que faz |
|---|---|
| `SEGUNDA` | Qualquer dia da semana; o código passa para a segunda-feira |
| `--prova` | Data da próxima prova. **Sem ela, não prescreve e pergunta.** Se já passou, pede a próxima |
| `--sessoes` | Sessões de remo por semana. Sem ela, conta os dias com treino no grafo nas 4 semanas anteriores, a dividir por 4. Abaixo de 3, pergunta (o grafo só tem o ergómetro). Fica sempre entre 3 e 10 |
| `--estado` | `mal`: watts −5%. `doente`: watts −5% e ¾ do volume |
| `--atleta` | O atleta no grafo (por omissão `atleta_A`) |
| `--escala` | Como mostrar os níveis: `ut` (UT2, UT1, Limiar, VO2max, Máximo) ou `zonas` (Z1–Z5) |
| `--lactato` | Watts a 2 e a 4 mmol/L. Dispensa a tabela de alvos |
| `--verificar` | Não prescreve: verifica a semana do plano do clube que está no grafo |

Exemplo de saída:

```
Semana de 24/11/2025: 6 sessões de remo, prova a 97 dias, sessões duras de limiar.
Alvos: tabela_plano2_2025-11-14
  Segunda: 2 × (12 min a V18 (UT2, 205 W) + 12 min a V20 (UT1, 225 W) + 12 min a V22 (Limiar, 235 W)), 3 min de descanso | Treino de força (como no plano do clube)
  Terça: 60 min a V20 (UT1, 225 W)
  Quarta: Aquecimento 15 min em UT2, depois 4 × 2000 m a V24 (Limiar, 248 W), 3 min 30 s de descanso
  ...
  Domingo: Livre
Verificação:
  [ok] 84% do tempo em base (mínimo 80%)
  [ok] 2 dia(s) com trabalho duro (máximo 2 para 6 sessões de remo)
  [ok] sem dias duros seguidos
  [ok] 2 sessão(ões) de força (2 a 3)
```

## 4. Como funciona, passo a passo

`main()` faz isto por ordem:

1. **Carrega o grafo** (`consultas.carregar_grafo()`), o mesmo do treinador.
2. **Data da prova → tipo das sessões duras.** Prova a mais de 30 dias (`DIAS_PROVA_LIMIAR`):
   limiar. A 30 dias ou menos: VO2max.
3. **Número de sessões** (`sessoes_por_semana`): dias distintos com sessões nas 4 semanas
   anteriores (`consultas.periodo_sessoes`) / 4.
4. **Alvos de potência**, de uma de duas formas:
   - **Tabela em vigor** (`tabela_em_vigor`): a tabela mais recente do atleta até essa
     segunda (consulta `tabelas_atleta`). Uma tabela de que só se sabe o mês conta a partir do
     mês seguinte. Se a semana passa do `ate` do modelo (YAML), avisa que a tabela está fora de
     validade e usa-a como referência. Os watts saem de `ler_alvos` (consulta `alvos_tabela`,
     já existente).
   - **Teste de lactato** (`alvos_lactato`): cria alvos `N1`–`N5`. Níveis 1–2 «abaixo de W2»,
     nível 3 «entre W2 e W4», níveis 4–5 «acima de W4». Os fatores em `niveis.yaml` só servem
     para estimar o tempo das séries por distância.
5. **Montar a semana** (`montar`):
   1. **Traduz o banco** para os alvos do atleta (`traduzir_serie`, secção 5) e fica só com as
      séries que têm alvo em todos os segmentos.
   2. **Quantas sessões duras e de força**: `n_duras` (1 até 3 sessões, 2 até 6, 3 com 7 ou
      mais) e `n_forca` (2, ou 3 com 8 ou mais).
   3. **Dias**: duras em `dias_duros` (1 → quarta; 2 → quarta e sábado; 3 → terça, quinta e
      sábado), nunca seguidos. As de base vão para os outros dias (o domingo fica livre se
      houver poucas sessões; com muitas, há dias com duas). A força vai para dias sem trabalho
      duro (ordem: segunda, quinta, sexta, terça, domingo…).
   4. **Escolhe as séries** a rodar no banco, a partir da semana do ano (`rodar`), para que as
      semanas variem.
   5. **Estado do atleta**: `doente` corta o volume (`reduzir_tempo`, ¾); `mal` e `doente`
      baixam os watts 5% (`fator`).
   6. **Tempos** (`tempos`): para cada sessão, segundos em base e segundos duros. Os segmentos
      por distância passam a tempo com a fórmula do Concept2 (W = 2,80·v³). Aquecimento (15 min)
      e descansos contam como base (tempo em zona). Só os segmentos marcados `dura` contam como
      duros.
   7. **Garante os 80%**: enquanto a parte em base for menor do que 80%:
      (a) alonga 10 min a sessão contínua de base mais curta, até 90 min; senão
      (b) troca a sessão dura mais pesada pela série do mesmo tipo com menos tempo duro; senão
      (c) passa uma sessão de base com séries a contínua, para se poder alongar; senão avisa.
   8. **Taper** (secção 6).
   9. **Texto** de cada sessão (`texto_serie`): volume, voga ou zona da tabela do atleta, nível
      na escala escolhida e watts. Agrupa padrões repetidos (ex.: «4 × (500 m … + 500 m …)»).
6. **Verificar** (`verificar`): quatro regras, cada uma com `[ok]` ou `[falha]`: % do tempo em
   base ≥ 80%; dias duros ≤ o máximo para o número de sessões; sem dias duros seguidos; 2–3
   sessões de força (até 3 na semana da prova).

## 5. Vários atletas e modelos de zonas

Problema: cada treinador fala uma língua. O treinador 2 prescreve por voga (V18…V32, «não equivalem
a zonas fisiológicas»), o treinador 1 por zona (Z1…Z6), outro atleta pode ter só um teste de lactato.

Solução: uma **escala comum de 5 níveis** (como os I1–I5 usados por Seiler), em
`config/niveis.yaml`. Para os 80%, os níveis 1–2 são base e os níveis 3–5 são duros.

| Nível | Treinador 1 | Treinador 2 (decisão nossa, validada pelo atleta) | Lactato |
|---|---|---|---|
| 1 | Z1 | V18 | < 2 mmol |
| 2 | Z2 | V20 | < 2 mmol |
| 3 | Z3, Z3+, Z4, Z4+ | V22, V24, V26 | 2–4 mmol |
| 4 | Z5-, Z5, Z5+ | V28, V30 | > 4 mmol |
| 5 | Z6 | V32 | > 4 mmol |

`traduzir_segmento`: se a tabela do atleta já tem o alvo do segmento, fica igual. Senão, vê o
nível e a **posição dentro do nível** no modelo de origem da série (voga → treinador 2, zona →
Treinador 1) e escolhe o alvo do mesmo nível, na mesma posição, no modelo do atleta. Exemplo: Z3+ é o
2.º de 4 no nível 3 do treinador 1 e passa a V24, o 2.º de 3 no nível 3 do treinador 2. Depois,
`traduzir_serie` junta segmentos seguidos que ficaram com o mesmo alvo (os «1k Z4 + 1k Z3+»
com a tabela do treinador 2 ficam «2000 m a V24»).

Casos especiais em `alvo()`:
- «Zx+» sem alvo na tabela (ex.: Z3+ na tabela de janeiro de 2025) → «acima de Zx, mais de X
  W» (resposta 8 do atleta).
- «max» → «ao máximo»; para estimar o tempo, usa o alvo mais alto da tabela.
- Alvo mínimo («310+») → «310 W ou mais».

Um modelo novo só precisa de uma linha em `config/niveis.yaml`. Um modelo que lá não esteja
pára com uma mensagem a pedir essa linha.

## 6. Taper

Segundo Bosquet et al. (2007): 2 semanas, volume 41–60% abaixo e a descer, intensidade e
frequência iguais. No código (`TAPER`):
- semana anterior à da prova (prova a 7–13 dias da segunda): **60% do volume**;
- semana da prova: **40% do volume**; na véspera, as sessões duras passam a 30 min de base e
  não há força; no dia aparece «PROVA»; depois, livre.
- Os watts não mudam e o número de sessões mantém-se (até à véspera).
- A redução é feita por `reduzir_tempo(serie, fator)`: menos repetições, ou contínua mais curta
  (mínimo 5 min ou 100 m).

## 7. Banco de séries (`config/banco_series.yaml`)

Cada série tem `id`, `nome`, `repeticoes`, `blocos` (opcional), `descanso_s`, `segmentos`
(`duracao_s` ou `distancia_m`, `voga` e/ou `zona`, `dura`) e `fonte`. Séries compostas
(«1000 m Z5+ + 1000 m max + 6 × 150 m max») usam `partes`, cada uma com `descanso_depois_s`.

| Tipo | Séries |
|---|---|
| Base (8) | 60’ V20; 80’ SS; 2×25’ V20; 2×20’ (V18/V20); 4×15’ (V18/20/22); pirâmide 3×19’; 3×20’ (18/20/22/18); 2×36’ (18/20/22) |
| Limiar (9) | 4×3000 m (V20/22/24); 3×3000 m V22; 3×8’ V24; 4×2 km (Z4/Z3+); 3×3 km (Z4/Z3+); 4×2 km (Z4+/Z4); 3×4 km Z3; 3×3 km Z3+; 3×4 km (500 m Z4+/500 m Z1) |
| VO2max (11) | 2×8×1’ V32; 4×1000 m V30; 8×1’ Z5; 1500 m Z6; 4×750 m Z6; 4×750 m Z5+; 3×1000 m Z6; 3×1000 m Z5+; 2×1250 m Z6; 1000 Z5+ + 1000 max + 6×150 max; 750 Z5+ + 10×150 max |

Para acrescentar uma série (ex.: do Wolverine), basta uma entrada nova com a fonte.

## 8. Verificação do plano do clube (`--verificar`)

`semana_do_plano` lê os 7 dias com a consulta `plano_dia` (já existente) e calcula o mesmo
que para as semanas geradas. Um segmento conta como duro se a voga for ≥ 22 (`VOGA_DURA`) ou a
zona não for Z1/Z2. As sessões com séries duras ganham 15 min de aquecimento em base. Os dias
sem séries no grafo ficam fora da conta e são listados.

Resultado (para o relatório):
- **semana de 17/11/2025: 82% em base**, 2 dias duros, sem dias duros seguidos, 2 de força:
  o plano do treinador 2 cumpre as regras;
- semana de 22/12/2025: 70% em base e dois dias duros seguidos. A base está subestimada,
  porque do «80’ SS V20 inc 4x 1K» só o 4 × 1K está no grafo.

## 9. Testes feitos

Sem testes automáticos no repositório; testado à mão, numa cópia do projeto com o grafo real:
- 168 combinações de 3 a 10 sessões, semanas de 2024/25 e 2025/26 e provas perto e longe: as
  4 regras cumprem-se em todas;
- 108 combinações com tabela do treinador 1, do treinador 2, lactato e doente com `--escala zonas`;
- 168 combinações com a prova a 0, 3, 6, 9, 13, 20 e 60 dias (taper);
- casos de erro: sem `--prova`, prova passada, atleta sem tabela (`atleta_B`), sem treinos no
  grafo, lactato com W2 ≥ W4.

## 10. Constantes a confirmar (todas no topo de `src/semana.py`)

| Constante | Valor | O quê |
|---|---|---|
| `MINIMO_BASE` | 0,80 | Parte mínima do tempo em base |
| `DIAS_PROVA_LIMIAR` | 30 | Limiar a mais de 30 dias da prova, VO2max a menos |
| `AQUECIMENTO_S` | 15 min | Aquecimento das sessões duras |
| `DESCANSO_BLOCOS_S` | 5 min | Entre blocos, quando o plano não diz |
| `REDUCAO_WATTS` | 5% | Atleta mal ou doente |
| `REDUCAO_TEMPO` | 0,75 | Volume com o atleta doente |
| `TAPER` | 60% / 40% | Volume nas 2 semanas antes da prova |
| `VOGA_DURA` | 22 | No `--verificar`, voga a partir da qual um segmento é duro |
| `MAXIMO_CONTINUO_S` | 90 min | Até onde se alonga uma contínua de base |

E no banco: os descansos marcados «a confirmar» (`vo2_4x1000_v30`, `vo2_8x1_z5`).

## 11. Limitações (para o relatório)

- **O número de sessões só conta o ergómetro.** Os treinos na água não estão no grafo, por
  isso quase sempre é preciso `--sessoes`.
- **A força não está no grafo:** a prescrição diz só «treino de força (como no plano do clube)».
- **Sem progressão entre semanas:** cada semana é montada sozinha.
- **O estado do atleta é escrito à mão** (`--estado`); falta ligá-lo ao classificador dos
  relatos (usa o LLM).
- **O teste de lactato não fica no grafo:** só entra pela linha de comandos.
- **A divisão das vogas do treinador 2 em níveis é nossa**, não do treinador.
- **Os tempos por distância são estimados** pela fórmula do Concept2 com os watts-alvo.
- **Não está na demo** (`demo/prescricao.py`) nem foi avaliado pelo atleta (métrica f): está na
  checklist (`docs/proximos_passos.md`).

## 12. Referências

- Bosquet, L., Montpetit, J., Arvisais, D., Mujika, I. (2007). Effects of tapering on
  performance: a meta-analysis. Med Sci Sports Exerc 39(8):1358–1365.
- Fiskerstrand, Å., Seiler, K. S. (2004). Training and performance characteristics among
  Norwegian international rowers 1970–2001. Scand J Med Sci Sports 14:303–310.
- Seiler, K. S., Kjerland, G. Ø. (2006). Quantifying training intensity distribution in elite
  endurance athletes. Scand J Med Sci Sports 16:49–56.
- Stöggl, T. L., Sperlich, B. (2015). The training intensity distribution among well-trained
  and elite endurance athletes. Front Physiol 6:295.
- Treff, G., Winkert, K., Sareban, M., Steinacker, J. M., Becker, M., Sperlich, B. (2017).
  Eleven-week preparation involving polarized intensity distribution is not superior to
  pyramidal distribution in national elite rowers. Front Physiol 8:515.
