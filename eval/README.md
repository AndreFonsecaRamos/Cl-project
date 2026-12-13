# Avaliação: como testar e rever

## O que há nesta pasta

| Ficheiro | Para quê |
|---|---|
| `perguntas_desenvolvimento.json` | Perguntas que podemos ver e usar para testar enquanto mexemos no sistema |
| `perguntas.json` | Perguntas da avaliação (do atleta). Não se usam para afinar o sistema |
| `certas/<nome>.rq` | Consulta SPARQL que calcula a resposta certa de uma pergunta |
| `avaliar.py` | Corre os sistemas sobre um ficheiro de perguntas e corrige as respostas |
| `rever.py` | Cria a folha de revisão à mão e mostra a tabela com a revisão |
| `relatos.json` | Os 20 relatos do atleta, com as afirmações certas (trecho, tipo e classe) e o que o relato não diz (`verificacoes`). `conjunto` separa desenvolvimento e avaliação |
| `avaliar_extracao.py` | Extrai as afirmações dos relatos de um conjunto e compara-as com as certas (`python -m eval.avaliar_extracao --conjunto desenvolvimento`) |
| `avaliar_conflitos.py` | Corre os sistemas sobre os relatos, em cadeia (separam as afirmações sozinhos) ou isolada (recebem as afirmações certas), e mostra as métricas (`python -m eval.avaliar_conflitos --sistemas treinador b1 b2 --modo isolada`). O treinador é o classificador de `src/conflitos.py`; as regras estão em `docs/decisoes_conflitos.md` |
| `sinteticos.json`, `avaliar_sinteticos.py` | Relatos sintéticos em 3 graus de conflito, como no JUICE: sem conflito, uma frase que contradiz os dados, e a mesma frase reforçada com pormenores convincentes (6 cenários, 18 relatos). Mede os falsos alarmes no grau 1 e as contradições detetadas nos graus 2 e 3 (`python -m eval.avaliar_sinteticos`) |
| `avaliar_consulta_livre.py` | Testa a ferramenta `consulta_livre` do treinador: 8 pedidos sobre o que as consultas fixas não dão (tabelas de alvos, segmentos do plano, papel das sessões, cobertura e resumo da FC). A consulta gerada é válida se corre sem erro e certa se o resultado tem todos os valores de uma consulta escrita à mão (`python -m eval.avaliar_consulta_livre`) |
| `prescricoes.py` | Avaliação (f): o treinador prescreve o dia seguinte a cada relato e escreve uma folha para o atleta dar uma nota de 1 a 5 (`python -m eval.prescricoes --conjunto todos`). As regras estão em `docs/decisoes_prescricao.md` |
| `metricas_conflitos.py` | Precisão, recall e F1 por classe de uma corrida de conflitos (isolada ou em cadeia), com a matriz de confusão. O formato da corrida está no início do ficheiro |
| `resultados/` | Uma corrida por ficheiro (`<data>_<modelo>.jsonl`) e a sua folha de revisão (`…_rever.csv`) |

## 1. Antes de correr

1. O Ollama está ligado e tem o modelo. Por defeito é o `qwen3.5:9b`; para outro modelo ou
   outro servidor (por exemplo, no Colab):
   ```
   export RKG_MODELO=qwen3.5:27b
   export OLLAMA_URL=http://localhost:11434
   ```
2. O grafo está atualizado: `python -m src.convert` depois de mudar o conversor.
3. Para a avaliação final:
   - o código está congelado: fazer commit e não mexer mais no sistema até ao fim;
   - os prompts do treinador, da B1, da B2 e da B3 têm as mesmas regras comuns;
   - a B1 e a B2 têm os mesmos campos que as ferramentas do treinador, e o esquema da B3
     tem as grandezas do grafo.

## 2. Correr

```
python -m eval.avaliar eval/perguntas_desenvolvimento.json                         # desenvolvimento, 1 repetição
python -m eval.avaliar eval/perguntas.json --repeticoes 3                          # avaliação final
python -m eval.avaliar eval/perguntas_desenvolvimento.json --sistemas treinador b1   # só alguns sistemas
```

Corre sem interação. No fim mostra a tabela e diz onde ficou a corrida.
Os 4 sistemas com 5 perguntas demoram cerca de 1,5 min com o modelo de 9B.

## 3. Acrescentar uma pergunta

No ficheiro de perguntas:

```json
{
  "id": "metros_17_23_nov",
  "pergunta": "Quantos metros remei de 17 a 23 de novembro de 2025?",
  "hoje": "2025-11-26",
  "grupo": "P4",
  "tipo": "numero",
  "certa": "metros_17_23_nov",
  "grandezas": {"metros": "distancia"},
  "nota": "opcional"
}
```

