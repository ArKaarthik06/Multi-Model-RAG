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
        # Attempt 1: Hi-res strategy (deep layout analysis + OCR + tables + images)
        elements = partition_pdf(
            filename=file_path,
            strategy="hi_res",
            infer_table_structure=True,
            extract_images_in_pdf=True,
        )
        logger.info(
            "Hi-res parsing complete: %d elements extracted from %s",
            len(elements),
            path.name,
        )
        return elements

    except Exception as hi_res_err:
        logger.warning(
            "Hi-res parsing unavailable (%s). Falling back to auto/fast strategy for %s",
            str(hi_res_err),
            path.name,
        )

        # Attempt 2: Auto strategy (parses digital PDF text/tables without requiring external Tesseract OCR)
        try:
            elements = partition_pdf(
                filename=file_path,
                strategy="auto",
                infer_table_structure=True,
            )
            logger.info(
                "Auto parsing complete: %d elements extracted from %s",
                len(elements),
                path.name,
            )
            return elements

        except Exception as auto_err:
            logger.warning("Auto parsing failed (%s). Falling back to fast strategy...", str(auto_err))

            # Attempt 3: Fast strategy fallback
            try:
                elements = partition_pdf(
                    filename=file_path,
                    strategy="fast",
                )
                logger.info(
                    "Fast parsing complete: %d elements extracted from %s",
                    len(elements),
                    path.name,
                )
                return elements
            except Exception as final_err:
                logger.error("Failed to parse document %s: %s", file_path, str(final_err))
                raise RuntimeError(f"Document parsing failed: {str(final_err)}") from final_err

