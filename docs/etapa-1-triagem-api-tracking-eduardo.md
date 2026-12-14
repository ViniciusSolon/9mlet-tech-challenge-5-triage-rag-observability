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

1. Obter e preparar o dataset público que será usado para classificar o assunto do ticket.
2. Treinar o modelo clássico para prever a categoria ou o assunto do chamado.
3. Calcular Acurácia e F1 para registrar o desempenho do treinamento.
4. Enviar essas métricas ao MLflow local para que os experimentos possam ser consultados no painel.
5. Carregar o modelo na aplicação FastAPI e expor a inferência por meio da API.
6. Aplicar a validação de entrada descrita na [Etapa 3](etapa-3-observabilidade-drift-validacao-vitor.md): o texto do chamado não pode ser vazio nem ter mais de 1000 caracteres.

## Entradas e saídas

- **Entrada de treinamento:** dataset público de tickets com os assuntos usados como classes.
- **Entrada da API:** texto de um chamado de suporte.
- **Saída do modelo:** assunto ou categoria classificada pelo modelo.
- **Registro de experimento:** métricas de Acurácia e F1 no MLflow local.

## Entregas da etapa

- Script de treinamento do modelo clássico.
- Aplicação FastAPI que disponibiliza a inferência.
- Registro local das métricas do treinamento no MLflow.

## Relação com as demais etapas

O modelo produzido nesta etapa é o modelo clássico cuja degradação será simulada na [Etapa 3](etapa-3-observabilidade-drift-validacao-vitor.md). A API será empacotada em Docker na [Etapa 4](etapa-4-docker-nuvem-governanca-fernando.md). A documentação do projeto associa esta etapa às Fases 1 e 2 do Datathon.

## Verificação do resultado

- A API recebe um texto de chamado validado e retorna uma classificação.
- A execução de treinamento calcula Acurácia e F1.
- As métricas ficam registradas no servidor local do MLflow e podem ser mostradas em seu painel.

## Avaliação relacionada

Esta etapa contribui para o critério **Modelagem e Tracking (20%)**, que considera a qualidade do modelo clássico, a estrutura da API FastAPI e o uso correto do MLflow.
