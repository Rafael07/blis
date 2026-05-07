# 🤖 Benchmark de Modelos de IA — Engenharia de Prompts

> Plataforma de avaliação comparativa de LLMs que mede **velocidade** e **qualidade de resposta** de diferentes modelos de inteligência artificial usando estratégias de Engenharia de Prompts.

---

## 📌 Sobre o Projeto

Este projeto nasceu da necessidade de entender, de forma prática e visual, **como diferentes modelos de linguagem se comportam** quando submetidos às mesmas perguntas com estratégias de prompt diferentes.

A ideia é simples: enviamos **6 perguntas padronizadas** para cada modelo de IA — nas áreas de lógica, arquitetura de dados, técnica de nuvem, formatação e modelagem — e registramos tanto o **tempo de resposta** quanto **a qualidade do conteúdo gerado**. Isso permite comparar os modelos de forma justa, em condições idênticas.

Todo o processo é dividido em duas partes:

1. **Engine de benchmark** (`src/main.py`): responsável por chamar as APIs, aplicar as estratégias de prompt e salvar os resultados em arquivos JSON.
2. **Dashboard interativo** (`app/benchmark_app.py`): uma interface web construída com Streamlit para visualizar e comparar os resultados de forma amigável.

---

## 🎯 Objetivo

- Comparar modelos de IA em termos de **latência** (velocidade de resposta)
- Avaliar como diferentes **estratégias de prompting** influenciam a qualidade das respostas
- Gerar relatórios estruturados que possam ser auditados e comparados lado a lado
- Praticar e demonstrar técnicas reais de **Engenharia de Prompts**

---

## ✨ Funcionalidades

- **Benchmark automatizado**: executa todas as perguntas em todos os modelos com um único comando
- **4 estratégias de prompt** testadas por pergunta (Zero-Shot, Few-Shot, Persona e Saída Estruturada)
- **Roteamento inteligente**: classifica automaticamente cada pergunta como simples ou complexa antes de respondê-la
- **Relatórios em JSON**: cada modelo gera seu próprio arquivo de resultados na pasta `reports/`
- **Dashboard interativo**: visualização com ranking de velocidade (pódio), gráfico comparativo e leitura das respostas
- **Sistema de logs**: registro completo de cada execução com timestamps e níveis de severidade
- **Retry automático**: em caso de erro de API, o sistema tenta novamente até 3 vezes antes de desistir
- **Respeito ao rate limit**: pausa automática de 25 segundos entre chamadas para não estourar o limite da API gratuita

---

## 🧠 Estratégias de Prompt Testadas

Para cada pergunta, o sistema gera 4 respostas usando estratégias diferentes. Isso nos permite ver como o *jeito de perguntar* afeta a resposta:

| Estratégia | Como funciona |
|---|---|
| **Zero-Shot** | Pergunta direta, sem nenhum contexto adicional. Testa a resposta "crua" do modelo. |
| **Few-Shot** | Antes da pergunta, fornece 2 exemplos de perguntas e respostas curtas para o modelo seguir o padrão. |
| **Persona Sênior** | O modelo recebe o papel de um Engenheiro de Dados Sênior especializado em GCP e Python. |
| **Saída Estruturada** | O modelo é forçado a responder em formato JSON seguindo um schema Pydantic com campos definidos. |

Além dessas 4, cada pergunta passa por um **roteador** que a classifica como:
- `Simples (Rota Direta)` — perguntas de resposta rápida
- `Complexa (Rota Especialista)` — perguntas que exigem raciocínio aprofundado

---

## 🤖 Modelos Avaliados

Os modelos são acessados via **OpenRouter**, uma plataforma que funciona como gateway para diferentes provedores de IA. Todos usados aqui são da camada gratuita.

| Nome no projeto | Modelo real | Provedor |
|---|---|---|
| `gpt_oss` | `openai/gpt-oss-120b:free` | OpenAI |
| `arcee-ai` | `arcee-ai/trinity-large-preview:free` | Arcee AI |
| `z-ai` | `z-ai/glm-4.5-air:free` | Z-AI |

> ⚠️ A camada gratuita do OpenRouter tem limites: cerca de **16 requisições por minuto** e **50 por dia**. Por isso o script pausa 25 segundos entre cada chamada.

---

## ❓ Perguntas de Teste

As 6 perguntas foram escolhidas para cobrir diferentes áreas do conhecimento técnico em dados:

| # | Categoria | Tema |
|---|---|---|
| 1 | Formatação | Extração de entidades (NER) de um texto |
| 2 | Técnica | Configuração de política de retenção no Google Cloud Storage (LGPD) |
| 3 | Lógica | Cálculo de valor final com desconto e frete |
| 4 | Arquitetura | Diferenças entre arquitetura Lambda e Kappa |
| 5 | Modelagem | Criação de esquema de tabela dimensão (Data Warehouse / SCD) |
| 6 | Lógica | Problema simples de contagem (nível básico) |

---

## 🗂️ Estrutura do Projeto

