"""
Query and collection management routes.
POST /query   — retrieve context from ChromaDB and generate an answer.
DELETE /collection/{name} — delete a ChromaDB collection.
"""

import logging
from typing import Any

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from app.services.vectorstore import query_vectorstore, delete_collection
from app.services.llm import generate_answer

logger = logging.getLogger(__name__)
router = APIRouter()


# ---------------------------------------------------------------------------
# Request / Response models
# ---------------------------------------------------------------------------

class QueryRequest(BaseModel):
    question: str = Field(..., description="The question to answer")
    collection_name: str = Field(..., description="ChromaDB collection name to search")
    k: int = Field(5, ge=1, le=20, description="Number of results to retrieve")


class SourceItem(BaseModel):
    text: str
    score: float


class QueryResponse(BaseModel):
    answer: str
    sources: list[SourceItem] = []


class DeleteResponse(BaseModel):
    status: str
    message: str = ""


# ---------------------------------------------------------------------------
# Endpoints
# ---------------------------------------------------------------------------

@router.post("/query", response_model=QueryResponse)
async def query_documents(request: QueryRequest):
    """
    Query pipeline:
    1. Retrieve similar documents from ChromaDB
    2. Generate answer with GPT-4o-mini using retrieved context
    """
    logger.info(
        "Query: collection=%s, k=%d, question=%s",
        request.collection_name,
        request.k,
        request.question[:100],
    )

    try:
        # Step 1 — Retrieve
        results = query_vectorstore(
            question=request.question,
            collection_name=request.collection_name,
            k=request.k,
        )

        # Step 2 — Generate answer
        answer_data = generate_answer(request.question, results)

        return QueryResponse(
            answer=answer_data["answer"],
            sources=[
                SourceItem(text=s["text"], score=s["score"])
                for s in answer_data["sources"]
            ],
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
