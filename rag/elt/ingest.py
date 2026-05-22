import os
import sys
import subprocess
import psycopg2
import pandas as pd
from sentence_transformers import SentenceTransformer

# Adicionar o diretório raiz ao path para poder importar generate_mock_data
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))
from data.generate_mock_data import generate_data

def run_dlt_pipeline(db_url):
    print("Iniciando ingestão com dlt...")
    import dlt

    # Configurar credenciais do dlt temporariamente nas variáveis de ambiente
    os.environ["DESTINATION__POSTGRES__CREDENTIALS"] = db_url

    # Ler dados gerados do diretório /data/raw
    df_patients = pd.read_csv('/data/raw/patients.csv')
    df_appointments = pd.read_csv('/data/raw/appointments.csv')

    # Configurar pipeline do dlt
    pipeline = dlt.pipeline(
        pipeline_name="dental_ingestion",
        destination="postgres",
        dataset_name="raw"
    )

    # Executar a ingestão (modo replace para resetar a cada run)
    info_p = pipeline.run(df_patients, table_name="patients", write_disposition="replace")
    print("Pacientes carregados no dlt:", info_p)

    info_a = pipeline.run(df_appointments, table_name="appointments", write_disposition="replace")
    print("Agendamentos carregados no dlt:", info_a)

def run_dbt():
    print("Iniciando modelagem com dbt...")
    
    # Executar dbt run
    run_res = subprocess.run(
        ["dbt", "run", "--profiles-dir", "/app", "--project-dir", "/app"],
        capture_output=True, text=True
    )
    print(run_res.stdout)
    if run_res.returncode != 0:
        print("Erro no dbt run:")
        print(run_res.stderr)
        sys.exit(1)
        
    # Executar dbt test
    test_res = subprocess.run(
        ["dbt", "test", "--profiles-dir", "/app", "--project-dir", "/app"],
        capture_output=True, text=True
    )
    print(test_res.stdout)
    if test_res.returncode != 0:
        print("Erro no dbt test:")
        print(test_res.stderr)
        sys.exit(1)
    
    print("Modelagem dbt concluída com sucesso e todos os testes passaram!")

def load_policies_embeddings(conn_params):
    print("Iniciando indexação vetorial das políticas da clínica...")
    
    # Conectar ao banco e garantir extensão e tabela
    conn = psycopg2.connect(**conn_params)
    cur = conn.cursor()
    
    cur.execute("CREATE EXTENSION IF NOT EXISTS vector;")
    cur.execute("CREATE SCHEMA IF NOT EXISTS analytics;")
    cur.execute("""
        CREATE TABLE IF NOT EXISTS analytics.clinic_policies (
            id SERIAL PRIMARY KEY,
            category VARCHAR(50) NOT NULL,
            title VARCHAR(150) NOT NULL,
            content TEXT NOT NULL,
            embedding vector(384)
        );
    """)
    # Limpar políticas antigas para evitar duplicidade
    cur.execute("TRUNCATE TABLE analytics.clinic_policies;")
    conn.commit()

    # Ler o arquivo de políticas
    policies_path = '/data/raw/policies.txt'
    if not os.path.exists(policies_path):
        print(f"Erro: Arquivo {policies_path} não encontrado!")
        sys.exit(1)
        
    with open(policies_path, 'r', encoding='utf-8') as f:
        text = f.read()

    # Separar em seções (começando com ##)
    sections = text.split('\n## ')
    # A primeira parte costuma ser o título principal, descartamos ou processamos
    intro = sections[0]
    sections = sections[1:]

    # Carregar modelo local de embeddings
    print("Carregando modelo sentence-transformers/all-MiniLM-L6-v2...")
    model = SentenceTransformer('sentence-transformers/all-MiniLM-L6-v2')

    for section in sections:
        lines = section.strip().split('\n')
        title_line = lines[0] # ex: "1. Regras de Agendamento, Reagendamento e Cancelamento"
        content = '\n'.join(lines[1:]).strip()
        
        # Mapear uma categoria simples a partir do título
        title_lower = title_line.lower()
        if 'cancelamento' in title_lower or 'atraso' in title_lower:
            category = 'agendamento_e_regras'
        elif 'funcionamento' in title_lower:
            category = 'funcionamento'
        elif 'pagamento' in title_lower or 'parcelamento' in title_lower:
            category = 'pagamento'
        elif 'convenio' in title_lower or 'plano' in title_lower:
            category = 'convenios'
        elif 'procedimento' in title_lower or 'valor' in title_lower:
            category = 'procedimentos'
        else:
            category = 'geral'

        full_title = f"## {title_line}"
        full_content = f"{full_title}\n{content}"
        
        # Geração do embedding
        embedding = model.encode(full_content).tolist()
        
        # Inserção no banco
        cur.execute("""
            INSERT INTO analytics.clinic_policies (category, title, content, embedding)
            VALUES (%s, %s, %s, %s);
        """, (category, full_title, full_content, embedding))
        
    conn.commit()
    cur.close()
    conn.close()
    print("Indexação vetorial das políticas concluída com sucesso!")

def main():
    # Coletar variáveis de ambiente
    pg_db = os.getenv("POSTGRES_DB", "dental_clinic")
    pg_user = os.getenv("POSTGRES_USER", "postgres")
    pg_password = os.getenv("POSTGRES_PASSWORD", "postgres_secure_pass")
    pg_host = os.getenv("POSTGRES_HOST", "db")
    pg_port = os.getenv("POSTGRES_PORT", "5432")

    db_url = f"postgresql://{pg_user}:{pg_password}@{pg_host}:{pg_port}/{pg_db}"
    conn_params = {
        "dbname": pg_db,
        "user": pg_user,
        "password": pg_password,
        "host": pg_host,
        "port": pg_port
    }

    # 1. Gerar os dados mockados via faker e pandas
    print("Gerando dados fictícios...")
    generate_data()

    # 2. Ingerir dados brutos (raw) usando dlt
    run_dlt_pipeline(db_url)

    # 3. Modelar os dados (raw -> analytics) usando dbt
    run_dbt()

    # 4. Carregar FAQs, gerar embeddings locais e salvar com pgvector
    load_policies_embeddings(conn_params)
    
    print("TODO O PIPELINE DE ELT & MODELAGEM CONCLUÍDO COM SUCESSO!")

if __name__ == '__main__':
    main()
