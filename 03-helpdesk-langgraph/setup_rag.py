import hashlib
import shutil
from typing import List
from pathlib import Path
from langchain_community.document_loaders import DirectoryLoader, TextLoader
from langchain_community.vectorstores import Chroma
from langchain_huggingface import HuggingFaceEmbeddings
from langchain_classic.text_splitter import RecursiveCharacterTextSplitter
from langchain_core.documents import Document

from config import CHROMADB_PATH, DOCS_PATH, EMBEDDINGS_MODEL, HF_TOKEN


class DocumentProcessor:
    """Procesador de documentos para el sistema RAG."""

    def __init__(self, docs_path: str = DOCS_PATH, chroma_path: str = CHROMADB_PATH):
        self.docs_path = Path(docs_path)
        self.chroma_path = Path(chroma_path)
        model_kwargs = {"token": HF_TOKEN} if HF_TOKEN else {}
        self.embeddings = HuggingFaceEmbeddings(
            model_name=EMBEDDINGS_MODEL,
            model_kwargs=model_kwargs,
        )
        self.text_splitter = RecursiveCharacterTextSplitter(
            chunk_size=1000,
            chunk_overlap=200,
            length_function=len,
            separators=["\n\n", "\n", ".", "!", "?", ",", " ", ""],
        )

    def load_documents(self) -> List[Document]:
        """Carga documentos markdown del directorio docs."""
        print(f"📚 Cargando documentos desde {self.docs_path}")

        loader = DirectoryLoader(
            str(self.docs_path),
            glob="*.md",
            loader_cls=TextLoader,
            loader_kwargs={"encoding": "utf-8"},
        )

        documents = loader.load()

        for doc in documents:
            filename = Path(doc.metadata["source"]).stem
            doc.metadata.update(
                {
                    "filename": filename,
                    "doc_type": self._get_doc_type(filename),
                    "doc_id": self._generate_doc_id(doc.page_content),
                }
            )

        print(f"✅ Cargados {len(documents)} documentos")
        return documents

    def _get_doc_type(self, filename: str) -> str:
        """Determina el tipo de documento basado en el nombre."""
        lower_name = filename.lower()
        if "faq" in lower_name:
            return "faq"
        if "manual" in lower_name:
            return "manual"
        if "troubleshooting" in lower_name or "resolucion" in lower_name:
            return "troubleshooting"
        return "general"

    def _generate_doc_id(self, content: str) -> str:
        """Genera un ID único para el documento."""
        return hashlib.md5(content.encode()).hexdigest()[:8]

    def split_documents(self, documents: List[Document]) -> List[Document]:
        """Divide documentos en chunks más pequeños."""
        print("✂️  Dividiendo documentos en chunks...")

        chunks = self.text_splitter.split_documents(documents)

        for i, chunk in enumerate(chunks):
            chunk.metadata.update(
                {
                    "chunk_id": i,
                    "chunk_size": len(chunk.page_content),
                }
            )

        print(f"✅ Creados {len(chunks)} chunks")
        return chunks

    def create_vectorstore(self, documents: List[Document]) -> Chroma:
        """Crea el vectorstore con ChromaDB."""
        print("🔄 Creando vectorstore con ChromaDB...")

        if self.chroma_path.exists():
            shutil.rmtree(self.chroma_path)

        vectorstore = Chroma.from_documents(
            documents=documents,
            embedding=self.embeddings,
            persist_directory=str(self.chroma_path),
            collection_name="helpdesk_knowledge",
        )

        print(f"✅ Vectorstore creado en {self.chroma_path}")
        print(f"📊 Total de vectores: {len(documents)}")
        return vectorstore

    def load_existing_vectorstore(self) -> Chroma:
        """Carga vectorstore existente."""
        if not self.chroma_path.exists():
            raise FileNotFoundError(f"Vectorstore no encontrado en {self.chroma_path}")

        return Chroma(
            persist_directory=str(self.chroma_path),
            embedding_function=self.embeddings,
            collection_name="helpdesk_knowledge",
        )

    def setup_rag_system(self, force_rebuild: bool = False):
        """Configura el sistema RAG completo."""
        print("🚀 Configurando sistema RAG...")

        if self.chroma_path.exists() and not force_rebuild:
            print("📦 Vectorstore existente encontrado")
            return self.load_existing_vectorstore()

        documents = self.load_documents()
        if not documents:
            print("⚠️  No se encontraron documentos para procesar")
            return None

        chunks = self.split_documents(documents)
        vectorstore = self.create_vectorstore(chunks)

        print("✅ Sistema RAG configurado exitosamente")
        return vectorstore

    def test_search(self, vectorstore: Chroma, query: str = "resetear contraseña"):
        """Prueba la funcionalidad de búsqueda."""
        print(f"\n🔍 Probando búsqueda: '{query}'")

        results = vectorstore.similarity_search(query, k=3)
        for i, doc in enumerate(results, 1):
            print(f"\n📄 Resultado {i}:")
            print(f"Tipo: {doc.metadata.get('doc_type', 'unknown')}")
            print(f"Archivo: {doc.metadata.get('filename', 'unknown')}")
            print(f"Contenido: {doc.page_content[:200]}...")

        return results


def main():
    """Función principal para configurar RAG."""
    print("🎧 Configuración RAG - Helpdesk 2.0")
    print("=" * 40)

    processor = DocumentProcessor(docs_path=DOCS_PATH, chroma_path=CHROMADB_PATH)
    vectorstore = processor.setup_rag_system(force_rebuild=True)

    if vectorstore:
        test_queries = [
            "resetear contraseña",
            "error 500",
            "cancelar suscripción",
            "aplicación lenta",
        ]
        for query in test_queries:
            processor.test_search(vectorstore, query)

    print("\n✅ Configuración completada")


if __name__ == "__main__":
    main()
