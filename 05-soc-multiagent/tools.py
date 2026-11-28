from datetime import datetime
from pathlib import Path
import vt
from langchain_tavily import TavilySearch
from langchain_community.agent_toolkits import GmailToolkit
from langchain_community.tools.gmail.utils import (
    get_gmail_credentials,
    build_resource_service,
)
from langchain.tools import tool
from config import config

# Validar configuración obligatoria al importar
config.validate_required_config()

# 1. TavilySearch - Búsqueda web para Threat Intelligence
search_tool = TavilySearch(
    max_results=3,
    api_key=config.TAVILY_API_KEY,
)


# 2. GmailTools - Opcional si existen credenciales OAuth2 configuradas
def _init_gmail_tools():
    if not config.GMAIL_CREDENTIALS_FILE:
        print(
            "⚠️ GOOGLE_APPLICATION_CREDENTIALS no configurado. Notificaciones por Gmail deshabilitadas."
        )
        return []

    creds_path = Path(config.GMAIL_CREDENTIALS_FILE)
    if not creds_path.exists():
        print(
            f"⚠️ No se encontró el archivo de credenciales Gmail en '{creds_path}'. "
            "Notificaciones por Gmail deshabilitadas."
        )
        return []

    try:
        creds = get_gmail_credentials(
            token_file=config.GMAIL_TOKEN_FILE,
            client_secrets_file=str(creds_path),
            scopes=["https://mail.google.com/"],
        )
        gmail_toolkit = GmailToolkit(
            api_resource=build_resource_service(credentials=creds)
        )
        return gmail_toolkit.get_tools()
    except Exception as e:
        print(f"⚠️ Error inicializando GmailToolkit: {e}")
        return []


gmail_tools = _init_gmail_tools()


# 3. VirusTotal Tool
@tool
def virustotal_checker(indicator: str, indicator_type: str) -> str:
    """Analiza URLs, IPs y hashes usando la API de VirusTotal.

    Args:
        indicator: URL, IP o hash a analizar.
        indicator_type: 'url', 'ip' o 'hash'

    Returns:
        Resultado del análisis de VirusTotal.
    """
    try:
        with vt.Client(config.VIRUSTOTAL_API_KEY) as client:
            if indicator_type == "url":
                url_id = vt.url_id(indicator)
                analysis = client.get_object(f"/urls/{url_id}")
            elif indicator_type == "ip":
                analysis = client.get_object(f"/ip-addresses/{indicator}")
            elif indicator_type == "hash":
                analysis = client.get_object(f"/files/{indicator}")
            else:
                return f"Tipo no soportado: {indicator_type}"

            stats = analysis.last_analysis_stats
            malicious = stats.get("malicious", 0)
            suspicious = stats.get("suspicious", 0)
            total = sum(stats.values())

            if malicious > 5:
                threat_level = "MALICIOSO"
            elif malicious > 0 or suspicious > 3:
                threat_level = "SOSPECHOSO"
            else:
                threat_level = "LIMPIO"

            return f"""ANALISIS VIRUSTOTAL:
Indicador: {indicator}
Detecciones: {malicious}/{total} maliciosas, {suspicious}/{total} sospechosas
Clasificacion: {threat_level}
Análisis: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}"""

    except Exception as e:
        return f"Error VirusTotal: {str(e)}"


# Lista de herramientas disponibles
all_tools = [search_tool, virustotal_checker] + gmail_tools
