"""VEXAR speed-cap model: lap time, rollover margin and latency blind distance per speed class.

Point-mass lap on the VEXAR Circuit centre line (track/track_plan.py): v(s) = min(cap, sqrt(mu*g*R)),
forward pass with the traction-limited acceleration, backward pass with braking. The car numbers
come from the S-43 v2 CAD (track, wheelbase, CG with the V2 GT-R or SB01 shell). Everything marked
"assumed" has to be measured on the first cars (tyre mu, acceleration, braking, top speed).

    python speed_model.py
"""
import sys, os, math
import numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "..", "track"))
import track_plan as T

G = 9.81
WB = 0.0615                 # m
HALF_TRACK = 0.0165         # front (narrower axle) m
CG_H = 0.0116               # m, chassis ~42.8 g @ 10.3 + shell (PA12): V2 12.1 g @ 15.9 -> 11.5, SB01 7.7 g @ 18.5 -> 11.5; 11.6 kept as margin
MU = 0.9                    # assumed: hard TPU tyre on the printed vinyl mat
ACC = 3.0                   # m/s^2 assumed (8520 + 20:1 worm, 46 g)
DEC = 4.0                   # m/s^2 assumed (motor brake on the rear axle)
LAT_P50, LAT_P95 = 0.115, 0.161   # s, measured glass-to-glass (firmware/LATENCY_LOG.md)
A_ROLL = G * HALF_TRACK / CG_H    # static rollover threshold (rigid car)


def lap(cap, mu=MU):
    C = np.asarray(T.C, float) / 1000.0
    ds = np.linalg.norm(np.diff(np.vstack([C, C[:1]]), axis=0), axis=1)
    R = np.asarray(T.R, float) / 1000.0
    v = np.minimum(cap, np.sqrt(mu * G * R))
    n = len(v)
    for _ in range(2):                                  # wrap twice so the loop closes
        for i in range(n):
            j = (i + 1) % n
            v[j] = min(v[j], math.sqrt(v[i] ** 2 + 2 * ACC * ds[i]))
        for i in range(n - 1, -1, -1):
            j = (i + 1) % n
            v[i] = min(v[i], math.sqrt(v[j] ** 2 + 2 * DEC * ds[i]))
    t = float(np.sum(ds / np.maximum((v + np.roll(v, -1)) / 2, 1e-3)))
    return t, float(np.sum(ds)), v


if __name__ == "__main__":
    print(f"rollover threshold {A_ROLL / G:.2f} g (static); tyre mu {MU} -> the car slides first if mu < {A_ROLL / G:.2f}")
    print(f"{'cap m/s':>8} {'scale km/h':>10} {'lap s':>6} {'full-cap %':>10} {'blind p95 mm':>12} {'stop mm':>8} {'safe lock deg':>13}")
    for cap in (0.8, 1.0, 1.2, 1.4, 1.6, 1.8, 2.2):
        t, L, v = lap(cap)
        share = float(np.mean(v >= cap - 1e-6)) * 100
        blind = cap * LAT_P95 * 1000
        stop = blind + cap ** 2 / (2 * DEC) * 1000
        a_safe = 0.85 * min(MU * G, A_ROLL)
        lock = min(25.0, math.degrees(math.atan(a_safe * WB / cap ** 2)))
        print(f"{cap:8.1f} {cap * 3.6 * 43:10.0f} {t:6.2f} {share:10.0f} {blind:12.0f} {stop:8.0f} {lock:13.1f}")
