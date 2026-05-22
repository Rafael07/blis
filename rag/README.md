# RAG Híbrido & BI Odontológico - Consultório Sorriso Saudável

Este projeto faz parte da iniciativa **BLIS (Brazilian Laboratory for Intelligent Systems)** e consiste em uma solução profissional completa de engenharia de dados e inteligência artificial para otimização de consultórios odontológicos.

A aplicação integra:
1. **Pipeline de ELT Automatizado**: Geração de dados sintéticos, ingestão robusta com `dlt` (esquema `raw`) e modelagem analítica/transformação com `dbt` (esquema `analytics`) em banco de dados PostgreSQL.
2. **Banco de Dados Híbrido & Vector Store**: Uso do `pgvector` para armazenamento e consulta de embeddings semânticos.
3. **Agente RAG Híbrido (LangGraph + FastAPI)**: Um agente inteligente que analisa a intenção da pergunta do usuário e a roteia dinamicamente:
   - **Rota SQL (Estruturada)**: Gera de forma segura e executa queries PostgreSQL analíticas (faturamento, contagem, ticket médio, etc.) via SQLAlchemy.
   - **Rota Vector (Não-Estruturada)**: Executa busca vetorial semântica (cosseno) no `pgvector` sobre as políticas, FAQs e convênios do consultório usando embeddings gerados localmente com custo zero.
4. **Interface do Usuário (Streamlit)**: Dashboard de BI em tempo real com métricas críticas de gestão odontológica e um Simulador de WhatsApp integrado à API para interagir com o agente RAG Híbrido (com exibição em tempo real do log de tomada de decisão do roteador).

---

## 🛠️ Arquitetura da Solução

O sistema é orquestrado de forma totalmente isolada e reprodutível via **Docker Compose**, utilizando o gerenciador de pacotes **`uv`** para montagem rápida e limpa dos containers:

```mermaid
graph TD
    subgraph Fontes de Dados
        CSV[CSV de Pacientes & Consultas]
        TXT[policies.txt - Políticas da Clínica]
    end

    subgraph Pipeline ELT [Serviço: elt]
        Faker[Script Mock / Faker] --> Ingest[dlt - Ingestão Raw]
        Ingest --> DBT[dbt-core - Modelagem analytics]
        TXT --> Embed[SentenceTransformers local]
        Embed --> VectorInsert[Carga de Embeddings no pgvector]
    end

    subgraph Banco de Dados [Serviço: db]
        Postgres[(PostgreSQL 16 + pgvector)]
    end

    subgraph Inteligência Artificial [Serviço: api]
        FastAPI[API FastAPI]
        LangGraph[LangGraph Router Agent]
        LLM[LLM - OpenRouter/Gemini]
    end

    subgraph Visualização [Serviço: streamlit_app]
        Streamlit[Dashboard Streamlit]
        BI[Aba de BI / Metricas]
        Chat[Aba de Chat / WhatsApp]
    end

    %% Relações e Fluxo de Dados
    CSV --> Faker
    Ingest -->|Carga raw| Postgres
    DBT -->|Transformações e Testes| Postgres
    VectorInsert -->|Tabela clinic_policies| Postgres
    Postgres -->|Leitura segura analítica| FastAPI
    FastAPI -->|RAG / SQL / Embeddings| LangGraph
    LangGraph <-->|Intenção / SQL / Resposta| LLM
    Streamlit -->|Consultas BI diretas| Postgres
    Streamlit -->|Requisição HTTP /api/chat| FastAPI
```

---

## 📋 Pré-requisitos

Para executar o projeto, você precisará apenas de:
- **Docker** instalado e rodando em sua máquina.
- **Docker Compose** instalado.
- Uma chave de API configurada (Ex: OpenRouter, OpenAI ou Gemini).

---

## ⚙️ Configuração Passo a Passo

Antes de iniciar os containers, certifique-se de que o arquivo `.env` na raiz do projeto está corretamente configurado.

### O Arquivo `.env`

Abra o arquivo `.env` e configure os parâmetros de banco de dados e a API do LLM. Exemplo de configuração utilizando **OpenRouter** com um modelo de alto desempenho para evitar congestionamento dos modelos gratuitos:

```ini
# Configurações do Banco de Dados PostgreSQL
POSTGRES_DB=dental_clinic
POSTGRES_USER=postgres
POSTGRES_PASSWORD=postgres_secure_pass
POSTGRES_HOST=db
POSTGRES_PORT=5432

# Configuração do LLM (Via OpenRouter ou outro provedor compatível com a API da OpenAI)
OPENAI_API_KEY=sua_chave_aqui
OPENAI_API_BASE=https://openrouter.ai/api/v1
# Sugestões de modelos estáveis: 
# - google/gemma-2-9b-it (Rápido e bom custo/benefício)
# - openai/gpt-4o-mini (Excelente inteligência e estabilidade)
# - google/gemma-4-26b-a4b-it:free (Gratuito, porém sujeito a congestionamento)
MODEL_NAME=openai/gpt-4o-mini

# Configurações de aplicação
API_HOST=api
API_PORT=8000
STREAMLIT_PORT=8501
```

---

## 🚀 Sequência de Comandos para Execução

Se você acabou de alterar o modelo ou qualquer chave no arquivo `.env`, os containers antigos devem ser desligados para que as novas variáveis de ambiente entrem em vigor na recriação da stack.

