"""
Validator Agent.

Unlike other agents, this does NOT call an LLM.
It uses the Docker sandbox to execute the solution + tests
and returns a structured pass/fail result.
"""

import logging
from typing import Any

from datasetgen.agents.base import BaseAgent
from datasetgen.sandbox.executor import Executor

logger = logging.getLogger(__name__)


class ValidatorAgent(BaseAgent):
    """Validates a task by running solution + tests in Docker.

    This agent does NOT use the LLM. It delegates to the Executor
    for sandboxed code execution.
    """

    def __init__(self, executor: Executor, client=None, model: str | None = None) -> None:
        """
        Args:
            executor: Executor instance for sandbox execution.
            client: OllamaClient (unused, but required by BaseAgent interface).
            model: Model name (unused).
        """
        # Pass client to satisfy BaseAgent, but we don't use it
        super().__init__(client=client, model=model, prompt_template=None)
        self.executor = executor

    @property
    def agent_name(self) -> str:
        return "Validator"

    async def run(self, **kwargs: Any) -> dict:
        """Validate by executing solution + tests in Docker.

        Kwargs:
            task (dict): The task data.
            solution (dict): The solution data.
            tests (dict): The test suite data.

        Returns:
            dict: Validation result with keys: passed (bool), exit_code (int),
                  stdout (str), stderr (str), duration_seconds (float),
                  error (str | None).
        """
        task: dict = kwargs["task"]
        solution: dict = kwargs["solution"]
        tests: dict = kwargs["tests"]

        logger.info(
            "[%s] validating task: %r",
            self.agent_name, task.get("title", "?"),
        )

        result = self.executor.execute(
            solution=solution,
            tests=tests,
            task=task,
        )

        logger.info(
            "[%s] validation %s (exit_code=%d, duration=%.1fs)",
            self.agent_name,
            "PASSED" if result.passed else "FAILED",
            result.exit_code,
            result.duration_seconds,
        )

        return {
            "passed": result.passed,
            "exit_code": result.exit_code,
            "stdout": result.stdout,
            "stderr": result.stderr,
            "duration_seconds": result.duration_seconds,
            "error": result.error,
        }
