import os

import pytest

from services.store import load_directory, observe


async def test_snapshot_without_database(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("DATABASE_URL", raising=False)
    assert (await load_directory())["receivers"]
    await observe("kfs-omni", "unknown", None)


from sqlalchemy import text

from services.store import bundled, database, import_directory


@pytest.mark.skipif(
    not os.getenv("DATABASE_URL", "").endswith("/radio_test"),
    reason="requires disposable radio_test",
)
async def test_import_and_history() -> None:
    data = bundled()
    await import_directory(data)
    assert (await load_directory())["updatedAt"] == data["updatedAt"]
    with pytest.raises(ValueError):
        await import_directory({"receivers": []})
    assert (await load_directory())["receivers"]
    await observe("kfs-omni", "available", 2)
    async with database().begin() as c:
        assert await c.scalar(
            text("select count(*)>0 from receiver.observation where slots=2")
        )
        assert await c.scalar(
            text(
                "select count(*)>0 from receiver.station where ST_IsValid(position::geometry)"
            )
        )
