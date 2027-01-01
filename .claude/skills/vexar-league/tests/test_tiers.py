#!/usr/bin/env python3
"""Tests for scripts/tiers.py (rules: references/tiers.md)."""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "scripts"))
import tiers as t


def test_ladder():
    lad = t.prize_ladder()
    assert lad["Elite"] == {"world": 1_000_000, "regional": 100_000}
    assert lad["Pro"] == {"world": 150_000, "regional": 15_000}
    assert lad["Amateur"] == {"world": 75_000, "regional": 7_500}


def test_choose_up_not_down():
    assert t.allowed(115.0) == ["Amateur", "Pro", "Elite"]
    assert t.allowed(108.1) == ["Pro", "Elite"]            # the infographic's example
    assert t.allowed(110.0) == ["Pro", "Elite"]            # on the line counts as faster
    assert t.allowed(102.0) == ["Elite"]


def test_pace_best_five():
    assert t.pace_pct([23.9] * 5 + [30.0], 22.1) == 108.1
    try:
        t.pace_pct([23.0] * 4, 22.1); assert False
    except ValueError:
        pass


def test_move_up():
    assert t.place(109.0, "Amateur", beats=1)[1] == "Amateur"
    assert t.place(109.0, "Amateur", beats=2)[1] == "Pro"
    assert t.place(115.0, "Amateur", world_champion=True)[1] == "Pro"
    assert t.place(101.0, "Pro", world_champion=True)[1] == "Elite"
    assert t.place(101.0, "Elite", beats=5, world_champion=True)[1] == "Elite"


def test_seat_race():
    up, low = [f"u{i}" for i in range(12)], [f"l{i}" for i in range(12)]
    assert t.seat_race(up, low) == ["u10", "u11", "l0", "l1"]
    assert t.seat_race(up[:11], low) == []
    a, b = t.seats_after(up, low, ["l0", "u11", "l1", "u10"])
    assert a[-2:] == ["l0", "u11"] and b[:2] == ["l1", "u10"] and len(a) == len(b) == 12
    try:
        t.seats_after(up, low, ["u0", "u11", "l1", "l0"]); assert False
    except ValueError:
        pass


def test_funding_matches_infographic():
    rows = {r["tier"]: r for r in t.funding(8, 0.5)}
    assert [rows[k]["prizes_season"] for k in ("Amateur", "Pro", "Elite")] == [135_000, 270_000, 1_800_000]
    assert [rows[k]["drivers_needed"] for k in ("Amateur", "Pro", "Elite")] == [1185, 1324, 1370]
    have = 500 * 228 * 0.5 + 200 * 408 * 0.5 + 50 * 2628 * 0.5
    assert have == 163_500 and 2_205_000 - have == 2_041_500


def test_funded_only_when_fully_covered():
    f = t.funded({"Elite": {"world": 999_999, "regional": 250_000}, "Amateur": {"world": 75_000}})
    assert f["Elite"]["world"] is False and f["Elite"]["regional_regions_covered"] == 2
    assert f["Amateur"]["world"] is True and f["Pro"]["world"] is False


def test_payments_off():
    assert t.PAYMENTS_LIVE is False


if __name__ == "__main__":
    for k, v in list(globals().items()):
        if k.startswith("test_"):
            v()
    print("test_tiers: ok")
