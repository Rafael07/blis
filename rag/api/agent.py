import os
import re
from typing import TypedDict, Optional
from enum import Enum
from pydantic import BaseModel, Field
from sqlalchemy import create_engine, text
from sentence_transformers import SentenceTransformer
from langchain_openai import ChatOpenAI
from langchain_core.prompts import ChatPromptTemplate
from langgraph.graph import StateGraph, END

# --- ESTADO DO AGENTE ---
class AgentState(TypedDict):
    question: str
    route: Optional[str]
    reasoning: Optional[str]
    query: Optional[str]
    query_result: Optional[str]
    context: Optional[str]
    response: Optional[str]
    source: Optional[str]

# --- ESQUEMAS PYDANTIC PARA SAÍDA ESTRUTURADA ---
class RouteEnum(str, Enum):
    sql = "sql"
    vector = "vector"

class RouteResponse(BaseModel):
    route: RouteEnum = Field(..., description="A rota de destino baseada na pergunta. 'sql' para faturamento, consultas, agendamentos, pacientes e relatórios. 'vector' para regras da clínica, cancelamento, atraso, horários e dúvidas gerais.")
    reasoning: str = Field(..., description="Explicação lógica para a escolha da rota.")

class SQLGeneration(BaseModel):
    query: str = Field(..., description="Query SQL de consulta segura PostgreSQL no esquema analytics. Apenas instrução SELECT.")
    justification: str = Field(..., description="Justificativa técnica da query gerada.")

# --- INSTANCIAR MODELOS E ENGINE ---
def get_llm():
    api_key = os.getenv("OPENAI_API_KEY", "mock_key")
    api_base = os.getenv("OPENAI_API_BASE", "https://openrouter.ai/api/v1")
    model_name = os.getenv("MODEL_NAME", "meta-llama/llama-3-8b-instruct:free")
    
    return ChatOpenAI(
        api_key=api_key,
        base_url=api_base,
        model=model_name,
        temperature=0.0
    )

def get_db_engine():
    pg_db = os.getenv("POSTGRES_DB", "dental_clinic")
    pg_user = os.getenv("POSTGRES_USER", "postgres")
    pg_password = os.getenv("POSTGRES_PASSWORD", "postgres_secure_pass")
    pg_host = os.getenv("POSTGRES_HOST", "db")
    pg_port = os.getenv("POSTGRES_PORT", "5432")
    
    db_url = f"postgresql://{pg_user}:{pg_password}@{pg_host}:{pg_port}/{pg_db}"
    return create_engine(db_url)

# Modelo local de embeddings (mesmo do ELT)
embedding_model = SentenceTransformer('sentence-transformers/all-MiniLM-L6-v2')

# --- NÓS DO GRAFO (LANGGRAPH) ---

# 1. Nó do Roteador (Classificador de Intenção)
def router_node(state: AgentState) -> AgentState:
    print(f"Roteando pergunta: {state['question']}")
    llm = get_llm()
    structured_llm = llm.with_structured_output(RouteResponse)
    
    prompt = ChatPromptTemplate.from_messages([
        ("system", (
            "Você é o roteador de consultas de um consultório odontológico.\n"
            "Sua tarefa é analisar a pergunta do usuário e escolher a melhor rota:\n\n"
            "- Escolha 'sql' se a pergunta requer dados estruturados, métricas de faturamento, "
            "histórico de agendamentos, dados de pacientes ou listas de consultas. "
            "Exemplos: 'Qual o faturamento?', 'Quantas consultas hoje?', 'João tem consulta agendada?', 'Procedimento mais caro'.\n\n"
            "- Escolha 'vector' se a pergunta for sobre regras de funcionamento, políticas do consultório, "
            "reagendamento, atrasos permitidos, convênios parceiros, FAQs e dúvidas sobre procedimentos. "
            "Exemplos: 'Qual a taxa de cancelamento?', 'Posso atrasar quanto tempo?', 'Vocês aceitam Bradesco Dental?'"
        )),
        ("human", "{question}")
    ])
    
    chain = prompt | structured_llm
    result = chain.invoke({
        "question": state["question"]
    })
    
    return {
        **state,
        "route": result.route.value,
        "reasoning": result.reasoning
    }

