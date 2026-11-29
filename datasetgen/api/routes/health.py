"""
Health check routes.

Checks connectivity to Ollama, Docker, and PostgreSQL.
"""

import logging

from fastapi import APIRouter, Depends
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from datasetgen.api.dependencies import get_db, get_ollama_client

logger = logging.getLogger(__name__)

router = APIRouter()


@router.get("/health")
async def health_check(db: AsyncSession = Depends(get_db)):
    """Check the health of all services."""
    status = {
        "status": "healthy",
        "services": {},
    }

    # Check Ollama
    try:
        client = get_ollama_client()
        ollama_ok = await client.health_check()
        models = await client.list_models() if ollama_ok else []
        status["services"]["ollama"] = {
            "healthy": ollama_ok,
            "models": models,
        }
    except Exception as exc:
        status["services"]["ollama"] = {"healthy": False, "error": str(exc)}
        status["status"] = "degraded"

    # Check PostgreSQL
    try:
        await db.execute(text("SELECT 1"))
        status["services"]["postgres"] = {"healthy": True}
    except Exception as exc:
        status["services"]["postgres"] = {"healthy": False, "error": str(exc)}
        status["status"] = "degraded"

    # Check Docker
    try:
        import docker

        docker_client = docker.from_env()
        docker_client.ping()
        status["services"]["docker"] = {"healthy": True}
    except Exception as exc:
        status["services"]["docker"] = {"healthy": False, "error": str(exc)}
        status["status"] = "degraded"

    return status
