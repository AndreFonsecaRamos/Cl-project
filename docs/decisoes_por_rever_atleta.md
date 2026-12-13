# Decisões por rever pelo atleta

Para não pararmos à tua espera, tomámos estas decisões sem ti a 8 e 9/12/2026. Estão
aplicadas no código, mas são tuas: se discordares de alguma, muda-se. Basta
responderes com o número e «ok», ou com o que mudarias.

## Ontologia

**1. Unidades (D9).** Completámos a tua opção C: `remo:unidadeEsperada` só nos termos
cuja unidade existe no QUDT (M, SEC, W, PERCENT, BEAT-PER-MIN, NUM-PER-MIN, KiloCAL,
NUM). Os W/bpm não existem no QUDT e ficam só no comentário. O `dragFactor` ficou sem
unidade, e o comentário diz «adimensional».
- Ok? E o drag factor: sabes que unidade tem?

**2. FC média das sessões (D10).** Não seguimos exatamente a tua «B alargada»:
- o resumo do Concept2 fica sempre em `fcResumoConcept2`, em todas as sessões;
- nas sessões contínuas, a `fcMedia` continua a ser o resumo. Em 83 sessões contínuas,
  o resumo ficava em média 2,9 bpm acima da média das remadas; sem o primeiro minuto
  (a FC ainda a subir) a diferença passa a 0,1 bpm. O resumo serve;
- nas sessões com séries, a `fcMedia` é a média da FC de cada série, pesada pela
  duração da série, e não a média remada a remada que sugeriste. A cobertura
  (`coberturaFcPct`) só existe nestas sessões.
- Aceitas a média das séries pesada pela duração?

**3. Até quando vale a última tabela de cada treinador.** Pusemos 31/08/2025 para o
plano1 e 31/08/2026 para o treinador 2 (o campo `ate` dos YAML). Muda a tabela aplicada a 6
sessões de agosto de 2025 e a 24 de janeiro a julho de 2026.
- Até quando vale cada uma?

**4. Termos declarados sem dados.** Mantivemos, como pediste, os 7 termos dos blocos
contínuos, o `desvioPadraoPotenciaW` e o `usarFCNaAvaliacao`, mas não os preenchemos.
No relatório dizemos que estão declarados e não implementados.
- Ok?

**5. Termo novo: `remo:zonaPlaneada`.** A zona de cada segmento do plano (ex.: «1 km
em Z4»), igual à `cadenciaPlaneadaSpm` mas para as zonas. Serve para a prescrição dar os
watts por zona nos planos de 2024/25.
- Ok?

## Planos de 2024/25

**6. Só os dias com relato.** No grafo estão só estes dias, porque são os que os relatos
usam:

| Semana | Dia | Plano (célula do PDF) |
|---|---|---|
| S49 | 02/12/2024 | Força FHB1 |
| S04 | 20/01/2025 | Ergo Z6; act.comp ±4km; 1500m; 30’ bike <Z1 |
| S04 | 22/01/2025 | Agua/ergo Z1/Z2; act.E1; 3x 25’’ i3’; (18/20v) |
| S04 | 24/01/2025 | Agua/ergo Z1-Z7; act.E2; 2x 25’’ i3’; (1’@max_10’/20’) |
| S06 | 04/02/2025 | Agua/ergo Z1/Z2; act.E1; 4x 15’ i2’; (5’@18/20/22) |
| S06 | 05/02/2025 | Ergo Z4/Z3+; Act.E2; 4x 2km i3’30’’; (1k_Z4/1k_Z3+); + Bike 20’ <Z1 |
| S06 | 06/02/2025 | Força FH-B1 |
| S06 | 07/02/2025 | Agua/ergo Z1-Z5; act.E1; 2x 30’’ i3’; (1’Z5__8’/17’/26’) |
| S07 | 10/02/2025 | Força FH-B1 (+ a nota da semana: treino 2x dia, 60’-75’ em Z1) |
| S07 | 12/02/2025 | Ergo Z4/Z3+; Act.E2; 4x 2km i3’; (1k_Z4/1k_Z3+); + Bike 20’ <Z1 |

