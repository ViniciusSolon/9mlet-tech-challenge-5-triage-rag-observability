# Plataforma Inteligente de Suporte Híbrido

**Triagem, RAG e Observabilidade**

Projeto do Datathon final da Pós-Tech em Machine Learning Engineering da FIAP. O objetivo é construir o motor de um **Copilot de Suporte** ponta a ponta: receber um chamado técnico, classificá-lo com um modelo clássico, acompanhar a qualidade estatística dos dados e, quando necessário, responder dúvidas técnicas com IA Generativa fundamentada em manuais PDF.

## 1. Visão geral

A solução combina:

- **Triagem clássica:** classifica o assunto de tickets com Scikit-learn ou XGBoost.
- **API REST:** recebe chamados e disponibiliza a inferência com FastAPI, validando estruturalmente os dados com Pydantic ou Pandera.
- **Tracking e observabilidade:** registra Acurácia e F1 no MLflow local e usa Evidently AI para analisar Data Drift.
- **RAG e Guardrails:** o endpoint `/chat` recupera trechos de manuais PDF e consulta um LLM via API, bloqueando prompts inseguros e tentativas de fuga de escopo.
- **Empacotamento e governança:** Docker para empacotar a API e documentação executiva de arquitetura de nuvem e Privacy by Design / LGPD.

## 2. Fluxo da solução ponta a ponta

1. **Recebimento e validação:** o usuário envia um chamado técnico à API REST em FastAPI. A entrada é validada estruturalmente com Pydantic ou Pandera; o texto do chamado não pode ser vazio nem ultrapassar 1000 caracteres.
2. **Triagem e tracking:** um classificador clássico, treinado com um dataset público usando Scikit-learn ou XGBoost, estima o assunto do chamado. Acurácia e F1 do treinamento são registrados no servidor local do MLflow.
3. **Monitoramento estatístico:** os dados do modelo clássico são acompanhados em relação a Data Drift. Um script simula a degradação dos dados e o Evidently AI gera um relatório HTML para visualizar a detecção.
4. **RAG para dúvidas técnicas:** quando a dúvida requer suporte técnico, o usuário pode usar o endpoint `/chat`. O sistema carrega um manual PDF, divide seu conteúdo em chunks e consulta um banco vetorial em memória, como FAISS ou Chroma.
5. **Guardrails e geração:** antes da geração, a pergunta é verificada para bloquear palavras proibidas e tentativas de instruir a IA a ignorar o PDF ou sair do escopo. Para perguntas permitidas, os trechos recuperados do manual são enviados junto à pergunta a um LLM via API, como OpenAI ou Gemini. A resposta deve se basear no conteúdo do PDF.

## 3. Divisão do grupo e roadmap das etapas

| Etapa | Fases do curso | Escopo | Responsável | Documentação |
|---|---|---|---|---|
| Etapa 1 — Triagem, API e Tracking | Fases 1 e 2 | Modelo clássico para classificação de tickets, API FastAPI e registro de Acurácia e F1 no MLflow local. | Eduardo | [Abrir documentação da Etapa 1](docs/etapa-1-triagem-api-tracking-eduardo.md) |
| Etapa 2 — IA Generativa, RAG e Guardrails | Fase 5 | Endpoint `/chat`, leitura e chunking de PDF, busca vetorial, consulta a LLM e bloqueio de prompts inseguros. | Vitor | [Abrir documentação da Etapa 2](docs/etapa-2-ia-generativa-rag-guardrails-vitor.md) |
| Etapa 3 — Observabilidade, Data Drift e Validação | Fases 3 e 4 | Validação de entrada, simulação de degradação dos dados e relatório HTML do Evidently AI. | Vitor | [Abrir documentação da Etapa 3](docs/etapa-3-observabilidade-drift-validacao-vitor.md) |
| Etapa 4 — Dockerização, Nuvem e Governança | Fases 2, 3 e 4 | Dockerfile, dependências, arquitetura executiva de nuvem e Privacy by Design / LGPD. | Fernando | [Abrir documentação da Etapa 4](docs/etapa-4-docker-nuvem-governanca-fernando.md) |
| Vídeo Pitch — 5 min STAR | Apresentação | Demonstração da API local, do painel do MLflow e explicação do relatório de Drift. | Vinicius | [Abrir roteiro do vídeo](docs/roteiro-video-star-vinicius.md) |

## 4. Arquitetura de deploy em nuvem

### Visão executiva — Etapa 4

A aplicação é empacotada em uma imagem Docker. Na nuvem, o contêiner da API pode rodar em Azure Container Apps ou AKS, ou em AWS ECS ou EKS. Mais de uma instância da API pode atender requisições para escalar o serviço.

O desenho separa a API dos artefatos e modelos acompanhados pelo MLflow, do banco vetorial usado pelo RAG e dos componentes de observabilidade. O banco vetorial previsto no projeto é FAISS ou Chroma em memória; em uma implantação com várias instâncias, o índice e o manual precisam estar disponíveis para cada instância que atende ao `/chat`. O relatório do Evidently AI é produzido pelo fluxo de análise de Drift. O desenho abaixo é uma arquitetura de referência, não uma afirmação de que esses componentes já estejam implantados em nuvem.

