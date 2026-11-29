"""
SQLAlchemy ORM models for all persistent data.
"""

import enum
import uuid
from datetime import datetime, timezone

from sqlalchemy import (
    Boolean,
    Column,
    DateTime,
    Enum,
    Float,
    ForeignKey,
    Integer,
    String,
    Text,
)
from sqlalchemy.dialects.postgresql import JSON, UUID
from sqlalchemy.orm import relationship

from datasetgen.database.engine import Base


class TaskStatus(str, enum.Enum):
    """Lifecycle status of a generated task."""

    PENDING = "pending"
    VALIDATED = "validated"
    APPROVED = "approved"
    REJECTED = "rejected"


class Task(Base):
    """A generated benchmark task."""

    __tablename__ = "tasks"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    title = Column(String(500), nullable=False)
    topic = Column(String(200), nullable=False, index=True)
    difficulty = Column(String(50), nullable=False, index=True)
    description = Column(Text, nullable=False)
    objective = Column(Text, nullable=False)
    project_structure = Column(JSON, default=list)
    provided_files = Column(JSON, default=list)
    constraints = Column(JSON, default=list)
    expected_outcome = Column(Text, nullable=True)
    status = Column(Enum(TaskStatus), default=TaskStatus.PENDING, index=True)
    created_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))
    updated_at = Column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
    )

    # Relationships
    solution = relationship("Solution", back_populates="task", uselist=False, cascade="all, delete")
    test_suite = relationship("TestSuite", back_populates="task", uselist=False, cascade="all, delete")
    validation = relationship("Validation", back_populates="task", uselist=False, cascade="all, delete")
    review = relationship("Review", back_populates="task", uselist=False, cascade="all, delete")


class Solution(Base):
    """Reference solution for a task."""

    __tablename__ = "solutions"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    task_id = Column(UUID(as_uuid=True), ForeignKey("tasks.id", ondelete="CASCADE"), nullable=False, unique=True)
    files = Column(JSON, nullable=False)
    explanation = Column(Text, nullable=True)
    model_used = Column(String(200), nullable=True)
    created_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))

    task = relationship("Task", back_populates="solution")


class TestSuite(Base):
    """Test suite for a task."""

    __tablename__ = "test_suites"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    task_id = Column(UUID(as_uuid=True), ForeignKey("tasks.id", ondelete="CASCADE"), nullable=False, unique=True)
    test_files = Column(JSON, nullable=False)
    test_command = Column(String(500), nullable=True)
    test_summary = Column(Text, nullable=True)
    model_used = Column(String(200), nullable=True)
    created_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))

    task = relationship("Task", back_populates="test_suite")


class Validation(Base):
    """Sandbox execution result."""

    __tablename__ = "validations"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    task_id = Column(UUID(as_uuid=True), ForeignKey("tasks.id", ondelete="CASCADE"), nullable=False, unique=True)
    passed = Column(Boolean, nullable=False)
    stdout = Column(Text, nullable=True)
    stderr = Column(Text, nullable=True)
    exit_code = Column(Integer, nullable=False)
    duration_seconds = Column(Float, nullable=True)
    created_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))

    task = relationship("Task", back_populates="validation")


class Review(Base):
    """Quality review of a benchmark task."""

    __tablename__ = "reviews"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    task_id = Column(UUID(as_uuid=True), ForeignKey("tasks.id", ondelete="CASCADE"), nullable=False, unique=True)
    scores = Column(JSON, nullable=True)
    overall_score = Column(Float, nullable=True)
    approved = Column(Boolean, default=False)
    justifications = Column(JSON, nullable=True)
    suggestions = Column(JSON, nullable=True)
    model_used = Column(String(200), nullable=True)
    created_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))

    task = relationship("Task", back_populates="review")
