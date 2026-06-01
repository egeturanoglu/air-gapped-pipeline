from typing import Annotated

from fastapi import APIRouter, Depends

from app.config import Settings, get_settings
from app.services.llm import LLMProvider, build_llm_provider


def get_llm(settings: Annotated[Settings, Depends(get_settings)]) -> LLMProvider:
    return build_llm_provider(settings)


from app.api.pipeline.operations import audit, finalize, start

router = APIRouter(prefix="/api/v1/pipeline", tags=["pipeline"])
router.include_router(start.router)
router.include_router(audit.router)
router.include_router(finalize.router)
