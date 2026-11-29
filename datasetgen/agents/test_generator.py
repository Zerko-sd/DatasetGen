"""
Test Generator Agent.

Given a benchmark task and its reference solution, generates a comprehensive
pytest test suite including hidden edge cases.
"""

import json
import logging
from typing import Any

from datasetgen.agents.base import BaseAgent

logger = logging.getLogger(__name__)


class TestGeneratorAgent(BaseAgent):
    """Generates a comprehensive test suite for a benchmark task + solution."""

    def __init__(self, client, model: str | None = None) -> None:
        super().__init__(client=client, model=model, prompt_template="tests.md")

    @property
    def agent_name(self) -> str:
        return "TestGenerator"

    async def run(self, **kwargs: Any) -> dict:
        """Generate a test suite.

        Kwargs:
            task (dict): The task data from TaskGeneratorAgent.
            solution (dict): The solution data from SolutionGeneratorAgent.

        Returns:
            dict: Test data with keys: test_files (list of {filename, content}),
                  test_command (str), test_summary (str).
        """
        task: dict = kwargs["task"]
        solution: dict = kwargs["solution"]

        logger.info(
            "[%s] generating tests for task: %r",
            self.agent_name, task.get("title", "?"),
        )

        prompt = self._render_prompt(
            task_json=json.dumps(task, indent=2),
            solution_json=json.dumps(solution, indent=2),
        )
        tests = await self._call_llm_json(
            prompt=prompt,
            system_prompt=(
                "You are an expert QA engineer writing comprehensive pytest test suites. "
                "Output only valid JSON."
            ),
        )

        test_count = len(tests.get("test_files", []))
        logger.info("[%s] test suite generated: %d test files", self.agent_name, test_count)

        return tests