A S49 e a S04 são as que reviste a 7/12. A S06 e a S07 foram transcritas a 9/12 do PDF
`E.S.AAC 24_25 S05-S09_v1.2.pdf` e conferidas com as linhas da revisão dos relatos.
- Estão certas?

**7. Leituras do PDF.**
- «25’’» e «30’’» nas séries são minutos, como leste na revisão (as sessões confirmam:
  2 × 1500 s a 24/01/2025).
- A nota da semana sobre o segundo treino (60’-75’ em Z1) ficou na descrição de
  10/02/2025, porque o relato desse dia a refere.
- Ok?

**8. Tabela de alvos de cada dia.** O PDF não diz a tabela; inferimos pela data:
- dezembro de 2024: a de 11/11/2024;
- janeiro de 2025: nenhuma, porque a tabela de janeiro só tem o mês e não se sabe o dia
  em que substituiu a de dezembro;
- fevereiro de 2025: a de janeiro de 2025.

A tabela de janeiro não tem Z3+ (a de novembro tinha, a 225 W), mas os planos de
fevereiro pedem «1k_Z3+». A prescrição diz «sem alvo na tabela» em vez de inventar.
- Que watts era a Z3+ em fevereiro de 2025?

## Respostas certas dos relatos

**9. A intenção juntou-se ao plano.** Só havia 1 afirmação de intenção nos 20 relatos
(relato 11, «o objetivo deste treino»); passou a plano.
- Ok?

**10. Critério das afirmações de estado.** O que a afirmação diz decide com que dados se
compara: como estavas (a FC para a potência), o esforço (os watts) ou a comparação
entre séries (o ritmo). Com isto, mudaram duas classes:
- relato 16, «Senti-me muito bem» (força, sem cinta): de acordo para lacuna, porque
  nada nos dados confirma como estavas;
- relato 17, «Foi até que fácil» (60 min a 170 W): de lacuna para acordo, porque os
  watts estão na Z1.
- Ok?

## Regras

**11. Classificador dos conflitos.** As regras estão em `docs/decisoes_conflitos.md`.
As que mais dependem de ti:
- «senti-me mal» ou «cansado» é confirmado por FC alta ou por um treino com carga alta
  (watts 1,10 vezes acima dos habituais);
- o que fizeste e não está nos dados é sempre lacuna, nunca contradição;
- «treinei sem cinta» com FC nos dados é contradição.
- Ok?

**12. Prescrição.** As regras estão em `docs/decisoes_prescricao.md`. O treinador
prescreve o plano do clube com os watts da tabela e nunca sobe a carga. Se estavas mal
ou com a FC alta, tira uma série (ou um bloco; numa sessão contínua, um quarto da
duração) e pergunta como estás.
- A redução está bem, ou devia ser outra?

## Respostas do atleta, 11/12/2026

1. **Ok.** O drag factor é adimensional.
2. **Opção remada a remada para a cobertura (a mudar no código).** A FC média das séries
   pesada pela duração pode ficar, mas a cobertura tem de dizer que parte do treino
   recebeu pacotes válidos, para detetar falhas de ligação da cinta. Hoje
   `coberturaFcPct` só apanha séries inteiras sem FC: uma falha a meio de uma série conta
   como 100%, e os treinos contínuos não têm cobertura. Usar o cálculo remada a remada que
   já existe para os blocos contínuos (`config/blocos_continuos.json`) também nas sessões.
3. **Cada tabela vale até entrar a seguinte**, exceto na mudança de época, em que não havia
   treinador e nenhuma tabela vale. Fim das épocas: **28/06/2025** (última tabela do plano1)
   e **04/07/2026** (última tabela do treinador 2). Entre 28/06/2025 e a primeira tabela do
   treinador 2, nenhuma tabela.
4. **Ok**, se não chegarmos a implementar.
5. **Ok.**
6. **Ok.** S06 e S07 conferidas com o PDF e com as sessões do Concept2. Nota: o
   «treino 2x dia, 60’-75’ Z1» está no rodapé do PDF e vale para as semanas S05 a S09,
   não só para a S07.
