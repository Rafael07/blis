import os
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from sqlalchemy import text
from agent import run_agent, get_db_engine

app = FastAPI(
    title="Sorriso Saudável - API de Atendimento RAG",
    description="Backend FastAPI rodando o agente de RAG Híbrido baseado em LangGraph.",
    version="1.0.0"
)

# Adicionar CORS para permitir acesso do Streamlit
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Modelos Pydantic para validação
class ChatRequest(BaseModel):
    message: str = Field(..., min_length=1, max_length=1000, description="Pergunta enviada pelo usuário")
    session_id: str = Field(default="default_session", description="Identificador da sessão")

class ChatResponse(BaseModel):
    response: str = Field(..., description="Resposta natural do agente")
    source: str = Field(..., description="Origem da resposta: 'sql' ou 'vector'")
    metadata: dict = Field(..., description="Metadados da execução (SQL executado, etc.)")

# Endpoint do Chatbot
@app.post("/api/chat", response_model=ChatResponse)
async def chat(request: ChatRequest):
    try:
        agent_result = run_agent(request.message)
        
        # Estruturar metadados conforme a fonte da resposta
        metadata = {}
        if agent_result.get("source") == "sql":
            metadata["executed_sql"] = agent_result.get("query")
            metadata["sql_result"] = agent_result.get("query_result")
        elif agent_result.get("source") == "vector":
            metadata["context"] = agent_result.get("context")
            
        return ChatResponse(
            response=agent_result.get("response", "Não foi possível formular uma resposta."),
            source=agent_result.get("source", "unknown"),
            metadata=metadata
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Erro interno no agente: {str(e)}")

# Endpoint de Health Check (Integridade)
@app.get("/api/health")
async def health_check():
    try:
        # Tentar conectar ao banco de dados Postgres
        engine = get_db_engine()
        with engine.connect() as conn:
            conn.execute(text("SELECT 1;"))
        return {"status": "healthy", "database": "connected"}
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Serviço instável. Erro de banco de dados: {str(e)}"
        )
