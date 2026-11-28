import os
from pathlib import Path
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent
load_dotenv(BASE_DIR / ".env")
load_dotenv(BASE_DIR.parent / ".env")


class Config:
    # API Keys principales
    GOOGLE_API_KEY = os.getenv("GOOGLE_API_KEY")
    TAVILY_API_KEY = os.getenv("TAVILY_API_KEY")
    VIRUSTOTAL_API_KEY = os.getenv("VIRUSTOTAL_API_KEY")

    # Modelo LLM
    LLM_MODEL = os.getenv("LLM_MODEL", "gemini-2.5-flash")

    # Configuración de Gmail OAuth2 (opcional)
    GMAIL_CREDENTIALS_FILE = os.getenv("GOOGLE_APPLICATION_CREDENTIALS")
    GMAIL_TOKEN_FILE = os.getenv("GMAIL_TOKEN", "token.json")

    # Configuración de correo SOC
    SOC_EMAIL_RECIPIENT = os.getenv("SOC_EMAIL_RECIPIENT", "soc-team@example.com")
    SOC_EMAIL_SENDER = os.getenv("SOC_EMAIL_SENDER", "soc-alerts@example.com")

    # APIs opcionales para Threat Intelligence
    ABUSEIPDB_API_KEY = os.getenv("ABUSEIPDB_API_KEY")

    # Configuración de puertos
    WEBHOOK_PORT = int(os.getenv("WEBHOOK_PORT", "8000"))
    DASHBOARD_PORT = int(os.getenv("DASHBOARD_PORT", "8501"))

    @classmethod
    def validate_required_config(cls):
        required_keys = [
            ("GOOGLE_API_KEY", cls.GOOGLE_API_KEY),
            ("TAVILY_API_KEY", cls.TAVILY_API_KEY),
            ("VIRUSTOTAL_API_KEY", cls.VIRUSTOTAL_API_KEY),
        ]

        missing_keys = [key for key, value in required_keys if not value]

        if missing_keys:
            raise ValueError(
                f"Faltan las siguientes variables de entorno: {', '.join(missing_keys)}"
            )

        return True


config = Config()
