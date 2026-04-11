"""
rag/vector_store.py

Manages persistence of document chunks to ChromaDB and retrieves
top context matches using SentenceTransformer embeddings.
"""

from __future__ import annotations

import uuid
from typing import List, Dict, Any

import chromadb
from chromadb.config import Settings
from sentence_transformers import SentenceTransformer

from core.logger import get_logger

logger = get_logger(__name__)


class LocalChromaStore:
    def __init__(self, collection_name: str = "finverse_compliance"):
        logger.info(f"Initializing LocalChromaStore for '{collection_name}'...")
        # Persist vectors locally in backend/.chroma
        self.client = chromadb.PersistentClient(path="./.chroma", settings=Settings(anonymized_telemetry=False))
        self.collection_name = collection_name
        self.collection = self.client.get_or_create_collection(name=self.collection_name)
        
        # Load embedding model. 'all-MiniLM-L6-v2' is extremely fast and effective.
        self.embedder = SentenceTransformer("all-MiniLM-L6-v2")

    def embed_texts(self, texts: List[str]) -> List[List[float]]:
        # sentence-transformers returns a numpy array or tensor, convert to list of floats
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