# 2. Nó do Agente SQL
def sql_handler_node(state: AgentState) -> AgentState:
    question = state["question"]
    print("Executando Rota SQL...")
    
    llm = get_llm()
    structured_llm = llm.with_structured_output(SQLGeneration)
    
    schema_desc = (
        "Esquema do Banco de Dados PostgreSQL:\n\n"
        "Tabela: analytics.dim_patients\n"
        "Colunas: patient_id (integer, chave primária), name (varchar), phone (varchar), email (varchar), age (integer), created_at (timestamp)\n\n"
        "Tabela: analytics.fact_appointments\n"
        "Colunas: appointment_id (integer, chave primária), patient_id (integer, chave estrangeira para dim_patients), "
        "appointment_time (timestamp), status (varchar: 'completed', 'scheduled', 'cancelled'), treatment (varchar), price (numeric), "
        "notes (text), is_cancelled (boolean), created_at (timestamp)\n\n"
        "Instruções:\n"
        "1. Escreva APENAS queries SELECT seguras.\n"
        "2. Sempre utilize o prefixo do esquema 'analytics.'.\n"
        "3. Faça agrupamentos e somas se necessário (ex: sum(price) para faturamento, count(*) para quantidade).\n"
        "4. Para datas, utilize CURRENT_DATE ou CURRENT_DATE + 1 para amanhã, etc. Lembre-se que appointment_time é timestamp."
    )
    
    prompt = ChatPromptTemplate.from_messages([
        ("system", (
            "Você é um engenheiro de dados SQL especialista em PostgreSQL.\n"
            "Com base no esquema fornecido, gere a query SQL correspondente para responder à pergunta.\n\n"
            "{schema}"
        )),
        ("human", "{question}")
    ])
    
    chain = prompt | structured_llm
    sql_result = chain.invoke({
        "schema": schema_desc,
        "question": question
    })
    
    query = sql_result.query.strip()
    print(f"Query Gerada: {query}")
    
    # Validação de Segurança (bloquear injeções e escrita)
    clean_query = query.upper()
    blacklist = ["INSERT", "UPDATE", "DELETE", "DROP", "ALTER", "CREATE", "TRUNCATE", "GRANT"]
    
    for word in blacklist:
        # Regex para achar palavras completas na query
        if re.search(r'\b' + word + r'\b', clean_query):
            return {
                **state,
                "query": query,
                "query_result": "Bloqueado por violação de segurança (operações de escrita detectadas).",
                "response": "Desculpe, não posso executar comandos que alterem as informações do sistema por questões de segurança.",
                "source": "sql"
            }
            
    # Executar a query de forma segura
    engine = get_db_engine()
    try:
        with engine.connect() as conn:
            res = conn.execute(text(query))
            rows = res.fetchall()
            # Formatar resultados em string amigável
            if not rows:
                result_str = "Nenhum resultado encontrado no banco de dados."
            else:
                # Pegar nomes das colunas e valores
                keys = res.keys()
                result_str = "\n".join([str(dict(zip(keys, row))) for row in rows])
    except Exception as e:
        print(f"Erro ao executar SQL: {e}")
        result_str = f"Erro na execução da query: {str(e)}"
        
    # Formular resposta natural com LLM
    qa_prompt = ChatPromptTemplate.from_messages([
        ("system", (
            "Você é uma secretária virtual prestativa. Responda à pergunta do cliente de forma natural "
            "com base nos dados reais do consultório fornecidos abaixo.\n\n"
            "Dados obtidos do Banco:\n{query_result}"
        )),
        ("human", "{question}")
    ])
    
    qa_chain = qa_prompt | llm
    response = qa_chain.invoke({
        "query_result": result_str,
        "question": question
    })
    
    return {
        **state,
        "query": query,
        "query_result": result_str,
        "response": response.content,
        "source": "sql"
    }

# 3. Nó do Agente Vetorial
def vector_handler_node(state: AgentState) -> AgentState:
    question = state["question"]
    print("Executando Rota Vetorial...")
    
    # Gerar embedding da pergunta
    embedding = embedding_model.encode(question).tolist()
    
    # Consultar pgvector
    engine = get_db_engine()
    context_str = ""
    
    try:
        with engine.connect() as conn:
            # Query com cosseno de similaridade: <=> calcula a distância (menor distância = maior similaridade)
            query = text("""
                SELECT content, 1 - (embedding <=> :emb) AS similarity 
                FROM analytics.clinic_policies 
                ORDER BY similarity DESC 
                LIMIT 3;
            """)
            # pgvector pode receber a lista de floats diretamente
            res = conn.execute(query, {"emb": embedding})
            rows = res.fetchall()
            
            contexts = []
            for row in rows:
                content, similarity = row
                if similarity > 0.6:  # Limite mínimo de similaridade semântica
                    contexts.append(f"[Similaridade: {similarity:.2f}]\n{content}")
            
            context_str = "\n\n---\n\n".join(contexts)
            if not context_str:
                context_str = "Nenhum documento de políticas relevante foi encontrado no banco de dados."
    except Exception as e:
        print(f"Erro na busca vetorial: {e}")
        context_str = f"Erro ao acessar banco vetorial: {str(e)}"
        
    # Formular resposta com LLM baseado no contexto
    llm = get_llm()
    qa_prompt = ChatPromptTemplate.from_messages([
        ("system", (
            "Você é a secretária virtual do consultório Sorriso Saudável. "
            "Responda à pergunta de forma natural baseando-se estritamente nas regras e políticas "
            "fornecidas no contexto abaixo. Se a resposta não estiver no contexto, "
            "diga que não tem essa informação com segurança.\n\n"
            "Contexto de Políticas:\n{context}"
        )),
        ("human", "{question}")
    ])
    
    qa_chain = qa_prompt | llm
    response = qa_chain.invoke({
        "context": context_str,
        "question": question
    })
    
    return {
        **state,
        "context": context_str,
        "response": response.content,
        "source": "vector"
    }

# --- DEFINIR E COMPILAR O GRAFO ---
def build_agent():
    workflow = StateGraph(AgentState)
    
    # Adicionar nós
    workflow.add_node("router", router_node)
    workflow.add_node("sql_handler", sql_handler_node)
    workflow.add_node("vector_handler", vector_handler_node)
    
    # Ponto de entrada
    workflow.set_entry_point("router")
    
    # Função de decisão condicional
    def route_decision(state: AgentState):
        if state["route"] == "sql":
            return "sql_handler"
        else:
            return "vector_handler"
            
    # Adicionar arestas condicionais
    workflow.add_conditional_edges(
        "router",
        route_decision,
        {
            "sql_handler": "sql_handler",
            "vector_handler": "vector_handler"
        }
    )
    
    # Arestas finais
    workflow.add_edge("sql_handler", END)
    workflow.add_edge("vector_handler", END)
    
    return workflow.compile()

# Instanciar agente compilado
agent_executor = build_agent()

def run_agent(question: str) -> dict:
    initial_state = {
        "question": question,
        "route": None,
        "reasoning": None,
        "query": None,
        "query_result": None,
        "context": None,
        "response": None,
        "source": None
    }
    
    # Rodar o agente
    result_state = agent_executor.invoke(initial_state)
    return result_state
