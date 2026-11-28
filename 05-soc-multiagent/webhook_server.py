from datetime import datetime
from typing import Optional
import traceback
import uuid
import uvicorn
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

from config import config
from supervisor import process_security_alert

try:
    config.validate_required_config()
    print("✅ Configuración de APIs validada correctamente")
except ValueError as e:
    print(f"❌ Error de configuración: {e}")
    print("💡 Revisa tu archivo .env y asegúrate de tener todas las API keys requeridas")

app = FastAPI(title="SOC Webhook Server", version="1.0.0")


class SecurityAlert(BaseModel):
    source: str
    alert_type: str
    severity: str
    message: str
    source_ip: Optional[str] = None
    destination_ip: Optional[str] = None
    url: Optional[str] = None
    file_hash: Optional[str] = None
    timestamp: Optional[str] = None
    email_recipient: Optional[str] = None
    real_apis: Optional[bool] = True


# Almacenamiento en memoria para el demo
incidents_db = []


@app.post("/webhook/alert")
async def receive_alert(alert: SecurityAlert):
    """Recibe alertas de seguridad y las procesa con el sistema multiagente."""
    try:
        incident_id = (
            f"INC-{datetime.now().strftime('%Y%m%d%H%M%S')}-{str(uuid.uuid4())[:6]}"
        )

        alert_data = alert.model_dump()
        alert_data["timestamp"] = alert_data.get("timestamp") or datetime.now().isoformat()
        alert_data["incident_id"] = incident_id

        print(f"🚨 Procesando alerta: {incident_id}")

        processing_context = {
            "email_recipient": alert_data.get("email_recipient"),
            "use_real_apis": alert_data.get("real_apis", True),
        }

        result = process_security_alert(alert_data, incident_id, processing_context)
        incidents_db.append(result)

        return {
            "status": "success",
            "incident_id": incident_id,
            "message": "Alerta procesada por agentes SOC",
            "processing_time": "45-90 segundos",
            "apis_used": result.get("tools_used", []),
            "result": result,
        }

    except Exception as e:
        print(f"❌ Error procesando alerta: {str(e)}")
        print(traceback.format_exc())

        error_message = str(e)
        if "API" in error_message:
            error_type = "api_error"
            suggestion = (
                "Verifica que todas las API keys estén configuradas correctamente"
            )
        elif "timeout" in error_message.lower():
            error_type = "timeout_error"
            suggestion = (
                "Las APIs externas están tardando más de lo esperado. Intenta de nuevo."
            )
        elif "gmail" in error_message.lower():
            error_type = "gmail_error"
            suggestion = (
                "Gmail no está configurado. Consulta el README para setup de Google Cloud."
            )
        else:
            error_type = "unknown_error"
            suggestion = "Error inesperado en el procesamiento"

        raise HTTPException(
            status_code=500,
            detail={
                "error": error_message,
                "error_type": error_type,
                "suggestion": suggestion,
                "timestamp": datetime.now().isoformat(),
            },
        )


@app.get("/incidents")
async def get_incidents():
    """Obtiene la lista de incidentes procesados."""
    return {
        "incidents": incidents_db,
        "total_incidents": len(incidents_db),
        "real_apis_used": True,
        "last_updated": datetime.now().isoformat(),
    }


@app.get("/health")
async def health_check():
    """Health check del sistema con estado de APIs."""
    health_status = {
        "status": "healthy",
        "timestamp": datetime.now().isoformat(),
        "total_incidents_processed": len(incidents_db),
        "api_configuration": {
            "google": "✅ Configurada" if config.GOOGLE_API_KEY else "❌ Falta",
            "tavily": "✅ Configurada" if config.TAVILY_API_KEY else "❌ Falta",
            "virustotal": "✅ Configurada" if config.VIRUSTOTAL_API_KEY else "❌ Falta",
            "gmail_credentials": (
                "✅ Configurada" if config.GMAIL_CREDENTIALS_FILE else "⚠️ Opcional"
            ),
        },
    }

    missing_required = [
        k
        for k, v in health_status["api_configuration"].items()
        if "❌" in v
    ]

    if missing_required:
        health_status["status"] = "degraded"
        health_status["warnings"] = f"APIs faltantes: {', '.join(missing_required)}"

    return health_status


@app.get("/api-status")
async def api_status():
    """Estado detallado de todas las APIs externas."""
    return {
        "timestamp": datetime.now().isoformat(),
        "apis": {
            "google": {
                "configured": bool(config.GOOGLE_API_KEY),
                "description": "LLM para agentes multiagente",
                "required": True,
            },
            "tavily": {
                "configured": bool(config.TAVILY_API_KEY),
                "description": "Búsqueda web para Threat Intelligence",
                "required": True,
            },
            "virustotal": {
                "configured": bool(config.VIRUSTOTAL_API_KEY),
                "description": "Análisis de IOCs (IPs, URLs, hashes)",
                "required": True,
            },
            "gmail": {
                "configured": bool(config.GMAIL_CREDENTIALS_FILE),
                "description": "Envío real de notificaciones por correo",
                "required": False,
            },
            "abuseipdb": {
                "configured": bool(config.ABUSEIPDB_API_KEY),
                "description": "Threat intelligence adicional de IPs",
                "required": False,
            },
        },
    }


if __name__ == "__main__":
    print("🛡️ Iniciando servidor webhook SOC...")
    print(f"🌐 Puerto: {config.WEBHOOK_PORT}")
    print(f"📊 Dashboard: http://localhost:{config.DASHBOARD_PORT}")
    print(f"🌐 API Health: http://localhost:{config.WEBHOOK_PORT}/health")

    uvicorn.run(app, host="0.0.0.0", port=config.WEBHOOK_PORT)
