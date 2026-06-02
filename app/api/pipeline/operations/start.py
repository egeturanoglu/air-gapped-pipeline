from typing import Annotated

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_session
from app.database.schemas import StartRequest, StartResponse
from app.services.pipeline import start_pipeline

router = APIRouter()


@router.post("/start", response_model=StartResponse)
async def start(
    payload: StartRequest,
    session: Annotated[AsyncSession, Depends(get_session)],
) -> StartResponse:
    tracking_id = await start_pipeline(session, payload.text)
    return StartResponse(tracking_id=tracking_id)
