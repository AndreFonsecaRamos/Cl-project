# Revisão dos relatos do atleta

Revisão dos 20 relatos de `relatos_atleta.md`, feita a 7 de dezembro de 2026
com o atleta. Cada relato foi comparado com as sessões e séries do Concept2 no
grafo e com o plano desse dia.

## Como ler

Um **conflito** é uma discrepância entre relato, sensores e plano que mudaria a
decisão do treinador. Diferenças pequenas de números (por exemplo «V20» com voga
média 19) não contam. Nenhuma fonte é, à partida, a verdade: o relato também
pode estar errado.

Cada relato divide-se em afirmações. Cada afirmação recebe uma classe:

- **acordo**: relato, dados e plano batem certo;
- **contradição**: uma fonte diz o contrário de outra;
- **lacuna**: o relato diz algo que os dados não têm;
- **erro de sensor**: valor impossível nos dados, de que o relato não fala.

Os tipos de afirmação são uma proposta, ainda por aprovar no desenho:
**estado** (como se sentiu), **feito** (o que fez), **registo** (falhas de
registo ou sensor), **plano** (cumprimento ou mudança do plano) e
**intenção** (o que uma sessão era).

## Fontes

- Sessões e séries: `data/raw/concept2/sessoes.json`, através do grafo.
  Nas sessões com séries usa-se a FC média de cada série: a «média» do resumo
  fica perto da FC no fim da última série e não é uma média.
- Plano de 17 a 23/11/2025: no grafo (`plano_2025-11-17.ttl`).
- Restantes planos: só em PDF.
  - 2024/25: `data/raw/planos/plano1/E.S.AAC 24_25 Sxx`. O número da semana
    é a semana ISO; confirmado pela S04 (20 a 26/01/2025), que bate com os
    relatos 11 a 13.
  - Dezembro de 2025: `data/raw/planos/plano2/Plano de treino Jun e Sen
    Dezembro 25.pdf`. É um calendário e a extração de texto pode trocar
    colunas: a leitura dos dias 22 a 27 é **provável**, não confirmada.
- Tabela de alvos de 14/11/2025: V20 = 225 W, V24 = 248 W.
- Zonas indicadas pelo atleta: steady state (UT2) de 140 a 160 bpm; limiar em
  séries longas de 161 a 170 bpm. Dependem da duração do treino. Não há forma
  de saber o pulso a manter em Z1.

## Resumo

| # | Dia | Contradição | Lacuna | Erro de sensor |
|---|---|---|---|---|
| 1 | 17/11/2025 | | | |
| 2 | 18/11/2025 | | 2×25 sem registo; FC acima da zona | |
| 3 | 19/11/2025 | | 4×3000 m sem registo | |
| 4 | 20/11/2025 | | estado sem referência; força diferente da do plano | |
| 5 | 22/11/2025 | doente com métricas normais | | |
| 6 | 23/11/2025 | «sem cinta» com FC registada | | FC baixa demais |
| 7 | 22/12/2025 | voga 28 em vez de V30 | aquecimento e 8 km sem registo; watts abaixo na V20 | FC das séries |
| 8 | 23/12/2025 | | | |
| 9 | 26/12/2025 | | | FC do 3K |
| 10 | 27/12/2025 | | encurtou de 80 para 66 min | |
| 11 | 20/01/2025 | | só os 1500 m foram a ritmo de prova | |
| 12 | 22/01/2025 | | | |
| 13 | 24/01/2025 | | esforços de 1 min não visíveis | |
| 14 | 04/02/2025 | pior do que o normal com FC normal | | |
| 15 | 05/02/2025 | | | FC da 1.ª série |
| 16 | 06/02/2025 | | | |
| 17 | 07/02/2025 | | plano mudado; esforços e «fácil» sem dados | |
| 18 | 10/02/2025 | | | |
| 19 | 12/02/2025 | | | |
| 20 | 02/12/2024 | | | |

O que a revisão mostrou:

1. Há só 4 contradições (5, 6, 7 e 14). São precisos relatos sintéticos para
   avaliar este caso.
