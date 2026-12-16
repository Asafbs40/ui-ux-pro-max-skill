#!/usr/bin/env python3
"""VEXAR league standings and Elo ratings from event results.

Input JSON:
{"events": [{"id": "r1", "pole": "d1",
             "final_a": [{"driver": "d1", "pos": 1, "status": "fin", "fastest": true}, ...],
             "final_b": [{"driver": "d7", "pos": 1, "status": "fin"}, ...]}]}
status: fin | dnf | dsq.  Prints a table; --json for machine output.
"""
import json, sys

RULES_VERSION = "0.1"
A_PTS = [25, 18, 15, 12, 10, 8]
B_PTS = [6, 5, 4, 3, 2, 1]
DROP_WORST_FROM = 6


def event_points(ev):
    pts, places = {}, {}
    for key, table in (("final_a", A_PTS), ("final_b", B_PTS)):
        for r in ev.get(key, []):
            d, st = r["driver"], r.get("status", "fin")
            p = table[r["pos"] - 1] if st == "fin" and r["pos"] <= len(table) else 0
            if key == "final_a" and st == "fin" and r.get("fastest"):
                p += 1
            if st != "dsq" and ev.get("pole") == d:
                p += 1
            pts[d] = pts.get(d, 0) + p
            if key == "final_a" and st == "fin":
                places[d] = r["pos"]
    return pts, places


def standings(data):
    events = data["events"]
    per, places = {}, {}
    for i, ev in enumerate(events):
        pts, pl = event_points(ev)
        for d in set(pts) | set(per):
            per.setdefault(d, [0] * i).append(pts.get(d, 0))
        for d, p in pl.items():
            places.setdefault(d, []).append(p)
    rows = []
    for d, lst in per.items():
        lst = lst + [0] * (len(events) - len(lst))
        total = sum(lst) - (min(lst) if len(events) >= DROP_WORST_FROM else 0)
        hist = [places.get(d, []).count(k) for k in range(1, 7)]
        last = places.get(d, [99])[-1] if events and d in pts_of(events[-1]) else 99
        rows.append({"driver": d, "points": total, "rounds": lst, "hist": hist, "last": last})
    rows.sort(key=lambda r: (-r["points"], [-h for h in r["hist"]], r["last"], r["driver"]))
    return rows


def team_standings(rows, teams):
    """teams: {driver: team}. Best 2 drivers per team per round count (a team has 2-3 drivers)."""
    by = {}
    for r in rows:
        t = teams.get(r["driver"])
        if t:
            by.setdefault(t, []).append(r["rounds"])
    out = []
    for t, lists in by.items():
        total = sum(sum(sorted(col, reverse=True)[:2]) for col in zip(*lists))
        out.append({"team": t, "points": total})
    return sorted(out, key=lambda x: (-x["points"], x["team"]))


def pts_of(ev):
    return event_points(ev)[1]


def elo(order, ratings, base=1200.0):
    """order: drivers in finishing order (ties not modelled). Returns updated ratings."""
    n = len(order)
    if n < 2:
        return dict(ratings)
    k = 24.0 / (n - 1)
    r = {d: ratings.get(d, base) for d in order}
    new = dict(ratings)
    for i, a in enumerate(order):
        delta = 0.0
        for j, b in enumerate(order):
            if a == b:
                continue
            exp = 1 / (1 + 10 ** ((r[b] - r[a]) / 400))
            delta += k * ((1.0 if i < j else 0.0) - exp)
        new[a] = r[a] + delta
    return new


if __name__ == "__main__":
    data = json.load(open(sys.argv[1]))
    rows = standings(data)
    if "--json" in sys.argv:
        print(json.dumps(rows, indent=1))
    else:
        print(f"VEXAR standings (rules {RULES_VERSION})")
        for i, r in enumerate(rows, 1):
            print(f"{i:>2}  {r['driver']:<12} {r['points']:>4}  {r['rounds']}")
        if data.get("teams"):
            print("\nTeams")
            for i, t in enumerate(team_standings(rows, data["teams"]), 1):
                print(f"{i:>2}  {t['team']:<12} {t['points']:>4}")
