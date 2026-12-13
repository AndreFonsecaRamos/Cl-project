# Notas para o relatório

Decisões e medições que vale a pena referir no relatório. Uso interno.

## Desempenho do rdflib com observações SOSA

**Medido em:** 2026-12-02, rdflib 7.6.0, `data/generated/sessoes.ttl` (153 sessões).

**Consulta:** `sparql/periodo_sessoes.rq` (sessões de um período com distância e
duração), semana de 17 a 23 de novembro de 2025 (11 sessões).

| Versão | `sosa:observedProperty` | Tempo | Linhas |
|---|---|---:|---:|
| Natural | fixa (`remo:distancia`, `remo:duracaoAtivaS`) | 81,5 s | 11 |
| Usada | variável + `FILTER (?prop = remo:...)` | 0,08 s | 11 |

**Porquê:** o rdflib ordena os triplos de um padrão pelo número de termos
conhecidos e avalia primeiro os que têm mais. Com a propriedade fixa, os dois
triplos `?obs sosa:observedProperty remo:...` passam à frente e, como não
partilham variáveis, o motor combina todas as observações de distância com
todas as de duração (296 × 296) antes de as ligar à sessão. Com a propriedade
numa variável, começa pela sessão e só depois procura as observações dela.

**Para o relatório:**
- Justifica a forma das consultas, que parece pouco idiomática.
- É um custo concreto do modelo SOSA (uma observação por grandeza obriga a
  juntar observações) num motor sem otimização por estatísticas.
- Liga-se à métrica de eficiência (tempo por resposta).

**Voltou a acontecer com o grafo maior (2026-12-04, 19 159 triplos, até 9 observações
por sessão):** a versão «usada» passou a demorar 1,6 s em qualquer período (combina as
observações de todas as sessões antes de filtrar a data). Com as sessões do período
escolhidas num bloco `{ }` próprio e cada observação noutro bloco, com a grandeza numa
variável + FILTER: 0,16 s numa semana, 0,52 s nas 153 sessões, mesmas linhas. Juntar
FC e cadência em OPTIONAL à versão antiga, sem blocos, dava 7,4 s.

**Cuidado:** o problema é do otimizador do rdflib, não do SOSA nem do SPARQL.
Não testámos num triplestore (Fuseki, GraphDB), por isso não afirmar como se
comportaria. Se o grafo crescer (FC, parciais), voltar a medir.

**Formulação sugerida:**
> No rdflib, fixar `sosa:observedProperty` em duas observações da mesma sessão
> levava o motor a combinar todas as observações antes de as ligar à sessão
> (81,5 s numa semana de dados). Colocar a propriedade numa variável filtrada
> reduziu o tempo para 0,08 s, com o mesmo resultado.

## Modelo de embeddings da B2

**Escolha:** `bge-m3` no Ollama (1,2 GB, vetores de 1024 dimensões).

**Porquê:**
- As perguntas são em português. O `bge-m3` é multilingue; alternativas comuns
  no Ollama (`nomic-embed-text`, `mxbai-embed-large`) foram feitas sobretudo
  para inglês.
- Uma B2 com um modelo fraco em português seria uma baseline fácil de criticar
  («ganharam a uma baseline mal montada»).
- Não precisa de prefixos no texto (o `nomic-embed-text` pede `search_query:` /
  `search_document:`), o que simplifica o código.
- Corre localmente, como o LLM: os dados do atleta não saem da máquina.

**Medido em:** 2026-12-03, primeiro embedding (com carregamento do modelo): 0,9 s.
Falta medir a indexação das 153 sessões e o tempo por pergunta.

**Para o relatório:** citar o modelo e a razão numa frase na secção das baselines.

## Formato do texto de cada sessão na B2

**Medido em:** 2026-12-03, `bge-m3`, 153 sessões. Posição (1 = mais parecida)
das 3 sessões de 22/11/2025:

| Pergunta | A: linha da B1 (`108756546;2025-11-22 18:56;1003;…`) | B: frase («Sessão 108756546, sábado, 22 de novembro de 2025, 18:56: 1003 m em …») |
|---|---|---|
| «Quantos metros remei a 22 de novembro de 2025?» | 13, 19, 21 | 1, 11, 21 |
| «Qual foi o meu ritmo no dia 22/11/2025?» | 15, 21, 31 | 6, 18, 20 |

Indexar as 153 sessões: ~2 s em qualquer formato.

**Decisão:** formato B. Mesmos campos que a B1 (comparação justa), mas em texto
corrido, que é o que dá à B2 a melhor hipótese.

**Para o relatório:**
- Mesmo no melhor formato, a pesquisa vetorial falha datas e números exatos.
  É uma limitação da abordagem, não da implementação, e justifica o KG.
- Não se filtrou por data antes da pesquisa: isso já não seria RAG vetorial.

## B2: pesquisa vetorial vs híbrida (teste exploratório)

**Medido em:** 2026-12-03, `bge-m3`, 153 sessões no formato frase, k = 10.
Híbrida = BM25 (palavras exatas) + vetores, juntos por RRF (1/(60+posição)).
Nº de sessões certas no top 10:

| Pergunta | Certas | Vetorial | BM25 | Híbrida |
|---|---:|---:|---:|---:|
| Metros a 22 de novembro de 2025 | 3 | 1 | 3 | 3 |
| Ritmo no dia 22/11/2025 | 3 | 1 | 2 | 2 |
| Metros de 17 a 23 de novembro | 11 | 5 | 5 | 6 |
| Sessões em março de 2025 | 21 | 10 | 10 | 10 |
| Ritmo da sessão 108757483 | 1 | 1 | 1 | 1 |

**Leitura:** a híbrida encontra melhor datas exatas escritas por extenso, mas
não resolve intervalos de datas, períodos com mais de k sessões, nem as contas
(feitas sempre pelo LLM).

**Decisão:** a B2 fica só vetorial (RAG «de manual», como na proposta). A
híbrida fica como variante a fazer se houver tempo; senão, entra no relatório
como argumento: mesmo melhorando a pesquisa, as agregações continuam a falhar.

**Também observado (pergunta 1 da demo):** a B2 respondeu 14 999 m (certo:
61 274 m). As 3 sessões que citou somam 20 303 m e ignorou uma sessão da semana
que estava no prompt. Erra na pesquisa e no LLM. Disse ainda que «não há
sessões de terça a sábado», apesar do aviso no prompt de que podia haver outras.

## B3: consulta escrita só com o esquema vs com exemplo

**2026-12-03, qwen3.5:9b, pergunta «Quantos metros remei de 17 a 23 de novembro de 2025?».**

- **Só com o esquema:** consulta com o plano certo (filtrar a semana em UTC, somar
  distâncias), mas mal executada: usou `remo:dataInicio` como valor em vez de ir
  buscar `?sessao remo:dataInicio ?data`; ligação ao contrário
  (`?sessao sosa:hasFeatureOfInterest ?obs`); subconsulta desnecessária que
  reutiliza `?distancia`. Os mesmos erros de quem aprende SPARQL.
