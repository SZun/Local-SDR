import asyncio
import logging
import re
from functools import cache
from pathlib import Path

import httpx
from fastapi import FastAPI
from pydantic import AliasPath, BaseModel, Field, TypeAdapter, field_validator

from services.health import router as health_router

from . import GRID, center, registration

app = FastAPI()
app.include_router(health_router)
for name in ("httpx", "httpcore"):
    logging.getLogger(name).setLevel(logging.WARNING)


class Locate(BaseModel):
    call: str
    grid: str | None = Field(default=None, max_length=100)

    @field_validator("call")
    @classmethod
    def normalize(cls, value: str) -> str:
        value = value.strip().upper()
        if not re.fullmatch(r"(?=.*[0-9])(?=.*[A-Z])[A-Z0-9]{3,12}", value):
            raise ValueError("Enter an ordinary call sign.")
        return value


class Position(BaseModel):
    lat: float = Field(ge=-90, le=90)
    lon: float = Field(ge=-180, le=180)


class Location(BaseModel):
    station: registration.StationInfo | None = None
    target: Position | None = None
    grid: str | None = None
    warning: str | None = None


def locate_grid(grid: str, station: registration.StationInfo | None = None) -> Location:
    lat, lon = center(grid)
    return Location(
        station=station, target=Position(lat=lat, lon=lon), grid=grid.upper()
    )


class Current(BaseModel):
    callsign: str
    operClass: object = None


class Square(BaseModel):
    gridsquare: str


class Callook(BaseModel):
    name: object = None
    second_line: object = Field(None, validation_alias=AliasPath("address", "line2"))
    status: str
    current: Current
    location: Square


class Message(BaseModel):
    status: str


class Call(BaseModel):
    fname: object = None
    name: object = None
    addr2: object = None
    state: object = None
    country: object = None
    license_code: object = Field(None, alias="class")
    call: str
    grid: str


class Payload(BaseModel):
    messages: Message
    callsign: Call


class HamDB(BaseModel):
    hamdb: Payload


async def resolve(query: Locate, client: httpx.AsyncClient) -> Location:
    if query.grid:
        return await asyncio.to_thread(manual, query.grid)
    call = query.call
    urls: list[str] = []
    if re.match(r"^(?:[KNW]|A[A-L])", call):
        urls.append(f"https://callook.info/{call}/json")
    # Send calls only to providers covering the ordinary national prefixes.
    if urls or re.match(r"^(?:V[A-GIKOY]|AX|C[F-KYZ]|D[A-R]|O[KL])", call):
        urls.append(f"https://api.hamdb.org/v1/{call.lower()}/json/local-sdr")
    warning = "No matching station location. Enter a grid, city or coordinates."
    for url in urls:
        try:
            async with asyncio.timeout(1.45):
                response = await client.get(url, follow_redirects=False)
                if response.status_code == 429:
                    warning = "Lookup quota reached. Enter a grid, city or coordinates."
                response.raise_for_status()
                if response.url.host == "callook.info":
                    record = Callook.model_validate_json(response.content)
                    if (
                        record.status == "VALID"
                        and record.current.callsign.upper() == call
                    ):
                        return locate_grid(
                            record.location.gridsquare,
                            registration.callook(
                                record.name,
                                record.second_line,
                                record.current.operClass,
                            ),
                        )
                else:
                    data = HamDB.model_validate_json(response.content).hamdb
                    if (
                        data.messages.status == "OK"
                        and data.callsign.call.upper() == call
                    ):
                        entry = data.callsign
                        return locate_grid(
                            entry.grid,
                            registration.hamdb(
                                entry.fname,
                                entry.name,
                                entry.addr2,
                                entry.state,
                                entry.country,
                                entry.license_code,
                            ),
                        )
        except (TimeoutError, httpx.HTTPError, ValueError):
            continue
    return Location(warning=warning)


@app.post("/locate")
async def locate(query: Locate) -> Location:
    async with httpx.AsyncClient(trust_env=False) as client:
        return await resolve(query, client)


@cache
def cities() -> dict[str, list[Position]]:
    index: dict[str, list[Position]] = {}
    path = Path(__file__).resolve().parents[2] / "web/static/cities.json"
    rows = TypeAdapter(list[tuple[str, str, float, float]]).validate_json(
        path.read_bytes()
    )
    for city, code, lat, lon in rows:
        name = city.casefold()
        country = code.casefold()
        point = Position(lat=lat, lon=lon)
        for key in [name, f"{name},{country}"]:
            index.setdefault(key, []).append(point)
    return index


def manual(value: str) -> Location:
    value = value.strip()
    if re.fullmatch(GRID, value.upper()):
        return locate_grid(value)
    parts = [p.strip() for p in value.split(",")]
    try:
        lat, lon = map(float, parts)
        point = Position(lat=lat, lon=lon)
    except ValueError:
        options = cities().get(",".join(parts).casefold(), [])
        if len(options) != 1:
            return Location(
                warning="Enter a unique city with country code, grid, or latitude, longitude."
            )
        point = options[0]
    x, y = (point.lon + 180) / 360, (point.lat + 90) / 180
    grid = ""
    for base in [18, 10, 24, 10]:
        start = ord("0" if base == 10 else "A")
        i, j = min(int(x * base), base - 1), min(int(y * base), base - 1)
        grid += chr(start + i) + chr(start + j)
        x, y = x * base - i, y * base - j
    return locate_grid(grid)
