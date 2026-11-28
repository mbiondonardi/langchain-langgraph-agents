import streamlit as st
from datetime import datetime
from memory_manager import ModernMemoryManager, UserManager
from chatbot import ChatbotManager
from utils import (
    format_timestamp,
    truncate_text,
    validate_user_id,
    get_memory_category_icon,
)
from config import PAGE_TITLE, PAGE_ICON

st.set_page_config(
    page_title=PAGE_TITLE,
    page_icon=PAGE_ICON,
    layout="wide",
    initial_sidebar_state="expanded",
)


def init_session_state():
    """Inicializa el estado de la sesión."""
    defaults = {
        "current_user": None,
        "current_chat": None,
        "chatbot": None,
        "memory_manager": None,
        "chat_history": [],
        "show_memories": False,
    }
    for key, val in defaults.items():
        if key not in st.session_state:
            st.session_state[key] = val


def user_selection_sidebar():
    """Sidebar para selección/creación de usuarios."""
    st.sidebar.header("👤 Usuario")
    existing_users = UserManager.get_users()

    if existing_users:
        selected_user = st.sidebar.selectbox(
            "Seleccionar usuario:",
            [""] + existing_users,
            key="user_selector",
        )
        if selected_user and selected_user != st.session_state.current_user:
            st.session_state.current_user = selected_user
            st.session_state.chatbot = ChatbotManager.get_chatbot(selected_user)
            st.session_state.memory_manager = ModernMemoryManager(selected_user)
            st.session_state.current_chat = None
            st.session_state.chat_history = []
            st.rerun()
    else:
        st.sidebar.info("No hay usuarios creados")

    with st.sidebar.expander("Crear nuevo usuario", expanded=not existing_users):
        new_user_id = st.text_input(
            "ID de usuario:",
            placeholder="usuario123",
            help="Solo letras, números, - y _",
            key="new_user_input",
        )
        if st.button("Crear Usuario", type="primary", key="create_user_btn"):
            if not new_user_id:
                st.error("Ingresa un ID de usuario")
            elif not validate_user_id(new_user_id):
                st.error("ID inválido. Solo letras, números, - y _")
            elif UserManager.user_exists(new_user_id):
                st.error("El usuario ya existe")
            else:
                if UserManager.create_user(new_user_id):
                    st.session_state.current_user = new_user_id
                    st.session_state.chatbot = ChatbotManager.get_chatbot(new_user_id)
                    st.session_state.memory_manager = ModernMemoryManager(new_user_id)
                    st.session_state.current_chat = None
                    st.session_state.chat_history = []
                    st.success(f"Usuario '{new_user_id}' creado")
                    st.rerun()
                else:
                    st.error("Error creando usuario")


def chat_history_sidebar():
    """Sidebar estilo ChatGPT con historial de chats."""
    if not st.session_state.current_user:
        return

    st.sidebar.header("💬 Chats")
    memory_manager = st.session_state.memory_manager

    if st.sidebar.button("➕ Nuevo Chat", type="primary", use_container_width=True):
        new_chat_id = memory_manager.create_new_chat()
        st.session_state.current_chat = new_chat_id
        st.session_state.chat_history = []
        st.rerun()

    st.sidebar.markdown("---")

    chats = memory_manager.get_user_chats()
    if chats:
        st.sidebar.subheader("Historial")
        for chat in chats:
            chat_id = chat["chat_id"]
            title = chat["title"]
            message_count = chat.get("message_count", 0)
            updated_at = format_timestamp(chat["updated_at"])

            chat_container = st.sidebar.container()
            with chat_container:
                col1, col2 = st.columns([4, 1])
                with col1:
                    is_active = st.session_state.current_chat == chat_id
                    button_args = {
                        "label": f"💬 {truncate_text(title, 25)}",
                        "key": f"chat_{chat_id}",
                        "help": f"Mensajes: {message_count} | Actualizado: {updated_at}",
                        "use_container_width": True,
                    }
                    if is_active:
                        button_args["type"] = "secondary"
                    if st.button(**button_args):
                        if st.session_state.current_chat != chat_id:
                            st.session_state.current_chat = chat_id
                            st.session_state.chat_history = (
                                st.session_state.chatbot.get_conversation_history(
                                    chat_id
                                )
                            )
                            st.rerun()
                with col2:
                    if st.button("🗑️", key=f"delete_{chat_id}", help="Eliminar chat"):
                        if memory_manager.delete_chat(chat_id):
                            if st.session_state.chatbot:
                                st.session_state.chatbot.delete_chat_from_langgraph(
                                    chat_id
                                )
                            if st.session_state.current_chat == chat_id:
                                st.session_state.current_chat = None
                                st.session_state.chat_history = []
                            st.rerun()

        st.sidebar.markdown(f"**Total de chats:** {len(chats)}")
    else:
        st.sidebar.info(
            "No hay chats todavía.\nHaz clic en 'Nuevo Chat' para comenzar."
        )


