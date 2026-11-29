"""
Solution Generator Agent.

Given ONLY a benchmark task, generates a complete reference implementation.
Has no access to tests (those come after).
"""

import json
import logging
from typing import Any

from datasetgen.agents.base import BaseAgent

logger = logging.getLogger(__name__)


class SolutionGeneratorAgent(BaseAgent):
    """Generates a reference implementation for a given benchmark task."""

    def __init__(self, client, model: str | None = None) -> None:
        super().__init__(client=client, model=model, prompt_template="solution.md")

    @property
    def agent_name(self) -> str:
        return "SolutionGenerator"

    async def run(self, **kwargs: Any) -> dict:
        """Generate a reference solution.

        Kwargs:
            task (dict): The task data from TaskGeneratorAgent.

        Returns:
            dict: Solution data with keys: files (list of {filename, content}),
                  explanation (str).
        """
        task: dict = kwargs["task"]

        logger.info(
            "[%s] generating solution for task: %r",
            self.agent_name, task.get("title", "?"),
        )

        prompt = self._render_prompt(task_json=json.dumps(task, indent=2))
        solution = await self._call_llm_json(
            prompt=prompt,
            system_prompt=(
                "You are an expert software engineer writing reference implementations. "
                "Output only valid JSON."
            ),
        )

        file_count = len(solution.get("files", []))
        logger.info("[%s] solution generated: %d files", self.agent_name, file_count)

        return solution
