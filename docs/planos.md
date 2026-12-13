# Interpretação dos planos de treino

## Fontes

- `data/raw/planos/plano1/`: treinador da época 2024/2025.
- `data/raw/planos/plano2/`: treinador da época seguinte, 2025/2026.
- Os PDFs originais são a fonte a consultar em caso de dúvida. A extração de
  texto pode alterar a posição das células e os sinais de minutos e segundos.

## Significados confirmados pelo atleta

- `V20`, por exemplo: cadência de 20 remadas por minuto.
- `ERG 4x 3K inc 1K @ V20/1K@V22/1K@V24 int 3'`: quatro séries de
  3000 m, cada uma com três segmentos de 1000 m às cadências 20, 22 e 24;
  três minutos de descanso entre séries.
- Descansos: assumir parado, salvo indicação contrária no plano.
- `i.6’`: seis minutos de descanso entre séries, confirmado no contexto de
  `3x 1000m i.6’`.
- `rc.2km`: dois quilómetros de retorno à calma.
- Modalidades separadas por `//`: alternativas, não sessões a somar.
- `SS`: steady state, esforço estável, aproximadamente 140–160 bpm,
  descrito pelo atleta como basicamente UT2. Não é uma tabela formal de FC
  para as zonas Z1–Z6.
- `act.comp`: aquecimento de competição, aproximadamente 4 km no exemplo
  discutido. O atleta fazia um aquecimento de prova.
- `act.E1` e `act.E2`: aquecimentos com objetivos diferentes; o atleta fazia
  um aquecimento suave em ambos. Não há descrições disponíveis dos protocolos.
- `FN1`: plano de força 1; falta localizar a sua descrição, caso exista nos PDFs.
- Watts nas tabelas de zonas: alvos para manter, não limites inferiores ou
  superiores. Respeitar também as tolerâncias expressas em cada tabela.
- Uma tabela nova de zonas passa a valer a partir da respetiva data.
- Não há tabela correspondente de zonas de FC.

## Questões ainda por confirmar

- Correspondência entre os números de semana dos planos de 2024/2025 e as
  datas do calendário; não assumir que são semanas ISO.
- Datas exatas de entrada em vigor das tabelas de zonas e precedência entre
  ficheiros revistos, quando não forem explícitas.
- Não foi estabelecida correspondência entre Z1–Z6 dos planos e
  UT2/UT1/AT/TR/AN do código atual.

## Semana inicial para transcrição

Contagem dos 153 registos locais do Concept2, pela data local, agrupados de
segunda-feira a domingo:

| Semana | Registos | Dias com registos | Registos com FC média |
|---|---:|---:|---:|
| 20–26 janeiro 2025 | 11 | 4 | 11 |
| 17–23 novembro 2025 | 11 | 6 | 10 |
| 23–29 dezembro 2024 | 10 | 3 | 10 |
| 3–9 março 2025 | 9 | 4 | 7 |

Escolha inicial: **17–23 novembro de 2025**, com o plano mensal de novembro
da pasta `treinosplano2`. Empata no maior número de registos e tem maior
distribuição por dias. Isto não prova que seja a semana com mais treinos
principais: os registos podem incluir aquecimentos, retorno à calma e partes
de um mesmo treino. É necessário associá-los às sessões planeadas.

Na quinta-feira, 20 de novembro, a opção de água apresenta
`2x20'` em água, mas segmentos `15'+15'`. Confirmar visualmente no PDF e com
o atleta antes de converter essa prescrição. Preservar qualquer ambiguidade
em vez de a corrigir automaticamente.
