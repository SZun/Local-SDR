import asyncio
import os
from collections.abc import AsyncGenerator, Awaitable, Callable

import httpx
from fastapi import BackgroundTasks
from pydantic import BaseModel, TypeAdapter

from services.location.app import Locate, Location, locate
from services.ranking.app import Rank, Results, miles, rank
from services.receiver.app import (
    Candidate,
    Checks,
    Observation,
    Station,
    Tuning,
    candidates,
    check,
    compatible,
    statuses,
)

from .schema import Position, Receiver, SearchInput, SearchResult, StationInfo, Status

type Catalog = Callable[[], Awaitable[list[Station]]]


async def invoke[T](
    env: str,
    path: str,
    data: BaseModel,
    adapter: TypeAdapter[T],
    local: Callable[[], Awaitable[T]],
) -> T:
    base = os.getenv(env)
    if not base:
        return await local()
    async with httpx.AsyncClient(trust_env=False) as client:
        response = await client.post(base.rstrip("/") + path, json=data.model_dump())
        response.raise_for_status()
        return adapter.validate_json(response.content)


tasks: set[asyncio.Task[None]] = set()


async def observe(request: Checks, catalog: Catalog | None) -> list[Observation]:
    async def local() -> list[Observation]:
        if catalog:
            return await check(request, await catalog())
        background = BackgroundTasks()
        data = await statuses(request, background)
        task = asyncio.create_task(background())
        tasks.add(task)
        task.add_done_callback(tasks.discard)
        return data

    return await invoke(
        "RECEIVER_URL", "/check", request, TypeAdapter(list[Observation]), local
    )


async def search(input: SearchInput, catalog: Catalog | None = None) -> SearchResult:
    query = Tuning.model_validate(vars(input))
    lookup = Locate(call=input.call, grid=input.grid)
    async with asyncio.timeout(4.9):
        location = await invoke(
            "LOCATION_URL",
            "/locate",
            lookup,
            TypeAdapter(Location),
            lambda: locate(lookup),
        )
        if not location.target:
            return SearchResult(
                station=None,
                target=None,
                grid=None,
                options=[],
                warnings=[location.warning or "Enter a grid."],
                needs_location=True,
            )
        target = location.target

        async def local() -> list[Candidate]:
            return (
                compatible(await catalog(), query)
                if catalog
                else await candidates(query)
            )

        options = await invoke(
            "RECEIVER_URL", "/compatible", query, TypeAdapter(list[Candidate]), local
        )
        options.sort(key=lambda s: miles(target, s))
        if len(options) > 32:
            # Keep nearby stations plus the strongest per ten-degree cell.
            diverse: dict[tuple[int, int], Candidate] = {}
            for s in sorted(
                options[16:],
                key=lambda s: -(s.quality if s.quality is not None else 0.5),
            ):
                diverse.setdefault((int(s.lat // 10), int(s.lon // 10)), s)
            options = options[:16] + list(diverse.values())[:16]
        request = Rank(query=query, target=target, options=options)

        async def evaluate() -> Results:
            return await invoke(
                "RANKING_URL",
                "/rank",
                request,
                TypeAdapter(Results),
                lambda: rank(request),
            )

        preliminary = await evaluate()
        checks = Checks(
            ids=[s.id for s in preliminary.options[:8]], stop_after_four=True
        )
        observations = await observe(checks, catalog) if checks.ids else []
        states = {s.id: s for s in observations}
        request.options = [s for s in options if s.id in states]
        for option in request.options:
            state = states.get(option.id)
            if state:
                option.availability = state.availability
                option.free_slots = state.free_slots
                option.capacity = state.capacity
                if state.quality is not None:
                    option.quality = state.quality
                option.checked_at = state.checked_at
        ranked = await evaluate()
        warnings: list[str] = []
        if any(s.availability in {"offline", "full"} for s in observations):
            warnings.append("Skipped full or offline receivers.")
        if not ranked.options:
            warnings.append(
                "No compatible public receiver found. Try another mode or retry later."
            )
        elif ranked.fallback:
            warnings.append(
                "Comparable propagation estimates unavailable. Ranked by distance, quality and capacity."
            )
        results = [
            Receiver(**s.model_dump(exclude={"score", "capacity"}))
            for s in ranked.options[:4]
        ]
        return SearchResult(
            station=StationInfo(**location.station.model_dump())
            if location.station
            else None,
            target=Position(**target.model_dump()),
            grid=location.grid,
            options=results,
            warnings=warnings,
            needs_location=False,
        )


async def updates(ids: list[str]) -> AsyncGenerator[Status]:
    if not 1 <= len(ids) <= 4:
        return
    request = Checks(ids=ids)
    while True:
        values = await observe(request, None)
        if not values:
            return
        for status in values:
            if status.id in ids and status.checked_at:
                yield Status(**status.model_dump(exclude={"capacity", "quality"}))
        await asyncio.sleep(30)
