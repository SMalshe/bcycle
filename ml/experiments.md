# Experiments

## Dock model (Sharvin)

Scores are Brier, lower is better, from `train.py validate docks`: tested on June to August 2026, at stations with 0 to 2 empty docks.

| What | 30 min | 60 min | 60% to 70% band, 30 min | Kept? |
|---|---|---|---|---|
| Same as now | 0.0508 | 0.0742 | | |
| Lookup table | 0.0450 | 0.0614 | | |
| Starting model: every month before June 2026 | 0.0397 | 0.0511 | said 66%, happened 50%, 484 rows | Yes |
| Most recent 12 months only (June 2025 to May 2026) | 0.0396 | 0.0514 | said 66%, happened 65%, 615 rows | No |

**Why the 12-month version was not kept:** it fixes the weak band, but the 60-minute score gets slightly worse, and `bcycle_madison_7638` (647 rows) and `bcycle_madison_7821` (884 rows) end up 10 and 7 points off. In the starting model, no station with at least 500 rows is off by more than 5 points.

The three stations that fill up most (7820, 7776 and 9035) are not among the ten largest gaps in either version.

`final` has not been run. September to November 2026 is saved for the last check in week 8.
