"""
FastAPI application factory.

Sets up the app, routes, and lifespan events (DB init, resource cleanup).
"""

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI

from datasetgen.api.dependencies import cleanup
from datasetgen.api.routes import health, pipeline, tasks
from datasetgen.config import settings
from datasetgen.database.engine import init_db, close_db

# Configure logging
logging.basicConfig(
    level=getattr(logging, settings.log_level.upper(), logging.INFO),
    format="%(asctime)s [%(name)s] %(levelname)s  %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan: startup and shutdown hooks."""
    # ── Startup ─────────────────────────────────────────────
    logger.info("Starting DatasetGen API...")
    logger.info("Ollama host: %s", settings.ollama_host)
    logger.info("Ollama model: %s", settings.ollama_model)
    logger.info("Database: %s", settings.database_url.split("@")[-1])  # hide password

    # Initialize database tables
    try:
        await init_db()
        logger.info("Database initialized")
    except Exception as exc:
        logger.warning("Database init failed (will retry on first request): %s", exc)

    # Ensure output directories exist
    settings.generated_tasks_path.mkdir(parents=True, exist_ok=True)
    settings.exports_path.mkdir(parents=True, exist_ok=True)

    logger.info("DatasetGen API ready")

    yield

    # ── Shutdown ────────────────────────────────────────────
    logger.info("Shutting down DatasetGen API...")
    await cleanup()
    await close_db()
    logger.info("Shutdown complete")


def create_app() -> FastAPI:
    """Create and configure the FastAPI application."""
    app = FastAPI(
        title="DatasetGen",
        description=(
            "AI benchmark task factory — generates high-quality coding agent "
            "evaluation tasks using local Ollama LLMs."
        ),
        version="0.1.0",
        lifespan=lifespan,
    )

    # Register routes
    app.include_router(health.router, tags=["Health"])
    app.include_router(pipeline.router, prefix="/pipeline", tags=["Pipeline"])
    app.include_router(tasks.router, prefix="/tasks", tags=["Tasks"])

    return app


# Application instance (used by uvicorn)
app = create_app()
