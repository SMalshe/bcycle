"""The feed reader, on made-up data, so these run without demo.json or the internet."""
import time
import httpx
import pytest
import feed

INFO = {"data": {"stations": [{"station_id": "a", "name": " A ", "lat": 1, "lon": 2},
                              {"station_id": "b", "name": "B", "lat": 1, "lon": 2},
                              {"station_id": "no_status", "name": "C", "lat": 1, "lon": 2}]}}


def status(renting_b):
    row = {"num_bikes_available": 3, "num_docks_available": 5, "is_installed": 1}
    return {"last_updated": int(time.time()), "data": {"stations": [
        {"station_id": "a", "is_renting": 1, **row}, {"station_id": "b", "is_renting": renting_b, **row}]}}


@pytest.fixture
def live(monkeypatch):
    """Point feed.py at a fake BCycle. live["code"] sets its answer, live["calls"] counts requests."""
    state = {"code": 200, "calls": 0}

    def answer(request):
        state["calls"] += 1
        return httpx.Response(state["code"], json=INFO if "information" in request.url.path else status(0))

    real = httpx.Client
    monkeypatch.delenv("FEED_MODE")
    monkeypatch.setattr(feed, "_cache", {"until": 0.0, "data": None})
    monkeypatch.setattr(feed.httpx, "Client", lambda **kw: real(transport=httpx.MockTransport(answer), **kw))
    return state


def test_joins_the_two_feeds(live):
    _, stations = feed.read_feed()
    assert set(stations) == {"a", "b"}
    assert stations["a"]["name"] == "A"
    assert (stations["a"]["bikes_now"], stations["a"]["docks_now"]) == (3, 5)
    assert stations["a"]["open"] and not stations["b"]["open"]


def test_second_read_comes_from_the_cache(live):
    assert feed.read_feed() == feed.read_feed()
    assert live["calls"] == 2    # one for each of BCycle's two files


def test_errors_are_raised_and_not_cached(live):
    live["code"] = 500
    with pytest.raises(httpx.HTTPError):
        feed.read_feed()
    live["code"] = 200
    assert feed.read_feed()[1]


def test_status(live):
    now = time.time()
    assert feed.status_of({"open": True}, now) == "open"
    assert feed.status_of({"open": False}, now) == "closed"
    assert feed.status_of({"open": True}, now - 700) == "stale"
