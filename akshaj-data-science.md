# BCycle predictor: Akshaj's guide (data science)

December 27, 2026 · Sharvin

## What you own

You own the data and the bike model: the clean table, the training script, the scores, and the code that loads the models in the API. You also build the API behind the accuracy page. Your model gives the chance that at least one bike will be at a station in 30 or 60 minutes. Sharvin uses your table and script to train a second model, for empty docks.

You are done when all of these are true:

- [ ] The model beats the lookup table at stations with 0 to 2 bikes
- [ ] When it says 70%, a bike is there about 70% of the time
- [ ] The API gives the same answers as your 20 test cases
- [ ] The accuracy API works, even when the database is down
- [ ] The model notes say where the model is weak

**What you need:** a Mac, Windows or Linux laptop, Git, and [uv](https://docs.astral.sh/uv/getting-started/installation/). uv installs the right Python for you. On Windows, run the commands in Git Bash.

The schedule assumes about 7 hours a week. The other guides are [Sharvin's](sharvin-api-and-deployment.md), [Alina's](alina-collector-and-accuracy.md) and [Leonard's](leonard-web-page-and-testing.md).

## Your tasks

| When | What you do | Who needs it |
|---|---|---|
| **Week 1**, Jan 11 | Get the data, rerun the first experiment, learn the data rules | You |
| **Week 1** | Make the demo data | Sharvin, to build the API |
| **Weeks 2-3**, Jan 18 | Build the clean data table | Alina, for the empty-times report. Sharvin, for the dock model |
| **Weeks 2-3** | Write the training script, train and score the bike model, try improvements | Sharvin, who uses the same script |
| **Week 4**, Feb 1 | Export the bike model, load it in the API, add 40 checks | Sharvin and Alina |
| **Weeks 5-6**, Feb 8 | Check that the percentages are honest, look for weak spots such as station 6026 | Sharvin uses your weak-spot check |
| **Weeks 5-6** | Review Sharvin's dock model, look at the collector's data with Alina | Sharvin and Alina |
| **Week 7**, Feb 22 | Write the accuracy API first, then the model notes | Leonard, for the accuracy page. Alina, for the alert |
| **Week 8**, Mar 1 | Run the final test once, export the final bike model | Sharvin, for the release |
| **After reopening** | Compare predictions with what really happened | Everyone |

## Week 1 (from Jan 11): set up and learn the data

### Step 1: get the project and the data

Sharvin creates the repo first and sends you the address. Then run:

```bash
git clone https://github.com/OWNER/bcycle.git
cd bcycle
git switch -c ml-setup
sh scripts/download_data.sh
ls data/raw | wc -l
```

The last command should print 25. That is one file per month, November 2024 to November 2026, 14.5 MB in total. The `data` folder is never committed.

### Step 2: create your Python project

Save this as `ml/pyproject.toml`:

```toml
[project]
name = "bcycle-ml"
version = "0.1.0"
requires-python = ">=3.12,<3.13"
dependencies = ["pandas", "pyarrow", "numpy", "scikit-learn==1.10.0", "matplotlib", "httpx"]
```

```bash
uv sync --project ml
```

Keep Python 3.12 and scikit-learn 1.10.0 exactly the same as Sharvin's `backend/pyproject.toml`. A saved model is only safe to load with the scikit-learn version that made it.

### Step 3: rerun the first experiment

From the project's main folder:

```bash
uv run --project ml python scripts/feasibility.py
```

It took under a minute on a 10-core Mac. You should see about 0.071 for `GB no lags` and 0.084 for `count table` in the 30-minute, low-stock column. Lower is better.

### Step 4: learn these data rules

| What you see in the data | What to do |
|---|---|
| A row is saved only when something changes | Carry the last value forward |
| No row from any station for over an hour | Drop that time, because the archive may have been down |
| Times are in UTC | Convert to America/Chicago before using hour or weekday |
| `renting` is 0 in most of January and February | Drop those rows, because the system is closed |
| `nuid` in the archive | Same as `station_id` in the live feed |
| `free` in the archive | Empty docks, not free bikes |

On December 27, 2026, bike and dock counts from CityBikes and the live feed matched at all 111 stations.

### Step 5: make the demo data

Stations are closed until spring, so the others need a recorded busy moment. Save this as `ml/make_demo.py`:

```python
"""Rebuild one busy moment from the archive as a demo feed. Usage: python make_demo.py "2026-09-15 17:00" """
import json
import sys
import httpx
import pandas as pd

when = pd.Timestamp(sys.argv[1], tz="America/Chicago").tz_convert("UTC")
raw = pd.read_parquet(f"../data/raw/{when:%Y%m}-madison-stats.parquet")
raw = raw[raw["timestamp"] <= when.tz_localize(None)].sort_values("timestamp").drop_duplicates("nuid", keep="last")

url = "https://gbfs.bcycle.com/1/bcycle_madison/station_information.json"
info = httpx.get(url, timeout=20).raise_for_status().json()["data"]["stations"]
info = [{k: s[k] for k in ("station_id", "name", "lat", "lon")} for s in info]

known = {s["station_id"] for s in info}
status = [{"station_id": r.nuid, "num_bikes_available": int(r.bikes), "num_docks_available": int(r.free),
           "is_installed": 1, "is_renting": int('"renting":1' in r.extra)}
          for r in raw.itertuples() if r.nuid in known]
status[0]["is_renting"] = 0    # one closed station, so that screen can be tested
with open("../backend/demo.json", "w") as f:
    json.dump({"time": int(when.timestamp()), "stations": info, "status": status}, f, indent=1)
print(len(status), "stations,", sum(s["num_bikes_available"] == 0 for s in status), "empty, closed:", status[0]["station_id"])
```

```bash
mkdir -p backend/model backend/tests
cd ml
uv run python make_demo.py "2026-09-15 17:00"
```

It should print `111 stations, 12 empty, closed: bcycle_madison_7801`. The station count can change if BCycle adds or removes stations.

**Hand off:** open a pull request with `ml/` and `backend/demo.json`, and ask Sharvin to review it.

## Weeks 2-3 (from Jan 18): clean table and first model

### Step 1: build the table

This makes one row per station every 15 minutes, plus the answers. `y30` and `y60` are 1 if a bike was there later and 0 if not. `d30` and `d60` say the same about an empty dock, and Sharvin uses them in weeks 5-6. Save it as `ml/build_table.py`:

```python
"""Turn the raw change log into one row per station every 15 minutes."""
import glob
import numpy as np
import pandas as pd

files = sorted(glob.glob("../data/raw/*.parquet"))
cols = ["nuid", "bikes", "free", "extra", "timestamp"]
raw = pd.concat([pd.read_parquet(f, columns=cols) for f in files], ignore_index=True)
raw["renting"] = raw["extra"].str.contains('"renting":1')
raw = raw.sort_values(["nuid", "timestamp"]).drop_duplicates(["nuid", "timestamp"], keep="last")

grid = pd.date_range(raw["timestamp"].min().ceil("15min"), raw["timestamp"].max().floor("15min"), freq="15min")

# If no station anywhere changed in the last hour, we cannot tell "quiet" from "archive was down".
seen = np.sort(raw["timestamp"].unique())
last_seen = seen[np.searchsorted(seen, grid.values, side="right") - 1]
fresh = (grid.values - last_seen) < np.timedelta64(60, "m")

parts = []
for station, rows in raw.groupby("nuid"):
    t = rows.set_index("timestamp")[["bikes", "free", "renting"]].reindex(grid, method="ffill")
    usable = fresh & t["renting"].eq(True).to_numpy()
    for minutes, steps in ((30, 2), (60, 4)):
        later_ok = pd.Series(usable, index=grid).shift(-steps, fill_value=False)
        for answer, column in (("y", "bikes"), ("d", "free")):    # y = a bike later, d = an empty dock later
            later = t[column].shift(-steps)
            t[f"{answer}{minutes}"] = (later >= 1).astype("float32").where(later_ok)
    t["station_id"] = station
    parts.append(t[usable])

table = pd.concat(parts).rename_axis("time_utc").reset_index()
local = table["time_utc"].dt.tz_localize("UTC").dt.tz_convert("America/Chicago")
table["hour"] = local.dt.hour + local.dt.minute / 60
table["weekday"] = local.dt.day_of_week
table = table.rename(columns={"free": "docks"}).drop(columns="renting")
table["station_id"] = table["station_id"].astype("category")
table.to_parquet("../data/table.parquet", index=False)
print(f"{len(table):,} rows, {table.station_id.nunique()} stations, "
      f"{table.time_utc.min()} to {table.time_utc.max()}, empty {table.bikes.eq(0).mean():.1%}")
```

```bash
cd ml
uv run python build_table.py
```

It should print 5,936,924 rows, 113 stations and 8.9% empty.

**Hand off:** open a pull request with this script right away. Alina needs it for the report on when stations run empty.

### Step 2: train and score

Save this as `ml/train.py`. It has three modes, explained below.

```python
"""Train, score and export. Usage: python train.py validate | final | export VERSION   (add "docks" for the dock model)"""
import json
import sys
import joblib
import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.metrics import brier_score_loss

FEATURES = ["bikes", "docks", "hour", "weekday", "station_code"]
MAX_ROWS = 1_000_000
DOCKS = sys.argv[-1] == "docks"
COUNT, ANSWER, SUFFIX = ("docks", "d", "-docks") if DOCKS else ("bikes", "y", "")

mode = sys.argv[1]
table = pd.read_parquet("../data/table.parquet")
stations = {s: i for i, s in enumerate(table["station_id"].cat.categories)}
table["station_code"] = table["station_id"].cat.codes
time = table["time_utc"]

if mode == "validate":    # choose settings here
    train, test = table[time < "2026-06-01"], table[(time >= "2026-06-01") & (time < "2026-09-01")]
elif mode == "final":     # run once, when settings are chosen
    train, test = table[time < "2026-09-01"], table[time >= "2026-09-01"]
else:                     # the shipped model learns from everything
    train, test = table, table.sample(20, random_state=1)

bundle = {"stations": stations, "features": FEATURES, "models": {}, "lookup": {}}
for minutes in (30, 60):
    y = f"{ANSWER}{minutes}"
    tr = train[train[y].notna()]
    tr = tr.sample(min(MAX_ROWS, len(tr)), random_state=0)
    lookup = tr.groupby(tr[COUNT].clip(upper=8))[y].mean()
    model = HistGradientBoostingClassifier(max_iter=150, max_leaf_nodes=63, categorical_features=[4], random_state=0)
    model.fit(tr[FEATURES].to_numpy(float), tr[y])
    bundle["models"][minutes] = model
    bundle["lookup"][minutes] = {int(k): float(v) for k, v in lookup.items()}
    if mode == "export":
        continue
    te = test[test[y].notna()]
    te = te.sample(min(500_000, len(te)), random_state=0)
    guesses = {"same as now": (te[COUNT] >= 1).astype(float),
               "lookup table": te[COUNT].clip(upper=8).map(lookup),
               "model": model.predict_proba(te[FEATURES].to_numpy(float))[:, 1]}
    low = (te[COUNT] <= 2).to_numpy()
    for name, p in guesses.items():
        p = np.asarray(p, float)
        print(f"{minutes} min  {name:13s} all {brier_score_loss(te[y], p):.4f}   0-2 {COUNT} {brier_score_loss(te[y][low], p[low]):.4f}")
    te = te.assign(p=guesses["model"])
    if minutes == 30:
        bands = te.groupby(pd.cut(te["p"], np.linspace(0, 1, 11)), observed=True).agg(said=("p", "mean"), happened=(y, "mean"), rows=(y, "size"))
        print(bands.round(3).to_string())
        period = f"{te['time_utc'].min():%B %Y} to {te['time_utc'].max():%B %Y}"
        with open(f"../backend/past_scores{SUFFIX}.json", "w") as f:
            json.dump({"period": period, "bands": bands.astype(float).round(3).to_dict("records")}, f, indent=1)

if mode == "export":
    bundle["version"] = sys.argv[2]
    joblib.dump(bundle, f"../backend/model/model{SUFFIX}.joblib", compress=3)
    cases = []
    for _, r in test.iterrows():
        x = r[FEATURES].to_numpy(float).reshape(1, -1)
        cases.append({"station_id": r["station_id"], "bikes": int(r["bikes"]), "docks": int(r["docks"]),
                      "time_utc": r["time_utc"].isoformat() + "+00:00",
                      "expected": {str(m): float(bundle["models"][m].predict_proba(x)[0, 1]) for m in (30, 60)}})
    with open(f"../backend/tests/model_cases{SUFFIX}.json", "w") as f:
        json.dump(cases, f, indent=1)
    print("saved model and", len(cases), "test cases")
```

| Mode | Trains on | Scores on | When to use it |
|---|---|---|---|
| `validate` | Before June 2026 | June to August 2026 | As often as you like |
| `final` | Before September 2026 | September to November 2026 | Once, in week 8 |
| `export` | Everything | Not scored | To give Sharvin a model |

```bash
uv run python train.py validate
```

You should get these Brier scores at stations with 0 to 2 bikes. Brier is the average squared gap between the chance given and what happened, so lower is better.

| Method | 30 min | 60 min |
|---|---|---|
| Same as now | 0.0779 | 0.1124 |
| Lookup table | 0.0681 | 0.0914 |
| Model | 0.0607 | 0.0791 |

`validate` and `final` also write `backend/past_scores.json`, the table behind Leonard's "How accurate are we?" page. Commit it whenever your settings change.

### Step 3: try improvements

Change one thing at a time, rerun `validate`, and write the result in `ml/experiments.md`. Two results you can skip repeating:

- **Leave day of year out.** With it, a "45%" came true only 35% of the time. Without it, 44% to 45%.
- **Recent history helps very little.** It moved the 30-minute score from 0.071 to 0.069 in the first experiment, so version 1 does not use it.

Do not use plain accuracy to choose. "Same as now" already gets about 96% at 30 minutes, so accuracy hides the differences.

**Hand off:** open a pull request with `ml/train.py`, `backend/past_scores.json` and your scores.

## Week 4 (from Feb 1): put the model in the API

### Step 1: export

```bash
cd ml
uv run python train.py export 2027-02-a
```

This writes two files into the API's folder:

- `backend/model/model.joblib`: the 30-minute and 60-minute bike models, the station list and the lookup table, about 0.8 MB
- `backend/tests/model_cases.json`: 20 inputs with the exact answers the API must give

The version is the year, the month and a letter. Use a new letter every time you export.

### Step 2: load the model in the API

Replace Sharvin's stand-in `backend/predict.py` with this. It also looks for the dock model, which Sharvin adds in weeks 5-6.

```python
"""Turn one station reading into a chance of finding a bike, or an empty dock."""
from pathlib import Path
from zoneinfo import ZoneInfo
import joblib
import numpy as np

FILES = {"bike": "model.joblib", "dock": "model-docks.joblib"}
FOLDER = Path(__file__).parent / "model"
bundles = {want: joblib.load(FOLDER / name) for want, name in FILES.items() if (FOLDER / name).exists()}
VERSION = bundles["bike"]["version"]


def chance(station_id, bikes, docks, when, minutes, want="bike"):
    bundle = bundles[want]
    code = bundle["stations"].get(station_id)
    if code is None:    # a station the model has never seen
        return bundle["lookup"][minutes][min(bikes if want == "bike" else docks, 8)]
    local = when.astimezone(ZoneInfo("America/Chicago"))
    row = [bikes, docks, local.hour + local.minute / 60, local.weekday(), code]
    return float(bundle["models"][minutes].predict_proba(np.array([row], float))[0, 1])
```

The order of `row` must match `FEATURES` in your script: bikes, docks, hour, weekday, station code. If you change one, change the other.

**Security:** only commit `.joblib` files that you made yourself. A file like that can run code when it is opened.

### Step 3: check the API against your answers

Save this as `backend/tests/test_model.py`:

```python
import json
from datetime import datetime
from pathlib import Path
import pytest
from predict import chance

FILES = {"bike": "model_cases.json", "dock": "model_cases-docks.json"}
HERE = Path(__file__).parent
CASES = [(want, case) for want, name in FILES.items() if (HERE / name).exists()
         for case in json.loads((HERE / name).read_text())]


@pytest.mark.parametrize("want, case", CASES)
@pytest.mark.parametrize("minutes", [30, 60])
def test_api_matches_training(want, case, minutes):
    when = datetime.fromisoformat(case["time_utc"])
    p = chance(case["station_id"], case["bikes"], case["docks"], when, minutes, want)
    assert p == pytest.approx(case["expected"][str(minutes)], abs=1e-6)
```

```bash
cd ../backend
uv run pytest -q tests/test_model.py
```

All 40 checks should pass: 20 cases at 30 and 60 minutes. A failure usually means a different scikit-learn version, a different input order, or a time that was not converted to Chicago time.

**Hand off:** open a pull request with the model, the test cases, `predict.py` and `test_model.py`. Sharvin needs it for demo day.

## Weeks 5-6 (from Feb 8): check the percentages are honest

### Step 1: read the bands table

`validate` prints a table for the 30-minute model. `said` is the average chance given, and `happened` is how often a bike was really there. The two should be close. On the starting model, the largest gap is about 0.05.

### Step 2: look for weak spots

In `ml/train.py`, add this right after `print(bands.round(3).to_string())`, with the same indentation:

```python
        for column in ("weekday", "station_id"):
            check = te[low].groupby(column, observed=True).agg(said=("p", "mean"), happened=(y, "mean"), rows=(y, "size"))
            check["gap"] = (check["said"] - check["happened"]).abs()
            print(check.sort_values("gap", ascending=False).head(10).round(3).to_string())
```

On the starting model, weekdays are all within 0.004. One station stands out: at `bcycle_madison_6026`, the model says 38% on average, but a bike is there only 21% of the time.

- [ ] Open a pull request with this check right away, because Sharvin uses it for the dock model
- [ ] Read Alina's `insights/empty-times.md`, and give the stations that are empty most an extra look
- [ ] Plot that station's bike count by month and find out what changed
- [ ] Check every station with a gap over 0.05 and at least 500 rows
- [ ] Repeat the check by hour, using `te["hour"].astype(int)`

### Step 3: decide what to do

- If a station changed recently, try training on the most recent 12 months only. In an early test this gave about the same overall score, so choose it only if it fixes the station.
- If a gap has few rows, note it and move on.
- If the model loses to the lookup table at stations with 0 to 2 bikes, ship the lookup table.

### Step 4: review Sharvin's dock model

Sharvin trains it early in these two weeks and asks you to review it:

- [ ] It beats its lookup table at stations with 0 to 2 empty docks
- [ ] The settings were chosen with `validate`, not `final`
- [ ] Your bike model's scores haven't changed
- [ ] All 80 checks in `test_model.py` pass, 40 for each model

### Step 5: review the collector's data with Alina

Stations are closed, so expect a `runs` row every 15 minutes, one first set of `counts`, and no predictions.

The collector only checks bike predictions. The dock model's scores come from past data only.

## Weeks 7-8 (from Feb 22): accuracy API, notes and final model

### Week 7: write the accuracy API

Do this first, because Leonard needs it for the accuracy page and Alina needs it for the alert. It returns your past scores, plus live scores from the collector's database once stations are open. Save this as `backend/accuracy.py`:

```python
"""How often were we right? Scores from past data, plus live scores once stations are open."""
import json
import os
from pathlib import Path
import psycopg
from fastapi import APIRouter, Response

router = APIRouter()

LIVE = """
select avg(chance)::float8, avg(had_bike::int)::float8, count(*)
from predictions
where had_bike is not null and minutes = 30 and made_at > now() - interval '30 days'
group by least(floor(chance * 10), 9)
order by 1
"""


@router.get("/api/accuracy")
def accuracy(response: Response):
    past = json.loads((Path(__file__).parent / "past_scores.json").read_text())
    live, last_run = [], None
    url = os.environ.get("DATABASE_URL")
    if url:
        try:
            with psycopg.connect(url, prepare_threshold=None, connect_timeout=5) as db:
                live = [{"said": round(s, 3), "happened": round(h, 3), "rows": n} for s, h, n in db.execute(LIVE)]
                last_run = db.execute("select max(run_at) from runs").fetchone()[0]
        except psycopg.Error as error:
            print("accuracy: database problem:", type(error).__name__)
    response.headers["Cache-Control"] = "public, max-age=0, s-maxage=1800"
    return {"past": past, "live": live, "last_run": last_run}
```

The SQL makes the same bands table that `validate` prints, from predictions the live app made. If the database is down, the past scores still work.

In `backend/main.py`, add this line above the one that starts with `from predict import`:

```python
from accuracy import router as accuracy_router
```

Then add this line right after `app = FastAPI(...)`:

```python
app.include_router(accuracy_router)
```

Check it on your laptop:

```bash
cd backend
FEED_MODE=demo uv run uvicorn main:app --port 8010
```

Open `http://127.0.0.1:8010/api/accuracy`. You should see ten bands under `past`, and nothing under `live`.

**Hand off:** open a pull request, ask Sharvin to review it, and tell Alina when it is merged.

### Week 7: write the model notes

Create `ml/MODEL.md` and answer these in plain words. Sharvin adds a section on the dock model:

- [ ] What does it predict, and from which inputs?
- [ ] Which months did it learn from, and which months tested it?
- [ ] How does it compare with "same as now" and the lookup table?
- [ ] Where is it weak: which stations, hours or bike counts?
- [ ] What does it not know? For example weather, events, broken bikes and staff moving bikes.
- [ ] Where does the data come from? Credit CityBikes with the exact sentence below.

> Bike-share data by CityBikes contributors and available from https://data.citybik.es

### Week 8 (from Mar 1): final exam and release

1. Freeze your settings, and agree with Sharvin that `train.py` won't change after this.
2. Run `uv run python train.py final` once and copy the scores into `ml/MODEL.md`. Don't run `validate` after this, because it would overwrite `backend/past_scores.json`.
3. Run the export with a new version, such as `2027-03-a`. Sharvin uses the same version for the dock model.
4. Run the backend tests and open a pull request that includes `backend/past_scores.json`.

September to November 2026 was already looked at once in the first experiment. Say so in the notes. If you change settings after seeing the final scores, those months no longer count as a fair test.

## After reopening

Stations usually reopen around mid-March, but no 2027 date is confirmed. Once they do, Alina sends you live scores every week.

- Compare them with your 0-to-2-bike scores, 0.061 at 30 minutes and 0.079 at 60. Spring riding differs from summer, so wait for two or three weeks of data before deciding anything.
- If live scores stay clearly worse, download the new CityBikes months, rebuild the table, validate again and export a new version.
- The first improvement to try is weather, because you can test it on the history you already have.

## Common problems

| Problem | Fix |
|---|---|
| Scores look too good | Check that you split by date, not at random |
| `FileNotFoundError` for `../data` | Run the `ml` scripts from inside the `ml` folder |
| Model fails to load in the API | Use scikit-learn 1.10.0 and Python 3.12 in both projects |
| Peak riding shows up at 10 pm | Times are still in UTC |

If you are stuck for 30 minutes, ask in the group chat.
