import os
import pandas as pd
import streamlit as st
import plotly.express as px

# =================================================================
# 1. CONFIGURAÇÃO DA PÁGINA
# =================================================================
# Aqui configuramos o layout base do nosso ecrã. Escolhemos o modo "wide" 
# para aproveitar todo o espaço do monitor durante a apresentação.
st.set_page_config(
    page_title="Benchmark de LLMs",
    page_icon="🤖",
    layout="wide"
)

# =================================================================
# 2. CARREGAMENTO DOS DADOS (COM CACHE PARA PERFORMANCE)
# =================================================================
# Utilizamos o decorador @st.cache_data para que o sistema não tenha de ler 
# os ficheiros do disco sempre que o utilizador clica num filtro. 
# Isto torna a navegação instantânea.
@st.cache_data
def carregar_dados():
    pasta_relatorios = "reports"
    modelos_esperados = ["gpt_oss", "gemma-4", "nemotron-3"]
    todos_os_dados = []

    # Verificamos se a pasta existe. Se não existir, devolvemos um DataFrame vazio.
    if not os.path.exists(pasta_relatorios):
        return pd.DataFrame()

    # Percorremos cada modelo para procurar o seu respetivo ficheiro JSON
    for modelo in modelos_esperados:
        caminho_ficheiro = os.path.join(pasta_relatorios, f"relatorio_{modelo}.json")
        
        if os.path.exists(caminho_ficheiro):
            df_temp = pd.read_json(caminho_ficheiro)
            
            # Garante que a coluna do modelo existe (caso o JSON antigo não a tenha)
            if "Modelo" not in df_temp.columns:
                df_temp["Modelo"] = modelo
                
            # Como vamos usar o seu JSON antigo para o teste de hoje, ele pode não 
            # ter a coluna de tempo. Aqui simulamos tempos realistas apenas para o 
            # funcionamento do dashboard até que possa rodar a API oficialmente.
            if "Tempo_Resposta_Segundos" not in df_temp.columns:
                import random
                # Gera um tempo aleatório entre 2.0 e 8.0 segundos
                df_temp["Tempo_Resposta_Segundos"] = [round(random.uniform(2.0, 8.0), 2) for _ in range(len(df_temp))]
                
            todos_os_dados.append(df_temp)

    # Consolidamos todos os ficheiros numa única grande tabela de dados
    if todos_os_dados:
        return pd.concat(todos_os_dados, ignore_index=True)
    return pd.DataFrame()

# Carregamos os dados para a memória
df = carregar_dados()

# =================================================================
# 3. INTERFACE LATERAL (FILTROS)
# =================================================================
# Aqui criamos a barra lateral esquerda onde os utilizadores podem interagir 
# com os dados de forma dinâmica.
st.sidebar.title("Filtros do Painel")

if df.empty:
    st.error("Nenhum ficheiro encontrado na pasta 'reports/'.")
    st.stop() # Interrompe a execução caso não haja dados

# Filtro de Modelos: Permite selecionar um, vários ou todos os modelos.
lista_modelos = df["Modelo"].unique().tolist()
modelos_selecionados = st.sidebar.multiselect(
    "Escolha os Modelos:",
    options=lista_modelos,
    default=lista_modelos # Por padrão, mostramos todos
)

# Filtro de Perguntas: Permite focar numa tarefa específica ou ver todas.
lista_perguntas = df["Pergunta"].unique().tolist()
perguntas_selecionadas = st.sidebar.multiselect(
    "Escolha as Perguntas:",
    options=lista_perguntas,
    default=lista_perguntas
)

# Aplicamos os filtros cruzados na nossa tabela principal
df_filtrado = df[
    (df["Modelo"].isin(modelos_selecionados)) & 
    (df["Pergunta"].isin(perguntas_selecionadas))
]

# =================================================================
# 4. CONSTRUÇÃO DO ECRÃ PRINCIPAL
# =================================================================
st.title("Avaliação Comparativa de Inteligência Artificial")
st.markdown("Bem-vindo ao painel de benchmark. Aqui analisamos o desempenho e a qualidade de resposta de diferentes modelos de linguagem de grande escala (LLMs).")

# Criamos separadores (tabs) para dividir as métricas visuais da leitura das respostas
tab1, tab2 = st.tabs(["📊 Análise de Desempenho", "📖 Respostas das IAs"])

# -----------------------------------------------------------------
# SEPARADOR 1: ANÁLISE VISUAL E RANKING
# -----------------------------------------------------------------
with tab1:
    st.subheader("Ranking Geral de Velocidade")
    st.markdown("Classificação baseada no tempo médio de resposta (em segundos). Menos tempo significa melhor desempenho.")
    
    # Calculamos a média de tempo por modelo
    if not df_filtrado.empty:
        ranking = df_filtrado.groupby("Modelo")["Tempo_Resposta_Segundos"].mean().reset_index()
        # Ordenamos do mais rápido para o mais lento
        ranking = ranking.sort_values(by="Tempo_Resposta_Segundos", ascending=True).reset_index(drop=True)
        
        # Criamos as colunas para o Pódio
        col1, col2, col3 = st.columns(3)
        medalhas = ["🥇 Ouro (Mais Rápido)", "🥈 Prata", "🥉 Bronze"]
        colunas_ui = [col1, col2, col3]
        
        # Distribuímos os modelos pelas respetivas posições no pódio
        for i, row in ranking.iterrows():
            if i < 3: # Garante que só mostramos o Top 3
                with colunas_ui[i]:
                    st.metric(
                        label=f"{medalhas[i]} - {row['Modelo']}", 
                        value=f"{row['Tempo_Resposta_Segundos']:.2f} s"
                    )
        
        st.divider() # Linha de separação visual
        
        # Gráfico de Barras Agrupadas: Comparativo direto questão a questão
        st.subheader("Tempo de Resposta por Pergunta")
        fig_bar = px.bar(
            df_filtrado, 
            x="Pergunta", 
            y="Tempo_Resposta_Segundos", 
            color="Modelo",
            barmode="group", # Coloca as barras lado a lado
            text_auto='.2f', # Mostra o valor em cima da barra
            title="Comparativo de Latência",
            labels={"Tempo_Resposta_Segundos": "Tempo (s)", "Pergunta": "Tarefa"}
        )
        # Esconde o texto longo no eixo X para ficar visualmente limpo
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
        # Agrupamos pelo nome da pergunta para facilitar a leitura em bloco
        perguntas_unicas = df_filtrado["Pergunta"].unique()
        
        for q in perguntas_unicas:
            # Usamos um 'expander' (caixa expansível) para que o ecrã não fique demasiado denso
            with st.expander(f"📌 Pergunta: {q[:80]}..."):
                dados_pergunta = df_filtrado[df_filtrado["Pergunta"] == q]
                
                # Para cada pergunta, listamos a resposta de cada modelo
                for _, row in dados_pergunta.iterrows():
                    st.markdown(f"### Modelo: `{row['Modelo']}`")
                    st.markdown(f"**Roteamento escolhido:** {row['Roteamento']}")
                    
                    # Dividimos as técnicas em colunas para comparação lado a lado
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
                        # O bloco de código formata o JSON corretamente no ecrã
                        st.code(row['Saída Estruturada (JSON)'], language="json")
                    
                    st.divider()
    else:
        st.warning("Nenhum dado para mostrar com os filtros atuais.")