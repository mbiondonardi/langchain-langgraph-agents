from pathlib import Path
import streamlit as st
from config import CHROMA_DB_PATH, GENERATION_MODEL, QUERY_MODEL
from rag_system import query_rag, get_retriever_info

st.set_page_config(
    page_title="Sistema RAG - Asistente Legal",
    page_icon="⚖️",
    layout="wide",
)

st.title("⚖️ Sistema RAG - Asistente Legal")
st.divider()

if "messages" not in st.session_state:
    st.session_state.messages = []

with st.sidebar:
    st.header("📋 Información del Sistema")

    retriever_info = get_retriever_info()

    st.markdown("**🔍 Retriever:**")
    st.info(f"Tipo: {retriever_info['tipo']}")

    st.markdown("**🤖 Modelos:**")
    st.info(f"Consultas: {QUERY_MODEL}\n\nRespuestas: {GENERATION_MODEL}")

    if not Path(CHROMA_DB_PATH).exists():
        st.warning(
            "Base vectorial no encontrada. Ejecuta `python ingest.py` para indexar los contratos."
        )

    st.divider()

    if st.button("🗑️ Limpiar Chat", type="secondary", use_container_width=True):
        st.session_state.messages = []
        st.rerun()

col1, col2 = st.columns([2, 1])

with col1:
    st.markdown("### 💬 Chat")
    for message in st.session_state.messages:
        with st.chat_message(message["role"]):
            st.markdown(message["content"])

with col2:
    st.markdown("### 📄 Documentos Relevantes")
    if st.session_state.messages:
        last_message = st.session_state.messages[-1]
        if last_message["role"] == "assistant" and "docs" in last_message:
            docs = last_message["docs"]
            if docs:
                for doc in docs:
                    with st.expander(f"📄 Fragmento {doc['fragmento']}", expanded=False):
                        st.markdown(f"**Fuente:** {doc['fuente']}")
                        st.markdown(f"**Página:** {doc['pagina']}")
                        st.markdown("**Contenido:**")
                        st.text(doc["contenido"])

if prompt := st.chat_input("Escribe tu consulta sobre contratos de arrendamiento..."):
    st.session_state.messages.append({"role": "user", "content": prompt})

    with st.spinner("🔍 Analizando..."):
        response, docs = query_rag(prompt)
        st.session_state.messages.append(
            {"role": "assistant", "content": response, "docs": docs}
        )

    st.rerun()

st.divider()
st.markdown(
    "<div style='text-align: center; color: #666;'>🏛️ Asistente Legal con MMR + MultiQuery + Hybrid Retriever</div>",
    unsafe_allow_html=True,
)
