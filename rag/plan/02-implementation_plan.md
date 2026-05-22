# Plano de Implementação - RAG Híbrido & BI Odontológico

Este plano detalha as etapas de implementação para construir a aplicação contendo:
- Pipeline de ELT usando `dlt` e `dbt` no PostgreSQL.
- Armazenamento vetorial com `pgvector`.
- API com FastAPI expondo um agente RAG Híbrido (SQL + Vetores) implementado com LangGraph.
- Dashboard de BI e interface de Chat simulado em Streamlit.
- Orquestração completa via Docker Compose.

---

## User Review Required

> [!IMPORTANT]
> 1. **Variáveis de Ambiente (`.env`)**: Será necessário configurar chaves de API (ex: OpenRouter, OpenAI ou Gemini) no arquivo `.env` local para alimentar o RAG (LangGraph e LLM).
> 2. **Modelo de Embeddings**: Utilizaremos o modelo local `sentence-transformers/all-MiniLM-L6-v2` executado no container de ELT para gerar os embeddings das políticas da clínica, gerando custo zero e independência de API para a indexação vetorial.
> 3. **Segurança no SQL Agent**: O SQL Agent será configurado com uma conexão PostgreSQL de leitura para evitar modificações acidentais nos dados da clínica através do chat.

---

## Open Questions

Nenhuma questão em aberto neste momento. O design foi validado e aprovado.

---

## Proposed Changes

### 1. Configurações Globais e Docker

#### [NEW] [docker-compose.yml](file:///home/rafael/projects/blis/rag/docker-compose.yml)
- Configuração do serviço de banco de dados (`db`) com `pgvector/pgvector:pg16`.
- Configuração do serviço de pipeline de dados (`elt`).
- Configuração do serviço de backend RAG (`api`).
- Configuração do serviço de visualização (`streamlit_app`).

#### [NEW] [.env](file:///home/rafael/projects/blis/rag/.env)
- Definição das credenciais do Postgres, portas expostas e chaves de API do LLM.

---

### 2. Camada de ELT (Ingestão e Modelagem)

#### [NEW] [data/generate_mock_data.py](file:///home/rafael/projects/blis/rag/data/generate_mock_data.py)
- Script Python que utiliza as bibliotecas **`faker`** e **`pandas`** para gerar dinamicamente os dados sintéticos em `/data/raw/patients.csv` e `/data/raw/appointments.csv`.

#### [NEW] [data/raw/policies.txt](file:///home/rafael/projects/blis/rag/data/raw/policies.txt)
- Documento descritivo com FAQs de tratamentos, políticas de atraso, cancelamento e reajustes.

#### [NEW] [elt/ingest.py](file:///home/rafael/projects/blis/rag/elt/ingest.py)
- Script Python que:
  1. Chama `generate_mock_data.py` para criar os CSVs estruturados brutos.
  2. Carrega os CSVs gerados no esquema `raw` via `dlt`.
  3. Aciona o `dbt` para transformar e modelar os dados no esquema `analytics`.
  4. Divide o arquivo `policies.txt` em trechos (chunks), gera embeddings e os insere na tabela `analytics.clinic_policies` com `pgvector`.

#### [NEW] [elt/dbt_project.yml](file:///home/rafael/projects/blis/rag/elt/dbt_project.yml)
- Configuração do projeto dbt.

#### [NEW] [elt/profiles.yml](file:///home/rafael/projects/blis/rag/elt/profiles.yml)
- Definição do perfil de conexão do dbt com o banco PostgreSQL.

#### [NEW] [elt/models/schema.yml](file:///home/rafael/projects/blis/rag/elt/models/schema.yml)
- Definição de fontes, testes dbt (unique, not_null, relationships, accepted_values).

#### [NEW] [elt/models/dim_patients.sql](file:///home/rafael/projects/blis/rag/elt/models/dim_patients.sql)
- Modelo dbt para limpeza e cálculo de idade de pacientes.

#### [NEW] [elt/models/fact_appointments.sql](file:///home/rafael/projects/blis/rag/elt/models/fact_appointments.sql)
- Modelo dbt para estruturação da tabela fatos de consultas com flags úteis.

*(Nota: As dependências do ELT `dlt[postgres] dbt-postgres sentence-transformers psycopg2-binary pandas faker` serão instaladas no container via `uv pip install --system` no Dockerfile).*

---

### 3. Backend e RAG Agent (FastAPI + LangGraph)

#### [NEW] [api/agent.py](file:///home/rafael/projects/blis/rag/api/agent.py)
- Agente RAG Híbrido baseado em LangGraph:
  - Nó de Roteador baseado em Pydantic que classifica o prompt como SQL ou Vetores.
  - Sub-Agente SQL: Gera e executa queries PostgreSQL em `analytics.*` usando SQLAlchemy de forma segura (somente leitura).
  - Sub-Agente Vector: Faz busca de cosseno no `pgvector` das políticas usando o mesmo modelo `all-MiniLM-L6-v2`.

#### [NEW] [api/main.py](file:///home/rafael/projects/blis/rag/api/main.py)
- Endpoints REST `/api/chat` (recebe a mensagem e retorna a resposta estruturada do agente) e `/api/health`.

*(Nota: As dependências do Backend `fastapi uvicorn pydantic langgraph langchain-core langchain-community sqlalchemy psycopg2-binary sentence-transformers` serão instaladas no container via `uv pip install --system` no Dockerfile).*

---

### 4. Interface do Usuário (Streamlit)

#### [NEW] [streamlit/app.py](file:///home/rafael/projects/blis/rag/streamlit/app.py)
- Interface visual contendo:
  - Aba de BI: Painel com faturamento, contagem de agendamentos por status, ticket médio de tratamentos e gráficos (Plotly).
  - Aba de Chat: Simulação de atendimento WhatsApp integrada ao container FastAPI. Apresenta o log de execução (se usou SQL ou Vetor) para transparência de depuração.

*(Nota: As dependências do Streamlit `streamlit pandas plotly requests sqlalchemy psycopg2-binary` serão instaladas no container via `uv pip install --system` no Dockerfile).*

---

## Verification Plan

### Automated & Data Quality Tests
- **dbt test**: Validação automática de integridade referencial, chaves únicas e regras de valor após a carga (`dbt test`).
- **Testes de Integridade da API**: Enviar requisições via curl/HTTP para a porta `8000` (FastAPI) e testar os retornos corretos e o status code 200 das rotas `/api/health` e `/api/chat`.

### Manual Verification
1. Subir a stack inteira via docker-compose:
   ```bash
   docker-compose up --build
   ```
2. Verificar se o container `elt` rodou com sucesso e inseriu os dados relacionais e vetoriais.
3. Acessar o dashboard no Streamlit em `http://localhost:8501`.
4. Testar perguntas no Chat e monitorar a decisão do roteador:
   - Semântica: *"Qual a tolerância de atrasos para consultas?"* (Deve responder baseado no arquivo de políticas via pgvector).
   - SQL/BI: *"Qual foi o faturamento total da clínica?"* ou *"Quantas consultas foram agendadas para o paciente João?"* (Deve gerar e executar SQL contra o banco analítico).