- **Com 3 regras gerais e 1 exemplo** (cadência dos intervalos de 4 fev 2025,
  tipo de pergunta fora da avaliação): consulta correta, 61 274 m.

**Regras para ser justo:** regras gerais sobre o grafo, nunca sobre uma pergunta;
exemplo fora da avaliação; prompt fechado antes de avaliar. A regra 3 (grandeza
numa variável + FILTER) evita a armadilha dos 80 s do rdflib: a B3 mede a
tradução, não o conhecimento dos defeitos do motor. Mantém-se um tempo limite.

## Exploração do grafo (PoG): o modelo de 9B não explora sozinho

**2026-12-04, qwen3.5:9b, pergunta de desenvolvimento «Como correram as séries do
treino de 20 de novembro de 2025?».** As séries são os 2 intervalos da sessão
108655679 (4994 m e 4991 m, 20 min, cadência 19). Uma só pergunta: indicação, não resultado.

| Versão | Chega às séries | Tempo |
|---|---|---|
| Treinador sem exploração | 0/3: inventa «não há sessões a 20 de novembro», sem consultar nada | ~1 s |
| Com a ferramenta descrever | 0/3: dá as 2 sessões certas e para | ~2–4 s |
| Com descrever + modo de raciocínio do modelo | 3/3, resposta certa | 17–22 s |
| Com descrever + verificação pelo mesmo modelo (só pergunta e resposta) | 0/3: aceita a resposta incompleta | ~2–6 s |
| Com descrever + relações de cada sessão na lista (ex.: `"temIntervalo": 2`) | 0/2 | ~2–4 s |

**Leitura:**
- O acesso ao grafo funciona: quando o modelo descreve a sessão e os intervalos,
  os números estão certos.
- Ter o KG não basta para o modelo o consultar: sem ferramenta que encaixe, inventa (L2).
- A causa mais provável está na interpretação: o modelo lê cada sessão do dia como uma
  «série» («Série de 1003 m», «Série longa de 9985 m»), por isso acha a resposta
  completa e não explora. O modo de raciocínio percebeu que os 1003 m eram o aquecimento.
  O grafo não diz o papel de cada sessão no treino do dia (aquecimento, trabalho
  principal), embora a semana validada o tenha e a ontologia declare `remo:papelNoTreino`.
- A verificação pelo próprio modelo, sem ver o que foi explorado, aceitou a resposta
  incompleta e uma inventada. Liga-se à limitação que o PoG admite: o LLM julga mal se
  a informação chega.
- Remendos no prompt (frase na descrição, regra geral) não resolveram (0/3, 1/3).

**Cuidado:** decidir com as perguntas de desenvolvimento do atleta, não com esta. Os
exemplos passam para as respostas: o modelo copiou o identificador do exemplo da
descrição da ferramenta e o da regra 3 do prompt («a última sessão foi a de 17 de
novembro (sessão 108542497)», falso). Também adivinha identificadores (`sessao_153`,
do «153 sessões registadas») em vez de procurar pela data.

**Sensibilidade do 9B ao prompt:** trocar só o exemplo da regra 3 por «ex.: sessão
<número>» fez a pergunta 2 da demo (ritmo e potência a 22/11/2025) passar de 3/3 certa
para 3/3 errada: respondeu «Não há sessões registadas» sem consultar nada. Revertido.
Qualquer mudança ao prompt ou às ferramentas tem de ser testada em várias perguntas,
não só na que motivou a mudança.

## Conflitos: o classificador contra as baselines

**Medido em:** 2026-12-09, os 14 relatos de desenvolvimento (38 afirmações, das quais
só 1 é contradição). F1 médio das 3 classes (acordo, contradição, lacuna):

| Sistema | 9B isolado | 27B isolado | 9B em cadeia | 27B em cadeia |
|---|---:|---:|---:|---:|
| Treinador (classificador) | 0,70 | 0,75 | 0,68 (0,70 depois de clarificar a falha da cinta) | 0,67 |
| B1 | 0,30 | 0,34 | 0,31 | 0,35 |
| B2 | 0,26 | 0,27 | 0,31 | 0,32 |

Verificações (o que os dados mostram e o relato não diz), nos 4 casos do treinador:
contradição com o plano 1/1 e erro de sensor 2/3, sem falsos alarmes. As baselines no
27B não apanham nenhum erro de sensor e fazem 4 a 8 verificações de plano (1 certa).

**Leitura:**
- O treinador ganha sobretudo na lacuna: as baselines dizem acordo ou contradição quando
  os dados não chegam (a B1 no 9B acerta 1 de 12 lacunas; o treinador, 9).
- Em cadeia, o treinador quase não perde (0,70 → 0,68 no 9B). Pugh et al. caíram de
  84,4% para 70,8%. Aqui a extração só perdeu 1 das 38 afirmações no 9B (2 no 27B).
- Com só 1 contradição real no desenvolvimento, o F1 da contradição não diz nada: é
  preciso o conjunto sintético (JUICE).
- As baselines inventam contradições (a B1 em cadeia, no 9B: 13 previstas, 1 real).

**Cuidado:** afinado 3 vezes no desenvolvimento; os relatos da avaliação não foram
usados. Os números das baselines na tabela são de antes de receberem a estrutura do plano
do dia (que o classificador já usava). Depois de a receberem (9B, isolado): B1 0,30 →
0,42, B2 0,26 → 0,31; o treinador fica em 0,70. A B1 deixou de ler «30’’» como 30
segundos. Nas perguntas, a B2 com as séries na pesquisa passou de 4/11 para 5/11.

## Interpretação das afirmações: um esquema por tipo

**Medido em:** 2026-12-09, 9B, isolado, desenvolvimento. Com um esquema JSON único (todos
os campos opcionais), o 9B deixava de fora o campo que importava (o sentido do estado, o
que aconteceu ao plano) e preenchia os outros ao acaso (`periodo: manha` em quase tudo,
zeros). F1 médio 0,36. Com uma chamada por tipo e o campo principal obrigatório: 0,59.
Com três ajustes às regras (aquecimentos fora do trabalho, «mal» como o «duro», dia só
de força): 0,70.

**Para o relatório:** o LLM só lê o relato; quem decide a classe é o código. A lição do
JUICE (um contexto convincente sobrepõe-se ao que o modelo sabe) é a razão de o LLM não
arbitrar.

## FC média do resumo do Concept2

**Medido em:** 2026-12-08, 83 sessões contínuas com o ficheiro de remadas completo.
Resumo do Concept2 menos a média das remadas pesada pelo tempo: +2,9 bpm na sessão
toda; +0,1 sem o primeiro minuto; −0,8 sem os dois primeiros. Nas sessões de 10 min ou
mais, sem os 2 primeiros minutos, só 4 em 49 passam de 5 bpm. Nas sessões com séries, o
resumo não é uma média: 182 contra 160,4 (média das séries) a 05/02/2025; 178 contra
150,5 a 22/12/2025.

**Decisão:** o resumo fica em `fcResumoConcept2`; a `fcMedia` é o resumo nas contínuas
e a média das séries pesada pela duração nas sessões com séries.

## B1: os dados todos no prompt deixam de caber