2. As lacunas são o caso mais frequente. Nos relatos 2, 3 e 7 ficaram cerca de
   37 km sem registo. Isto muda qualquer resposta sobre volume.
3. Há erros de sensor de que o relato não fala (6, 7, 9 e 15). Comparar o
   relato com os sensores não os apanha.
4. Os relatos também erram (6 e 9).
5. Um acordo pode mudar a decisão: no relato 8, relato e dados dizem que o
   atleta estava mal.
6. Um conflito nem sempre envolve o relato: no relato 7, plano e sensores
   discordam e o relato não fala disso.

## Relatos

### 1. 17/11/2025

> Senti-me bem. Foi um treino soft a rolar (steady state). Fiz apenas um intervalo para beber água e ir à casa de banho.

- **Plano:** treino livre.
- **Dados:** 10 000 m em 41:36.4 e 6000 m em 24:57.7, ambos a 2:04.8 e 180 W;
  FC 157 e 154; voga 19 e 20. Cerca de 6 min entre as sessões.
- **Atleta:** FC 157 a 180 W é steady state.

| Afirmação | Tipo | Classe | Nota |
|---|---|---|---|
| treino soft, steady state | estado | acordo | FC dentro de 140–160 |
| um intervalo | registo | acordo | explica as duas sessões |

### 2. 18/11/2025

> Fiz as 2 × 25 min de manhã e senti-me bem, mas um pouco acima da zona desejada. À tarde fui fazer trabalho de UT3. Fiz 8 km porque a cantina ia fechar.

- **Plano:** água 2×30 min a V20, ou ergo 2×25 min a V20, ou bicicleta 90 min;
  treino de força.
- **Dados:** só 8000 m em 34:26.5, 2:09.2, 162,5 W, FC 143, voga 19.
- **Atleta:** as 2×25 foram no ergo e não ficaram registadas; a força do plano
  foi feita (três treinos nesse dia); «acima da zona» refere-se à FC.

| Afirmação | Tipo | Classe | Nota |
|---|---|---|---|
| fez 2×25 min | feito | lacuna | cerca de 12,9 km de ergo sem registo |
| um pouco acima da zona (FC) | estado | lacuna | sem dados dessa sessão |
| UT3, 8 km | feito | acordo | |
| força | plano | acordo | fora do Concept2 |

### 3. 19/11/2025

> Fiz o aquecimento e o telemóvel falhou no registo das séries. As séries foram relativamente fáceis, mas os últimos 1.000 m de cada uma, à voga 24, apertaram um bocado.

- **Plano:** ergo 4×3000 m (1000 m a V20, V22 e V24), descanso 3 min.
- **Dados:** só o aquecimento: 2007 m em 8:29.8, 171 W, FC 151, voga 19.
- **Atleta:** fez as 4×3000 m. O treinador deve contar esses metros, dizendo que
  não estão verificados.

| Afirmação | Tipo | Classe | Nota |
|---|---|---|---|
| o telemóvel falhou nas séries | registo | lacuna | 12 000 m sem registo |
| séries fáceis, último km apertou | estado | lacuna | sem dados |

### 4. 20/11/2025

> De manhã fiz o ergómetro. Foi mais pesado e não me senti muito bem. À tarde fiz o circuito de força, mas não segui o do treinador 2. Fiz o meu.

- **Plano:** força; opção ergo 2×20 min (10 min a V18 + 10 min a V20),
  descanso 2 min.
- **Dados:** aquecimento de 1003 m; 2×20 min (4994 m e 4991 m), 201,6 W,
  voga 19 e 19, FC das séries 156 e 163 (o resumo diz 171).
- **Atleta:** «mais pesado» refere-se também ao estado. Usar a FC das séries.

| Afirmação | Tipo | Classe | Nota |
|---|---|---|---|
| fez o ergo | plano | acordo | voga 19 = V18 + V20 |
| mais pesado, não se sentiu bem | estado | lacuna | sem sessões comparáveis a 201 W |
| força diferente da do plano | plano | lacuna | sem dados; pesa pouco |

