import os
import json
from datetime import datetime
from pathlib import Path
import streamlit as st
from models.cv_model import AnalisisCV
from services.pdf_processor import extraer_texto_pdf
from services.cv_evaluator import evaluar_candidato

# ReportLab para generar PDF
from reportlab.lib.pagesizes import letter
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer
from reportlab.lib.styles import getSampleStyleSheet

# --------------------------
# Configuración de guardado
# --------------------------
DIRECTORIO_GUARDADO = str(Path(__file__).resolve().parent.parent / "resultados_cv")


def guardar_resultado(resultado: AnalisisCV):
    """Guarda el análisis en formato JSON y PDF. Devuelve rutas (ruta_json, ruta_pdf)."""
    try:
        os.makedirs(DIRECTORIO_GUARDADO, exist_ok=True)
    except Exception as e:
        raise RuntimeError(f"Error creando directorio '{DIRECTORIO_GUARDADO}': {e}")

    fecha_actual = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
    safe_name = (resultado.nombre_candidato or "candidate").strip().replace(" ", "_")
    nombre_archivo = f"{safe_name}_{fecha_actual}"

    # --- Guardar JSON ---
    ruta_json = os.path.join(DIRECTORIO_GUARDADO, f"{nombre_archivo}.json")

    try:
        payload = {
            "nombre": resultado.nombre_candidato,
            "porcentaje_ajuste": resultado.porcentaje_ajuste,
            "experiencia_años": resultado.experiencia_años,
            "educacion": resultado.educacion,
            "habilidades": (
                list(resultado.habilidades_clave) if resultado.habilidades_clave else []
            ),
            "fortalezas": list(resultado.fortalezas) if resultado.fortalezas else [],
            "areas_mejora": (
                list(resultado.areas_mejora) if resultado.areas_mejora else []
            ),
            "experiencia_relevante": resultado.experiencia_relevante,
            "recomendacion": (
                "Recomendado" if resultado.porcentaje_ajuste >= 70 else "No recomendado"
            ),
            "timestamp": fecha_actual,
        }

        with open(ruta_json, "w", encoding="utf-8") as f:
            json.dump(payload, f, ensure_ascii=False, indent=4)

    except Exception as e:
        raise RuntimeError(f"Error al guardar JSON en '{ruta_json}': {e}")

    # --- Guardar PDF ---
    ruta_pdf = os.path.join(DIRECTORIO_GUARDADO, f"{nombre_archivo}.pdf")
    try:
        doc = SimpleDocTemplate(ruta_pdf, pagesize=letter)
        styles = getSampleStyleSheet()
        contenido = [
            Paragraph("<b>Informe de Evaluación de Candidato</b>", styles["Title"]),
            Spacer(1, 8),
            Paragraph(f"<b>Nombre:</b> {resultado.nombre_candidato}", styles["Normal"]),
            Paragraph(
                f"<b>Porcentaje de Ajuste:</b> {resultado.porcentaje_ajuste}%",
                styles["Normal"],
            ),
            Paragraph(
                f"<b>Experiencia:</b> {resultado.experiencia_años} años",
                styles["Normal"],
            ),
            Paragraph(f"<b>Educación:</b> {resultado.educacion}", styles["Normal"]),
            Spacer(1, 8),
            Paragraph("<b>Habilidades Clave</b>", styles["Heading2"]),
            Paragraph(
                ", ".join(resultado.habilidades_clave)
                if resultado.habilidades_clave
                else "N/A",
                styles["Normal"],
            ),
            Spacer(1, 8),
            Paragraph("<b>Fortalezas</b>", styles["Heading2"]),
            Paragraph(
                "<br/>".join(resultado.fortalezas) if resultado.fortalezas else "N/A",
                styles["Normal"],
            ),
            Spacer(1, 8),
            Paragraph("<b>Áreas de Mejora</b>", styles["Heading2"]),
            Paragraph(
                "<br/>".join(resultado.areas_mejora)
                if resultado.areas_mejora
                else "N/A",
                styles["Normal"],
            ),
            Spacer(1, 8),
            Paragraph("<b>Experiencia Relevante</b>", styles["Heading2"]),
            Paragraph(resultado.experiencia_relevante or "N/A", styles["Normal"]),
            Spacer(1, 8),
            Paragraph("<b>Recomendación Final</b>", styles["Heading2"]),
            Paragraph(
                "CANDIDATO RECOMENDADO"
                if resultado.porcentaje_ajuste >= 70
                else "CANDIDATO NO RECOMENDADO",
                styles["Normal"],
            ),
        ]

        doc.build(contenido)

    except Exception as e:
        raise RuntimeError(f"Error al generar PDF en '{ruta_pdf}': {e}")

    return ruta_json, ruta_pdf


