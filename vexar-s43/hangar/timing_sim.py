"""Infra-red car ID at the line, by Monte Carlo: how often is a car read, and how exact is the time?
Each car sends a 6 ms frame again and again with a random pause. A receiver above the line sees a patch of road.
Two frames that overlap in one receiver are both lost. python timing_sim.py [runs]"""
import sys, numpy as np
N = int(sys.argv[1]) if len(sys.argv) > 1 else 40000; R = np.random.default_rng(43)
FRAME, PAUSE = 6.0, (4.0, 14.0)                       # ms
def frames(t0, t1):
    """start times of whole frames inside t0..t1"""
    t, out = t0 - R.uniform(0, FRAME + PAUSE[1]), []
    while t < t1:
        if t >= t0 and t + FRAME <= t1: out.append(t)
        elif t + FRAME > t0: out.append(None if t + FRAME > t1 else t if t >= t0 else None)
        t += FRAME + R.uniform(*PAUSE)
    return [x for x in out if x is not None]
def run(speed, patch, rival=None):
    """speed mm/s, patch mm. rival: None, or the largest distance in mm to a car under the same receiver"""
    seen, err, w = 0, [], patch / speed * 1000
    for _ in range(N):
        a = frames(-w / 2, w / 2)
        if rival is not None:
            d = R.uniform(-rival, rival) / speed * 1000; b = frames(d - w / 2, d + w / 2); a = [x for x in a if all(abs(x - y) >= FRAME for y in b)]
        if a: seen += 1; err.append((a[0] + a[-1] + FRAME) / 2)
    e = np.abs(err); return seen / N * 100, np.median(e), np.percentile(e, 95)
if __name__ == "__main__":
    print("speed  patch  rival under the same receiver | read %   error median / 95 % (ms)")
    for v, p, r in [(1250, 60, None), (1250, 100, None), (1250, 100, 40), (1250, 150, None), (1250, 150, 40), (2300, 150, None), (2300, 150, 40)]:
        s, m, q = run(v, p, r); print(f"{v:5} {p:6}  {'alone' if r is None else 'within %d mm' % r:>14} | {s:6.2f}   {m:.1f} / {q:.1f}")
