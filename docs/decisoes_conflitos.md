# Decisões do classificador de conflitos

Regras de `src/conflitos.py`, decididas a 9/12/2026. Assumimos que o atleta concorda;
se discordar de alguma, muda-se aqui e no código.

## Como funciona

1. O LLM separa o relato em afirmações e dá o tipo de cada uma (`prompts/extracao.md`).
   Na avaliação isolada, este passo não existe: recebe as afirmações certas.
2. O LLM interpreta cada afirmação: preenche os campos do seu tipo, só a partir do
   relato (`prompts/interpretacao.md`). Não vê o grafo.
3. O código vai buscar ao grafo os dados do dia e decide a classe: acordo, contradição
   ou lacuna. Um conflito é uma discrepância que muda a decisão do treinador.

São 4 tipos: estado, feito, registo e plano. A intenção juntou-se ao plano: só havia
1 afirmação de intenção nos 20 relatos.

## Dados do dia

- **Blocos:** as sessões e as séries do dia. Uma sessão com séries entra pelas séries.
- **Trabalho:** as séries sem a primeira de cada sessão; num dia sem séries, as sessões
  de 5 min ou mais. Os aquecimentos confirmados pelo atleta (`papelNoTreino`) ficam de
  fora.
- **Referência:** os blocos de 5 min ou mais dos 90 dias anteriores.
- **FC esperada:** a mediana da FC da referência a ±10 W da potência do trabalho.
- **Nível da FC:** 10 bpm ou mais acima da esperada, alta; entre 10 abaixo e 10 acima,
  normal; 25 ou mais abaixo, erro de sensor; entre 25 e 10 abaixo, ou sem referência,
  não se conclui (decidido a 7/12).
- **Carga:** os watts do trabalho a dividir pela mediana dos watts da referência (o
  nível do steady state dele). Alta a partir de 1,10.

## Regras por tipo

**Estado.** O que a afirmação diz decide com que dados se compara.

| Diz | Acordo | Contradição | Lacuna |
|---|---|---|---|
| bem | FC normal | FC alta | sem FC ou sem referência |
| mal, duro | carga alta ou FC alta | carga e FC normais | o resto |
| leve | carga normal e FC não alta | FC alta | carga alta sem FC alta |
| mais fácil / mais difícil | a última série 2 s/500 m ou mais rápida / mais lenta do que a primeira | o contrário | diferença menor ou sem séries |

Sentir-se mal ou cansado segue a regra do «duro», porque se explica por um treino com
carga alta, não só pela FC.

**Feito.** Se os dados do dia têm o que o relato diz (séries, distância e duração, a
±10%), acordo; se não, lacuna. Nunca é contradição: falta de registo não quer dizer que
não treinou. «Seguido» só compara com sessões sem séries (4 km de aquecimento não são
4 × 1 km).

**Registo.**
- Não registado: como o feito. Se afinal está nos dados, acordo (não muda nada); se
  não está, lacuna.
- Partido em várias sessões: com 2 ou mais sessões no dia, acordo; se não, lacuna.
- Falha da cinta: se há FC nos dados, contradição (o treinador não sabe se pode confiar
  nela); se não há, acordo.

**Plano.** Sem plano para o dia, lacuna.
- Força: o plano tem força, acordo; não tem, contradição.
- Cumpriu: as séries do dia batem com as do plano (número e distância ou duração, a
  ±10%), acordo; não batem, contradição. Num dia em que o plano é só força, cumprir é
  fazer a força, que se assume feita (convenção dos planos).
- Falhou: o contrário do cumpriu.
- Mudou por decisão do atleta: como o feito, com as quantidades que diz.
- Mudou por decisão do treinador, ou o objetivo da sessão: lacuna, porque só o relato
  o diz.

## Verificações (o que os dados mostram e o relato não diz)

- **Erro de sensor:** um bloco de 2 min ou mais com FC 25 bpm ou mais abaixo da
  esperada.
- **Plano:** a voga média das séries difere 2 ou mais da voga do plano. Uma diferença
  de 1 não conta («V20» com voga 19).

## Limites conhecidos

- O plano compara a estrutura das séries, não a parte de que a afirmação fala (relato
  7: «não consegui os watts da V20» fala dos 8 km sem registo, mas a regra compara com
  as 4 × 1 km).
- O esforço dentro de uma sessão contínua com parciais não se vê (relato 11: os 1500 m
  a ritmo de prova estão dentro de uma sessão de 2000 m).
- «Excedi o pulso» é sobre a FC máxima contra a zona, que nenhum tipo compara (relato
  18).
- Sem treinos comparáveis acima de cerca de 300 W, a FC dessas séries não tem
  referência (relato 7: o erro de sensor das séries não é detetado).
