"""
Configuration module for the RAG microservice.
Loads environment variables and provides a Settings singleton.
"""

import os
from dotenv import load_dotenv

# Load .env file from the project root
load_dotenv()


class Settings:
    """Application settings loaded from environment variables."""

    OPENROUTER_API_KEY: str = os.getenv("OPENROUTER_API_KEY", "")
    CHROMA_PERSIST_DIR: str = os.getenv("CHROMA_PERSIST_DIR", "./chroma_data")
    HOST: str = os.getenv("HOST", "0.0.0.0")
    PORT: int = int(os.getenv("PORT", "8000"))


# Singleton instance
settings = Settings()
