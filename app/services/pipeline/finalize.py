from sqlalchemy.ext.asyncio import AsyncSession

from app.database.models import TextVersion
from app.services.llm import LLMProvider, normalize_whitespace
from app.services.pipeline.audit import audit_pipeline
from app.services.pipeline.repository import (
    get_latest_suggestions_for_current_text,
    get_latest_text_version,
    get_pipeline_run,
)


async def finalize_pipeline(
    session: AsyncSession, llm: LLMProvider, tracking_id: str, max_iterations: int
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
