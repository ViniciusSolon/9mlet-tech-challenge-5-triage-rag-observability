# Etapa 4 — Docker, Nuvem e Governança

**Responsável:** Fernando  
**Fases relacionadas:** 2, 3 e 4

## Objetivo

Empacotar a API em Docker, documentar uma arquitetura executiva de deploy em nuvem e explicar como a aplicação protege dados sensíveis antes de enviá-los à API de um LLM.

## Docker e dependências

### Entregas

- `Dockerfile` que suba a API.
- `requirements.txt` com as dependências necessárias à aplicação.

O contêiner deve instalar as dependências declaradas e iniciar a API. A API inclui a inferência do modelo clássico e o endpoint `/chat` descritos nas [Etapas 1](etapa-1-triagem-api-tracking-eduardo.md) e [2](etapa-2-ia-generativa-rag-guardrails-vitor.md).

## Arquitetura de nuvem — visão executiva

A unidade de implantação é o contêiner Docker que executa a API. Ele pode ser implantado em uma plataforma de contêineres de AWS, Azure ou GCP. Uma arquitetura possível, em nível lógico, é:

```text
Cliente
  │ chamado ou pergunta
  ▼
API em contêiner Docker
  ├── valida o texto do chamado
  ├── classifica o chamado com o modelo clássico
  └── /chat
       ├── aplica os Guardrails
       ├── recupera chunks do manual PDF no índice vetorial
       └── consulta o LLM via API com a pergunta protegida e o contexto

Treinamento do modelo ── métricas ──► MLflow local
Dados simulados de Drift ──► Evidently AI ──► relatório HTML
```

Em nuvem, mais de uma instância do contêiner pode atender requisições para escalar a API. Como o índice vetorial previsto para o RAG é local e em memória, cada instância precisa carregar o manual e disponibilizar o índice para suas respostas. O edital não escolhe um provedor nem um serviço cloud específico; cabe à arquitetura final indicar AWS, Azure ou GCP sem alterar o fluxo da aplicação.

O treinamento e o acompanhamento do Drift também fazem parte do projeto: o MLflow registra localmente as métricas de treinamento e o Evidently AI gera o relatório HTML. Esta documentação não afirma que esses componentes já estejam implantados em nuvem.

## Privacy by Design e LGPD

Chamados podem conter dados sensíveis. A proteção deve ocorrer antes de qualquer dado sair da aplicação para a API do LLM:

1. Preparar a pergunta para identificar e remover ou mascarar informações sensíveis.
2. Não encaminhar o texto original do chamado sem essa proteção.
3. Enviar ao LLM somente a pergunta protegida e os trechos do manual recuperados que são necessários para elaborar a resposta.

Assim, a chamada ao LLM recebe o mínimo de conteúdo necessário para a tarefa, e não o chamado original com dados sensíveis expostos. Essa é uma exigência de projeto e governança; o edital não especifica uma biblioteca, técnica automática de detecção ou serviço de anonimização. A implementação deve documentar qual tratamento efetivamente aplica antes do envio.

## Entregas da etapa

- `Dockerfile` para subir a API.
- `requirements.txt` para instalar as dependências.
- Seção executiva de arquitetura de nuvem no README.
- Seção Privacy by Design / LGPD no README, descrevendo a proteção antes do envio de dados à API do LLM.

## Verificação do resultado

- O contêiner instala as dependências e inicia a API.
- A documentação explica como o contêiner e o fluxo da aplicação poderiam ser executados e escalados em AWS, Azure ou GCP.
- A documentação deixa claro que dados sensíveis devem ser removidos ou mascarados antes de enviar a pergunta ao LLM.

## Avaliação relacionada

Esta etapa contribui para **Nuvem e Governança (15%)**, que considera a clareza da arquitetura cloud e da proteção LGPD, e para **Engenharia e Apresentação (15%)**, que considera o empacotamento Docker funcionando.
