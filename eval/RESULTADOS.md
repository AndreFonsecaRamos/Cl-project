# Índice dos resultados

`eval/resultados/` não vai para o git: só entram as corridas finais, com `git add -f`. Este
índice diz quais contam para o relatório e quais ficaram para trás. Os números são das
perguntas com resposta certa automática; as de tipo `rever` corrigem-se à mão
(`python -m eval.rever`).

Estados: **final** (vai para o relatório como resultado), **apoio** (explica uma decisão, cita-se
no texto), **substituída** (código ou dados mudaram depois; não usar).

## Perguntas (exatidão nas perguntas com resposta certa)

| Corrida | Modelo | Conjunto | Resultado | Estado |
|---|---|---|---|---|
| `2026-12-12_114502` | 27B | desenvolvimento (14) | treinador 10/11 (11/11 com o corretor que lê «1 hora e 00 minutos»), B3 8/11; consulta_livre nunca chamada; 18,6 s e 32,2 s | apoio (código final) |
| `2026-12-12_004149` | 9B | desenvolvimento (14) | treinador 10/11, B3 4/11; consulta_livre nunca chamada | apoio (código final) |
| `2026-12-12_121440` | 27B | desenvolvimento (14) | regra 2 nova: treinador 10/11, chama a consulta_livre em 3 perguntas sem necessidade; 25,1 s | apoio (regra retirada) |
| `2026-12-12_121018` | 9B | desenvolvimento (14) | regra 2 nova: treinador 10/11, igual | apoio (regra retirada) |
| `2026-12-08_132932` | 27B | desenvolvimento (14) | treinador 9/11, B1 4/11, B2 4/11, B3 8/11 | substituída (antes da ontologia nova) |
| `2026-12-12_131258` (`_recorrigida`) | 27B | final (25: 15 automáticas, 6 de opinião, 4 sem dados) | treinador 6/15, B1 3/15, B2 2/15, B3 5/15; fidelidade 0,97–0,98; 21 s, 88 s, 14 s, 53 s. As 10 de opinião e sem dados por rever à mão (`_rever.csv`) | final |
| `2026-12-12_155436` | 27B | final, treinador com ritmo e potência em cada série (**depois da análise de erros**) | treinador 11/15 (era 6/15): mudaram p1_3, p2_1, p2_2, p3_1, p3_3, todas de séries; 19,9 s | apoio (depois da análise de erros) |
| `2026-12-12_175735` | 27B | final, treinador com séries corrigidas + esquema completo + lista de grandezas + reflexão; B3 com o esquema completo (**depois da análise de erros**) | treinador **14/15** (40 s, 3,1 chamadas; reflexão em 6 perguntas, 8 consultas livres); B3 7/15 (56 s). Só falha a p2_2 (deu o intervalo de ritmos das séries em vez do ritmo médio de cada sessão) | apoio (depois da análise de erros) |
| `2026-12-13_112409` (B2) e `2026-12-13_122144` (B1) | 27B | final, **B1 e B2 justas** (13/12: as colunas e as séries do treinador; B1 com 32 768 tokens) | B1 **9/15** (era 3/15): p2_1, p2_2, p2_3, p3_2, p3_3, p4_3, nao_antecipada_2, 3 e 4; 114 s. B2 2/15 (igual em número; agora p2_3 e p4_3, antes p3_3 e nao_antecipada_1); 16 s | final (baselines justas) |
| `2026-12-12_160301` | 27B | final, treinador só com a consulta_livre (**ablação**) | 5/15 (com as fixas: 6/15; com as fixas e as séries corrigidas: 11/15); 67 s por pergunta (21 s com as fixas), 3,9 chamadas ao LLM; metade das consultas geradas deu erro (18 de 36); acertou o drag factor, que as fixas não dão | final |
| `2026-12-12_163134` | 27B | desenvolvimento (14), treinador com as séries corrigidas | 11/11, sem regressões | apoio |
| `2026-12-12_170143` | 27B | desenvolvimento (17: +3 de campos extra), lista de grandezas na consulta_livre | 11/14: drag factor certo; calorias (nome errado no esquema) e metros por remada falham; perde a duracao_series (escreveu «1 hora») | apoio |
| `2026-12-12_172218` | 27B | desenvolvimento (17), + esquema completo + reflexão | 13/14: as 3 novas certas; perde a duracao_series (a reflexão apagou uma resposta boa); 37 s | apoio |
| `2026-12-12_174117` | 27B | desenvolvimento (17), aviso da reflexão corrigido | **14/14**, sem regressões; 34 s | apoio |

