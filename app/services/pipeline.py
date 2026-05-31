from sqlalchemy import Select, desc, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import AuditRun, PipelineRun, TextVersion
from app.services.llm import LLMProvider, normalize_whitespace


class PipelineNotFoundError(Exception):
    pass


class InvalidLLMResponseError(Exception):
    pass


async def start_pipeline(session: AsyncSession, text: str) -> str:
    cleaned_text = normalize_whitespace(text)
    pipeline_run = PipelineRun()
    session.add(pipeline_run)
    await session.flush()

    session.add(
        TextVersion(
            pipeline_run_id=pipeline_run.id,
            version=1,
            text=cleaned_text,
        )
    )
    await session.commit()
    return pipeline_run.tracking_id


async def audit_pipeline(
    session: AsyncSession, llm: LLMProvider, tracking_id: str
) -> list[str]:
    pipeline_run = await get_pipeline_run(session, tracking_id)
    current_text = await get_latest_text_version(session, pipeline_run.id)

    try:
        suggestions = await llm.audit(current_text.text)
    except ValueError as exc:
        raise InvalidLLMResponseError(str(exc)) from exc

    session.add(
        AuditRun(
            pipeline_run_id=pipeline_run.id,
            text_version_id=current_text.id,
            suggestions=suggestions,
        )
    )
    await session.commit()
    return suggestions


async def finalize_pipeline(
    session: AsyncSession, llm: LLMProvider, tracking_id: str, max_iterations: int = 8
) -> tuple[str, int, str]:
    pipeline_run = await get_pipeline_run(session, tracking_id)
    iterations = 0
    suggestions = await get_latest_suggestions_for_current_text(session, pipeline_run.id)

    if suggestions is None:
        suggestions = await audit_pipeline(session, llm, tracking_id)

    while suggestions and iterations < max_iterations:
        current_text = await get_latest_text_version(session, pipeline_run.id)
        improved_text = normalize_whitespace(await llm.polish(current_text.text, suggestions))

        session.add(
            TextVersion(
                pipeline_run_id=pipeline_run.id,
                version=current_text.version + 1,
                text=improved_text,
            )
        )
        await session.commit()
        iterations += 1
        suggestions = await audit_pipeline(session, llm, tracking_id)

    final_text = (await get_latest_text_version(session, pipeline_run.id)).text
    if suggestions:
        summary = (
            f"Stopped after max_iterations={max_iterations}; "
            f"{len(suggestions)} suggestions still remain."
        )
    else:
        summary = f"Converged after {iterations} polish iteration(s)."
    return final_text, iterations, summary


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
    return await require_scalar(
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


async def require_scalar(session: AsyncSession, statement: Select[tuple[TextVersion]]) -> TextVersion:
    result = await session.scalar(statement)
    if result is None:
        raise PipelineNotFoundError("Pipeline text version was not found")
    return result