7. **Ok.** «25’’» e «30’’» são minutos (confirmado pelas sessões: 2 × 1500 s a 24/01/2025
   e 60 min seguidos a 07/02/2025). A segunda parte também está ok.
8. **A tabela de janeiro tem zonas extra e só se aplica a partir dos treinos em que o plano
   as pede.** A Z3+ não tem número fixo: quer dizer ir uns watts acima da Z3. A prescrição
   deve dizer «acima de Z3 (mais de X W)», com o valor da Z3, em vez de «sem alvo na
   tabela».
9. **Ok.**
10. **Ok.**
11. **Ok, com um acrescento:** «senti-me mal» ou «cansado» também fica confirmado por
    **watts abaixo da zona** (doente, os watts baixam), mesmo sem FC alta nem carga alta.
12. **Mudar a redução:** em vez de tirar uma série, **baixar os watts**. Nos casos mais
    graves, baixar os watts e reduzir o tempo. (Coincide com uma pesquisa rápida do atleta.)

Pedem mudanças no código: 2, 3 (datas `ate` nos YAML), 8, 11 e 12.

## Aplicado a 12/12/2026

- **3:** `ate` do treinador 1 a 28/06/2025 e do treinador 2 a 04/07/2026; entre épocas nenhuma tabela
  vale (`tabelaAplicada` vazia em 7 sessões) e a prescrição semanal avisa.
- **6:** a nota do segundo treino está em todos os dias convertidos da S06 e da S07.
- **8:** a prescrição diária diz «acima de Z3, mais de X W», como a semanal. Falta decidir a
  partir de que dia vale a tabela de janeiro de 2025: o plano já pede Z6 a 31/12/2024 (S01).
- **12:** a prescrição diária baixa os watts 5%; com «mal» e a FC alta (caso grave), também
  três quartos do volume.
- **2:** fica como trabalho futuro (a cobertura continua a ser a das séries com FC).
- **11:** por fazer: mexe no classificador e obriga a voltar a correr o desenvolvimento.

## Pedidos de 12/12/2026 (para o relatório, entrega domingo 13/12)

1. **Notas às semanas prescritas (obrigatório).** Uma folha com 5 semanas geradas pela prescrição
   semanal (`eval/resultados/…_semanas.md`): normal, atleta mal, doente, prova a menos de 30 dias
   e semana da prova. Dar a cada uma uma nota de 1 a 5 (5: era o que um bom treinador mandava)
   e, se quiseres, uma frase. (A prescrição diária fica só como ajuste ao relato, sem nota: o
   treino planeia-se à semana.)
2. **Prescrição, por confirmar ou corrigir:**
   - véspera da prova com 30' de base e sem força;
   - os descansos marcados «a confirmar» no banco de séries (`config/banco_series.yaml`);
   - `VOGA_DURA`;
   - a redução de 5% nos watts quando o atleta se sente mal;
   - 5' entre blocos;
   - na semana de doente ainda ficam 2 sessões de limiar: está bem?
   - na tabela de 14/11/2025 o V32 (275 W) está abaixo do V30 (278 W): é erro?
   - Treff 2017 (força 2–3 vezes por semana, ~93% em Z1) e Stöggl & Sperlich 2015 (sem dias duros
     seguidos) dizem mesmo isto?
3. **Tabela de janeiro de 2025:** começa quando? O plano já pede Z6 a 31/12/2024 (S01).
4. **Resposta 11 («mal» confirmado por watts abaixo da zona): o que é a «zona»?** Se for o alvo
   da voga na tabela, quase todos os treinos de steady state ficam abaixo (ex.: 22/11/2025,
   184 W a V20 com alvo de 225 W; 17/11, 180 W a V19–20, e aí sentiste-te bem). Com essa
   leitura, os relatos 5 e 14, que marcaste como contradição, passavam a acordo. Querias dizer
   abaixo dos watts habituais (ex.: 10% ou mais abaixo, simétrico da carga alta), ou outra coisa?
5. **Opcionais:** ver os 18 relatos sintéticos (`eval/sinteticos.json`) e dizer se algum soa
   falso; validar as perguntas finais e as respostas certas, quando estiverem escolhidas.

