from sqlalchemy.ext.asyncio import AsyncSession

from app.database.models import AuditRun
from app.services.llm import LLMProvider
from app.services.pipeline.errors import InvalidLLMResponseError
from app.services.pipeline.repository import get_latest_text_version, get_pipeline_run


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