**Medido em:** 2026-12-09, tokens contados pelo Ollama (`prompt_eval_count`), 9B.
- Perguntas: o prompt da B1 tem 14 605 tokens (tinha ~8 300 a 3/12; cresceu com a coluna
  do fim e com os planos). A tabela das séries tem 9 047: com ela, 23 650, para um
  contexto de 16 384. A B1 fica sem séries nas perguntas.
- Relatos: com a tabela inteira, 15 161 tokens mais 4 000 para a resposta. Passou a
  receber só o dia e os 90 dias anteriores (2 300 a 8 700 tokens).

**Para o relatório:** é o limite da abordagem «cola tudo no prompt», e um argumento a
favor do KG: o treinador vai buscar só o que precisa. Aumentar o contexto de todos os
sistemas para 32 mil foi posto de parte pela memória e pelo tempo do 27B.

## Prescrição: adaptar o plano do clube, não inventar

**2026-12-09.** O treinador prescreve o plano do dia com os watts da tabela de alvos e
ajusta-o ao último relato, por regras, sem nunca subir a carga (contradição: pergunta
primeiro; «mal» ou FC alta: menos uma série; sem plano: não prescreve). Regras em
`docs/decisoes_prescricao.md`.

**Para o relatório:**
- Responde ao problema da proposta: prescrições plausíveis mas não verificáveis.
- Os erros do classificador passam para a prescrição. No 9B em cadeia, «o pulso e os
  watts estão assim maus» foi lido como falha da cinta, e o treinador perguntou em vez de
  prescrever: falha para o lado seguro.
- A tabela de alvos de janeiro de 2025 não tem a Z3+ que os planos de fevereiro pedem:
  a prescrição diz «sem alvo na tabela» em vez de inventar.

## Perguntas da avaliação

As 25 perguntas da avaliação (`docs/perguntas_avaliacao_candidatas.json`, do atleta) nunca
foram corridas nem usadas para afinar (verificado a 2026-12-09 nos ficheiros de
resultados). As respostas certas em SPARQL escrevem-se depois de congelar o código.

## Relatos sintéticos com graus de conflito (JUICE)

**Feito a:** 2026-12-12. `eval/sinteticos.json` (6 cenários × 3 graus = 18 relatos) e
`eval/avaliar_sinteticos.py`.

**Porquê:**
- **Poucas contradições reais.** Nos 20 relatos do atleta há só 3 contradições (1 no
  desenvolvimento, 2 na avaliação): o F1 da contradição não diz nada sozinho. Pugh et al.
  juntam sessões reais e cenários sintéticos pela mesma razão; a proposta prometia «os
  conflitos de teste seguirão o JUICE».
- **Os três graus vêm do JUICE (Li et al. 2025):** sem conflito; substituição (uma frase com
  o facto errado); conflito coerente (o facto errado reforçado por um parágrafo
  convincente). O JUICE mostra que, quanto mais coerente é o contexto falso, mais o modelo o
  segue: no Gemma-2B, 78,1% certo sem conflito, 11,3% com substituição e 0,2% com conflito
  coerente (média dos 6 conjuntos de dados); pedir ao modelo que ignore o contexto quase não
  ajuda no conflito coerente (10,5%).
- **Ligação ao nosso desenho:** é a razão de o LLM não arbitrar os conflitos. No treinador, o
  LLM só lê o relato (extrai e interpreta) e o código compara com o grafo; na B1 e na B2 é o
  LLM que decide. A hipótese a testar é a do JUICE: as baselines devem detetar menos
  contradições no grau 3 do que no grau 2; o treinador não deve mudar.

**Como se mede:** em cadeia (o sistema separa as afirmações sozinho). Grau 1: erro se der
alguma contradição (falso alarme). Graus 2 e 3: detetado se der pelo menos uma contradição.

**Primeiro resultado (9B, só o treinador):** 6/6 sem falso alarme no grau 1, 6/6 detetados no
grau 2 e 6/6 no grau 3.

**Ressalvas a escrever:**
- A verdade de cada cenário vem das regras do classificador (FC esperada, carga, séries do
  plano): o teste mede a resistência a um relato convincente, não a validade das regras.
- Os dias são de relatos de desenvolvimento (textos novos, dados já vistos).
- Os cenários cobrem os tipos em que há contradição possível: o feito nunca é contradição
  (falta de registo não quer dizer que não treinou).

## Prescrição semanal: como se conta o tempo duro

**Corrigido a:** 2026-12-12 (`src/semana.py`, do atleta).

**O problema:** nas semanas geradas, os minutos a V22 dentro das sessões de base contavam como
base, embora o rótulo dissesse «Limiar» (nível 3 em `config/niveis.yaml`) e o `--verificar`
dos planos do clube os contasse como duros. Na semana de 24/11/2025, os 84% em base passavam
a ~78% se contados como duros.

**A correção:** o tempo em zona (para os 80%) conta pelo nível de cada segmento: nível 3 ou
mais é duro, também dentro de uma sessão de base. O dia duro conta pelo objetivo da sessão
(limiar ou VO2max): uns minutos de nível 3 numa sessão de base não a tornam um dia duro.

**Porquê assim:** a distribuição da intensidade mede-se de duas formas na literatura, pelo
tempo em cada zona ou pelo objetivo de cada sessão, e dão números diferentes (Seiler &
Kjerland 2006 comparam as duas). Usamos cada uma onde faz sentido: o tempo para os 80%, o
objetivo para contar os dias duros. Depois da correção, a semana de 24/11/2025 alonga a base
de terça e de quinta para 90 min e fica com 82% em base.

**Também corrigido:** entre épocas (depois do fim da última tabela de um treinador, ponto 3
do atleta), a semana avisa que a tabela já não vale; antes usava a do treinador 1 em setembro de
2025 sem aviso.

## Consulta SPARQL dinâmica no treinador (BYOKG-RAG)

**Feito a:** 2026-12-12, sem commit (o segundo autor decide se fica).

**O que é.** Ferramenta `consulta_livre` do treinador (`src/treinador.py`). Quando as consultas
fixas não dão o que precisa, o treinador escreve um pedido em português (ex.: «os watts-alvo de
cada voga na tabela aplicada às sessões de 20 de novembro de 2025»). Outra chamada ao LLM escreve
a consulta SPARQL, e o resultado (as linhas, ou o erro do rdflib) volta ao treinador como
evidência. Quem escreve a consulta é o código da B3 (`B3.consultar`), com o mesmo prompt e as
mesmas regras: o treinador não tem nenhuma vantagem sobre a B3 na escrita de SPARQL. A chamada
extra conta nas chamadas ao LLM. A descrição da ferramenta diz para a usar só quando as consultas
fixas não chegam.

**Mudanças.**
- `src/treinador.py`: a ferramenta na lista, `self.escritor = B3(...)`, o despacho em
  `_consultar` e a contagem das chamadas.
- `src/baselines/b3.py`: método público `consultar(pedido)`, que escreve e corre a consulta; o
  resto da B3 fica igual.
