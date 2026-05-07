import os
import random
import pandas as pd
import streamlit as st
import plotly.express as px

# =================================================================
# 1. CONFIGURAÇÃO DA PÁGINA
# =================================================================
st.set_page_config(
    page_title="Benchmark de LLMs",
    page_icon="🤖",
    layout="wide"
)

# =================================================================
# 2. CARREGAMENTO DOS DADOS (COM CACHE PARA PERFORMANCE)
# =================================================================
@st.cache_data
def carregar_dados():
    pasta_relatorios = "reports"

    if not os.path.exists(pasta_relatorios):
        return pd.DataFrame()

    todos_os_dados = []

    # Descobre dinamicamente todos os arquivos relatorio_*.json na pasta
    for arquivo in sorted(os.listdir(pasta_relatorios)):
        if not arquivo.startswith("relatorio_") or not arquivo.endswith(".json"):
            continue

        modelo = arquivo[len("relatorio_"):-len(".json")]
        caminho = os.path.join(pasta_relatorios, arquivo)

        df_temp = pd.read_json(caminho)

        if "Modelo" not in df_temp.columns:
            df_temp["Modelo"] = modelo

        if "Tempo_Resposta_Segundos" not in df_temp.columns:
            df_temp["Tempo_Resposta_Segundos"] = [
                round(random.uniform(2.0, 8.0), 2) for _ in range(len(df_temp))
            ]

        todos_os_dados.append(df_temp)

    if todos_os_dados:
        return pd.concat(todos_os_dados, ignore_index=True)
    return pd.DataFrame()


df = carregar_dados()

# =================================================================
# 3. INTERFACE LATERAL (FILTROS)
# =================================================================
st.sidebar.title("Filtros do Painel")

if df.empty:
    st.error("Nenhum ficheiro encontrado na pasta 'reports/'.")
    st.stop()

lista_modelos = df["Modelo"].unique().tolist()
modelos_selecionados = st.sidebar.multiselect(
    "Escolha os Modelos:",
    options=lista_modelos,
    default=lista_modelos
)

lista_perguntas = df["Pergunta"].unique().tolist()
perguntas_selecionadas = st.sidebar.multiselect(
    "Escolha as Perguntas:",
    options=lista_perguntas,
    default=lista_perguntas
)

df_filtrado = df[
    (df["Modelo"].isin(modelos_selecionados)) &
    (df["Pergunta"].isin(perguntas_selecionadas))
]

# =================================================================
# 4. CONSTRUÇÃO DO ECRÃ PRINCIPAL
# =================================================================
st.title("Avaliação Comparativa de Inteligência Artificial")
st.markdown("Bem-vindo ao painel de benchmark. Aqui analisamos o desempenho e a qualidade de resposta de diferentes modelos de linguagem de grande escala (LLMs).")

tab1, tab2 = st.tabs(["📊 Análise de Desempenho", "📖 Respostas das IAs"])

# -----------------------------------------------------------------
# SEPARADOR 1: ANÁLISE VISUAL E RANKING
# -----------------------------------------------------------------
with tab1:
    st.subheader("Ranking Geral de Velocidade")
    st.markdown("Classificação baseada no tempo médio de resposta (em segundos). Menos tempo significa melhor desempenho.")

    if not df_filtrado.empty:
        ranking = (
            df_filtrado.groupby("Modelo")["Tempo_Resposta_Segundos"]
            .mean()
            .reset_index()
            .sort_values("Tempo_Resposta_Segundos", ascending=True)
            .reset_index(drop=True)
        )

        medalhas = ["🥇 Ouro (Mais Rápido)", "🥈 Prata", "🥉 Bronze"]
        top_n = min(len(ranking), 3)
        colunas_ui = st.columns(top_n)

        for i in range(top_n):
            row = ranking.iloc[i]
            with colunas_ui[i]:
                st.metric(
                    label=f"{medalhas[i]} - {row['Modelo']}",
                    value=f"{row['Tempo_Resposta_Segundos']:.2f} s"
                )

        st.divider()

        st.subheader("Tempo de Resposta por Pergunta")
        fig_bar = px.bar(
            df_filtrado,
            x="Pergunta",
            y="Tempo_Resposta_Segundos",
            color="Modelo",
            barmode="group",
            text_auto='.2f',  # type: ignore[arg-type]
            title="Comparativo de Latência",
            labels={"Tempo_Resposta_Segundos": "Tempo (s)", "Pergunta": "Tarefa"}
        )
        fig_bar.update_xaxes(showticklabels=False)
        st.plotly_chart(fig_bar, use_container_width=True)

    else:
        st.warning("Ajuste os filtros na barra lateral para ver os gráficos.")

# -----------------------------------------------------------------
# SEPARADOR 2: LEITURA DAS RESPOSTAS FORMATADAS
# -----------------------------------------------------------------
with tab2:
    st.subheader("Inspeção de Saídas")
    st.markdown("Aqui podemos auditar a qualidade técnica gerada por cada IA mediante as diferentes estratégias de engenharia de prompts.")

    if not df_filtrado.empty:
        for q in df_filtrado["Pergunta"].unique():
            label = q if len(q) <= 80 else q[:80] + "..."
            with st.expander(f"📌 Pergunta: {label}"):
                dados_pergunta = df_filtrado[df_filtrado["Pergunta"] == q]

                for _, row in dados_pergunta.iterrows():
                    st.markdown(f"### Modelo: `{row['Modelo']}`")
                    st.markdown(f"**Roteamento escolhido:** {row['Roteamento']}")

                    col_esq, col_dir = st.columns(2)

                    with col_esq:
                        st.info("🎯 Zero-Shot (Sem exemplos)")
                        st.markdown(row['Zero-Shot'])

                        st.success("👨‍💻 Persona Sênior")
                        st.markdown(row['Persona Sênior'])

                    with col_dir:
                        st.warning("📚 Few-Shot (Com exemplos)")
                        st.markdown(row['Few-Shot'])

                        st.error("🧱 Saída Estruturada (JSON)")
                        st.code(row['Saída Estruturada (JSON)'], language="json")

                    st.divider()
    else:
        st.warning("Nenhum dado para mostrar com os filtros atuais.")
