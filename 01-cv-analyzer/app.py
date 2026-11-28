from pathlib import Path
from dotenv import load_dotenv

# Cargar variables de entorno desde .env local o de la raíz del repositorio
_BASE_DIR = Path(__file__).resolve().parent
load_dotenv(_BASE_DIR / ".env")
load_dotenv(_BASE_DIR.parent / ".env")

from ui.streamlit_ui import main

if __name__ == "__main__":
    main()
