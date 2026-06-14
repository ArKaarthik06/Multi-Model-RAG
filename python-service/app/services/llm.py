"""
LLM answer-generation service.
Takes retrieved context documents and generates a structured answer using GPT-4o-mini.
"""

import logging
from typing import Any

from langchain_openai import ChatOpenAI
from langchain_core.documents import Document

from app.config import settings

logger = logging.getLogger(__name__)

SYSTEM_PROMPT = (
    "You are a helpful assistant that answers questions based on the provided context. "
    "If the answer is not in the context, say so clearly. "
    "Be concise and structured."
)


def generate_answer(
    question: str, context_docs: list[tuple[Document, float]]
) -> dict[str, Any]:
    """
    Generate an answer to a question using retrieved context documents.

    Args:
        question: The user's question.
        context_docs: List of (Document, score) tuples from the vector store.

    Returns:
        Dict with keys:
          - answer: The generated answer string.
          - sources: List of dicts with text and score.
    """
    logger.info("Generating answer for: %s", question[:100])

    if not context_docs:
        return {
            "answer": "No relevant context was found to answer this question.",
            "sources": [],
        }

    # --- Build context string from retrieved documents ---
    context_parts: list[str] = []
    sources: list[dict[str, Any]] = []

    for i, (doc, score) in enumerate(context_docs):
        doc_type = doc.metadata.get("type", "text")
        context_parts.append(
            f"[Source {i + 1}] (type: {doc_type}, relevance: {score:.4f})\n{doc.page_content}"
        )
        sources.append({
            "text": doc.page_content[:500],  # Truncate for response
            "score": round(float(score), 4),
        })

    context_text = "\n\n---\n\n".join(context_parts)

    # --- Call the LLM ---
    try:
        llm = ChatOpenAI(
            model="mistral",
            openai_api_base="http://localhost:11434/v1",
            openai_api_key="ollama", # placeholder required by Langchain
            temperature=0,
            max_tokens=2048,
        )

        messages = [
            {"role": "system", "content": SYSTEM_PROMPT},
            {
                "role": "user",
                "content": (
                    f"Context:\n{context_text}\n\n"
                    f"Question: {question}\n\n"
                    "Answer the question based only on the context provided above."
                ),
            },
        ]

        response = llm.invoke(messages)
        answer = response.content

        logger.info("Answer generated successfully (%d chars)", len(answer))

        return {
            "answer": answer,
            "sources": sources,
        }

    except Exception as e:
        logger.error("Answer generation failed: %s", str(e))
        return {
            "answer": f"Error generating answer: {str(e)}",
            "sources": sources,
        }