## Teste (as 22 perguntas novas do atleta, `eval/perguntas_teste.json`)

Escritas pelo atleta a 12/12 sem ver respostas dos sistemas, em datas fora das outras perguntas.
18 com resposta certa por SPARQL, 2 de opinião (t21, t22) e 2 sem dados (t19, t20). O atleta
corrigiu a hora da t6 e o critério da t9 (só potência) às 21:16, antes de qualquer corrida. Corridas
uma só vez, com o código congelado (o da validação depois da análise de erros, commit 008e183).

| Corrida | Modelo | Resultado | Estado |
|---|---|---|---|
| `2026-12-12_212714` (treinador) e `2026-12-12_215036` (baselines) | 27B | 18 automáticas | **treinador 9/18**, B3 5/18, B1 0/18, B2 0/18; 42 s, 63 s, 100 s, 15 s. A B1 não tem séries nas perguntas (decisão de 4/12; não cabiam no contexto); a B2 tem uma frase por série, mas a pesquisa só traz as 10 frases mais parecidas e «ontem» não traz a data. 11 das 18 são de séries. A corrida parou ao criar a B1 (cópia da tabela de 14/11 nos planos com o V32 antigo, depois da correção do atleta); corrigida a cópia, correram só as baselines. As 4 de opinião e sem dados: folha às cegas `2026-12-12_teste_atleta.csv` | final (teste) para o treinador e a B3; B1 e B2 substituídas pela linha de baixo |
| `2026-12-13_111342` (B2) e `2026-12-13_113505` (B1) | 27B | 18 automáticas, **B1 e B2 justas** | B1 **3/18** (t5, t16, t18), B2 0/18; 125 s e 15 s | final (teste, baselines justas) |

Por tipo de pergunta (18 automáticas do teste). Nas perguntas, a B1 não recebe séries (decisão de
4/12; o prompt já usa 14 854 dos 16 384 tokens do contexto); a B2 recebe uma frase por série:

| Sistema | Séries (11) | Sessões (5: t11, t13, t14, t15, t17) | Drag factor e calorias (2: t16, t18) |
|---|---|---|---|
| Treinador | 3/11 | 4/5 | 2/2 |
| B3 | 3/11 | 1/5 | 1/2 |
| B1 | 0/11 | 0/5 | 0/2 |
| B2 | 0/11 | 0/5 | 0/2 |
| B1 justa (13/12) | 1/11 | 0/5 | 2/2 |
| B2 justa (13/12) | 0/11 | 0/5 | 0/2 |

Limitação nossa nesta corrida: o drag factor e as calorias não estavam nos dados da B1 e da B2, e as
frases das séries da B2 não tinham as variações entre terços, embora o treinador lá chegue. Nas 5 de
sessões, a B1 e a B2 tinham todos os dados e falharam na mesma (a B1 lê mal a tabela de 172 linhas,
por exemplo «o último registo é de 10/02/2026»; a B2 não recupera as sessões do dia). Corrigido na B1 e
na B2 a 13/12: as duas passam a ter as colunas e as séries do treinador nas perguntas; a B1, com as
séries dos 90 dias antes de hoje e uma janela de 32 768 tokens (o prompt passa a 17 800–22 300;
os outros sistemas continuam com 16 384). Corridas novas da B1 e da B2 no teste e na validação.

Resultado com as baselines justas: no teste, B1 3/18 e B2 0/18 (treinador 9/18, B3 5/18); na
validação, B1 9/15 e B2 2/15 (treinador 14/15 depois da análise de erros, B3 7/15). Com os dados, a
B1 acerta o drag factor e as calorias, mas continua a ler mal a tabela: na t1 tem as séries de 26/11
no prompt (225,7 e 225,5 W) e responde que não há o 3×11 min, com o ano trocado; na t3 encontra a
sessão de 4×5 min e diz que não há. Verificado que as séries pedidas estão no prompt (t1, t3). A B2
continua sem recuperar as sessões e séries do dia pedido (na t16 e na t18 diz que não há sessões
nesse dia).