def main_chat_interface():
    """Interfaz principal de chat estilo ChatGPT."""
    if not st.session_state.current_user:
        st.title(PAGE_TITLE)
        st.info("👈 Selecciona o crea un usuario en la barra lateral para comenzar")
        return

    chatbot = st.session_state.chatbot
    if not chatbot:
        st.error("Error inicializando chatbot")
        return

    if not st.session_state.current_chat:
        col1, col2, col3 = st.columns([1, 2, 1])
        with col2:
            st.markdown("<div style='text-align: center;'>", unsafe_allow_html=True)
            st.title("🤖 Asistente IA")
            st.markdown(f"**Hola, {st.session_state.current_user}!**")
            st.markdown("¿En qué puedo ayudarte hoy?")
            st.markdown("### Puedes preguntarme sobre:")
            st.markdown(
                """
            - 💼 **Trabajo y proyectos**
            - 📚 **Aprender algo nuevo**
            - 🤔 **Resolver problemas**
            - 💡 **Ideas creativas**
            - 📋 **Planificación y tareas**
            """
            )
            st.markdown("</div>", unsafe_allow_html=True)

        user_input = st.chat_input("Comienza una nueva conversación...")
        if user_input:
            memory_manager = st.session_state.memory_manager
            new_chat_id = memory_manager.create_new_chat(user_input)
            st.session_state.current_chat = new_chat_id
            process_user_message(user_input)
        return

    current_chat_info = st.session_state.memory_manager.get_chat_info(
        st.session_state.current_chat
    )
    if not current_chat_info:
        st.error("Chat no encontrado")
        return

    st.title(f"💬 {current_chat_info['title']}")
    st.caption(f"Usuario: {st.session_state.current_user}")

    if not st.session_state.chat_history:
        st.session_state.chat_history = chatbot.get_conversation_history(
            st.session_state.current_chat
        )

    chat_container = st.container()
    with chat_container:
        if st.session_state.chat_history:
            for message in st.session_state.chat_history:
                timestamp = format_timestamp(message.get("timestamp", ""))
                role = "user" if message["role"] == "user" else "assistant"
                with st.chat_message(role):
                    st.write(message["content"])
                    if timestamp:
                        st.caption(f"📅 {timestamp}")
        else:
            st.info("Comienza la conversación escribiendo un mensaje.")

    user_input = st.chat_input("Escribe tu mensaje aquí...")
    if user_input:
        process_user_message(user_input)