Execute os comandos a seguir no terminal, na pasta raiz do projeto:

### 1. Parar e limpar o estado anterior (Altamente Recomendado)
Este comando interrompe todos os containers rodando e remove o volume do banco de dados antigo, garantindo que o banco de dados seja criado do zero e todo o pipeline de ELT e indexação vetorial execute de forma limpa.

```bash
docker-compose down -v
```

### 2. Iniciar a Stack Completa Reconstruindo as Imagens
Este comando lê o arquivo `.env` atualizado, reconstrói as imagens locais com o gerenciador `uv` e inicia todos os serviços na ordem de dependência correta.

```bash
docker-compose up --build
```

*(Dica: Se quiser rodar em background, adicione o parâmetro `-d`: `docker-compose up --build -d`)*

---

## 🔄 Fluxo de Inicialização Automática e Dependências

Graças à configuração inteligente do Docker Compose com `healthcheck` e `depends_on`, os containers aguardam as etapas anteriores concluírem com êxito:

1. **`db` (Banco de Dados)**: Inicializa o PostgreSQL 16 com `pgvector` e faz testes de sanidade até estar pronto para receber conexões.
2. **`elt` (Pipeline de Carga)**:
   - Aguarda o `db` estar saudável (`service_healthy`).
   - Gera os dados de pacientes e consultas em CSV via `faker` e `pandas` em `/data/raw`.
   - Executa o pipeline `dlt` para ingerir os CSVs brutos no esquema `raw`.
   - Executa `dbt run` e `dbt test` para limpar, estruturar e validar as tabelas analíticas (`analytics.dim_patients` e `analytics.fact_appointments`).
   - Lê as políticas de `/data/raw/policies.txt`, gera embeddings de 384 dimensões localmente com o modelo local e gratuito `sentence-transformers/all-MiniLM-L6-v2` e os insere na tabela `analytics.clinic_policies`.
   - **O container finaliza com sucesso (Status: Completed).**
3. **`api` (Backend FastAPI)**:
   - Inicia apenas após a conclusão com sucesso do container `elt` (`service_completed_successfully`).
   - Conecta ao banco de dados e expõe os endpoints de Chat na porta `8000`.
4. **`streamlit_app` (Interface Streamlit)**:
   - Inicia após o backend estar rodando (`service_started`).
   - Disponibiliza a interface web na porta `8501`.

---

## 🧪 Como Verificar e Testar o Sucesso da Execução

Após a execução do comando `docker-compose up --build`, verifique as etapas abaixo para confirmar o funcionamento completo da solução:

### A. Monitoramento dos Logs do ELT
No terminal, verifique se a inicialização do container `elt` exibiu a seguinte mensagem de conclusão:
```text
dental_elt  | Gerando dados fictícios...
...
dental_elt  | Pacientes carregados no dlt: ...
dental_elt  | Agendamentos carregados no dlt: ...
dental_elt  | Iniciando modelagem com dbt...
...
dental_elt  | Modelagem dbt concluída com sucesso e todos os testes passaram!
...
dental_elt  | Carregando modelo sentence-transformers/all-MiniLM-L6-v2...
...
dental_elt  | Indexação vetorial das políticas concluída com sucesso!
dental_elt  | TODO O PIPELINE DE ELT & MODELAGEM CONCLUÍDO COM SUCESSO!
dental_elt exited with code 0
```

### B. Acessar o Dashboard & Chat (Streamlit)
Abra o seu navegador e acesse:
👉 **[http://localhost:8501](http://localhost:8501)**

- **Aba Dashboard de BI**: Veja as métricas em tempo real estruturadas pelo dbt (faturamento, contagem de agendamentos por status, ticket médio de tratamentos e gráficos dinâmicos de faturamento e agendamentos).
- **Aba Chat de Atendimento**: Teste perguntas no simulador para ver o roteador LangGraph tomar decisões ao vivo:
  - **Teste Rota SQL**: Pergunte *"Qual o faturamento total da clínica?"* ou *"Quantos pacientes temos cadastrados?"*. A resposta exibirá a resposta da secretária e o log da Query SQL real que foi gerada e executada no banco.
  - **Teste Rota Vetorial (RAG)**: Pergunte *"Qual é a tolerância para atrasos nas consultas?"* ou *"Vocês aceitam Bradesco Dental?"*. A resposta trará as regras da clínica recuperadas do banco vetorial pelo `pgvector`.

### C. Acessar a Documentação Interativa da API (FastAPI)
Abra o seu navegador e acesse:
👉 **[http://localhost:8000/docs](http://localhost:8000/docs)**

Aqui você pode testar diretamente o endpoint `/api/chat` enviando payloads JSON de requisição e avaliando a integridade das saídas do backend.

---

## 🔒 Segurança e Práticas Recomendadas Implementadas

- **Validação de Inputs**: Uso do **Pydantic** no FastAPI para sanitizar dados e restringir o tamanho de mensagens do usuário.
- **Saídas Estruturadas (Structured Outputs)**: O LangGraph obriga o LLM a retornar formatos específicos validados por esquemas Pydantic no Roteador e no gerador SQL.
- **Prevenção de SQL Injection / Escrita Indesejada**: O SQL Agent implementa uma sanitização ativa com blacklist que bloqueia instruções de escrita (`INSERT`, `UPDATE`, `DELETE`, `DROP`, `ALTER`, etc.), garantindo a integridade dos dados operacionais da clínica.
