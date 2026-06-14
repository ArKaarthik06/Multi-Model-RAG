"""
Document processing route.
POST /process — receives a file path and collection name, runs the full
parse → chunk → embed → store pipeline.
"""

import logging
from typing import Optional

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from app.services.parser import partition_document
from app.services.chunker import chunk_elements
from app.services.embedder import process_chunks
from app.services.vectorstore import create_vectorstore

logger = logging.getLogger(__name__)
router = APIRouter()


# ---------------------------------------------------------------------------
# Request / Response models
# ---------------------------------------------------------------------------

class ProcessRequest(BaseModel):
    file_path: str = Field(..., description="Absolute path to the PDF file")
    collection_name: str = Field(..., description="ChromaDB collection name")
    doc_id: Optional[str] = Field(None, description="Optional document identifier")


class ProcessResponse(BaseModel):
    status: str
    chunk_count: int = 0
    message: str = ""


# ---------------------------------------------------------------------------
# Endpoint
# ---------------------------------------------------------------------------

@router.post("/process", response_model=ProcessResponse)
async def process_document(request: ProcessRequest):
    """
    Full document processing pipeline:
    1. Parse PDF with Unstructured (hi-res)
    2. Chunk by title
    3. Multi-modal processing (text / table / image)
    4. Embed with OpenAI text-embedding-3-small
    5. Store in ChromaDB
    """
    logger.info(
        "Processing document: file_path=%s, collection=%s, doc_id=%s",
        request.file_path,
        request.collection_name,
        request.doc_id,
    )

    try:
        # Step 1 — Parse
        elements = partition_document(request.file_path)
        if not elements:
            return ProcessResponse(
                status="success",
                chunk_count=0,
                message="No elements extracted from the document.",
            )

        # Step 2 — Chunk
        chunks = chunk_elements(elements)

        # Step 3 — Multi-modal processing → LangChain Documents
        documents = process_chunks(chunks)

        # Step 4 & 5 — Embed & Store
        chunk_count = create_vectorstore(documents, request.collection_name)

        logger.info(
            "Pipeline complete: %d chunks stored in '%s'",
            chunk_count,
            request.collection_name,
        )

        return ProcessResponse(
            status="success",
            chunk_count=chunk_count,
            message=f"Successfully processed and stored {chunk_count} chunks.",
        )

    except FileNotFoundError as e:
        logger.error("File not found: %s", str(e))
        raise HTTPException(status_code=404, detail=str(e))

    except ValueError as e:
        logger.error("Validation error: %s", str(e))
        raise HTTPException(status_code=400, detail=str(e))

    except Exception as e:
        logger.error("Processing failed: %s", str(e), exc_info=True)
        raise HTTPException(status_code=500, detail=f"Processing failed: {str(e)}")
