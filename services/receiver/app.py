import asyncio
import re
import socket
from collections.abc import Awaitable, Callable
from datetime import UTC, datetime
from ipaddress import ip_address
from urllib.parse import urlsplit

import httpx
from fastapi import BackgroundTasks, FastAPI
from pydantic import BaseModel, Field, TypeAdapter, field_validator

from services.health import router as health_router
from services.location.app import Position

from . import kiwi, openwebrx, websdr
from .status import Identifier, Observation

app = FastAPI()
app.include_router(health_router)
builders = {"KiwiSDR": kiwi.tune, "WebSDR": websdr.tune, "OpenWebRX": openwebrx.tune}


class Tuning(BaseModel):
    hz: int = Field(ge=1800000, le=30000000)
    mode: str = Field(pattern=r"^[A-Z0-9-]{1,15}$")
    exclusions: list[Identifier] = Field(default_factory=list, max_length=250)
    favorites: list[Identifier] = Field(default_factory=list, max_length=250)


class Station(Position):
    id: Identifier
    name: str
    network: str
    baseUrl: str
    minHz: int = Field(ge=0)
    maxHz: int = Field(gt=0)
    modes: list[str]
    antenna: str
    automatic: bool
    restricted: bool = False
    quality: float | None = Field(default=None, ge=0, le=1)
    statusUrl: str | None = None

    @field_validator("baseUrl")
    @classmethod
    def validate_destination(cls, url: str) -> str:
        if not re.fullmatch(
            r"https?://(?:[a-zA-Z0-9-]+\.)+[a-zA-Z]{2,63}(?::[0-9]{1,5})?(?:/(?:index1a\.html)?)?",
            url,
        ):
            raise ValueError("Invalid receiver address")
        address = urlsplit(url)
        if (
            address.port == 0
            or not address.hostname
            or address.hostname.endswith(
                (".internal", ".local", ".localhost", ".home", ".lan")
            )
        ):
            raise ValueError("Private receiver address")
        return url


class Candidate(Observation):
    name: str
    lat: float
    lon: float
    network: str
    url: str
    min_hz: int
    max_hz: int
    automatic: bool
    antenna: str


def compatible(stations: list[Station], query: Tuning) -> list[Candidate]:
    result: list[Candidate] = []
    for s in stations:
        if (
            s.restricted
            or s.id in query.exclusions
            or query.mode not in s.modes
            or not s.minHz <= query.hz <= s.maxHz
        ):
            continue
        build = builders.get(s.network)
        automatic = s.automatic and build is not None
        suffix = build(query.hz, query.mode) if build and automatic else ""
        result.append(
            Candidate(
                id=s.id,
                name=s.name,
                lat=s.lat,
                lon=s.lon,
                network=s.network,
                url=s.baseUrl + suffix,
                min_hz=s.minHz,
                max_hz=s.maxHz,
                automatic=automatic,
                antenna=s.antenna,
                quality=s.quality,
            )
        )
    return result


class Checks(BaseModel):
    ids: list[Identifier] = Field(max_length=8)
    stop_after_four: bool = False


async def resolve(host: str, port: int) -> list[str]:
    records = await asyncio.get_running_loop().getaddrinfo(
        host, port, family=socket.AF_INET, type=socket.SOCK_STREAM
    )
    return [str(record[4][0]) for record in records]


