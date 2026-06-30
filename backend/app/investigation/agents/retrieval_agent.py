"""
investigation/agents/retrieval_agent.py
Retrieval Agent — fetches relevant documents from the knowledge base
using hybrid search (dense vector + BM25 keyword).
"""
from __future__ import annotations

import logging
import time
from typing import Any

from app.investigation.agents.state import InvestigationState

logger = logging.getLogger(__name__)


async def retrieval_agent_node(state: InvestigationState) -> dict:
    """
    Retrieval agent: queries the vector store and keyword index,
    reranks results, and returns the top-K evidence documents.
    """
    t0 = time.time()
    transaction_id = state.get("transaction_id", "")
    customer_id = state.get("customer_id", "")
    fraud_score = state.get("fraud_score", 0.0)
    shap_contributions = state.get("shap_contributions", [])

    logger.info(
        "Retrieval agent: fetching evidence",
        extra={"transaction_id": transaction_id},
    )

    # Build retrieval query from transaction context and top SHAP features
    top_features = [c["name"] for c in shap_contributions[:3]]
    query = (
        f"fraud investigation transaction {transaction_id} "
        f"risk factors: {', '.join(top_features)} "
        f"fraud score {fraud_score:.2f} customer {customer_id}"
    )

    documents: list[dict] = []

    try:
        from app.investigation.rag.vector_store import get_vector_store
        from app.investigation.rag.keyword_search import get_keyword_searcher
        from app.investigation.rag.reranker import reciprocal_rank_fusion
        from app.platform.config.loader import get_settings

        settings = get_settings()
        top_k = settings.retrieval.retrieval.top_k
        multiplier = settings.retrieval.retrieval.candidate_multiplier
        candidates = top_k * multiplier

        # Dense retrieval
        vector_store = get_vector_store()
        dense_docs = await vector_store.similarity_search(
            query=query,
            k=candidates,
            filter_customer_id=customer_id,
        )

        # Keyword retrieval
        keyword_searcher = get_keyword_searcher()
        keyword_docs = keyword_searcher.search(query=query, k=candidates)

        # Reciprocal Rank Fusion reranking
        documents = reciprocal_rank_fusion(dense_docs, keyword_docs, k=top_k)

    except Exception as e:
        logger.warning(
            "RAG retrieval failed — using empty evidence list",
            extra={"error": str(e)},
        )
        documents = []

    retrieval_ms = int((time.time() - t0) * 1000)
    logger.info(
        "Retrieval agent: complete",
        extra={"documents_found": len(documents), "latency_ms": retrieval_ms},
    )

    return {
        "retrieved_documents": documents,
        "retrieval_latency_ms": retrieval_ms,
        "current_stage": "compliance_agent",
        "progress": 30,
    }
