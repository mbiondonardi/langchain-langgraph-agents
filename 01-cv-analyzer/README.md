# 01 — CV Analyzer (Structured Output con LangChain + Gemini)

Aplicación web en **Streamlit** que analiza currículums en formato PDF frente a una descripción de puesto y genera una evaluación estructurada, porcentaje de ajuste y recomendación de contratación exportable a **JSON** y **PDF**.

## Arquitectura

```text
PDF del CV ──▶ pdf_processor.py (pypdf)
                     │
                     ▼
Descripción ──▶ cv_prompts.py (System + Human PromptTemplate)
del puesto           │
                     ▼
             cv_evaluator.py (ChatGoogleGenerativeAI + with_structured_output(AnalisisCV))
                     │
                     ▼
             streamlit_ui.py ──▶ Visualización + Exportación JSON / PDF (ReportLab)
```

- `models/cv_model.py`: esquema `AnalisisCV` en Pydantic con validaciones (`porcentaje_ajuste` de 0 a 100).
- `prompts/cv_prompts.py`: prompts de reclutador senior con fecha dinámica y ponderación de criterios.
- `services/pdf_processor.py`: extracción de texto página por página usando `pypdf`.
- `services/cv_evaluator.py`: cadena LCEL (`prompt | llm.with_structured_output(AnalisisCV)`).
- `ui/streamlit_ui.py`: interfaz interactiva y generación de reportes descargables.

## Stack

- Python, LangChain (`langchain-core`, `langchain-google-genai`), Pydantic
- Google Gemini (`gemini-2.5-flash`)
- Streamlit, `pypdf`, ReportLab, `python-dotenv`

## Ejecución local

```bash
cd 01-cv-analyzer
pip install -r requirements.txt
cp .env.example .env   # Configura GOOGLE_API_KEY
streamlit run app.py
```

Los informes exportados se guardan localmente en `resultados_cv/` (ignorado por Git).
