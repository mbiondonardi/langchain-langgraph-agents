"""Script de ingesta para indexar contratos PDF en ChromaDB."""

import shutil
from pathlib import Path
from langchain_community.document_loaders import PyPDFDirectoryLoader
from langchain_community.vectorstores import Chroma
from langchain_huggingface import HuggingFaceEmbeddings
from langchain_text_splitters import RecursiveCharacterTextSplitter

from config import CHROMA_DB_PATH, CONTRACTS_DIR, EMBEDDING_MODEL, HF_TOKEN


def build_vectorstore(force_rebuild: bool = True) -> Chroma:
    contracts_path = Path(CONTRACTS_DIR)
    chroma_path = Path(CHROMA_DB_PATH)

    if not contracts_path.exists():
        raise FileNotFoundError(
            f"No se encontró el directorio de contratos: {contracts_path}"
        )

    loader = PyPDFDirectoryLoader(str(contracts_path))
    documentos = loader.load()

    if not documentos:
        raise ValueError(f"No se encontraron archivos PDF en {contracts_path}.")

    print(f"Se cargaron {len(documentos)} páginas desde {contracts_path}.")

    text_splitter = RecursiveCharacterTextSplitter(
        chunk_size=5000,
        chunk_overlap=1000,
    )
    docs_split = text_splitter.split_documents(documentos)
    print(f"Se crearon {len(docs_split)} fragmentos de texto.")

    if force_rebuild and chroma_path.exists():
        shutil.rmtree(chroma_path)

    model_kwargs = {"token": HF_TOKEN} if HF_TOKEN else {}
    embeddings = HuggingFaceEmbeddings(
        model_name=EMBEDDING_MODEL,
        model_kwargs=model_kwargs,
    )

    vectorstore = Chroma.from_documents(
        docs_split,
        embedding=embeddings,
        persist_directory=str(chroma_path),
    )

    print(f"Base vectorial ChromaDB creada correctamente en: {chroma_path}")
    return vectorstore


if __name__ == "__main__":
    build_vectorstore(force_rebuild=True)
