import os
from pathlib import Path
from dotenv import load_dotenv
from langchain_google_genai import ChatGoogleGenerativeAI
from models.cv_model import AnalisisCV
from prompts.cv_prompts import crear_sistema_prompts

_PROJECT_DIR = Path(__file__).resolve().parent.parent
load_dotenv(_PROJECT_DIR / ".env")
load_dotenv(_PROJECT_DIR.parent / ".env")

DEFAULT_LLM_MODEL = os.getenv("LLM_MODEL", "gemini-2.5-flash")


def crear_evaluador_cv():
    api_key = os.getenv("GOOGLE_API_KEY")
    if not api_key:
        raise ValueError(
            "Falta la variable de entorno GOOGLE_API_KEY. Configúrala en tu archivo .env."
        )

    modelo_base = ChatGoogleGenerativeAI(
        model=DEFAULT_LLM_MODEL,
        temperature=0.2,
        api_key=api_key,
    )

    modelo_estructurado = modelo_base.with_structured_output(AnalisisCV)
    chat_prompt = crear_sistema_prompts()
    cadena_evaluacion = chat_prompt | modelo_estructurado

    return cadena_evaluacion


def evaluar_candidato(texto_cv: str, descripcion_puesto: str) -> AnalisisCV:
    try:
        cadena_evaluacion = crear_evaluador_cv()

        resultado = cadena_evaluacion.invoke(
            {
                "texto_cv": texto_cv,
                "descripcion_puesto": descripcion_puesto,
            }
        )

        return resultado

    except Exception as e:
        return AnalisisCV(
            nombre_candidato="Error en procesamiento",
            experiencia_años=0,
            habilidades_clave=["Error al procesar CV"],
            educacion="No se puede determinar.",
            experiencia_relevante=f"Error durante el análisis: {str(e)}",
            fortalezas=["Requiere revisión manual del CV"],
            areas_mejora=["Verificar configuración de GOOGLE_API_KEY y legibilidad del PDF"],
            porcentaje_ajuste=0,
        )
