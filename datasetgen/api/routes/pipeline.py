"""
Pipeline routes.

Trigger pipeline runs and persist results to the database.
"""

import logging

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from datasetgen.api.dependencies import get_db, get_pipeline
from datasetgen.database import crud
from datasetgen.database.schemas import PipelineRunRequest, PipelineRunResponse
from datasetgen.pipeline.pipeline import Pipeline

logger = logging.getLogger(__name__)

router = APIRouter()


@router.post("/run", response_model=PipelineRunResponse)
async def run_pipeline(
    request: PipelineRunRequest,
    db: AsyncSession = Depends(get_db),
):
    """Trigger a full pipeline run synchronously.

    Generates a benchmark task, solution, tests, validates in Docker,
    reviews quality, and persists everything to the database.

    This is a blocking call that may take several minutes depending
    on the model and complexity.
    """
    pipeline = get_pipeline()

    # Override model if provided
    if request.model:
        pipeline.model = request.model

    logger.info(
        "Pipeline run requested: topic=%r difficulty=%r",
        request.topic,
        request.difficulty,
    )

    try:
        result = await pipeline.run(
            topic=request.topic,
            difficulty=request.difficulty,
            max_retries=request.max_retries,
        )

        # Persist to database if pipeline succeeded
        task_id = None
        if result.success:
            try:
                task = await crud.persist_pipeline_result(
                    session=db,
                    result_dict=result.to_dict(),
                    model_used=pipeline.model,
                )
                task_id = task.id
                logger.info("Pipeline result persisted: task_id=%s", task_id)
            except Exception as exc:
                logger.error("Failed to persist result to DB: %s", exc)
                # Pipeline still succeeded even if DB write fails

        return PipelineRunResponse(
            success=result.success,
            task_id=task_id,
            title=result.task.get("title"),
            overall_score=result.review.get("overall_score"),
            approved=result.review.get("approved"),
            duration_seconds=result.metadata.get("total_duration_seconds"),
            error=result.error,
        )

    except ConnectionError as exc:
        raise HTTPException(
            status_code=503,
            detail=f"Ollama is not reachable: {exc}",
        )
    except Exception as exc:
        logger.error("Pipeline run failed: %s", exc, exc_info=True)
        raise HTTPException(
            status_code=500,
            detail=f"Pipeline execution failed: {exc}",
        )
