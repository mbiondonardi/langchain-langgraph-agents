import os
from pathlib import Path
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent
load_dotenv(BASE_DIR / ".env")
load_dotenv(BASE_DIR.parent / ".env")

# Claves API desde variables de entorno
GOOGLE_API_KEY = os.getenv("GOOGLE_API_KEY")
HF_TOKEN = os.getenv("HUGGINGFACEHUB_API_TOKEN") or os.getenv("HF_TOKEN")

# Configuración de directorios (creados automáticamente en tiempo de ejecución)
DATA_DIR = str(BASE_DIR / "data")
USERS_DIR = str(BASE_DIR / "users")

os.makedirs(DATA_DIR, exist_ok=True)
os.makedirs(USERS_DIR, exist_ok=True)

# Configuración del modelo LLM
DEFAULT_LLM_MODEL = os.getenv("LLM_MODEL", "gemini-2.5-flash")
DEFAULT_TEMPERATURE = float(os.getenv("LLM_TEMPERATURE", "0.3"))

# Configuración del modelo de embeddings (HuggingFace)
DEFAULT_EMB_MODEL = os.getenv(
    "EMBEDDING_MODEL", "sentence-transformers/all-MiniLM-L6-v2"
)

# Configuración de memoria
MAX_VECTOR_RESULTS = 3
MEMORY_CATEGORIES = [
    "personal",
    "profesional",
    "preferencias",
    "hechos_importantes",
]

# Configuración de la interfaz
PAGE_TITLE = "Chat Multi-Usuario con Memoria Avanzada"
PAGE_ICON = "🤖"