# --------------------------
# Interfaz Streamlit
# --------------------------
def main():
    """Función principal que define la interfaz de usuario de Streamlit."""
    st.set_page_config(
        page_title="Sistema de Evaluación de CVs",
        page_icon="📄",
        layout="wide",
        initial_sidebar_state="expanded",
    )

    st.title("📄 Sistema de Evaluación de CVs con IA")
    st.markdown(
        """
    **Analiza currículums y evalúa candidatos de manera objetiva usando IA**
    Este sistema utiliza inteligencia artificial para:
    - Extraer información clave de currículums en PDF
    - Analizar la experiencia y habilidades del candidato
    - Evaluar el ajuste al puesto específico
    - Proporcionar recomendaciones objetivas de contratación
    """
    )

    st.divider()

    for key, default in [
        ("archivo_cv", None),
        ("descripcion_puesto", ""),
        ("analizar", False),
        ("resultado_analisis", None),
    ]:
        if key not in st.session_state:
            st.session_state[key] = default

    col_entrada, col_resultado = st.columns([1, 1], gap="large")
    with col_entrada:
        procesar_entrada()

    with col_resultado:
        mostrar_area_resultados()


def procesar_entrada():
    """Maneja la entrada de datos del usuario."""
    st.header("📋 Datos de Entrada")

    archivo_cv = st.file_uploader(
        "**1. Sube el CV del candidato (PDF)**",
        type=["pdf"],
        help="Selecciona un archivo PDF que contenga el currículum a evaluar. Asegúrate de que el texto sea legible y no esté en formato de imagen.",
    )

    if archivo_cv is not None:
        st.session_state["archivo_cv"] = archivo_cv
        st.success(f"✅ Archivo cargado: {archivo_cv.name}")
        st.info(f"📊 Tamaño: {archivo_cv.size:,} bytes")
    elif st.session_state["archivo_cv"] is not None:
        st.info(f"📄 Archivo en sesión: {st.session_state['archivo_cv'].name}")

    st.markdown("---")
    st.markdown("**2. Descripción del puesto de trabajo**")

    descripcion_puesto = st.text_area(
        "Detalla los requisitos, responsabilidades y habilidades necesarias:",
        height=250,
        placeholder="""Ejemplo detallado:
**Puesto:** Desarrollador Frontend Senior
**Requisitos obligatorios:**
- 3+ años de experiencia en desarrollo frontend
- Dominio de React.js y JavaScript/TypeScript
- Experiencia con HTML5, CSS3 y frameworks CSS (Bootstrap, Tailwind)
- Conocimiento de herramientas de build (Webpack, Vite)

**Requisitos deseables:**
- Experiencia con Next.js o similares
- Conocimientos de testing (Jest, Cypress)
- Familiaridad con metodologías ágiles
- Inglés intermedio-avanzado

**Responsabilidades:**
- Desarrollo de interfaces de usuario responsivas
- Colaboración con equipos de diseño y backend
- Optimización de rendimiento de aplicaciones web
- Mantenimiento de código legacy""",
        help="Sé específico sobre requisitos técnicos, experiencia requerida y responsabilidades del puesto.",
    )

    if descripcion_puesto:
        st.session_state["descripcion_puesto"] = descripcion_puesto
    elif st.session_state["descripcion_puesto"]:
        st.info("Descripción en sesión cargada.")

    st.markdown("---")
    col_btn1, col_btn2 = st.columns([1, 1])

    with col_btn1:
        if st.button("🔍 Analizar Candidato", type="primary", use_container_width=True):
            st.session_state["analizar"] = True

    with col_btn2:
        if st.button("🗑️ Limpiar", use_container_width=True):
            for k in [
                "archivo_cv",
                "descripcion_puesto",
                "analizar",
                "resultado_analisis",
            ]:
                if k in st.session_state:
                    del st.session_state[k]

            if hasattr(st, "rerun"):
                st.rerun()
            elif hasattr(st, "experimental_rerun"):
                st.experimental_rerun()
            else:
                st.stop()


