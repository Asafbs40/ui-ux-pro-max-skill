#!/usr/bin/env python3
"""Licence level, weekly ranking, sector owners and wildcard from free-drive laps.

laps: [{"driver": "d1", "time_ms": 14620, "sectors": [4800, 5100, 4720], "ping_max": 41,
        "reset": false, "cut": false, "ts": 1700000000, "plan": "free"}]
"""
import json, sys

PING_MAX = 60
LADDER = [  # name, pace (x R), clean laps, clean rate, perks
    ("Rookie", None, 0, 0.0),
    ("Bronze", 1.20, 10, 0.0),
    ("Silver", 1.10, 30, 0.70),
    ("Gold", 1.05, 60, 0.80),
    ("Pro", 1.02, 100, 0.85),
]
EXTRA_SESSIONS = {"Silver": 1, "Gold": 1, "Pro": 1}


def valid(l):
    return l["ping_max"] <= PING_MAX and len(l.get("sectors", [])) == 3


def clean(l):
    return valid(l) and not l.get("reset") and not l.get("cut")


def licence(laps, ref_ms):
    v = [l for l in laps if valid(l)]
    c = [l for l in v if clean(l)]
    recent = v[-50:]
    rate = sum(1 for l in recent if clean(l)) / len(recent) if recent else 0.0
    best3 = sorted(l["time_ms"] for l in c)[:3]
    pace = (sum(best3) / len(best3) / ref_ms) if len(best3) == 3 else None
    level = "Rookie"
    for name, p, n, r in LADDER[1:]:
        if pace is not None and pace <= p and len(c) >= n and rate >= r:
            level = name
    nxt = next((x for x in LADDER if LADDER.index(x) == [y[0] for y in LADDER].index(level) + 1), None)
    need = None
    if nxt:
        need = {"licence": nxt[0], "clean_laps": max(0, nxt[2] - len(c)),
                "pace_pct": round(nxt[1] * 100, 1), "rate_pct": round(nxt[3] * 100)}
    return {"licence": level, "clean": len(c), "valid": len(v), "rate": round(rate, 3),
            "pace": round(pace, 4) if pace else None, "next": need}


def weekly(laps):
    best = {}
    for l in laps:
        if clean(l):
            b = best.get(l["driver"])
            if b is None or (l["time_ms"], l["ts"]) < (b["time_ms"], b["ts"]):
                best[l["driver"]] = l
    rank = sorted(best.values(), key=lambda l: (l["time_ms"], l["ts"]))
    owners = []
    for i in range(3):
        cl = [l for l in laps if clean(l)]
        if cl:
            w = min(cl, key=lambda l: (l["sectors"][i], l["ts"]))
            owners.append({"sector": i + 1, "driver": w["driver"], "ms": w["sectors"][i]})
    return rank, owners


def wildcard(laps, licences):
    rank, _ = weekly(laps)
    for l in rank:
        if l.get("plan", "free") == "free" and licences.get(l["driver"]) in ("Silver", "Gold", "Pro"):
            return l["driver"]
    return None


if __name__ == "__main__":
    d = json.load(open(sys.argv[1]))
    laps, ref = d["laps"], d["ref_ms"]
    lic = {}
    for drv in sorted({l["driver"] for l in laps}):
        r = licence([l for l in laps if l["driver"] == drv], ref); lic[drv] = r["licence"]
        print(drv, r)
    rank, owners = weekly(laps)
    print("week:", [(l["driver"], l["time_ms"]) for l in rank])
    print("sector owners:", owners)
    print("wildcard:", wildcard(laps, lic))