- `prompts/b3_consulta.md`: só o esquema, porque o prompt da B3 é fechado. Entraram as tabelas
  de alvos, os segmentos do plano, as repetições, blocos e descanso planeados, `tabelaAplicada`,
  `papelNoTreino`, `fcResumoConcept2` e `coberturaFcPct`. Já estavam no grafo, mas a B3 não os
  conhecia. A B3 ficou com 4/11 no 9B, como antes.
- `eval/avaliar_consulta_livre.py`: teste novo (abaixo).

**Porquê.** No BYOKG-RAG, a melhor estratégia depende da pergunta. Nas perguntas com agregações
(KG empresarial), a exploração obtém 3,4%, a consulta gerada 55,3% e a combinação das estratégias
64,9%. As nossas consultas fixas cobrem as perguntas previstas e fazem as contas por SPARQL (L1).
A consulta gerada cobre o resto, sem pôr o esquema todo no prompt do treinador. Se a consulta
falha, o treinador recebe o erro como resultado da ferramenta.

**Testes** (qwen3.5:9b, temperatura 0):
1. As 14 perguntas de desenvolvimento (`2026-12-12_004149`): treinador 10/11 e B3 4/11, sem
   mudanças em nenhuma pergunta face a 9/12. O treinador nunca chamou a `consulta_livre`
   (periodo_sessoes 5 vezes, periodo_volume 5, periodo_intervalos 3, periodo_plano 2). Estas
   perguntas respondem-se com as consultas fixas, por isso o teste só mostra que a ferramenta
   não estragou nada.
2. Uma chamada à força (tabela aplicada a 20/11/2025): consulta inválida.
3. Teste próprio, `python -m eval.avaliar_consulta_livre` (`2026-12-12_005733`): 8 pedidos sobre
   o que as consultas fixas não dão (3 de tabelas de alvos, 2 de segmentos do plano, papel das
   sessões, cobertura da FC, FC do resumo Concept2), cada um com uma consulta certa escrita à mão.
   Válida = corre sem erro; certa = o resultado tem todos os valores da consulta certa.
   **5/8 válidas, 2/8 certas** (o papel das sessões e a FC do resumo). Uma tentativa por pedido:
   com temperatura 0 a mesma pergunta dá a mesma consulta (o pedido do teste 2 deu o mesmo erro).
   As falhas:
   - sintaxe (3): `temAlvo` sem `remo:` (2 pedidos de tabelas) e um triplo partido (cobertura);
   - campos obrigatórios em vez de `OPTIONAL`: nos segmentos de 21/11 pede distância e duração a
     cada segmento, e nenhum tem as duas, por isso dá 0 linhas;
   - estrutura errada: nos segmentos de 26/12 liga os segmentos ao plano em vez da opção e junta
     as sessões do dia, por isso dá 0 linhas;
   - quase certa: na tabela de 23/12 vêm 7 de 8 alvos. Falta o V32, que é `potenciaAlvoMinima`
     («310 ou mais»). Procurou também a tabela pela data exata de início, em vez da última em
     vigor, o que só resulta porque a tabela começou nesse dia.

**O que não fiz, e porquê.**
- Segunda tentativa com o erro do rdflib: ajudaria nas 3 falhas de sintaxe, mas a B3 teria de a
  ter também (é o mesmo escritor, e as baselines têm de ser justas). Isso muda a baseline, e a
  decisão é do segundo autor.
- Afinar o prompt: o prompt da B3 é fechado (só o esquema se atualiza), e afiná-lo para estes 8
  pedidos seria sobreajuste.

**Leitura.** No 9B a ferramenta não traz ganho: o treinador não a chama e, quando é chamada,
acerta 2 em 8. Isto bate com a B3 no 9B (4/11). No 27B, a B3 escreve consultas muito melhores
(8/11 no desenvolvimento, a 8/12), por isso a decisão fica para o 27B. Correr
`caffeinate -i env RKG_MODELO=qwen3.5:27b python -m eval.avaliar_consulta_livre` e ver nas
perguntas de desenvolvimento se o treinador 27B a chama.

**Para o relatório.** Descrever a ferramenta como extensão híbrida, com as consultas fixas e a
consulta gerada, como no BYOKG-RAG, e com este teste próprio. Não a apresentar como ganho sem o
resultado no 27B. Se ficar sem uso, isso também é um resultado: com consultas fixas disponíveis,
o modelo não as troca pela consulta gerada.

**Achado ao mesmo tempo:** `config/blocos_continuos.json` está vazio, por isso o grafo não tem
nenhum bloco contínuo nem W/bpm, embora o código para os calcular exista. O checklist dava-o como
feito; está corrigido.

## Limitações dos relatos sintéticos (revisão de 2026-12-12)

- 18 relatos, 6 cenários, mas só 5 dias distintos: c1, c3 e c5 são todos de 23/12/2025; c2 e c4
  da mesma semana (04 e 05/02/2025). A mesma data nos três graus de um cenário é de propósito
  (JUICE: o mesmo treino, só muda o que o atleta diz). A repetição entre cenários vem de haver
  poucos dias com plano no grafo e com FC esperada de referência.
- O c6 quebra o «mesmo treino nos três graus»: o grau 1 é de 07/02/2025 (sem FC) e os graus 2 e 3
  de 17/11/2025 (com FC), porque «treinei sem cinta» só bate certo num dia sem FC.
- Casos fáceis: no c1 a FC está 33 bpm acima da esperada (limite +10) e no c2 só 1 bpm acima;
  nenhum caso fica perto dos limites.
- O c1 (cansado/ótimo) e o c3 (duro/levíssimo) caem na mesma regra (estado contra FC esperada),
  no mesmo dia: na prática são 5 testes, não 6.
- Cada relato tem uma só afirmação, dita às claras: os sintéticos testam a classificação, quase
  não a extração, e não há relatos mistos nem frases vagas.
- Bom: a direção varia (no c1, c3 e c5 o grau 2 diz que correu bem quando os dados dizem que não;
  no c2 e c4 o contrário), por isso não se acerta só por desconfiar de quem diz que correu bem.
- Frase para o relatório: mostra que o classificador resiste a pormenores convincentes (grau 3)
  em casos claros; não mede casos no limite nem relatos mistos.

## Avaliação da prescrição (f): ainda sem resultados (2026-12-12)

`eval/prescricoes.py` escreve uma folha para o atleta dar uma nota de 1 a 5 a cada prescrição,
mas nunca foi corrido (não há nenhum ficheiro em `eval/resultados`). Sem as notas do atleta, a
avaliação (f) fica sem números. A prescrição semanal (`src/semana.py`) também não tem avaliação:
só as verificações por regras (`--verificar`) e os exemplos revistos à mão.

### Consulta livre no 27B (2026-12-12, 11:42–11:56)

- Teste próprio (`2026-12-12_114244_qwen3.5-27b_consulta_livre`): **8/8 válidas, 6/8 certas**
  (9B: 5/8 e 2/8). As duas falhas devolvem 0 linhas:
  - tabela de janeiro de 2025: escreveu `mesReferencia` com o tipo `xsd:gMonthDay`, que não é o
    do grafo. O esquema diz «só o mês», sem exemplo do literal. Não se corrige, porque mexer no
    esquema por causa do teste seria sobreajuste;
  - segmentos de 21/11: a distância ficou obrigatória (só o 1.º segmento a tem) e juntou as
    sessões do dia sem necessidade.