async def probe(
    station: Station,
    resolver: Callable[[str, int], Awaitable[list[str]]] = resolve,
    transport: httpx.AsyncBaseTransport | None = None,
) -> Observation:
    unknown = Observation(id=station.id)
    address = urlsplit(station.baseUrl)
    host = address.hostname
    if (
        not host
        or station.network != "KiwiSDR"
        or (address.scheme, address.port)
        not in {("https", None), ("https", 443), ("http", 8073)}
        or station.statusUrl != f"{address.scheme}://{address.netloc}/status"
        or address.path not in ("", "/")
    ):
        return unknown
    try:
        async with asyncio.timeout(0.55):
            port = address.port or 443
            ips = [ip_address(ip) for ip in await resolver(host, port)]
            if not ips or any(not ip.is_global or ip.is_multicast for ip in ips):
                return unknown
            # Pin the reviewed IP while retaining the original TLS identity.
            async with (
                httpx.AsyncClient(
                    trust_env=False, follow_redirects=False, transport=transport
                ) as client,
                client.stream(
                    "GET",
                    f"{address.scheme}://{ips[0]}:{port}/status",
                    headers={"Host": address.netloc, "Accept-Encoding": "identity"},
                    extensions={"sni_hostname": host},
                ) as response,
            ):
                if (
                    response.status_code != 200
                    or response.headers.get("content-encoding", "identity")
                    != "identity"
                ):
                    return unknown
                body = bytearray()
                async for chunk in response.aiter_raw():
                    body.extend(chunk)
                    if len(body) > 32768:
                        return unknown
                return kiwi.parse_status(station.id, body.decode())
    except (httpx.HTTPError, OSError, ValueError):
        return unknown


async def reachable(station: Station, timeout: float = 0.9) -> bool:
    """Fetch only reviewed landing pages. Never follow redirects or start a stream."""
    address = urlsplit(station.baseUrl)
    host = address.hostname
    port = address.port or (443 if address.scheme == "https" else 80)
    if station.restricted or not host or port not in {80, 443, 8073, 8075, 8901, 8902}:
        return False
    try:
        async with asyncio.timeout(timeout):
            ips = [ip_address(ip) for ip in await resolve(host, port)]
            if not ips or any(not ip.is_global or ip.is_multicast for ip in ips):
                return False
            async with (
                httpx.AsyncClient(trust_env=False, follow_redirects=False) as client,
                client.stream(
                    "GET",
                    f"{address.scheme}://{ips[0]}:{port}{address.path}",
                    headers={"Host": address.netloc, "Accept-Encoding": "identity"},
                    extensions={"sni_hostname": host},
                ) as response,
            ):
                return (
                    response.status_code == 200
                    and response.headers.get("content-type", "")
                    .lower()
                    .split(";")[0]
                    .strip()
                    == "text/html"
                )
    except (httpx.HTTPError, OSError, ValueError):
        return False


async def inspect_station(station: Station, verify_page: bool) -> Observation:
    if not verify_page:
        return await probe(station)
    ok, status = await asyncio.gather(reachable(station), probe(station))
    if not ok:
        return Observation(
            id=station.id,
            availability="offline",
            checked_at=datetime.now(UTC).isoformat(),
        )
    return status


async def check(request: Checks, stations: list[Station]) -> list[Observation]:
    by_id = {s.id: s for s in stations if not s.restricted}
    selected = [by_id[i] for i in dict.fromkeys(request.ids) if i in by_id]
    result: list[Observation] = []
    for offset in range(0, len(selected), 4):
        result.extend(
            await asyncio.gather(
                *(
                    inspect_station(s, request.stop_after_four)
                    for s in selected[offset : offset + 4]
                )
            )
        )
        if (
            request.stop_after_four
            and sum(o.availability == "available" for o in result) >= 4
        ):
            break
    return result


async def directory() -> list[Station]:
    from services.store import load_directory

    snapshot = await load_directory()
    return TypeAdapter(list[Station]).validate_python(snapshot["receivers"])


@app.post("/compatible")
async def candidates(query: Tuning) -> list[Candidate]:
    return compatible(await directory(), query)


@app.post("/check")
async def statuses(request: Checks, tasks: BackgroundTasks) -> list[Observation]:
    from services.store import observe

    result = await check(request, await directory())
    for status in result:
        if status.availability != "unknown":
            tasks.add_task(observe, status.id, status.availability, status.free_slots)
    return result
