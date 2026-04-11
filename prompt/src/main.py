import os
import json
import time
import argparse
import pandas as pd
from typing import List
from pydantic import BaseModel, Field
from openai import OpenAI
from dotenv import load_dotenv
from loguru import logger

# =================================================================
# 1. SETUP E CONFIGURAÇÕES DE AMBIENTE
# =================================================================
load_dotenv()

# Configuramos o arquivo onde os logs serão salvos.
# O Loguru já imprime no terminal por padrão, então aqui apenas adicionamos o destino em arquivo.
logger.add("logs/benchmark.log", format="{time:YYYY-MM-DD HH:mm:ss} | {level} | {message}", level="INFO", rotation="10 MB")

# Inicializamos o cliente da OpenAI apontando para a infraestrutura do OpenRouter
client = OpenAI(
    base_url="https://openrouter.ai/api/v1",
    api_key=os.getenv("OPENROUTER_API_KEY"),
)

# Mapeamento dos modelos. As chaves são os nomes fantasia e os valores são os endpoints reais.
MODELOS_DISPONIVEIS = {
    "gpt_oss": "openai/gpt-oss-120b:free",
    "arcee-ai": "arcee-ai/trinity-large-preview:free",
    "z-ai": "z-ai/glm-4.5-air:free"
}

# =================================================================
# 2. DEFINIÇÃO DE ESQUEMAS DE DADOS (Pydantic)
# =================================================================
class AnaliseTecnica(BaseModel):
    """Esquema para garantir saídas estruturadas e comparáveis nas respostas JSON"""
    topico: str = Field(description="O assunto principal da pergunta")
    resumo: str = Field(description="Resumo da explicação técnica")
    complexidade: str = Field(description="Nível: Básico, Intermediário ou Avançado")
    confianca: float = Field(description="Nível de confiança da resposta (0.0 a 1.0)")

# =================================================================
# 3. FUNÇÕES CORE DE COMUNICAÇÃO COM A IA
# =================================================================
def chamar_ai(system_prompt: str, user_prompt: str, modelo: str, tentativas=3) -> str:
    """Função base para realizar as chamadas via API com sistema de Retry (Tentativas)."""
    for tentativa in range(1, tentativas + 1):
        try:
            response = client.chat.completions.create(
                model=modelo,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt}
                ],
                temperature=0.1
            )
            return response.choices[0].message.content
            
        except Exception as e:
            msg_erro = str(e)
            # Se for a última tentativa, nós realmente registramos o erro e desistimos
            if tentativa == tentativas:
                logger.error(f"Falha definitiva no modelo {modelo} após {tentativas} tentativas: {msg_erro}")
                return f"Erro na chamada da API: {msg_erro}"
            
            # Se não for a última, avisamos no log, pausamos e tentamos de novo
            logger.warning(f"Servidor ocupado para o modelo {modelo}. Tentativa {tentativa}/{tentativas}. Aguardando 5 segundos para tentar novamente...")
            time.sleep(5) # Espera 5 segundos antes do próximo loop

# =================================================================
# 4. IMPLEMENTAÇÃO DAS ESTRATÉGIAS DE PROMPTING
# =================================================================
def roteador_de_prompt(pergunta: str, modelo: str) -> str:
    classificador_prompt = (
        "Você é um roteador de tráfego de dados. Classifique a entrada em: "
        "'SIMPLES' (definições rápidas) ou 'COMPLEXA' (arquitetura, código ou cálculos). "
        "Responda apenas com a palavra."
    )
    decisao = chamar_ai(classificador_prompt, pergunta, modelo).strip().upper()
    return "Complexa (Rota Especialista)" if "COMPLEXA" in decisao else "Simples (Rota Direta)"

def testar_zero_shot(pergunta: str, modelo: str) -> str:
    return chamar_ai("Você é um assistente útil e conciso.", pergunta, modelo)

def testar_few_shot(pergunta: str, modelo: str) -> str:
    contexto = (
        "Pergunta: O que é um CSV? Resposta: Arquivo de texto separado por vírgulas.\n"
        "Pergunta: O que é JSON? Resposta: Formato leve de troca de dados estruturados.\n"
    )
    return chamar_ai("Siga o padrão de respostas curtas dos exemplos.", f"{contexto}Pergunta: {pergunta}", modelo)

def testar_persona(pergunta: str, modelo: str) -> str:
    sys_prompt = "Você é um Engenheiro de Dados Sênior especialista em GCP e Python com foco em produção."
    return chamar_ai(sys_prompt, pergunta, modelo)

def testar_estruturado(pergunta: str, modelo: str) -> str:
    schema = AnaliseTecnica.model_json_schema()
    sys_prompt = f"Responda EXCLUSIVAMENTE em formato JSON seguindo este esquema: {json.dumps(schema)}"
    return chamar_ai(sys_prompt, pergunta, modelo)

# =================================================================
# 5. GERENCIAMENTO DE ARQUIVOS E EXPERIMENTAÇÃO
# =================================================================
def carregar_perguntas_json(caminho: str) -> List[str]:
    """Lemos o arquivo JSON para acessar as perguntas previamente salvas."""
    if not os.path.exists(caminho):
        raise FileNotFoundError(f"Arquivo de perguntas não encontrado: {caminho}")
    
    with open(caminho, 'r', encoding='utf-8') as f:
        dados = json.load(f)
    
    return [item['pergunta'] for item in dados]

