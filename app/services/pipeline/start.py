from sqlalchemy.ext.asyncio import AsyncSession

from app.database.models import PipelineRun, TextVersion
from app.services.llm import normalize_whitespace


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
