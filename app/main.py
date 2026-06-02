from contextlib import asynccontextmanager
from collections.abc import AsyncGenerator

from fastapi import FastAPI

from app.api.pipeline.index import router as pipeline_router
from app.database import init_db


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    await init_db()
    yield


app = FastAPI(
    title="Iterative Idea Polisher",
    version="0.1.0",
    description="Air-gapped, stateless LLM pipeline for iterative idea polishing.",
    lifespan=lifespan,
)
app.include_router(pipeline_router)


@app.get("/health")
async def health() -> dict[str, str]:
    return {"status": "ok"}
