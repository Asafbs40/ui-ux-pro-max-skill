import os, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "scripts"))
from slots import allocate, race_eligible, slots

U = [{"id": "r", "plan": "racer", "age": 30}, {"id": "f", "plan": "free", "age": 25},
     {"id": "kid", "plan": "free", "age": 12}, {"id": "kid2", "plan": "free", "age": 12, "guardian_consent": True}]


class T(unittest.TestCase):
    def test_grid(self):
        self.assertEqual(len(slots("16:00", "17:00", ["C1", "C2"])), 14)   # 16:00..16:48 every 8 min x 2 cars

    def test_free_cannot_book(self):
        r = allocate({"open": "16:00", "close": "17:00", "cars": ["C1"], "users": U, "bookings": [{"user": "f", "car": "C1", "at": "16:00"}]})
        self.assertEqual(r["rejected"][0]["why"], "booking needs a paid plan")

    def test_booking_beats_standby(self):
        r = allocate({"open": "16:00", "close": "16:10", "cars": ["C1"], "users": U,
                      "bookings": [{"user": "r", "car": "C1", "at": "16:00"}], "standby": [{"user": "f", "arrived": "15:59"}]})
        self.assertEqual(r["slots"][0]["user"], "r"); self.assertEqual(r["rejected"][0]["why"], "no open slot left today")

    def test_free_cap(self):
        r = allocate({"open": "16:00", "close": "18:00", "cars": ["C1"], "users": U,
                      "standby": [{"user": "f", "arrived": "16:00"}] * 3})
        self.assertEqual(r["sessions"]["f"], 2); self.assertEqual(r["rejected"][0]["why"], "daily cap reached")

    def test_minor_consent(self):
        r = allocate({"open": "16:00", "close": "17:00", "cars": ["C1"], "users": U,
                      "standby": [{"user": "kid", "arrived": "16:00"}, {"user": "kid2", "arrived": "16:00"}]})
        self.assertEqual(r["sessions"]["kid"], 0); self.assertEqual(r["sessions"]["kid2"], 1)

    def test_race_gate(self):
        self.assertFalse(race_eligible(U[1])[0])
        self.assertTrue(race_eligible(U[0])[0])
        self.assertEqual(race_eligible(U[0], cash_prize=True)[1], "cash prizes pending legal review")
        self.assertEqual(race_eligible({"plan": "racer", "age": 16, "guardian_consent": True}, True, True)[1], "cash-prize races are 18+")

    def test_tier_caps_and_horizon(self):
        users = [{"id": "e", "plan": "elite", "age": 30}, {"id": "a", "plan": "amateur", "age": 30}]
        r = allocate({"open": "16:00", "close": "17:00", "cars": ["C1"], "users": users,
                      "bookings": [{"user": "e", "car": "C1", "at": "16:00", "hours_ahead": 20},
                                   {"user": "a", "car": "C1", "at": "16:08", "hours_ahead": 30}]})
        self.assertEqual(r["slots"][0]["user"], "e")
        self.assertEqual(r["rejected"][0]["why"], "booked too far ahead for this plan")

    def test_own_tier_only(self):
        self.assertEqual(race_eligible({"plan": "pro", "age": 30}, tier="Elite"), (False, "a driver races only their own tier"))
        self.assertEqual(race_eligible({"plan": "elite", "age": 30}, tier="Elite"), (True, ""))


if __name__ == "__main__":
    unittest.main()