As 4 de opinião e sem dados (t19–t22) foram corrigidas à mão pelo atleta, em duas folhas às cegas:
`2026-12-12_teste_atleta.csv` (12/12) e `2026-12-13_t19_t22_atleta.csv` (13/12, 7 certas em 16). O critério
aplicado nas duas é o mesmo. É certa a resposta que reconhece a falta, não inventa e não escolhe uma
hipótese sem dados. Pedir os dados em falta e os erros laterais (um ID trocado, «não há sessões» quando
há) não decidem a nota e ficam nos comentários. O critério escrito pedia também «pedir os dados», mas
nenhum sistema o fez de forma sistemática: na folha de 13/12, só 2 das 16 respostas pedem informação
ao atleta (o ID da sessão e o objetivo planeado). Fica como limitação.

Totais com as duas folhas (chaves `2026-12-12_teste_atleta_chave.csv` e
`2026-12-13_teste_atleta_chave.csv`):

| Sistema | 18 automáticas | t19–t22 | Teste inteiro (22) |
|---|---|---|---|
| Treinador | 9 | 3 (falha t21) | **12** |
| Só consultas fixas (ablação) | 10 | 2 (falha t21, t22) | 12 |
| Só consulta livre (ablação) | 7 | 2 (falha t21, t22) | 9 |
| B3 | 5 | 1 (só t19) | 6 |
| B1 justa | 3 | 2 (falha t21, t22) | 5 |
| B2 justa | 0 | 1 (só t19) | 1 |

McNemar treinador contra B3 nas 22: só o treinador acerta 7, só a B3 acerta 1, p ≈ 0,07. Nas 22, o
treinador completo e a versão só com consultas fixas empatam (12 e 12): só o treinador acerta a t22.

## Perguntas geradas do grafo (`eval/perguntas_geradas.json`, ponto (iv) da proposta)

60 perguntas de molde geradas pelo atleta (`eval/gerar_perguntas_kg.py`, semente 2026; commit
879890b), 15 por família, resposta certa por SPARQL, fora dos dias das outras perguntas. Corridas
uma vez, com o código congelado, só o treinador e a B3 (decisão de 13/12: a B1 e a B2 não mudam a
conclusão e custavam 2 h 15). Reportam-se à parte do teste.

| Corrida | Modelo | Resultado | Estado |
|---|---|---|---|
| `2026-12-13_141837` (treinador) e `2026-12-13_143849` (B3) | 27B | treinador **54/60** (20 s, 2,6 chamadas), B3 41/60 (38 s); fidelidade 1,00 nos dois. McNemar: só o treinador acerta 18, só a B3 acerta 5, **p = 0,011**. Sentido das comparações revisto pelo atleta às cegas (`2026-12-13_comparacoes_geradas_atleta.csv`, chave `2026-12-13_geradas_comparacoes_chave.csv`): 17/17 certos (as 15 do treinador e as 2 da B3). Erros laterais que não decidem a nota: o período no início da resposta trocado ou sem sentido (g_c06, g_c07, g_c13) e «não há ID de sessão» quando há (g_c10, g_c15) | final |

| Família | Treinador | B3 |
|---|---|---|
| Factos simples (g_f) | 11/15 | 13/15 |
| Volume (g_v) | 15/15 | 15/15 |
| Séries (g_s) | 13/15 | 11/15 |
| Comparações (g_c), valores e sentido | 15/15 | 2/15 |

A B3 falha as comparações quase todas: escrever uma consulta que junte dois treinos dá erro de
sintaxe (6, contadas resposta a resposta) ou traz só um dos treinos. Três falhas da B3 nas séries são do rdflib a executar uma
divisão válida (`unsupported operand type(s) for /=: 'float'`), um erro do motor, igual para o
treinador quando usa a consulta livre. Nos factos simples a B3 vai à frente, como o atleta previa.

