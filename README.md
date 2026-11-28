# LangChain & LangGraph Agents Portfolio

Colección de **5 aplicaciones completas de IA Generativa y Agentes** construidas con **LangChain**, **LangGraph**, **Google Gemini**, **ChromaDB**, **FastAPI** y **Streamlit**. Los proyectos evolucionan progresivamente desde salidas estructuradas con Pydantic hasta sistemas RAG híbridos, flujos *Human-in-the-Loop*, memoria persistente multiusuario y una arquitectura multiagente supervisada para operaciones de ciberseguridad (SOC).

---

## Proyectos incluidos

| # | Proyecto | Carpeta | Patrones y tecnologías clave |
|---|---|---|---|
| 1 | **CV Analyzer** | [`01-cv-analyzer`](./01-cv-analyzer) | Salida estructurada (`with_structured_output` + Pydantic), prompts modulares, extracción PDF y exportación a JSON/PDF (ReportLab) |
| 2 | **Legal RAG Assistant** | [`02-legal-rag-assistant`](./02-legal-rag-assistant) | RAG con ChromaDB, embeddings HuggingFace, `MultiQueryRetriever`, MMR y `EnsembleRetriever` híbrido sobre contratos PDF |
| 3 | **Helpdesk 2.0 (LangGraph)** | [`03-helpdesk-langgraph`](./03-helpdesk-langgraph) | `StateGraph` con enrutamiento condicional, RAG con puntuación de confianza, checkpointing en SQLite y *Human-in-the-Loop* (`interrupt_before`) |
| 4 | **Multi-User Memory Chat** | [`04-multiuser-memory-chat`](./04-multiuser-memory-chat) | Memoria dual por usuario: historial persistente en SQLite (`SqliteSaver`), optimización de contexto (`trim_messages`) y memoria semántica transversal en ChromaDB |
| 5 | **SOC Multi-Agent System** | [`05-soc-multiagent`](./05-soc-multiagent) | Arquitectura `langgraph-supervisor` con 3 agentes ReAct (`alert_analyzer`, `threat_analyzer`, `notification_agent`), VirusTotal API, Tavily Search, Gmail Toolkit, FastAPI y Streamlit |

---

## Arquitectura general del repositorio

```text
langchain-langgraph-agents/
├── .env.example                 # Plantilla global de variables de entorno
├── .gitignore                   # Exclusión de secretos, caches, venvs y DBs locales
├── requirements.txt             # Dependencias unificadas para todo el repositorio
├── 01-cv-analyzer/              # Evaluador de CVs con salida estructurada
├── 02-legal-rag-assistant/      # Asistente legal RAG híbrido (MMR + MultiQuery)
├── 03-helpdesk-langgraph/       # Helpdesk con LangGraph + Human-in-the-Loop
├── 04-multiuser-memory-chat/    # Chat multiusuario con memoria vectorial transversal
└── 05-soc-multiagent/           # Sistema SOC multiagente con FastAPI + Streamlit
```

---

## Stack tecnológico

- **Orquestación LLM y Agentes:** LangChain, LangGraph, `langgraph-supervisor`, `langgraph-checkpoint-sqlite`
- **Modelos:** Google Gemini (`gemini-2.5-flash` vía `langchain-google-genai`) y embeddings locales de HuggingFace (`sentence-transformers/all-MiniLM-L6-v2`)
- **Vector Store y Persistencia:** ChromaDB y SQLite
- **Interfaces y APIs:** Streamlit, FastAPI, Uvicorn
- **Integraciones externas (SOC):** VirusTotal (`vt-py`), Tavily Search, Gmail API (OAuth2)

---

## Instalación y configuración rápida

### 1. Clonar el repositorio y crear un entorno virtual

```bash
git clone https://github.com/mbiondonardi/langchain-langgraph-agents.git
cd langchain-langgraph-agents

python -m venv .venv
# Windows (PowerShell):
.\.venv\Scripts\Activate.ps1
# Linux / macOS:
source .venv/bin/activate
```

### 2. Instalar dependencias

Puedes instalar todas las dependencias del repositorio de una sola vez:

```bash
pip install -r requirements.txt
```

O instalar únicamente las del proyecto que quieras ejecutar (por ejemplo):

```bash
pip install -r 01-cv-analyzer/requirements.txt
```

### 3. Configurar variables de entorno

Copia la plantilla `.env.example` en la raíz del repositorio (o dentro de cada proyecto individual) y completa tus claves API:

```bash
cp .env.example .env
```

Variables principales:

- `GOOGLE_API_KEY`: requerida en los 5 proyectos (Google AI Studio / Gemini).
- `HUGGINGFACEHUB_API_TOKEN`: opcional, útil para evitar límites de descarga en HuggingFace Hub.
- `TAVILY_API_KEY`, `VIRUSTOTAL_API_KEY`: requeridas únicamente en `05-soc-multiagent`.
- `GOOGLE_APPLICATION_CREDENTIALS`, `GMAIL_TOKEN`, `SOC_EMAIL_RECIPIENT`: opcionales para notificaciones reales por email en `05-soc-multiagent`.

> **Seguridad:** Nunca subas archivos `.env`, `credentials.json`, `token.json` ni bases de datos locales con datos personales. Todos están bloqueados en `.gitignore`.

---

## Cómo ejecutar cada proyecto

1. **CV Analyzer**
   ```bash
   cd 01-cv-analyzer
   streamlit run app.py
   ```
2. **Legal RAG Assistant**
   ```bash
   cd 02-legal-rag-assistant
   python ingest.py
   streamlit run app.py
   ```
3. **Helpdesk 2.0 (LangGraph)**
   ```bash
   cd 03-helpdesk-langgraph
   python setup_rag.py
   streamlit run app.py
   ```
4. **Multi-User Memory Chat**
   ```bash
   cd 04-multiuser-memory-chat
   streamlit run app.py
   ```
5. **SOC Multi-Agent System** (requiere dos terminales)
   ```bash
   # Terminal 1 — Servidor Webhook FastAPI
   cd 05-soc-multiagent
   python webhook_server.py

   # Terminal 2 — Dashboard Streamlit
   cd 05-soc-multiagent
   streamlit run dashboard.py
   ```

Consulta el `README.md` dentro de cada carpeta para detalles de arquitectura, flujo de datos y configuración específica.
