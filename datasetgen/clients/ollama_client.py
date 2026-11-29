"""
Reusable async Ollama HTTP client.

Wraps the Ollama REST API for generation, model listing, and health checks.
Includes JSON extraction with retry, structured logging, and timeout handling.
"""

import json
import logging
import re
import time
from typing import Any

import httpx

logger = logging.getLogger(__name__)


class OllamaClient:
    """Async HTTP client for the Ollama API."""

    def __init__(
        self,
        host: str = "http://localhost:11434",
        timeout: int = 300,
    ) -> None:
        self.host = host.rstrip("/")
        self.timeout = timeout
        self._client = httpx.AsyncClient(
            base_url=self.host,
            timeout=httpx.Timeout(timeout, connect=10.0),
        )

    async def close(self) -> None:
        """Close the underlying HTTP client."""
        await self._client.aclose()

    # ── Core Generation ─────────────────────────────────────

    async def generate(
        self,
        prompt: str,
        system_prompt: str | None = None,
        model: str = "qwen3.5:9b",
        options: dict[str, Any] | None = None,
    ) -> str:
        """Send a generation request and return the raw text response.

        Args:
            prompt: The user prompt.
            system_prompt: Optional system-level instructions.
            model: Ollama model name.
            options: Additional model options (temperature, num_ctx, etc.).

        Returns:
            The generated text string.

        Raises:
            ConnectionError: If Ollama is unreachable.
            RuntimeError: If Ollama returns an error.
        """
        payload: dict[str, Any] = {
            "model": model,
            "prompt": prompt,
            "stream": False,
        }
        if system_prompt:
            payload["system"] = system_prompt
        if options:
            payload["options"] = options

        start = time.monotonic()

        try:
            response = await self._client.post("/api/generate", json=payload)
            response.raise_for_status()
        except httpx.ConnectError as exc:
            raise ConnectionError(
                f"Could not connect to Ollama at {self.host}. "
                "Make sure Ollama is running."
            ) from exc
        except httpx.HTTPStatusError as exc:
            raise RuntimeError(
                f"Ollama returned HTTP {exc.response.status_code}: {exc.response.text}"
            ) from exc

        elapsed = time.monotonic() - start
        data = response.json()
        text = data.get("response", "")

        logger.info(
            "ollama.generate model=%s tokens=%s latency=%.1fs",
            model,
            data.get("eval_count", "?"),
            elapsed,
        )

        return text

    # ── JSON Generation ─────────────────────────────────────

    async def generate_json(
        self,
        prompt: str,
        system_prompt: str | None = None,
        model: str = "qwen3.5:9b",
        options: dict[str, Any] | None = None,
        max_retries: int = 2,
    ) -> dict:
        """Generate text and parse it as JSON, with retry on parse failures.

        Attempts to extract a JSON object from the LLM response. If the LLM
        wraps JSON in markdown code fences, those are stripped automatically.

        Args:
            prompt: The user prompt (should ask for JSON output).
            system_prompt: Optional system-level instructions.
            model: Ollama model name.
            options: Additional model options.
            max_retries: Number of additional attempts on JSON parse failure.

        Returns:
            Parsed JSON as a dict.

        Raises:
            ValueError: If JSON cannot be extracted after all retries.
        """
        last_error: Exception | None = None

        for attempt in range(1 + max_retries):
            raw = await self.generate(
                prompt=prompt,
                system_prompt=system_prompt,
                model=model,
                options=options,
            )
            try:
                return self._extract_json(raw)
            except (json.JSONDecodeError, ValueError) as exc:
                last_error = exc
                logger.warning(
                    "JSON parse failed (attempt %d/%d): %s",
                    attempt + 1,
                    1 + max_retries,
                    exc,
                )

        raise ValueError(
            f"Failed to extract valid JSON after {1 + max_retries} attempts. "
            f"Last error: {last_error}"
        )

    # ── Utility Methods ─────────────────────────────────────

    async def list_models(self) -> list[str]:
        """List all locally available model names."""
        try:
            response = await self._client.get("/api/tags")
            response.raise_for_status()
            data = response.json()
            return [m["name"] for m in data.get("models", [])]
        except httpx.HTTPError as exc:
            logger.error("Failed to list models: %s", exc)
            return []

    async def health_check(self) -> bool:
        """Check if Ollama is reachable."""
        try:
            response = await self._client.get("/")
            return response.status_code == 200
        except httpx.HTTPError:
            return False

    # ── Private Helpers ─────────────────────────────────────

    @staticmethod
    def _extract_json(text: str) -> dict:
        """Extract a JSON object from text that may contain markdown fences.

        Handles responses like:
            ```json
            {"key": "value"}
            ```
        as well as raw JSON or JSON mixed with surrounding text.
        """
        # Strip thinking tags (qwen3.5 sometimes emits <think>...</think>)
        text = re.sub(r"<think>.*?</think>", "", text, flags=re.DOTALL)

        # Try markdown code fence first
        match = re.search(r"```(?:json)?\s*\n(.*?)\n\s*```", text, re.DOTALL)
        if match:
            return json.loads(match.group(1).strip())

        # Try finding a raw JSON object
        match = re.search(r"\{.*\}", text, re.DOTALL)
        if match:
            return json.loads(match.group(0))

        raise ValueError("No JSON object found in response")
