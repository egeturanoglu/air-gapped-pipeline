from sqlalchemy import Select, desc, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database.models import AuditRun, PipelineRun, TextVersion
from app.services.pipeline.errors import PipelineNotFoundError


async def get_pipeline_run(session: AsyncSession, tracking_id: str) -> PipelineRun:
    pipeline_run = await session.scalar(
        select(PipelineRun).where(PipelineRun.tracking_id == tracking_id)
    )
    if pipeline_run is None:
        raise PipelineNotFoundError(f"Pipeline {tracking_id} was not found")
    return pipeline_run


async def get_latest_text_version(
    session: AsyncSession, pipeline_run_id: int
) -> TextVersion:
    return await require_text_version(
        session,
        select(TextVersion)
        .where(TextVersion.pipeline_run_id == pipeline_run_id)
        .order_by(desc(TextVersion.version))
        .limit(1),
    )


async def get_latest_suggestions_for_current_text(
    session: AsyncSession, pipeline_run_id: int
) -> list[str] | None:
    current_text = await get_latest_text_version(session, pipeline_run_id)
    latest_audit = await session.scalar(
        select(AuditRun)
        .where(AuditRun.text_version_id == current_text.id)
        .order_by(desc(AuditRun.created_at), desc(AuditRun.id))
        .limit(1)
    )
    if latest_audit is None:
        return None
    return latest_audit.suggestions


async def require_text_version(
    session: AsyncSession, statement: Select[tuple[TextVersion]]
) -> TextVersion:
    result = await session.scalar(statement)
    if result is None:
        raise PipelineNotFoundError("Pipeline text version was not found")
    return result
