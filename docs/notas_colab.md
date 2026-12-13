# Notas para amanhã — avaliação no Colab

## Primeiro teste

Correr o treinador e a B1 com o mesmo `qwen3.5:9b` do PC.

1. Abre um notebook no Colab e seleciona **Ambiente de execução → Alterar tipo de ambiente de execução → GPU**. A disponibilidade varia por sessão.
2. Carrega pelo painel Ficheiros um ZIP com a pasta `cl-project` no interior. Inclui os dados necessários à avaliação e o RDF em `data/generated/`. Exclui a `.venv`, a `.git` e credenciais.
3. Executa estas células por ordem.

```python
!unzip -q /content/cl-project.zip -d /content
%cd /content/cl-project
!python -m pip install -r requirements.txt
!nvidia-smi
```

```python
!curl -fsSL https://ollama.com/install.sh | sh
!nohup ollama serve > /tmp/ollama.log 2>&1 &
!curl -fsS --retry 10 --retry-connrefused http://localhost:11434/api/tags
!ollama pull qwen3.5:9b
```

Se a ligação falhar, consulta `/tmp/ollama.log`.

```python
%env RKG_MODELO=qwen3.5:9b
%env OLLAMA_URL=http://localhost:11434
!python -m src.convert_plano
!python -m src.treinador --hoje 2025-11-26 "Quantos metros fiz na semana passada?"
!python -m eval.avaliar eval/perguntas_desenvolvimento.json --sistemas treinador b1
```

O teste curto deve chamar `periodo_volume` de 17 a 23 de novembro de 2025 e devolver **61 274 m**. Descarrega o JSONL indicado em `eval/resultados/` e regista o modelo, a versão do código e a GPU.

## Decisão para a investigação

Usa o 9B na primeira corrida. Se o 27B couber com o contexto necessário, testa-o numa segunda corrida. Em cada comparação, usa o mesmo modelo para o treinador e as baselines, com as mesmas perguntas e a mesma versão dos dados. Fecha as perguntas e as métricas finais antes da avaliação.

Um modelo mais forte pode reduzir a vantagem do treinador se ajudar mais a B1, ou ampliá-la se melhorar a seleção das consultas. O que interessa medir é quanto o acesso ao grafo ajuda a responder com exatidão e com suporte nos dados do atleta. Uma vantagem menor também é um resultado a reportar.

[Guia de avaliação](../eval/README.md) · [FAQ do Colab](https://research.google.com/colaboratory/faq.html) · [Instalação do Ollama em Linux](https://ollama.com/download/linux)
