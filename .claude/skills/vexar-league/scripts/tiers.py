#!/usr/bin/env python3
"""VEXAR driver tiers: placement from qualifying pace, the prize ladder and what funds it.

  python3 tiers.py place 104.2 [--current Amateur] [--beats 1]
  python3 tiers.py prizes [--regions 8] [--pool-share 0.5] [--subs 500,200,50] [--json]
  python3 tiers.py funded escrow.json      # {"Elite": {"world": 0, "regional": 200000}, ...}

Pace = average of the best 5 valid laps on the real car, in % of the reference time R (lower is faster).
Rules: references/tiers.md. Prizes are designed, not live (paymentsLive=false, cash prizes need legal advice).
"""
import argparse, json, math, sys

RULES_VERSION = "0.8"
PAYMENTS_LIVE = False

# name, USD a month, pace line (% R): a pace at or under it may not enter this tier (None = top tier)
TIERS = [
    ("Amateur", 19, 110.0),
    ("Pro", 34, 103.0),
    ("Elite", 219, None),
]
# owner's infographic, 2026-12-23
PRIZES = {"Elite": {"world": 1_000_000, "regional": 100_000},
          "Pro": {"world": 150_000, "regional": 15_000},
          "Amateur": {"world": 75_000, "regional": 7_500}}
INCLUDED = {"Amateur": {"sim_h_month": 10, "qualifying_month": 1, "track_h_month": 0},
            "Pro": {"sim_h_month": None, "qualifying_month": 2, "track_h_month": 1},
            "Elite": {"sim_h_month": None, "qualifying_month": 4, "track_h_month": 8}}   # None = unlimited
MOVE_UP_ROUNDS = 2   # rounds in one season at or under the tier's pace line
SEAT_MIN_DRIVERS = 12  # a tier smaller than this has no seat race
SEAT_PLACES = 2   # last 2 of the upper tier against the first 2 of the tier below
BEST_N = 5           # qualifying pace = average of the best 5 valid laps


def prize_ladder():
    return {k: dict(v) for k, v in PRIZES.items()}


def pace_pct(best_laps_s, ref_s):
    laps = sorted(best_laps_s)[:BEST_N]
    if len(laps) < BEST_N:
        raise ValueError(f"need {BEST_N} valid laps")
    return round(100.0 * sum(laps) / len(laps) / ref_s, 1)


def allowed(pace):
    """The pace sets the lowest tier; any higher tier is allowed, a lower one is not."""
    names = [x[0] for x in TIERS]
    for i, (name, _, line) in enumerate(TIERS):
        if line is None or pace > line:
            return names[i:]
    return names[-1:]


def place(pace, current=None, beats=0, world_champion=False):
    """Returns (allowed tiers, tier for next season). beats = rounds this season at or under the current
    tier's line. A world champion of Amateur or Pro moves up one tier."""
    names = [x[0] for x in TIERS]
    ok = allowed(pace)
    if current is None:
        return ok, ok[0]
    i = names.index(current)
    if i + 1 < len(names) and (beats >= MOVE_UP_ROUNDS or world_champion):
        return ok, names[i + 1]
    return ok, current


def seat_race(upper, lower):
    """The 4 drivers of the seat race, or [] when a tier is too small. Lists are season standings, best first.
    A driver who was absent keeps no seat and is not chased: only the order in the standings counts."""
    if min(len(upper), len(lower)) < SEAT_MIN_DRIVERS:
        return []
    return list(upper[-SEAT_PLACES:]) + list(lower[:SEAT_PLACES])


def seats_after(upper, lower, finish):
    """Who drives where next season. finish = the seat race's 4 drivers in finishing order."""
    four = seat_race(upper, lower)
    if sorted(four) != sorted(finish) or not four:
        raise ValueError("finish must list the 4 seat race drivers")
    return list(upper[:-SEAT_PLACES]) + finish[:SEAT_PLACES], finish[SEAT_PLACES:] + list(lower[SEAT_PLACES:])


def funding(regions=8, pool_share=0.5):
    lad = prize_ladder()
    rows = []
    for name, usd, _ in TIERS:
        season = lad[name]["world"] + regions * lad[name]["regional"]
        per_driver = usd * 12
        need = math.ceil(season / (per_driver * pool_share))
        rows.append(dict(tier=name, usd_month=usd, world=lad[name]["world"], regional=lad[name]["regional"],
                         prizes_season=season, revenue_driver_year=per_driver, drivers_needed=need))
    return rows


def funded(escrow):
    """Which prizes may be SHOWN as money: only those fully held in escrow or under a signed sponsor contract.
    Regional prizes are per region: escrow['Elite']['regional'] counts how many regions' prizes are covered."""
    lad = prize_ladder()
    out = {}
    for name in lad:
        e = escrow.get(name, {})
        out[name] = {"world": e.get("world", 0) >= lad[name]["world"],
                     "regional_regions_covered": e.get("regional", 0) // lad[name]["regional"]}
    return out


def main(argv=None):
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("place"); p.add_argument("pace", type=float)
    p.add_argument("--current"); p.add_argument("--beats", type=int, default=0)
    p.add_argument("--world-champion", action="store_true")
    q = sub.add_parser("prizes"); q.add_argument("--regions", type=int, default=8)
    q.add_argument("--pool-share", type=float, default=0.5)
    q.add_argument("--subs", help="Amateur,Pro,Elite subscriber counts, e.g. 500,200,50: shows the gap"); q.add_argument("--json", action="store_true")
    f = sub.add_parser("funded"); f.add_argument("escrow")
    a = ap.parse_args(argv)
    if a.cmd == "place":
        ok, nxt = place(a.pace, a.current, a.beats, a.world_champion)
        print(f"pace {a.pace}% R: may enter {', '.join(ok)}; next season: {nxt}")
    elif a.cmd == "prizes":
        rows = funding(a.regions, a.pool_share)
        if a.json:
            print(json.dumps(rows, indent=1)); return
        print(f"rules {RULES_VERSION}, paymentsLive={PAYMENTS_LIVE}, {a.regions} regions, pool share {a.pool_share:.0%}")
        print(f"{'tier':8} {'$/mo':>5} {'world':>10} {'regional':>9} {'season':>10} {'$/driver/yr':>11} {'drivers':>8}")
        for r in rows:
            print(f"{r['tier']:8} {r['usd_month']:>5} {r['world']:>10,} {r['regional']:>9,} {r['prizes_season']:>10,} "
                  f"{r['revenue_driver_year']:>11,} {r['drivers_needed']:>8,}")
        print("before VAT, payment fees and refunds; prizes are designed, not live")
        if a.subs:
            n = dict(zip([x[0] for x in TIERS], map(int, a.subs.split(","))))
            need = sum(r["prizes_season"] for r in rows)
            have = sum(n[r["tier"]] * r["revenue_driver_year"] * a.pool_share for r in rows)
            print(f"prizes ${need:,.0f}, funded by {a.subs} subscribers ${have:,.0f}, missing ${need - have:,.0f}")
    else:
        print(json.dumps(funded(json.load(open(a.escrow))), indent=1))


if __name__ == "__main__":
    main()
