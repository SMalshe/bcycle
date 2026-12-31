"""Read station data, from the live feed or from the recorded demo."""
import json
import os
import time
from pathlib import Path
import httpx

BASE = "https://gbfs.bcycle.com/1/bcycle_madison"
_cache = {"until": 0.0, "data": None}


def read_feed():
    """Return (feed_time, stations). feed_time is in Unix seconds."""
    if os.environ.get("FEED_MODE") == "demo":
        demo = json.loads((Path(__file__).parent / "demo.json").read_text())
        return demo["time"], _join(demo["stations"], demo["status"])
    if time.time() < _cache["until"]:
        return _cache["data"]
    with httpx.Client(timeout=8) as client:
        info = client.get(f"{BASE}/station_information.json").raise_for_status().json()
        status = client.get(f"{BASE}/station_status.json").raise_for_status().json()
    data = status["last_updated"], _join(info["data"]["stations"], status["data"]["stations"])
    _cache.update(until=time.time() + 30, data=data)
    return data


def _join(info, status):
    by_id = {s["station_id"]: s for s in status}
    out = {}
    for s in info:
        now = by_id.get(s["station_id"])
        if now:
            out[s["station_id"]] = {
                "station_id": s["station_id"], "name": s["name"].strip(), "lat": s["lat"], "lon": s["lon"],
                "bikes_now": now["num_bikes_available"], "docks_now": now["num_docks_available"],
                "open": now["is_installed"] == 1 and now["is_renting"] == 1}
    return out


def status_of(station, feed_time):
    if os.environ.get("FEED_MODE") != "demo" and time.time() - feed_time > 600:
        return "stale"
    return "open" if station["open"] else "closed"
