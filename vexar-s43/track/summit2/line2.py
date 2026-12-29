"""Draws the line of Summit 2 from corner points with radii, moves them a little until every rule holds, writes centreline.json.   python line2.py [seconds] [seed]"""
import json, math, os, sys, time
import numpy as np
H_ = os.path.dirname(os.path.abspath(__file__)); TRIES, SEED = (int(sys.argv[1]) if len(sys.argv) > 1 else 0), (int(sys.argv[2]) if len(sys.argv) > 2 else 1)
SY = 294.; BASE = [  # x, y, radius: the ground floor, then the climb and the upper floor
    (5766, 293, 782), (5764, 2376, 572), (4791, 2216, 1473), (4043, 2348, 597), (2659, 752, 624), (1778, 892, 967), (678, 613, 582), (594, 1973, 513), (1612, 1784, 1028), (2639, 1898, 772), (3611, 707, 591), (4378, 801, 1132), (5354, 600, 547), (5444, 1749, 500), (4440, 1765, 1032), (3663, 1959, 923), (3027, 2270, 828), (1585, 2306, 504), (1561, 1277, 502), (3298, 1310, 2176), (5132, 1227, 507), (5166, 2314, 529), (2882, 2201, 2200), (133, 2332, 720), (304, 294, 592)]


def path(V, step=12.):
    V = np.array(V, float); n = len(V); out = []; ok = 0.; ln = []
    for i in range(n):
        p, a, b = V[i, :2], V[i - 1, :2], V[(i + 1) % n, :2]; u, w = (a - p) / np.linalg.norm(a - p), (b - p) / np.linalg.norm(b - p); th = math.acos(np.clip(u @ w, -1, 1)); t = V[i, 2] / math.tan(th / 2); ln.append((p + u * t, p + w * t, t, u, w, th))
    for i in range(n):
        p, a, b, t, u, w, th = V[i, :2], *ln[i][:2], *ln[i][2:]; bis = (u + w) / np.linalg.norm(u + w); c = p + bis * V[i, 2] / math.sin(th / 2); a0, a1 = math.atan2(*(a - c)[::-1]), math.atan2(*(b - c)[::-1]); d = (a1 - a0 + math.pi) % (2 * math.pi) - math.pi; m = max(2, int(abs(d) * V[i, 2] / step)); out.append(np.c_[c[0] + V[i, 2] * np.cos(a0 + d * np.arange(m) / m), c[1] + V[i, 2] * np.sin(a0 + d * np.arange(m) / m)])
        e = ln[(i + 1) % n][0]; L = np.linalg.norm(e - b); room_ = np.linalg.norm(V[(i + 1) % n, :2] - p) - t - ln[(i + 1) % n][2]; ok += max(0, -room_); q = max(1, int(L / step)); out.append(b + (e - b) * (np.arange(q) / q)[:, None])
    return np.concatenate(out), ok


def make(V, P):
    p, over = path(V); s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(np.r_[p, p[:1]], axis=0), axis=1))]; lap = float(s[-1]); n = 1000; u = np.arange(n) * lap / n; q = np.c_[np.interp(u, s, np.r_[p[:, 0], p[0, 0]]), np.interp(u, s, np.r_[p[:, 1], p[0, 1]])]
    i = int(np.argmin(np.where(np.abs(q[:, 1] - V[-1][1]) < 90, np.abs(q[:, 0] - 1000), 1e9))); q = np.roll(q, -i, 0); at = lambda x, y, lo=0, hi=1: float(u[int(np.argmin(np.where((u >= lo * lap) & (u <= hi * lap), np.hypot(q[:, 0] - x, q[:, 1] - y), 1e9)))])
    c0 = at(1500, 1820, .3, .5) + P[0]; c1 = c0 + P[1]; h0 = at(2420, 780, .2, .4); d1 = lap - P[2]; d0 = d1 - P[3]; e0 = at(1900, 1290, .55, .8) + P[4]; e1 = e0 + P[5]; r0, r1, r2, r3, r4, r5 = at(4900, 2150, .15, .3), at(2450, 1800, .3, .5), at(3150, 2200, .5, .66), at(2650, 1290, .6, .8), at(3300, 2250, .78, 1), at(330, 700, .85, 1)
    return dict(name="Summit 2, proposal: three floors, three rally stages, no tunnel, no spiral", lap=lap, start_y=V[-1][1], pts=q.round(1).tolist(), prof=[[h0, h0 + 740, 36], [h0 + 740, h0 + 1480, 0], [c0, c1, 130], [e0, e1, 260], [d0, d1, 0]], rally=[[r0, r1], [r2, r3], [r4, r5]]), over


import track_plan as T
def score(J, over):
    C, k, seg, s, lap, Z, tag, R, hw, ral = T.plan(J); i = np.arange(0, len(C), 10); Q, S, H, W = C[i], s[i], Z[i], hw[i]; D = np.hypot(*(Q[:, None] - Q[None]).transpose(2, 0, 1)); d = np.abs(S[:, None] - S[None]); d = np.minimum(d, lap - d); dz = np.abs(H[:, None] - H[None]); gap = D - W[:, None] - W[None]; far = d > 700
    side = float(np.where(far & (dz < 72), gap, 1e9).min()); edge = float((np.minimum(C, [6000, 2500] - C).min(1) - hw).min()); Rm = float(1 / np.abs(k).max()); rp = tag == "ramp"; Rr = float(1 / np.abs(k[rp]).max()); slope = max(100 * r[4] / (1 - 137 / (1 / np.abs(k[(s >= r[0]) & (s <= r[1])]).max())) for r in R)
    ov = float((far & (D < W[:, None] + W[None])).any(1).mean()); ntop = float((far & (dz >= 72) & (gap < 60)).any(1).mean()); bad = dict(ov=ov * 28 + ntop * 3, side=max(0, 55 - side) / 20, edge=max(0, 46 - edge) / 10, R=max(0, 482 - Rm) / 10, Rramp=max(0, 540 - Rr) / 10, slope=max(0, slope - 11.) * 2, over=over / 5); return sum(bad.values()) + abs(lap - 35000) / 1500 - float((np.abs(k) * seg).sum()) * .2, dict(turn=math.degrees(float((np.abs(k) * seg).sum())), ov=100 * ov, side=side, edge=edge, R=Rm, Rramp=Rr, slope=slope, over=over, lap=lap)


if __name__ == "__main__":
    P = [88., 2418., 385., 3785., 118., 1938.]; rng = np.random.default_rng(SEED); V = [list(v) for v in BASE]; b, inf = score(*make(V, P)); print({k: round(v, 1) for k, v in inf.items()})
    t0 = time.time()
    while time.time() - t0 < TRIES:
        V2 = np.array(V, float); m = rng.random(len(V2)) < .12; sg = 14 * (1 - (time.time() - t0) / TRIES) + 3; V2[m] += rng.normal(0, sg, (m.sum(), 3)); V2[:, 2] = np.clip(V2[:, 2], 500, 2200); V2[-1, 1] = SY; P2 = list(np.array(P) + rng.normal(0, 40, 6) * (rng.random(6) < .3)); P2[2] = max(P2[2], 60)
        try: c, i2 = score(*make(V2.tolist(), P2))
        except Exception: continue
        if c < b: b, V, P, inf = c, V2.tolist(), P2, i2
    J, _ = make(V, P); J["corners"] = np.round(V).tolist(); json.dump(J, open(os.environ.get("OUT", os.path.join(H_, "centreline.json")), "w")); print(round(b, 3), {k: round(v, 1) for k, v in inf.items()}, [round(p) for p in P]); print(np.round(V).astype(int).tolist())
