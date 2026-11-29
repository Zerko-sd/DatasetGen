"""
Pipeline — orchestrates all agents in sequence.

Flow:
    Topic → TaskGenerator → SolutionGenerator → TestGenerator
          → Validator (Docker) → [retry if fail]
          → Reviewer → Database → Result
"""

import json
import logging
import time
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from datasetgen.agents.task_generator import TaskGeneratorAgent
from datasetgen.agents.solution_generator import SolutionGeneratorAgent
from datasetgen.agents.test_generator import TestGeneratorAgent
from datasetgen.agents.validator import ValidatorAgent
from datasetgen.agents.reviewer import ReviewerAgent
from datasetgen.clients.ollama_client import OllamaClient
from datasetgen.sandbox.docker_runner import DockerRunner
from datasetgen.sandbox.executor import Executor
from datasetgen.config import settings

logger = logging.getLogger(__name__)


@dataclass
class PipelineResult:
    """Complete output of a single pipeline run."""

    success: bool
    task: dict = field(default_factory=dict)
    solution: dict = field(default_factory=dict)
    tests: dict = field(default_factory=dict)
    validation: dict = field(default_factory=dict)
    review: dict = field(default_factory=dict)
    metadata: dict = field(default_factory=dict)
    error: str | None = None

    def to_dict(self) -> dict:
        """Serialize the full result to a dict."""
        return {
            "success": self.success,
            "task": self.task,
            "solution": self.solution,
            "tests": self.tests,
            "validation": self.validation,
            "review": self.review,
            "metadata": self.metadata,
            "error": self.error,
        }

    def to_json(self, indent: int = 2) -> str:
        """Serialize the full result to a JSON string."""
        return json.dumps(self.to_dict(), indent=indent, default=str)


class Pipeline:
    """Orchestrates the full benchmark generation pipeline.

    Each stage is handled by an independent agent. The pipeline
    retries task generation on validation failure and persists
    results to disk and (optionally) to the database.
    """

    def __init__(
        self,
        client: OllamaClient | None = None,
        runner: DockerRunner | None = None,
        model: str | None = None,
    ) -> None:
        """
        Args:
            client: Shared OllamaClient. Creates one if not provided.
            runner: DockerRunner instance. Creates one if not provided.
            model: Override the default Ollama model for all agents.
        """
        self.client = client or OllamaClient(
            host=settings.ollama_host,
            timeout=settings.ollama_timeout,
        )
        self.model = model or settings.ollama_model
        runner = runner or DockerRunner()
        executor = Executor(runner=runner)

        # Initialize all agents
        self.task_generator = TaskGeneratorAgent(client=self.client, model=self.model)
        self.solution_generator = SolutionGeneratorAgent(client=self.client, model=self.model)
        self.test_generator = TestGeneratorAgent(client=self.client, model=self.model)
        self.validator = ValidatorAgent(executor=executor, client=self.client, model=self.model)
        self.reviewer = ReviewerAgent(client=self.client, model=self.model)

    async def run(
        self,
        topic: str,
        difficulty: str = "Hard",
        max_retries: int | None = None,
    ) -> PipelineResult:
        """Execute the full pipeline for a given topic.

        Args:
            topic: Engineering topic (e.g. 'docker', 'python', 'sql').
            difficulty: 'Easy', 'Medium', or 'Hard'.
            max_retries: Max attempts if validation fails (default from settings).

        Returns:
            PipelineResult with all artifacts and metadata.
        """
        retries = max_retries if max_retries is not None else settings.max_retries
        pipeline_start = time.monotonic()
        run_id = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")

        logger.info("=" * 60)
        logger.info("PIPELINE START — topic=%r difficulty=%r run_id=%s", topic, difficulty, run_id)
        logger.info("=" * 60)

        for attempt in range(1, retries + 1):
            logger.info("--- Attempt %d/%d ---", attempt, retries)

            try:
                result = await self._run_attempt(
                    topic=topic,
                    difficulty=difficulty,
                    attempt=attempt,
                )

                if result.validation.get("passed", False):
                    # Validation passed — proceed to review
                    logger.info("[Stage 5/5] Reviewing benchmark quality...")
                    review = await self.reviewer.run(
                        task=result.task,
                        solution=result.solution,
                        tests=result.tests,
                        validation=result.validation,
                    )
                    result.review = review

                    # Record metadata
                    elapsed = time.monotonic() - pipeline_start
                    result.metadata = {
                        "run_id": run_id,
                        "topic": topic,
                        "difficulty": difficulty,
                        "model": self.model,
                        "attempt": attempt,
                        "total_duration_seconds": round(elapsed, 2),
                        "timestamp": datetime.now(timezone.utc).isoformat(),
                    }
                    result.success = True

                    # Save to disk
                    self._save_result(result, run_id)

                    logger.info("=" * 60)
                    logger.info(
                        "PIPELINE SUCCESS — %r (score=%.1f, duration=%.0fs)",
                        result.task.get("title", "?"),
                        review.get("overall_score", 0),
                        elapsed,
                    )
                    logger.info("=" * 60)
                    return result

                else:
                    logger.warning(
                        "Validation FAILED on attempt %d: %s",
                        attempt,
                        result.validation.get("stderr", "")[:200],
                    )

            except Exception as exc:
                logger.error("Attempt %d failed with error: %s", attempt, exc, exc_info=True)

        # All retries exhausted
        elapsed = time.monotonic() - pipeline_start
        logger.error("PIPELINE FAILED — all %d attempts exhausted (%.0fs)", retries, elapsed)

        return PipelineResult(
            success=False,
            metadata={
                "run_id": run_id,
                "topic": topic,
                "difficulty": difficulty,
                "model": self.model,
                "attempts_exhausted": retries,
                "total_duration_seconds": round(elapsed, 2),
                "timestamp": datetime.now(timezone.utc).isoformat(),
            },
            error=f"All {retries} attempts failed validation.",
        )

    async def _run_attempt(
        self,
        topic: str,
        difficulty: str,
        attempt: int,
    ) -> PipelineResult:
        """Execute a single pipeline attempt (stages 1-4).

        Returns:
            PipelineResult with task, solution, tests, and validation filled.
        """
        # Stage 1: Generate task
        logger.info("[Stage 1/5] Generating benchmark task...")
        task = await self.task_generator.run(topic=topic, difficulty=difficulty)

        # Stage 2: Generate solution
        logger.info("[Stage 2/5] Generating reference solution...")
        solution = await self.solution_generator.run(task=task)

        # Stage 3: Generate tests
        logger.info("[Stage 3/5] Generating test suite...")
        tests = await self.test_generator.run(task=task, solution=solution)

        # Stage 4: Validate in Docker
        logger.info("[Stage 4/5] Validating in sandbox...")
        validation = await self.validator.run(task=task, solution=solution, tests=tests)

        return PipelineResult(
            success=False,  # Will be set to True after review
            task=task,
            solution=solution,
            tests=tests,
            validation=validation,
        )

    def _save_result(self, result: PipelineResult, run_id: str) -> None:
        """Save the pipeline result to disk as a JSON file."""
        output_dir = settings.generated_tasks_path
        output_dir.mkdir(parents=True, exist_ok=True)

        output_file = output_dir / f"task_{run_id}.json"
        output_file.write_text(result.to_json(), encoding="utf-8")
        logger.info("Result saved to: %s", output_file)