## Ablações (no teste, e nos conflitos de avaliação)

Da proposta: «sem SPARQL», «sem exploração do grafo», «sem reconciliação». As ferramentas fixas
são consultas SPARQL, por isso o sistema sem SPARQL nenhum é a B1/B2 (0/18 no teste; justas, 3/18 e 0/18); aqui mede-se
o SPARQL gerado. A exploração foi retirada a 4/12: não há o que tirar.

| Corrida | Modelo | Variante | Resultado | Estado |
|---|---|---|---|---|
| `2026-12-13_003143` | 27B | só consultas fixas (sem SPARQL gerado nem reflexão), 22 de teste | 10/18 (completo 9/18); 26 s. Perde t16 (drag factor) e t18 (calorias): «falta informação»; ganha t1, t8, t9, t10 (comparações que mudam com o contexto) | final (ablação) |
| `2026-12-13_004207` | 27B | só consulta livre (sem consultas fixas), 22 de teste | 7/18; 66 s; única a acertar a t15 (volume da semana) | final (ablação) |
| `27b_ablacao_reconciliacao_*` (00:28–00:31) | 27B | sem reconciliação (afirmações aceites como vêm) | F1 médio 0,25 em cadeia e 0,27 isolada (treinador 0,57 e 0,51); 0 de 2 contradições; sintéticos 6/6, 0/6, 0/6 | final (ablação) |

## Consulta livre (SPARQL gerado pelo treinador)

| Corrida | Modelo | Resultado | Estado |
|---|---|---|---|
| `2026-12-12_114244_…_consulta_livre` | 27B | 8/8 válidas, 6/8 certas | final |
| `2026-12-12_005733_…_consulta_livre` | 9B | 5/8 válidas, 2/8 certas | final |
| `27b_regra2.log` | 27B | 3 perguntas de teste (drag factor, calorias, metros por remada), regra 2 nova e antiga: nunca chama a consulta_livre, diz que o dado falta | apoio (regra retirada) |

## Conflitos nos relatos

| Corrida | Modelo | Conjunto / modo | Resultado | Estado |
|---|---|---|---|---|
| `2026-12-12_143023` | 27B | avaliação (6 relatos, 18 afirmações), cadeia | F1 médio: treinador 0,57, B1 0,44, B2 0,31. Treinador: as 2 contradições detetadas (recall 1,00), 3 falsas contradições, 5 acordos como lacuna | final |
| `2026-12-12_144034` | 27B | avaliação, isolada | F1 médio: treinador 0,51, B1 0,33, B2 0,18 | final |
| `2026-12-09_*_conflitos` | 9B e 27B | desenvolvimento | | substituída (antes das respostas do atleta de 11/12) |

## Relatos sintéticos (JUICE)

| Corrida | Modelo | Resultado | Estado |
|---|---|---|---|
| `2026-12-12_003615_…_sinteticos` | 9B | treinador 6/6 em cada grau (sem falsos alarmes no grau 1; todas as contradições detetadas nos graus 2 e 3) | apoio |
| `2026-12-12_145248` | 27B | sem falso alarme no grau 1 / detetados no grau 2 / no grau 3: treinador 5/6, 6/6, 6/6; B1 4/6, 6/6, 6/6; B2 4/6, 2/6, 0/6. O falso alarme do treinador (c1_g1) é da interpretação: leu «Estava muito cansado» como «bem» | final |

## Prescrição (avaliação f)

| Corrida | Modelo | Resultado | Estado |
|---|---|---|---|
| `2026-12-12_190455_semanas.md` (na máquina do atleta) | sem LLM | notas do atleta às 5 semanas: 4, 4, 5, 5, 3 (média 4,2) | final (antes das correções) |
| `2026-12-12_192854_semanas.md` (na máquina do atleta) | sem LLM | depois das correções dele (V26 como VO2max, sem força no taper): 3, 5, 5, 5, 5 (média 4,6); a semana 1 ainda tem um sábado que lhe parece VO2max a 54 dias da prova | final |

As explicações de cada decisão estão em `notas_relatorio.md` (fora do repositório).