def process_user_message(user_input: str):
    """Procesa un mensaje del usuario."""
    with st.chat_message("user"):
        st.write(user_input)
        st.caption(f"📅 {format_timestamp(datetime.now().isoformat())}")

    with st.spinner("Pensando..."):
        response = st.session_state.chatbot.chat(
            user_input, st.session_state.current_chat
        )

    if response["success"]:
        with st.chat_message("assistant"):
            st.write(response["response"])
            caption_parts = [f"📅 {format_timestamp(datetime.now().isoformat())}"]
            if response.get("memories_used", 0) > 0:
                caption_parts.append(f"🧠 {response['memories_used']} memorias")
            if response.get("context_optimized"):
                caption_parts.append("⚡ Optimizado")
            st.caption(" | ".join(caption_parts))

        st.session_state.memory_manager.update_chat_metadata(
            st.session_state.current_chat,
            increment_messages=True,
        )

        st.session_state.chat_history = (
            st.session_state.chatbot.get_conversation_history(
                st.session_state.current_chat
            )
        )
        st.rerun()
    else:
        st.error(f"Error: {response['error']}")


def show_memory_interface(container=st):
    """Interfaz para mostrar memorias vectoriales."""
    container.subheader("🧠 Memoria Vectorial")
    if container.button("Cerrar", key="close_memories"):
        st.session_state.show_memories = False
        st.rerun()
    if not st.session_state.memory_manager:
        container.error("No hay gestor de memoria disponible")
        return

    memories = st.session_state.memory_manager.get_all_vector_memories()
    if not memories:
        container.info(
            "No hay memorias guardadas todavía. El sistema guardará automáticamente información importante de tus conversaciones."
        )
        return

    col1, col2, col3 = container.columns(3)
    with col1:
        st.metric("Total Memorias", len(memories))
    with col2:
        categories = [
            mem["metadata"].get("category", "sin_categoria") for mem in memories
        ]
        st.metric("Categorías", len(set(categories)))
    with col3:
        high_importance = sum(
            1 for mem in memories if mem["metadata"].get("importance", 0) >= 4
        )
        st.metric("Alta Importancia", high_importance)

    categories = list(
        set(mem["metadata"].get("category", "sin_categoria") for mem in memories)
    )
    selected_category = container.selectbox(
        "Filtrar por categoría:",
        ["Todas"] + sorted(categories),
    )

    filtered_memories = memories
    if selected_category != "Todas":
        filtered_memories = [
            mem
            for mem in memories
            if mem["metadata"].get("category") == selected_category
        ]

    filtered_memories.sort(
        key=lambda x: (
            x["metadata"].get("importance", 0),
            x["metadata"].get("timestamp", ""),
        ),
        reverse=True,
    )

    container.write(f"Mostrando {len(filtered_memories)} de {len(memories)} memorias")
    for memory in filtered_memories:
        category = memory["metadata"].get("category", "sin_categoria")
        timestamp = memory["metadata"].get("timestamp", "")
        importance = memory["metadata"].get("importance", 0)

        title_parts = [
            get_memory_category_icon(category),
            truncate_text(memory["content"], 60),
        ]
        if importance > 0:
            title_parts.append(f"({'⭐' * importance})")
        title = " ".join(title_parts)

        with container.expander(title, expanded=False):
            st.write(memory["content"])
            col1, col2, col3 = st.columns(3)
            with col1:
                st.caption(f"**Categoría:** {category}")
            with col2:
                if importance > 0:
                    st.caption(f"**Importancia:** {'⭐' * importance}")
            with col3:
                st.caption(f"**Fecha:** {format_timestamp(timestamp)}")


def main():
    """Función principal de la aplicación."""
    init_session_state()
    user_selection_sidebar()

    if st.session_state.current_user:
        chat_history_sidebar()
        st.sidebar.markdown("---")
        st.sidebar.info(f"**Usuario:** {st.session_state.current_user}")

        if st.sidebar.button("🧠 Ver Todas las Memorias", use_container_width=True):
            st.session_state.show_memories = True

    if st.session_state.show_memories:
        chat_col, mem_col = st.columns([3, 2])
        with chat_col:
            main_chat_interface()
        with mem_col:
            show_memory_interface(container=mem_col)
    else:
        main_chat_interface()


if __name__ == "__main__":
    main()
