"""
investigation/rag/reranker.py
Reciprocal Rank Fusion (RRF) reranker.
Combines dense vector search results and BM25 keyword results
into a single ranked list.

RRF formula:
    rrf_score(d) = Σ 1 / (k + rank(d, list_i))
where k=60 (default) reduces the impact of very high-ranked outliers.
"""
from __future__ import annotations

import logging
from app.platform.config.loader import get_settings

logger = logging.getLogger(__name__)


def reciprocal_rank_fusion(
    dense_results: list[dict],
    keyword_results: list[dict],
    k: int | None = None,
) -> list[dict]:
    """
    Merge and rerank two result lists using Reciprocal Rank Fusion.

    Args:
        dense_results:   Docs from vector similarity search.
        keyword_results: Docs from BM25 keyword search.
        k:               Top-K documents to return (from config if None).

    Returns:
        Top-K reranked documents with 'rrf_score' field.
    """
    settings = get_settings()
    top_k = k or settings.retrieval.retrieval.top_k
    rrf_k = settings.retrieval.retrieval.reranker.k  # Default 60

    # Build score map: doc_id → {rrf_score, doc}
    scores: dict[str, dict] = {}

    def _doc_id(doc: dict) -> str:
        return doc.get("id", doc.get("source", "") + doc.get("snippet", "")[:50])

    for rank, doc in enumerate(dense_results, start=1):
        doc_id = _doc_id(doc)
        rrf_score = 1.0 / (rrf_k + rank)
        if doc_id not in scores:
            scores[doc_id] = {"rrf_score": 0.0, "doc": doc}
        scores[doc_id]["rrf_score"] += rrf_score

    for rank, doc in enumerate(keyword_results, start=1):
        doc_id = _doc_id(doc)
        rrf_score = 1.0 / (rrf_k + rank)
        if doc_id not in scores:
            scores[doc_id] = {"rrf_score": 0.0, "doc": doc}
        scores[doc_id]["rrf_score"] += rrf_score

    # Sort by combined RRF score
    ranked = sorted(scores.values(), key=lambda x: x["rrf_score"], reverse=True)

    results = []
    for item in ranked[:top_k]:
        doc = dict(item["doc"])
        doc["score"] = round(item["rrf_score"], 4)
        results.append(doc)

    logger.debug(
        "RRF reranking complete",
        extra={"dense_input": len(dense_results), "keyword_input": len(keyword_results), "output": len(results)},
    )

    return results