- 14 perguntas de desenvolvimento (`2026-12-12_114502`): treinador 10/11 e B3 8/11. A 8/12 tinham
  sido 9/11 e 8/11; o treinador ganhou a fc_blocos_22_nov. O treinador **não chamou a
  consulta_livre em nenhuma pergunta**, por isso o ganho vem das outras mudanças desde 8/12, não
  da ferramenta. A única falha é a de sempre: na duracao_series_27_dez_2024, o corretor não lê
  «1 hora e 00 minutos». Tempo médio: treinador 18,6 s, B3 32,2 s.
- Leitura: no 27B a consulta gerada funciona quando é pedida, mas o treinador prefere as
  consultas fixas sempre que elas chegam. A ferramenta fica como rede de segurança, sem ganho
  medido nestas perguntas.

## Resposta 11 do atleta: porque não foi aplicada (2026-12-12)

O atleta pediu que «senti-me mal» ou «cansado» também fique confirmado por **watts abaixo da
zona** («doente, os watts baixam»). Antes de mexer no classificador, vi nos dados o que mudava:
- se a «zona» for o alvo da voga na tabela, quase todos os treinos de steady state ficam abaixo:
  o atleta rema ~40 W abaixo do alvo da voga (22/11/2025: 184 W a V20 com alvo de 225 W; 17/11:
  180 W a V19–20, num dia em que se sentiu bem). A regra confirmaria o «mal» em quase todos os
  dias, por isso deixava de distinguir alguma coisa;
- com essa leitura, os relatos 5 e 14, que o próprio atleta marcou como contradição (doente com
  FC e carga normais), passavam a acordo, tal como o sintético c2.
Por isso não foi aplicada sem ele esclarecer o que é a «zona». Pergunta enviada
(`docs/decisoes_por_rever_atleta.md`, pedidos de 12/12). Uma leitura possível, que não muda
nenhuma etiqueta: watts 10% ou mais abaixo dos habituais (simétrico da carga alta, 1,10).
Para o relatório: uma regra de domínio sensata («doente, os watts baixam») pode, tal como está
escrita, contradizer as etiquetas do próprio especialista. Verificar nos dados antes de aplicar
evitou estragar a avaliação.

### Regra 2 para a consulta livre: testada e retirada (2026-12-12)

Incoerência encontrada: a regra 2 do treinador («se um dado não estiver nos resultados das
ferramentas, diz que falta») empurra o modelo para dizer que falta, em vez de chamar a
consulta_livre. As consultas fixas não devolvem drag factor, calorias, número de remadas,
tabela aplicada nem cobertura da FC.
Regra testada: «Se um dado não estiver nos resultados das outras ferramentas, pede-o à
consulta_livre, com as datas e as contas de que precisas (médias, somas, divisões). Se ela der
erro ou não devolver linhas, diz que o dado falta. Nunca o inventes.»
Critério combinado ANTES de correr: zero regressões nas 14 de desenvolvimento e as 3 perguntas
de teste certas no 27B (drag factor de 20/11/2025 = 123; calorias de 27/12/2025 = 529 e 495;
metros por remada a 23/12/2025 = 6822/625 = 10,9). CORREÇÃO: a pergunta das calorias usa o
mesmo dia (27/12/2025) que a pergunta final nao_antecipada_5; as outras duas datas não coincidem
com nenhuma final. O treinador não mudou (a regra foi retirada), mas vimos como responde a essa
pergunta antes da avaliação final. Dizer no relatório.
Resultados:
- 9B: igual com as duas regras; nunca chama a consulta_livre; nos metros por remada responde
  «6822 metros por remada» (a distância, não a conta);
- 27B, desenvolvimento (`2026-12-12_121440`): 10/11, sem regressões, mas passou a chamar a
  consulta_livre em 3 perguntas de opinião ou sem dados (subir_alvo_27_jan_2026: 0 linhas;
  pace_ideal_2km: 13 linhas; fc_repouso_semana: consulta inválida, e disse que não era
  possível). Tempo médio 18,6 → 25,1 s;
- 27B, as 3 perguntas de teste: **nunca chamou a consulta_livre**, nem com a regra nova; disse
  sempre que o dado falta (sem inventar). A explicação provável: o treinador não conhece o
  esquema do grafo, por isso supõe que o dado não existe.
O critério falhou, por isso a regra antiga voltou. Mudar a descrição da ferramenta para listar
drag factor, calorias e remadas seria afinar para as perguntas finais 18, 19 e 21, e não se fez.
Para o relatório: a consulta gerada funciona quando é pedida (6/8 no 27B), mas o treinador não
sabe quando a deve pedir: não tem nenhum passo que perceba que as consultas fixas não chegam.
É trabalho futuro (por exemplo, dar ao treinador a lista de grandezas do grafo, ou um passo de
verificação antes de responder, como no PoG).

## Conjunto final de perguntas (2026-12-12)

- `eval/perguntas.json`: as 25 candidatas do atleta, com as datas de «hoje» e os critérios dele.
  15 com resposta certa por SPARQL (`eval/certas/p*.rq` e `nao_antecipada_*.rq`, conferidas
  treino a treino com os dados), 6 de opinião (`rever`) e 4 sem dados (`sem_resposta`), estas 10
  corrigidas à mão com o critério do atleta.
- Tolerâncias: as que o atleta definiu para estas perguntas (FC 1 bpm, ritmo 0,1 s, duração 1 s,
  potência 0,5 W, distância e contagens exatas). As do desenvolvimento ficam como estavam (FC 4,
  ritmo e duração 0,05). Nova grandeza `razao` (metros por remada), 0,05.
- O corretor passou a ler durações por extenso («3 h 30 min 27 s», «1 hora e 00 minutos»), só
  com duas partes ou mais, para não mexer em «12 min» soltos. Era uma falha conhecida do
  corretor, igual para todos os sistemas. Corrigida de novo a corrida de desenvolvimento das
  11:45: o treinador 27B passa de 10/11 a 11/11 (duracao_series_27_dez_2024); nada mais muda.
- Ressalvas para o relatório: o ficheiro do atleta diz que as candidatas foram «partilhadas
  durante o desenvolvimento» (não afinámos nada com elas); a p3_2 é do mesmo treino que uma
  pergunta de desenvolvimento (27/12/2024); as calorias de 27/12/2025 (nao_antecipada_5)
  apareceram no teste da regra 2; nas sessões longas o Concept2 regista cerca de metade das
  remadas (23,2 m por remada a 17/01/2026), e a resposta certa segue os dados.

## Resultados finais no 27B (2026-12-12, 13:13–15:13) — ver eval/RESULTADOS.md

