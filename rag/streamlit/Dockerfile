FROM python:3.13-slim

# Instalar dependências de sistema
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    libpq-dev \
    && rm -rf /var/lib/apt/lists/*

# Instalar o uv oficial para gerenciamento de pacotes
COPY --from=ghcr.io/astral-sh/uv:latest /uv /uvx /bin/

WORKDIR /app

# Instalar dependências de Python diretamente no ambiente global do container usando uv
RUN uv pip install --system \
    streamlit \
    pandas \
    plotly \
    requests \
    sqlalchemy \
    psycopg2-binary

# Comando para iniciar o Streamlit
CMD ["streamlit", "run", "app.py", "--server.port=8501", "--server.address=0.0.0.0"]
