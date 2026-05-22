# Documento de Design - RAG Híbrido & BI Odontológico

Este documento descreve as especificações técnicas, a modelagem de dados e o fluxo da arquitetura proposta na **Abordagem 1**.

---

O projeto será estruturado em quatro serviços principais no `docker-compose.yml`, gerenciados por **`uv`** como gerenciador de dependências em todos os containers Python (copiando o executável oficial do `uv` nas imagens Docker e utilizando `uv pip install --system` para instalação rápida de pacotes sem arquivos `requirements.txt` intermediários):

1. **`db` (Banco de Dados)**:
   - Imagem: `pgvector/pgvector:pg16` (PostgreSQL 16 com extensão `pgvector` pré-instalada).
   - Porta: `5432` exposta para desenvolvimento.
   - Volume: `pgdata` persistente.

2. **`elt` (Pipeline de Ingestão e Modelagem)**:
   - Container Python que executa as ferramentas de engenharia de dados sequencialmente:
     - **Geração de Dados**: Script `data/generate_mock_data.py` roda no início para gerar os arquivos CSV (`patients.csv`, `appointments.csv`) de forma dinâmica usando as bibliotecas **`faker`** e **`pandas`**.
     - **`dlt` (dlthub)**: Ingestão dos CSVs dinamicamente gerados na pasta `data/raw/` para o esquema `raw` do PostgreSQL.
     - **`dbt` (dbt-core)**: Execução de transformações SQL e testes (`dbt run` e `dbt test`) para limpar e consolidar os dados brutos no esquema analítico `analytics` (gerando as tabelas `dim_patients` e `fact_appointments`).
     - **`vector_loader`**: Script Python para carregar políticas textuais (`policies.txt`), calcular embeddings usando o modelo local `all-MiniLM-L6-v2` e persistir em `analytics.clinic_policies`.

3. **`api` (Backend FastAPI)**:
   - Container que expõe a porta `8000`.
   - Executa a API REST do RAG Híbrido contendo o agente LangGraph.
   - Depende de `db` (Postgres) e aguarda a conclusão do container `elt` para garantir que os esquemas `raw` e `analytics` estejam totalmente povoados.

4. **`streamlit_app` (Interface do Usuário)**:
   - Container que expõe a porta `8501`.
   - Executa a interface do Streamlit contendo o Dashboard de BI (lê dados de `analytics.fact_appointments` e `analytics.dim_patients` para métricas e gráficos rápidos) e a simulação de chat (comunica com o `api` via HTTP).
   - Depende de `db` e do container `api`.

---

## 2. Modelagem do Banco de Dados (PostgreSQL)

O banco de dados será organizado em dois esquemas principais para demonstrar práticas recomendadas de ELT de mercado:

### Esquema `raw` (Gerenciado pelo `dlt`)
Esquema de "Landing Zone". O `dlt` infere os tipos de dados e cria as tabelas automaticamente:
- **`raw.patients`**: Armazena os dados brutos extraídos do CSV de pacientes.
- **`raw.appointments`**: Armazena os dados brutos extraídos do CSV de agendamentos.

### Esquema `analytics` (Gerenciado pelo `dbt` e carga de vetores)
Esquema de consumo final. Contém tabelas limpas, tipadas e otimizadas para queries de BI e RAG:

```sql
-- Habilitar pgvector
CREATE EXTENSION IF NOT EXISTS vector;

-- Criação do esquema
CREATE SCHEMA IF NOT EXISTS analytics;

-- Tabela de Pacientes Dimensionada (analytics.dim_patients)
CREATE TABLE IF NOT EXISTS analytics.dim_patients (
    patient_id INT PRIMARY KEY,
    name VARCHAR(100) NOT NULL,
    phone VARCHAR(20) NOT NULL,
    email VARCHAR(100),
    age INT, -- dbt calcula a idade baseado no date_of_birth
    created_at TIMESTAMP
);

-- Tabela de Fatos de Agendamentos (analytics.fact_appointments)
CREATE TABLE IF NOT EXISTS analytics.fact_appointments (
    appointment_id INT PRIMARY KEY,
    patient_id INT REFERENCES analytics.dim_patients(patient_id),
    appointment_time TIMESTAMP NOT NULL,
    status VARCHAR(20),
    treatment VARCHAR(100) NOT NULL,
    price NUMERIC(10, 2) NOT NULL,
    notes TEXT,
    is_cancelled BOOLEAN, -- dbt gera flag rápida para cancelamento
    created_at TIMESTAMP
);

-- Tabela de Políticas e FAQs (analytics.clinic_policies)
CREATE TABLE IF NOT EXISTS analytics.clinic_policies (
    id SERIAL PRIMARY KEY,
    category VARCHAR(50) NOT NULL,
    title VARCHAR(150) NOT NULL,
    content TEXT NOT NULL,
    embedding vector(384) -- Dimensão 384 usando sentence-transformers/all-MiniLM-L6-v2
);
```

