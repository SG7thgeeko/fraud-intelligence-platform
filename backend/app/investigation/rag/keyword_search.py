"""
investigation/rag/keyword_search.py
BM25 keyword search using rank-bm25.
Provides the keyword leg of the hybrid RAG retrieval.
"""
from __future__ import annotations

import logging
import re

logger = logging.getLogger(__name__)


def _tokenize(text: str) -> list[str]:
    """Simple whitespace + punctuation tokenizer."""
    return re.findall(r"\b[a-z0-9]+\b", text.lower())


class KeywordSearcher:
    """
    BM25-based keyword search over the in-memory document corpus.
    Maintains a parallel index to the VectorStore.
    """

    def __init__(self) -> None:
        self._documents: list[dict] = []
        self._bm25 = None

    def _rebuild_index(self) -> None:
        if not self._documents:
            self._bm25 = None
            return
        from rank_bm25 import BM25Okapi
        tokenized = [_tokenize(doc["content"]) for doc in self._documents]
        self._bm25 = BM25Okapi(tokenized)

    def add_documents(self, documents: list[dict]) -> None:
        """Add documents to the BM25 index."""
        self._documents.extend(documents)
        self._rebuild_index()
        logger.debug("Keyword index rebuilt", extra={"total_docs": len(self._documents)})

    def search(self, query: str, k: int = 10) -> list[dict]:
        """
        BM25 search. Returns top-K document dicts with a 'bm25_score' field.
        """
        if not self._bm25 or not self._documents:
            return []

        tokenized_query = _tokenize(query)
        scores = self._bm25.get_scores(tokenized_query)

        # Get indices sorted by score descending
        sorted_idx = sorted(range(len(scores)), key=lambda i: scores[i], reverse=True)

        results = []
        for idx in sorted_idx[:k]:
            if scores[idx] > 0:
                doc = dict(self._documents[idx])
                doc["bm25_score"] = float(scores[idx])
                results.append(doc)

        return results


# Module-level singleton
_searcher: KeywordSearcher | None = None


def get_keyword_searcher() -> KeywordSearcher:
    global _searcher
    if _searcher is None:
        _searcher = KeywordSearcher()
    return _searcher
