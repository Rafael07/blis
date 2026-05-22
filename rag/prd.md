## 01. Contexto

Este projeto faz parte da iniciativa BLIS (Brazilian Laboratory for Intelligent Systems), um grupo de pesquisa voltada para desenvolvimento de IA neste semestre, sempre pautado na leitura de artigos acadêmicos e do livro AI Engineering Building Applications with Foundation Models da Chip Huyen.
Já houveram duas aulas sobre RAG, uma teve o tema:
    RAG Básico
    Ingestão de documentos, chunking, embeddings, armazenamento vetorial e resposta com contexto recuperado.
A outra aula teve como tema:
    RAG Avançado
    Pelo menos duas melhorias sobre o RAG anterior. Exemplos: busca híbrida BM25 + vetor, HyDE, reranking, query rewriting, etc.

## 02. Problema

Implementar um RAG seguindo a lógica das aulas, de modo que possamos fazer uma entrega básica e uma entrega avançada de acordo com o que foi apresentado no contexto.

## 03. Objetivos

Quero utilizar alguma situação que envolva o trabalho de minha esposa, uma odontóloga que possui um consultório odontológico. Não temos nenhuma solução de automação para auxiliar as secretárias no atendimento telefônico via whatsapp, por exemplo. Também não há soluções de BI que gerem dashboards em tempo real com as marcações de consultas, valores, pacientes, etc.

## 04. Solução

Iremos implementar um RAG que possa auxiliar as secretárias no atendimento telefônico via whatsapp, respondendo perguntas sobre agendamentos, valores, pacientes, etc. Além disso, irei implementar um BI que gere dashboards em tempo real com as marcações de consultas, valores, pacientes, etc.

## 05. Requisitos

- Implementar um RAG básico
- Implementar um RAG avançado

Stack sugerida do BLIS para o semestre:
| Componente | Ferramentas |
| :--- | :--- |
| **Ambiente** | VSCode, Antigravity, Python 3.13, uv |
| **LLM** | OpenRouter (ou qualquer API) |
| **Framework** | LangGraph, Pydantic |
| **Embeddings** | sentence_transformers (HuggingFace): BGE, MiniLM, BERTimbau Legal |
| **Vector DB** | FAISS, Qdrant (com Docker) |
| **Texto & Imagem** | EasyOCR, tiktoken |

## 06. Métricas

Saberemos se funcionou através de testes. Para não precisarmos da API do whatsapp nesse momento, poderiamos utilizar o Streamlit para simular um chat, é possível? Outra coisa, como faremos com os dados? 

## 07. Fora de escopo

O que não faremos? Ajude a definir o que vai além do projeto RAG para não perder tempo.

## 08. Riscos e dependências

O que pode bloquear esse projeto? Ajude a encontrar problemas desse gênero.



