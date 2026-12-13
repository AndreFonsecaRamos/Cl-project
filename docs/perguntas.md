# Perguntas do atleta ao treinador

Estas cinco perguntas definem o que o treinador deve conseguir responder.
Para responder, é necessário cruzar os dados realizados com o plano de treino
e com as zonas do atleta.

## 1. Estou na zona correta?

- **O que consultar:** a zona prescrita para o treino ou série, os limites de FC
  e potência dessa zona e a FC e potência realizadas.
- **Como avaliar:** comparar a FC e os watts do treino ou série com os limites
  prescritos e identificar se o atleta esteve dentro, acima ou abaixo deles.
- **O que falta:** formalizar o plano e confirmar os limites das zonas. Quando
  não houver FC, essa parte da comparação fica sem resposta.

## 2. Qual foi a minha evolução?

- **O que consultar:** FC e potência de treinos comparáveis ao longo do tempo,
  tendo em conta o tipo de treino, a duração e as condições disponíveis.
- **Como avaliar:** verificar se o pulso desceu para os mesmos watts ou se os
  watts aumentaram para o mesmo pulso. Calcular a percentagem de melhoria,
  indicando a medida e o período comparados:
  - Redução da FC para a mesma potência: `(FC anterior - FC atual) / FC anterior × 100`.
  - Aumento da potência para a mesma FC: `(W atuais - W anteriores) / W anteriores × 100`.
- **O que falta:** definir os critérios para considerar dois treinos comparáveis
  e a tolerância para «mesmos watts» ou «mesmo pulso». A comparação exige FC válida.

## 3. Estou a fazer uma boa gestão no treino?

- **O que consultar:** o objetivo da série — manter, subir ou descer a intensidade —
  e os dados de ritmo, potência e FC ao longo da sua execução.
- **Como avaliar:** dividir o treino ou série, por exemplo, em dez blocos e observar
  como os valores variam, comparando essa evolução com o objetivo prescrito.
  Nos treinos de intervalos, respeitar a estrutura das séries e os descansos.
- **O que falta:** registar o objetivo de cada série e definir se os blocos são
  por tempo ou distância. A análise dentro de uma série precisa das remadas;
  o grafo atual guarda apenas resumos por sessão e intervalo. É necessário
  verificar se as remadas disponíveis cobrem o trecho analisado.

## 4. Tenho feito um bom volume?

- **O que consultar:** o volume previsto no plano e o total de metros realizados
  nos últimos treinos, por exemplo, na última semana.
- **Como avaliar:** comparar o volume realizado com o planeado e quantificar a
  diferença. Avaliar com o treinador se é necessário reduzir o volume quando
  estiver muito acima do previsto, ou aumentá-lo quando estiver muito abaixo,
  tendo em conta o contexto e eventuais sinais de sobrecarga.
- **O que falta:** formalizar o volume do plano e identificar treinos não
  registados. Uma diferença de volume, por si só, não confirma sobrecarga.

## 5. Achas que as zonas estão bem ajustadas ou devia subir ou descer?

- **O que consultar:** como foram calculadas as zonas, há quanto tempo foram
  calculadas e a relação entre FC e watts nos treinos recentes dessas zonas.
- **Como avaliar:** verificar se a mesma potência passou a exigir menos pulso,
  ou se a relação entre FC e watts sugere que os limites precisam de subir ou
  descer. Procurar uma mudança considerável e consistente antes de propor um
  ajuste; um único treino mais fácil não basta para alterar as zonas.
- **O que falta:** registar o método e a data de cálculo das zonas e definir,
  com o treinador, o que conta como uma mudança considerável e quantos treinos
  devem sustentá-la.

## Dados e limitações comuns

- Existem distância, tempo, cadência, número de remadas, tipo de treino,
  drag factor, calorias, descanso, intervalos e dados remada a remada.
- Após a exclusão confirmada pelo atleta, 123 de 153 sessões têm FC média válida. Os intervalos também podem
  ter FC própria. Valores de FC a zero representam dados indisponíveis.
- É possível calcular ritmo por 500 m, potência, volume semanal, metros por
  remada e consistência entre intervalos. Com remadas completas e válidas,
  também se pode analisar a evolução do ritmo e da FC dentro do treino.
- FC máxima, FC mínima e recuperação da sessão vêm a zero e não devem ser
  usadas como medições válidas.
- Quando faltarem dados ou elementos do plano, a resposta deve identificar
  essa falta em vez de assumir valores.

Estas perguntas poderão depois dar origem a casos em `eval/`, com treinos
concretos, dados de entrada e respostas esperadas.
