"""Write a public report containing only reviewed IDs and timestamps."""

import asyncio
import json
from datetime import UTC, datetime

from pydantic import TypeAdapter

from scripts.catalog import DIRECTORY, load_directory
from services.receiver.app import Station, reachable


async def report(version: str, stations: list[Station]) -> dict[str, object]:
    results = await asyncio.gather(*(reachable(s, timeout=4) for s in stations))
    return {
        "directory": version,
        "checkedAt": datetime.now(UTC).isoformat(),
        "reachable": [s.id for s, ok in zip(stations, results, strict=True) if ok],
    }


if __name__ == "__main__":
    data = load_directory(DIRECTORY)
    stations = TypeAdapter(list[Station]).validate_python(data["receivers"])
    print(json.dumps(asyncio.run(report(data["updatedAt"], stations))))
