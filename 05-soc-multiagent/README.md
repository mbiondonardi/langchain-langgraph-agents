# 05 — SOC Multi-Agent System (LangGraph Supervisor + FastAPI + Streamlit)

Sistema multiagente para un **Security Operations Center (SOC)** que automatiza el triage de alertas de seguridad, enriquecimiento de IOCs en tiempo real, evaluación de amenazas/mitigaciones y notificación de incidentes. Utiliza una arquitectura supervisora con `langgraph-supervisor`, backend webhook en **FastAPI** y dashboard en **Streamlit**.

## Arquitectura

```text
Dashboard Streamlit (dashboard.py :8501)
          │ POST /webhook/alert
          ▼
Webhook Server FastAPI (webhook_server.py :8000)
          │
          ▼
LangGraph Supervisor (supervisor.py)
   ├── 1. alert_analyzer      ──▶ VirusTotal API (IP/URL/Hash) + Tavily Search
   ├── 2. threat_analyzer     ──▶ Tavily Search (solo si es Verdadero Positivo)
   └── 3. notification_agent  ──▶ GmailToolkit (OAuth2, opcional) / Reporte HTML
```

- `config.py`: gestión centralizada y validación de variables de entorno.
- `tools.py`: herramientas para agentes (`TavilySearch`, `@tool virustotal_checker` con `vt-py` y carga opcional de `GmailToolkit`).
- `agents.py`: definición de los 3 agentes ReAct (`alert_analyzer`, `threat_analyzer`, `notification_agent`).
- `supervisor.py`: orquestación secuencial con `create_supervisor` de `langgraph-supervisor`.
- `webhook_server.py`: API REST en FastAPI (`/webhook/alert`, `/incidents`, `/health`, `/api-status`).
- `dashboard.py`: panel interactivo en Streamlit para enviar alertas, monitorear el análisis y revisar el historial de incidentes.

## Stack

- Python, LangGraph, `langgraph-supervisor`, `langgraph-prebuilt`, LangChain
- Google Gemini (`gemini-2.5-flash`), VirusTotal (`vt-py`), Tavily (`langchain-tavily`), Gmail API (OAuth2 opcional)
- FastAPI, Uvicorn, Pydantic, Streamlit, Requests, `python-dotenv`

## Ejecución local

### 1. Instalar dependencias y configurar `.env`

```bash
cd 05-soc-multiagent
pip install -r requirements.txt
cp .env.example .env
```

Completa en `.env` las claves obligatorias:
- `GOOGLE_API_KEY`
- `TAVILY_API_KEY`
- `VIRUSTOTAL_API_KEY`

*(Opcional)* Para habilitar el envío real de emails por Gmail, genera credenciales OAuth2 en Google Cloud Console, guárdalas localmente como `credentials.json` (ignorado por Git) y configura `GOOGLE_APPLICATION_CREDENTIALS`, `GMAIL_TOKEN` y `SOC_EMAIL_RECIPIENT`. Si no configuras Gmail, el sistema funciona igualmente y genera el reporte sin fallar al iniciar.

### 2. Iniciar el servidor Webhook y el Dashboard

Abre dos terminales en `05-soc-multiagent`:

```bash
# Terminal 1 — Servidor Webhook (http://localhost:8000)
python webhook_server.py

# Terminal 2 — Dashboard SOC (http://localhost:8501)
streamlit run dashboard.py
```
