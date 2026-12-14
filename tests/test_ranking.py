import pytest
from hypothesis import given
from hypothesis import strategies as st

from services.location.app import Position
from services.ranking.app import Rank, miles, rank
from services.receiver.app import Tuning, compatible
from tests.test_receiver import station


@given(st.floats(-90, 90), st.floats(-180, 180))
def test_distance(lat: float, lon: float) -> None:
    a, b = Position(lat=lat, lon=lon), Position(lat=-lat, lon=-lon)
    assert 0 <= miles(a, b) <= 12438
    assert miles(a, b) == miles(b, a)
    assert miles(a, a) == 0


async def test_shortlist_global_fallback_and_ties() -> None:
    query = Tuning(hz=7100000, mode="USB", favorites=["second"])
    target = Position(lat=41, lon=-87)
    options = compatible(
        [station(), station(id="second"), station(id="far", lat=-50)], query
    )
    result = await rank(Rank(query=query, target=target, options=options))
    assert result.fallback
    assert [s.id for s in result.options] == ["second", "one", "far"]
    assert result.options[2].miles == pytest.approx(6288, abs=5)


async def test_ground_wave_prediction_for_local_paths() -> None:
    query = Tuning(hz=7100000, mode="USB")
    options = compatible([station(), station(id="ten", lat=41.1)], query)
    result = await rank(
        Rank(query=query, target=Position(lat=41.01, lon=-87), options=options)
    )
    assert not result.fallback
    assert result.options[0].score > result.options[1].score


async def test_ionosphere_included_for_distant_paths() -> None:
    query = Tuning(hz=14250000, mode="USB")
    options = compatible([station(), station(id="overseas", lat=35, lon=10)], query)
    result = await rank(
        Rank(query=query, target=Position(lat=40, lon=-87), options=options)
    )
    assert not result.fallback
    assert all(0 <= o.score <= 1 for o in result.options)


async def test_unknown_does_not_beat_confirmed_low_capacity_on_same_path() -> None:
    query = Tuning(hz=7100000, mode="USB", favorites=["one"])
    options = compatible(
        [station(), station(id="confirmed"), station(id="busy")], query
    )
    options[1].availability = "available"
    options[1].capacity = 0.125
    options[2].availability = "full"
    result = await rank(
        Rank(query=query, target=Position(lat=41, lon=-87), options=options)
    )
    assert [s.id for s in result.options] == ["confirmed", "one"]
    assert result.options[0].score == pytest.approx(0.69375)


async def test_antipodes_have_no_unique_path_and_disable_predictions() -> None:
    query = Tuning(hz=1800000, mode="USB")
    target = Position(lat=0, lon=0)
    options = compatible([station(lat=0, lon=180), station(id="normal")], query)
    result = await rank(Rank(query=query, target=target, options=options))
    assert result.fallback


async def test_manual_receiver_is_a_fallback_when_automatic_tuning_available() -> None:
    query = Tuning(hz=7100000, mode="USB")
    options = compatible(
        [station(id="manual", automatic=False), station(id="automatic", lat=40)], query
    )
    result = await rank(
        Rank(query=query, target=Position(lat=41, lon=-87), options=options)
    )
    assert [s.id for s in result.options] == ["automatic", "manual"]
    assert "manual" in result.options[1].reason.lower()
    assert result.options[1].url == "https://radio.example/"
