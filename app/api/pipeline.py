from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Path, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import Settings, get_settings
from app.db import get_session
from app.schemas import AuditResponse, FinalizeResponse, StartRequest, StartResponse
from app.services.llm import LLMProvider, build_llm_provider
from app.services.pipeline import (
    InvalidLLMResponseError,
    PipelineNotFoundError,
    audit_pipeline,
    finalize_pipeline,
    start_pipeline,
)

router = APIRouter(prefix="/api/v1/pipeline", tags=["pipeline"])


def get_llm(settings: Annotated[Settings, Depends(get_settings)]) -> LLMProvider:
    return build_llm_provider(settings)


@router.post("/start", response_model=StartResponse)
async def start(
    payload: StartRequest,
    session: Annotated[AsyncSession, Depends(get_session)],
) -> StartResponse:
    tracking_id = await start_pipeline(session, payload.text)
    return StartResponse(tracking_id=tracking_id)


@router.post("/audit/{tracking_id}", response_model=AuditResponse)
async def audit(
    tracking_id: Annotated[str, Path(min_length=1)],
    session: Annotated[AsyncSession, Depends(get_session)],
    llm: Annotated[LLMProvider, Depends(get_llm)],
) -> AuditResponse:
    try:
        suggestions = await audit_pipeline(session, llm, tracking_id)
    except PipelineNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except InvalidLLMResponseError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc

    return AuditResponse(
        tracking_id=tracking_id,
        suggestions=suggestions,
        needs_polish=bool(suggestions),
    )


@router.post("/finalize/{tracking_id}", response_model=FinalizeResponse)
async def finalize(
    tracking_id: Annotated[str, Path(min_length=1)],
    session: Annotated[AsyncSession, Depends(get_session)],
    llm: Annotated[LLMProvider, Depends(get_llm)],
    max_iterations: Annotated[int, Query(ge=1, le=25)] = 8,
) -> FinalizeResponse:
    try:
        final_text, iteration_count, summary = await finalize_pipeline(
            session, llm, tracking_id, max_iterations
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