```mermaid
flowchart LR
    U[Cliente / Postman / Swagger] --> API[API FastAPI em contêiner Docker]

    subgraph CLOUD["Ambiente de contêineres na nuvem"]
        API --> TRIAGE[Triagem: modelo clássico]
        API --> CHAT[Endpoint /chat]
        TRIAGE --> MODEL[Modelos e artefatos<br/>MLflow]
        CHAT --> VECTOR[Banco vetorial<br/>FAISS / Chroma]
        CHAT --> LLM[LLM via API<br/>OpenAI / Gemini]
        API --> OBS[Observabilidade da API]
        DRIFT[Análise de Data Drift<br/>Evidently AI] --> REPORT[Relatório HTML]
        MODEL --> DRIFT
    end
```

### Caminho de escala

1. Construir a imagem Docker com a API e as dependências declaradas em `requirements.txt`.
2. Executar a imagem em Azure Container Apps / AKS ou AWS ECS / EKS.
3. Aumentar o número de instâncias da API conforme a necessidade de atendimento. Cada instância que serve `/chat` deve ter acesso ao manual e ao índice vetorial utilizado na recuperação.
4. Manter identificáveis os modelos e artefatos do treinamento acompanhados pelo MLflow e os relatórios gerados pelo Evidently AI.

## 5. Privacy by Design e conformidade LGPD

### Visão executiva — Etapa 4

O texto de um ticket pode conter dados pessoais. Antes de enviar uma pergunta à API do LLM, o fluxo deve preparar o conteúdo para que informações pessoais identificáveis (PII) não sejam expostas:

- **Anonimização ou mascaramento:** detectar e remover ou mascarar CPF, e-mail, telefone e nomes presentes no texto do ticket antes de montar a requisição ao LLM.
- **Minimização:** enviar apenas a pergunta protegida e os trechos do manual recuperados que são necessários para responder; não encaminhar o ticket original quando ele contiver dados identificáveis.
- **Retenção zero do conteúdo:** não persistir prompts, respostas ou texto original com PII nos registros da aplicação; usar configuração de retenção zero no provedor de LLM quando disponível para a integração.
- **Logs auditáveis:** registrar metadados operacionais necessários para auditoria, sem gravar o texto do ticket, a pergunta original ou PII. Assim, é possível auditar a execução sem reter o conteúdo sensível.

Esses controles descrevem o comportamento esperado da solução antes e durante a chamada ao LLM. A implementação deve aplicar a proteção antes de transmitir dados e documentar as configurações de retenção efetivamente utilizadas no provedor escolhido.

## 6. Entregáveis e critérios de avaliação

### Checklist de entregáveis

- [ ] Código-fonte completo: scripts de treinamento, API, pipeline RAG e gerador de Drift.
- [ ] Relatório `.html` do Evidently AI demonstrando a detecção de Data Drift.
- [ ] `Dockerfile` e `requirements.txt` para o ambiente da API.
- [ ] Este `README.md`, com arquitetura de deploy em nuvem e Privacy by Design / LGPD.
- [ ] Vídeo Pitch de 5 minutos no formato STAR, mostrando a API local via Postman ou Swagger, o painel do MLflow e a explicação do relatório de Drift.

### Pesos da avaliação

| Critério | Peso | Avaliação |
|---|---:|---|
| Modelagem e Tracking (Fases 1 e 2) | 20% | Qualidade do modelo clássico, estrutura da API FastAPI e uso correto do MLflow. |
| RAG e Guardrails (Fase 5) | 30% | Funcionamento da recuperação do PDF e bloqueio de prompts inseguros. |
| Observabilidade e Validação (Fases 3 e 4) | 20% | Geração correta do relatório Evidently AI e validação de entrada operante na API. |
| Nuvem e Governança (Fases 3 e 4) | 15% | Clareza da arquitetura cloud e da proteção de dados segundo a LGPD. |
| Engenharia e Apresentação | 15% | Empacotamento Docker funcionando e clareza do vídeo Pitch. |

## Setup Local (VS Code, Cursor e Branch `main`)

### 1. Clonar o repositório e usar a branch `main`

```bash
git clone https://github.com/ViniciusSolon/9mlet-tech-challenge-5-triage-rag-observability.git
cd 9mlet-tech-challenge-5-triage-rag-observability
git switch main
git pull --ff-only origin main
```

Confirme que a branch ativa é `main`:

```bash
git branch --show-current
```

### 2. Criar e ativar o ambiente virtual

Crie o ambiente na raiz do repositório:

```bash
python -m venv .venv
```

Ative-o conforme o terminal utilizado:

```bash
# Linux ou macOS (bash/zsh)
source .venv/bin/activate
```

```powershell
# Windows PowerShell
.\.venv\Scripts\Activate.ps1
```

```bat
:: Windows Command Prompt
.\.venv\Scripts\activate.bat
```

### 3. Instalar dependências

Com o ambiente virtual ativado, atualize o instalador e instale as dependências declaradas no manifesto do projeto:

```bash
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

**Nota:** `requirements.txt` ainda não está presente neste repositório. O comando de instalação ficará disponível quando o manifesto de dependências da Etapa 4 for incluído; não há uma lista de pacotes validada neste momento.

### 4. Abrir no editor

Na raiz do repositório, abra a pasta no editor desejado:

```bash
code .
```

```bash
cursor .
```

O VS Code recomenda as extensões Python, Pylance, Ruff e Docker definidas em `.vscode/extensions.json`. O interpretador configurado é `.venv/bin/python`; no Windows, selecione `.venv/Scripts/python.exe` como interpretador Python.

### 5. Fazer commit e push para `main`

Antes de enviar alterações, confirme que está na branch `main` e atualize-a:

```bash
git switch main
git pull --ff-only origin main
```

Adicione as alterações, crie o commit e envie para o remoto:

```bash
git add .
git commit -m "Descreva a alteração"
git push origin main
```
