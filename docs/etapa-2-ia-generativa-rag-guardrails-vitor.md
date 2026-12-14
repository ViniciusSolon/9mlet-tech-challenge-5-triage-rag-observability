# Etapa 2 — IA Generativa, RAG e Guardrails

**Responsável:** Vitor  
**Fase relacionada:** 5

## Objetivo

Adicionar à API um endpoint `/chat` que responda dúvidas com base em um manual PDF. A busca deve recuperar conteúdo do documento, e os guardrails devem bloquear perguntas que tentem contornar o uso do PDF ou que contenham palavras proibidas.

## Componentes do pipeline

1. **Carregamento do documento:** ler um manual em PDF, por exemplo, o manual de um roteador.
2. **Chunking:** dividir o texto do PDF em trechos menores que possam ser indexados e recuperados.
3. **Indexação:** guardar os trechos em um banco vetorial em memória, como FAISS ou Chroma local.
4. **Recuperação:** consultar o índice para encontrar trechos relevantes à dúvida do usuário.
5. **Geração:** consultar um LLM, como OpenAI ou Gemini via API, para formular uma resposta baseada no PDF.
6. **Guardrails:** verificar a pergunta antes da geração e bloquear perguntas com palavras proibidas ou que instruam a IA a ignorar o PDF.

LangChain ou LlamaIndex pode ser usado para compor o carregamento, a divisão de texto, a busca e a chamada ao modelo. O edital não fixa qual framework, banco vetorial ou provedor de LLM deve ser escolhido.

## Fluxo do endpoint `/chat`

1. Receber a dúvida do usuário.
2. Avaliar a pergunta nos guardrails. Se ela contiver palavras proibidas ou tentar fazer a IA ignorar o PDF, bloquear a resposta.
3. Para uma pergunta permitida, recuperar do índice os trechos relevantes do manual.
4. Enviar ao LLM a pergunta e o conteúdo recuperado para gerar uma resposta fundamentada no PDF.
5. Retornar a resposta gerada pela API.

O requisito central é que a resposta seja baseada apenas no PDF. Se não houver conteúdo relevante para sustentar a resposta, o pipeline não deve apresentar conteúdo externo como se viesse do manual.

## Entradas e saídas

- **Entrada:** pergunta do usuário e manual PDF previamente carregado.
- **Contexto de recuperação:** chunks do manual recuperados do banco vetorial em memória.
- **Saída:** resposta gerada com base no contexto do PDF ou bloqueio do guardrail.

## Entregas da etapa

- Segundo endpoint da API, `/chat`.
- Pipeline que carrega o PDF, cria chunks, indexa e recupera conteúdo.
- Integração com um LLM via API.
- Lógica de Guardrails que bloqueia as tentativas inseguras descritas no escopo.

## Segurança e limite da resposta

Os guardrails desta etapa tratam especificamente dos exemplos do edital: palavras proibidas e tentativas de instruir a IA a ignorar o PDF. A resposta do LLM deve se apoiar no material recuperado do manual, não em conhecimento externo apresentado como conteúdo do documento.

O envio de dados ao provedor do LLM também deve respeitar a proteção de dados descrita na seção [Privacy by Design / LGPD da Etapa 4](etapa-4-docker-nuvem-governanca-fernando.md#privacy-by-design-e-lgpd).

## Verificação do resultado

- Uma pergunta permitida consulta o índice do manual e recebe resposta baseada no PDF.
- Uma pergunta que corresponda às condições de bloqueio é barrada pelos guardrails, em vez de seguir como uma pergunta normal ao LLM.
- O endpoint está disponível na API como `/chat`.

## Avaliação relacionada

Esta etapa contribui para **RAG e Guardrails (30%)**, critério que avalia a recuperação do PDF e o bloqueio de prompts inseguros.
