"""
Embedding and multi-modal summarization service.
Handles text, table, and image chunks differently:
  - Text → direct Document
  - Table → GPT-4o-mini summary + Document with HTML metadata
  - Image → GPT-4o vision description + Document with base64 metadata
"""

import logging
from typing import Any

from langchain_core.documents import Document
from langchain_openai import ChatOpenAI
from langchain_huggingface import HuggingFaceEmbeddings

from app.config import settings

logger = logging.getLogger(__name__)

# --- Shared embeddings model ---
embeddings = HuggingFaceEmbeddings(
    model_name="all-MiniLM-L6-v2"
)


def _get_processing_llm(max_tokens: int = 1024) -> ChatOpenAI:
    """Helper to get configured LLM for image/table processing."""
    key = settings.OPENROUTER_API_KEY.strip()
    if key.startswith("sk-or-"):
        return ChatOpenAI(
            model="openai/gpt-4o-mini",
            openai_api_base="https://openrouter.ai/api/v1",
            openai_api_key=key,
            max_tokens=max_tokens,
        )
    elif key.startswith("sk-"):
        return ChatOpenAI(
            model="gpt-4o-mini",
            openai_api_key=key,
            max_tokens=max_tokens,
        )
    return ChatOpenAI(
        model="mistral",
        openai_api_base="http://localhost:11434/v1",
        openai_api_key="ollama",
        max_tokens=max_tokens,
    )


def summarize_image(base64_image: str) -> str:
    """
    Use GPT-4o vision to generate a textual description of an image.

    Args:
        base64_image: Base64-encoded image string.

    Returns:
        A text description of the image content.
    """
    logger.info("Summarizing image via vision LLM")

    try:
        llm = _get_processing_llm(max_tokens=1024)

        messages = [
            {
                "role": "user",
                "content": [
                    {
                        "type": "text",
                        "text": (
                            "Describe this image in detail. Include any text, data, "
                            "charts, diagrams, or visual elements you can identify. "
                            "Be thorough and precise."
                        ),
                    },
                    {
                        "type": "image_url",
                        "image_url": {
                            "url": f"data:image/png;base64,{base64_image}",
                        },
                    },
                ],
            }
        ]

        response = llm.invoke(messages)
        description = response.content
        logger.info("Image summarization complete (%d chars)", len(description))
        return description

    except Exception as e:
        logger.error("Image summarization failed: %s", str(e))
        return "Image description unavailable."


def summarize_table(table_html: str) -> str:
    """
    Use LLM to generate a concise text summary of an HTML table.

    Args:
        table_html: HTML representation of the table.

    Returns:
        A text summary of the table content.
    """
    logger.info("Summarizing table via LLM")

    try:
        llm = _get_processing_llm(max_tokens=1024)

        messages = [
            {
                "role": "system",
                "content": (
                    "You are a helpful assistant that summarizes tables. "
                    "Provide a concise, structured summary of the table data. "
                    "Include key values, trends, and relationships."
                ),
            },
            {
                "role": "user",
                "content": f"Summarize the following HTML table:\n\n{table_html}",
            },
        ]

        response = llm.invoke(messages)
        summary = response.content
        logger.info("Table summarization complete (%d chars)", len(summary))
        return summary

    except Exception as e:
        logger.error("Table summarization failed: %s", str(e))
        return f"Table summary unavailable. Raw content: {table_html[:500]}"


def process_chunks(chunks: list[dict[str, Any]]) -> list[Document]:
    """
    Process classified chunks into LangChain Documents.

    - Text chunks are converted directly.
    - Table chunks get an LLM summary; HTML is stored in metadata.
    - Image chunks get a vision-based description; base64 is stored in metadata.

    Args:
        chunks: List of dicts with keys: content, type, metadata.

    Returns:
        List of LangChain Document objects ready for embedding.
    """
    documents: list[Document] = []

    logger.info("Processing %d chunks into LangChain Documents", len(chunks))

    for i, chunk in enumerate(chunks):
        chunk_type = chunk["type"]
        content = chunk["content"]
        metadata = chunk.get("metadata", {})

        try:
            if chunk_type == "text":
                if content.strip():
                    doc = Document(
                        page_content=content,
                        metadata={
                            "type": "text",
                            "chunk_index": metadata.get("chunk_index", i),
                        },
                    )
                    documents.append(doc)

            elif chunk_type == "table":
                table_html = metadata.get("text_as_html", content)
                summary = summarize_table(table_html)

                doc = Document(
                    page_content=summary,
                    metadata={
                        "type": "table",
                        "chunk_index": metadata.get("chunk_index", i),
                        "original_content": content,
                        "text_as_html": table_html,
                    },
                )
                documents.append(doc)

            elif chunk_type == "image":
                base64_data = metadata.get("image_base64")

                if base64_data:
                    description = summarize_image(base64_data)
                else:
                    description = content if content else "Image without extractable data."
                    logger.warning("Chunk %d: image has no base64 data", i)

                doc = Document(
                    page_content=description,
                    metadata={
                        "type": "image",
                        "chunk_index": metadata.get("chunk_index", i),
                        "image_base64": base64_data or "",
                    },
                )
                documents.append(doc)

            else:
                logger.warning("Unknown chunk type '%s' at index %d, treating as text", chunk_type, i)
                if content.strip():
                    doc = Document(
                        page_content=content,
                        metadata={
                            "type": chunk_type,
                            "chunk_index": metadata.get("chunk_index", i),
                        },
                    )
                    documents.append(doc)

        except Exception as e:
            logger.error("Error processing chunk %d (type=%s): %s", i, chunk_type, str(e))
            # Still create a document with the raw content so we don't lose data
            if content.strip():
                doc = Document(
                    page_content=content,
                    metadata={"type": chunk_type, "chunk_index": i, "processing_error": str(e)},
                )
                documents.append(doc)

    logger.info("Created %d LangChain Documents from %d chunks", len(documents), len(chunks))
    return documents