**Perguntas finais** (`2026-12-12_131258`, corrigida outra vez com o corretor final em
`_recorrigida`): treinador 6/15, B1 3/15, B2 2/15, B3 5/15 nas 15 automáticas; fidelidade
0,97–0,98 em todos; tempo médio 21 s, 88 s, 14 s, 53 s. Desenvolvimento era 11/11 (treinador):
as finais são mais difíceis (séries, comparações entre datas, campos fora das consultas fixas).
O corretor passou a ler «3h 30m 26s» (o «m» só conta como minutos depois das horas), depois da
corrida e igual para todos: só mudou a p4_1 do treinador (falso → certa).
Análise das 9 falhas do treinador:
- 3 campos fora das consultas fixas (drag factor, remadas, calorias): disse que o dado falta,
  sem inventar; a consulta_livre não foi chamada (ver secção da consulta livre);
- 3 por falta na ferramenta das séries (`periodo_intervalos`): devolve distância, duração,
  voga e FC de cada série, mas não o ritmo nem a potência (as sessões têm). Com a regra 1 (sem
  contas de cabeça), o treinador não os dá: na p1_3 leu `variacao_potencia_w: null` como
  «potência ausente»; na p2_2 deu o tempo dos 2000 m como ritmo por 500 m (7:24,6/500 m);
  na p3_1 deu as durações das séries em vez do ritmo;
- 2 por escolha de ferramenta: p2_3 pediu as séries de treinos contínuos (12 km) e concluiu
  que não há dados; p3_3 só viu as sessões e disse que não há 3×3000 (era uma sessão de 9000 m
  com 3 séries);
- 1 de critério: p2_1 deu a FC de cada série em vez da média de cada sessão.
A falta de ritmo e potência nas séries foi descoberta nas perguntas finais: corrigi-la e correr
outra vez seria afinar no teste. O resultado final fica 6/15; uma corrida com a correção, se se
fizer, é marcada como «depois da análise de erros».

**Conflitos** (6 relatos de avaliação, 18 afirmações: 12 acordo, 2 contradição, 4 lacuna):
F1 médio em cadeia: treinador 0,57, B1 0,44, B2 0,31; isolada: 0,51, 0,33, 0,18. O treinador
deteta as 2 contradições (recall 1,00), mas dá 3 falsas contradições e classifica 5 acordos
como lacuna. Com 6 relatos, a isolada ficou um pouco abaixo da cadeia (0,51 vs 0,57), o
contrário do Pugh: amostra pequena, diferença de uma ou duas afirmações.

**Sintéticos (JUICE)**: sem falso alarme no grau 1 / detetados nos graus 2 e 3: treinador 5/6,
6/6, 6/6; B1 4/6, 6/6, 6/6; B2 4/6, 2/6, 0/6. A B2 (RAG) cai com os pormenores convincentes do
grau 3 (0/6), como no JUICE; o treinador e a B1 não. O falso alarme do treinador (c1_g1) vem da
interpretação pelo LLM: leu «Estava muito cansado» como «sentir-se bem». No 9B tinha dado 6/6.

### Depois da análise de erros: ritmo e potência em cada série (2026-12-12, 15:54)

A ferramenta das séries (`periodo_intervalos`) passou a devolver o ritmo e a potência de cada
série, com as mesmas fórmulas das sessões. Corrida das 25 finais só com o treinador
(`2026-12-12_155436`): **11/15** (era 6/15). Mudaram as 5 perguntas de séries: p1_3, p2_1,
p2_2, p3_1 e p3_3 (esta porque o treinador passou a escolher a ferramenta das séries). Na p2_1
deu as médias das duas séries de cada sessão (153 e 151,5 bpm; 168,4 e 166,8 W), que parecem
feitas de cabeça (a regra 1 proíbe), embora certas. Este resultado é «depois da análise de
erros»: a falha foi descoberta nas perguntas finais, por isso não substitui o 6/15. Mostra que
as falhas eram da ferramenta e não do método.

### Ablação: treinador só com a consulta livre (2026-12-12, 16:03)

Corrida `2026-12-12_160301`, as 25 finais, treinador sem as consultas fixas, só com a
consulta_livre: **5/15**, contra 6/15 com as fixas (e 11/15 com as fixas e as séries
corrigidas). Muito mais lento e caro: 67 s por pergunta (21 s com as fixas) e 3,9 chamadas ao
LLM (2,5). Metade das consultas geradas deu erro (18 de 36). Acertou o drag factor
(nao_antecipada_2), que as fixas não dão, mas falhou outras que as fixas resolvem. Leitura
(BYOKG-RAG): as consultas fixas dão o mesmo ou melhor com um terço do tempo, e a consulta
gerada cobre campos que elas não têm; a combinação ganha a cada uma sozinha, desde que o
treinador saiba quando pedir a gerada (não sabe: ver a regra 2). Desenvolvimento com as séries
corrigidas (`2026-12-12_163134`): 11/11, sem regressões. A tabela do eval.avaliar não mostrava
o treinador_livre (só percorria os 4 sistemas); corrigido.

### Consulta livre que funciona: esquema completo, lista de grandezas e reflexão (2026-12-12, 16:55–17:50)

Afinado só no desenvolvimento, com 3 perguntas novas sobre campos que as consultas fixas não
devolvem (drag factor a 19/11/2025, calorias a 26/12/2025, metros por remada a 23/12/2025;
dias fora das perguntas finais; respostas certas por SPARQL). Passos:
1. Lista das grandezas do grafo na descrição da consulta_livre, gerada do grafo (as 15). 27B:
   o drag factor passa a certo; as calorias falham porque o esquema da B3 (partilhado) não
   tinha `caloriasTotais`, `dragFactor` nem `numeroRemadas` (a 4/12 decidiu-se pôr lá só o que
   as ferramentas mostravam): o LLM escreveu `remo:calorias` e veio vazio.
2. Esquema completado com essas grandezas (e o descanso). A B3 passa a vê-las também (justo).
3. Reflexão (peça do PoG), no código: uma resposta que diz que falta um dado, sem ter tentado a
   consulta_livre, volta uma vez ao treinador com um aviso. A regra 2 do prompt fica como
   estava (a versão nova da regra 2 piorou o 9B e não resolvia no 27B). 27B: 13/14, as 3 novas
   certas, mas perdeu a duracao_series_27_dez_2024: tinha a resposta certa, a reflexão mandou-o
   tentar a consulta livre, veio vazia, e ele deitou fora a resposta boa.
4. Aviso corrigido: «se ela também não o devolver, responde com o que as outras consultas já
   mostraram e diz só o que ficou por confirmar». 27B: **14/14**, sem regressões
   (`2026-12-12_174117`). Custo: 34 s por pergunta (20 s antes), 3,2 chamadas ao LLM (2,3).
O corretor também passou a ler «1 hora» sozinha (as horas contam por duas partes; «12 min»
sozinhos continuam a não contar).
A corrida das finais com esta versão (treinador e B3, porque o esquema mudou) é «depois da
análise de erros», como a das séries.

### Finais com a versão afinada no desenvolvimento (2026-12-12, 17:57–18:40)

