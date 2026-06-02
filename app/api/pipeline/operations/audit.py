from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Path
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.pipeline.index import get_llm
from app.database import get_session
from app.database.schemas import AuditResponse
from app.services.llm import LLMProvider
from app.services.pipeline import (
    InvalidLLMResponseError,
    PipelineNotFoundError,
    audit_pipeline,
)

router = APIRouter()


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
