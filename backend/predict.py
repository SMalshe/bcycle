"""Stand-in until Akshaj's bike model arrives. Bikes: chance from the current count only. Docks: the trained dock model.

Akshaj's predict.py replaces this file. Both offer the same VERSION, bundles and chance().
"""
from pathlib import Path
from zoneinfo import ZoneInfo
import joblib
import numpy as np

# Share of the time a bike was there later, when a station had 0, 1, 2, or 3 or more bikes.
TABLE = {30: [0.17, 0.92, 0.98, 0.99], 60: [0.26, 0.90, 0.97, 0.99]}
VERSION = "lookup"
bundles = {"bike": {"version": VERSION}, "dock": joblib.load(Path(__file__).parent / "model" / "model-docks.joblib")}


def chance(station_id, bikes, docks, when, minutes, want="bike"):
    if want == "bike":
        return TABLE[minutes][min(bikes, 3)]
    bundle = bundles["dock"]
    code = bundle["stations"].get(station_id)
    if code is None:    # a station the model has never seen
        return bundle["lookup"][minutes][min(docks, 8)]
    local = when.astimezone(ZoneInfo("America/Chicago"))
    row = [bikes, docks, local.hour + local.minute / 60, local.weekday(), code]
    return float(bundle["models"][minutes].predict_proba(np.array([row], float))[0, 1])
