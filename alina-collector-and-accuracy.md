# BCycle predictor: Alina's guide (collector and accuracy)

December 27, 2026 · Sharvin

## What you own

You own the proof that the app works. You build the collector, which saves bike counts and predictions every 15 minutes. You also write most of the API tests, set up the database and decide who can get into it.

You are done when all of these are true:

- [ ] The collector has run for a week with no gap over 45 minutes
- [ ] You get an email when the app or the collector stops
- [ ] The live app uses a limited database login that can't delete anything
- [ ] The team knows which stations run empty, and when
- [ ] Someone else could fix the collector using your notes

**What you need:** Git, Node.js 22 or newer, [uv](https://docs.astral.sh/uv/getting-started/installation/), a GitHub account and a free [Neon](https://neon.com) account. Basic Python is enough to start. You will learn a little SQL, the language for asking a database questions. On Windows, run the commands in Git Bash.

The schedule assumes about 5 hours a week. The other guides are [Akshaj's](akshaj-data-science.md), [Sharvin's](sharvin-api-and-deployment.md) and [Leonard's](leonard-web-page-and-testing.md).

The code here was tested on a Mac on December 27, 2026, against a local test database. It has not run on Neon or Vercel yet.

## Your tasks

| When | What you do | Who needs it |
|---|---|---|
| **Week 1**, Jan 11 | Set up the project, check BCycle's terms for using the live data | Everyone |
| **Weeks 2-3**, Jan 18 | Write the first API tests as soon as Sharvin's API is merged | Sharvin, to turn on the automatic checks |
| **Weeks 2-3** | Report on which stations run empty, and when | Akshaj, to look for weak spots |
| **Week 4**, Feb 1 | Create the database and a limited login for the app | Sharvin, to add the password to Vercel |
| **Weeks 5-6**, Feb 8 | Write the collector, practice on the `dev` database, launch it with Sharvin, watch it for a week | Akshaj, to compare predictions with results |
| **Weeks 5-6** | Test returns, feed failures and strange requests | Sharvin |
| **Week 7**, Feb 22 | Test the accuracy API | Leonard, who builds the page that uses it |
| **Week 7** | Set up the email alert for when the app or the collector stops | Everyone |
| **Week 8**, Mar 1 | Check the collector for gaps, write the collector notes | Everyone |
| **After reopening** | Run the weekly scores, watch for gaps | Akshaj |

## Week 1 (from Jan 11): set up and check the rules

### Step 1: get the project and the data

Sharvin creates the repo first and sends you the address. Then run:

```bash
git clone https://github.com/OWNER/bcycle.git
cd bcycle
sh scripts/download_data.sh
ls data/raw | wc -l
```

The last command should print 25, one file for each month from November 2024 to November 2026.

### Step 2: learn the routine for every change

1. `git switch main`, then `git pull`, to get the latest code
2. `git switch -c short-name`, to start your own branch
3. Make one small change and test it
4. `git add`, `git commit` and `git push -u origin short-name`
5. Open a pull request and ask Sharvin to review it

### Step 3: check BCycle's terms

The app reads BCycle's public live feed, so the team should know the rules for using it.

- [ ] Read the [terms and conditions](https://revolutionbts.com/terms-and-conditions/) linked from BCycle's website
- [ ] The Madison feed does not list a license. Draft a short email to madison@bcycle.com that asks if a free, unofficial student app may use it, and saves the counts every 15 minutes
- [ ] Show the draft to the team before you send it
- [ ] Save the answer in `docs/bcycle-terms.md`

### Step 4: agree on the API response

Read week 1, step 6 of Sharvin's guide with the others. The collector uses the same station data.

## Weeks 2-3 (from Jan 18): find when stations run empty, test the API

This tells the team where predictions matter most, and gives you practice with the data.

### Step 1: build the table

You need two things from Akshaj, already merged into `main`: `backend/demo.json` from week 1, and `ml/build_table.py` from the start of week 2. Then run:

```bash
cd ml
uv run python build_table.py
cd ..
```

### Step 2: write the report

Save this as `insights/empty_times.py`:

```python
"""Find the hours when each station is most often empty. Run from the main folder."""
import pandas as pd

table = pd.read_parquet("data/table.parquet", columns=["time_utc", "station_id", "bikes", "hour", "weekday"])
table = table[table["time_utc"] >= "2026-04-01"]    # the latest season only
table["hour"] = table["hour"].astype(int)
table["days"] = table["weekday"].ge(5).map({False: "weekday", True: "weekend"})
table["empty"] = table["bikes"].eq(0)

demo = pd.read_json("backend/demo.json", typ="series")
names = {s["station_id"]: s["name"].strip() for s in demo["stations"]}

by_station = table.groupby("station_id", observed=True)["empty"].mean().sort_values(ascending=False)
by_hour = table.groupby(["station_id", "days", "hour"], observed=True)["empty"].agg(["mean", "size"]).reset_index()
by_hour = by_hour[by_hour["size"] >= 100]
worst = by_hour.sort_values("mean", ascending=False).drop_duplicates("station_id").set_index("station_id")

lines = ["# When stations run empty", "", "April to November 2026. Times are Chicago time.", "",
         "| Station | Empty overall | Worst time | Empty at that time |", "|---|---|---|---|"]
for station, share in by_station.head(20).items():
    w = worst.loc[station]
    lines.append(f"| {names.get(station, station)} | {share:.0%} | {w['days']} {w['hour']}:00 | {w['mean']:.0%} |")
with open("insights/empty-times.md", "w") as f:
    f.write("\n".join(lines) + "\n")
print("\n".join(lines[4:12]))
```

```bash
mkdir -p insights
uv run --project ml python insights/empty_times.py
```

The top three should be:

| Station | Empty overall | Worst time | Empty at that time |
|---|---|---|---|
| Observatory Dr. @ Bascom Hall | 45% | weekday 6:00 | 67% |
| N. Mills St. & Clymer Pl. | 38% | weekday 18:00 | 57% |
| Library Mall | 35% | weekend 5:00 | 67% |

The hour is when a one-hour window starts, so 18:00 means 6 to 7 pm.

### Step 3: share what you found

- [ ] Write three plain sentences at the top of `insights/empty-times.md` about what surprised you. Add them after the last time you run the script, because it overwrites the file
- [ ] Tell Akshaj which stations are empty most, so those get extra checks in weeks 5-6
- [ ] Tell Leonard which stations to use when testing the page

**Hand off:** open a pull request with the script and the report. The `data` folder is never committed.

### Step 4: write the API tests

Do this as soon as Sharvin's API is merged, because Sharvin needs it to turn on the automatic checks. Save this as `backend/tests/test_api.py`:

```python
from fastapi.testclient import TestClient
import main

client = TestClient(main.app)


def first(status):
    return next(s for s in client.get("/api/stations").json()["stations"] if s["status"] == status)


def test_open_station_gets_a_chance():
    r = client.get("/api/predict", params={"station_id": first("open")["station_id"], "minutes": 30})
    assert r.status_code == 200
    assert 0 <= r.json()["chance_of_bike"] <= 1


def test_closed_station_never_shows_a_chance():
    r = client.get("/api/predict", params={"station_id": first("closed")["station_id"], "minutes": 30}).json()
    assert r["status"] == "closed"
    assert r["chance_of_bike"] is None


def test_old_feed_is_stale(monkeypatch):
    monkeypatch.delenv("FEED_MODE")
    station = {"station_id": "x", "name": "X", "lat": 0, "lon": 0, "bikes_now": 3, "docks_now": 5, "open": True}
    monkeypatch.setattr(main, "read_feed", lambda: (1_700_000_000, {"x": station}))
    r = client.get("/api/predict", params={"station_id": "x"}).json()
    assert r["status"] == "stale"
    assert r["chance_of_bike"] is None


def test_bad_requests():
    assert client.get("/api/predict", params={"station_id": "nope"}).status_code == 404
    sid = first("open")["station_id"]
    assert client.get("/api/predict", params={"station_id": sid, "minutes": 45}).status_code == 422
```

```bash
cd backend
uv run pytest -q
```

Four tests should pass. They use the demo data, because Sharvin's `conftest.py` turns it on.

To check that a test really works, break the API on purpose. For example, make `status_of` in `feed.py` always return `open`. Two tests should fail. Then undo the change.

## Week 4 (from Feb 1): set up the database

### Step 1: create it

1. In Neon, create a project called `bcycle` in a US East region.
2. Save the SQL below as `backend/schema.sql`, paste it into Neon's SQL Editor and run it.
3. Create a branch called `dev` from the main branch. A branch is a separate copy, so you can test there without touching the real data.

```sql
create table if not exists runs (
  run_at timestamptz primary key, feed_time timestamptz not null, open_stations int not null);
create table if not exists counts (
  station_id text, feed_time timestamptz, bikes int not null, docks int not null, open boolean not null,
  primary key (station_id, feed_time));
create table if not exists predictions (
  station_id text, made_at timestamptz, minutes int, target_at timestamptz not null, bikes_now int not null,
  chance real not null, model_version text not null, had_bike boolean, primary key (station_id, made_at, minutes));
create index if not exists predictions_waiting on predictions (target_at) where had_bike is null;
```

### Step 2: know what each table holds

| Table | One row means |
|---|---|
| `runs` | The collector ran at this time |
| `counts` | This station's bikes, docks or open status changed |
| `predictions` | We gave this chance. `had_bike` is filled in later with what happened |

The `runs` table is what separates "nothing changed" from "the collector was broken". The archive we train on can't do that.

### Step 3: make a limited login for the app

The login Neon gives you can do anything, including deleting every table. The live app should use a weaker one, so a leaked password does less damage.

Make a long password with only letters and numbers:

```bash
openssl rand -hex 24
```

Put it into this SQL and run it in Neon's SQL Editor, on the **main** branch. Don't save this one in a file, because it contains the password.

```sql
create role bcycle_app with login password 'PASTE-THE-PASSWORD-HERE';
grant usage on schema public to bcycle_app;
grant select, insert, update on runs, counts, predictions to bcycle_app;
```

This login can read, add and update rows in your three tables. It can't delete rows, empty or remove your tables, or create new ones.

### Step 4: handle the passwords

Click Connect in Neon and keep connection pooling on. You will see one connection string for each branch, and both contain a password.

- **The `dev` string** is for your laptop. You use it in week 5.
- **The main string** is for the live app. Copy it, then replace the username with `bcycle_app` and the password with the one you made. It should look like `postgresql://bcycle_app:PASSWORD@...-pooler...`. Give this version to Sharvin through a password manager, or let Sharvin copy it from your screen.
- Never put either one in code, a pull request, a group chat or an AI assistant. The repo is public. If one leaks, change the password in Neon right away and tell Sharvin.
- Turn on two-factor sign-in for your Neon account.

## Weeks 5-6 (from Feb 8): build and launch the collector, test the API

You need Sharvin's `feed.py`, and Akshaj's `predict.py` and model, all merged by week 4. The app works without the collector, so a mistake here never takes the app down.

### Step 1: write the collector

BCycle's feed only shows the current moment. The collector saves counts that changed, checks old predictions against what happened, and logs new predictions once an hour. Save this as `backend/collector.py`:

```python
"""Every 15 minutes: save changed counts, check old predictions, log new ones once an hour."""
import os
from datetime import datetime, timedelta, timezone
import psycopg
from vercel.schedules import schedule
from feed import read_feed
from predict import VERSION, chance


@schedule(cron="*/15 * * * *", name="collect")
def collect() -> None:
    feed_seconds, stations = read_feed()
    save(os.environ["DATABASE_URL"], datetime.fromtimestamp(feed_seconds, timezone.utc), stations)


def save(database_url, now, stations):
    open_now = {k: s for k, s in stations.items() if s["open"]}
    # prepare_threshold=None is the safe setting for pooled connections like Neon's
    with psycopg.connect(database_url, prepare_threshold=None) as db, db.cursor() as cur:
        cur.execute("insert into runs values (now(), %s, %s) on conflict do nothing", (now, len(open_now)))

        cur.execute("select distinct on (station_id) station_id, bikes, docks, open from counts "
                    "order by station_id, feed_time desc")
        last = {r[0]: r[1:] for r in cur.fetchall()}
        changed = [(k, now, s["bikes_now"], s["docks_now"], s["open"]) for k, s in stations.items()
                   if last.get(k) != (s["bikes_now"], s["docks_now"], s["open"])]
        if changed:
            cur.executemany("insert into counts values (%s,%s,%s,%s,%s) on conflict do nothing", changed)

        if not open_now:
            return
        near = timedelta(minutes=8)
        cur.executemany("update predictions set had_bike = %s where station_id = %s and had_bike is null "
                        "and target_at between %s and %s",
                        [(s["bikes_now"] >= 1, k, now - near, now + near) for k, s in open_now.items()])

        cur.execute("select 1 from predictions where made_at >= date_trunc('hour', %s::timestamptz) limit 1", (now,))
        if cur.fetchone() is None:
            rows = [(k, now, m, now + timedelta(minutes=m), s["bikes_now"],
                     chance(k, s["bikes_now"], s["docks_now"], now, m), VERSION)
                    for k, s in open_now.items() for m in (30, 60)]
            cur.executemany("insert into predictions (station_id, made_at, minutes, target_at, bikes_now, chance, "
                            "model_version) values (%s,%s,%s,%s,%s,%s,%s) on conflict do nothing", rows)
```

Every value goes in through `%s`, never by joining text into the SQL. That keeps strange data from the feed from changing what a query does.

Before you go on, find the lines that answer each question. You need this to fix it later.

- [ ] What does it save when no bike count has changed?
- [ ] How does it decide whether a prediction came true?
- [ ] Why does it log predictions only once an hour, when it runs every 15 minutes?
- [ ] What does it skip when every station is closed?

### Step 2: practice on the dev database

Stations are closed, so this script pretends that five runs happened on a busy afternoon. Save it as `backend/try_collector.py`. **It empties the tables first, so only ever give it the `dev` connection string.**

```python
"""Practice run on a TEST database: pretends five collector runs happened over 77 minutes."""
import os
from datetime import datetime, timedelta, timezone
import psycopg

os.environ["FEED_MODE"] = "demo"
from collector import save
from feed import read_feed

url = os.environ["TEST_DATABASE_URL"]
feed_time, stations = read_feed()
start = datetime.now(timezone.utc).replace(minute=0, second=0, microsecond=0) - timedelta(hours=3)


def show(label):
    with psycopg.connect(url, prepare_threshold=None) as db:
        row = db.execute("select (select count(*) from runs), (select count(*) from counts), "
                         "(select count(*) from predictions), "
                         "(select count(*) from predictions where had_bike is not null)").fetchone()
    print(f"{label:22s} runs {row[0]}  counts {row[1]}  predictions {row[2]}  checked {row[3]}")


with psycopg.connect(url, prepare_threshold=None) as db:
    db.execute("truncate runs, counts, predictions")
save(url, start, stations)
show("first run")
save(url, start, stations)
show("same reading again")
for key in [k for k, s in stations.items() if s["open"]][:3]:
    stations[key] = {**stations[key], "bikes_now": stations[key]["bikes_now"] + 1}
save(url, start + timedelta(minutes=31), stations)
show("31 minutes later")
save(url, start + timedelta(minutes=62), stations)
show("62 minutes later")
closed = {k: {**s, "open": False} for k, s in stations.items()}
save(url, start + timedelta(minutes=77), closed)
show("everything closed")
```

```bash
cd backend
export TEST_DATABASE_URL='PASTE-THE-DEV-STRING-HERE'
uv run python try_collector.py
```

You should see:

```text
first run              runs 1  counts 111  predictions 220  checked 0
same reading again     runs 2  counts 111  predictions 220  checked 0
31 minutes later       runs 3  counts 114  predictions 220  checked 110
62 minutes later       runs 4  counts 114  predictions 440  checked 220
everything closed      runs 5  counts 224  predictions 440  checked 220
```

Can you explain every number? For example, there are 220 predictions because 110 open stations each get one for 30 minutes and one for 60. If BCycle has added or removed stations, your numbers will differ a little.

### Step 3: launch it with Sharvin

In `vercel.json`, add this after `rewrites`, with a comma before it:

```json
"schedules": {
  "jobs": { "root": "backend", "entrypoint": "collector", "runtime": "python" }
}
```

Open a pull request. Before it is merged, check that Sharvin has added `DATABASE_URL` to Vercel for Production. After the merge, Sharvin starts one run by hand, because only the account owner can on the free plan. Then run this on the **main** branch in Neon:

```sql
select (select count(*) from runs) as runs, (select count(*) from counts) as counts,
       (select count(*) from predictions) as predictions;
```

While stations are closed, expect one new run each time, one row per station in `counts`, and 0 predictions.

### Step 4: watch it for a week

Run this every day or two. It lists every gap over 45 minutes:

```sql
select run_at as started_again, run_at - previous as gap
from (select run_at, lag(run_at) over (order by run_at) as previous from runs) r
where run_at - previous > interval '45 minutes'
order by run_at desc
limit 20;
```

No rows means no gaps. Gaps of up to 30 minutes are normal, because on the free plan Vercel starts each run at any point in its 15-minute window. If there is a longer gap, ask Sharvin to check Vercel's logs soon, because the free plan keeps them for only 1 hour.

### Step 5: test returns, failures and strange requests

Sharvin adds `/api/return`, which gives the chance of an empty dock. Once it is merged, save this as `backend/tests/test_return.py`:

```python
from fastapi.testclient import TestClient
import main

client = TestClient(main.app)


def first(status):
    return next(s for s in client.get("/api/stations").json()["stations"] if s["status"] == status)["station_id"]


def test_open_station_gets_a_dock_chance():
    r = client.get("/api/return", params={"station_id": first("open"), "minutes": 60}).json()
    assert r["minutes"] == 60
    assert r["docks_now"] >= 0
    assert 0 <= r["chance_of_dock"] <= 1
    assert "chance_of_bike" not in r


def test_closed_station_never_shows_a_dock_chance():
    r = client.get("/api/return", params={"station_id": first("closed")}).json()
    assert r["status"] == "closed"
    assert r["chance_of_dock"] is None


def test_bad_return_requests():
    assert client.get("/api/return", params={"station_id": "nope"}).status_code == 404
    assert client.get("/api/return", params={"station_id": first("open"), "minutes": 45}).status_code == 422
```

Run `uv run pytest -q tests/test_return.py` in the `backend` folder. Three tests should pass.

Next, test what happens when BCycle's feed is down. Save this as `backend/tests/test_failures.py`:

```python
import httpx
from fastapi.testclient import TestClient
import main

client = TestClient(main.app)


def test_feed_down_gives_503(monkeypatch):
    def broken():
        raise httpx.ConnectError("no connection")
    monkeypatch.setattr(main, "read_feed", broken)
    r = client.get("/api/stations")
    assert r.status_code == 503
    assert "s-maxage" not in r.headers.get("cache-control", "")


def test_good_answers_are_cached_briefly():
    assert client.get("/api/stations").headers["cache-control"] == "public, max-age=0, s-maxage=30"
```

Then test that the API refuses strange requests, the kind an attacker might send. Save this as `backend/tests/test_security.py`:

```python
import pytest
from fastapi.testclient import TestClient
import main

client = TestClient(main.app)


@pytest.mark.parametrize("path", ["/api/predict", "/api/return"])
@pytest.mark.parametrize("bad", ["", "x" * 41, "a b", "../secret", "<script>", "1;drop table runs"])
def test_strange_station_ids_are_refused(path, bad):
    assert client.get(path, params={"station_id": bad}).status_code == 422


def test_errors_do_not_leak_details(monkeypatch):
    def broken():
        raise KeyError("internal detail")
    monkeypatch.setattr(main, "read_feed", broken)
    r = client.get("/api/stations")
    assert r.status_code == 503
    assert "internal detail" not in r.text
```

The first file has 2 tests and the second has 13. If one fails, tell Sharvin what you ran and what you saw.

### Free plan limits

- **Vercel:** 15-minute runs use about 3,000 of the 5,000 free runs a month.
- **Neon:** 100 compute hours a month, and 1 GB of storage. The database pauses after 5 idle minutes, so at the smallest size (0.25) expect to use roughly 60 hours. Check the usage page after the first week.

Sources: [schedule limits](https://vercel.com/docs/schedules/limits), [Python schedules](https://vercel.com/docs/schedules/sdk/python), [Neon plans](https://neon.com/docs/introduction/plans).

## Week 7 (from Feb 22): accuracy tests and alerts

### Step 1: test the accuracy endpoint

Akshaj adds `/api/accuracy` at the start of the week. It returns the past scores, the live scores and the time of the collector's last run.

Save this as `backend/tests/test_accuracy.py`:

```python
import json
from pathlib import Path
from fastapi.testclient import TestClient
import main

client = TestClient(main.app)


def test_works_without_a_database(monkeypatch):
    monkeypatch.delenv("DATABASE_URL", raising=False)
    r = client.get("/api/accuracy")
    assert r.status_code == 200
    assert r.json()["live"] == []
    assert r.json()["past"]["bands"]


def test_works_when_the_database_is_down(monkeypatch):
    monkeypatch.setenv("DATABASE_URL", "postgresql://nobody@127.0.0.1:1/none")
    r = client.get("/api/accuracy")
    assert r.status_code == 200
    assert r.json()["live"] == []


def test_past_scores_are_sensible():
    past = json.loads((Path(main.__file__).parent / "past_scores.json").read_text())
    assert all(0 <= b["said"] <= 1 and 0 <= b["happened"] <= 1 for b in past["bands"])
```

```bash
cd backend
uv run pytest -q tests/test_accuracy.py
```

Three tests should pass.

### Step 2: get told when something breaks

Save this as `.github/workflows/health.yml` with the app's real address:

```yaml
name: health
on:
  schedule:
    - cron: "17 * * * *"
  workflow_dispatch:
permissions: {}
env:
  APP: https://YOUR-APP.vercel.app
jobs:
  check:
    runs-on: ubuntu-latest
    steps:
      - name: The API answers
        run: curl --fail --silent --show-error --max-time 30 "$APP/api/stations" > /dev/null
      - name: The collector ran in the last 3 hours
        run: |
          curl --fail --silent --show-error --max-time 30 "$APP/api/accuracy" > accuracy.json
          python3 - <<'PY'
          import json
          from datetime import datetime, timedelta, timezone
          last = json.load(open("accuracy.json"))["last_run"]
          assert last, "The collector has never run"
          age = datetime.now(timezone.utc) - datetime.fromisoformat(last)
          print("Last run was", age, "ago")
          assert age < timedelta(hours=3), "The collector has stopped"
          PY
```

Merge it after the accuracy endpoint is live, then run it once from GitHub's Actions tab. GitHub emails the person who last changed the schedule, so that should be you. It also turns off scheduled workflows in public repos after 60 days without activity.

## Week 8 (from Mar 1): final checks and notes

- [ ] The gap query shows no gap over 45 minutes for the last 7 days
- [ ] The health check has passed for 3 days in a row
- [ ] Neon's usage page is on track to stay under 100 compute hours
- [ ] The live app signs in to the database as `bcycle_app`. Check this with Sharvin
- [ ] Only people who need it can open the Neon project
- [ ] `docs/collector.md` explains what the collector saves, how to check it, and what to do when it stops

## After reopening

Stations usually reopen around mid-March, but no 2027 date is confirmed.

**First open day:** check that `predictions` is filling up, and that `had_bike` has values an hour or two later.

**Every week:** run these on the main branch and send the results to Akshaj. The first shows how many predictions got checked:

```sql
select minutes, count(*) as due, count(had_bike) as checked
from predictions
where target_at < now() - interval '1 hour'
group by 1
order by 1;
```

`checked` will be lower than `due`. A result is saved only when a run lands within 8 minutes of the target time, so some predictions are never checked.

The second shows how good they were. Lower is better:

```sql
select model_version, minutes, count(*) as checked,
       round(avg(power(chance - had_bike::int, 2))::numeric, 4) as brier
from predictions
where had_bike is not null and bikes_now <= 2
group by 1, 2
order by 1, 2;
```

This one covers only stations that had 0 to 2 bikes when the prediction was made, because those are the hard ones. The starting model scored 0.061 at 30 minutes and 0.079 at 60 on past data. Wait two or three weeks before drawing conclusions.

## Common problems

| Problem | Fix |
|---|---|
| `KeyError: 'TEST_DATABASE_URL'` | Run the `export` line again. It is forgotten when you close the terminal |
| `relation "runs" does not exist` | Run `schema.sql` on that Neon branch |
| `FileNotFoundError` for `data/table.parquet` | Run Akshaj's `build_table.py` first |
| No predictions are saved | Correct while every station is closed |
| Collector fails only on Vercel | Ask Sharvin to check that `DATABASE_URL` is set for Production |

If you are stuck for 30 minutes, ask in the group chat.