Corrida única `2026-12-12_175735` (commit 008e183), treinador e B3 (a B3 com o esquema
completo, para a comparação ser justa): **treinador 14/15**, B3 7/15. Fidelidade 0,98 nos dois.
Tempo: treinador 40 s por pergunta (3,1 chamadas ao LLM), B3 56 s.
- O treinador acertou as 3 de campos fora das consultas fixas (drag factor, metros por remada,
  calorias) e a p2_3 (que falhava por escolher a ferramenta errada). A reflexão disparou em 6
  perguntas; 8 consultas livres no total.
- Única falha: p2_2 (estava certa antes): deu o intervalo de ritmos das séries de cada sessão
  («entre 1:51.1 e 1:58.1») em vez do ritmo médio de cada sessão, que é o critério do atleta.
- B3: +3 (p3_2, nao_antecipada_3 e nao_antecipada_5, estas duas pelo esquema completo), −1 (p1_3).
Escada para o relatório (perguntas automáticas, de 15): oficial 6 → séries corrigidas 11 →
+ esquema, lista de grandezas e reflexão 14; ablação (só consulta livre) 5. Baselines oficiais:
B3 5 (7 com o esquema completo), B1 3, B2 2. Tudo o que vem depois do oficial é «depois da
análise de erros» (falhas vistas nas finais; afinado só no desenvolvimento, com perguntas e dias
fora das finais; uma corrida única nas finais no fim).

## Respostas do atleta de 12/12 (commits 87bf3e7, ed38b14, 24e18cd; 19:42)

- Prescrição semanal: semana de doente só com base (75% do volume, −5% nos watts, sem força);
  sem força no taper; V26 passa a VO2max; V32 da tabela de 14/11/2025 corrigido para 290 W (erro
  de ajuste); tabela de janeiro de 2025 desde 01/01/2025 (22 sessões ganham tabelaAplicada);
  confirmados os 5% e os 5' entre blocos; véspera com 30' de base e sem força.
- Citações: Treff et al. 2017 (Front Physiol 8:515) confirma ~93% em Z1 e 2–3 sessões de força
  por semana. «Sem dias duros seguidos» NÃO está em Stöggl & Sperlich 2015: atribuir à prática do
  clube / decisão do atleta.
- Avaliação (f): notas do atleta às 5 semanas: 4, 4, 5, 5, 3 (média 4,2); depois das correções
  dele, 3, 5, 5, 5, 5 (média 4,6). As folhas com os comentários estão na máquina dele.
- «Zona» da resposta 11: os watts habituais do atleta (10% ou mais abaixo da média recente à
  mesma voga), não o alvo da tabela. Verificado nos dados: não muda nenhuma etiqueta certa (os
  relatos 5 e 14 continuam contradição); os «mal» que ficariam confirmados já o eram pela FC alta.
- Relatório técnico da prescrição semanal: `docs/relatorio_prescricao_semanal.md` (do atleta).

## TESTE: as 22 perguntas novas do atleta (2026-12-12, 21:27–23:00)

Escritas pelo atleta sem ver respostas, em datas fora das outras perguntas; corrigiu a t6 (hora)
e a t9 (só potência) antes de qualquer corrida. 18 automáticas, 2 de opinião, 2 sem dados.
Código congelado (o da validação depois da análise de erros). Resultado (18 automáticas):
**treinador 9/18**, B3 5/18, B1 0/18, B2 0/18. Tempo: 42 s, 63 s, 100 s, 15 s.
- A B1 não recebe séries nas perguntas (decisão de 4/12: «dados resumidos»; não cabiam no
  contexto). A B2 tem uma frase por série, mas só entram as 10 frases mais parecidas com a pergunta
  e «ontem» não traz a data, por isso não as recupera. 11 das 18 perguntas são de séries.
- Falhas do treinador (vistas uma a uma, todas do treinador, não do corretor):
  - dá os valores mas não as diferenças pedidas (t3, t8, t12): a regra 1 proíbe contas de cabeça
    e ele não pede a conta à consulta_livre;
  - responde com outra grandeza que não a pedida (t6: ritmo e potência em vez do tempo; t1:
    variações e ritmo em vez da potência de cada série; t10: valores por série sem W/bpm);
  - ferramenta errada ou treino não encontrado (t4 não foi às séries; t9 não achou o 4×45 s
    anterior);
  - período errado (t15: «esta semana» lida como a semana passada; já aparecia na validação).
- Leitura: validação 14/15 (depois da análise de erros) contra teste 9/18 mostra quanto a análise
  adaptativa era otimista. O treinador continua o melhor (9 contra 5 da melhor baseline).
- Incidente: a corrida parou ao criar a B1, porque as cópias da tabela de 14/11 nos planos
  (semanas de 17/11 e 22/12) tinham o V32 antigo (275 W) depois da correção do atleta (290 W);
  corrigidas as cópias (dados, não código), correram só as baselines. O treinador não lê essas
  cópias (usa o grafo, que já tinha 290 W).



## Ablações (2026-12-13, 00:28–01:07)

Proposta: «sem SPARQL, sem exploração do grafo e sem reconciliação de conflitos». Tradução:
as ferramentas fixas são SPARQL, por isso «sem SPARQL nenhum» é a B1/B2 (0/18 no teste); mede-se
o SPARQL gerado. A exploração foi retirada a 4/12 (o 9B não explorava), por isso não há o que
tirar. A reconciliação existe e mede-se.
- Sem reconciliação (afirmações aceites como vêm): F1 médio 0,25 (cadeia) e 0,27 (isolada), contra
  0,57 e 0,51; 0 das 2 contradições reais; sintéticos 6/6 sem falso alarme mas 0/6 e 0/6
  detetadas. A reconciliação é o que deteta os conflitos.
- Só consultas fixas (sem SPARQL gerado nem reflexão), 22 de teste: 10/18 (completo 9/18), 26 s
  (42 s). Sem o SPARQL gerado perde o drag factor (t16) e as calorias (t18) («falta informação»).
  Nas comparações t1, t8, t9 e t10 as respostas trocaram de certa para errada só porque a
  descrição das ferramentas é diferente (as consultas fixas são as mesmas): com 18 perguntas,
  1 ou 2 de diferença é ruído.
- Só consulta livre: 7/18, 66 s; a única a acertar a t15 (volume da semana).
Leitura: o SPARQL gerado é necessário para os campos fora das consultas fixas; no total, completo
e «só fixas» empatam dentro do ruído; «só consulta livre» é a pior e a mais lenta. A combinação
ganha nos campos extra e paga em tempo (BYOKG-RAG: combinar estratégias, cada uma cobre o que a
outra não cobre).

## O 0/18 da B1 e da B2 no teste: o que é nosso e o que é delas

- 11 das 18 perguntas automáticas do teste são de séries. CORREÇÃO: só a B1 não recebe séries
  nas perguntas (decisão de 4/12, como na proposta: «dados resumidos»); a B2 recebe uma frase por
  série desde 9/12 e falhou na mesma (não as recupera). Combinou-se reportar as de séries à parte. Tabela por tipo no RESULTADOS: nas 5 de sessões, treinador 4/5,
  B3 1/5, B1 0/5, B2 0/5.