def mostrar_area_resultados():
    """Muestra el área de resultados del análisis."""
    st.header("📊 Resultado del Análisis")
    if st.session_state.get("analizar", False):
        archivo_cv = st.session_state.get("archivo_cv")
        descripcion_puesto = st.session_state.get("descripcion_puesto", "").strip()

        if archivo_cv is None:
            st.error("⚠️ Por favor sube un archivo PDF con el currículum")
            return

        if not descripcion_puesto:
            st.error("⚠️ Por favor proporciona una descripción detallada del puesto")
            return

        procesar_analisis(archivo_cv, descripcion_puesto)
    else:
        st.info(
            """
        👆 **Instrucciones:**

        1. Sube un CV en formato PDF en la columna izquierda
        2. Describe detalladamente el puesto de trabajo
        3. Haz clic en "Analizar Candidato"
        4. Aquí aparecerá el análisis completo del candidato

        **Consejos para mejores resultados:**
        - Usa CVs con texto seleccionable (no imágenes escaneadas)
        - Sé específico en la descripción del puesto
        - Incluye tanto requisitos obligatorios como deseables
        """
        )


def procesar_analisis(archivo_cv, descripcion_puesto):
    """Procesa el análisis completo del CV."""
    with st.spinner("🔄 Procesando currículum..."):
        progress_bar = st.progress(0)
        status_text = st.empty()

        status_text.text("📄 Extrayendo texto del PDF...")
        progress_bar.progress(25)

        texto_cv = extraer_texto_pdf(archivo_cv)
        if texto_cv.startswith("Error"):
            st.error(f"❌ {texto_cv}")
            return

        status_text.text("🤖 Preparando análisis con IA...")
        progress_bar.progress(50)

        status_text.text("📊 Analizando candidato...")
        progress_bar.progress(75)

        resultado = evaluar_candidato(texto_cv, descripcion_puesto)

        status_text.text("✅ Análisis completado")
        progress_bar.progress(100)
        progress_bar.empty()
        status_text.empty()

        st.session_state["resultado_analisis"] = resultado
        mostrar_resultados(resultado)


