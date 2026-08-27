"""
Query and collection management routes.
POST /query   — retrieve context from ChromaDB, rerank with CrossEncoder, and generate an answer.
DELETE /collection/{name} — delete a ChromaDB collection.
"""

import logging
from typing import Any, Optional

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from app.services.vectorstore import query_vectorstore, delete_collection
from app.services.reranker import rerank_documents
from app.services.llm import generate_answer, rewrite_query

logger = logging.getLogger(__name__)
router = APIRouter()


# ---------------------------------------------------------------------------
# Request / Response models
# ---------------------------------------------------------------------------

class QueryRequest(BaseModel):
    question: str = Field(..., description="The question to answer")
    collection_name: str = Field(..., description="ChromaDB collection name to search")
    k: int = Field(5, ge=1, le=20, description="Number of final results to return")
    chat_history: list[dict[str, Any]] = Field(
        default_factory=list, description="Past conversation history [{role, content}]"
    )
    use_reranker: bool = Field(
        True, description="Whether to apply cross-encoder reranking"
    )


class SourceItem(BaseModel):
    text: str
    score: float
    type: Optional[str] = "text"


class QueryResponse(BaseModel):
    answer: str
    sources: list[SourceItem] = []
    rewritten_query: Optional[str] = None


class DeleteResponse(BaseModel):
    status: str
    message: str = ""


# ---------------------------------------------------------------------------
# Endpoints
# ---------------------------------------------------------------------------

@router.post("/query", response_model=QueryResponse)
async def query_documents(request: QueryRequest):
    """
    Advanced Multi-Modal RAG Query Pipeline:
    1. Rewrite query if conversational context exists in chat_history
    2. Stage 1 Retrieval: Fetch top 20 candidates using Bi-Encoder Cosine similarity
    3. Stage 2 Retrieval: Rerank candidates down to top-k using CrossEncoder (ms-marco-MiniLM-L-6-v2)
    4. Generate structured answer with LLM using retrieved context and multi-turn chat history
    """
    logger.info(
        "Query: collection=%s, k=%d, history_turns=%d, question=%s",
        request.collection_name,
        request.k,
        len(request.chat_history),
        request.question[:100],
    )

    try:
        # Step 1 — Query Rewriting / Expansion
        search_query = rewrite_query(
            question=request.question,
            chat_history=request.chat_history,
        )

        # Step 2 — Initial Candidate Retrieval (Bi-Encoder)
        initial_k = max(20, request.k * 3) if request.use_reranker else request.k
        candidates = query_vectorstore(
            question=search_query,
            collection_name=request.collection_name,
            k=initial_k,
        )

        # Step 3 — Cross-Encoder Reranking
        if request.use_reranker and candidates:
            final_docs = rerank_documents(
                query=search_query,
                docs_with_scores=candidates,
                top_k=request.k,
            )
        else:
            final_docs = candidates[:request.k]

        # Step 4 — Answer Generation with Multi-Turn Context
        answer_data = generate_answer(
            question=request.question,
            context_docs=final_docs,
            chat_history=request.chat_history,
        )

        return QueryResponse(
            answer=answer_data["answer"],
            sources=[
                SourceItem(
                    text=s["text"],
                    score=s["score"],
                    type=s.get("type", "text"),
                )
                for s in answer_data["sources"]
            ],
            rewritten_query=search_query if search_query != request.question else None,
        )

    except Exception as e:
        logger.error("Query failed: %s", str(e), exc_info=True)
        raise HTTPException(status_code=500, detail=f"Query failed: {str(e)}")


@router.delete("/collection/{name}", response_model=DeleteResponse)
async def delete_collection_endpoint(name: str):
    """Delete a ChromaDB collection by name."""
    logger.info("Deleting collection: %s", name)

    try:
        delete_collection(name)
        return DeleteResponse(
            status="success",
            message=f"Collection '{name}' deleted successfully.",
        )

    except Exception as e:
        logger.error("Delete failed: %s", str(e), exc_info=True)
        raise HTTPException(status_code=500, detail=f"Delete failed: {str(e)}")

