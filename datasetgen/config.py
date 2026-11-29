"""
Centralized configuration using pydantic-settings.

All settings are loaded from environment variables (or a .env file).
"""

from pathlib import Path
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
    )

    # ── Ollama ──────────────────────────────────────────────
    ollama_host: str = "http://localhost:11434"
    ollama_model: str = "qwen3.5:9b"
    ollama_timeout: int = 300  # seconds

    # ── Database ────────────────────────────────────────────
    database_url: str = "postgresql+asyncpg://datasetgen:datasetgen@localhost:5432/datasetgen"

    # ── Docker Sandbox ──────────────────────────────────────
    sandbox_image: str = "datasetgen-sandbox:latest"
    sandbox_timeout: int = 30  # seconds
    sandbox_memory_limit: str = "256m"
    sandbox_cpu_limit: float = 1.0

    # ── Logging ─────────────────────────────────────────────
    log_level: str = "INFO"

    # ── Pipeline ────────────────────────────────────────────
    max_retries: int = 3
    refinement_rounds: int = 2

    # ── Paths ───────────────────────────────────────────────
    base_dir: Path = Path(__file__).resolve().parent.parent
    generated_tasks_dir: str = "tasks/generated"
    exports_dir: str = "exports"
    prompts_dir: Path = Path(__file__).resolve().parent / "prompts"

    @property
    def generated_tasks_path(self) -> Path:
        return self.base_dir / self.generated_tasks_dir

    @property
    def exports_path(self) -> Path:
        return self.base_dir / self.exports_dir


# Singleton instance
settings = Settings()