### Respostas do atleta

- **Doente (pedido 2):** não devia ter sessões duras nem força. Aplicado em `src/semana.py`: as
  duras passam a base curta (30'), as de base ficam contínuas com três quartos do tempo, watts 5%
  abaixo e sem força; a verificação aceita 0 sessões de força quando o atleta está doente. Se a
  meio da semana o atleta disser que já está bem, gera-se o resto da semana com `--estado mal`
  (não se integrou mais do que este aviso).
- **V32 da tabela de 14/11/2025 (pedido 2):** erro de ajuste. Passa a 290 W em
  `config/modelos/plano2.yaml` (com comentário) e em `data/generated/tabelas.ttl`. A linha da
  imagem usada é a «Atleta», a mesma que o grafo já usava.
- **Treff 2017 e Stöggl & Sperlich 2015 (pedido 2):** Treff et al. 2017 (Front Physiol 8:515)
  confirma ~93% em Z1 e 2–3 sessões de força por semana. A regra «sem dias duros seguidos» não foi
  confirmada em Stöggl & Sperlich 2015: atribuir à prática do clube / decisão do atleta.
- **«Zona» da resposta 11 (pedido 4):** os watts habituais do atleta (10% ou mais abaixo da média
  recente à mesma voga), não o alvo da tabela do treinador 2, que só servia para séries; o steady state
  era por sensação. Fica ao segundo autor aplicar e voltar a correr a avaliação, ou deixar como trabalho
  futuro.
- **Outras correções em `src/semana.py` a 12/12:** atleta mal não ganha volume para chegar aos
  80% (troca a dura mais pesada por base curta); a mesma série dura deixa de repetir na semana;
  os três quartos do volume reduzem também séries de 2 repetições; véspera só com base curta
  contínua. A folha de semanas tem de ser gerada outra vez (`python -m eval.prescricoes_semana`).
- **Confirmações da prescrição (pedido 2):** 4 × 1000 m a V30 com 6' de descanso (como a ritmo de
  prova); a série de 8 × 1' em Z5 passa a 2 blocos de 8 × 1' (`vo2_2x8x1_z5`), senão o treino fica
  curto; V22 ou mais conta como duro (nas zonas do treinador 1, a Z3 já é limiar); −5% nos watts com o
  atleta mal e 5' entre blocos, confirmados. Véspera com 30' de base e sem força: mantida.
- **Tabela de janeiro de 2025 (pedido 3):** vale desde 01/01/2025 (a de dezembro tinha watts
  aproximados). No YAML ficam `mes: '2025-01'` e `desde: '2025-01-01'`; o nome da tabela não muda
  (`tabela_plano1_2025-01`), e `convert_tabelas.py` passa a escrever as duas datas. Regenerados
  `tabelas.ttl` e `sessoes.ttl`: 22 sessões de janeiro de 2025 ganham `tabelaAplicada`, nada mais
  muda. O Z6 de 31/12/2024 fica sem alvo.
- **Folha 2 (notas às semanas):** o atleta deu 4, 4, 5, 5 e 3 à folha
  `eval/resultados/2026-12-12_190455_semanas.md` (comentários na folha). Depois das notas, e por
  decisão dele, corrigiram-se os dois problemas apontados: V26 passa a VO2max em
  `config/niveis.yaml` (as séries de limiar do treinador 1 em Z4+ ficam a V24), e não há força nas
  semanas de taper (`src/semana.py`, também na verificação). As semanas 1, 2 e 5 mudaram e foram
  geradas de novo em `eval/resultados/2026-12-12_192854_semanas.md`; as semanas 3 e 4 ficaram
  iguais. No relatório, as notas da primeira folha são da versão antes destas correções.
  Notas da folha nova: 3, 5, 5, 5, 5 (as semanas 3 e 4 são iguais às da primeira folha e mantêm a
  nota). Semana 1: «continua com VO2max a 54 dias da prova» (o sábado, 3 × 4 × 500 m a V24 com
  500 m a V18, vem da série do treinador 1 em Z4+/Z1 e parece-lhe VO2max). Fica como trabalho futuro.
