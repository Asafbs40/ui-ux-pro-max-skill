import os, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "scripts"))
from progress import licence, weekly, wildcard

R = 14000


def lap(d, t, ts=0, ping=40, reset=False, cut=False, plan="free", s=None):
    return {"driver": d, "time_ms": t, "sectors": s or [t // 3, t // 3, t - 2 * (t // 3)], "ping_max": ping,
            "reset": reset, "cut": cut, "ts": ts, "plan": plan}


class T(unittest.TestCase):
    def test_rookie_to_bronze(self):
        self.assertEqual(licence([lap("a", 16000)] * 9, R)["licence"], "Rookie")
        self.assertEqual(licence([lap("a", 16000)] * 10, R)["licence"], "Bronze")

    def test_high_ping_not_counted(self):
        r = licence([lap("a", 14000, ping=75)] * 40, R)
        self.assertEqual((r["licence"], r["valid"]), ("Rookie", 0))

    def test_clean_rate_gate(self):
        laps = [lap("a", 15000)] * 30 + [lap("a", 15000, reset=True)] * 20   # 60% clean
        self.assertEqual(licence(laps, R)["licence"], "Bronze")
        self.assertEqual(licence([lap("a", 15000)] * 30, R)["licence"], "Silver")

    def test_next_step(self):
        n = licence([lap("a", 16000)] * 12, R)["next"]
        self.assertEqual((n["licence"], n["clean_laps"]), ("Silver", 18))

    def test_weekly_and_owners(self):
        laps = [lap("a", 14500, 1, s=[4700, 5000, 4800]), lap("b", 14400, 2, s=[4900, 4700, 4800]),
                lap("c", 14000, 3, cut=True)]
        rank, own = weekly(laps)
        self.assertEqual([l["driver"] for l in rank], ["b", "a"])
        self.assertEqual([o["driver"] for o in own], ["a", "b", "a"])

    def test_wildcard_free_silver_only(self):
        laps = [lap("racer", 14000, 1, plan="racer"), lap("rook", 14100, 2), lap("silv", 14200, 3)]
        self.assertEqual(wildcard(laps, {"rook": "Rookie", "silv": "Silver", "racer": "Pro"}), "silv")


if __name__ == "__main__":
    unittest.main()
