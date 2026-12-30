# BCycle predictor: Sharvin's guide (API and deployment)

December 27, 2026 · Sharvin

## What you own

You own the code that runs the app: the repo, the API, the code behind the main page, security, deployment and releases. You also own "Return a bike" from start to finish, including training its model. You meet with Leonard once a week and review everyone's pull requests.

You are done when all of these are true:

- [ ] A public link works on a phone
- [ ] Riders can check for a bike, or for an empty dock to return one
- [ ] Closed or out-of-date stations never get a percentage
- [ ] Tests run on every pull request
- [ ] The API gives a clear error when BCycle's feed is down
- [ ] The security check in week 8 is done
- [ ] You have practiced rolling back once

**What you need:** Git, Node.js 22 or newer, [uv](https://docs.astral.sh/uv/getting-started/installation/), and free accounts on GitHub and [Vercel](https://vercel.com/signup). Sign in to Vercel with GitHub.

The schedule assumes about 8 hours a week. The other guides are [Akshaj's](akshaj-data-science.md), [Alina's](alina-collector-and-accuracy.md) and [Leonard's](leonard-web-page-and-testing.md).

The code here was tested on a Mac on December 27, 2026, including Vercel's local mode and a local Postgres. It has not been deployed to Vercel or Neon yet, so week 1 includes a real deployment.

## Your tasks

| When | What you do | Who needs it |
|---|---|---|
| **Week 1**, Jan 11 | Create the public repo with GitHub's security features on, and put a first version online | Everyone |
| **Weeks 2-3**, Jan 18 | Build the stations and prediction API, turn on automatic tests and weekly package updates | Alina tests it. Akshaj adds the model to it |
| **Week 4**, Feb 1 | Merge Akshaj's model, build the main page, hold demo day | Leonard designs the page |
| **Weeks 5-6**, Feb 8 | Train the dock model | Akshaj reviews it |
| **Weeks 5-6** | Build "Return a bike": the API and the buttons | Alina tests the API. Leonard designs the buttons |
| **Weeks 5-6** | Cache answers, limit how often one visitor can call the API, add the database password to Vercel, launch the collector | Alina needs the password in place before the launch |
| **Week 7**, Feb 22 | Write up the dock model, practice a rollback, review the accuracy page and the alert | Leonard and Alina |
| **Week 8**, Mar 1 | Make the final dock model, do the security check, release the app | Everyone |
| **After reopening** | Watch for errors, merge package updates | Everyone |
| **Every week** | Meet with Leonard, review everyone's pull requests | Everyone |

## Week 1 (from Jan 11): repo and first deployment

Do steps 1 to 3 first, because the other three need the repo to start.

### Step 1: set up the folders

Start from the existing Bcycle folder, which already has `PLAN.md`, `scripts/` and `data/`. Delete the old `pyproject.toml`, `uv.lock` and `.venv` from the main folder. Each part gets its own setup instead:

| Folder | Contents | Owner |
|---|---|---|
| `ml/` | Data and training scripts | Akshaj. You train the dock model there |
| `backend/` | API, models, collector and accuracy scores | You. Akshaj owns `predict.py` and `accuracy.py`. Alina owns `collector.py`, `schema.sql` and most of `tests/` |
| `frontend/` | Web page | Leonard owns the design. You own the code, except Leonard's accuracy page |
| `insights/`, `docs/` | Station report and notes | Alina |
| `data/` | Downloaded history, never committed | Everyone |

Replace `.gitignore` with:

```text
.venv/
__pycache__/
.pytest_cache/
node_modules/
.next/
.vercel/
.env*
data/
```

### Step 2: create a small API and the web page

Save this as `backend/pyproject.toml`:

```toml
[project]
name = "bcycle-api"
version = "0.1.0"
requires-python = ">=3.12,<3.13"
dependencies = ["fastapi", "httpx", "numpy", "scikit-learn==1.10.0", "psycopg[binary]", "vercel-schedules", "tzdata"]

[dependency-groups]
dev = ["pytest", "uvicorn"]

[tool.pytest.ini_options]
pythonpath = ["."]
```

Save this as `backend/main.py`. It proves that scikit-learn loads on Vercel:

```python
import sklearn
from fastapi import FastAPI

app = FastAPI()


@app.get("/api/health")
def health():
    return {"ok": True, "sklearn": sklearn.__version__}
```

Then, from the main folder:

```bash
uv sync --project backend
npx create-next-app@16.5.3 frontend --ts --app --no-tailwind --no-eslint --no-src-dir --use-npm --yes --disable-git
```

Replace `frontend/next.config.ts` with this. It uses port 8010 because other programs often take port 8000.

```ts
import type { NextConfig } from "next";

const nextConfig: NextConfig = {
  poweredByHeader: false,
  // Basic protection for every page: no guessing file types, no hiding our page inside another site.
  async headers() {
    return [
      {
        source: "/(.*)",
        headers: [
          { key: "X-Content-Type-Options", value: "nosniff" },
          { key: "X-Frame-Options", value: "DENY" },
          { key: "Referrer-Policy", value: "strict-origin-when-cross-origin" },
        ],
      },
    ];
  },
  // On your laptop, send /api calls to the Python API. On Vercel, vercel.json does this instead.
  async rewrites() {
    if (process.env.NODE_ENV !== "development") return [];
    return [{ source: "/api/:path*", destination: "http://127.0.0.1:8010/api/:path*" }];
  },
};

export default nextConfig;
```

Save this as `vercel.json` in the main folder. It uses [Vercel Services](https://vercel.com/docs/services), a beta feature that deploys both parts together:

```json
{
  "$schema": "https://openapi.vercel.sh/vercel.json",
  "services": {
    "frontend": { "root": "frontend" },
    "backend": { "root": "backend", "entrypoint": "main:app" }
  },
  "rewrites": [
    { "source": "/api/(.*)", "destination": { "service": "backend" } },
    { "source": "/(.*)", "destination": { "service": "frontend" } }
  ]
}
```

Check both parts together with `npx vercel dev --local`, then open the address it prints and add `/api/health`.

### Step 3: create the GitHub repo

**Make it public.** On Vercel's free plan, a private repo only deploys commits from the account owner, so your teammates' work would be blocked. [Vercel's rule](https://vercel.com/docs/deployments/troubleshoot-project-collaboration)

```bash
git init -b main
git add .
git status
git commit -m "Set up project"
gh repo create bcycle --public --source . --push
```

Before you commit, check that `git status` does not list `data/` or any `.env` file. Then, on GitHub:

- [ ] Settings, Collaborators: add Akshaj, Alina and Leonard. Ask everyone to turn on two-factor sign-in for GitHub
- [ ] Settings, Rules, Rulesets: on `main`, require a pull request with 1 approval
- [ ] Settings, Advanced Security: turn on Secret Protection with push protection, so GitHub can stop many leaked passwords before they are public
- [ ] On the same page, turn on Dependabot alerts, which warn you about unsafe packages

### Step 4: deploy

1. In Vercel, choose Add New, Project, and import the repo. Keep the Root Directory as the main folder.
2. Deploy. The first deployment goes straight to production.
3. Open `/api/health` on the new address. It should show scikit-learn 1.10.0.
4. In the project's Settings, Deployment Protection, turn off Vercel Authentication. It is on by default, and your teammates can't open preview links while it is on.
5. In Settings, Environment Variables, add `FEED_MODE` with the value `demo` for **Preview only**. Never add it to Production, or the public app would show old data as if it were live.

### Step 5: prove teammates can deploy

When Leonard opens a first pull request, check that Vercel builds a preview for it. Vercel's docs are not fully consistent about collaborators on the free plan, so test this now. If it is blocked, deploy from your own laptop with `npx vercel`, or move to Pro, which costs $20 per developer a month.

### Step 6: agree on the API response

All four of you approve this in week 1. Changing it later needs everyone's agreement.

```json
{
  "station_id": "bcycle_madison_1874",
  "name": "Wisconsin & E. Mifflin",
  "status": "open",
  "bikes_now": 1,
  "minutes": 30,
  "chance_of_bike": 0.84,
  "feed_time": "2026-09-15T22:00:00Z",
  "model_version": "2027-02-a"
}
```

`status` is `open`, `closed` or `stale`. `chance_of_bike` is `null` unless the status is `open`.

`/api/return` answers "can I return a bike here?" from weeks 5-6. It is the same, except that `docks_now` and `chance_of_dock` replace `bikes_now` and `chance_of_bike`.

## Weeks 2-3 (from Jan 18): the real API

You need `backend/demo.json` from Akshaj's week 1 pull request.

### Step 1: read the stations

Save this as `backend/feed.py`. It reads the live feed, or the demo file when `FEED_MODE` is `demo`. A feed older than 10 minutes counts as stale.

```python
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
```

### Step 2: add a stand-in for the model

Save this as `backend/predict.py`. The numbers come from the real history, so the app is useful before the model arrives.

```python
"""Stand-in until Akshaj's model arrives: chance based only on the bike count."""
VERSION = "lookup"
TABLE = {30: [0.17, 0.92, 0.98, 0.99], 60: [0.26, 0.90, 0.97, 0.99]}


def chance(station_id, bikes, docks, when, minutes):
    return TABLE[minutes][min(bikes, 3)]
```

### Step 3: replace `backend/main.py`

```python
from datetime import datetime, timezone
from typing import Annotated
import httpx
from fastapi import FastAPI, HTTPException, Query
from feed import read_feed, status_of
from predict import VERSION, chance

app = FastAPI(docs_url="/api/docs", openapi_url="/api/openapi.json")


def load():
    try:
        return read_feed()
    except (httpx.HTTPError, KeyError, ValueError):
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


@app.get("/api/predict")
def predict(station_id: StationId, minutes: int = 30):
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
        p = round(chance(station_id, s["bikes_now"], s["docks_now"], when, minutes), 2)
    return {"station_id": station_id, "name": s["name"], "status": status, "bikes_now": s["bikes_now"],
            "minutes": minutes, "chance_of_bike": p, "feed_time": iso(feed_time), "model_version": VERSION}
```

`StationId` is a security check. Anything that doesn't look like a station ID gets an error 422 before it reaches the rest of the code.

### Step 4: run it

```bash
cd backend
FEED_MODE=demo uv run uvicorn main:app --port 8010
```

Open these in a browser:

| Address | Expected |
|---|---|
| `http://127.0.0.1:8010/api/docs` | A page listing the endpoints |
| `/api/predict?station_id=bcycle_madison_1874` | `open`, 1 bike, chance 0.92 from the stand-in |
| `/api/predict?station_id=bcycle_madison_7801` | `closed`, chance `null` |
| `/api/predict?station_id=nope` | Error 404 |

Without `FEED_MODE=demo`, every station shows `closed` until spring. That is correct.

### Step 5: run tests on every pull request

Save this as `backend/tests/conftest.py`, so tests always use the demo data:

```python
import os
os.environ["FEED_MODE"] = "demo"
```

Save this as `.github/workflows/test.yml`:

```yaml
name: test
on: [push, pull_request]
permissions:
  contents: read
jobs:
  backend:
    runs-on: ubuntu-latest
    defaults:
      run:
        working-directory: backend
    steps:
      - uses: actions/checkout@v7
      - uses: astral-sh/setup-uv@v10.4.2
      - run: uv sync --frozen
      - run: uv run pytest -q
```

Commit `backend/uv.lock`, or `uv sync --frozen` will fail. The job also fails while there are no tests, so add it together with Alina's `test_api.py`. Alina writes that as soon as your API is merged. Once the job passes, make `backend` a required check in the GitHub ruleset.

### Step 6: keep packages up to date

Save this as `.github/dependabot.yml`. Each week, GitHub opens pull requests for newer packages:

```yaml
version: 2
updates:
  - package-ecosystem: uv
    directory: /backend
    schedule:
      interval: weekly
    ignore:
      - dependency-name: scikit-learn
  - package-ecosystem: npm
    directory: /frontend
    schedule:
      interval: weekly
  - package-ecosystem: github-actions
    directory: /
    schedule:
      interval: weekly
```

Merge an update only when the tests pass and the preview still works. scikit-learn is left out because its version must match the one that made Akshaj's model.

## Week 4 (from Feb 1): the main page and demo day

### Step 1: merge Akshaj's model

Akshaj replaces your stand-in `backend/predict.py` with the real model and adds 40 checks. With Alina's four tests, 44 should pass. Don't merge if any of them fails.

Look closely at who changed any `.joblib` file, because a file like that can run code when it is opened. Only merge ones that you or Akshaj made.

### Step 2: connect the page to the API

Save this as `frontend/lib/api.ts`:

```ts
export type Status = "open" | "closed" | "stale";
export type Station = { station_id: string; name: string; bikes_now: number; status: Status };
export type Prediction = Station & { minutes: number; chance_of_bike: number | null };

async function get<T>(url: string): Promise<T> {
  const response = await fetch(url);
  if (!response.ok) throw new Error(`Request failed: ${response.status}`);
  return response.json();
}

export async function getStations(): Promise<Station[]> {
  return (await get<{ stations: Station[] }>("/api/stations")).stations;
}

export function getPrediction(id: string, minutes: number): Promise<Prediction> {
  return get(`/api/predict?station_id=${id}&minutes=${minutes}`);
}
```

### Step 3: build the main page

Replace `frontend/app/page.tsx` with this, and delete `frontend/app/page.module.css`. Leonard's design file, `globals.css`, gives it its look.

```tsx
"use client";

import { useEffect, useState } from "react";
import { getPrediction, getStations, type Prediction, type Station } from "../lib/api";

export default function Home() {
  const [stations, setStations] = useState<Station[]>([]);
  const [search, setSearch] = useState("");
  const [picked, setPicked] = useState<Station | null>(null);
  const [minutes, setMinutes] = useState(30);
  const [result, setResult] = useState<Prediction | null>(null);
  const [error, setError] = useState(false);

  useEffect(() => {
    getStations().then(setStations).catch(() => setError(true));
  }, []);

  useEffect(() => {
    if (!picked) return;
    let current = true; // ignore a slow answer for a station you already left
    setResult(null);
    setError(false);
    getPrediction(picked.station_id, minutes)
      .then((r) => current && setResult(r))
      .catch(() => current && setError(true));
    return () => {
      current = false;
    };
  }, [picked, minutes]);

  const matches = stations.filter((s) => s.name.toLowerCase().includes(search.toLowerCase()));

  return (
    <main>
      <h1>Will there be a BCycle?</h1>

      <label htmlFor="search">Find a station</label>
      <input id="search" value={search} onChange={(e) => setSearch(e.target.value)} placeholder="Try Mifflin" />
      <ul>
        {matches.slice(0, 6).map((s) => (
          <li key={s.station_id}>
            <button onClick={() => setPicked(s)} aria-pressed={picked?.station_id === s.station_id}>
              {s.name}
            </button>
          </li>
        ))}
      </ul>

      <div role="group" aria-label="How soon">
        {[30, 60].map((m) => (
          <button key={m} onClick={() => setMinutes(m)} aria-pressed={minutes === m}>
            In {m} min
          </button>
        ))}
      </div>

      <section aria-live="polite">
        {error && <p>Something went wrong. Please try again in a minute.</p>}
        {!error && picked && !result && <p>Checking...</p>}
        {!error && result && <Result r={result} />}
      </section>

      <footer>
        Unofficial. A bike shown here may still be unusable. Bike-share data by CityBikes contributors and
        available from <a href="https://data.citybik.es">https://data.citybik.es</a>.
      </footer>
    </main>
  );
}

function Result({ r }: { r: Prediction }) {
  if (r.status === "closed") return <p>{r.name} is closed right now.</p>;
  if (r.status === "stale" || r.chance_of_bike === null)
    return <p>BCycle&apos;s data is out of date, so we can&apos;t predict right now.</p>;
  return (
    <>
      <p className="chance">{Math.min(99, Math.max(1, Math.round(r.chance_of_bike * 100)))}%</p>
      <p>
        chance of a bike at {r.name} in {r.minutes} minutes. Bikes there now: {r.bikes_now}.
      </p>
    </>
  );
}
```

The page never shows 0% or 100%, because no prediction is certain.

### Step 4: check it, then hold demo day

Run the API in one terminal and `npm run dev` in `frontend` in another, then open `http://localhost:3000`:

- [ ] Search for `wisconsin & e`, pick the station and see a percentage
- [ ] Click In 60 min, and the answer changes to 60 minutes
- [ ] Pick Broadway Lofts, which should say it is closed and show no percentage
- [ ] Stop the API and reload, which should show "Something went wrong"
- [ ] `npm run build` finishes without errors

Then open the preview link on a phone with the whole team. This is the version to show if time runs short.

## Weeks 5-6 (from Feb 8): the dock model, returns and security

This is your busiest stretch. Do the steps in order, because Alina and Leonard are waiting for steps 3 and 4. Alina writes the tests for steps 1 and 3.

### Step 1: cache good answers for 30 seconds

With this, many visitors at once cause only a few calls to BCycle's feed. Errors are never cached. In `backend/main.py`, add this right after `app = FastAPI(...)`:

```python
@app.middleware("http")
async def cache_for_30_seconds(request, call_next):
    response = await call_next(request)
    if request.url.path in ("/api/stations", "/api/predict", "/api/return") and response.status_code == 200:
        response.headers["Cache-Control"] = "public, max-age=0, s-maxage=30"
    return response
```

### Step 2: train the dock model

This model gives the chance of an empty dock, for people returning a bike. It uses Akshaj's clean table and training script, with empty docks in place of bikes.

**Get set up.** From the main folder, build the table. `data/raw` should already hold 25 files:

```bash
ls data/raw | wc -l
cd ml
uv run python build_table.py
```

It should print 5,936,924 rows and 113 stations. In that table, `docks` is the number of empty docks now. `d30` and `d60` are 1 if there was at least one empty dock 30 or 60 minutes later.

**Train and score it.** The word `docks` at the end switches the script to your model:

```bash
uv run python train.py validate docks
```

The script learns from the months before June 2026 and is tested on June to August. You should get these Brier scores at stations with 0 to 2 empty docks. Brier is the average squared gap between the chance given and what happened, so lower is better.

| Method | 30 min | 60 min |
|---|---|---|
| Same as now | 0.0508 | 0.0742 |
| Lookup table | 0.0450 | 0.0614 |
| Model | 0.0397 | 0.0511 |

**Check that the percentages are honest.** The script also prints a table of bands. `said` is the average chance given, and `happened` is how often a dock was really free. They should be close.

- [ ] Find the weakest band, 60% to 70%. It said 66% on average, but a dock was free only 50% of the time, in 484 rows
- [ ] Akshaj adds a weak-spot check to `train.py` this week. Once it is merged, run the command again. No station with at least 500 rows had a gap over 0.05
- [ ] Look at the stations that fill up most: `bcycle_madison_7820`, `bcycle_madison_7776` and `bcycle_madison_9035`, each full 17% to 18% of the time from April to November 2026
- [ ] Try one change to fix the weak band, such as training on the most recent 12 months. Keep it only if the scores at 0 to 2 docks don't get worse
- [ ] Write what you tried in `ml/experiments.md`

If a change to `train.py` would affect Akshaj's bike model too, agree on it with Akshaj first.

**Export it and test it.** Use the same version name as the bike model:

```bash
uv run python train.py export 2027-02-a docks
cd ../backend
uv run pytest -q tests/test_model.py
```

Now 80 checks should pass, 40 for each model. Akshaj's `predict.py` finds your model by itself.

Open a pull request with `backend/model/model-docks.joblib`, `backend/tests/model_cases-docks.json` and `backend/past_scores-docks.json`, and ask Akshaj to review it.

### Step 3: add the "return a bike" endpoint

In `backend/main.py`, change the line that imports from `predict` to:

```python
from predict import VERSION, bundles, chance
```

Then replace everything from `@app.get("/api/predict")` to the end of the file with:

```python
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
```

With the demo data, `/api/return?station_id=bcycle_madison_1874` should show 8 empty docks. Tell Alina when this is merged, because Alina tests it.

### Step 4: add "Return a bike" to the page

Replace `frontend/lib/api.ts` with:

```ts
export type Status = "open" | "closed" | "stale";
export type Want = "bike" | "dock";
export type Station = { station_id: string; name: string; bikes_now: number; status: Status };
export type Prediction = { name: string; status: Status; minutes: number; want: Want; now: number; chance: number | null };

type Reply = {
  name: string;
  status: Status;
  minutes: number;
  bikes_now?: number;
  docks_now?: number;
  chance_of_bike?: number | null;
  chance_of_dock?: number | null;
};

async function get<T>(url: string): Promise<T> {
  const response = await fetch(url);
  if (!response.ok) throw new Error(`Request failed: ${response.status}`);
  return response.json();
}

export async function getStations(): Promise<Station[]> {
  return (await get<{ stations: Station[] }>("/api/stations")).stations;
}

export async function getPrediction(id: string, minutes: number, want: Want): Promise<Prediction> {
  const path = want === "bike" ? "predict" : "return";
  const r = await get<Reply>(`/api/${path}?station_id=${id}&minutes=${minutes}`);
  const now = (want === "bike" ? r.bikes_now : r.docks_now) ?? 0;
  const chance = (want === "bike" ? r.chance_of_bike : r.chance_of_dock) ?? null;
  return { name: r.name, status: r.status, minutes: r.minutes, want, now, chance };
}
```

Then make five changes in `frontend/app/page.tsx`. First, change the line that imports from `../lib/api`:

```tsx
import { getPrediction, getStations, type Prediction, type Station, type Want } from "../lib/api";
```

Second, add this below the `minutes` line:

```tsx
  const [want, setWant] = useState<Want>("bike");
```

Third, change `getPrediction(picked.station_id, minutes)` to `getPrediction(picked.station_id, minutes, want)`, and `[picked, minutes]` to `[picked, minutes, want]`.

Fourth, add this above the "How soon" buttons:

```tsx
      <div role="group" aria-label="What do you need">
        <button onClick={() => setWant("bike")} aria-pressed={want === "bike"}>
          Get a bike
        </button>
        <button onClick={() => setWant("dock")} aria-pressed={want === "dock"}>
          Return a bike
        </button>
      </div>

```

Fifth, replace the whole `Result` function at the bottom:

```tsx
function Result({ r }: { r: Prediction }) {
  if (r.status === "closed") return <p>{r.name} is closed right now.</p>;
  if (r.status === "stale" || r.chance === null)
    return <p>BCycle&apos;s data is out of date, so we can&apos;t predict right now.</p>;
  const thing = r.want === "bike" ? "a bike" : "an empty dock";
  return (
    <>
      <p className="chance">{Math.min(99, Math.max(1, Math.round(r.chance * 100)))}%</p>
      <p>
        chance of {thing} at {r.name} in {r.minutes} minutes. {r.want === "bike" ? "Bikes" : "Empty docks"} there now:{" "}
        {r.now}.
      </p>
    </>
  );
}
```

Tell Leonard when this is merged, because Leonard redesigns the page next.

### Step 5: limit how often one visitor can call the API

Vercel blocks large attacks by itself. This rule stops one visitor from using up your free plan. The free plan allows one rule like this. Start by only logging, from the main folder:

```bash
npx vercel link
npx vercel firewall rules add "Limit API" --condition '{"type":"path","op":"pre","value":"/api"}' --action rate_limit --rate-limit-window 60 --rate-limit-requests 300 --rate-limit-keys ip --rate-limit-action log --yes
npx vercel firewall diff
npx vercel firewall publish
```

After a week, look at the Firewall page in Vercel. If no real visitors reached the limit, edit the rule there so that it answers "429, too many requests" instead of logging, then publish it again.

Don't set the limit much lower than 300 a minute. Everyone on campus wifi can look like a single visitor.

### Step 6: add the database password to Vercel

In week 4, Alina creates the database and a limited login for the app. Alina gives you that connection string through a password manager or on their screen. It starts with `postgresql://bcycle_app:`, and its address contains `-pooler`.

In Vercel, add it as `DATABASE_URL` for **Production only**, and mark it as secret if Vercel offers that. Never paste it into code, chat, an AI assistant or a pull request.

### Step 7: launch the collector with Alina

Review Alina's pull request, and ask to see the practice run on the `dev` database. Check that `DATABASE_URL` is set in Vercel before you merge.

The collector has no public address, so only Vercel's scheduler or the project's owner can start it. `vercel dev` skips this kind of schedule, so the first real run is in production. After the merge is live, run:

```bash
npx vercel schedules list
npx vercel schedules invoke jobs.collect
```

Alina then checks the result in Neon. The app works without the collector, so a problem here never takes the app down.

If Alina reports a gap, open Vercel's logs soon, because the free plan keeps them for only 1 hour.

## Weeks 7-8 (from Feb 22): rollback and release

### Week 7: write up the dock model

Akshaj starts `ml/MODEL.md` this week. Add a section on the dock model:

- [ ] What it predicts, and from which inputs
- [ ] How it compares with "same as now" and the lookup table
- [ ] Where it is weak, including the 60% to 70% band
- [ ] Stations are full only 2.3% of the time, so there are few hard cases to learn from
- [ ] The collector doesn't check dock predictions, so its scores come from past data only

### Week 7: review the accuracy page and the alert

Akshaj adds `/api/accuracy`. Leonard adds a page that uses it, and Alina adds an hourly check that sends an email when the app or the collector stops. Review these pull requests, and merge the API part before the page and the alert.

### Week 7: practice a rollback

1. Merge a small, harmless text change and wait for it to go live.
2. Run `npx vercel rollback` and check that the old text is back. The free plan can only go back one version.
3. **Undo it:** in Vercel's Deployments list, promote the newest deployment. Until you do, new merges will not go live.

A rollback does not change the database or environment variables. [Vercel's rollback guide](https://vercel.com/docs/instant-rollback)

### Week 8 (from Mar 1): final dock model

Do this once, after you and Akshaj have stopped changing `train.py`. In the `ml` folder:

```bash
uv run python train.py final docks
uv run python train.py export 2027-03-a docks
```

Copy the `final` scores into `ml/MODEL.md`, and don't run `validate docks` afterwards, because it would overwrite them. Use the same version name as Akshaj. Then run the backend tests and open a pull request with the three dock files from weeks 5-6.

### Week 8 (from Mar 1): security check

- [ ] Ask an AI assistant to review the whole repo for security problems, then check each finding yourself
- [ ] In `frontend`, `npm audit --omit=dev` shows no serious problems
- [ ] GitHub's Security tab has no open secret or Dependabot alerts
- [ ] `git log --all --oneline -- '*.env*'` prints nothing, so no `.env` file was ever committed
- [ ] `DATABASE_URL` uses the limited `bcycle_app` login, not the owner's
- [ ] The rate limit is on, and no longer only logging
- [ ] Everyone with access to GitHub, Vercel or Neon still needs it and uses two-factor sign-in

If a password ever reaches GitHub, change it in Neon first, then update Vercel and redeploy. Deleting the commit is not enough, because someone may already have copied it.

### Week 8 (from Mar 1): release checklist

- [ ] Akshaj's final bike model and your final dock model are merged, and all 105 tests pass
- [ ] The security check above is done
- [ ] `FEED_MODE` is not set in Production
- [ ] `DATABASE_URL` is only in Vercel's settings
- [ ] The live app shows stations as closed, with no percentages, until BCycle reopens
- [ ] The page credits CityBikes and says it is unofficial
- [ ] BCycle's answer about using the live feed is in `docs/bcycle-terms.md`
- [ ] Alina's health check has passed for 3 days in a row

## After reopening

Stations usually reopen around mid-March, but no 2027 date is confirmed. On the first open day, check a few stations against BCycle's own app. After that, watch for errors in Vercel's logs and merge Dependabot's updates. Alina runs the weekly scores and sends them to Akshaj.

## Working with Leonard

Leonard decides how every page looks and reads. You decide how the code works.

- Meet for an hour every week, with Leonard typing.
- Review pull requests within a day. Say what is good, then the one or two things that must change.
- Keep tasks small enough to finish in one or two sittings.

## Common problems

| Problem | Fix |
|---|---|
| Page says "Something went wrong" on your laptop | Start the API on port 8010 first |
| "Another next dev server is already running" | Stop `npm run dev` before `npx vercel dev --local`. Only one can run at a time |
| A teammate's preview is blocked | Check that the repo is public, then see week 1, step 5 |
| A teammate sees a Vercel login page | Turn off Vercel Authentication, week 1, step 4 |
| Every station says closed | Correct in winter. Previews need `FEED_MODE=demo` |
| New merges do not go live | You rolled back. Promote the newest deployment |
