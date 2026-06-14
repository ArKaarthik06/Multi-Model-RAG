"""
Chunking service for parsed document elements.
Classifies elements by type and prepares them for embedding.
"""

import logging
from typing import Any

from unstructured.chunking.title import chunk_by_title
from unstructured.documents.elements import Table, Image

logger = logging.getLogger(__name__)


def chunk_elements(elements: list) -> list[dict[str, Any]]:
    """
    Chunk parsed elements and classify them by type (text, table, image).

    Uses chunk_by_title to semantically group text elements, then
    classifies each element and extracts relevant content.

    Args:
        elements: List of unstructured Element objects from the parser.

    Returns:
        List of dicts with keys: content, type, metadata.
    """
    logger.info("Starting chunking of %d elements", len(elements))

    # --- Separate images before chunking (chunk_by_title doesn't handle them) ---
    image_elements = [el for el in elements if isinstance(el, Image)]
    non_image_elements = [el for el in elements if not isinstance(el, Image)]

    # --- Chunk text and table elements by title ---
    chunks = chunk_by_title(
        non_image_elements,
        max_characters=10000,
        combine_text_under_n_chars=2000,
    )

    logger.info(
        "Chunked %d non-image elements into %d chunks",
        len(non_image_elements),
        len(chunks),
    )

    processed: list[dict[str, Any]] = []

    # --- Process chunked elements (text and tables) ---
    for i, chunk in enumerate(chunks):
        element_metadata = chunk.metadata.to_dict() if hasattr(chunk.metadata, "to_dict") else {}

        if isinstance(chunk, Table):
            # Extract HTML table representation
            html = getattr(chunk.metadata, "text_as_html", None) or str(chunk)
            processed.append({
                "content": str(chunk),
                "type": "table",
                "metadata": {
                    "chunk_index": i,
                    "text_as_html": html,
                    **element_metadata,
                },
            })
        else:
            # Regular text chunk
            processed.append({
                "content": str(chunk),
                "type": "text",
                "metadata": {
                    "chunk_index": i,
                    **element_metadata,
                },
            })

    # --- Process image elements ---
    for j, img in enumerate(image_elements):
        image_metadata = img.metadata.to_dict() if hasattr(img.metadata, "to_dict") else {}

        # Extract base64 image data from the payload
        base64_data = None
        if hasattr(img.metadata, "image_base64"):
            base64_data = img.metadata.image_base64
        elif hasattr(img.metadata, "image_payload"):
            base64_data = img.metadata.image_payload

        processed.append({
            "content": str(img) if str(img) else "Image element",
            "type": "image",
            "metadata": {
                "chunk_index": len(chunks) + j,
                "image_base64": base64_data,
                **image_metadata,
            },
        })

    text_count = sum(1 for c in processed if c["type"] == "text")
    table_count = sum(1 for c in processed if c["type"] == "table")
    image_count = sum(1 for c in processed if c["type"] == "image")

    logger.info(
        "Chunking complete: %d text, %d table, %d image chunks",
        text_count,
        table_count,
        image_count,
    )

    return processed
