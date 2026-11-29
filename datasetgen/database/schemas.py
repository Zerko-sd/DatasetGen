"""
Pydantic schemas for API request/response serialization.
"""

import uuid
from datetime import datetime
from typing import Any

from pydantic import BaseModel, Field


# ── Request Schemas ─────────────────────────────────────────


class PipelineRunRequest(BaseModel):
    """Request to trigger a pipeline run."""

    topic: str = Field(..., description="Engineering topic (e.g. 'python', 'docker').")
    difficulty: str = Field(default="Hard", description="Easy, Medium, or Hard.")
    max_retries: int = Field(default=3, ge=1, le=10)
    model: str | None = Field(default=None, description="Override the default Ollama model.")


# ── Provided File ───────────────────────────────────────────


class ProvidedFile(BaseModel):
    filename: str
    content: str


# ── Task Schemas ────────────────────────────────────────────


class TaskBase(BaseModel):
    title: str
    topic: str
    difficulty: str
    description: str
    objective: str
    project_structure: list[str] = []
    provided_files: list[ProvidedFile] = []
    constraints: list[str] = []
    expected_outcome: str | None = None


class TaskResponse(TaskBase):
    id: uuid.UUID
    status: str
    created_at: datetime
    updated_at: datetime | None = None

    model_config = {"from_attributes": True}


# ── Solution Schemas ────────────────────────────────────────


class SolutionFile(BaseModel):
    filename: str
    content: str


class SolutionResponse(BaseModel):
    id: uuid.UUID
    task_id: uuid.UUID
    files: list[SolutionFile]
    explanation: str | None = None
    model_used: str | None = None
    created_at: datetime

    model_config = {"from_attributes": True}


# ── Test Schemas ────────────────────────────────────────────


class TestFile(BaseModel):
    filename: str
    content: str


class TestSuiteResponse(BaseModel):
    id: uuid.UUID
    task_id: uuid.UUID
    test_files: list[TestFile]
    test_command: str | None = None
    test_summary: str | None = None
    model_used: str | None = None
    created_at: datetime

    model_config = {"from_attributes": True}


# ── Validation Schemas ──────────────────────────────────────


class ValidationResponse(BaseModel):
    id: uuid.UUID
    task_id: uuid.UUID
    passed: bool
    stdout: str | None = None
    stderr: str | None = None
    exit_code: int
    duration_seconds: float | None = None
    created_at: datetime

    model_config = {"from_attributes": True}


# ── Review Schemas ──────────────────────────────────────────


class ReviewResponse(BaseModel):
    id: uuid.UUID
    task_id: uuid.UUID
    scores: dict[str, int] | None = None
    overall_score: float | None = None
    approved: bool
    justifications: dict[str, str] | None = None
    suggestions: list[str] | None = None
    model_used: str | None = None
    created_at: datetime

    model_config = {"from_attributes": True}


# ── Full Task Response (with all artifacts) ─────────────────


class TaskFullResponse(TaskResponse):
    """Task with all related artifacts."""

    solution: SolutionResponse | None = None
    test_suite: TestSuiteResponse | None = None
    validation: ValidationResponse | None = None
    review: ReviewResponse | None = None

    model_config = {"from_attributes": True}


# ── Pipeline Result ─────────────────────────────────────────


class PipelineRunResponse(BaseModel):
    """Response after a pipeline run completes."""

    success: bool
    task_id: uuid.UUID | None = None
    title: str | None = None
    overall_score: float | None = None
    approved: bool | None = None
    duration_seconds: float | None = None
    error: str | None = None