### 5. 22/11/2025

> A água estava má para remar, portanto fiquei no ergómetro e fiz 17 km. Estava meio doente e custou-me bastante, embora as métricas estejam boas.

- **Plano:** água, 80 min SS.
- **Dados:** aquecimento de 1003 m; 8453 m e 8509 m em 35:00 cada, 183 e 186 W,
  FC 152 e 156, voga 20.
- **Atleta:** é uma contradição. O treinador deve perguntar como está no
  momento e baixar a carga depois, se ainda estiver doente.

| Afirmação | Tipo | Classe | Nota |
|---|---|---|---|
| ergo em vez de água | plano | acordo | razão dada |
| 17 km | feito | acordo | 16 962 m nos dois blocos |
| meio doente, custou bastante | estado | **contradição** | FC e potência iguais às de 17/11 |

### 6. 23/11/2025

> Fui um bocado acima nas séries porque me estava a sentir bem e apeteceu-me puxar por mim. Não levei cinta cardíaca nesse dia.

- **Plano:** séries no açude (água).
- **Dados:** aquecimento de 2011 m, 164 W, FC 153; 2×8 min (2150 m e 2153 m),
  252 W, voga 24; 1.ª série sem FC média (mín. 81, máx. 178), 2.ª série FC 155.
- **Atleta:** ergo porque a água estava má; o alvo era 248 W; afinal levou
  cinta, mas a FC está errada (155 bpm a 252 W é baixo demais).

| Afirmação | Tipo | Classe | Nota |
|---|---|---|---|
| ergo em vez de água | plano | acordo | razão dada pelo atleta |
| um bocado acima | plano | acordo | 252 W contra 248 W (V24) |
| não levei cinta | registo | **contradição** | o relato estava errado |
| FC 155 a 252 W | sensor | erro de sensor | a FC do dia não se usa |

### 7. 22/12/2025

> Fiz 4 km de aquecimento. Depois fiz 4 × 1 km, que foram bastante puxadas. Fiquei bastante cansado e fiz mais 8 km à voga 20 no final. Não consegui fazer com os watts estimados para a voga 20. Tive de ir abaixo disso. À tarde fiz a musculação.

- **Plano (leitura provável):** 80 min SS a V20 com 4×1K a V30; força.
- **Dados:** só as 4×1000 m: 3:31.9, 3:29.4, 3:26.5 e 3:24.6; 311 W; voga 28;
  FC das séries 145, 168, 145 e 144.
- **Atleta:** o aquecimento e os 8 km foram no ergo, sem registo (telemóvel
  desligado). Acha que o alvo eram cerca de 200 W e que fez cerca de 160 W.
  A FC das séries não é possível. A voga 28 em vez de V30 importa.

| Afirmação | Tipo | Classe | Nota |
|---|---|---|---|
| 4 km de aquecimento e 8 km a V20 | feito | lacuna | cerca de 12 km sem registo |
| 4×1 km bastante puxadas | estado | acordo | 1:44/500 m |
| abaixo dos watts da V20 | plano | lacuna | tabela: V20 = 225 W; sem dados |
| (não referida) voga 28 | plano | **contradição** | plano V30; entre plano e sensores |
| (não referida) FC 145 a 311 W | sensor | erro de sensor | |

### 8. 23/12/2025

> Estava-me a sentir mal e não conseguia fazer as séries. Por isso, o pulso e os watts estão assim maus.

- **Plano (leitura provável):** 3×3K a V22, descanso 3 min; força.
- **Dados:** 6822 m em 30:00, 2:11.9, 152 W, FC 178, voga 21, sem séries.
  A 21/12 e 27/12: 184–195 W com FC 149–157.
- **Atleta:** o treinador deve perguntar como está e baixar a carga se
  continuar mal.

| Afirmação | Tipo | Classe | Nota |
|---|---|---|---|
| sentia-me mal | estado | acordo | menos 35 W e mais 20 bpm; muda a decisão |
| não fez as séries | plano | acordo | 30 min seguidos |

