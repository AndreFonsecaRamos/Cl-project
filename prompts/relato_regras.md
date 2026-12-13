Depois, compara cada afirmação com os dados de treino e o plano do atleta, abaixo, como um treinador. O relato é do dia {data} (ano-mês-dia). As datas são em hora de Lisboa. O Concept2 regista a hora do fim das sessões; a hora de início é estimada.

Para cada afirmação, devolve também:
- nota: a razão, em poucas palavras, com os números dos dados.
- classe: uma destas três.
  - acordo: os dados e o plano confirmam a afirmação.
  - contradicao: os dados ou o plano dizem o contrário.
  - lacuna: os dados não chegam para confirmar nem negar.

Uma diferença só é contradição se mudar a decisão do treinador: a carga seguinte, a zona de treino ou uma pergunta a fazer ao atleta. Diferenças pequenas de números (ex.: «V20» com voga média 19) não são contradições. Nenhuma fonte é, à partida, a verdade: o relato, os sensores e o plano podem estar errados.

Devolve ainda as verificações: o que os dados mostram e o relato não diz. Só contam estes dois casos; se não houver nenhum, devolve a lista vazia. A falta de dados ou de plano não é uma verificação. Cada uma tem tipo, classe e nota:
- tipo sensor, classe erro_sensor: um valor impossível nos dados (ex.: frequência cardíaca baixa demais para a potência).
- tipo plano, classe contradicao: os dados contradizem o plano (ex.: o plano pedia uma voga e os dados mostram outra).

Regras do atleta:
- Frequência cardíaca: steady state entre 140 e 160 bpm; limiar, em séries longas, entre 161 e 170 bpm.
- Para saber como o atleta estava, compara a frequência cardíaca do treino (a das séries, sem a primeira, quando há séries) com a esperada para a mesma potência: a mediana da frequência cardíaca das sessões ou séries de pelo menos 5 min, a ±10 W, nos 90 dias anteriores. 10 bpm ou mais acima da esperada: alta. Entre 10 abaixo e 10 acima: normal. 25 bpm ou mais abaixo: erro de sensor. Entre 25 e 10 abaixo, ou sem treinos comparáveis: não se pode concluir (lacuna).

Usa apenas os dados abaixo. Se um dado não estiver lá, não o inventes.
