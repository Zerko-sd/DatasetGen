"""
Abstract base class for all pipeline agents.

Every agent:
- Receives an OllamaClient and model name via constructor.
- Loads its prompt template from a .md file under prompts/.
- Returns structured JSON (never plain text).
- Logs its inputs, outputs, model used, and latency.
"""

import logging
import time
from abc import ABC, abstractmethod
from pathlib import Path
from typing import Any

from jinja2 import Template

from datasetgen.clients.ollama_client import OllamaClient
from datasetgen.config import settings

logger = logging.getLogger(__name__)


class BaseAgent(ABC):
    """Abstract base for all pipeline agents.

    Subclasses must implement:
        - ``run(**kwargs) -> dict`` — the agent's main logic.
        - ``agent_name`` property — a human-readable identifier.

    The base class provides prompt loading, rendering, and timed
    LLM calls with structured logging.
    """

    def __init__(
        self,
        client: OllamaClient,
        model: str | None = None,
        prompt_template: str | None = None,
    ) -> None:
        """
        Args:
            client: Shared OllamaClient instance.
            model: Ollama model to use (defaults to settings.ollama_model).
            prompt_template: Filename of the .md prompt template in prompts/.
        """
        self.client = client
        self.model = model or settings.ollama_model
        self._template: Template | None = None

        if prompt_template:
            self._load_prompt(prompt_template)

    @property
    @abstractmethod
    def agent_name(self) -> str:
        """Human-readable name for this agent (used in logs)."""
        ...

    @abstractmethod
    async def run(self, **kwargs: Any) -> dict:
        """Execute the agent's main task.

        Must return a structured dict (JSON-serializable).
        """
        ...

    # ── Prompt Helpers ──────────────────────────────────────

    def _load_prompt(self, template_name: str) -> None:
        """Load a Jinja2 template from the prompts/ directory.

        Args:
            template_name: Filename (e.g. 'task.md') inside prompts/.
        """
        path = settings.prompts_dir / template_name
        if not path.exists():
            raise FileNotFoundError(f"Prompt template not found: {path}")
        self._template = Template(path.read_text(encoding="utf-8"))
        logger.debug("%s loaded prompt template: %s", self.agent_name, template_name)

    def _render_prompt(self, **kwargs: Any) -> str:
        """Render the loaded template with the given variables.

        Returns:
            The rendered prompt string.

        Raises:
            RuntimeError: If no template has been loaded.
        """
        if self._template is None:
            raise RuntimeError(
                f"{self.agent_name}: no prompt template loaded. "
                "Pass prompt_template= to __init__."
            )
        return self._template.render(**kwargs)

    # ── LLM Call Helpers ────────────────────────────────────

    async def _call_llm(
        self,
        prompt: str,
        system_prompt: str | None = None,
    ) -> str:
        """Call the LLM and return raw text. Logs timing."""
        logger.info("[%s] calling LLM (model=%s)...", self.agent_name, self.model)
        start = time.monotonic()

        result = await self.client.generate(
            prompt=prompt,
            system_prompt=system_prompt,
            model=self.model,
            options={"num_ctx": 8192},
        )

        elapsed = time.monotonic() - start
        logger.info("[%s] LLM responded in %.1fs", self.agent_name, elapsed)
        return result

    async def _call_llm_json(
        self,
        prompt: str,
        system_prompt: str | None = None,
        max_retries: int = 2,
    ) -> dict:
        """Call the LLM and parse the response as JSON. Logs timing."""
        logger.info("[%s] calling LLM for JSON (model=%s)...", self.agent_name, self.model)
        start = time.monotonic()

        result = await self.client.generate_json(
            prompt=prompt,
            system_prompt=system_prompt,
            model=self.model,
            options={"num_ctx": 8192},
            max_retries=max_retries,
        )

        elapsed = time.monotonic() - start
        logger.info("[%s] JSON response in %.1fs", self.agent_name, elapsed)
        return result
