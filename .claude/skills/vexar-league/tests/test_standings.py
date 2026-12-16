import os, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "scripts"))
from standings import standings, event_points, elo, team_standings


def fa(*rows):
    return [dict(driver=d, pos=i + 1, status=s, **({"fastest": True} if f else {})) for i, (d, s, f) in enumerate(rows)]


class T(unittest.TestCase):
    def test_points_bonus(self):
        ev = {"pole": "a", "final_a": fa(("a", "fin", False), ("b", "fin", True), ("c", "dnf", False))}
        p, _ = event_points(ev)
        self.assertEqual(p, {"a": 26, "b": 19, "c": 0})

    def test_dsq_loses_pole(self):
        p, _ = event_points({"pole": "a", "final_a": fa(("b", "fin", False), ("a", "dsq", False))})
        self.assertEqual(p["a"], 0)

    def test_tiebreak_wins(self):
        evs = [{"final_a": fa(("a", "fin", False), ("b", "fin", False))},
               {"final_a": fa(("b", "fin", False), ("a", "fin", False))},
               {"final_b": [{"driver": "a", "pos": 6, "status": "fin"}], "final_a": fa(("x", "fin", False), ("y", "fin", False), ("z", "fin", False), ("w", "fin", False), ("v", "fin", False), ("b", "fin", False))}]
        rows = standings({"events": evs})
        pts = {r["driver"]: r["points"] for r in rows}
        self.assertEqual(pts["a"], 44); self.assertEqual(pts["b"], 51)

    def test_drop_worst(self):
        evs = [{"final_a": fa(("a", "fin", False))} for _ in range(5)] + [{"final_a": fa(("b", "fin", False))}]
        rows = standings({"events": evs})
        self.assertEqual({r["driver"]: r["points"] for r in rows}["a"], 125)

    def test_team_best_two(self):
        ev = {"final_a": fa(("a", "fin", False), ("b", "fin", False), ("c", "fin", False))}
        rows = standings({"events": [ev]})
        t = team_standings(rows, {"a": "T", "b": "T", "c": "T"})
        self.assertEqual(t, [{"team": "T", "points": 43}])

    def test_elo_zero_sum(self):
        r = elo(["a", "b", "c"], {})
        self.assertAlmostEqual(sum(r.values()), 3600.0, places=6)
        self.assertGreater(r["a"], r["b"]); self.assertGreater(r["b"], r["c"])


if __name__ == "__main__":
    unittest.main()
