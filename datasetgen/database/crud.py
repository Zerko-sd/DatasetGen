"""
CRUD operations for the database layer.

All functions accept an AsyncSession and return ORM model instances
or Pydantic-serializable dicts.
"""

import logging
import uuid
from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from datasetgen.database.models import (
    Review,
    Solution,
    Task,
    TaskStatus,
    TestSuite,
    Validation,
)

logger = logging.getLogger(__name__)


# ── Task CRUD ───────────────────────────────────────────────


async def create_task(session: AsyncSession, data: dict[str, Any]) -> Task:
    """Create a new task record."""
    task = Task(
        title=data.get("title", ""),
        topic=data.get("topic", ""),
        difficulty=data.get("difficulty", "Hard"),
        description=data.get("description", ""),
        objective=data.get("objective", ""),
        project_structure=data.get("project_structure", []),
        provided_files=data.get("provided_files", []),
        constraints=data.get("constraints", []),
        expected_outcome=data.get("expected_outcome"),
    )
    session.add(task)
    await session.commit()
    await session.refresh(task)
    logger.info("Created task: %s (%s)", task.title, task.id)
    return task


async def get_task(session: AsyncSession, task_id: uuid.UUID) -> Task | None:
    """Get a task by ID with all related artifacts eagerly loaded."""
    stmt = (
        select(Task)
        .where(Task.id == task_id)
        .options(
            selectinload(Task.solution),
            selectinload(Task.test_suite),
            selectinload(Task.validation),
            selectinload(Task.review),
        )
    )
    result = await session.execute(stmt)
    return result.scalar_one_or_none()


async def list_tasks(
    session: AsyncSession,
    topic: str | None = None,
    difficulty: str | None = None,
    status: TaskStatus | None = None,
    limit: int = 50,
    offset: int = 0,
) -> list[Task]:
    """List tasks with optional filters."""
    stmt = select(Task).order_by(Task.created_at.desc()).limit(limit).offset(offset)

    if topic:
        stmt = stmt.where(Task.topic == topic)
    if difficulty:
        stmt = stmt.where(Task.difficulty == difficulty)
    if status:
        stmt = stmt.where(Task.status == status)

    result = await session.execute(stmt)
    return list(result.scalars().all())


async def update_task_status(
    session: AsyncSession, task_id: uuid.UUID, status: TaskStatus
) -> Task | None:
    """Update a task's status."""
    task = await session.get(Task, task_id)
    if task:
        task.status = status
        await session.commit()
        await session.refresh(task)
        logger.info("Updated task %s status to %s", task_id, status.value)
    return task


async def delete_task(session: AsyncSession, task_id: uuid.UUID) -> bool:
    """Delete a task and all related artifacts (cascade)."""
    task = await session.get(Task, task_id)
    if task:
        await session.delete(task)
        await session.commit()
        logger.info("Deleted task: %s", task_id)
        return True
    return False


# ── Solution CRUD ───────────────────────────────────────────


async def create_solution(
    session: AsyncSession, task_id: uuid.UUID, data: dict[str, Any], model_used: str
) -> Solution:
    """Create a solution record linked to a task."""
    solution = Solution(
        task_id=task_id,
        files=data.get("files", []),
        explanation=data.get("explanation"),
        model_used=model_used,
    )
    session.add(solution)
    await session.commit()
    await session.refresh(solution)
    return solution


# ── TestSuite CRUD ──────────────────────────────────────────


async def create_test_suite(
    session: AsyncSession, task_id: uuid.UUID, data: dict[str, Any], model_used: str
) -> TestSuite:
    """Create a test suite record linked to a task."""
    test_suite = TestSuite(
        task_id=task_id,
        test_files=data.get("test_files", []),
        test_command=data.get("test_command"),
        test_summary=data.get("test_summary"),
        model_used=model_used,
    )
    session.add(test_suite)
    await session.commit()
    await session.refresh(test_suite)
    return test_suite


# ── Validation CRUD ─────────────────────────────────────────


async def create_validation(
    session: AsyncSession, task_id: uuid.UUID, data: dict[str, Any]
) -> Validation:
    """Create a validation record linked to a task."""
    validation = Validation(
        task_id=task_id,
        passed=data.get("passed", False),
        stdout=data.get("stdout"),
        stderr=data.get("stderr"),
        exit_code=data.get("exit_code", -1),
        duration_seconds=data.get("duration_seconds"),
    )
    session.add(validation)
    await session.commit()
    await session.refresh(validation)
    return validation


# ── Review CRUD ─────────────────────────────────────────────


async def create_review(
    session: AsyncSession, task_id: uuid.UUID, data: dict[str, Any], model_used: str
) -> Review:
    """Create a review record linked to a task."""
    review = Review(
        task_id=task_id,
        scores=data.get("scores"),
        overall_score=data.get("overall_score"),
        approved=data.get("approved", False),
        justifications=data.get("justifications"),
        suggestions=data.get("suggestions"),
        model_used=model_used,
    )
    session.add(review)
    await session.commit()
    await session.refresh(review)
    return review


# ── Persist Full Pipeline Result ────────────────────────────


async def persist_pipeline_result(
    session: AsyncSession,
    result_dict: dict[str, Any],
    model_used: str,
) -> Task:
    """Persist a complete PipelineResult to the database.

    Creates task, solution, test_suite, validation, and review records.
    Returns the created Task ORM instance.
    """
    # Create task
    task = await create_task(session, result_dict["task"])

    # Create solution
    if result_dict.get("solution"):
        await create_solution(session, task.id, result_dict["solution"], model_used)

    # Create test suite
    if result_dict.get("tests"):
        await create_test_suite(session, task.id, result_dict["tests"], model_used)

    # Create validation
    if result_dict.get("validation"):
        await create_validation(session, task.id, result_dict["validation"])

    # Create review and update status
    if result_dict.get("review"):
        await create_review(session, task.id, result_dict["review"], model_used)
        approved = result_dict["review"].get("approved", False)
        status = TaskStatus.APPROVED if approved else TaskStatus.REJECTED
    elif result_dict.get("validation", {}).get("passed"):
        status = TaskStatus.VALIDATED
    else:
        status = TaskStatus.PENDING

    await update_task_status(session, task.id, status)

    return task
