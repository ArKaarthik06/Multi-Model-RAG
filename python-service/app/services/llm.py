"""
LLM answer-generation and query-rewriting service.
Takes retrieved context documents and chat history to generate a structured answer.
"""

import logging
from typing import Any, Optional

from langchain_openai import ChatOpenAI
from langchain_core.documents import Document

from app.config import settings

logger = logging.getLogger(__name__)

SYSTEM_PROMPT = (
    "You are a helpful assistant that answers questions based on the provided context. "
    "If the answer is not in the context, say so clearly. "
    "Be concise, structured, and factual."
)


def get_ollama_llm(temperature: float = 0.0, max_tokens: int = 2048) -> ChatOpenAI:
    """Get local Ollama Mistral LLM."""
    return ChatOpenAI(
        model="mistral",
        openai_api_base="http://localhost:11434/v1",
        openai_api_key="ollama",
        temperature=temperature,
        max_tokens=max_tokens,
    )


def get_llm(temperature: float = 0.0, max_tokens: int = 2048) -> ChatOpenAI:
    """
    Get ChatOpenAI instance:
    - OpenRouter (if key starts with 'sk-or-')
    - OpenAI direct (if key starts with 'sk-proj-' or 'sk-')
    - Local Ollama Mistral (fallback)
    """
    key = settings.OPENROUTER_API_KEY.strip()

    if key:
        if key.startswith("sk-or-"):
            return ChatOpenAI(
                model="openai/gpt-4o-mini",
                openai_api_base="https://openrouter.ai/api/v1",
                openai_api_key=key,
                temperature=temperature,
                max_tokens=max_tokens,
            )
        elif key.startswith("sk-"):
            return ChatOpenAI(
                model="gpt-4o-mini",
                openai_api_key=key,
                temperature=temperature,
                max_tokens=max_tokens,
            )

    return get_ollama_llm(temperature=temperature, max_tokens=max_tokens)


def rewrite_query(
    question: str, chat_history: Optional[list[dict[str, Any]]] = None
) -> str:
    """
    Rewrite a follow-up question into a standalone search query based on chat history.
    Falls back to Ollama if cloud LLM fails.
    """
    if not chat_history:
        return question

    valid_history = [
        msg
        for msg in chat_history
        if msg.get("content") and msg.get("role") in ["user", "assistant"]
    ]

    if not valid_history:
        return question

    history_lines = []
    for msg in valid_history[-6:]:
        role_label = "User" if msg["role"] == "user" else "Assistant"
        content = msg["content"][:300]
        history_lines.append(f"{role_label}: {content}")

    history_text = "\n".join(history_lines)

    prompt = (
        "Given the following conversation history and a follow-up user question, "
        "rephrase the follow-up question into a standalone, clear search query that incorporates "
        "all necessary context from the conversation. Do NOT answer the question, only return the rewritten search query. "
        "If the follow-up question is already standalone, return it unchanged.\n\n"
        f"Chat History:\n{history_text}\n\n"
        f"Follow-up Question: {question}\n\n"
        "Standalone Query:"
    )

    for llm_getter in [get_llm, get_ollama_llm]:
        try:
            llm = llm_getter(temperature=0.0, max_tokens=256)
            response = llm.invoke(prompt)
            rewritten = response.content.strip().strip('"\'')
            if rewritten and len(rewritten) > 2:
                logger.info("Rewrote query: '%s' -> '%s'", question, rewritten)
                return rewritten
            return question
        except Exception as e:
            logger.warning("Query rewriting with %s failed: %s", llm_getter.__name__, str(e))

    return question


def generate_answer(
    question: str,
    context_docs: list[tuple[Document, float]],
    chat_history: Optional[list[dict[str, Any]]] = None,
) -> dict[str, Any]:
    """
    Generate an answer using retrieved context documents and chat history.
    Automatically falls back to local Ollama if cloud API returns 401/429/error.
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
            "text": doc.page_content[:500],
            "score": round(float(score), 4),
            "type": doc_type,
        })

    context_text = "\n\n---\n\n".join(context_parts)

    messages = [
        {"role": "system", "content": SYSTEM_PROMPT},
    ]

    if chat_history:
        for msg in chat_history[-6:]:
            role = msg.get("role")
            content = msg.get("content")
            if role in ["user", "assistant"] and content:
                messages.append({"role": role, "content": content})

    messages.append({
        "role": "user",
        "content": (
            f"Context:\n{context_text}\n\n"
            f"Question: {question}\n\n"
            "Answer the question based only on the context provided above."
        ),
    })

    # Try primary LLM first, with fallback to local Ollama
    last_error = ""
    for llm_getter in [get_llm, get_ollama_llm]:
        try:
            llm = llm_getter(temperature=0.0, max_tokens=2048)
            response = llm.invoke(messages)
            answer = response.content
            logger.info("Answer generated successfully via %s (%d chars)", llm_getter.__name__, len(answer))
            return {
                "answer": answer,
                "sources": sources,
            }
        except Exception as e:
            last_error = str(e)
            logger.warning("Answer generation via %s failed (%s). Attempting fallback...", llm_getter.__name__, last_error)

    return {
        "answer": f"Error generating answer: {last_error}",
        "sources": sources,
    }


