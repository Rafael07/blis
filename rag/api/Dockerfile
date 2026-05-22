FROM python:3.13-slim

# Instalar dependências de sistema
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    libpq-dev \
    && rm -rf /var/lib/apt/lists/*

# Instalar o uv oficial para gerenciamento de pacotes
COPY --from=ghcr.io/astral-sh/uv:latest /uv /uvx /bin/

WORKDIR /app

# Instalar pacotes necessários diretamente no sistema usando uv
RUN uv pip install --system \
    fastapi \
    uvicorn \
    pydantic \
    langgraph \
    langchain-core \
    langchain-openai \
    sqlalchemy \
    psycopg2-binary \
    sentence-transformers

# Comando para iniciar a API
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]
