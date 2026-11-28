# 02 — Legal RAG Assistant (MMR + MultiQuery + Hybrid Search)

Asistente conversacional especializado en contratos de arrendamiento construido con **LangChain**, **ChromaDB** y **Streamlit**. Combina recuperación diversa (**MMR**), expansión automática de consultas (**MultiQueryRetriever**) y fusión híbrida (**EnsembleRetriever**) para responder preguntas con citas directas de los fragmentos recuperados.

## Arquitectura

```text
data/contracts/*.pdf ──▶ ingest.py (PyPDFDirectoryLoader + RecursiveCharacterTextSplitter)
                                │
                                ▼
                        ChromaDB local (HuggingFace all-MiniLM-L6-v2)
                                │
Consulta usuario ──▶ MultiQueryRetriever (MMR) + Similarity Retriever
                                │
                                ▼
                     EnsembleRetriever (0.7 MMR / 0.3 Similarity)
                                │
                                ▼
                  RAG Chain (LCEL + Gemini) ──▶ Respuesta + Fragmentos fuente (Streamlit)
```

- `ingest.py`: script de indexación que procesa los contratos PDF de ejemplo en `data/contracts/` y genera `chroma_db/` localmente.
- `rag_system.py`: inicializa el vector store, los retrievers MMR/MultiQuery/Ensemble y la cadena LCEL.
- `prompts.py`: plantillas especializadas para RAG legal, generación de consultas alternativas y análisis de relevancia.
- `config.py`: lectura de variables de entorno y rutas portables.
- `app.py`: interfaz de chat en Streamlit con visor lateral de fragmentos recuperados.

> Los PDFs incluidos en `data/contracts/` son documentos sintéticos de ejemplo utilizados únicamente con fines demostrativos.

## Stack

- Python, LangChain (`langchain-core`, `langchain-community`, `langchain-classic`, `langchain-google-genai`, `langchain-huggingface`)
- ChromaDB, Sentence-Transformers (`all-MiniLM-L6-v2`), `pypdf`
- Streamlit, `python-dotenv`

## Ejecución local

```bash
cd 02-legal-rag-assistant
pip install -r requirements.txt
cp .env.example .env   # Configura GOOGLE_API_KEY (y opcionalmente HUGGINGFACEHUB_API_TOKEN)

# 1. Indexar los contratos PDF en ChromaDB local
python ingest.py

# 2. Iniciar la aplicación
streamlit run app.py
```
