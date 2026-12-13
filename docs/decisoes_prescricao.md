# Decisões da prescrição

Regras de `src/prescricao.py`, decididas a 9/12/2026. Assumimos que o atleta concorda;
se discordar de alguma, muda-se aqui e no código.

## O que o treinador prescreve

O treinador não inventa treinos: prescreve o plano do clube para o dia, concretizado com
os dados do grafo.

- O plano do dia vem da consulta `plano_dia`: séries, distâncias ou durações, voga, zona e
  descanso.
- Os watts de cada segmento vêm da tabela de alvos do plano (`alvos_tabela`): pela voga
  em 2025/26, pela zona em 2024/25, com a tolerância quando a tabela a tem. Um alvo
  mínimo («310+») escreve-se «310 W ou mais».
- Num dia de água com alternativa no ergómetro, prescreve a alternativa e diz que o é.
- Sem plano para o dia, não prescreve: pede o plano.

## Ajuste ao último relato

O relato do último treino é classificado como nos conflitos (`docs/decisoes_conflitos.md`).
O ajuste segue as ações combinadas a 7/12. **Nunca sobe a carga.**

| No último relato | Ação |
|---|---|
| Uma contradição | Pergunta primeiro e não dá a carga |
| Estado «mal» (mesmo confirmado), ou FC alta para a potência | Watts 5% abaixo da tabela e pergunta como está; com as duas coisas (caso grave), também três quartos do volume (ponto 12 do atleta) |
| Lacunas | Segue o plano e diz o que fica por verificar |
| Erro de sensor | Segue o plano e avisa que a FC desse treino não serve; guia-se pelos watts |
| Voga diferente da do plano | Segue o plano e pergunta se foi de propósito |
| Só acordos | Segue o plano |

As regras vêm do que o atleta disse na revisão dos relatos: com o atleta doente ou mal,
perguntar como está e baixar a carga (relatos 5 e 8).

## Limites conhecidos

- Os erros do classificador passam para a prescrição. Uma falsa contradição faz o
  treinador perguntar em vez de prescrever, o que é o erro menos grave (prescrever carga
  a mais é o mais grave).
- O plano só está no grafo para as semanas de 17/11 e 22/12/2025 e para os dias de
  2024/25 com relato.
- As tabelas de 2025/26 têm notas sobre séries curtas e longas («até 10–15 W mais
  rápido») que não estão no grafo: os alvos são os da tabela, sem esse ajuste.

## Prescrição semanal (`src/semana.py`)

Acrescentada a 11/12/2026, com o atleta. Em vez de só adaptar o dia seguinte do plano do
clube, o treinador prescreve uma semana inteira com regras da literatura, e verifica se uma
semana (gerada ou do plano do clube) as cumpre. Não usa o LLM.

```
python -m src.semana 2026-12-14 --prova 2027-03-01 [--sessoes 6] [--estado mal|doente]
    [--atleta atleta_A] [--escala ut|zonas] [--lactato 200,250]
python -m src.semana --verificar 2025-11-17
```

| Regra | Valor | Fonte |
|---|---|---|
| Tempo em base (Z1/Z2) | pelo menos 80% | Seiler & Kjerland 2006; Fiskerstrand & Seiler 2004; Treff et al. 2017 (~93% em Z1 em remadores de elite) |
| Sessões duras | 1 até 3 sessões, 2 até 6, 3 com 7 ou mais; nunca em dias seguidos | Atleta e prática do clube (não confirmado em Stöggl & Sperlich 2015) |
| Força | 2 sessões, 3 com 8 ou mais sessões de remo; nenhuma com o atleta doente ou em taper | Treff et al. 2017 (2–3 por semana); atleta (12/12/2026) |
| Tipo das sessões duras | prova a mais de 30 dias: limiar; a 30 ou menos: VO2max | Atleta |
| Sem data da prova | pergunta a data e não prescreve | Atleta |
| N.º de sessões | dias com treino nas 4 semanas anteriores / 4; abaixo de 3 pergunta | grafo (só ergómetro) |
| Séries | do banco `config/banco_series.yaml`, tiradas dos planos do clube | planos no grafo e PDFs |
| Watts | da tabela em vigor; «Zx+» é «acima de Zx» (ponto 8 do atleta) | grafo |
| Taper | prova a 7–13 dias: 60% do volume; na semana da prova: 40%; mesmos watts e mesmo n.º de sessões; sem força; véspera só base curta (30 min) | Bosquet et al. 2007 (2 semanas, volume −41 a −60%, intensidade e frequência mantidas) |
| Atleta mal / doente | mal: watts −5%, sem acrescentar volume (a dura mais pesada passa a base curta se faltar base); doente: só base, ¾ do volume, watts −5%, sem força | Atleta (ponto 12 e 12/12/2026) |