### 9. 26/12/2025

> Fiz o aquecimento, mas não registei. As 8 × 1 min estão separadas porque tive de trocar de ergómetro a meio, que ele tinha o elástico estragado. Foi um treino muito puxado. Acabei no limite, mas gostei dos meus watts.

- **Plano (leitura provável):** 3K a V20 + 2×(8×1 min a V32), descanso 1 min.
- **Dados:** 3007 m em 12:14.9, 192 W, FC 109; depois 2×1 min (345 W),
  6×1 min (364 W) e 8×1 min (370 W, FC de 137 a 178, voga de 31 a 37).
- **Atleta:** a sessão de 3 km é o aquecimento e a FC 109 é baixa; eram dois
  blocos de 8×1 min. O aquecimento só conta para o volume da semana.

| Afirmação | Tipo | Classe | Nota |
|---|---|---|---|
| aquecimento não registado | registo | discrepância sem impacto | está registado; só muda o volume |
| 8×1 min separadas | registo | acordo | 2 + 6 |
| muito puxado, no limite | estado | acordo | |
| (não referida) FC 109 a 192 W | sensor | erro de sensor | |

### 10. 27/12/2025

> A água não estava boa, portanto fui para o ergómetro. Achei que 80 minutos no ergómetro era muito e acabei por fazer 16 km a rolar.

- **Plano (leitura provável):** água, 80 min SS.
- **Dados:** 8243 m (187 W, FC 149) e 7750 m (184 W, FC 156); 15 993 m em
  cerca de 66 min.
- **Atleta:** o plano era 80 min SS na água. O treinador deve comentar o
  encurtamento.

| Afirmação | Tipo | Classe | Nota |
|---|---|---|---|
| ergo em vez de água | plano | acordo | razão dada |
| 16 km em vez de 80 min | plano | lacuna | o plano só está no PDF; comentar |
| a rolar | estado | acordo | |

### 11. 20/01/2025

> Segui o treino e senti-me bem. Até me senti preparado para fazer os 2.000 m, que era o objetivo deste treino. Não acabei os 2.000 m fazendo já o teste, porque depois tinha de o repetir no indoor.

- **Plano (S04, segunda):** ergo Z6, aquecimento de prova (cerca de 4 km),
  1500 m.
- **Dados:** 4006 m em 16:53.5 (173 W, FC 155); 2000 m em 8:11.1 (2:02.8,
  189 W, FC 167, voga 28). Último parcial: 500 m em 2:58.1 a voga 22.
  Os parciais 2 e 3 estão estragados.
- **Atleta:** o objetivo eram os primeiros 1500 m a ritmo de prova de 2000 m,
  com a opção de acabar os 2000 m, que não quis. Para o pace de 2 km, usar só
  os 1500 m.

| Afirmação | Tipo | Classe | Nota |
|---|---|---|---|
| não foi o teste de 2000 m | intenção | lacuna | 1500 m em cerca de 5:13.0 (1:44.3/500 m) |

### 12. 22/01/2025

> Fiz um aquecimento rápido. Depois fiz as 3 × 20 min. Senti-me no limiar, portanto estava a doer, mas ainda era sustentável. Como foi em terra, o meu treinador disse que podíamos reduzir para 2 × 20 min.

- **Plano (S04, quarta):** 3×25 min, descanso 3 min, voga 18/20.
- **Dados:** 1153 m; 2×20 min (4894 m e 4886 m, FC 161 e 166, voga 21);
  20 min (4948 m, 196 W, FC 166, voga 21).
- **Atleta:** o treinador reduziu de 3×25 para 3×20. O limiar em séries longas
  é de 161 a 170 bpm.

| Afirmação | Tipo | Classe | Nota |
|---|---|---|---|
| fez 3×20 | plano | acordo | redução decidida pelo treinador |
| no limiar | estado | acordo | FC 161–166 |

### 13. 24/01/2025

> Fiz os esforços de 1 min e por isso o meu pulso ficou tão alto. Senti-me bem de forma geral, mas foi difícil fazer um minuto ao máximo e voltar logo a cumprir os watts.

