"""
rag/vector_store.py

Manages persistence of document chunks to ChromaDB and retrieves
top context matches using SentenceTransformer embeddings.
"""

from __future__ import annotations

import uuid
from typing import List, Dict, Any

from core.logger import get_logger

logger = get_logger(__name__)

try:
    import chromadb
    from chromadb.config import Settings
    from sentence_transformers import SentenceTransformer
    CHROMA_AVAILABLE = True
except ImportError:
    CHROMA_AVAILABLE = False
    logger.warning("chromadb or sentence_transformers missing. Falling back to MockVectorStore due to environment constraints.")

class LocalChromaStore:
    def __init__(self, collection_name: str = "finverse_compliance"):
        logger.info(f"Initializing LocalChromaStore for '{collection_name}'...")
        if not CHROMA_AVAILABLE:
            self.collection_name = collection_name
            return
            
        # Persist vectors locally in backend/.chroma
        self.client = chromadb.PersistentClient(path="./.chroma", settings=Settings(anonymized_telemetry=False))
        self.collection_name = collection_name
        self.collection = self.client.get_or_create_collection(name=self.collection_name)
        
        # Load embedding model
        self.embedder = SentenceTransformer("all-MiniLM-L6-v2")

    def embed_texts(self, texts: List[str]) -> List[List[float]]:
        if not CHROMA_AVAILABLE:
            return [[0.0] * 384 for _ in texts]
        embeddings_arr = self.embedder.encode(texts, convert_to_numpy=True)
        return embeddings_arr.tolist()

    async def add_chunks(self, chunks: List[Dict[str, Any]]):
        """
        Adds text chunks with metadata to ChromaDB.
        """
        if not chunks:
            return

        texts = [c["text"] for c in chunks]
        metadatas = [c["metadata"] for c in chunks]
        ids = [str(uuid.uuid4()) for _ in chunks]

        # Embed asynchronously by wrapping CPU bound task
        import asyncio
        loop = asyncio.get_running_loop()
        embeddings = await loop.run_in_executor(None, self.embed_texts, texts)

        if not CHROMA_AVAILABLE:
            logger.info(f"[VectorStore] Mock: Skipped adding {len(chunks)} chunks.")
            return

        self.collection.add(
            documents=texts,
            embeddings=embeddings,
            metadatas=metadatas,
            ids=ids
        )
        logger.info(f"[VectorStore] Added {len(chunks)} chunks to collection '{self.collection_name}'.")

    async def retrieve(self, query: str, top_k: int = 4) -> List[Dict[str, Any]]:
        """
        Retrieves top_k context chunks.
        """
        if not CHROMA_AVAILABLE:
            return [{"text": "Mock compliance guidance indicating cautious spending.", "source": "mock_policy"}]

        import asyncio
        loop = asyncio.get_running_loop()
        query_embedding = await loop.run_in_executor(None, self.embed_texts, [query])
        
        # ChromaDB API call is very fast, blocking ok here
        results = self.collection.query(
            query_embeddings=query_embedding,
            n_results=top_k
        )

        retrieved_chunks = []
        if results and results["documents"]:
            docs = results["documents"][0]
            metas = results["metadatas"][0] if results.get("metadatas") else [{}] * len(docs)
            for d, m in zip(docs, metas):
                retrieved_chunks.append({
                    "text": d,
                    "source": m.get("source", "unknown")
                })

        return retrieved_chunks

# Global Singleton
vector_store = LocalChromaStore()
