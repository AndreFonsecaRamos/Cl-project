# RowingKG — revisão da ontologia
Base: anexo A do documento de 8/12/2026, commit dae9ad7. Não foram alterados conversores nem consultas.

## Respostas
D1: A — YAML como fonte única; gerar tabelas.ttl.
D2: A — separar dados do vocabulário; atleta.ttl separado.
D3: Sim — PlanoTreino.
D4: Sim para fontePlano → fonte; não para notaPlano → ressalva.
D5: Sim — declarar Modalidade.
D6: C — preservar dataFim original e calcular dataInicio estimada.
D7: B — SessaoTempoFixo e SessaoDistanciaFixa subclasses de SessaoContinua.
D8: Retirar distanciaProgramadaM; não criar duracaoProgramadaS.
D9: C preferencial; colega decide entre C e B (integração completa QUDT).
D10: B alargada, provisória — preservar fcResumoConcept2; calcular fcMedia ponderada no tempo após validar ferramenta existente; cobertura temporal.
D11: Manter blocos contínuos e grandezas.
D12: Manter desvioPadraoPotenciaW; retirar diferencaPotenciaFimInicioW.
D13: Manter usarFCNaAvaliacao; implementar cobertura temporal e critérios objetivos.
D14: Manter papelNoTreino.
D15: Manter tabelaAplicada.
D16: A — potenciaAlvoMinima para alvos como 310+ W.
D17: Declarar termos restantes do bloco 6; domínio por união de classes para duracaoPlaneadaS e modalidadePlaneada.
D18: Unificar ordemSegmentoPlaneado em ordemNoTreino; domínio por união das três classes.

## Alterações de vocabulário (namespace remo: preservado)
| Antes | Depois | Decisão |
|---|---|---|
| planoTreino | PlanoTreino | D3 |
| fontePlano (usado, não declarado) | fonte | D4 |
| — | Modalidade | D5 |
| — | dataFim | D6 |
| dataInicio | significado corrigido: início estimado | D6 |
| SessaoDistanciaFixa | subclasse de SessaoContinua | D7 |
| — | SessaoTempoFixo, subclasse de SessaoContinua | D7 |
| distanciaProgramadaM | retirado | D8 |
| — | unidadeEsperada (annotation property, proposta provisória) | D9 |
| — | fcResumoConcept2 | D10 |
| — | coberturaFcPct | D10/D13 |
| fcMedia | comentário revisto; cálculo de sessões intervaladas a validar | D10 |
| diferencaPotenciaFimInicioW | retirado | D12 |
| — | potenciaAlvoMinima | D16 |
| não declarado | OpcaoPlaneada | D17 |
| não declarado | SegmentoPlaneado | D17 |
| não declarado | temOpcaoPlaneada | D17 |
| não declarado | temSegmentoPlaneado | D17 |
| não declarado | notaPlano | D4/D17 |
| não declarado | tabelaAlvosPlaneada | D17 |
| não declarado | forcaPrevista | D17 |
| não declarado | intensidadePlaneada | D17 |
| não declarado | duracaoPlaneadaS | D17 |
| não declarado | modalidadePlaneada | D17 |
| não declarado | repeticoesPlaneadas | D17 |
| não declarado | blocosPlaneados | D17 |
| não declarado | descansoPlaneadoS | D17 |
| não declarado | volumePrescritoM | D17 |
| não declarado | volumeEstimadoM | D17 |
| não declarado | segmentosSemDistancia | D17 |
| não declarado | eAlternativa | D17 |
| não declarado | distanciaPlaneadaM | D17 |
| não declarado | cadenciaPlaneadaSpm | D17 |
| ordemSegmentoPlaneado (usado, não declarado) | ordemNoTreino | D18 |
| ordemNoTreino | domínio união de Intervalo, Parcial e SegmentoPlaneado | D18 |

D1/D2: retirados do ficheiro 33 indivíduos de dados (1 atleta, 2 modelos, 4 tabelas, 26 alvos). Mantidos Ergometro e RemoNaAgua como indivíduos controlados do vocabulário. Comentários portugueses acrescentados aos termos; range de temAlvo e domínio de potenciaAlvo explicitados por união de classes (decisão técnica complementar, a rever pelo colega). As propriedades SOSA são indivíduos ObservableProperty, não propriedades OWL de dados; não se aplicam diretamente domain/range OWL aos seus valores.

