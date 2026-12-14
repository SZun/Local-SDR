import asyncio
import os
from datetime import UTC, date, datetime
from unittest.mock import AsyncMock

import pytest
from fastapi import FastAPI
from httpx import ASGITransport, AsyncClient
from sqlalchemy import text

from services.refresh import chicago_day, queue_maintenance, router, run_refresh
from services.store import database


async def test_unconfigured(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("DATABASE_URL", raising=False)
    app = FastAPI()
    app.include_router(router)
    async with AsyncClient(
        transport=ASGITransport(app=app), base_url="http://test"
    ) as client:
        assert (await client.post("/refresh")).json() == {"state": "static"}


def test_local_date() -> None:
    assert chicago_day(datetime(2026, 1, 2, 5, 59, tzinfo=UTC)) == date(2026, 1, 1)
    assert chicago_day(datetime(2026, 7, 2, 5, 0, tzinfo=UTC)) == date(2026, 7, 2)


@pytest.mark.skipif(
    not os.getenv("DATABASE_URL", "").endswith("/radio_test"),
    reason="requires disposable radio_test",
)
async def test_single_lease(monkeypatch: pytest.MonkeyPatch) -> None:
    async with database().begin() as c:
        await c.execute(text("DELETE FROM receiver.refresh"))
    dispatch = AsyncMock(return_value=True)
    monkeypatch.setattr("services.refresh.dispatch", dispatch)
    monkeypatch.delenv("AMQP_URL", raising=False)
    states = await asyncio.gather(run_refresh(), run_refresh())
    assert sorted(states) == ["current", "requested"]
    dispatch.assert_awaited_once()


@pytest.mark.skipif(
    "AMQP_URL" not in os.environ
    or not os.getenv("DATABASE_URL", "").endswith("/radio_test"),
    reason="requires local test services",
)
async def test_amqp_job() -> None:
    assert await queue_maintenance()
