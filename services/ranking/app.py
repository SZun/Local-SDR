import math
from datetime import UTC, datetime

from fastapi import FastAPI
from pydantic import BaseModel

from services.health import router as health_router
from services.location.app import Position
from services.receiver.app import Candidate, Tuning

from .sky import RADIUS, sky_wave, strength

app = FastAPI()
app.include_router(health_router)


def miles(a: Position, b: Position | Candidate) -> float:
    lat1, lon1, lat2, lon2 = map(math.radians, (a.lat, a.lon, b.lat, b.lon))
    h = (
        math.sin((lat2 - lat1) / 2) ** 2
        + math.cos(lat1) * math.cos(lat2) * math.sin((lon2 - lon1) / 2) ** 2
    )
    return (2 * RADIUS / 1.609344) * math.asin(math.sqrt(min(1, h)))


def ground_wave(hz: int, distance: float) -> float | None:
    km = distance * 1.609344
    if not 0.001 <= km <= 100:
        return None
    try:
        from ITS.Propagation.LFMF.LFMF import LFMF, Polarization

        dbm = float(
            LFMF(
                10, 10, hz / 1e6, 10, 301, km, 15, 0.005, Polarization.Vertical
            ).P_rx__dbm
        )
        # Relative strength over a fixed -130 to -60 dBm window.
        return strength(dbm) if math.isfinite(dbm) else None
    except (OSError, ImportError, RuntimeError, ValueError):
        return None


def estimate(
    target: Position, station: Candidate, distance: float, hz: int, now: datetime
) -> float | None:
    km = distance * 1.609344
    sky = sky_wave(target, station, km, hz / 1e6, now)
    if sky is None or km > 100:
        return sky
    ground = ground_wave(hz, distance)
    return max(ground, sky) if ground is not None else None


class Rank(BaseModel):
    query: Tuning
    target: Position
    options: list[Candidate]


class Ranked(Candidate):
    miles: float
    reason: str
    score: float


class Results(BaseModel):
    options: list[Ranked]
    fallback: bool


@app.post("/rank")
async def rank(request: Rank) -> Results:
    viable = [
        (s, miles(request.target, s))
        for s in request.options
        if s.availability in ("available", "unknown")
    ]
    output: list[Ranked] = []
    now = datetime.now(UTC)
    predictions = [
        estimate(request.target, s, d, request.query.hz, now) for s, d in viable
    ]
    fallback = None in predictions
    nearest = min((d for candidate, d in viable if candidate.automatic), default=0)
    for (s, distance), signal in zip(viable, predictions, strict=True):
        proximity = 1 / (1 + distance / 100)
        quality = s.quality if s.quality is not None else 0.5
        capacity = s.capacity if s.capacity is not None else 0.0
        score = 0.5 * proximity + 0.35 * quality + 0.15 * capacity
        if not fallback and signal is not None:
            score = 0.3 * (proximity + quality + signal) + 0.1 * capacity
        reason = (
            "Closest compatible receiver with automatic tuning"
            if distance == nearest
            else (
                "Balance of distance, quality and capacity"
                if fallback
                else "Balance of estimated propagation, distance, quality and capacity"
            )
        )
        if not s.automatic:
            reason = "Manual tuning required"
        if s.availability == "unknown":
            reason += " · Availability unknown"
        if s.quality is None:
            reason += " · Quality unmeasured"
        output.append(
            Ranked(**s.model_dump(), score=score, miles=distance, reason=reason)
        )
    output.sort(
        key=lambda s: (
            not s.automatic,
            -s.score,
            s.availability == "unknown",
            s.id not in request.query.favorites,
            s.url.startswith("http:"),
            s.id,
        )
    )
    return Results(options=output, fallback=fallback)