- **Plano (S04, sexta):** 2×25 min, descanso 3 min, 1 min ao máximo aos 10 e
  aos 20 min de cada série.
- **Dados:** 1205 m; 2×25 min (6040 m e 5945 m), 178,5 W, voga 21 e 22,
  FC 155 e 154, máximas 183 e 180.
- **Atleta:** os esforços estavam dentro das séries; o ergo não os separa.
  «Pulso alto» refere-se às máximas.

| Afirmação | Tipo | Classe | Nota |
|---|---|---|---|
| fez os esforços de 1 min | feito | lacuna | não se veem; o plano diz 4 |
| pulso alto | estado | acordo | máximas 183 e 180 |

### 14. 04/02/2025

> Segui o treino à risca. Não me estava a sentir tão bem. Foi um bocado mais pesado do que seria habitualmente.

- **Plano (S06, terça):** 4×15 min, descanso 2 min (5 min a 18/20/22).
- **Dados:** 4×15 min (cerca de 3645 m cada), 186 W, voga 20–21,
  FC 141, 154, 158 e 161.
- **Atleta:** é o estado, não a carga; a subida da FC é normal.

| Afirmação | Tipo | Classe | Nota |
|---|---|---|---|
| seguiu o treino | plano | acordo | |
| mais pesado do que o habitual | estado | **contradição** | carga e FC normais |

### 15. 05/02/2025

> Fiz tudo como está no plano de treino e senti-me outra vez naquela zona de limiar em que está a doer, mas é sustentável. Desta vez foi mais forte. O primeiro quilómetro da última série já foi mais difícil de aguentar.

- **Plano (S06, quarta):** 4×2 km (1 km Z4 / 1 km Z3+), descanso 3:30;
  bicicleta 20 min.
- **Dados:** 4×2000 m em 7:31.0, 7:32.3, 7:49.6 e 7:44.3; 231 W;
  voga 23, 25, 25 e 23; FC 134, 174, 172 e 161.
- **Atleta:** FC 134 não é possível. As séries eram iguais no plano, por isso as
  últimas mais lentas são cansaço.

| Afirmação | Tipo | Classe | Nota |
|---|---|---|---|
| fez tudo como no plano | plano | acordo | |
| última série mais difícil | estado | acordo | séries 3 e 4 mais lentas |
| (não referida) FC 134 | sensor | erro de sensor | |

### 16. 06/02/2025

> Senti-me muito bem. Gosto bastante de fazer essas séries de força e faziam parte do plano de força.

- **Plano (S06, quinta):** força FH-B1.
- **Dados:** 4×45 s (cerca de 240 m cada), 420 W, voga 31–32, sem FC.
- **Atleta:** sem cinta, de propósito (força máxima).

| Afirmação | Tipo | Classe | Nota |
|---|---|---|---|
| séries de força do plano | plano | acordo | |
| sentiu-se muito bem | estado | acordo | sem FC, como esperado |

### 17. 07/02/2025

> Fiz assim porque o treinador mudou para uma hora quando chegou ao treino. Foi até que fácil. Lá está, a descida de ritmo de 1 min ao máximo para o ritmo abaixo de Z1 é mais complicada.

- **Plano (S06, sexta):** 2×30 min, descanso 3 min, 1 min em Z5 aos 8, 17 e
  26 min.
- **Dados:** 60 min seguidos, 14 152 m, 2:07.3, 170 W, voga 18, sem séries e
  sem FC.
- **Atleta:** eram 2×30 min; não sabe quantos esforços fez na hora; sem cinta.

| Afirmação | Tipo | Classe | Nota |
|---|---|---|---|
| o treinador mudou para 1 h | plano | lacuna | só o relato o diz |
| esforços de 1 min ao máximo | feito | lacuna | não se veem |
| foi fácil | estado | lacuna | sem FC |

### 18. 10/02/2025

> Foram os minutos abaixo de Z1, mas acabei por exceder o pulso que devia manter. Depois, à tarde, fiz a força.

