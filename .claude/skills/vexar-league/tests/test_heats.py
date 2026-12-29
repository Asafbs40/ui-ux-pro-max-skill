import os, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "scripts"))
from heats import allocate, schedule


def drv(n, lat=lambda i: 30 + i, team=lambda i: None):
    return [{"id": f"d{i}", "latency_ms": lat(i), "qual_ms": 14000 + i * 10, "team": team(i)} for i in range(n)]


class T(unittest.TestCase):
    def test_ramp_up_heats_of_four(self):
        a = allocate({"drivers": drv(10), "max_cars": 4})
        self.assertEqual(sorted(len(h["cars"]) for h in a["heats"]), [3, 3, 4])

    def test_max_six_and_snake(self):
        a = allocate({"drivers": drv(10)})
        self.assertEqual([len(h["cars"]) for h in a["heats"]], [5, 5])
        self.assertEqual(a["heats"][0]["cars"][0]["driver"], "d0")
        self.assertEqual(a["heats"][1]["cars"][0]["driver"], "d1")

    def test_ineligible(self):
        a = allocate({"drivers": drv(4, lat=lambda i: 70 if i == 2 else 30)})
        self.assertEqual(a["not_eligible"], ["d2"])

    def test_latency_band(self):
        a = allocate({"drivers": drv(12, lat=lambda i: 20 if i % 2 else 55)})
        self.assertTrue(all(h["band_ok"] for h in a["heats"]))

    def test_teammates_split(self):
        a = allocate({"drivers": drv(12, team=lambda i: "A" if i in (0, 1) else None)})
        for h in a["heats"]:
            self.assertLessEqual(sum(1 for c in h["cars"] if c["driver"] in ("d0", "d1")), 1)

    def test_channels_unique(self):
        for h in allocate({"drivers": drv(6)})["heats"]:
            self.assertEqual(len({c["channel"] for c in h["cars"]}), len(h["cars"]))

    def test_grid_follows_qualifying(self):
        for h in allocate({"drivers": drv(12, lat=lambda i: 20 if i % 2 else 55)})["heats"]:
            ids = [int(c["driver"][1:]) for c in h["cars"]]
            self.assertEqual(ids, sorted(ids))

    def test_schedule(self):
        rows = schedule({"start": "10:00", "drivers": drv(10)}, 2)
        self.assertEqual(rows[0][0], "10:00"); self.assertEqual(rows[-1][1], "Results + standings")


if __name__ == "__main__":
    unittest.main()
