"""
Task Generator Agent.

Generates one realistic benchmark engineering task for a given topic
and difficulty. Includes self-critique refinement rounds.
"""

import json
import logging
from typing import Any

from datasetgen.agents.base import BaseAgent
from datasetgen.config import settings

logger = logging.getLogger(__name__)


class TaskGeneratorAgent(BaseAgent):
    """Generates a single benchmark task from a topic and difficulty."""

    def __init__(self, client, model: str | None = None) -> None:
        super().__init__(client=client, model=model, prompt_template="task.md")

    @property
    def agent_name(self) -> str:
        return "TaskGenerator"

    async def run(self, **kwargs: Any) -> dict:
        """Generate a benchmark task.

        Kwargs:
            topic (str): The engineering topic (e.g. 'docker', 'python', 'sql').
            difficulty (str): One of 'Easy', 'Medium', 'Hard'.
            refinement_rounds (int): Number of self-critique rounds (default from settings).

        Returns:
            dict: Structured task data with keys: title, topic, difficulty,
                  description, objective, project_structure, provided_files,
                  constraints, expected_outcome.
        """
        topic: str = kwargs["topic"]
        difficulty: str = kwargs.get("difficulty", "Hard")
        rounds: int = kwargs.get("refinement_rounds", settings.refinement_rounds)

        logger.info(
            "[%s] generating task — topic=%r difficulty=%r rounds=%d",
            self.agent_name, topic, difficulty, rounds,
        )

        # ── Initial generation ──────────────────────────────
        prompt = self._render_prompt(topic=topic, difficulty=difficulty)
        task_data = await self._call_llm_json(
            prompt=prompt,
            system_prompt=(
                "You are an expert benchmark task designer for evaluating "
                "AI coding agents. Output only valid JSON."
            ),
        )

        # ── Self-critique refinement loop ───────────────────
        for round_num in range(1, rounds + 1):
            logger.info("[%s] refinement round %d/%d", self.agent_name, round_num, rounds)

            critique = await self._critique(task_data, difficulty)
            task_data = await self._refine(task_data, critique, topic, difficulty)

        logger.info("[%s] task generated: %r", self.agent_name, task_data.get("title", "?"))
        return task_data

    # ── Private: Critique & Refine ──────────────────────────

    async def _critique(self, task_data: dict, difficulty: str) -> str:
        """Ask the LLM to critique the generated task."""
        critique_prompt = (
            "You are a strict, detail-oriented benchmark reviewer.\n\n"
            "Critique this benchmark task:\n\n"
            f"```json\n{json.dumps(task_data, indent=2)}\n```\n\n"
            "Evaluate:\n"
            "1. Is the JSON valid and complete with all required fields?\n"
            "2. Is the task realistic and production-grade (not a textbook problem)?\n"
            "3. Is the objective clear and unambiguous?\n"
            "4. Are provided files syntactically valid?\n"
            "5. Could this be objectively verified with automated tests?\n"
            f"6. Is it appropriate for {difficulty} difficulty?\n\n"
            "Write a brief critique pointing out any flaws. If perfect, write 'Perfect'."
        )
        return await self._call_llm(
            prompt=critique_prompt,
            system_prompt="You are a strict benchmark quality critic.",
        )

    async def _refine(
        self, task_data: dict, critique: str, topic: str, difficulty: str
    ) -> dict:
        """Refine the task based on the critique."""
        refine_prompt = (
            "You are an expert benchmark task designer.\n\n"
            "Improve this benchmark task based on the critique below.\n\n"
            "--- PREVIOUS TASK ---\n"
            f"```json\n{json.dumps(task_data, indent=2)}\n```\n\n"
            "--- CRITIQUE ---\n"
            f"{critique}\n\n"
            "--- INSTRUCTIONS ---\n"
            "Fix all identified flaws. Keep the same JSON schema.\n"
            f"Topic: {topic}, Difficulty: {difficulty}\n\n"
            "Return ONLY the improved JSON object. No explanations."
        )
        return await self._call_llm_json(
            prompt=refine_prompt,
            system_prompt="You are an expert benchmark task designer. Output only valid JSON.",
        )
