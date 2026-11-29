"""
Reviewer Agent.

Reviews accepted benchmark tasks for quality across multiple dimensions:
clarity, completeness, realism, difficulty, testability, and hidden assumptions.
Returns a structured score and approval decision.
"""

import json
import logging
from typing import Any

from datasetgen.agents.base import BaseAgent

logger = logging.getLogger(__name__)


class ReviewerAgent(BaseAgent):
    """Reviews benchmark quality and returns scores + approval decision."""

    def __init__(self, client, model: str | None = None) -> None:
        super().__init__(client=client, model=model, prompt_template="reviewer.md")

    @property
    def agent_name(self) -> str:
        return "Reviewer"

    async def run(self, **kwargs: Any) -> dict:
        """Review a validated benchmark task.

        Kwargs:
            task (dict): The task data.
            solution (dict): The solution data.
            tests (dict): The test suite data.
            validation (dict): The validation result from the sandbox.

        Returns:
            dict: Review data with keys: scores (dict), overall_score (float),
                  approved (bool), justifications (dict), suggestions (list[str]).
        """
        task: dict = kwargs["task"]
        solution: dict = kwargs["solution"]
        tests: dict = kwargs["tests"]
        validation: dict = kwargs["validation"]

        logger.info(
            "[%s] reviewing task: %r",
            self.agent_name, task.get("title", "?"),
        )

        prompt = self._render_prompt(
            task_json=json.dumps(task, indent=2),
            solution_json=json.dumps(solution, indent=2),
            tests_json=json.dumps(tests, indent=2),
            difficulty=task.get("difficulty", "Hard"),
            validation_passed=validation.get("passed", False),
            validation_exit_code=validation.get("exit_code", -1),
            validation_duration=validation.get("duration_seconds", 0),
            validation_stdout=validation.get("stdout", ""),
            validation_stderr=validation.get("stderr", ""),
        )

        review = await self._call_llm_json(
            prompt=prompt,
            system_prompt=(
                "You are a senior engineering manager reviewing benchmark quality. "
                "Output only valid JSON."
            ),
        )

        score = review.get("overall_score", 0)
        approved = review.get("approved", False)
        logger.info(
            "[%s] review complete — score=%.1f approved=%s",
            self.agent_name, score, approved,
        )

        return review