## Tabelas — contrato de nomes proposto (D1)
- `remo:tabela_plano2_2025-11-14`, `remo:tabela_plano2_2025-12-23`, `remo:tabela_plano1_2024-11-11`.
- Para janeiro de 2025: `remo:tabela_plano1_2025-01`; usar mesReferencia e não afirmar dia 1 como data real. Resolver eventual data aproximada explicitamente nos YAML.
- Alvos: sufixo `_18`, `_20`, etc., para cadência; `_z1`, `_z3_mais`, `_z5_menos`, etc., para zona. Identificadores de modelos: `modelo_plano2`, `modelo_plano1` (proposta a confirmar com os IDs reais dos YAML).
- Gerar as sete tabelas a partir dos YAML; assegurar referências idênticas nos conversores. Atualizar YAML para representar 310+ W como mínimo inclusivo, sem substituir por alvo exato. Preservar ressalvas sobre séries curtas/longas. Não inventar valores ausentes.
- O anexo D com os YAML não está integralmente disponível no texto recebido. Não se entrega tabelas.ttl gerado: conforme secção 6, basta o esquema de nomes, e o colega escreve o conversor.

## Notas de implementação para o colega
- D1/D2: criar conversor determinístico de tabelas; carregar atleta.ttl e tabelas.ttl em consultas.py; planos deixam de duplicar tabelas. Garantir que o treinador recebe efetivamente os alvos válidos e que as baselines têm acesso à mesma informação de origem.
- D3/D4/D18: migrar convert_plano.py, periodo_plano.rq, respostas certas e prompt B3 conforme dependências do documento.
- D6: preservar hora original de fim; calcular início subtraindo duração ativa e descanso registados, confirmar semântica da API e evitar dupla contagem; marcar como estimativa. Rever agrupamento por data civil de Lisboa.
- D7: mapear FixedTimeSplits para SessaoTempoFixo, FixedDistanceSplits para SessaoDistanciaFixa, JustRow para SessaoContinua; garantir que consultas sem inferência OWL incluem subclasses explicitamente quando necessário.
- D9: opção C preferida pelo atleta; colega decide C versus B (SOSA hasResult + QUDT QuantityValue). O TTL contém comentários completos e uma proposta parcial de anotações com unidades QUDT comuns. Verificar URIs e completar unidades de cadência, FC, W/bpm, kcal e adimensionais antes de finalizar C; se B for escolhida, adaptar conversores e consultas. Não se afirma que QUDT melhora a precisão do LLM sem avaliação.
- D10/D13: atleta confirma localização da ferramenta de média remada a remada e verifica ponderação temporal e integração. Preservar resumo original, calcular FC média válida dos períodos de trabalho; não confundir com média da sessão incluindo descansos. Calcular cobertura temporal = 100 × tempo válido / tempo em análise; definir tratamento de falhas prolongadas, limiar e critérios objetivos; ausência de avaliação não equivale a false. Não produzir média validada quando dados insuficientes. Expor cobertura e proveniência ao LLM.
- D11: manter análise de blocos contínuos; sem dados ainda, não apresentar como capacidade implementada.
- D12: implementar desvio-padrão a partir de potência remada a remada; definir âmbito, ponderação e método; disponibilizar nas consultas e instruir o LLM a usar com variação entre terços, considerando alterações prescritas de intensidade. Manter o tipo original DatatypeProperty nesta revisão; decidir domínio antes de gerar valores.
- D14: converter papelNoTreino existente no JSON; expor ao LLM; nunca inventar papel desconhecido.
- D15: associar tabela vigente considerando atleta, modelo e data; deixar ausente se ambígua.
- D16: mínimo não implica que valores superiores sejam sempre desejáveis; considerar restantes condições prescritas.
- D17: rever tipos numéricos efetivamente emitidos pelo conversor (anexo incompleto); domínios OWL permitem inferência, não validam dados como SHACL.

## Validação e limites
Turtle original extraído do anexo A completo. Os dois TTL foram analisados com RDFLib 7.5.0; a serialização da ontologia foi relida e comparada por isomorfismo com o grafo em memória. Ontologia: 316 triplos, incluindo listas OWL e anotações; atleta: 1 triplo. Não foram executados raciocinador OWL, validação SHACL, conversores, consultas ou avaliação do repositório, que não está disponível. D9 e D10 permanecem provisórias; verificar o código real e os YAML antes de aceitar a integração final.
