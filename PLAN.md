# Will there be a BCycle? Build and deploy plan

**Goal:** a phone-friendly web app. You pick a Madison BCycle station and 30 or 60 minutes from now, and it tells you the chance that at least one bike will be there. If you are returning a bike, it tells you the chance of an empty dock.

**Step-by-step guides:** [Akshaj](https://claude.ai/artifact/2Mfayke9DFzhKHq7tHZACw), [Sharvin](https://claude.ai/artifact/38yzPKTxmnWsjpVdiue2cx), [Leonard](https://claude.ai/artifact/72GP5P5TGPYMqK9QfcMRuY), [Alina](https://claude.ai/artifact/HmJPqBs6pB6UW2d4XWNPfd). Copies are also in this folder.

**Target:** ready by March 7, 2027, before the stations are likely to reopen. Mid-March is the usual pattern, but no 2027 date is confirmed.

## What we already know

- **We have training data.** The CityBikes archive has 25 months of Madison history (Nov 2024 to Nov 2026, 14.5 MB). It is in `data/raw`.
- **The system is off for winter.** On Dec 27, 2026 the live feed showed all 111 stations not renting. We need recorded data to build and demo the app until it reopens.
- **It is predictable.** We trained a quick model on March 2025 to August 2026 and tested it on September to November 2026.
- **Accuracy is the wrong score.** A bike is there about 91% of the time, so even "same as now" is 95.8% accurate at 30 minutes. We score the quality of the percentages instead, using the Brier score (lower is better), mainly at stations with 0 to 2 bikes.

| Method, scored at stations with 0 to 2 bikes | 30 min | 60 min |
|---|---|---|
| Assume nothing changes | 0.0995 | 0.1306 |
| Lookup table on current bike count | 0.0841 | 0.1028 |
| Model: current count, time, day, station | 0.0706 | 0.0840 |
| Same model plus recent history | 0.0695 | 0.0830 |

The dock model was tested on June to August 2026, at stations with 0 to 2 empty docks:

| Method | 30 min | 60 min |
|---|---|---|
| Assume nothing changes | 0.0508 | 0.0742 |
| Lookup table on current dock count | 0.0450 | 0.0614 |
| Model | 0.0397 | 0.0511 |

Stations are full only 2.3% of the time and empty 8.4% (April to November 2026), so the bike prediction matters more.

**Main design decision:** recent history adds very little, so version 1 predicts from the live feed alone. The app does not depend on a collector or database to work.

## How it fits together

```
CityBikes archive -> training script -> model file (in the repo)
                                            |
BCycle live feed ---------------------> prediction API -> web page
                                            |
                      collector, every 15 min -> database -> weekly scores and accuracy page
```

| Piece | Choice | Why |
|---|---|---|
| Model | Python, scikit-learn gradient boosting | Already tested here, no extra system libraries |
| API | FastAPI on Vercel | Same language as the model |
| Web page | Next.js on Vercel | Deploys with the API, preview link for every change |
| Database | Neon Postgres | Only used by the collector and the accuracy page |
| Schedule | Vercel Schedules | The free plan allows one run every 15 minutes, which is enough |

## Who owns what

| Person | Hours a week | Owns |
|---|---|---|
| **Sharvin: app code, dock model, security and deployment** | About 8 | Repo, API, code behind the main page, "Return a bike" from the dock model to the buttons, security, deployment, releases, pull request reviews |
| **Akshaj: data science** | About 7 | Data cleaning, training script, bike model, loading both models in the API, accuracy API, scoring, model notes, demo data |
| **Alina: collector, testing and database** | About 5 | Collector, most API tests, database and its logins, alerts, weekly scores, report on when stations run empty, BCycle's terms |
| **Leonard: web page design and rider testing** | 4 to 5 | Layout, colors and wording of every page, About page, accuracy page, weekly app test, testing with riders, README, launch post and demo. Most coding tasks come with a ready-to-paste AI prompt |

The hours are estimates. Leonard's design work can start before the API or the models exist.

## Agree on this first

All four of you settle this response in week 1. After that, everyone can work separately.

```
GET /api/predict?station_id=bcycle_madison_1874&minutes=30

{
  "station_id": "bcycle_madison_1874",
  "name": "Wisconsin & E. Mifflin",
  "status": "open",            // open | closed | stale
  "bikes_now": 2,
  "minutes": 30,
  "chance_of_bike": 0.94,      // null unless status is open
  "feed_time": "2027-03-20T15:04:00Z",
  "model_version": "2027-02-a"
}
```

`GET /api/return` is the same for empty docks, with `docks_now` and `chance_of_dock`.

`GET /api/stations` returns every station with its name, location, bikes now and status.

## Schedule

| Weeks | Sharvin | Akshaj | Alina | Leonard |
|---|---|---|---|---|
| **1** Jan 11 | Public repo with GitHub's security features on, first real deployment | Rerun the first experiment, learn the data rules, make the demo data | Set up the project, check BCycle's terms | Install tools, make one small change |
| **2-3** Jan 18 | Stations and prediction API, automatic tests, weekly package updates | Clean data table, first bike model | Report on when stations run empty, API tests | Mockups, design file, About page |
| **4** Feb 1 | Build the main page, hold demo day | Export the bike model and load it in the API | Create the database and a limited login | Link the About page, try the app, start the weekly app test |
| **5-6** Feb 8 | Dock model, "Return a bike" feature, caching, rate limit, launch the collector with Alina | Check the bike model's percentages and weak spots, review the dock model | Build, practice and launch the collector, tests for returns, failures and strange requests | Turn the mockup into the real design, check it on a phone |
| **7** Feb 22 | Notes on the dock model, practice a rollback, review the accuracy page and alerts | Accuracy API, model notes | Test the accuracy API, alerts | Accuracy page, watch 5 riders use the app |
| **8** Mar 1 | Final dock model, security check, release | Final test and final bike model | Check for gaps, write the collector notes | Finish the design, write the README, launch post and demo |
| **After reopening** | Watch for errors, merge package updates | Compare predictions with what happened | Weekly scores, watch for collector gaps | Share the launch post, gather rider feedback |

**Who waits for whom**

- **Akshaj to Sharvin:** demo data in week 1, clean data table and training script by week 4, bike model in week 4
- **Akshaj to Alina:** `predict.py` and the bike model in week 4, accuracy API at the start of week 7
- **Akshaj to Leonard:** accuracy API at the start of week 7
- **Sharvin to Akshaj:** dock model to review early in weeks 5-6
- **Alina to Sharvin:** API tests in weeks 2-3, database and login in week 4, collector in weeks 5-6
- **Sharvin to Alina:** `feed.py` in weeks 2-3, return endpoint in weeks 5-6
- **Leonard to Sharvin:** design file by week 4. The page works without it, but looks plain
- **Sharvin to Leonard:** main page in week 4, "Return a bike" buttons in weeks 5-6

## Checkpoints

1. **End of week 1:** a public link works, and the API loads scikit-learn on Vercel. If the package is too large, switch the model format now.
2. **End of week 4:** the whole app works on recorded data. This is the version to demo if time runs short.
3. **End of week 6:** the collector runs every 15 minutes, and closed stations never show a percentage. Predictions are only logged once stations reopen.
4. **End of week 8:** the launch checklist below is done.

## Security rules for everyone

- Never put a password, a database address or a `.env` file in the repo, a chat or an AI assistant. The repo is public.
- Turn on two-factor sign-in for GitHub, Vercel and Neon.
- Don't install a new package without asking Sharvin.
- Only use `.joblib` model files that Akshaj or Sharvin made, because they can run code when opened.
- If a password leaks, tell Sharvin and Alina right away. Change the password first, then clean up.

The app has no accounts, and it doesn't collect names or locations. The biggest risks are a leaked database password, an unsafe package and someone flooding the API.

## Rules for the model

- Split by time, never randomly. Otherwise the model sees the future.
- September to November 2026 has now been looked at once. Choose settings on earlier months and use it only for the final check.
- Each model must beat its lookup table at stations with 0 to 2 bikes, or 0 to 2 empty docks. If it does not, ship the lookup table.
- The percentages must be honest: when the app says 70%, a bike should be there about 70% of the time.
- Convert times from UTC to Chicago time before using the hour or the weekday.
- Leave out the day of the year. With it, a "45%" came true only 35% of the time.
- Leave out periods when stations were not renting or the archive has gaps.

## Launch checklist

- [ ] Works on a phone, and shows closed and stale states correctly
- [ ] API gives the same answers as the 40 fixed test cases, 20 for each model
- [ ] Automatic tests run on every pull request
- [ ] Rolling back to the previous version has been practiced once
- [ ] Database password is in Vercel settings, never in the repo, and belongs to the limited login
- [ ] The API rate limit is on, and the week 8 security check is done
- [ ] An email goes out when the app or the collector stops
- [ ] The accuracy page works, and labels past scores as past
- [ ] Page credits CityBikes: "Bike-share data by CityBikes contributors and available from https://data.citybik.es"
- [ ] BCycle's terms for using the live feed have been read, and their answer is saved
- [ ] Page says it is unofficial and that a listed bike may still be unusable

## Main risks

| Risk | What we do |
|---|---|
| Vercel's free plan blocks teammates' commits in private repos | Keep the repo public, and test a teammate's preview in week 1 |
| Nothing live to test until spring | Use recorded snapshots, then recheck everything in the first week of reopening |
| Stations or riding patterns change in 2027 | Compare logged predictions with results weekly, retrain if scores drop |
| Someone gets stuck | Weekly session with Sharvin, small tasks, ask for help after 30 minutes |
| Sharvin has the most work, mostly in weeks 5-6 | Do the steps in order. If time runs short, drop "Return a bike" first, never the security steps |
| One person becomes a bottleneck | Every pull request is reviewed by someone else |

## Not in version 1

Weather, a map, accounts, notifications and trip planning. Weather is the best first addition, because Akshaj can test whether it helps using the history we already have.
