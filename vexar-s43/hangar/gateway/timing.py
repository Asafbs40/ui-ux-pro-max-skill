"""Lap timing in the gateway: car clocks, crossings, laps. No network code here, so it can be tested alone.

Every car stamps its crossing with its own clock. Two things follow:
  * the lap time of one car is the difference of two stamps of the SAME clock. It needs no sync between cars.
  * the order at the line needs all cars on one clock. CarClock finds the offset: of the pings of the last WINDOW_S it
    trusts the fastest ones, because only a slow ping can hide an unequal way there and back.
Both edges of the light are used: the middle of the pulse does not move when one sensor is a little more sensitive.
"""
WINDOW_S = 10.0               # a 20 ppm crystal moves 0.2 ms in this time
LONG_PULSE_S = 0.2            # a car standing in the light: only its entry says anything
CLOSE_MS = 5.0                # closer than this at the line: the camera over the line decides (TIMING.md)


class CarClock:
    def __init__(self):
        self.s = []           # (gateway time, round trip, car - gateway), seconds
        self.hist = []        # (gateway time, offset) every 10 s, for the crystal's rate

    def sample(self, sent, now, car_s):
        rtt = now - sent
        if not 0 <= rtt < 0.25:
            return
        off = car_s - (sent + now) / 2
        if self.s and abs(off - self.s[-1][2]) > 0.3:      # the car restarted: a new clock
            self.s, self.hist = [], []
        self.s = [x for x in self.s if now - x[0] < WINDOW_S] + [(now, rtt, off)]
        if not self.hist or now - self.hist[-1][0] >= 10:
            if len(self.s) >= 8:
                self.hist = self.hist[-60:] + [(now, self.offset())]

    def _best(self):
        lo = min(x[1] for x in self.s)
        return [x for x in self.s if x[1] <= lo * 1.25 + 0.0001]

    def offset(self):
        b = self._best()
        return sum(x[2] for x in b) / len(b)

    def rate(self):
        """Car seconds per gateway second, once there is a minute to measure it on."""
        if len(self.hist) < 2 or self.hist[-1][0] - self.hist[0][0] < 60:
            return 1.0
        a, b = self.hist[0], self.hist[-1]
        r = (b[1] - a[1]) / (b[0] - a[0])
        return 1.0 + max(-1e-4, min(1e-4, r))

    def ready(self):
        return len(self.s) >= 4

    def to_gateway(self, car_s):
        return car_s - self.offset()

    def error_ms(self):
        """The most the offset can be wrong: half the fastest round trip."""
        return round(min(x[1] for x in self.s) * 500, 3) if self.s else None


class LapCounter:
    def __init__(self, car, min_lap_s):
        self.car, self.min_lap_s = car, min_lap_s
        self.seen = []
        self.reset()

    def reset(self):
        self.last = None                                     # (boot, car time) of the last accepted crossing
        self.laps = []
        self.ignored = {"repeat": 0, "reverse": 0, "too_soon": 0, "restart": 0}

    def crossing(self, clock, boot, cid, t0_us, width_us, reverse):
        """A crossing from the car. Returns a lap, or None (first crossing, repeat, reverse, too soon)."""
        if (boot, cid) in self.seen:                         # the car repeats until it hears the confirmation
            self.ignored["repeat"] += 1
            return None
        self.seen = self.seen[-63:] + [(boot, cid)]
        w = width_us / 1e6
        t = t0_us / 1e6 + (w / 2 if w < LONG_PULSE_S else 0)
        if reverse:
            self.ignored["reverse"] += 1
            return None
        if self.last and self.last[0] != boot:               # the car lost power in the lap: that lap has no time
            self.ignored["restart"] += 1
            self.last = None
        prev = self.last
        if prev and t - prev[1] < self.min_lap_s:            # nobody can drive a lap this fast: turned round on the line
            self.ignored["too_soon"] += 1
            return None
        self.last = (boot, t)
        if prev is None:
            return None
        lap = {"car": self.car, "lap": len(self.laps) + 1, "lap_ms": round((t - prev[1]) / clock.rate() * 1000, 2),
               "at_ms": round(clock.to_gateway(t) * 1000, 2) if clock.ready() else None,
               "clock_error_ms": clock.error_ms(), "source": "gateway"}
        self.laps.append(lap)
        return lap


def close_calls(laps):
    """Pairs that ended the same lap closer than the clocks can tell apart: a person looks at the picture."""
    out = []
    by = [x for x in laps if x["at_ms"] is not None]
    for i, a in enumerate(by):
        for b in by[i + 1:]:
            gap = abs(a["at_ms"] - b["at_ms"])
            if a["lap"] == b["lap"] and a["car"] != b["car"]:
                limit = max(CLOSE_MS, (a["clock_error_ms"] or 0) + (b["clock_error_ms"] or 0))
                if gap < limit:
                    out.append({"lap": a["lap"], "cars": sorted((a["car"], b["car"])), "gap_ms": round(gap, 2)})
    return out
