"""Tests for the health endpoint."""

import pytest
from httpx import ASGITransport, AsyncClient

from app.api.health import router


@pytest.fixture
async def health_client():
    from fastapi import FastAPI

    app = FastAPI()
    app.include_router(router)
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac


async def test_health_returns_ok(health_client):
    resp = await health_client.get("/api/health")
    assert resp.status_code == 200
    assert resp.json() == {"status": "ok"}
