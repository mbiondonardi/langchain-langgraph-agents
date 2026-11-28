from pathlib import Path
from langchain_community.vectorstores import Chroma
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_huggingface import HuggingFaceEmbeddings
from langchain_core.prompts import PromptTemplate
from langchain_core.runnables import RunnablePassthrough
from langchain_core.output_parsers import StrOutputParser
from langchain_classic.retrievers.multi_query import MultiQueryRetriever
from langchain_classic.retrievers import EnsembleRetriever
import streamlit as st

from config import (
    CHROMA_DB_PATH,
    EMBEDDING_MODEL,
    ENABLE_HYBRID_SEARCH,
    GENERATION_MODEL,
    GOOGLE_API_KEY,
    HF_TOKEN,
    MMR_DIVERSITY_LAMBDA,
    MMR_FETCH_K,
    QUERY_MODEL,
    SEARCH_K,
    SEARCH_TYPE,
    SIMILARITY_THRESHOLD,
)
from prompts import MULTI_QUERY_PROMPT, RAG_TEMPLATE


@st.cache_resource
def initialize_rag_system():
    if not GOOGLE_API_KEY:
        raise ValueError(
            "Falta la variable de entorno GOOGLE_API_KEY. Configúrala en tu archivo .env."
        )

    if not Path(CHROMA_DB_PATH).exists():
        raise FileNotFoundError(
            f"No se encontró la base vectorial en '{CHROMA_DB_PATH}'. "
            "Ejecuta primero `python ingest.py` para indexar los contratos."
        )

    model_kwargs = {"token": HF_TOKEN} if HF_TOKEN else {}

    vectorstore = Chroma(
        embedding_function=HuggingFaceEmbeddings(
            model_name=EMBEDDING_MODEL,
            model_kwargs=model_kwargs,
        ),
        persist_directory=CHROMA_DB_PATH,
    )

    llm_queries = ChatGoogleGenerativeAI(
        model=QUERY_MODEL, temperature=0, api_key=GOOGLE_API_KEY
    )
    llm_generation = ChatGoogleGenerativeAI(
        model=GENERATION_MODEL, temperature=0, api_key=GOOGLE_API_KEY
    )

    base_retriever = vectorstore.as_retriever(
        search_type=SEARCH_TYPE,
        search_kwargs={
            "k": SEARCH_K,
            "lambda_mult": MMR_DIVERSITY_LAMBDA,
            "fetch_k": MMR_FETCH_K,
        },
    )

    similarity_retriever = vectorstore.as_retriever(
        search_type="similarity",
        search_kwargs={"k": SEARCH_K},
    )

    multi_query_prompt = PromptTemplate.from_template(MULTI_QUERY_PROMPT)

    mmr_multi_retriever = MultiQueryRetriever.from_llm(
        retriever=base_retriever,
        llm=llm_queries,
        prompt=multi_query_prompt,
    )

    if ENABLE_HYBRID_SEARCH:
        ensemble_retriever = EnsembleRetriever(
            retrievers=[mmr_multi_retriever, similarity_retriever],
            weights=[0.7, 0.3],
            similarity_threshold=SIMILARITY_THRESHOLD,
        )
        final_retriever = ensemble_retriever
    else:
        final_retriever = mmr_multi_retriever

    prompt = PromptTemplate.from_template(RAG_TEMPLATE)

    def format_docs(docs):
        formatted = []
        for i, doc in enumerate(docs, 1):
            header = f"[Fragmento {i}]"
            if doc.metadata:
                if "source" in doc.metadata:
                    source = Path(doc.metadata["source"]).name
                    header += f" - Fuente: {source}"
                if "page" in doc.metadata:
                    header += f" - Página: {doc.metadata['page']}"
            content = doc.page_content.strip()
            formatted.append(f"{header}\n{content}")
        return "\n\n".join(formatted)

    rag_chain = (
        {
            "context": final_retriever | format_docs,
            "question": RunnablePassthrough(),
        }
        | prompt
        | llm_generation
        | StrOutputParser()
    )

    return rag_chain, mmr_multi_retriever


def query_rag(question: str):
    try:
        rag_chain, retriever = initialize_rag_system()
        response = rag_chain.invoke(question)
        docs = retriever.invoke(question)

        docs_info = []
        for i, doc in enumerate(docs[:SEARCH_K], 1):
            source_raw = doc.metadata.get("source", "No especificada")
            source_name = (
                Path(source_raw).name if source_raw != "No especificada" else source_raw
            )
            docs_info.append(
                {
                    "fragmento": i,
                    "contenido": (
                        doc.page_content[:1000] + "..."
                        if len(doc.page_content) > 1000
                        else doc.page_content
                    ),
                    "fuente": source_name,
                    "pagina": doc.metadata.get("page", "No especificada"),
                }
            )

        return response, docs_info

    except Exception as e:
        return f"Error al procesar la consulta: {str(e)}", []


def get_retriever_info():
    """Obtiene información sobre la configuración del retriever."""
    return {
        "tipo": f"{SEARCH_TYPE.upper()} + MultiQuery"
        + (" + Hybrid" if ENABLE_HYBRID_SEARCH else ""),
        "documentos": SEARCH_K,
        "diversidad": MMR_DIVERSITY_LAMBDA,
        "candidatos": MMR_FETCH_K,
        "umbral": SIMILARITY_THRESHOLD if ENABLE_HYBRID_SEARCH else "N/A",
    }
