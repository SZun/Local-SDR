from datetime import datetime, tzinfo
from pathlib import Path

import httpx
import pytest
from graphql import build_schema, parse, validate

from services.gateway.app import app
from services.gateway.schema import SearchInput, schema
from services.gateway.search import search
from services.location.app import app as location_app
from services.ranking.app import app as ranking_app
from services.receiver.app import Station
from services.receiver.app import app as receiver_app
from tests.test_receiver import station


def test_operations_match_schema() -> None:
    assert not validate(
        build_schema(schema.as_str()),
        parse(Path("web/src/lib/search.graphql").read_text()),
    )


async def catalog() -> list[Station]:
    return [station(id=str(i), lat=i + 20) for i in range(10)]


async def test_search(monkeypatch: pytest.MonkeyPatch) -> None:
    async def online(s: Station) -> bool:
        return True

    monkeypatch.setattr("services.receiver.app.reachable", online)

    # Fix the clock because actual ionospheric conditions change the ordering.
    class ReferenceClock:
        @staticmethod
        def now(zone: tzinfo) -> datetime:
            return datetime(2026, 12, 14, 0, tzinfo=zone)

    monkeypatch.setattr("services.ranking.app.datetime", ReferenceClock)

    result = await search(
        SearchInput(call="w1aw", hz=7100000, grid="EN61", mode="USB", exclusions=["9"]),
        catalog,
    )
    assert [s.id for s in result.options] == ["8", "7", "6", "5"]
    assert result.options[0].url == "https://radio.example/?f=7100usb"
    assert result.options[0].availability == "unknown"
    assert "Skipped full or offline receivers." not in result.warnings
    assert not result.needs_location


async def test_graphql_allowlist() -> None:
    async with httpx.AsyncClient(
        base_url="http://test", transport=httpx.ASGITransport(app=app)
    ) as client:
        assert (
            await client.post(
                "/graphql", json={"query": "{ __schema { queryType { name } } }"}
            )
        ).status_code == 400
        assert (await client.post("/graphql", content="x" * 17000)).status_code == 413
        query = Path("web/src/lib/search.graphql").read_text().split("subscription")[0]
        response = await client.post(
            "/graphql",
            json={
                "query": query,
                "variables": {
                    "input": {
                        "call": "W1AW",
                        "hz": 7100000,
                        "mode": "USB",
                        "grid": "bad grid",
                    }
                },
            },
        )
        assert response.headers["cache-control"] == "no-store"
        assert response.json()["data"]["findReceivers"]["needsLocation"]


async def test_health() -> None:
    for api in [app, location_app, ranking_app, receiver_app]:
        async with httpx.AsyncClient(
            base_url="http://trial", transport=httpx.ASGITransport(app=api)
        ) as client:
            assert (await client.get("/health")).status_code == 200


async def test_invalid_variables_are_redacted() -> None:
    async with httpx.AsyncClient(
        base_url="http://test", transport=httpx.ASGITransport(app=app)
    ) as client:
        query = Path("web/src/lib/search.graphql").read_text().split("subscription")[0]
        response = await client.post(
            "/graphql",
            json={
                "query": query,
                "variables": {
                    "input": {"call": "private-call", "mode": "USB", "hz": 7100000}
                },
            },
        )
        assert response.json()["errors"]
        assert "private-call" not in response.text


async def test_quota_and_allowlist_for_minified_apollo_and_websocket() -> None:
    import json

    from services.gateway.app import allowed

    query, sub = Path("web/src/lib/search.graphql").read_text().split("subscription")
    sub = "subscription" + sub
    body = json.dumps({"type": "subscribe", "payload": {"query": sub}})
    assert allowed(body, True)
    assert not allowed(body)
    assert not allowed(
        json.dumps({"type": "subscribe", "payload": {"query": query}}), True
    )
    assert allowed(
        json.dumps({"query": " ".join(query.replace("lat", "lat __typename").split())})
    )
    async with httpx.AsyncClient(
        base_url="http://test",
        transport=httpx.ASGITransport(app=app, client=("192.0.2.56", 8080)),
    ) as client:
        for _ in range(40):
            assert (await client.post("/graphql", json={})).status_code == 400
        assert (await client.post("/graphql", json={})).status_code == 429


async def test_unchecked_receivers_do_not_backfill_failures(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    async def unavailable(s: Station) -> bool:
        return False

    monkeypatch.setattr("services.receiver.app.reachable", unavailable)
    result = await search(
        SearchInput(call="W1AW", hz=7100000, grid="EN61", mode="USB"), catalog
    )
    assert not result.options


async def test_station_returned_even_without_receivers(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from services.location.app import Locate, Location, locate_grid
    from services.location.registration import StationInfo

    async def registration(query: Locate) -> Location:
        return locate_grid(
            "FN31",
            StationInfo(
                name="Test Club",
                locality="Newington, CT",
                license_class="",
                source="Callook",
            ),
        )

    async def empty() -> list[Station]:
        return []

    monkeypatch.setattr("services.gateway.search.locate", registration)
    result = await search(SearchInput(call="W1AW", hz=7100000, mode="USB"), empty)
    assert result.station and result.station.locality == "Newington, CT"
    assert result.options == []
