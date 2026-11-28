import os
from pathlib import Path
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent
load_dotenv(BASE_DIR / ".env")
load_dotenv(BASE_DIR.parent / ".env")

# Claves API desde variables de entorno
GOOGLE_API_KEY = os.getenv("GOOGLE_API_KEY")
HF_TOKEN = os.getenv("HUGGINGFACEHUB_API_TOKEN") or os.getenv("HF_TOKEN")

# Rutas portables
CHROMADB_PATH = os.getenv("CHROMADB_PATH", str(BASE_DIR / "chroma_db"))
DOCS_PATH = os.getenv("DOCS_PATH", str(BASE_DIR / "docs"))
HELPDESK_DB_PATH = os.getenv("HELPDESK_DB_PATH", str(BASE_DIR / "helpdesk.db"))

# Modelos
EMBEDDINGS_MODEL = os.getenv(
    "EMBEDDINGS_MODEL", "sentence-transformers/all-MiniLM-L6-v2"
)
LLM_MODEL = os.getenv("LLM_MODEL", "gemini-2.5-flash")