---

## 3. Mecanismo do RAG Híbrido (LangGraph)

O fluxo de atendimento simula um chatbot inteligente usando LangGraph. Ele atua como um agente roteador baseado em LLM:

```
                      ┌───────────────────┐
                      │    User Query     │
                      └─────────┬─────────┘
                                │
                      ┌─────────▼─────────┐
                      │   Router Agent    │
                      └────┬─────────┬────┘
                           │         │
             (Perguntas de │         │ (Perguntas de
             Dados/BI/SQL) │         │ Políticas/Texto)
                           │         │
               ┌───────────▼─┐     ┌─▼─────────────┐
               │  SQL Agent  │     │ Vector Agent  │
               │ (Postgres)  │     │ (pgvector)    │
               └───────────┬─┘     └─┬─────────────┘
                           │         │
                           └────┬────┘
                                │
                      ┌─────────▼─────────┐
                      │ Final Response    │
                      └───────────────────┘
```

1. **Agente Roteador**:
   - Usa um modelo do LLM para inspecionar a intenção da pergunta.
   - Decide a rota baseado em palavras-chave e semântica:
     - **Rota SQL**: Perguntas como "Qual o faturamento deste mês?", "Quem é o paciente João?", "Tenho consultas marcadas para amanhã?".
     - **Rota Vetorial**: Perguntas como "Qual a tolerância de atraso?", "Vocês fazem implante?", "Como faço para remarcar?".

2. **SQL Agent**:
   - Fornece o esquema do banco de dados (tabelas `patients` e `appointments`) no Prompt de Sistema do LLM.
   - O LLM gera a query PostgreSQL SQL correspondente à pergunta.
   - O agente executa a query usando SQLAlchemy de forma segura (somente leitura) e usa o LLM para traduzir o resultado JSON/SQL em uma resposta natural amigável para a secretária.

3. **Vector Agent**:
   - Gera o embedding da pergunta do usuário.
   - Executa uma query de busca de cosseno no banco para recuperar os trechos de políticas mais relevantes:
     ```sql
     SELECT content, 1 - (embedding <=> %s) AS similarity 
     FROM clinic_policies 
     WHERE 1 - (embedding <=> %s) > 0.7 
     ORDER BY similarity DESC 
     LIMIT 3;
     ```
   - O LLM gera a resposta baseando-se no contexto recuperado.

4. **Especificação de Endpoints da API (FastAPI)**:
   A API servirá como o cérebro agnóstico de frontend.

   - **`POST /api/chat`**:
     - **Request Body**:
       ```json
       {
         "message": "Qual é a tolerância para atrasos no consultório?",
         "session_id": "session-123"
       }
       ```
     - **Response Body**:
       ```json
       {
         "response": "A tolerância de atraso recomendada é de até 15 minutos...",
         "source": "vector",
         "metadata": {
           "similarity_score": 0.89
         }
       }
       ```
       Ou para queries SQL:
       ```json
       {
         "response": "Temos 5 consultas agendadas para amanhã.",
         "source": "sql",
         "metadata": {
           "executed_sql": "SELECT COUNT(*) FROM appointments WHERE appointment_time::date = CURRENT_DATE + 1;"
         }
       }
       ```
   - **`GET /api/health`**:
     - Retorna o status de integridade do serviço e das conexões com o banco de dados Postgres.

