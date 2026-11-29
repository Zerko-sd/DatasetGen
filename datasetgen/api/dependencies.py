"""
FastAPI dependency injection.

Provides shared instances of database sessions, Ollama client,
and the Pipeline to route handlers.
"""

import logging
from typing import AsyncGenerator

from sqlalchemy.ext.asyncio import AsyncSession

from datasetgen.clients.ollama_client import OllamaClient
from datasetgen.config import settings
from datasetgen.database.engine import async_session_factory
from datasetgen.pipeline.pipeline import Pipeline

logger = logging.getLogger(__name__)

# ── Singleton instances ─────────────────────────────────────

_ollama_client: OllamaClient | None = None
_pipeline: Pipeline | None = None


def get_ollama_client() -> OllamaClient:
    """Get or create the shared OllamaClient instance."""
    global _ollama_client
    if _ollama_client is None:
        _ollama_client = OllamaClient(
            host=settings.ollama_host,
            timeout=settings.ollama_timeout,
        )
    return _ollama_client


def get_pipeline() -> Pipeline:
    """Get or create the shared Pipeline instance."""
    global _pipeline
    if _pipeline is None:
        _pipeline = Pipeline(
            client=get_ollama_client(),
            model=settings.ollama_model,
        )
    return _pipeline


async def get_db() -> AsyncGenerator[AsyncSession, None]:
    """Yield an async database session for request handlers."""
    async with async_session_factory() as session:
        try:
            yield session
        finally:
            await session.close()


async def cleanup() -> None:
    """Close shared resources on shutdown."""
    global _ollama_client, _pipeline
    if _ollama_client:
        await _ollama_client.close()
        _ollama_client = None
    _pipeline = None
