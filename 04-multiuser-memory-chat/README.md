# 04 — Multi-User Memory Chat (LangGraph + Memoria Vectorial Transversal)

Aplicación de chat multiusuario estilo ChatGPT con **dos capas de memoria persistente aisladas por usuario**: historial conversacional por hilo en SQLite (`SqliteSaver` + `trim_messages`) y memoria semántica a largo plazo en **ChromaDB** compartida entre distintas conversaciones del mismo usuario.

## Arquitectura

```text
Mensaje usuario
      │
      ▼
START ──▶ memory_retrieval (búsqueda semántica en ChromaDB del usuario)
            │
            ▼
      context_optimization (trim_messages hasta 4000 tokens)
            │
            ▼
      response_generation (System prompt dinámico con memorias + historial)
            │
            ▼
      memory_extraction (LLM + PydanticOutputParser extrae hechos clave -> ChromaDB)
            │
            ▼
           END  (estado persistido por thread_id en langgraph_memory.db)
```

- `chatbot.py`: grafo secuencial de 4 nodos en LangGraph con persistencia SQLite por usuario y por `chat_id`.
- `memory_manager.py`: gestión aislada de usuarios, metadatos de chats (`chats_meta.json`), ChromaDB por usuario y extracción estructurada de memorias (`personal`, `profesional`, `preferencias`, `hechos_importantes`) con fallback manual.
- `app.py`: interfaz Streamlit multiusuario con gestión de chats y panel filtrable de memorias vectoriales.
- `config.py` y `utils.py`: configuración vía variables de entorno y utilidades de formato/validación.

## Stack

- Python, LangGraph, `langgraph-checkpoint-sqlite`, LangChain (`langchain-chroma`, `langchain-google-genai`, `langchain-huggingface`)
- Google Gemini (`gemini-2.5-flash`) + HuggingFace Embeddings (`all-MiniLM-L6-v2`)
- ChromaDB, SQLite, Pydantic, Streamlit, `python-dotenv`

## Ejecución local

```bash
cd 04-multiuser-memory-chat
pip install -r requirements.txt
cp .env.example .env   # Configura GOOGLE_API_KEY
streamlit run app.py
```

Los directorios `users/` y `data/` se crean automáticamente en tiempo de ejecución y están excluidos en `.gitignore` para evitar subir historiales o bases locales.