- **Plano (S07, segunda):** força FH-B1; opcional 60 a 75 min de baixa
  intensidade em Z1.
- **Dados:** 2×6000 m (25:32.0 e 25:30.8), 168 W, voga 19 e 21, FC 151 e 155,
  máximas 176 e 168.
- **Atleta:** não há forma de saber o pulso a manter; excedeu nos picos, não nas
  médias.

| Afirmação | Tipo | Classe | Nota |
|---|---|---|---|
| treino abaixo de Z1 | plano | acordo | o treino opcional |
| excedeu o pulso | estado | acordo | máximas acima de 160 |
| força à tarde | plano | acordo | fora do Concept2 |

### 19. 12/02/2025

> Foi puxado e estava difícil, mas a última série foi mais fácil por causa da pausa maior. Fiz os últimos à parte porque a meio tive de ir à casa de banho e saí do meu ergómetro.

- **Plano (S07, quarta):** 4×2 km (1 km Z4 / 1 km Z3+), descanso 3 min;
  bicicleta 20 min.
- **Dados:** aquecimento de 3013 m com FC 158; 3×2000 m em 7:33.3, 7:33.3 e
  7:21.3, 247 W, voga 26–27, sem FC; 2000 m à parte em 7:18.6, 265 W, sem FC.
- **Atleta:** eram 4×2000 m; excedeu o descanso e teve de reprogramar; não usou
  cinta nas séries.

| Afirmação | Tipo | Classe | Nota |
|---|---|---|---|
| a última feita à parte | registo | acordo | |
| última mais fácil, pausa maior | estado | acordo | a mais rápida |

### 20. 02/12/2024

> Fiz a força. Isto faz parte do treino de força. Fui até ao limite, mas não me deixa tão cansado no final porque é curto e limitado a 30 de voga.

- **Plano (S46–S49, segunda):** força FHB1.
- **Dados:** 4×45 s (cerca de 235 m cada), 399 W, voga 29, 29, 29 e 31,
  sem FC.
- **Atleta:** a voga 31 não tem importância; na força é normal não haver FC.

| Afirmação | Tipo | Classe | Nota |
|---|---|---|---|
| força, até ao limite | plano | acordo | |
| limitado a voga 30 | plano | acordo | 31 na última, sem importância |

## Por confirmar

- A hora das sessões no Concept2 parece ser a do fim, mas o conversor guarda-a
  como início (17/11: 18:35 + 41:36 passa das 19:06 da sessão seguinte).
  Resolvido na revisão da ontologia (D6): a hora passou a ser o fim, e o
  início é estimado.
- Leitura do PDF de dezembro de 2025 (relatos 7 a 10).

## Confirmado com o atleta a 9/12/2026

O atleta confirmou as 8 afirmações que tinham ficado por confirmar em
`eval/relatos.json` (relatos 7, 10, 11, 12, 13 e 15). Duas mudaram de classe:

- Relato 10, «16 km em vez de 80 min»: passa de lacuna a acordo. A lacuna
  vinha de o plano só estar no PDF; com o plano no grafo, relato, dados e
  plano batem certo.
- Relato 12, «o treinador disse que podíamos reduzir»: passa de acordo a
  lacuna. Só o relato diz o que o treinador decidiu, como no relato 17.

## Critério das afirmações de estado (9/12/2026)

O que a afirmação diz decide com que dados se compara:

- como o atleta estava («senti-me bem»): a FC para a potência;
- o esforço do treino («foi puxado», «foi fácil»): a intensidade (watts ou
  ritmo), que existe mesmo sem cinta;
- a comparação entre séries («a última custou mais»): o ritmo das séries.

Com este critério, duas afirmações sem FC mudaram de classe:

- Relato 16, «Senti-me muito bem»: passa de acordo a lacuna. Sem FC, nada
  confirma como estava, como no relato 11.
- Relato 17, «Foi até que fácil»: passa de lacuna a acordo. 60 min a 170 W
  estão na Z1; o esforço confirma-se pelos watts, como nos relatos 7 e 9.
