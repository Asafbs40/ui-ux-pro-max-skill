#!/usr/bin/env python3
"""Are the cars equal? Separates the car from the driver, from race laps only.

Cars are drawn by lot before every heat, so each driver sits in several cars. Fit
    median lap of a driver in a session = driver + car
by least squares. What stays with the car is the car. No car is judged by who drove it.

    python car_equality.py laps.json     [{"event","session","driver","car","laps":[seconds...]}, ...]
    python car_equality.py --power       how much data the answer needs (simulation)
"""
import json, sys
import numpy as np

MIN_LAPS = 4          # a session with fewer clean laps says too little
Z = 2.9               # all cars together: about 5 % false alarm an evaluation (t, 30 df, 6 cars)
GAP = 0.10            # s a lap; a smaller difference is not worth a spanner
SE_MAX = 0.10         # s; above this the honest answer is "not enough data"


def equality(rows):
    """One odd car shifts the mean and makes the good ones look odd: take out the worst, then judge the rest among themselves."""
    r = one(rows); bad = [c for c in r["cars"] if c["verdict"] == "check the car"]
    if not bad: return r
    w = max(bad, key=lambda c: abs(c["offset_s"]) / c["error_s"]); rest = equality([x for x in rows if x["car"] != w["car"]])
    return {"cars": sorted(rest["cars"] + [w], key=lambda c: c["car"]), "rows": r["rows"]}


def one(rows):
    rows = [r for r in rows if len(r["laps"]) >= MIN_LAPS]
    cars = sorted({r["car"] for r in rows}); drv = sorted({(r["event"], r["driver"]) for r in rows})
    n, C, D = len(rows), len(cars), len(drv); dof = n - C - D + 1
    if C < 2 or dof < 8: return {"cars": [{"car": c, "verdict": "not enough data"} for c in cars], "rows": n}
    y = np.array([np.median(r["laps"]) for r in rows]); X = np.zeros((n, D + C))
    for i, r in enumerate(rows): X[i, drv.index((r["event"], r["driver"]))] = 1; X[i, D + cars.index(r["car"])] = 1
    if np.linalg.matrix_rank(X) < C + D - 1: return {"cars": [{"car": c, "verdict": "not enough data"} for c in cars], "rows": n}   # groups that never shared a car
    P = np.linalg.pinv(X); b = P @ y; s2 = ((y - X @ b) ** 2).sum() / dof
    K = np.hstack([np.zeros((C, D)), np.eye(C) - 1 / C]) @ P      # car minus the mean of the cars
    off, se = K @ y, np.sqrt(s2 * (K ** 2).sum(1)); out = []
    for c, o, e in zip(cars, off, se):
        v = "check the car" if abs(o) > max(GAP, Z * e) else "not enough data" if e > SE_MAX else "equal"
        out.append({"car": c, "offset_s": round(float(o), 3), "error_s": round(float(e), 3), "verdict": v})
    return {"cars": out, "rows": n}


def fake(rng, events, cars, off, drivers=12):
    """Pilot format: qualifying, two heats, a final; a new car draw each time. Assumed spread, not measured."""
    out = []
    for e in range(events):
        skill = rng.normal(31, .8, drivers)
        for s, laps in enumerate((9, 8, 8, 11)):
            o = rng.permutation(drivers)
            for g in range(0, drivers, cars):
                for d, c in zip(o[g:g + cars], rng.permutation(cars)):
                    L = skill[d] + off[c] + rng.normal(0, .2) + rng.normal(0, .5, laps) + (rng.random(laps) < .1) * rng.exponential(2, laps)
                    out.append({"event": e, "session": f"{e}-{s}-{g}", "driver": int(d), "car": f"{c + 1:03d}", "laps": L.tolist()})
    return out


def power(runs=400):
    rng = np.random.default_rng(1); T = []
    for cars in (4, 6):
        for ev in (1, 2, 3):
            f = h = 0
            for _ in range(runs):
                f += any(c["verdict"] == "check the car" for c in equality(fake(rng, ev, cars, np.zeros(cars)))["cars"])
                off = np.zeros(cars); off[0] = .3; h += equality(fake(rng, ev, cars, off))["cars"][0]["verdict"] == "check the car"
            T.append((cars, ev, f / runs, h / runs))
    return T


if __name__ == "__main__":
    if sys.argv[1:] == ["--power"]:
        for c, e, f, h in power(): print(f"{c} cars, {e} events: false alarm {f:.0%}, a car 0.3 s slow is found {h:.0%}")
    else: print(json.dumps(equality(json.load(open(sys.argv[1]))), indent=1))
