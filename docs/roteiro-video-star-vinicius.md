# Roteiro do vídeo STAR — Apresentação do projeto

**Responsável:** Vinicius  
**Duração:** 5 minutos  
**Formato:** STAR — Situação, Tarefa, Ação e Resultado

## Objetivo do vídeo

Apresentar a API em execução local, mostrar os registros no painel do MLflow e explicar o relatório de Drift. A demonstração pode usar Postman ou Swagger para a API.

## Roteiro sugerido

### 1. Situação — contexto do desafio

Apresente o problema do Datathon: receber chamados técnicos, classificar seu assunto e oferecer suporte baseado em manuais PDF. Explique que o projeto combina modelo clássico, RAG, validação de dados e observabilidade.

### 2. Tarefa — o que o projeto precisa entregar

Resuma os componentes esperados:

- classificador de tickets exposto por uma API REST;
- tracking local das métricas Acurácia e F1 no MLflow;
- endpoint `/chat` que recupera conteúdo de um manual PDF e usa Guardrails;
- validação de entrada e relatório HTML de Data Drift gerado pelo Evidently AI;
- empacotamento da API em Docker e documentação de nuvem e LGPD.

### 3. Ação — demonstração

Mostre a API local no Postman ou no Swagger. Demonstre a inferência do modelo clássico com um chamado e, se disponível na implementação, o fluxo `/chat` com uma dúvida baseada no manual.

Em seguida, abra o painel do MLflow e mostre os registros do treinamento, destacando Acurácia e F1. Por fim, abra o relatório HTML do Evidently AI e explique a comparação entre os dados de referência e os dados simulados com Drift.

### 4. Resultado — evidências

Retome o que a demonstração comprovou: a API responde localmente, o treinamento tem métricas registradas no MLflow e o relatório Evidently AI apresenta a análise de Drift. Conclua relacionando as evidências aos entregáveis do projeto.

## Distribuição sugerida do tempo

| Trecho | Tempo |
|---|---:|
| Situação e contexto | 0:00–0:45 |
| Tarefa e componentes | 0:45–1:30 |
| API local e fluxo de suporte | 1:30–3:00 |
| Painel do MLflow | 3:00–4:00 |
| Relatório de Drift e resultado | 4:00–5:00 |

Os intervalos são uma sugestão para organizar a apresentação de 5 minutos. O vídeo deve priorizar as três evidências pedidas: API rodando localmente, painel do MLflow e explicação do relatório de Drift.