---

## 4. O Dashboard de BI e Chat no Streamlit

O Streamlit terá duas abas ou uma visualização dividida (Split Screen):

1. **Dashboard de BI (Visão de Gestão)**:
   - **Métricas Chave**: Cards de visualização rápida para: faturamento total, consultas concluídas vs agendadas vs canceladas, ticket médio, taxa de cancelamento.
   - **Gráficos Interativos**:
     - Distribuição de consultas por status (Gráfico de Pizza/Rosca).
     - Faturamento mensal por tipo de tratamento (Gráfico de Barras).
     - Evolução de agendamentos ao longo do tempo (Gráfico de Linha).

2. **Simulador de WhatsApp (Visão Secretária)**:
   - Interface de chat que interage com o agente LangGraph.
   - Mostra no log do chat se a resposta foi resolvida via "Busca Vetorial (Políticas)" ou "Consulta SQL (Banco de Dados)", o que ajuda o desenvolvedor/secretária a entender a tomada de decisão do agente (ideal para portfólio!).

---

## 5. Qualidade de Dados e Validação de Esquemas (Pydantic, dlt e dbt)

Para garantir robustez de nível profissional no portfólio de Engenharia de Dados, o aspecto de **Data Quality** e **garantia de esquemas** é implementado explicitamente em três frentes:

### A. Qualidade na Ingestão (dlt e dbt Tests)
1. **Contratos de Esquema com `dlt`**:
   - O `dlt` é configurado para aplicar esquemas rígidos (schema contracts) durante o carregamento de CSVs, disparando alertas se surgirem colunas inesperadas ou tipos incompatíveis (ex: texto em campo numérico de preço).
2. **Testes de Qualidade com `dbt` (`schema.yml`)**:
   - Serão implementados testes automáticos executados na inicialização do container de ELT:
     - **Unique e Not Null**: Aplicado nos IDs de pacientes e agendamentos.
     - **Integridade Referencial (Foreign Keys)**: Garantir que todo `patient_id` na tabela de fatos exista na dimensão de pacientes.
     - **Regras de Negócio**: 
       - Preço do tratamento deve ser `>= 0`.
       - O status do agendamento deve pertencer à lista definida (`scheduled`, `completed`, `cancelled`).

### B. Validação da Camada de API (Pydantic)
FastAPI utiliza **Pydantic** para validar entradas e saídas de dados antes de processar qualquer LLM prompt:
- **`ChatRequest`**:
  ```python
  from pydantic import BaseModel, Field

  class ChatRequest(BaseModel):
      message: str = Field(..., min_length=1, max_length=1000, description="Pergunta do usuário")
      session_id: str = Field(default="default", description="ID da sessão de conversa")
  ```
  Isso protege o backend contra payloads excessivamente grandes ou requisições vazias.

### C. Estruturação de Outputs do LLM (Structured Outputs com Pydantic)
Para evitar alucinações de formato (ex: LLM gerar SQL inválido ou JSON malformado), a comunicação com a API de LLM utilizará a validação estruturada do LangChain/Pydantic:

1. **Validação do Roteador**:
   ```python
   from enum import Enum
   from pydantic import BaseModel, Field

   class RouteEnum(str, Enum):
       sql = "sql"
       vector = "vector"

   class RouteResponse(BaseModel):
       route: RouteEnum = Field(..., description="A rota de destino baseada na pergunta")
       reasoning: str = Field(..., description="Explicação detalhada da escolha de rota")
   ```
   *O LangGraph usará `llm.with_structured_output(RouteResponse)` garantindo que o retorno seja 100% tipado.*

2. **Validação do SQL Agent**:
   ```python
   class SQLGeneration(BaseModel):
       query: str = Field(..., description="Query SQL de consulta segura PostgreSQL")
       justification: str = Field(..., description="Justificativa da query gerada")
   ```
   Antes da execução no Postgres via SQLAlchemy, a query será testada e avaliada contra regras de segurança básicas (ex: bloquear instruções `DROP`, `DELETE`, `UPDATE`, garantindo que o agente execute apenas comandos de leitura `SELECT`).