### Vários atletas e modelos de zonas

Cada modelo de zonas é traduzido para uma escala comum de 5 níveis (como os I1–I5 usados por
Seiler), em `config/niveis.yaml`. Para os 80%, os níveis 1 e 2 contam como base e os níveis 3
a 5 como trabalho duro (limiar, VO2max, máximo).

| Nível | Treinador 1 | Treinador 2 (decisão nossa, validada pelo atleta) | Lactato |
|---|---|---|---|
| 1 | Z1 | V18 | < 2 mmol |
| 2 | Z2 | V20 | < 2 mmol |
| 3 | Z3, Z3+, Z4, Z4+ | V22, V24 | 2–4 mmol |
| 4 | Z5-, Z5, Z5+ | V26, V28, V30 | > 4 mmol |
| 5 | Z6 | V32 | > 4 mmol |

- As séries do banco estão escritas na linguagem do treinador 2 (voga) ou do treinador 1 (zona). Para
  outra tabela, cada segmento passa ao alvo do mesmo nível, na mesma posição dentro do nível
  (ex.: Z3+ do treinador 1 → V24 do treinador 2). Assim todas as séries servem a qualquer atleta.
- `--atleta`: o atleta no grafo, com as suas tabelas e os seus treinos.
- `--escala ut|zonas`: o atleta escolhe como vê os níveis: UT2, UT1, Limiar, VO2max, Máximo,
  ou Z1–Z5.
- `--lactato W2,W4`: com os watts a 2 e a 4 mmol/L de um teste de lactato, dispensa a tabela
  (modelo de 3 zonas de Seiler; limiares a 2 e 4 mmol como em Treff et al. 2017).
- Um modelo novo só precisa de uma linha em `config/niveis.yaml`.

Como se conta o tempo: o aquecimento (15 min) e os descansos contam como base (tempo em
zona); os segmentos de nível 3 ou mais contam como duros, também dentro de uma sessão de
base, para o tempo bater com o rótulo. Um dia só é duro se a sessão for de limiar ou VO2max.
Entre épocas (depois do `ate` da última tabela de um treinador), a semana avisa que a tabela
já não vale. Nos planos de 2025/26,
que só têm voga, um segmento a V22 ou mais conta como duro (`VOGA_DURA`, a confirmar). Abaixo
dos 80%, alongam-se as sessões contínuas de base, 10 min de cada vez, até 90 min.

Primeiro resultado (`--verificar`), só com os dias que têm séries no grafo:
- semana de 17/11/2025: 82% em base, 2 dias duros, sem dias duros seguidos, 2 de força;
- semana de 22/12/2025: 70% em base, 3 dias duros, dois seguidos (segunda e terça). A
  segunda tem «80’ SS V20 inc 4x 1K @ V30», mas só o 4 × 1K está no grafo, por isso a base
  está subestimada.

Confirmado pelo atleta a 12/12/2026: a véspera da prova (30 min de base, sem força), 6 min de descanso
nos 4 × 1000 m a V30, 2 blocos de 8 × 1 min em Z5, `VOGA_DURA` = 22, os 5% de redução e os 5 min
entre blocos. V26 passou a VO2max (nível 4).

Referências:
- Fiskerstrand, Å., Seiler, K. S. (2004). Training and performance characteristics among
  Norwegian international rowers 1970–2001. Scand J Med Sci Sports 14:303–310.
- Treff, G., Winkert, K., Sareban, M., Steinacker, J. M., Becker, M., Sperlich, B. (2017).
  Eleven-week preparation involving polarized intensity distribution is not superior to
  pyramidal distribution in national elite rowers. Front Physiol 8:515.
- Seiler, K. S., Kjerland, G. Ø. (2006). Quantifying training intensity distribution in
  elite endurance athletes. Scand J Med Sci Sports 16:49–56.
- Bosquet, L., Montpetit, J., Arvisais, D., Mujika, I. (2007). Effects of tapering on
  performance: a meta-analysis. Med Sci Sports Exerc 39(8):1358–1365.
- Stöggl, T. L., Sperlich, B. (2015). The training intensity distribution among
  well-trained and elite endurance athletes. Front Physiol 6:295.
