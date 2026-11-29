"""
Task CRUD routes.

List, get, delete, and export generated benchmark tasks.
"""

import json
import logging
import uuid

from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import JSONResponse
from sqlalchemy.ext.asyncio import AsyncSession

from datasetgen.api.dependencies import get_db
from datasetgen.database import crud
from datasetgen.database.models import TaskStatus
from datasetgen.database.schemas import TaskFullResponse, TaskResponse

logger = logging.getLogger(__name__)

router = APIRouter()


@router.get("", response_model=list[TaskResponse])
async def list_tasks(
    topic: str | None = Query(None, description="Filter by topic"),
    difficulty: str | None = Query(None, description="Filter by difficulty"),
    status: str | None = Query(None, description="Filter by status"),
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
    db: AsyncSession = Depends(get_db),
):
    """List all generated tasks with optional filters."""
    task_status = None
    if status:
        try:
            task_status = TaskStatus(status)
        except ValueError:
            raise HTTPException(
                status_code=400,
                detail=f"Invalid status: {status}. Must be one of: {[s.value for s in TaskStatus]}",
            )

    tasks = await crud.list_tasks(
        session=db,
        topic=topic,
        difficulty=difficulty,
        status=task_status,
        limit=limit,
        offset=offset,
    )
    return tasks


@router.get("/{task_id}", response_model=TaskFullResponse)
async def get_task(
    task_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
):
    """Get a specific task with all related artifacts."""
    task = await crud.get_task(db, task_id)
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")
    return task


@router.delete("/{task_id}")
async def delete_task(
    task_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
):
    """Delete a task and all related artifacts."""
    deleted = await crud.delete_task(db, task_id)
    if not deleted:
        raise HTTPException(status_code=404, detail="Task not found")
    return {"message": "Task deleted", "id": str(task_id)}


@router.get("/{task_id}/export")
async def export_task(
    task_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
):
    """Export a task as a complete JSON object suitable for benchmarking.

    Returns the task, solution, tests, and review as a self-contained JSON,
    matching the format expected by coding agent evaluators.
    """
    task = await crud.get_task(db, task_id)
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")

    export = {
        "title": task.title,
        "topic": task.topic,
        "difficulty": task.difficulty,
        "description": task.description,
        "objective": task.objective,
        "project_structure": task.project_structure,
        "provided_files": task.provided_files,
        "constraints": task.constraints,
        "expected_outcome": task.expected_outcome,
    }

    if task.solution:
        export["solution"] = {
            "files": task.solution.files,
            "explanation": task.solution.explanation,
        }

    if task.test_suite:
        export["tests"] = {
            "test_files": task.test_suite.test_files,
            "test_command": task.test_suite.test_command,
        }

    if task.review:
        export["review"] = {
            "scores": task.review.scores,
            "overall_score": task.review.overall_score,
            "approved": task.review.approved,
        }

    return JSONResponse(content=export)
