# Prescrição de treinos

O treinador prescreve o treino de um dia a partir do plano do clube, com os watts da tua
tabela de alvos, e ajusta-o ao que disseste sobre o treino anterior. O código está em
`src/prescricao.py`; as regras, em `docs/decisoes_prescricao.md`.

## O que faz, e o que não faz

- **Não inventa treinos.** Um LLM sozinho dá prescrições plausíveis mas que ninguém
  consegue verificar, e é esse o problema que o projeto quer resolver. Por isso o
  treinador parte sempre do plano do treinador do clube.
- **Concretiza o plano:** «4x 2km (1k_Z4/1k_Z3+)» passa a «4 × 1000 m em Z4 (240 W) +
  1000 m em Z3+», com os watts da tabela em vigor.
- **Ajusta-o ao último treino:** lê o teu relato, compara-o com os dados do Concept2 e
  decide se segue o plano, se o torna mais leve ou se te pergunta primeiro.
- **Nunca sobe a carga.** Prescrever carga a mais é o erro mais grave.
- **Sem plano para o dia, não prescreve:** pergunta o que o treinador marcou.

## Como funciona

1. **O plano do dia**, do grafo (consulta `sparql/plano_dia.rq`): séries, distâncias ou
   durações, voga, zona, descanso e se há força.
2. **Os watts**, da tabela de alvos do plano (`sparql/alvos_tabela.rq`): pela voga
   (2025/26) ou pela zona (2024/25). «Z3+» é «acima de Z3, mais de X W» (não tem número
   fixo); uma zona que não esteja na tabela fica «sem alvo na tabela», em vez de inventar.
3. **O relato do treino anterior**, classificado como nos conflitos
   (`docs/decisoes_conflitos.md`): o LLM só separa e interpreta as frases, e é o
   código que as compara com os dados (FC, watts, séries e plano desse dia).
4. **A decisão**, por regras:

| No último treino | O que o treinador faz |
|---|---|
| Disseste algo que os dados contradizem | Pergunta primeiro e não dá a carga |
| Estavas mal, ou a FC esteve alta para a potência | Watts 5% abaixo da tabela e pergunta como estás; com as duas coisas, também três quartos do volume |
| Disseste algo que não está nos dados | Segue o plano e diz o que fica por verificar |
| A FC parece errada (sensor) | Segue o plano e diz para te guiares pelos watts |
| A voga não foi a do plano | Segue o plano e pergunta se foi de propósito |
| Tudo bate certo | Segue o plano |

## Exemplos reais

Dia 26/12/2025, depois do relato «Estava muito cansado e as pernas não respondiam.» de
23/12 (FC 178 a 152 W, quando o habitual a essa potência é 145):

```
Decisão: reduzir_mais
Plano de 26/12/2025: Água - 15K inc 2x 8x 1' @ V32 int 1' // erg 3K V20 + 2x 8x 1' @V32 int 1'
Hoje, mais leve (watts 5% abaixo da tabela e três quartos do volume):
  No ergómetro (alternativa à água): 2 blocos de 6 × 1 min a V32 (294 W ou mais), com 1 min de descanso.
- Disseste que não estavas bem. Como estás hoje?
- No último treino a FC esteve alta para a potência (FC 178 a 152 W; esperada 145: alta).
```

Dia 05/02/2025, depois do relato «Correu tudo bem.» de 04/02, em que os dados batem
com o plano:

```
Decisão: seguir
Plano de 05/02/2025: Ergo Z4/Z3+; Act.E2; 4x 2km i3’30’’; (1k_Z4/1k_Z3+); + Bike 20’ <Z1.
Hoje:
  4 × 1000 m em Z4 (240 W) + 1000 m em Z3+ (acima de Z3, mais de 220 W), com 3 min 30 s de descanso.
```

## Como testar

Precisas do repositório, do Python com `pip install -r requirements.txt` e do Ollama com
o modelo `qwen3.5:9b` (`ollama pull qwen3.5:9b`). O grafo já vem gerado.

```
python -m demo.prescricao
```

1. Escolhe um dia com plano (aparecem todos os que estão no grafo).
2. Confirma a data do último treino (sugere o último dia com sessões antes desse).
3. Escreve um relato desse treino, como o escreverias ao treinador, ou carrega em Enter
   para não haver relato.
4. Vês o plano tal como está no grafo, o relato classificado frase a frase com os
   números, a decisão e a prescrição. Podes experimentar outro relato para o mesmo dia.

Sugestão de casos, para passar por todas as regras:

| Dia | Tipo de plano |
|---|---|
| 19/11/2025 | séries por voga (4 × 3000 m a V20/V22/V24) |
| 05/02/2025 | séries por zona (4 × 2 km em Z4/Z3+) |
| 26/12/2025 | blocos de séries curtas (2 × 8 × 1 min a V32) |
| 06/02/2025 | só força |
| 27/12/2025 | água (80 min SS) |

Para cada um, experimenta: um relato em que correu bem, um em que estavas cansado, um em
que treinaste sem cinta, e nenhum relato.

O que nos interessa saber:
- **A sessão está certa?** Séries, distâncias, voga e watts como o plano e a tabela
  dizem.
- **O ajuste faz sentido?** Era o que um bom treinador faria com aquele relato?
- **A redução tem o tamanho certo?** Hoje são 5% a menos nos watts e, nos casos graves, também
  um quarto a menos do volume.
- **As perguntas são as que farias?**

Quando algo te parecer mal, aponta o dia, o relato que escreveste e o que mudavas. As
regras mudam-se em `docs/decisoes_prescricao.md` e no código.

## Limites que já conhecemos

- O plano só está no grafo para as semanas de 17/11 e 22/12/2025 e para os dias de
  2024/25 com relato.
- Se o classificador ler mal uma frase do relato, o erro passa para a prescrição. Por
  exemplo, «o pulso e os watts estão maus» às vezes é lido como uma falha da cinta, e o
  treinador pergunta em vez de prescrever. Erra para o lado seguro, mas pergunta mais do
  que devia.
- As notas das tabelas de 2025/26 sobre séries curtas e longas («até 10–15 W mais
  rápido») não estão no grafo: os alvos são os da tabela, sem esse ajuste.
- Ainda não está decidido a partir de que dia vale a tabela de janeiro de 2025 (ponto 8 de
  `docs/decisoes_por_rever_atleta.md`): os dias de janeiro ficam sem tabela.
