# Abordagens Arquiteturais - RAG Híbrido & BI Odontológico

Para atender ao PRD e garantir um portfólio robusto de **Engenharia de Dados (Junior)** com entrega em **48 horas**, foram concebidas 3 abordagens distintas.

---

## Abordagem 1: Pipeline Híbrido Relacional/Vetorial (PGVector + SQL Agent + Streamlit) - **RECOMENDADA**

### Desenho da Solução
Esta abordagem separa claramente dados estruturados (relacionais) e não estruturados (textos/FAQs) centralizados em um único banco de dados PostgreSQL com a extensão `pgvector`. A aplicação roda inteiramente em containers Docker gerenciados por um `docker-compose.yml`.

```
                  ┌─────────────────────────────────────┐
                  │            docker-compose           │
                  │                                     │
  ┌────────┐      │  ┌───────────┐                      │
  │  CSVs  ├─────┼─►│ Python ETL│                      │
  └────────┘      │  └─────┬─────┘                      │
                  │        │ (Carga)                    │
                  │  ┌─────▼─────┐                      │
                  │  │ PostgreSQL├───────┐              │
                  │  └─────▲─────┘       │              │
                  │        │             │              │
                  │        │ (SQL)       │ (Vetores/SQL)│
                  │  ┌─────┴─────┐ ┌─────▼─────┐        │
                  │  │ Streamlit │ │  FastAPI  │        │
                  │  │  (Front)  │ │   (API)   │        │
                  │  └─────┬─────┘ └─────▲─────┘        │
                  │        │             │              │
                  │        └─────────────┘              │
                  │             (HTTP)                  │
                  └─────────────────────────────────────┘
```

### Componentes:
1. **Database Container (`db`)**: PostgreSQL 16 + `pgvector` (`pgvector/pgvector:pg16`).
2. **ELT Container (`elt`)**:
   - **Extração/Carga (`dlt`)**: O dlthub (`dlt`) é usado para extrair dados dos CSVs estruturados e carregá-los de forma automatizada no esquema `raw` do PostgreSQL.
   - **Transformação (`dbt`)**: O dbt Core (`dbt-core`) executa transformações SQL para limpar, validar e modelar os dados brutos do esquema `raw` em tabelas analíticas normalizadas (fatos e dimensões) no esquema `analytics`.
   - **Carga Vetorial**: Script Python gera os embeddings das políticas e FAQs usando `sentence-transformers` e carrega na tabela vetorial no Postgres.
3. **API Container (`api`)**: API REST com FastAPI que abriga o agente LangGraph.
   - **Mecanismo RAG**: Um agente roteador (LangGraph) analisa a pergunta recebida via endpoint HTTP `/chat`.
     - *Pergunta Estruturada* (ex: "Quantas consultas temos amanhã?"): Roteia para um sub-agente **Text-to-SQL** que executa queries no esquema analítico `analytics` do PostgreSQL.
     - *Pergunta Semântica/Políticas* (ex: "Qual a regra de cancelamento?"): Roteia para busca vetorial no `pgvector` usando cosseno de similaridade.
4. **App Container (`streamlit`)**: Dashboard de BI (gráficos de faturamento, consultas, tratamentos puxados diretamente do esquema analítico do PostgreSQL) + Chat de RAG Híbrido (consumindo o endpoint `/chat` do FastAPI).

### Prós:
* **Forte Portfólio de Data Engineering**: Demonstra conhecimento em modelagem relacional, carga de dados (ETL), bancos híbridos (SQL + vetores), conteinerização completa e agentes inteligentes baseados em grafos.
* **Flexibilidade e Performance**: Consultas analíticas pesadas (como faturamento do mês) são resolvidas via SQL direto no banco, enquanto perguntas de texto são resolvidas via busca vetorial.
* **Segurança e Isolamento**: Todo o ambiente é executado de forma limpa via docker-compose.

### Contras:
* **Complexidade de Integração**: Exige lógica cuidadosa no agente para evitar erros de geração de SQL.

---

## Abordagem 2: Carga Flat e RAG Baseado Apenas em Vetores (Embeddings de Textos)

### Desenho da Solução
Os arquivos CSV estruturados de consultas e pacientes são convertidos em texto puro (ex: "O paciente X tem consulta no dia Y") durante a fase de ETL. Esses textos, junto com os manuais de políticas, são carregados inteiramente em uma tabela do PostgreSQL com `pgvector`. Não há consultas SQL diretas feitas pelo LLM.

### Prós:
* **Simplicidade de Implementação**: Não há necessidade de construir um gerador de SQL ou um agente LangGraph de decisão complexo.
* **Rápido de Entregar**: Reduz o risco de falhas de geração de código SQL pelo LLM em tempo de execução.

### Contras:
* **Fraqueza Analítica**: Perguntas agregadas como "Qual a média de faturamento mensal?" ou "Quantos pacientes novos tivemos em maio?" falharão ou trarão respostas imprecisas, pois a busca vetorial falha em fazer cálculos matemáticos e agregações.
* **Menos Impressionante**: Para um portfólio de Engenharia de Dados, a falta de modelagem relacional e queries SQL robustas reduz a relevância técnica do projeto.

---

## Abordagem 3: Pipeline Streaming/Simulador em Tempo Real

### Desenho da Solução
Semelhante à Abordagem 1, mas inclui um container extra `simulator`. Este script gera eventos contínuos de agendamentos e cancelamentos e os insere no PostgreSQL a cada poucos segundos. O dashboard do Streamlit é atualizado em tempo real via auto-refresh para refletir as novas inserções.

### Prós:
* **Altíssimo Impacto no Portfólio**: Demonstra conceitos avançados de engenharia de dados em tempo real (Data Streaming / Simulation).

### Contras:
* **Inviável para 48h**: A complexidade de concorrência no banco, gerenciamento de estado e desenvolvimento do simulador estourará o prazo limite de 48 horas, além de desviar o foco do RAG.

---

## Recomendação

Recomendamos a **Abordagem 1**. Ela equilibra perfeitamente a viabilidade de desenvolvimento em 48h com o nível de exigência de um portfólio sólido de Engenharia de Dados Junior. Utilizar o **PostgreSQL com pgvector** consolida a pilha tecnológica em uma ferramenta padrão da indústria, enquanto o **RAG Híbrido com LangGraph** eleva o projeto além de um RAG genérico.
