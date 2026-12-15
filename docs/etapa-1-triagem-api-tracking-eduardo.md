# Etapa 1 — Triagem, API e Tracking

**Responsável:** Eduardo  
**Fases relacionadas:** 1 e 2

## Objetivo

Treinar um modelo clássico que classifique o assunto de um ticket de suporte, registrar as métricas do treinamento no MLflow local e disponibilizar a inferência por uma API REST em FastAPI.

## Escopo

- Usar um dataset público de chamados ou tickets de suporte.
- Treinar um classificador com Scikit-learn ou XGBoost.
- Avaliar o treinamento com Acurácia e F1.
- Registrar as métricas no servidor local do MLflow.
- Envelopar a inferência em uma aplicação FastAPI.

## Fluxo de trabalho

1. Tentar carregar o dataset público [Tobi-Bueck/customer-support-tickets](https://huggingface.co/datasets/Tobi-Bueck/customer-support-tickets), limpar textos/classes e remover nulos e duplicados. Sem acesso à fonte, usar um gerador local balanceado com semente fixa.
2. Separar treino e validação com `train_test_split`, estratificação por categoria, `test_size=0.2` e `random_state=42`.
3. Comparar pipelines TF-IDF com Regressão Logística e Naive Bayes Multinomial. Selecionar pelo maior `f1_weighted`.
4. Calcular Acurácia, F1 ponderado e macro, precisão e recall ponderados; salvar relatório e matriz de confusão.
5. Registrar uma execução por candidato no experimento `triage-ticket-classification` do MLflow, incluindo parâmetros, métricas e artefatos.
6. Salvar o pipeline selecionado em `models/triage_model.joblib`, os metadados em `models/model_metadata.json` e os dados de referência do treino em `data/reference_tickets.csv`.
7. Carregar o modelo na aplicação FastAPI e expor a inferência em `/predict`.
8. Aplicar a validação descrita na [Etapa 3](etapa-3-observabilidade-drift-validacao-vitor.md): o texto do chamado não pode ser vazio nem ultrapassar 1000 caracteres.

## Entradas e saídas

- **Entrada de treinamento:** dataset público de tickets com os assuntos usados como classes.
- **Entrada da API:** `ticket_id`, título e descrição do chamado.
- **Saída do modelo:** categoria, confiança, elegibilidade para RAG e latência.
- **Registro de experimento:** métricas de Acurácia e F1 no MLflow local.

## Entregas da etapa

- Script de treinamento do modelo clássico.
- Aplicação FastAPI que disponibiliza a inferência.
- Registro local das métricas do treinamento no MLflow.

## Relação com as demais etapas

O modelo produzido nesta etapa é o modelo clássico cuja degradação será simulada na [Etapa 3](etapa-3-observabilidade-drift-validacao-vitor.md). A API será empacotada em Docker na [Etapa 4](etapa-4-docker-nuvem-governanca-fernando.md). A documentação do projeto associa esta etapa às Fases 1 e 2 do Datathon.

## Verificação do resultado

- A API recebe um chamado validado e retorna categoria, confiança, elegibilidade para RAG e latência.
- A execução de treinamento compara dois modelos, calcula as métricas e persiste o pipeline escolhido.
- Cada modelo tem uma execução e artefatos registrados no MLflow local.
- A amostra de referência contém características numéricas e categorias para o monitoramento da Etapa 3, sem persistir o texto original dos tickets.

## Execução local

No PowerShell, na raiz do repositório:

```powershell
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -m src.triage.train
```

O treino usa a fonte pública quando disponível e recorre ao conjunto determinístico offline em caso de falha. Para consultar as execuções:

```powershell
mlflow ui --backend-store-uri .\mlruns --host 127.0.0.1 --port 5000
```

Em outro terminal, suba a API e abra o Swagger:

```powershell
uvicorn src.api.main:app --reload
```

A documentação interativa fica em `http://127.0.0.1:8000/docs`. O endpoint `POST /predict` recebe `ticket_id`, `titulo` e `descricao`; uma categoria técnica elegível é retornada com `acionar_rag: true` para integração com a Etapa 2. Execute `pytest` para validar treino, tracking e API.

## Avaliação relacionada

Esta etapa contribui para o critério **Modelagem e Tracking (20%)**, que considera a qualidade do modelo clássico, a estrutura da API FastAPI e o uso correto do MLflow.