def mostrar_resultados(resultado: AnalisisCV):
    """Muestra los resultados del análisis de manera estructurada y profesional."""
    st.subheader("🎯 Evaluación Principal")

    if resultado.porcentaje_ajuste >= 80:
        color, nivel, mensaje = "🟢", "EXCELENTE", "Candidato altamente recomendado"
    elif resultado.porcentaje_ajuste >= 60:
        color, nivel, mensaje = "🟡", "BUENO", "Candidato recomendado con reservas"
    elif resultado.porcentaje_ajuste >= 40:
        color, nivel, mensaje = (
            "🟠",
            "REGULAR",
            "Candidato requiere evaluación adicional",
        )
    else:
        color, nivel, mensaje = "🔴", "BAJO", "Candidato no recomendado"

    col1, col2, col3 = st.columns([1, 2, 1])
    with col2:
        st.metric(
            label="Porcentaje de Ajuste al Puesto",
            value=f"{resultado.porcentaje_ajuste}%",
            delta=f"{color} {nivel}",
        )
        st.markdown(f"**{mensaje}**")

    st.divider()
    st.subheader("👤 Perfil del Candidato")

    col1, col2 = st.columns(2)
    with col1:
        st.info(f"**👨‍💼 Nombre:** {resultado.nombre_candidato}")
        st.info(f"**⏱️ Experiencia:** {resultado.experiencia_años} años")
    with col2:
        st.info(f"**🎓 Educación:** {resultado.educacion}")

    st.subheader("💼 Experiencia Relevante")
    st.info(f"📋 **Resumen de experiencia:**\n\n{resultado.experiencia_relevante}")

    st.divider()
    st.subheader("🛠️ Habilidades Técnicas Clave")

    if resultado.habilidades_clave:
        cols = st.columns(min(len(resultado.habilidades_clave), 4))
        for i, habilidad in enumerate(resultado.habilidades_clave):
            with cols[i % 4]:
                st.success(f"✅ {habilidad}")
    else:
        st.warning("No se identificaron habilidades técnicas específicas")

    st.divider()
    col_fortalezas, col_mejoras = st.columns(2)

    with col_fortalezas:
        st.subheader("💪 Fortalezas Principales")
        if resultado.fortalezas:
            for i, fortaleza in enumerate(resultado.fortalezas, 1):
                st.markdown(f"**{i}.** {fortaleza}")
        else:
            st.info("No se identificaron fortalezas específicas")

    with col_mejoras:
        st.subheader("📈 Áreas de Desarrollo")
        if resultado.areas_mejora:
            for i, area in enumerate(resultado.areas_mejora, 1):
                st.markdown(f"**{i}.** {area}")
        else:
            st.info("No se identificaron áreas de mejora específicas")

    st.divider()
    st.subheader("📋 Recomendación Final")

    if resultado.porcentaje_ajuste >= 70:
        st.success(
            """
        ✅ **CANDIDATO RECOMENDADO**

        El perfil del candidato está bien alineado con los requisitos del puesto.
        Se recomienda proceder con las siguientes etapas del proceso de selección.
        """
        )
    elif resultado.porcentaje_ajuste >= 50:
        st.warning(
            """
        ⚠️ **CANDIDATO CON POTENCIAL**

        El candidato muestra potencial pero requiere evaluación adicional.
        Se recomienda una entrevista técnica para validar competencias específicas.
        """
        )
    else:
        st.error(
            """
        ❌ **CANDIDATO NO RECOMENDADO**

        El perfil no se alinea suficientemente con los requisitos del puesto.
        Se recomienda continuar la búsqueda de candidatos más adecuados.
        """
        )

    st.markdown("---")
    col1, col2, col3 = st.columns([1, 2, 1])

    with col2:
        if st.button("💾 Guardar Análisis", use_container_width=True):
            resultado_guardado = st.session_state.get("resultado_analisis")
            if resultado_guardado is None:
                st.error(
                    "⚠️ No hay resultado para guardar. Ejecuta el análisis primero."
                )
            else:
                try:
                    ruta_json, ruta_pdf = guardar_resultado(resultado_guardado)
                    st.success("✅ Análisis guardado correctamente.")
                    st.info(f"📂 JSON: {ruta_json}")
                    st.info(f"📘 PDF: {ruta_pdf}")

                    try:
                        with open(ruta_pdf, "rb") as fpdf:
                            st.download_button(
                                "📥 Descargar PDF",
                                data=fpdf,
                                file_name=os.path.basename(ruta_pdf),
                            )
                    except Exception as e:
                        st.warning(f"No se pudo ofrecer descarga de PDF: {e}")

                    try:
                        with open(ruta_json, "rb") as fjson:
                            st.download_button(
                                "📥 Descargar JSON",
                                data=fjson,
                                file_name=os.path.basename(ruta_json),
                            )
                    except Exception as e:
                        st.warning(f"No se pudo ofrecer descarga de JSON: {e}")

                except Exception as e:
                    st.error(f"❌ Error al guardar el análisis: {e}")
