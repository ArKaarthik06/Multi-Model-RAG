"""
Reranking service using Sentence Transformers CrossEncoder.
Takes retrieved document candidates and recalculates relevance scores
using full cross-attention between (query, document) pairs.
"""

import logging
import math
from typing import Optional

from langchain_core.documents import Document
from sentence_transformers import CrossEncoder

logger = logging.getLogger(__name__)

# Global CrossEncoder instance (lazy-loaded)
_reranker: Optional[CrossEncoder] = None
RERANKER_MODEL_NAME = "cross-encoder/ms-marco-MiniLM-L-6-v2"


def get_reranker() -> CrossEncoder:
    """Get or initialize the singleton CrossEncoder instance."""
    global _reranker
    if _reranker is None:
        logger.info("Initializing CrossEncoder model: %s", RERANKER_MODEL_NAME)
        _reranker = CrossEncoder(RERANKER_MODEL_NAME)
    return _reranker


def _sigmoid(x: float) -> float:
    """Convert logits to a normalized probability between 0 and 1."""
    try:
        return 1.0 / (1.0 + math.exp(-float(x)))
    except OverflowError:
        return 0.0 if x < 0 else 1.0


def rerank_documents(
    query: str,
    docs_with_scores: list[tuple[Document, float]],
    top_k: int = 5,
) -> list[tuple[Document, float]]:
    """
    Rerank a list of retrieved documents using a Cross-Encoder.

    Args:
        query: The user query / rewritten query.
        docs_with_scores: List of (Document, initial_score) tuples from vector search.
        top_k: Number of highest-ranking documents to return.

    Returns:
        List of (Document, rerank_score) tuples sorted in descending order of relevance.
    """
    if not docs_with_scores:
        return []

    if len(docs_with_scores) <= 1:
        return docs_with_scores[:top_k]

    try:
        reranker = get_reranker()

        # Build pair tuples: (query, passage_text)
        pairs = [(query, doc.page_content) for doc, _ in docs_with_scores]

        # Compute cross-encoder logit scores
        scores = reranker.predict(pairs)

        # Pair documents with normalized sigmoid scores
        reranked: list[tuple[Document, float]] = []
        for i, (doc, _) in enumerate(docs_with_scores):
            raw_score = float(scores[i])
            normalized_score = _sigmoid(raw_score)
            reranked.append((doc, normalized_score))

        # Sort descending by score
        reranked.sort(key=lambda x: x[1], reverse=True)

        logger.info(
            "Reranked %d candidates to top %d results. Top score: %.4f, Lowest score: %.4f",
            len(docs_with_scores),
            min(top_k, len(reranked)),
            reranked[0][1] if reranked else 0.0,
            reranked[-1][1] if reranked else 0.0,
        )

        return reranked[:top_k]

    except Exception as e:
        logger.error("Reranking failed: %s. Falling back to vector scores.", str(e), exc_info=True)
        return docs_with_scores[:top_k]
