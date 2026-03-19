import os
import logging
import chromadb
from chromadb.config import Settings
from sentence_transformers import SentenceTransformer
from django.conf import settings

logger = logging.getLogger(__name__)

class RAGService:
    _instance = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super(RAGService, cls).__new__(cls)
            cls._instance._initialize()
        return cls._instance

    def _initialize(self):
        self.embedding_model_name = "intfloat/multilingual-e5-base"
        logger.info(f"Loading embedding model {self.embedding_model_name}...")
        try:
            self.embedding_model = SentenceTransformer(self.embedding_model_name)
        except Exception as e:
            logger.error(f"Failed to load sentence transformer: {e}")
            self.embedding_model = None
            
        db_dir = getattr(settings, 'CHROMA_DB_DIR', os.path.join(settings.BASE_DIR, 'chroma_db'))
        logger.info(f"Connecting to ChromaDB at {db_dir}...")
        
        os.makedirs(db_dir, exist_ok=True)
        
        try:
            self.chroma_client = chromadb.PersistentClient(path=str(db_dir), settings=Settings(anonymized_telemetry=False))
            self.collection_name = "onco-p"
            try:
                self.collection = self.chroma_client.get_collection(self.collection_name)
            except ValueError:
                self.collection = self.chroma_client.create_collection(self.collection_name)
        except Exception as e:
            logger.error(f"Failed to init ChromaDB: {e}")
            self.chroma_client = None
            self.collection = None

    def retrieve_context(self, question_en, top_k=5):
        """Retrieves chunks from ChromaDB. Returns (context_string, sources_list)."""
        if not self.embedding_model or not self.collection:
            return "RAG Service is not fully initialized.", []
            
        prefixed = f"query: {question_en}"
        embedding = self.embedding_model.encode(prefixed).tolist()

        try:
            results = self.collection.query(
                query_embeddings=[embedding],
                n_results=top_k,
                include=["documents", "metadatas", "distances"]
            )
            
            if not results.get("documents") or not results["documents"][0]:
                return "No context found.", []

            chunks = results["documents"][0]
            metadatas = results["metadatas"][0]

            context_parts = []
            sources = set()
            for chunk, meta in zip(chunks, metadatas):
                source = meta.get("source", "unknown")
                sources.add(source)
                context_parts.append(f"[Source: {source}]\n{chunk}")
                
            return "\n\n---\n\n".join(context_parts), list(sources)
        except Exception as e:
            logger.error(f"Error retrieving context from ChromaDB: {e}")
            return "", []

# Create singleton instance
rag_service = RAGService()
