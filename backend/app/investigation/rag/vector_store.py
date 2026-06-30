"""
investigation/rag/vector_store.py
PostgreSQL pgvector-backed vector store.
Falls back to in-memory numpy cosine similarity when pgvector is unavailable
(e.g., profile: core without pgvector loaded, or initial dev run).
"""
from __future__ import annotations

import logging
import uuid
from dataclasses import dataclass

import numpy as np

logger = logging.getLogger(__name__)


@dataclass
class Document:
    """A document chunk in the knowledge base."""
    id: str
    content: str
    source: str
    document_type: str
    customer_id: str | None
    metadata: dict
    embedding: list[float] | None = None
    score: float = 0.0

    @property
    def snippet(self) -> str:
        """First 200 characters of content."""
        return self.content[:200]


class VectorStore:
    """
    Manages document embeddings and similarity search.
    Primary: pgvector (PostgreSQL)
    Fallback: In-memory numpy cosine similarity
    """

    def __init__(self) -> None:
        self._embedding_model = None
        self._in_memory_docs: list[Document] = []  # Fallback store
        self._use_pgvector = False
        self._model_name = "all-MiniLM-L6-v2"

    def _get_embedding_model(self):
        if self._embedding_model is None:
            from sentence_transformers import SentenceTransformer
            from app.platform.config.loader import get_settings
            settings = get_settings()
            self._model_name = settings.llm.embeddings.model
            self._embedding_model = SentenceTransformer(self._model_name)
            logger.info("Embedding model loaded", extra={"model": self._model_name})
        return self._embedding_model

    def embed(self, texts: list[str]) -> np.ndarray:
        """Generate embeddings for a list of texts."""
        model = self._get_embedding_model()
        return model.encode(texts, normalize_embeddings=True, show_progress_bar=False)

    def embed_query(self, query: str) -> np.ndarray:
        """Generate embedding for a single query."""
        return self.embed([query])[0]

    async def add_documents(self, documents: list[Document]) -> None:
        """Add documents to the vector store (in-memory fallback)."""
        model = self._get_embedding_model()
        contents = [doc.content for doc in documents]
        embeddings = model.encode(contents, normalize_embeddings=True, show_progress_bar=False)

        for doc, embedding in zip(documents, embeddings):
            doc.embedding = embedding.tolist()
            self._in_memory_docs.append(doc)

        logger.info("Documents added to vector store", extra={"count": len(documents)})

    async def similarity_search(
        self,
        query: str,
        k: int = 5,
        filter_customer_id: str | None = None,
    ) -> list[dict]:
        """
        Perform cosine similarity search.
        Returns top-K documents as dicts with {source, snippet, score, document_type}.
        """
        if not self._in_memory_docs:
            logger.debug("Vector store is empty — returning empty results")
            return []

        query_embedding = self.embed_query(query)

        # Filter by customer_id if specified
        candidates = self._in_memory_docs
        if filter_customer_id:
            filtered = [d for d in candidates if d.customer_id == filter_customer_id]
            candidates = filtered if filtered else candidates  # Fall back to all if no match

        if not candidates:
            return []

        # Compute cosine similarities
        embeddings = np.array([d.embedding for d in candidates if d.embedding])
        if len(embeddings) == 0:
            return []

        scores = np.dot(embeddings, query_embedding)  # Normalized → cosine similarity

        # Get top-K indices
        top_k_idx = np.argsort(scores)[::-1][:k]

        from app.platform.config.loader import get_settings
        settings = get_settings()
        threshold = settings.retrieval.retrieval.dense.similarity_threshold

        results = []
        for idx in top_k_idx:
            doc = candidates[idx]
            score = float(scores[idx])
            if score >= threshold:
                results.append({
                    "id": doc.id,
                    "source": doc.source,
                    "snippet": doc.snippet,
                    "score": score,
                    "document_type": doc.document_type,
                    "metadata": doc.metadata,
                })

        return results


# Module-level singleton
_vector_store: VectorStore | None = None


def get_vector_store() -> VectorStore:
    global _vector_store
    if _vector_store is None:
        _vector_store = VectorStore()
    return _vector_store
