import httpx
import pytest

from services.receiver.app import Checks, Station, Tuning, check, compatible, probe
from services.receiver.kiwi import parse_status


def station(**kwargs: object) -> Station:
    return Station.model_validate(
        {
            "id": "one",
            "network": "KiwiSDR",
            "name": "Radio",
            "baseUrl": "https://radio.example/",
            "lat": 41,
            "lon": -87,
            "minHz": 0,
            "maxHz": 30000000,
            "modes": ["USB"],
            "antenna": "wire",
            "automatic": True,
        }
        | kwargs
    )


@pytest.mark.parametrize(
    ("network", "suffix"),
    [
        ("KiwiSDR", "?f=14250.001usb"),
        ("WebSDR", "?tune=14250.001usb"),
        ("OpenWebRX", "#freq=14250001,mod=usb"),
    ],
)
def test_tuning(network: str, suffix: str) -> None:
    query = Tuning(hz=14250001, mode="USB", exclusions=["other"])
    matches = compatible(
        [
            station(network=network),
            station(id="other"),
            station(modes=["AM"]),
            station(maxHz=7100000),
            station(restricted=True),
        ],
        query,
    )
    assert [m.url for m in matches] == ["https://radio.example/" + suffix]


@pytest.mark.parametrize(
    "unsafe",
    [
        "https://127.0.0.1/",
        "https://example.org@localhost/",
        "javascript:alert(1)",
        "https://foo.example/?token=123",
        "http://10.1.2.3/",
        "https://radio.example/#x",
        "http://localhost/",
        "https://123.4/",
    ],
)
def test_no_untrusted_destinations(unsafe: str) -> None:
    with pytest.raises(ValueError):
        station(baseUrl=unsafe)


@pytest.mark.parametrize(
    ("body", "state", "free"),
    [
        ("status=active\nusers=1\nusers_max=8", "available", 7),
        ("status=active\nusers=8\nusers_max=8", "full", 0),
        ("status=offline", "offline", None),
        ("status=active\nusers=-1\nusers_max=2", "unknown", None),
        ("garbage", "unknown", None),
    ],
)
def test_kiwi_status(body: str, state: str, free: int | None) -> None:
    status = parse_status("one", body)
    assert (status.availability, status.free_slots) == (state, free)


@pytest.mark.parametrize(
    ("network", "suffix"),
    [
        ("KiwiSDR", "?f=29600nbfm"),
        ("WebSDR", "?tune=29600fm"),
        ("OpenWebRX", "#freq=29600000,mod=nfm"),
    ],
)
def test_fm(network: str, suffix: str) -> None:
    base = "https://radio.example/index1a.html"
    assert (
        compatible(
            [station(network=network, modes=["FM"], baseUrl=base)],
            Tuning(hz=29600000, mode="FM"),
        )[0].url
        == base + suffix
    )


async def test_no_observation_when_probe_not_permitted() -> None:
    result = await check(
        Checks(ids=["one", "absent"]),
        [station(statusUrl="https://evil.example/status")],
    )
    assert [(s.id, s.availability) for s in result] == [("one", "unknown")]


async def test_approved_http_uses_pinned_address() -> None:
    async def resolve(host: str, port: int) -> list[str]:
        assert (host, port) == ("radio.example", 8073)
        return ["8.8.8.8"]

    def transport(request: httpx.Request) -> httpx.Response:
        assert str(request.url) == "http://8.8.8.8:8073/status"
        assert request.headers["Host"] == "radio.example:8073"
        return httpx.Response(
            200, stream=httpx.ByteStream(b"status=active\nusers=2\nusers_max=6")
        )

    base = "http://radio.example:8073/"
    result = await probe(
        station(baseUrl=base, statusUrl=base + "status"),
        resolve,
        httpx.MockTransport(transport),
    )
    assert result.free_slots == 4


@pytest.mark.parametrize(
    "ip", ["10.1.2.3", "127.0.0.1", "224.0.0.1", "169.254.1.2", "100.64.1.1"]
)
async def test_private_or_mixed_dns_addresses_block_the_probe(ip: str) -> None:
    async def resolve(host: str, port: int) -> list[str]:
        return ["8.8.8.8", ip]

    result = await probe(
        station(statusUrl="https://radio.example/status"),
        resolve,
        httpx.MockTransport(lambda _: pytest.fail("request to untrusted destination")),
    )
    assert result.availability == "unknown"


def test_status_requests_are_limited() -> None:
    with pytest.raises(ValueError):
        Checks(ids=[str(i) for i in range(9)])


@pytest.mark.parametrize("invalid", [0, 0.5, -1, 2, 100])
def test_observations_reject_unphysical_capacity(invalid: float) -> None:
    from services.receiver.status import Observation

    if 0 <= invalid <= 1:
        assert Observation(id="test", capacity=invalid).capacity == invalid
    else:
        with pytest.raises(ValueError):
            Observation(id="test", capacity=invalid)


def test_live_hf_quality_is_independent_of_receiver_load() -> None:
    base = "status=active\nusers_max=4\nusers=1\n"
    sample = parse_status("sample", base + "snr=11,18")
    assert sample.quality == pytest.approx(0.6)
    assert sample.free_slots == 3
    for invalid in ("", "15", "10,0", "10,-1", "11,not-a-number", "15,9999"):
        reading = parse_status("sample", base + "snr=" + invalid)
        assert reading.quality is None
        assert reading.availability == "available"


@pytest.mark.parametrize(
    "case", ["refused", "timeout", "redirect", "error", "html", "private"]
)
async def test_search_checks_receiver_website(
    case: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    async def lookup(host: str, port: int) -> list[str]:
        return ["127.0.0.1" if case == "private" else "8.8.8.8"]

    async def respond(
        self: httpx.AsyncHTTPTransport, request: httpx.Request
    ) -> httpx.Response:
        assert case != "private"
        assert str(request.url) == "http://8.8.8.8:8902/index1a.html"
        assert request.headers["Host"] == "radio.example:8902"
        if case == "refused":
            raise httpx.ConnectError("refused")
        if case == "timeout":
            raise httpx.ReadTimeout("timeout")
        return httpx.Response(
            {"redirect": 302, "error": 503}.get(case, 200),
            headers={"content-type": "text/html"},
            text="<html>Radio</html>",
        )

    monkeypatch.setattr("services.receiver.app.resolve", lookup)
    monkeypatch.setattr(
        httpx.AsyncHTTPTransport,
        "handle_async_request",
        respond,
    )
    result = await check(
        Checks(ids=["one"], stop_after_four=True),
        [station(network="WebSDR", baseUrl="http://radio.example:8902/index1a.html")],
    )
    assert result[0].availability == ("unknown" if case == "html" else "offline")


async def test_website_report_only_lists_passing_receivers(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from scripts import websites

    async def respond(s: Station, timeout: float) -> bool:
        return s.id == "ok"

    monkeypatch.setattr(websites, "reachable", respond)
    report = await websites.report("v1", [station(id="ok"), station(id="bad")])
    assert report["reachable"] == ["ok"]
    assert report["directory"] == "v1"
    assert report["checkedAt"]