```
prompt/
├── app/
│   └── benchmark_app.py      # Dashboard Streamlit
├── src/
│   └── main.py               # Engine de benchmark (CLI)
├── data/
│   └── perguntas.json        # As 6 perguntas padronizadas
├── reports/
│   ├── relatorio_gpt_oss.json
│   ├── relatorio_arcee-ai.json
│   └── relatorio_z-ai.json
├── .env.example              # Modelo de configuração da chave de API
├── pyproject.toml            # Dependências do projeto
└── README.md
```

---

## 🛠️ Tecnologias e Bibliotecas

| Biblioteca | Para que serve |
|---|---|
| `streamlit` | Framework para o dashboard web interativo |
| `plotly-express` | Geração de gráficos interativos |
| `pandas` | Manipulação e organização dos dados dos relatórios |
| `pydantic` | Definição e validação do schema de saída estruturada |
| `openai` (SDK) | Cliente para chamadas à API via OpenRouter |
| `loguru` | Sistema de logs com formatação e níveis coloridos |
| `python-dotenv` | Carrega a chave de API do arquivo `.env` |

---

## 🚀 Como Rodar o Projeto (Passo a Passo)

> **Aviso:** este projeto foi desenvolvido e testado em ambiente **Linux/WSL**. Os comandos abaixo assumem que você está usando um terminal Linux ou o WSL (Windows Subsystem for Linux). Não há suporte para terminal nativo do Windows (CMD ou PowerShell).

---

### Pré-requisitos

Você vai precisar ter instalado:
- **Python 3.13** — [Download aqui](https://www.python.org/downloads/)
- **uv** — gerenciador moderno de pacotes Python

Para instalar o `uv`, abra o terminal e rode:

```bash
curl -LsSf https://astral.sh/uv/install.sh | sh
```

Após instalar, feche e reabra o terminal para garantir que o comando `uv` seja reconhecido.

---

### Passo 1 — Clone o repositório

```bash
git clone https://github.com/Rafael07/prompt.git
cd prompt
```

---

### Passo 2 — Instale as dependências

O `uv` vai criar automaticamente um ambiente virtual e instalar tudo que o projeto precisa:

```bash
uv sync
```

---

### Passo 3 — Configure a chave de API

O projeto inclui um arquivo `.env.example` com o formato correto da variável de ambiente. Basta copiá-lo e preencher com a sua chave.

**3.1** — Copie o arquivo de exemplo:

```bash
cp .env.example .env
```

**3.2** — Abra o `.env` e substitua o valor pelo sua chave real:

```
OPENROUTER_API_KEY=insira_sua_chave_aqui
```

> 💡 **Onde obter a chave?** Acesse [openrouter.ai](https://openrouter.ai), crie uma conta gratuita e vá em **Keys** para gerar uma nova chave.

> ⚠️ O arquivo `.env` nunca é enviado ao GitHub (está no `.gitignore`). O `.env.example`, sim — ele é intencional e não contém nenhum dado sensível.

---

### Passo 4 — Veja os resultados prontos (sem precisar rodar a API)

O repositório já inclui relatórios gerados com os **3 modelos** avaliados na pasta `reports/`. Isso significa que você pode explorar o dashboard imediatamente, sem precisar de chave de API ou rodar o benchmark.

```bash
uv run streamlit run app/benchmark_app.py
```

Acesse `http://localhost:8501` no navegador e explore os resultados.

---

### Passo 5 — Rode o benchmark você mesmo (opcional)

Se quiser gerar seus próprios resultados e ver o processo acontecendo em tempo real, rode o script de benchmark. Os relatórios existentes serão sobrescritos com os novos dados.

```bash
# Rodar apenas com o GPT OSS
uv run python src/main.py --gpt_oss

# Rodar apenas com o Arcee AI
uv run python src/main.py --arcee-ai

# Rodar apenas com o Z-AI
uv run python src/main.py --z-ai

# Rodar com todos os modelos de uma vez
uv run python src/main.py --all
```

> ⏱️ **Atenção:** cada pergunta leva entre 30 e 120 segundos para ser processada, mais a pausa obrigatória de 25s entre chamadas. Rodar todos os modelos pode levar **30 a 60 minutos**. Isso é normal — é o limite imposto pela API gratuita.

Após a execução, volte ao dashboard para ver os novos resultados:

```bash
uv run streamlit run app/benchmark_app.py
```

---

## 📊 Exemplo de Saída (Relatório JSON)

Cada arquivo em `reports/` segue esta estrutura:

```json
[
  {
    "Modelo": "gpt_oss",
    "Pergunta": "Explique a diferença entre uma arquitetura Lambda e uma arquitetura Kappa.",
    "Tempo_Resposta_Segundos": 91.24,
    "Roteamento": "Complexa (Rota Especialista)",
    "Zero-Shot": "A arquitetura Lambda separa o processamento...",
    "Few-Shot": "Lambda: batch + speed layer. Kappa: apenas streaming.",
    "Persona Sênior": "Como engenheiro de dados com foco em GCP...",
    "Saída Estruturada (JSON)": "{ \"topico\": \"Arquiteturas de dados\", ... }"
  }
]
```

---

## 📝 Licença

Projeto desenvolvido para fins de estudo e avaliação de modelos de linguagem.
