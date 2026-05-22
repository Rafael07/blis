FROM python:3.13-slim

# Instalar dependências de sistema necessárias
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    libpq-dev \
    git \
    && rm -rf /var/lib/apt/lists/*

# Instalar o uv oficial para gerenciamento de pacotes
COPY --from=ghcr.io/astral-sh/uv:latest /uv /uvx /bin/

WORKDIR /app

# Instalar dependências de Python diretamente no ambiente global do container usando uv
RUN uv pip install --system \
    "dlt[postgres]" \
    dbt-postgres \
    sentence-transformers \
    psycopg2-binary \
    pandas \
    faker \
    pyarrow

# Definir variável para garantir que o dbt encontre as configurações locais
ENV DBT_PROFILES_DIR=/app

# Comando padrão executa o script de ingestão e modelagem
CMD ["python", "ingest.py"]
