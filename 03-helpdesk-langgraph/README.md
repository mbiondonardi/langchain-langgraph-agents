# 03 — Helpdesk 2.0 con LangGraph, RAG y Human-in-the-Loop

Sistema de soporte técnico inteligente construido con **LangGraph**, **ChromaDB**, **SQLite Checkpointing** y **Streamlit**. Evalúa tickets automáticamente consultando una base de conocimiento vectorial y decide mediante enrutamiento condicional si resolver de forma autónoma o pausar el flujo para escalar a un agente humano.

## Arquitectura

```text
START ──▶ rag (MultiQueryRetriever + ChromaDB + Score de confianza)
           │
           ▼
      clasificar (LLM decide: "automatico" vs "escalado")
        ├── automatico ──▶ respuesta_final ──▶ END
        └── escalado   ──▶ escalado ──▶ [interrupt_before: procesar_humano]
                                              │ (agente humano responde vía UI)
                                              ▼
                                       procesar_humano ──▶ END
```

- `setup_rag.py`: carga y fragmenta la base de conocimiento Markdown en `docs/` (`faq.md`, `manual_usuario.md`, `guia_resolucion_problemas.md`) para crear la colección `helpdesk_knowledge` en ChromaDB.
- `rag_system.py`: recuperación con `MultiQueryRetriever`, generación contextual y cálculo heurístico de confianza.
- `graph.py`: definición del `StateGraph` (`HelpdeskState`), aristas condicionales, `SqliteSaver` (`helpdesk.db`) e interrupción `interrupt_before=["procesar_humano"]`.
- `app.py`: interfaz Streamlit con streaming de nodos, panel de intervención humana (respuesta manual o reutilización de borrador RAG) y métricas en tiempo real.

## Stack

- Python, LangGraph, `langgraph-checkpoint-sqlite`, LangChain
- Google Gemini (`gemini-2.5-flash`) + HuggingFace Embeddings (`all-MiniLM-L6-v2`)
- ChromaDB, SQLite, Streamlit, `python-dotenv`

## Ejecución local

```bash
cd 03-helpdesk-langgraph
pip install -r requirements.txt
cp .env.example .env   # Configura GOOGLE_API_KEY

# 1. Construir la base vectorial a partir de docs/
python setup_rag.py

# 2. Ejecutar la interfaz de Helpdesk
streamlit run app.py
```

También puedes inicializar o reconstruir ChromaDB directamente desde la barra lateral de la aplicación.