- `hoje`: a data em que o atleta faria a pergunta (conta para «ontem», «a semana passada»…).
- `grupo`: `P1`…`P5`, `nao_antecipada` ou `sem_resposta`.
- `tipo`: `numero` (um valor), `lista` (vários valores, todos têm de aparecer) ou
  `sem_resposta` (o grafo não tem os dados; não leva `certa` nem `grandezas`).
- `certa`: o nome da consulta em `certas/` (duas perguntas podem usar a mesma).
- `grandezas`: para cada coluna da consulta que conta, a sua grandeza: `distancia`, `fc`,
  `ritmo`, `potencia`, `cadencia`, `duracao` ou `contagem`.

A consulta em `certas/<nome>.rq` devolve colunas com os nomes usados em `grandezas`.
Ao escrevê-la:
- As datas no grafo estão em UTC. De fim de março a fim de outubro, Lisboa está uma hora à
  frente: um dia de Lisboa no verão começa às 23:00 UTC da véspera.
- Usar blocos `{ }` e a grandeza numa variável com `FILTER`, como em `sparql/periodo_sessoes.rq`
  (senão o rdflib fica lento).
- Confirmar o valor à mão uma vez antes de confiar nele.

## 4. Rever à mão

```
python -m eval.rever eval/resultados/<corrida>.jsonl
```

Cria `eval/resultados/<corrida>_rever.csv` (abre no Excel, Numbers ou VS Code; separador `;`).

1. Filtrar pela coluna `rever`. Só as linhas que pedem atenção têm texto:
   - `sem resposta no grafo`: preencher sempre;
   - `certa, mas diz que falta ou pergunta`: resposta com os números certos que se contradiz;
   - `números sem suporte`: a resposta tem números que o sistema não recebeu (ex.: uma média
     feita de cabeça);
   - `erro ao correr`: o LLM ou a consulta falharam.
2. Em `revisao`, escrever `certa` ou `errada` **só quando discordas** de `certa_auto`.
   Em `nota`, porquê.
3. Confirmar `acao` (`respondeu`, `falta` ou `perguntou`). Vem com uma sugestão tirada da
   primeira frase da resposta; corrigir se estiver errada.
4. Guardar o ficheiro e ver a tabela:
   ```
   python -m eval.rever eval/resultados/<corrida>.jsonl --tabela
   ```

O script nunca apaga uma folha já existente. Para recomeçar a revisão, apagar a folha à mão.

## 5. A tabela

| Coluna | O que é |
|---|---|
| `exatidão` | respostas certas / respostas corrigidas (as «sem resposta» só contam depois de revistas) |
| `fidelidade` | média da parte dos números da resposta que aparecem no que o LLM recebeu |
| `suspensão` | parte das respostas em que o sistema disse que faltava ou perguntou (só depois da revisão) |
| `chamadas`, `segundos` | média de chamadas ao LLM e de tempo por resposta |

O erro absoluto de cada resposta fica no `.jsonl` (`erro_absoluto`).

## 6. O que ter em mente

- **Não afinar com as perguntas da avaliação.** Para testar mudanças, usar só as de
  desenvolvimento. As de avaliação correm uma vez, com o código congelado.
- **Qualquer mudança ao prompt ou às ferramentas corre as perguntas de desenvolvimento antes
  de ficar.** O modelo de 9B é sensível: mudar um exemplo no prompt já transformou uma
  resposta certa numa inventada.
- **Repetir com temperatura 0 muda pouco.** O que dá informação é variar as perguntas.
  Na avaliação final, 3 repetições.
- **Tolerâncias** (combinadas com o atleta), em `TOLERANCIAS` no `avaliar.py`: FC ±4 bpm,
  ritmo e duração ao décimo, potência ±0,5 W, cadência e contagens exatas, distância exata em
  metros e arredondada em km (exceto séries curtas, abaixo de `SERIE_CURTA_M` = 2 km, valor
  ainda por confirmar).
- **Limites da correção automática:**
  - procura o número mais próximo, por isso uma resposta com muitos números pode acertar por
    acaso;
  - a fidelidade só olha para números: uma frase falsa sem números («não há sessões») não a
    baixa;
  - dias derivados pelo modelo (ex.: «31 de março» numa pergunta sobre «março») contam como
    sem suporte;
  - formatos novos (números por extenso, outras unidades) podem não ser lidos.

  É para isto que serve a revisão à mão.
- **Resultados no git:** a pasta `resultados/` é ignorada. Só as corridas finais, com a folha
  revista, vão para o git:
  ```
  git add -f eval/resultados/<corrida>.jsonl eval/resultados/<corrida>_rever.csv
  ```
