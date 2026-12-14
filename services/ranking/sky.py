"""See MODEL.md for PyIRI provenance, assumptions and limitations."""

from datetime import datetime
from functools import cache
from math import atan2, ceil, cos, degrees, hypot, log10, radians, sin
from pathlib import Path

from services.location.app import Position
from services.receiver.app import Candidate

RADIUS = 6371.0
HEIGHT = 300.0


@cache
def table() -> bytes:
    raw = Path(__file__).with_name("fof2.bin").read_bytes()
    if len(raw) != 12 * 24 * 19 * 36 or 0 in raw:
        raise ValueError("Invalid F2 climatology")
    return raw


def vector(point: Position | Candidate) -> tuple[float, float, float]:
    lat, lon = radians(point.lat), radians(point.lon)
    return cos(lat) * cos(lon), cos(lat) * sin(lon), sin(lat)


def sky_wave(
    origin: Position, destination: Candidate, km: float, mhz: float, utc: datetime
) -> float | None:
    angle = km / RADIUS
    if km < 0.001 or abs(sin(angle)) < 1e-7:
        return None
    hops = ceil(km / 3500)
    a, b = vector(origin), vector(destination)
    try:
        data = table()
    except (ValueError, OSError):
        return None
    offset = ((utc.month - 1) * 24 + utc.hour) * 19 * 36
    critical = 256
    for hop in range(hops):
        # Spherical interpolation. The common denominator cancels in atan2.
        t = (hop + 0.5) / hops
        x, y, z = (
            v * sin((1 - t) * angle) + w * sin(t * angle)
            for v, w in zip(a, b, strict=True)
        )
        row = round((degrees(atan2(z, hypot(x, y))) + 90) / 10)
        col = round((degrees(atan2(y, x)) + 180) / 10) % 36
        critical = min(critical, data[offset + row * 36 + col])
    half = angle / (2 * hops)
    radial = HEIGHT + RADIUS * (1 - cos(half))
    leg = hypot(radial, RADIUS * sin(half))
    muf = critical * 0.1 * leg / radial
    support = max(0.0, min(1.0, (1.10 - mhz / muf) / 0.25))
    loss = 32.45 + 20 * log10(mhz * leg * 2 * hops) + 10 * hops
    return support * strength(40 - loss)


def strength(dbm: float) -> float:
    return min(1.0, max(0.0, (dbm + 130) / 70))
