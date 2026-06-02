from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Path, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.pipeline.index import get_llm
from app.config import Settings, get_settings
from app.database import get_session
from app.database.schemas import FinalizeResponse
from app.services.llm import LLMProvider
from app.services.pipeline import (
    InvalidLLMResponseError,
    PipelineNotFoundError,
    finalize_pipeline,
)

router = APIRouter()


@router.post("/finalize/{tracking_id}", response_model=FinalizeResponse)
async def finalize(
    tracking_id: Annotated[str, Path(min_length=1)],
    session: Annotated[AsyncSession, Depends(get_session)],
    llm: Annotated[LLMProvider, Depends(get_llm)],
    settings: Annotated[Settings, Depends(get_settings)],
    max_iterations: Annotated[int | None, Query(ge=1, le=25)] = None,
) -> FinalizeResponse:
    try:
        final_text, iteration_count, summary = await finalize_pipeline(
            session,
            llm,
            tracking_id,
            max_iterations or settings.max_iterations,
        )
    except PipelineNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except InvalidLLMResponseError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc

    return FinalizeResponse(
        tracking_id=tracking_id,
        final_text=final_text,
        iteration_count=iteration_count,
        summary=summary,
    )
