# Etapa 3 — Observabilidade, Drift e Validação

**Responsável:** Vitor  
**Fases relacionadas:** 3 e 4

## Objetivo

Validar estruturalmente os dados recebidos pela API e demonstrar Data Drift no modelo clássico da Etapa 1. A demonstração deve simular degradação dos dados e gerar um relatório HTML com Evidently AI.

## Validação dos dados da API

A aplicação deve validar o texto do chamado antes da inferência. O exemplo definido no edital estabelece que:

- o texto não pode ser vazio;
- o texto não pode ultrapassar 1000 caracteres.

A validação pode ser feita com Pydantic ou Pandera. O objetivo é rejeitar entradas que não atendam à estrutura ou às restrições definidas antes que sejam processadas pelo modelo.

## Simulação e relatório de Data Drift

1. Usar como referência os dados associados ao modelo clássico da Etapa 1.
2. Criar uma simulação de degradação dos dados, introduzindo Data Drift para demonstrar a alteração estatística.
3. Comparar os dados de referência com os dados simulados usando Evidently AI.
4. Gerar um relatório visual em HTML que mostre a detecção de Drift.

O propósito do exercício é tornar a degradação estatística observável e forçar o relatório a apontar visualmente o erro ou a mudança simulada. O arquivo HTML gerado é a evidência da análise.

## Entregas da etapa

- Validação de entrada da API usando Pydantic ou Pandera.
- Script que simula degradação dos dados do modelo clássico.
- Relatório HTML gerado com Evidently AI.

## Verificação do resultado

- Texto vazio e texto com mais de 1000 caracteres não passam pela validação do chamado.
- O script produz dados degradados em relação à referência do modelo clássico.
- O Evidently AI gera um relatório HTML que permite visualizar a detecção de Data Drift.

## Relação com as demais etapas

O classificador e seus dados de treinamento vêm da [Etapa 1](etapa-1-triagem-api-tracking-eduardo.md). O resultado HTML integra os entregáveis gerais do projeto e deve ser explicado no vídeo de [Vinicius](roteiro-video-star-vinicius.md). A descrição executiva de nuvem e LGPD relacionada às Fases 3 e 4 está na [Etapa 4](etapa-4-docker-nuvem-governanca-fernando.md).

## Avaliação relacionada

Esta etapa contribui para **Observabilidade e Validação (20%)**, que avalia a geração correta do relatório Evidently AI e a validação operante dos dados de entrada da API.
