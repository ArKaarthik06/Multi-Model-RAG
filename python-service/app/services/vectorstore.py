"""
Vector store service using ChromaDB via LangChain.
Handles creation, querying, and deletion of document collections.
"""

import logging

import chromadb
from langchain_chroma import Chroma
from langchain_core.documents import Document

from app.config import settings
from app.services.embedder import embeddings

logger = logging.getLogger(__name__)


def create_vectorstore(documents: list[Document], collection_name: str) -> int:
    """
    Create a ChromaDB vector store from LangChain Documents.

    Args:
        documents: List of LangChain Document objects.
        collection_name: Name for the ChromaDB collection.

    Returns:
        Number of chunks stored.

    Raises:
        RuntimeError: If vector store creation fails.
    """
    if not documents:
        logger.warning("No documents provided for collection '%s'", collection_name)
        return 0

    logger.info(
        "Creating vector store '%s' with %d documents",
        collection_name,
        len(documents),
    )

    try:
        Chroma.from_documents(
            documents=documents,
            embedding=embeddings,
            persist_directory=settings.CHROMA_PERSIST_DIR,
            collection_name=collection_name,
            collection_metadata={"hnsw:space": "cosine"},
        )

        chunk_count = len(documents)
        logger.info(
            "Vector store '%s' created successfully with %d chunks",
            collection_name,
            chunk_count,
        )
        return chunk_count

    except Exception as e:
        logger.error("Failed to create vector store '%s': %s", collection_name, str(e))
        raise RuntimeError(f"Vector store creation failed: {str(e)}") from e


def query_vectorstore(
    question: str, collection_name: str, k: int = 5
) -> list[tuple[Document, float]]:
    """
    Query a ChromaDB collection for documents similar to the question.

    Args:
        question: The user's query string.
        collection_name: Name of the ChromaDB collection to search.
        k: Number of results to return.

    Returns:
        List of (Document, score) tuples sorted by relevance.

    Raises:
        RuntimeError: If the query fails.
    """
    logger.info(
        "Querying collection '%s' with k=%d: %s",
        collection_name,
        k,
        question[:100],
    )

    try:
        vectorstore = Chroma(
            persist_directory=settings.CHROMA_PERSIST_DIR,
            embedding_function=embeddings,
            collection_name=collection_name,
        )

        results = vectorstore.similarity_search_with_score(question, k=k)

        logger.info(
            "Query returned %d results from collection '%s'",
            len(results),
            collection_name,
        )
        return results

    except Exception as e:
        logger.error(
            "Failed to query collection '%s': %s", collection_name, str(e)
        )
        raise RuntimeError(f"Vector store query failed: {str(e)}") from e


def delete_collection(collection_name: str) -> bool:
    """
    Delete a ChromaDB collection by name.

    Args:
        collection_name: Name of the collection to delete.

    Returns:
        True if the collection was deleted successfully.

    Raises:
        RuntimeError: If deletion fails.
    """
    logger.info("Deleting collection '%s'", collection_name)

    try:
        client = chromadb.PersistentClient(path=settings.CHROMA_PERSIST_DIR)
        client.delete_collection(name=collection_name)

        logger.info("Collection '%s' deleted successfully", collection_name)
        return True

    except Exception as e:
        logger.error("Failed to delete collection '%s': %s", collection_name, str(e))
        raise RuntimeError(f"Collection deletion failed: {str(e)}") from e
