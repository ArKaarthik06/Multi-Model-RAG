"""
Document parser service using Unstructured.io.
Handles PDF parsing with hi-res strategy for tables and images.
"""

import logging
from pathlib import Path

from unstructured.partition.pdf import partition_pdf

logger = logging.getLogger(__name__)


def partition_document(file_path: str) -> list:
    """
    Parse a PDF document using Unstructured's hi-res strategy.

    Args:
        file_path: Absolute path to the PDF file.

    Returns:
        List of unstructured Element objects.

    Raises:
        FileNotFoundError: If the file does not exist.
        ValueError: If the file is not a PDF.
        RuntimeError: If parsing fails.
    """
    path = Path(file_path)

    if not path.exists():
        raise FileNotFoundError(f"File not found: {file_path}")

    if path.suffix.lower() != ".pdf":
        raise ValueError(f"Unsupported file type: {path.suffix}. Only PDF files are supported.")

    logger.info("Starting document parsing: %s", file_path)

    try:
        elements = partition_pdf(
            filename=file_path,
            strategy="fast",
        )

        logger.info(
            "Parsing complete. Extracted %d elements from %s",
            len(elements),
            path.name,
        )
        return elements

    except Exception as e:
        logger.error("Failed to parse document %s: %s", file_path, str(e))
        raise RuntimeError(f"Document parsing failed: {str(e)}") from e
