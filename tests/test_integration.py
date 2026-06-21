"""End-to-end tests against a running app + Postgres.

Skipped unless TEST_DATABASE_URL is set. To run:

    docker compose up -d db
    # apply migrations against the compose DB, then:
    DATABASE_URL=postgresql+asyncpg://postgres:postgres@localhost:5432/bookstore \
    TEST_DATABASE_URL=1 pytest tests/test_integration.py
"""

import os

import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient

pytestmark = pytest.mark.skipif(
    not os.getenv("TEST_DATABASE_URL"),
    reason="set TEST_DATABASE_URL (and DATABASE_URL) to run integration tests",
)


@pytest_asyncio.fixture
async def client():
    from app.main import app

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac


async def test_health(client) -> None:
    response = await client.get("/health")
    assert response.status_code == 200


async def test_register_then_login(client) -> None:
    username = "itest_user"
    password = "supersecret123"

    await client.post("/auth/register", json={"username": username, "password": password})

    login = await client.post("/auth/login", json={"username": username, "password": password})
    assert login.status_code == 200
    body = login.json()
    assert body["data"]["access_token"]
