from uuid import UUID

import pytest
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from app.api.pipeline.index import get_llm
from app.config import Settings, get_settings
from app.database import Base, get_session
from app.main import app
from app.database.models import AuditRun, TextVersion
from app.services.llm import LLMProvider, normalize_whitespace


class NeverConvergingProvider(LLMProvider):
    async def audit(self, text: str) -> list[str]:
        return ["Keep changing the text."]

    async def polish(self, text: str, suggestions: list[str]) -> str:
        return normalize_whitespace(text) + " Improved."


async def test_start_cleans_whitespace_and_returns_uuid(client):
    response = await client.post(
        "/api/v1/pipeline/start", json={"text": "  build   a useful app  "}
    )

    assert response.status_code == 200
    tracking_id = response.json()["tracking_id"]
    assert str(UUID(tracking_id)) == tracking_id


async def test_start_rejects_blank_text(client):
    response = await client.post("/api/v1/pipeline/start", json={"text": "   \n\t"})

    assert response.status_code == 422


async def test_unknown_tracking_id_returns_404(client):
    response = await client.post("/api/v1/pipeline/audit/not-found")

    assert response.status_code == 404


async def test_audit_saves_suggestions_and_needs_polish(client):
    tracking_id = await start(client, "idea")

    response = await client.post(f"/api/v1/pipeline/audit/{tracking_id}")

    assert response.status_code == 200
    body = response.json()
    assert body["tracking_id"] == tracking_id
    assert body["needs_polish"] is True
    assert body["suggestions"]


async def test_audit_returns_no_polish_when_text_is_complete(client):
    tracking_id = await start(
        client,
        "A product brief for onboarding managers. Benefit: it clarifies goals and next steps.",
    )

    response = await client.post(f"/api/v1/pipeline/audit/{tracking_id}")

    assert response.status_code == 200
    assert response.json()["suggestions"] == []
    assert response.json()["needs_polish"] is False


async def test_finalize_iterates_until_converged(client):
    tracking_id = await start(client, "idea")

    response = await client.post(f"/api/v1/pipeline/finalize/{tracking_id}")

    assert response.status_code == 200
    body = response.json()
    assert body["iteration_count"] == 1
    assert "Benefit:" in body["final_text"]
    assert body["summary"] == "Converged after 1 polish iteration(s)."


async def test_finalize_respects_max_iterations(tmp_path):
    client, engine = await make_client_with_provider(tmp_path, NeverConvergingProvider())
    try:
        tracking_id = await start(client, "idea.")

        response = await client.post(
            f"/api/v1/pipeline/finalize/{tracking_id}?max_iterations=2"
        )

        assert response.status_code == 200
        body = response.json()
        assert body["iteration_count"] == 2
        assert "Stopped after max_iterations=2" in body["summary"]
    finally:
        await client.aclose()
        app.dependency_overrides.clear()
        await engine.dispose()


async def test_finalize_uses_configured_default_max_iterations(tmp_path):
    client, engine = await make_client_with_provider(
        tmp_path,
        provider=NeverConvergingProvider(),
        settings=Settings(max_iterations=2),
    )
    try:
        tracking_id = await start(client, "idea.")

        response = await client.post(f"/api/v1/pipeline/finalize/{tracking_id}")

        assert response.status_code == 200
        body = response.json()
        assert body["iteration_count"] == 2
        assert "Stopped after max_iterations=2" in body["summary"]
    finally:
        await client.aclose()
        app.dependency_overrides.clear()
        await engine.dispose()


async def test_finalize_persists_versions_and_audits(tmp_path):
    client, engine = await make_client_with_provider(tmp_path)
    try:
        tracking_id = await start(client, "idea")

        response = await client.post(f"/api/v1/pipeline/finalize/{tracking_id}")

        assert response.status_code == 200
        async_session = async_sessionmaker(engine, expire_on_commit=False)
        async with async_session() as session:
            version_count = await session.scalar(select(func.count()).select_from(TextVersion))
            audit_count = await session.scalar(select(func.count()).select_from(AuditRun))

        assert version_count == 2
        assert audit_count == 2
    finally:
        await client.aclose()
        app.dependency_overrides.clear()
        await engine.dispose()


async def start(client, text: str) -> str:
    response = await client.post("/api/v1/pipeline/start", json={"text": text})
    assert response.status_code == 200
    return response.json()["tracking_id"]


async def make_client_with_provider(tmp_path, provider=None, settings=None):
    from httpx import ASGITransport, AsyncClient

    from app.services.llm import FakeLLMProvider

    engine = create_async_engine(f"sqlite+aiosqlite:///{tmp_path}/custom.db")
    session_factory = async_sessionmaker(engine, expire_on_commit=False)

    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    async def override_session():
        async with session_factory() as session:
            yield session

    app.dependency_overrides[get_session] = override_session
    app.dependency_overrides[get_llm] = lambda: provider or FakeLLMProvider()
    if settings is not None:
        app.dependency_overrides[get_settings] = lambda: settings

    transport = ASGITransport(app=app)
    return AsyncClient(transport=transport, base_url="http://test"), engine