def executar_experimentos_para_modelo(lista_perguntas: List[str], nome_fantasia: str, endpoint_modelo: str) -> pd.DataFrame:
    """Executa o pipeline completo de prompts para um modelo específico e retorna o DataFrame."""
    resultados = []
    
    logger.info(f"Iniciando testes com o modelo: {nome_fantasia} ({endpoint_modelo})")
    tempo_inicio_modelo = time.time()

    for idx, q in enumerate(lista_perguntas):
        logger.info(f"Processando pergunta {idx+1}/{len(lista_perguntas)} com {nome_fantasia}...")
        tempo_inicio_pergunta = time.time()
        
        # Execução das diferentes rotas de prompt
        rota = roteador_de_prompt(q, endpoint_modelo)
        z_shot = testar_zero_shot(q, endpoint_modelo)
        f_shot = testar_few_shot(q, endpoint_modelo)
        persona = testar_persona(q, endpoint_modelo)
        struct = testar_estruturado(q, endpoint_modelo)
        
        tempo_fim_pergunta = time.time()
        tempo_total_pergunta = round(tempo_fim_pergunta - tempo_inicio_pergunta, 2)
        
        logger.success(f"Pergunta {idx+1} concluída em {tempo_total_pergunta} segundos.")
        
        resultados.append({
            "Modelo": nome_fantasia,
            "Pergunta": q,
            "Tempo_Resposta_Segundos": tempo_total_pergunta,
            "Roteamento": rota,
            "Zero-Shot": z_shot,
            "Few-Shot": f_shot,
            "Persona Sênior": persona,
            "Saída Estruturada (JSON)": struct
        })

        # NOVA LINHA AQUI: Pausa inteligente para evitar estourar as 16 req/minuto
        logger.info("Pausa de 25 segundos para respeitar o limite da API (Rate Limit)...")
        time.sleep(25)

    tempo_fim_modelo = time.time()
    tempo_total_modelo = round(tempo_fim_modelo - tempo_inicio_modelo, 2)
    logger.info(f"Modelo {nome_fantasia} finalizou todas as perguntas em {tempo_total_modelo} segundos.")
    
    return pd.DataFrame(resultados)

# =================================================================
# 6. EXECUÇÃO PRINCIPAL E CONFIGURAÇÃO DA CLI
# =================================================================
if __name__ == "__main__":
    ARQUIVO_ENTRADA = "data/perguntas.json"

    # Configuramos os argumentos de linha de comando para o usuário selecionar quais modelos rodar
    parser = argparse.ArgumentParser(description="Pipeline de Benchmark de LLMs e Engenharia de Prompts")
    parser.add_argument("--gpt_oss", action="store_true", help="Rodar os testes com o GPT OSS")
    parser.add_argument("--arcee-ai", action="store_true", help="Rodar os testes com o arcee-ai")
    parser.add_argument("--z-ai", action="store_true", help="Rodar os testes com o z-ai")
    parser.add_argument("--all", action="store_true", help="Rodar os testes com todos os modelos disponíveis")
    args = parser.parse_args()

    # Filtramos os modelos que foram ativados na execução via terminal
    modelos_para_processar = {}
    if args.all:
        modelos_para_processar = MODELOS_DISPONIVEIS
    else:
        if args.gpt_oss: modelos_para_processar["gpt_oss"] = MODELOS_DISPONIVEIS["gpt_oss"]
        if args.arcee_ai: modelos_para_processar["arcee-ai"] = MODELOS_DISPONIVEIS["arcee-ai"]
        if args.z_ai: modelos_para_processar["z-ai"] = MODELOS_DISPONIVEIS["z-ai"]
        
    # Tratamento caso o script seja rodado sem nenhum parâmetro especificado
    if not modelos_para_processar:
        logger.warning("Nenhum modelo foi especificado. Por padrão, o teste rodará apenas com o 'arcee-ai'.")
        modelos_para_processar = {"arcee-ai": MODELOS_DISPONIVEIS["arcee-ai"]}

    try:
        # 1. Garante que a pasta 'reports' exista na raiz do projeto
        os.makedirs("reports", exist_ok=True)
        
        perguntas = carregar_perguntas_json(ARQUIVO_ENTRADA)
        
        # Iteramos sobre a seleção de modelos definidos pelo usuário
        for nome_fantasia, endpoint in modelos_para_processar.items():
            df_resultados = executar_experimentos_para_modelo(perguntas, nome_fantasia, endpoint)
            
            # Exportamos os resultados para um arquivo JSON próprio de cada modelo
            arquivo_saida = f"reports/relatorio_{nome_fantasia}.json"
            df_resultados.to_json(arquivo_saida, orient="records", force_ascii=False, indent=4)
            logger.success(f"Relatório gerado com sucesso: {arquivo_saida}\n")
            
    except Exception as e:
        logger.critical(f"A execução foi interrompida devido a um erro inesperado: {e}")