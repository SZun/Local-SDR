import httpx
import pytest
from hypothesis import given
from hypothesis import strategies as st

from services.location import center
from services.location.app import Locate, manual, resolve


def test_grid_center() -> None:
    assert center("FN31pr") == pytest.approx((41.72916667, -72.708333))
    assert center("AA00") == (-89.5, -179)
    assert center("AA00AA00") == pytest.approx((-89.99791667, -179.99583333))
    for bad in ["", "FN31YZ", "AA00/", "SS12", "FN3", "12AB"]:
        with pytest.raises(ValueError):
            center(bad)


async def test_fallback_ignores_old_alias_and_discards_profile() -> None:
    requests: list[str] = []

    def provider(request: httpx.Request) -> httpx.Response:
        requests.append(str(request.url))
        if request.url.host == "callook.info":
            return httpx.Response(
                200,
                json={
                    "status": "VALID",
                    "current": {"callsign": "W1AB"},
                    "location": {"gridsquare": "FN31"},
                },
            )
        return httpx.Response(
            200,
            json={
                "hamdb": {
                    "messages": {"status": "OK"},
                    "callsign": {"call": "W1AW", "grid": "FN31pr", "name": "secret"},
                }
            },
        )

    async with httpx.AsyncClient(transport=httpx.MockTransport(provider)) as client:
        result = await resolve(Locate(call="w1aw"), client)
        assert result.grid == "FN31PR"
        assert "secret" not in result.model_dump_json()
        assert requests == [
            "https://callook.info/W1AW/json",
            "https://api.hamdb.org/v1/w1aw/json/local-sdr",
        ]


@pytest.mark.parametrize("manual", ["Chicago, US", "41.85, -87.65", "EN61eu"])
async def test_manual_override(manual: str) -> None:
    async with httpx.AsyncClient(
        transport=httpx.MockTransport(lambda _: pytest.fail("external lookup"))
    ) as client:
        result = await resolve(Locate(call="W1AW", grid=manual), client)
        assert result.target and result.grid and result.grid.startswith("EN61")
        assert result.target.lat == pytest.approx(41.85, abs=0.04)


async def test_unsupported_country_does_not_disclose_lookup() -> None:
    async with httpx.AsyncClient(
        transport=httpx.MockTransport(lambda _: pytest.fail("ineligible provider"))
    ) as client:
        result = await resolve(Locate(call="JA1XYZ"), client)
    assert result.target is None


@pytest.mark.parametrize("failure", ["quota", "redirect", "malformed", "mismatch"])
async def test_provider_failure_asks_for_grid(failure: str) -> None:
    def provider(request: httpx.Request) -> httpx.Response:
        if request.url.scheme != "https":
            pytest.fail("unsafe redirect")
        if failure == "quota":
            return httpx.Response(429)
        if failure == "redirect":
            return httpx.Response(302, headers={"location": "http://example.org"})
        if failure == "malformed":
            return httpx.Response(200, content=b"garbage")
        return httpx.Response(
            200,
            json={
                "hamdb": {
                    "messages": {"status": "OK"},
                    "callsign": {"call": "W1AW", "grid": "FN31"},
                }
            },
        )

    async with httpx.AsyncClient(transport=httpx.MockTransport(provider)) as client:
        result = await resolve(Locate(call="VE3OSC"), client)
    assert result.target is None
    if failure == "quota":
        assert result.warning and "quota" in result.warning


@given(st.floats(-90, 90), st.floats(-180, 180))
def test_coordinate_conversion_keeps_input_inside_cell(lat: float, lon: float) -> None:
    result = manual(f"{lat},{lon}")
    assert result.target
    assert abs(result.target.lat - lat) <= 1 / 480 + 1e-10
    assert abs(result.target.lon - lon) <= 1 / 240 + 1e-10


def test_city_and_published_offline_coordinates_agree() -> None:
    assert manual("Abéché, TD").grid == "KK03JT99"


@pytest.mark.parametrize("provider", ["Callook", "HamDB"])
async def test_registration_summary_is_limited_to_display_fields(provider: str) -> None:
    call = "W1AW" if provider == "Callook" else "VE3ABC"
    record = (
        {
            "status": "VALID",
            "name": "ARRL HQ OPERATORS CLUB",
            "current": {"callsign": call, "operClass": "EXTRA"},
            "location": {"gridsquare": "FN31pr"},
            "address": {"line1": "private street", "line2": "NEWINGTON, CT 06111-1234"},
            "trustee": {"name": "private trustee"},
        }
        if provider == "Callook"
        else {
            "hamdb": {
                "messages": {"status": "OK"},
                "callsign": {
                    "call": call,
                    "fname": "ALEX",
                    "name": "EXAMPLE",
                    "grid": "FN03",
                    "addr1": "private",
                    "addr2": "NORTH YORK",
                    "state": "ON",
                    "country": "Canada",
                    "class": "Basic",
                },
            }
        }
    )
    async with httpx.AsyncClient(
        transport=httpx.MockTransport(lambda _: httpx.Response(200, json=record))
    ) as client:
        result = await resolve(Locate(call=call), client)
    assert result.station is not None
    assert result.station.source == provider
    assert result.station.locality == (
        "Newington, CT" if provider == "Callook" else "North York, ON, Canada"
    )
    assert result.station.name == (
        "ARRL HQ OPERATORS CLUB" if provider == "Callook" else "ALEX EXAMPLE"
    )
    assert result.station.license_class == (
        "Extra" if provider == "Callook" else "BASIC"
    )
    assert (
        "private" not in result.model_dump_json()
        and "06111" not in result.model_dump_json()
    )


async def test_hamdb_club_name_without_city() -> None:
    record = {
        "hamdb": {
            "messages": {"status": "OK"},
            "callsign": {"call": "VE3ABC", "name": "NORTH RADIO CLUB", "grid": "FN03"},
        }
    }
    async with httpx.AsyncClient(
        transport=httpx.MockTransport(lambda _: httpx.Response(200, json=record))
    ) as client:
        result = await resolve(Locate(call="VE3ABC"), client)
    assert result.station and result.station.name == "NORTH RADIO CLUB"
    assert result.station.locality == ""
