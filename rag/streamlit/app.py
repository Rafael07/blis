import streamlit as st
import pandas as pd
import requests
import os
from sqlalchemy import create_engine, text
import plotly.express as px
import plotly.graph_objects as go

# Configuração da página do Streamlit
st.set_page_config(
    page_title="Sorriso Saudável - Painel de BI & Chat",
    page_icon="🦷",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Estilização CSS customizada para visual premium
st.markdown("""
<style>
    /* Estilo para cartões de métricas */
    .metric-card {
        background-color: #f8f9fa;
        border-radius: 10px;
        padding: 20px;
        box-shadow: 0 4px 6px rgba(0,0,0,0.05);
        border-left: 5px solid #007bff;
        margin-bottom: 20px;
    }
    .dark .metric-card {
        background-color: #1e2130;
        border-left: 5px solid #17a2b8;
    }
    .metric-title {
        font-size: 0.9rem;
        color: #6c757d;
        text-transform: uppercase;
        font-weight: bold;
    }
    .metric-value {
        font-size: 1.8rem;
        font-weight: 700;
        color: #212529;
    }
    .dark .metric-value {
        color: #f8f9fa;
    }
    /* Simulação de WhatsApp */
    .chat-bubble {
        padding: 10px 15px;
        border-radius: 15px;
        margin-bottom: 10px;
        max-width: 75%;
    }
    .chat-user {
        background-color: #dcf8c6;
        color: #000;
        align-self: flex-end;
        margin-left: auto;
    }
    .chat-agent {
        background-color: #f1f0f0;
        color: #000;
        align-self: flex-start;
    }
    .dark .chat-agent {
        background-color: #2b2c3d;
        color: #fff;
    }
</style>
""", unsafe_allow_html=True)

# --- CONEXÃO BANCO E API ---
def get_db_connection():
    pg_db = os.getenv("POSTGRES_DB", "dental_clinic")
    pg_user = os.getenv("POSTGRES_USER", "postgres")
    pg_password = os.getenv("POSTGRES_PASSWORD", "postgres_secure_pass")
    pg_host = os.getenv("POSTGRES_HOST", "db")
    pg_port = os.getenv("POSTGRES_PORT", "5432")
    db_url = f"postgresql://{pg_user}:{pg_password}@{pg_host}:{pg_port}/{pg_db}"
    return create_engine(db_url)

@st.cache_data(ttl=10)
def load_data():
    engine = get_db_connection()
    # Ler tabelas analíticas geradas pelo dbt
    query_app = text("SELECT * FROM analytics.fact_appointments")
    query_pat = text("SELECT * FROM analytics.dim_patients")
    with engine.connect() as conn:
        df_app = pd.read_sql(query_app, conn)
        df_pat = pd.read_sql(query_pat, conn)
    return df_app, df_pat

def send_chat_message(message: str):
    api_host = os.getenv("API_HOST", "api")
    api_port = os.getenv("API_PORT", "8000")
    url = f"http://{api_host}:{api_port}/api/chat"
    try:
        response = requests.post(url, json={"message": message}, timeout=15)
        if response.status_code == 200:
            return response.json()
        else:
            return {
                "response": f"Erro na API backend (Código {response.status_code}): {response.text}",
                "source": "error",
                "metadata": {}
            }
    except Exception as e:
        return {
            "response": f"Falha na comunicação com o servidor de IA: {str(e)}",
            "source": "error",
            "metadata": {}
        }

# --- FUNÇÕES DE MÁSCARA PII (LGPD/Segurança) ---
def mask_phone(phone):
    if not phone:
        return ""
    clean = "".join(filter(str.isdigit, phone))
    # Exemplo: +55 11 99999-9999 -> (11) 9****-9999
    if len(clean) >= 10:
        return f"({clean[-11:-9]}) 9****-{clean[-4:]}"
    return phone

def mask_email(email):
    if not email or "@" not in email:
        return ""
    parts = email.split("@")
    name = parts[0]
    domain = parts[1]
    if len(name) > 2:
        masked_name = name[0] + "***" + name[-1]
    else:
        masked_name = name[0] + "***"
    return f"{masked_name}@{domain}"

# --- BARRA LATERAL ---
with st.sidebar:
    st.image("https://img.icons8.com/plasticine/100/tooth.png", width=80)
    st.title("Sorriso Saudável")
    st.write("Sistema Integrado de BI & Assistente Virtual de Atendimento Odontológico.")
    st.markdown("---")
    st.write("📊 **Tecnologias Utilizadas**:")
    st.markdown("""
    - **Banco**: PostgreSQL + pgvector
    - **Pipeline**: dlt & dbt-core
    - **Backend**: FastAPI + LangGraph
    - **Frontend**: Streamlit + Plotly
    """)
    st.markdown("---")
    if st.button("🔄 Recarregar Dados", use_container_width=True):
        st.cache_data.clear()
        st.rerun()

# --- HEADER PRINCIPAL ---
st.title("🦷 Clínica Odontológica Sorriso Saudável")
st.write("Painel de Insights Gerenciais e Chatbot de Triagem WhatsApp.")

# Tentar carregar dados do banco
try:
    df_app, df_pat = load_data()
    db_initialized = True
except Exception as e:
    db_initialized = False
    db_error = str(e)

# Criar abas principais
tab_bi, tab_chat = st.tabs(["📊 Dashboard de BI (Visão Gestor)", "💬 Simulador de Atendimento (Visão Secretária)"])

# --- TAB 1: DASHBOARD DE BI ---
with tab_bi:
    if not db_initialized:
        st.warning("⚠️ O banco de dados analítico ainda não está pronto.")
        st.info("Isso acontece porque o container `elt` executa a ingestão e modelagem de dados no início da stack. Aguarde alguns instantes e atualize a página.")
        st.code(f"Erro reportado: {db_error}", language="text")
    else:
        # Calcular Métricas
        # Total de consultas
        total_appointments = len(df_app)
        
        # Consultas por status
        completed_apps = df_app[df_app['status'] == 'completed']
        scheduled_apps = df_app[df_app['status'] == 'scheduled']
        cancelled_apps = df_app[df_app['status'] == 'cancelled']
        
        # Faturamento realizado (concluído) e projetado (agendado)
        faturamento_realizado = completed_apps['price'].sum()
        faturamento_projetado = scheduled_apps['price'].sum() + faturamento_realizado
        
        # Ticket médio de consultas (concluídas e agendadas)
        non_cancelled_apps = df_app[df_app['status'] != 'cancelled']
        ticket_medio = non_cancelled_apps['price'].mean() if len(non_cancelled_apps) > 0 else 0
        
        # Taxa de cancelamento
        taxa_cancelamento = (len(cancelled_apps) / total_appointments * 100) if total_appointments > 0 else 0
        
        # Layout de métricas (Cards)
        m_col1, m_col2, m_col3, m_col4, m_col5 = st.columns(5)
        
        with m_col1:
            st.markdown(f"""
            <div class="metric-card" style="border-left-color: #28a745;">
                <div class="metric-title">Faturamento Realizado</div>
                <div class="metric-value">R$ {faturamento_realizado:,.2f}</div>
            </div>
            """, unsafe_allow_html=True)
            
        with m_col2:
            st.markdown(f"""
            <div class="metric-card" style="border-left-color: #17a2b8;">
                <div class="metric-title">Faturamento Projetado</div>
                <div class="metric-value">R$ {faturamento_projetado:,.2f}</div>
            </div>
            """, unsafe_allow_html=True)
            
        with m_col3:
            st.markdown(f"""
            <div class="metric-card" style="border-left-color: #007bff;">
                <div class="metric-title">Consultas Totais</div>
                <div class="metric-value">{total_appointments}</div>
            </div>
            """, unsafe_allow_html=True)
            
        with m_col4:
            st.markdown(f"""
            <div class="metric-card" style="border-left-color: #ffc107;">
                <div class="metric-title">Ticket Médio</div>
                <div class="metric-value">R$ {ticket_medio:,.2f}</div>
            </div>
            """, unsafe_allow_html=True)
            
        with m_col5:
            st.markdown(f"""
            <div class="metric-card" style="border-left-color: #dc3545;">
                <div class="metric-title">Taxa de Cancelamento</div>
                <div class="metric-value">{taxa_cancelamento:.1f}%</div>
            </div>
            """, unsafe_allow_html=True)
            
        # Linha de Gráficos
        g_col1, g_col2 = st.columns(2)
        
        with g_col1:
            st.subheader("Distribuição de Agendamentos")
            status_counts = df_app['status'].value_counts().reset_index()
            status_counts.columns = ['Status', 'Quantidade']
            # Traduzir status para exibição amigável
            status_map = {'completed': 'Concluído', 'scheduled': 'Agendado', 'cancelled': 'Cancelado'}
            status_counts['Status'] = status_counts['Status'].map(status_map)
            
            fig_pie = px.pie(
                status_counts, 
                values='Quantidade', 
                names='Status', 
                hole=0.4,
                color='Status',
                color_discrete_map={'Concluído': '#28a745', 'Agendado': '#17a2b8', 'Cancelado': '#dc3545'}
            )
            fig_pie.update_layout(margin=dict(t=20, b=20, l=20, r=20), height=300)
            st.plotly_chart(fig_pie, use_container_width=True)
            
        with g_col2:
            st.subheader("Faturamento por Tipo de Tratamento")
            treatment_rev = df_app[df_app['status'] != 'cancelled'].groupby('treatment')['price'].sum().reset_index()
            treatment_rev = treatment_rev.sort_values(by='price', ascending=True)
            
            fig_bar = px.bar(
                treatment_rev,
                x='price',
                y='treatment',
                orientation='h',
                labels={'price': 'Faturamento (R$)', 'treatment': 'Tratamento'},
                color='price',
                color_continuous_scale=px.colors.sequential.Tealgrn
            )
            fig_bar.update_layout(margin=dict(t=20, b=20, l=20, r=20), height=300, coloraxis_showscale=False)
            st.plotly_chart(fig_bar, use_container_width=True)
            
        # Evolução do Faturamento no tempo
        st.subheader("Evolução Temporal de Agendamentos")
        # Agrupar por data (dia)
        df_app['day'] = pd.to_datetime(df_app['appointment_time']).dt.date
        temporal_data = df_app.groupby(['day', 'status'])['price'].sum().reset_index()
        temporal_data['status'] = temporal_data['status'].map(status_map)
        
        fig_line = px.line(
            temporal_data,
            x='day',
            y='price',
            color='status',
            labels={'day': 'Data', 'price': 'Faturamento Diário (R$)', 'status': 'Status'},
            color_discrete_map={'Concluído': '#28a745', 'Agendado': '#17a2b8', 'Cancelado': '#dc3545'}
        )
        fig_line.update_layout(margin=dict(t=20, b=20, l=20, r=20), height=300)
        st.plotly_chart(fig_line, use_container_width=True)
        
        # Seção de Pacientes (PII Masking aplicado para conformidade de dados)
        st.subheader("👥 Cadastro de Pacientes (Dados Anonimizados / LGPD)")
        
        # Copiar dataframe de pacientes para aplicar máscara
        df_pat_masked = df_pat.copy()
        df_pat_masked['phone'] = df_pat_masked['phone'].apply(mask_phone)
        df_pat_masked['email'] = df_pat_masked['email'].apply(mask_email)
        
        # Renomear colunas
        df_pat_masked.columns = ['ID do Paciente', 'Nome', 'Telefone', 'E-mail', 'Data de Nascimento', 'Idade', 'Data de Cadastro']
        st.dataframe(df_pat_masked, use_container_width=True, hide_index=True)

# --- TAB 2: SIMULADOR DE CHAT WHATSAPP ---
with tab_chat:
    st.subheader("💬 Canal de Atendimento - Simulador WhatsApp")
    st.write("Esta tela simula o recebimento de mensagens no WhatsApp do consultório. A IA atua na triagem e roteamento de forma autônoma.")

    # Inicializar chat na sessão
    if "messages" not in st.session_state:
        st.session_state.messages = [
            {
                "role": "assistant",
                "content": "Olá! Sou a assistente virtual da Sorriso Saudável. Como posso ajudar você hoje?",
                "source": "welcome",
                "metadata": {}
            }
        ]

    # Exibir histórico de chat
    for msg in st.session_state.messages:
        with st.chat_message(msg["role"]):
            st.markdown(msg["content"])
            
            # Se houver log de decisão e não for a mensagem de boas-vindas
            if msg["source"] in ["sql", "vector"]:
                icon = "🗄️ SQL" if msg["source"] == "sql" else "📄 Vetor"
                with st.expander(f"🔍 Decisão da IA: Resposta via {icon}", expanded=False):
                    st.write(f"**Fonte de Roteamento**: `{msg['source']}`")
                    
                    if msg["source"] == "sql" and "executed_sql" in msg["metadata"]:
                        st.markdown("**Query SQL Executada:**")
                        st.code(msg["metadata"]["executed_sql"], language="sql")
                        if "sql_result" in msg["metadata"]:
                            st.markdown("**Dados Retornados:**")
                            st.text(msg["metadata"]["sql_result"])
                            
                    elif msg["source"] == "vector" and "context" in msg["metadata"]:
                        st.markdown("**Contexto Semântico Recuperado (pgvector):**")
                        st.text(msg["metadata"]["context"])

    # Entrada do usuário
    if prompt := st.chat_input("Digite sua pergunta (ex: 'Qual a política de cancelamento?' ou 'Qual o faturamento total?')"):
        # Adicionar mensagem do usuário
        st.session_state.messages.append({"role": "user", "content": prompt, "source": "user", "metadata": {}})
        with st.chat_message("user"):
            st.markdown(prompt)
            
        # Buscar resposta
        with st.chat_message("assistant"):
            with st.spinner("Pensando..."):
                response_data = send_chat_message(prompt)
                
            st.markdown(response_data["response"])
            
            # Adicionar resposta à sessão
            st.session_state.messages.append({
                "role": "assistant",
                "content": response_data["response"],
                "source": response_data["source"],
                "metadata": response_data["metadata"]
            })
            
            # Exibir log de decisão da resposta atual
            if response_data["source"] in ["sql", "vector"]:
                icon = "🗄️ SQL" if response_data["source"] == "sql" else "📄 Vetor"
                with st.expander(f"🔍 Decisão da IA: Resposta via {icon}", expanded=True):
                    st.write(f"**Fonte de Roteamento**: `{response_data['source']}`")
                    if response_data["source"] == "sql" and "executed_sql" in response_data["metadata"]:
                        st.markdown("**Query SQL Executada:**")
                        st.code(response_data["metadata"]["executed_sql"], language="sql")
                        if "sql_result" in response_data["metadata"]:
                            st.markdown("**Dados Retornados:**")
                            st.text(response_data["metadata"]["sql_result"])
                    elif response_data["source"] == "vector" and "context" in response_data["metadata"]:
                        st.markdown("**Contexto Semântico Recuperado (pgvector):**")
                        st.text(response_data["metadata"]["context"])
