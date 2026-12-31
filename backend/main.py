from datetime import datetime, timezone
from typing import Annotated
import httpx
from fastapi import FastAPI, HTTPException, Query
from feed import read_feed, status_of
from predict import VERSION, bundles, chance

app = FastAPI(docs_url="/api/docs", openapi_url="/api/openapi.json")


@app.middleware("http")
async def cache_for_30_seconds(request, call_next):
    response = await call_next(request)
    if request.url.path in ("/api/stations", "/api/predict", "/api/return") and response.status_code == 200:
        response.headers["Cache-Control"] = "public, max-age=0, s-maxage=30"
    return response


def load():
    try:
        return read_feed()
    except (httpx.HTTPError, KeyError, TypeError, ValueError):    # down, or an answer we cannot read
        raise HTTPException(503, "BCycle's feed is not responding")


def iso(seconds):
    return datetime.fromtimestamp(seconds, timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


@app.get("/api/health")
def health():
    return {"ok": True, "model_version": VERSION}


@app.get("/api/stations")
def stations():
    feed_time, found = load()
    rows = [{"station_id": s["station_id"], "name": s["name"], "lat": s["lat"], "lon": s["lon"],
             "bikes_now": s["bikes_now"], "status": status_of(s, feed_time)} for s in found.values()]
    return {"feed_time": iso(feed_time), "stations": sorted(rows, key=lambda r: r["name"])}


StationId = Annotated[str, Query(max_length=40, pattern="^[A-Za-z0-9_]+$")]


def look_up(station_id, minutes, want):
    if minutes not in (30, 60):
        raise HTTPException(422, "minutes must be 30 or 60")
    feed_time, found = load()
    s = found.get(station_id)
    if s is None:
        raise HTTPException(404, "Unknown station")
    status = status_of(s, feed_time)
    p = None
    if status == "open":
        when = datetime.fromtimestamp(feed_time, timezone.utc)
        p = round(chance(station_id, s["bikes_now"], s["docks_now"], when, minutes, want), 2)
    return {"station_id": station_id, "name": s["name"], "status": status, f"{want}s_now": s[f"{want}s_now"],
            "minutes": minutes, f"chance_of_{want}": p, "feed_time": iso(feed_time),
            "model_version": bundles[want]["version"]}


@app.get("/api/predict")
def predict(station_id: StationId, minutes: int = 30):
    return look_up(station_id, minutes, "bike")


@app.get("/api/return")
def return_bike(station_id: StationId, minutes: int = 30):
    return look_up(station_id, minutes, "dock")
