import sqlite3
from operator import add
from typing import TypedDict, Optional, List, Annotated
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_core.prompts import ChatPromptTemplate
from langgraph.graph import StateGraph, START, END
from langgraph.checkpoint.sqlite import SqliteSaver

from config import CHROMADB_PATH, GOOGLE_API_KEY, HELPDESK_DB_PATH, LLM_MODEL
from rag_system import VectorRAGSystem


class HelpdeskState(TypedDict):
    consulta: str
    categoria: str  # "automatico" o "escalado"
    respuesta_rag: Optional[str]
    confianza: float
    fuentes: List[str]
    contexto_rag: Optional[str]
    requiere_humano: bool
    respuesta_humano: Optional[str]
    respuesta_final: Optional[str]
    historial: Annotated[List[str], add]


class HelpdeskGraph:
    """Grafo del sistema Helpdesk con LangGraph y Human-in-the-Loop."""

    def __init__(self):
        self.llm = ChatGoogleGenerativeAI(
            model=LLM_MODEL,
            temperature=0.1,
            api_key=GOOGLE_API_KEY,
        )
        self.rag = VectorRAGSystem(chroma_path=CHROMADB_PATH)
        self.graph = None

    def procesar_rag(self, state):
        """Busca el contexto de la consulta utilizando el sistema RAG."""
        consulta = state["consulta"]
        resultado = self.rag.buscar(consulta)
        return {
            "respuesta_rag": resultado["respuesta"],
            "confianza": resultado["confianza"],
            "fuentes": resultado["fuentes"],
            "contexto_rag": resultado["respuesta"],
            "historial": [
                "RAG ejecutado con MultiQueryRetriever",
                f"Confianza: {resultado['confianza']}",
                f"Fuentes consultadas: {len(resultado['fuentes'])}",
            ],
        }

    def clasificar_con_contexto(self, state):
        """Clasifica la consulta para responder automáticamente o escalar con el contexto del RAG."""
        consulta = state["consulta"]
        contexto_rag = state.get("contexto_rag", "")
        confianza = state.get("confianza", 0)

        prompt = ChatPromptTemplate.from_template(
            """Analiza esta consulta de helpdesk y decide si puede responderse automáticamente o necesita escalado:

CONSULTA DEL USUARIO: {consulta}

INFORMACIÓN ENCONTRADA EN LA BASE DE CONOCIMIENTO:
{contexto_rag}

CONFIANZA DE LA BÚSQUEDA: {confianza}

Criterios de decisión:
- AUTOMATICO: Si la información de la BD responde completamente la consulta, 
  tiene buena confianza (>0.6), y es un tema estándar/procedimiento conocido
  
- ESCALADO: Si la información es insuficiente, confianza baja, problema complejo/único,
  requiere acceso a sistemas internos, o involucra decisiones de negocio

Responde solo con "automatico" o "escalado" y una breve justificación (máximo 20 palabras):"""
        )

        try:
            response = self.llm.invoke(
                prompt.format(
                    consulta=consulta,
                    contexto_rag=contexto_rag,
                    confianza=confianza,
                )
            )

            content = response.content.strip().lower()

            if "automatico" in content or "automático" in content:
                categoria = "automatico"
            elif "escalado" in content:
                categoria = "escalado"
            else:
                categoria = "automatico" if confianza >= 0.60 else "escalado"

            return {
                "categoria": categoria,
                "historial": [
                    f"Clasificación con contexto: {categoria}",
                    f"Justificación: {response.content}",
                ],
            }
        except Exception:
            categoria = "automatico" if confianza >= 0.60 else "escalado"
            return {
                "categoria": categoria,
                "historial": [
                    f"Error en la clasificación, usando confianza: {confianza}"
                ],
            }

    def preparar_escalado(self, state):
        """Prepara el escalado a un agente humano."""
        return {
            "requiere_humano": True,
            "historial": ["Escalado a agente humano - esperando intervención."],
        }

    def procesar_respuesta_humano(self, state):
        """Procesa la respuesta proporcionada por el agente humano."""
        respuesta_humano = state.get("respuesta_humano", "")

        if respuesta_humano:
            return {
                "respuesta_final": respuesta_humano,
                "historial": ["Agente humano proporcionó respuesta."],
            }

        return {"historial": ["Esperando respuesta del agente humano"]}

    def generar_respuesta_final(self, state):
        """Genera la respuesta final del sistema al ticket del usuario."""
        if state.get("respuesta_final"):
            return {
                "historial": ["Respuesta final proporcionada por agente humano."]
            }

        respuesta_rag = state.get("respuesta_rag", "")
        fuentes = state.get("fuentes", [])

        respuesta_final = respuesta_rag
        if fuentes:
            fuentes_texto = ", ".join(fuentes)
            respuesta_final += f"\n\nFuentes consultadas: {fuentes_texto}"

        return {
            "respuesta_final": respuesta_final,
            "historial": ["Respuesta final generada automáticamente."],
        }

    def decidir_desde_clasificacion(self, state):
        """Decide hacia dónde ir después de la clasificación con contexto RAG."""
        categoria = state.get("categoria", "escalado")
        return "respuesta_final" if categoria == "automatico" else "escalado"

    def decidir_desde_humano(self, state):
        """Decide si continuar o esperar respuesta humana."""
        respuesta_humano = state.get("respuesta_humano", "")
        return "procesar_humano" if respuesta_humano else "esperar"

    def crear_grafo(self):
        """Crea el grafo de LangGraph con los nodos y control de flujo."""
        graph = StateGraph(HelpdeskState)

        graph.add_node("rag", self.procesar_rag)
        graph.add_node("clasificar", self.clasificar_con_contexto)
        graph.add_node("escalado", self.preparar_escalado)
        graph.add_node("respuesta_final", self.generar_respuesta_final)
        graph.add_node("procesar_humano", self.procesar_respuesta_humano)

        graph.add_edge(START, "rag")
        graph.add_edge("rag", "clasificar")

        graph.add_conditional_edges(
            "clasificar",
            self.decidir_desde_clasificacion,
            {
                "respuesta_final": "respuesta_final",
                "escalado": "escalado",
            },
        )

        graph.add_conditional_edges(
            "escalado",
            self.decidir_desde_humano,
            {
                "procesar_humano": "procesar_humano",
                "esperar": END,
            },
        )

        graph.add_edge("procesar_humano", END)
        graph.add_edge("respuesta_final", END)

        self.graph = graph
        return graph

    def compilar(self):
        """Compila el grafo con checkpointer SQLite."""
        if not self.graph:
            self.crear_grafo()

        conn = sqlite3.connect(HELPDESK_DB_PATH, check_same_thread=False)
        checkpointer = SqliteSaver(conn)

        return self.graph.compile(
            checkpointer=checkpointer,
            interrupt_before=["procesar_humano"],
        )


def crear_helpdesk():
    helpdesk = HelpdeskGraph()
    return helpdesk.compilar()