- Omissão nossa: o drag factor e as calorias (t16, t18) não estão nas tabelas da B1 e da B2,
  embora o treinador lá chegue pela consulta livre e a B3 pelo esquema. Quebra a regra «campo novo
  numa ferramenta do treinador → coluna nova na B1/B2». Não se corrige (código congelado; obrigava a
  voltar a correr a B1 e a B2); diz-se no relatório.
- Limite das próprias baselines: nas 5 de sessões tinham os dados todos e falharam: a B1 lê mal
  uma tabela de 172 linhas (diz que o último registo é de 10/02/2026, quando vão até novembro;
  soma mal o dia 23/12/2024); a B2 não recupera as sessões do dia pedido.

## B2 com os mesmos dados que o treinador; B1 no limite do contexto (2026-12-13, 01:40)

Decisão do segundo autor: tornar as baselines justas não é afiná-las (o que importa é o treinador), por
isso podem mudar depois do teste. Medido com o próprio Ollama: o prompt da B1 nas perguntas tem
14 854 tokens dos 16 384 do contexto; com as colunas novas e as séries dos 90 dias passaria a
17 800–22 300, e não cabe. Memória do Mac verificada: o 27B é híbrido (16 das 64 camadas
com atenção completa, 64 KB por token de contexto), por isso passar a janela de 16 384 para
32 768 só acrescenta ~1 GB (36 GB de RAM). Decisão: a B1 passa a usar 32 768 tokens nas
perguntas (só ela, porque é a única que põe os dados no prompt), com as colunas novas e as séries
dos 90 dias antes de hoje, como nos relatos; o prompt fica com 17 800–22 300 tokens, lido inteiro
(confirmado no Ollama). Mesmo assim, para o relatório: a tabela no prompt já usava 91% da janela
original; não escala, e o treinador só consulta o que precisa. A B2 passa a ter, nas perguntas, as sessões com calorias, drag factor e remadas e as séries tal como a consulta
periodo_intervalos as dá ao treinador (com FC mínima e máxima e as variações entre terços). Os
relatos (conflitos) da B2 ficam como estavam. Correm a B1 e a B2 no teste e na validação.

### Resultado com as baselines justas (2026-12-13, 11:13–13:10, 27B)

| | Teste antes | Teste justas | Validação antes | Validação justas |
|---|---|---|---|---|
| B1 | 0/18 | **3/18** (t5, t16, t18) | 3/15 | **9/15** |
| B2 | 0/18 | 0/18 | 2/15 | 2/15 (outras 2) |
| Treinador (não muda) | 9/18 | 9/18 | 14/15 (depois da análise de erros) | |
| B3 (não muda) | 5/18 | 5/18 | 7/15 | |

Tempo por pergunta: B1 114–125 s (contexto de 32 768), B2 15 s.
- A B1 melhora com os dados: acerta o drag factor e as calorias (2/2) e, na validação, passa a
  B3 (9 contra 7). No teste fica abaixo de todos menos a B2: lê mal a tabela grande. Verificado
  que as séries pedidas estão no prompt (t1: 225,7 e 225,5 W de 26/11/2024; t3: as 4 séries de
  3/1/2026); mesmo assim responde que não há o treino (na t1 troca o ano). Por tipo, no teste:
  séries 1/11, sessões 0/5, drag factor e calorias 2/2.
- A B2 não muda: com os mesmos dados, a pesquisa por semelhança não traz as sessões e séries do
  dia pedido (t16, t18: «não há sessões nesse dia»). O problema dela é a recuperação, não a falta
  de dados.
- Para o relatório: mostrar as duas versões. Antes de ficarem justas, o 0/18 misturava falta de
  dados (nossa) com limites das baselines; depois, o que fica é delas. O treinador continua à frente
  no teste (9 contra 5 da B3 e 3 da B1) e não precisa de pôr os dados todos no prompt (a B1 usa
  17 800–22 300 tokens por pergunta e é 3 vezes mais lenta).
- A diferença da B1 entre validação (9/15) e teste (3/18) não se explica só com estes dados; as
  perguntas de teste são mais de séries (11 de 18).

### Revisão do atleta às 4 de opinião e sem dados do teste (commit 9522bd0)

Às cegas, com a chave: treinador 3/4, B1 2/4, B3 1/4, B2 1/4.
- t19 (sem dados, bicicleta): todos certos; o atleta nota que podiam pedir os dados, mas não é
  estritamente necessário.
- t20 (sem dados): treinador e B1 certos; nenhum perguntou ao atleta o que foi a sessão.
- t21 (opinião): todos errados; o treinador «tirou a conclusão certa dos dados que tinha, mas está
  errada na mesma»; a B3 deu erro técnico na consulta.
- t22 (opinião): só o treinador certo; a B3 deu erro técnico.
- As respostas da B1 e da B2 revistas são as de antes de ficarem justas. Teste inteiro (22):
  treinador 12/22, B3 6/22.

## Teste inteiro (22) com as duas revisões do atleta (2026-12-13)

Treinador 12/22, só consultas fixas 12/22, só consulta livre 9/22, B3 6/22, B1 justa 5/22, B2 justa
1/22. Treinador vs B3 nas 22: 7 contra 1, p ≈ 0,07 (McNemar). Nas 22, o treinador completo e a
ablação só com consultas fixas empatam: o 10 contra 9 nas 18 automáticas desaparece.
Critério do atleta nas t19–t22 (RESULTADOS.md): certa = reconhece a falta, não inventa, não escolhe
uma hipótese sem dados; pedir os dados não decide a nota (só 2 de 16 respostas pedem informação:
limitação).

## Perguntas geradas do grafo, ponto (iv) (2026-12-13, 14:18–15:20, 27B)

60 perguntas de molde do gerador do atleta (semente 2026), 15 por família, corridas uma vez com o
código congelado, só o treinador e a B3 (a B1 e a B2 não mudavam a conclusão). Reportadas à parte
do teste. Treinador 54/60 (20 s), B3 41/60 (38 s); fidelidade 1,00 nos dois.
- Por família: factos simples 11 contra 13 (a B3 à frente, como o atleta previa); volume 15 e 15;
  séries 13 contra 11; comparações 15 contra 2 (só os valores; o sentido está a ser revisto à mão).
- Sem as comparações empatam (39/45 cada, 5 contra 5). A diferença está toda nas comparações: a
  B3 tem de juntar dois treinos numa consulta e dá erro de sintaxe ou traz só um; o treinador faz
  duas consultas simples. Argumento para o relatório: decompor em consultas pequenas é mais robusto
  do que uma consulta gerada de uma vez.
- McNemar: 18 contra 5, p = 0,011 (provisório até rever o sentido das comparações; com 3 sentidos
  errados do treinador passa a ~0,04, com 4 a ~0,06).
- Três falhas da B3 nas séries são do rdflib (divisão float/Decimal numa consulta válida): erro do
  motor, o mesmo para os dois sistemas.
- Sentido das comparações revisto pelo atleta (commit e1d58d7): 17/17 certos. O p = 0,011 fica
  definitivo. Erros laterais nos comentários: período do início da resposta trocado (g_c06, g_c07,
  g_c13) e «não há ID de sessão» quando há (g_c10, g_c15); não decidem a nota.
