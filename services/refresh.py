"""At most one refresh dispatch per Chicago day with a bounded failure lease."""

import asyncio
import os
from datetime import UTC, date, datetime
from zoneinfo import ZoneInfo

import aio_pika
import httpx
from fastapi import APIRouter, BackgroundTasks
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError

from services.store import database

router = APIRouter()


def chicago_day(now: datetime) -> date:
    return now.astimezone(ZoneInfo("America/Chicago")).date()


async def dispatch() -> bool:
    token = os.getenv("SDR_DISPATCH_TOKEN")
    if not token:
        return False
    url = "https://api.github.com/repos/SZun/callsign-to-local-sdr/actions/workflows/directory.yml/dispatches"
    try:
        async with httpx.AsyncClient(timeout=3) as client:
            response = await client.post(
                url, json={"ref": "main"}, headers={"Authorization": f"Bearer {token}"}
            )
            return response.is_success
    except httpx.HTTPError:
        return False


async def queue_maintenance() -> bool:
    """Drain a bounded cleanup job on demand, avoiding an always-on consumer."""
    url = os.getenv("AMQP_URL")
    if not url:
        return False
    try:
        async with asyncio.timeout(4), await aio_pika.connect(url) as connection:
            channel = await connection.channel()
            queue = await channel.declare_queue(
                "receiver.retention", durable=True, arguments={"x-max-length": 3}
            )
            await channel.default_exchange.publish(
                aio_pika.Message(b"expire"), routing_key=queue.name
            )
            message = await queue.get(fail=False)
            if message is None:
                return False
            async with message.process(requeue=True), database().begin() as c:
                await c.execute(
                    text(
                        "DELETE FROM receiver.observation WHERE observed_at < now()-interval '30 days'"
                    )
                )
                await c.execute(
                    text("DELETE FROM receiver.refresh WHERE day < current_date-30")
                )
            return True
    except (OSError, TimeoutError, SQLAlchemyError, aio_pika.exceptions.AMQPException):
        return False


async def run_refresh() -> str:
    day = chicago_day(datetime.now(UTC))
    async with database().begin() as c:
        lease = await c.scalar(
            text("""INSERT INTO receiver.refresh(day,lease_until)
            VALUES (:day, now()+interval '15 minutes') ON CONFLICT(day) DO UPDATE
            SET lease_until=EXCLUDED.lease_until
            WHERE NOT receiver.refresh.done AND receiver.refresh.lease_until<now()
            RETURNING day"""),
            {"day": day},
        )
    if not lease:
        return "current"
    if not await dispatch():
        return "deferred"
    async with database().begin() as c:
        await c.execute(
            text("UPDATE receiver.refresh SET done=true WHERE day=:day"), {"day": day}
        )
    return "requested"


@router.post("/refresh")
async def refresh(tasks: BackgroundTasks) -> dict[str, str]:
    if not os.getenv("DATABASE_URL"):
        return {"state": "static"}
    try:
        state = await run_refresh()
    except (OSError, TimeoutError, SQLAlchemyError):
        return {"state": "unavailable"}
    if state in ("requested", "deferred"):
        tasks.add_task(queue_maintenance)
    return {"state": state}
