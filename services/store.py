"""Public receiver state only. Searches and preferences never reach these tables."""

import asyncio
import os
from functools import lru_cache
from pathlib import Path
from typing import cast

from sqlalchemy import select, text
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.ext.asyncio import AsyncEngine, create_async_engine
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column
from sqlalchemy.pool import NullPool

from scripts.catalog import load_directory as read_catalog

CATALOG = Path(__file__).resolve().parents[1] / "web/static/directory.json"


class Base(DeclarativeBase):
    pass


class Station(Base):
    __tablename__ = "station"
    __table_args__ = ({"schema": "receiver"},)
    id: Mapped[str] = mapped_column(primary_key=True)
    record: Mapped[dict[str, object]] = mapped_column(JSONB)
    missed: Mapped[int]
    published: Mapped[str]


def db_url(url: str) -> str:
    return "postgresql+psycopg://" + url.split("://", 1)[1]


@lru_cache(maxsize=2)
def engine(url: str) -> AsyncEngine:
    return create_async_engine(
        db_url(url), poolclass=NullPool, connect_args={"connect_timeout": 3}
    )


def database() -> AsyncEngine:
    return engine(os.environ["DATABASE_URL"])


def bundled() -> dict[str, object]:
    return read_catalog(CATALOG)


async def import_directory(data: dict[str, object]) -> None:
    # Only ingest the validated, locally deployed catalog.
    if not data.get("receivers") or data != bundled():
        raise ValueError("Unknown or empty snapshot")
    rows = cast(list[dict[str, object]], data["receivers"])
    async with database().begin() as c:
        await c.execute(text("LOCK TABLE receiver.station IN SHARE ROW EXCLUSIVE MODE"))
        latest = await c.scalar(text("SELECT max(published) FROM receiver.station"))
        if latest and latest >= str(data["updatedAt"]):
            return
        await c.execute(
            text("UPDATE receiver.station SET missed=missed+1 WHERE missed<2")
        )
        for row in rows:
            import json

            await c.execute(
                text("""INSERT INTO receiver.station(id,record,position,published)
              VALUES (:id,CAST(:record AS jsonb),ST_SetSRID(ST_MakePoint(:lon,:lat),4326),:date)
              ON CONFLICT (id) DO UPDATE SET record=EXCLUDED.record,
              position=EXCLUDED.position,published=EXCLUDED.published,missed=0"""),
                {
                    "id": row["id"],
                    "record": json.dumps(row),
                    "lon": row["lon"],
                    "lat": row["lat"],
                    "date": data["updatedAt"],
                },
            )


async def load_directory() -> dict[str, object]:
    if os.getenv("DATABASE_URL"):
        try:
            async with asyncio.timeout(0.7), database().connect() as c:
                rows = (
                    await c.execute(
                        select(Station.record, Station.published)
                        .where(Station.missed < 2)
                        .order_by(Station.published.desc())
                    )
                ).all()
                if rows:
                    return {
                        "updatedAt": rows[0].published,
                        "receivers": [r.record for r in rows],
                    }
        except (SQLAlchemyError, TimeoutError, OSError):
            pass
    return bundled()


async def observe(station_id: str, availability: str, free_slots: int | None) -> None:
    if not os.getenv("DATABASE_URL") or availability == "unknown":
        return
    try:
        async with asyncio.timeout(0.7), database().begin() as c:
            await c.execute(
                text("""INSERT INTO receiver.observation(station,availability,slots)
                SELECT id,:status,:slots FROM receiver.station WHERE id=:station"""),
                {"station": station_id, "status": availability, "slots": free_slots},
            )
            await c.execute(
                text("""DELETE FROM receiver.observation WHERE
                observed_at < now()-interval '30 days' OR id <=
                (SELECT max(id)-100000 FROM receiver.observation)""")
            )
    except (SQLAlchemyError, TimeoutError, OSError):
        return


if __name__ == "__main__":
    asyncio.run(import_directory(bundled()))
