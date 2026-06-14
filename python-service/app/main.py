"""
FastAPI application entry point for the RAG microservice.
"""

import logging
import os
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import settings
from app.routes import process, query

# ---------------------------------------------------------------------------
# Logging setup
# ---------------------------------------------------------------------------

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)
logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# Lifespan (startup / shutdown)
# ---------------------------------------------------------------------------

@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan: runs startup logic before yield, shutdown after."""
    # --- Startup ---
    logger.info("Starting RAG microservice")

    # Ensure ChromaDB persist directory exists
    os.makedirs(settings.CHROMA_PERSIST_DIR, exist_ok=True)
    logger.info("ChromaDB persist directory: %s", settings.CHROMA_PERSIST_DIR)

    yield

    # --- Shutdown ---
    logger.info("Shutting down RAG microservice")


# ---------------------------------------------------------------------------
# App instance
# ---------------------------------------------------------------------------

app = FastAPI(
    title="Enterprise RAG Microservice",
    description=(
        "A multi-modal Retrieval-Augmented Generation service that processes "
        "PDFs (text, tables, images), embeds them with OpenAI, stores them in "
        "ChromaDB, and answers questions using GPT-4o-mini."
    ),
    version="1.0.0",
    lifespan=lifespan,
)

# --- CORS middleware ---
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5000",
        "http://127.0.0.1:5000",
        "http://localhost:3000",
        "http://127.0.0.1:3000",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# --- Register routers ---
app.include_router(process.router, tags=["Processing"])
app.include_router(query.router, tags=["Query"])


# ---------------------------------------------------------------------------
# Health endpoint
# ---------------------------------------------------------------------------

@app.get("/health", tags=["Health"])
async def health_check():
    """Health check endpoint."""
    return {
        "status": "healthy",
        "service": "rag-microservice",
        "version": "1.0.0",
    }
