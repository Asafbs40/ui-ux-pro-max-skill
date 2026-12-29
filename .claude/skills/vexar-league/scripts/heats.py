#!/usr/bin/env python3
"""VEXAR heat allocation and event-day schedule.

Input JSON:
{"start": "10:00", "channels": ["R1","R2","R3","R4","R5","R6"],
 "drivers": [{"id": "d1", "team": "t1", "latency_ms": 38, "qual_ms": 14280}, ...]}
qual_ms missing -> seeded by latency (pre-qualifying).
Rules (references/formats.md, race-control.md):
- at most 6 cars per heat, 2 on each Wi-Fi channel: R1 and R4 = channel 1, R2 and R5 = 6, R3 and R6 = 11; "max_cars": 4 for the first test sessions
- snake split from the qualifying order
- in one heat, slowest minus fastest latency <= 20 ms; drivers over 60 ms are not eligible
- team-mates are kept apart where possible (swap with a neighbour of the same seed rank)
"""
import json, math, sys

MAX_CARS = 6
LAT_MAX, LAT_BAND = 60, 20
SLOT_MIN = {"tech": 2, "practice": 3, "qual": 5, "heat": 5, "final": 7, "turnaround": 3}


def eligible(drivers):
    ok = [d for d in drivers if d.get("latency_ms") is not None and d["latency_ms"] <= LAT_MAX]
    out = [d["id"] for d in drivers if d not in ok]
    return ok, out


def seed(drivers):
    return sorted(drivers, key=lambda d: (d.get("qual_ms") is None, d.get("qual_ms") or 0, d.get("latency_ms", 999), d["id"]))


def snake(order, n_heats):
    heats = [[] for _ in range(n_heats)]
    for i, d in enumerate(order):
        r, k = divmod(i, n_heats)
        heats[k if r % 2 == 0 else n_heats - 1 - k].append(d)
    return heats


def band(h):
    lat = [d["latency_ms"] for d in h]
    return max(lat) - min(lat) if lat else 0


def _var(h):
    lat = [d["latency_ms"] for d in h]
    m = sum(lat) / len(lat)
    return sum((x - m) ** 2 for x in lat)


def _team_clash(h):
    t = [d.get("team") for d in h if d.get("team")]
    return len(t) - len(set(t))


def improve(heats):
    """Greedy swaps between heats: first fix the latency band, then team clashes."""
    for _ in range(200):
        best = None
        cost = lambda hs: (sum(max(0, band(h) - LAT_BAND) for h in hs), sum(_team_clash(h) for h in hs), sum(_var(h) for h in hs))
        c0 = cost(heats)
        if c0[:2] == (0, 0):
            break
        for a in range(len(heats)):
            for b in range(a + 1, len(heats)):
                for i in range(len(heats[a])):
                    for j in range(len(heats[b])):
                        hs = [list(h) for h in heats]
                        hs[a][i], hs[b][j] = hs[b][j], hs[a][i]
                        c = cost(hs)
                        if c < c0 and (best is None or c < best[0]):
                            best = (c, hs)
        if not best:
            break
        heats = best[1]
    return heats


def allocate(data):
    ok, out = eligible(data["drivers"])
    cap = min(MAX_CARS, int(data.get("max_cars", MAX_CARS)))   # 4 in the first test sessions (formats.md)
    n = max(1, math.ceil(len(ok) / cap))
    order = seed(ok)
    rank = {d["id"]: i for i, d in enumerate(order)}
    heats = [sorted(h, key=lambda d: rank[d["id"]]) for h in improve(snake(order, n))]
    ch = data.get("channels", ["R1", "R2", "R3", "R4", "R5", "R6"])
    res = []
    for i, h in enumerate(heats):
        res.append({"heat": i + 1, "band_ms": band(h), "band_ok": band(h) <= LAT_BAND,
                    "cars": [{"driver": d["id"], "channel": ch[k], "grid": k + 1} for k, d in enumerate(h)]})
    return {"heats": res, "not_eligible": out}


def schedule(data, n_heats):
    h, m = map(int, data.get("start", "10:00").split(":"))
    t = h * 60 + m
    rows = []
    def add(name, minutes):
        nonlocal t
        rows.append((f"{t // 60:02d}:{t % 60:02d}", name)); t += minutes + SLOT_MIN["turnaround"]
    add("Tech inspection + latency check", SLOT_MIN["tech"] * len(data["drivers"]))
    for i in range(n_heats):
        add(f"Practice group {i + 1}", 2 * SLOT_MIN["practice"])
    for i in range(n_heats):
        add(f"Qualifying group {i + 1}", SLOT_MIN["qual"])
    for i in range(n_heats):
        add(f"Pre-heat check + Heat {i + 1}", SLOT_MIN["heat"])
    if len(data["drivers"]) > MAX_CARS:
        add("B-final", SLOT_MIN["final"])
    add("A-final", SLOT_MIN["final"])
    add("Results + standings", 5)
    return rows


if __name__ == "__main__":
    data = json.load(open(sys.argv[1]))
    a = allocate(data)
    if "--json" in sys.argv:
        print(json.dumps(a, indent=1)); sys.exit()
    for t, name in schedule(data, len(a["heats"])):
        print(t, name)
    for h in a["heats"]:
        print(f"\nHeat {h['heat']}  latency band {h['band_ms']} ms {'OK' if h['band_ok'] else 'OVER 20'}")
        for c in h["cars"]:
            print(f"  P{c['grid']} {c['driver']:<10} {c['channel']}")
    if a["not_eligible"]:
        print("\nNot eligible (latency > 60 ms or not measured):", ", ".join(a["not_eligible"]))
