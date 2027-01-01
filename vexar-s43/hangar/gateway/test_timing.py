"""Laps from crossings, without a network. Run: python test_timing.py"""
import random
from timing import CarClock, LapCounter, close_calls

random.seed(4)


def synced(off, ppm=20e-6, seconds=100, t0=1000.0):
    c = CarClock()
    for k in range(int(seconds * 4)):
        t = t0 + k / 4
        up, down = 0.001 + random.expovariate(900), 0.001 + random.expovariate(900)   # 1 ms + a random wait each way
        c.sample(t, t + up + down, (t + up) * (1 + ppm) + off)
    return c, t0 + seconds


def us(t, off, ppm=20e-6):
    return int((t * (1 + ppm) + off) * 1e6)


c, now = synced(-777.7)
l = LapCounter("001", 20)
put = lambda t, cid, boot=7, w=8000, rev=False: l.crossing(c, boot, cid, us(t, -777.7) - (w // 2 if w < 200000 else 0), w, rev)
assert put(now, 1) is None                                     # the first crossing starts lap 1
assert put(now, 1) is None and l.ignored["repeat"] == 1        # the same crossing, sent again
assert put(now + 5, 2) is None and l.ignored["too_soon"] == 1  # turned round on the line
assert put(now + 29, 3, rev=True) is None and l.ignored["reverse"] == 1
lap = put(now + 31, 4)
assert lap["lap"] == 1 and abs(lap["lap_ms"] - 31000) < 0.1, lap       # the 20 ppm crystal (0.62 ms) is corrected
assert abs(lap["at_ms"] - (now + 31) * 1000) < 1.5, lap
assert lap["source"] == "gateway" and lap["clock_error_ms"] < 3
a, b = put(now + 62, 5, w=4000), None                          # half the light: the middle of the pulse does not move
assert abs(a["lap_ms"] - 31000) < 0.1, a
assert put(now + 93, 1, boot=9) is None and l.ignored["restart"] == 1  # power lost: no time for that lap
assert put(now + 124, 2, boot=9)["lap"] == 3

c2, _ = synced(55.5)
m = LapCounter("002", 20)
m.crossing(c2, 1, 1, us(now, 55.5), 0, False)
other = m.crossing(c2, 1, 2, us(now + 31.002, 55.5), 0, False)
assert close_calls([lap, other])[0]["cars"] == ["001", "002"]          # 2 ms apart: the camera decides
far = dict(other, at_ms=lap["at_ms"] + 40)
assert close_calls([lap, far]) == []
fresh = CarClock()
n = LapCounter("003", 20)
n.crossing(fresh, 1, 1, 0, 0, False)
assert n.crossing(fresh, 1, 2, 31_000_000, 0, False)["at_ms"] is None  # no clock yet: a lap time, but no place at the line
print("test_timing: all passed")
