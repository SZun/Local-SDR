from collections.abc import AsyncGenerator

import strawberry
from strawberry.extensions import MaskErrors


@strawberry.input
class SearchInput:
    call: str
    hz: int
    mode: str
    grid: str | None = None
    favorites: list[str] = strawberry.field(default_factory=list)
    exclusions: list[str] = strawberry.field(default_factory=list)


@strawberry.type
class Position:
    lat: float
    lon: float


@strawberry.type
class Status:
    id: str
    availability: str
    free_slots: int | None
    checked_at: str | None


@strawberry.type
class Receiver(Status):
    lat: float
    lon: float
    name: str
    network: str
    url: str
    miles: float
    automatic: bool
    antenna: str
    min_hz: int
    max_hz: int
    quality: float | None
    reason: str


@strawberry.type
class StationInfo:
    name: str
    locality: str
    license_class: str
    source: str


@strawberry.type
class SearchResult:
    station: StationInfo | None
    target: Position | None
    grid: str | None
    options: list[Receiver]
    warnings: list[str]
    needs_location: bool


@strawberry.type
class Query:
    @strawberry.field
    async def find_receivers(self, input: SearchInput) -> SearchResult:
        from .search import search

        return await search(input)


@strawberry.type
class Subscription:
    @strawberry.subscription
    async def availability(self, ids: list[str]) -> AsyncGenerator[Status]:
        from .search import updates

        async for value in updates(ids):
            yield value


schema = strawberry.Schema(
    query=Query, subscription=Subscription, extensions=[MaskErrors]
)
