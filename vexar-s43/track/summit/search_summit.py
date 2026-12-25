"""How the lap of "VEXAR Summit" (6.0 x 2.5 m, three floors, a mountain in the middle) was found. Hand sketches -> optimiser: keep the corners of the
sketch, but no corner tighter than KMAX, lanes apart, inside the table, gentle bends on the ramps, a true circle round the mountain.
Run: python search_summit.py <outdir>     (numpy, scipy, autograd; ~1 min on 4 cores) -> <outdir>/cNN.json + sheet.png"""
import autograd.numpy as np, numpy as onp, json, math, os, sys
from autograd import value_and_grad
from scipy.optimize import minimize
from multiprocessing import Pool
os.environ.setdefault("OMP_NUM_THREADS", "1")
BX, BY, N, TW, GAP, H = 6000., 2500., 400, 320., 62., 260.
SM = float(os.environ.get("SM", 1.0))         # weight of smooth steering
X0, Y0 = 650., 372.                             # the start straight: from (X0, Y0) running +X; one row of 8 cars, then a funnel
# sketches: centreline points in driving order, the first four are the pinned start straight. MC, MR: the mountain and the ring road round it.
# tun = points inside the rock tunnel (straight through the mountain), ring = first and last point on the ring, hs = [(point where the ramp begins, height it goes to, grade)]
MC, MR = (3000., 1250.), 625.
S4 = [(650, 372), (1300, 372), (1950, 372), (2500, 372)]
def ring(a0, a1, n): return [(MC[0] + MR * math.cos(math.radians(a)), MC[1] + MR * math.sin(math.radians(a))) for a in onp.linspace(a0, a1, n)]
def sk(ground, tunnel, desert, back, mid, up, upper, down, ring_=(95, 625, 10)):
    p = S4 + ground; t0 = len(p); p = p + tunnel; t1 = len(p) - 1; p = p + desert; u0 = len(p); p = p + back + mid; r0 = len(p); p = p + ring(*ring_); r1 = len(p) - 1; p = p + upper; d0 = len(p); p = p + down
    return dict(p=p, tun=(t0, t1), ring=(r0, r1), hs=[(u0, 130, .085), (r0 + up, 260, .085), (d0, 0, .075)])
TN_ = [(3450, 1250), (3000, 1250), (2550, 1250)]
SK = {
 "A": sk([(3300,330),(4000,300),(4800,280),(5450,380),(5760,800),(5550,1250),(5050,1300),(4650,950),(4200,950)], TN_, [(1950,1230),(1500,1000),(1000,1000),(680,1350),(850,1800),(1350,1850),(1800,2150)], [(2300,2280),(3000,2290),(3700,2290)],
         [(4400,2280),(5000,2200),(5300,1800),(5650,1450),(5600,950),(5100,800),(4700,1150),(4500,1650),(4000,1880),(3500,1890)], 4, [(3700,560),(4200,450),(4700,700),(5200,500),(5700,800),(5650,1400),(5700,1950),(5200,2280),(4500,2200),(3900,2290)], [(3100,2290),(2400,2250),(1700,2290),(1000,2290),(400,2050),(230,1500),(300,900)]),
 "B": sk([(3300,330),(4000,300),(4700,450),(5250,300),(5700,650),(5600,1200),(5100,1500),(4600,1450),(4200,1250)], TN_, [(1900,1300),(1450,1600),(1000,1450),(950,1050),(550,1100),(600,1700),(1100,2000),(1700,1950)], [(2300,2250),(3000,2290),(3700,2290)],
         [(4400,2280),(5000,2280),(5600,2150),(5750,1600),(5500,1150),(5000,1150),(4800,1600),(4400,1850),(3900,1700),(3500,1850)], 4, [(3700,600),(4200,700),(4600,400),(5200,300),(5700,650),(5500,1200),(5250,1650),(5600,2050),(5100,2290),(4300,2290)], [(3300,2290),(2500,2290),(1800,2100),(1100,2290),(450,2100),(230,1500),(300,900)]),
 "C": sk([(3300,330),(4100,300),(4900,280),(5600,350),(5780,900),(5700,1500),(5250,1750),(4950,1350),(4950,900),(4500,800),(4200,1150)], TN_, [(1950,1250),(1600,1550),(1150,1650),(950,1250),(600,1000),(550,1500),(700,1950),(1250,2050),(1800,2050)], [(2300,2270),(3000,2290),(3700,2290)],
         [(4400,2280),(5100,2290),(5700,2100),(5750,1500),(5400,1100),(4900,1250),(4900,1750),(4400,1950),(3900,1750),(3500,1850)], 4, [(3700,560),(4250,500),(4700,800),(5200,650),(5600,350),(5780,900),(5400,1400),(5500,1950),(5000,2290),(4300,2200)], [(3300,2290),(2500,2290),(1800,2290),(1000,2290),(420,2100),(230,1500),(300,900)]),
 # fewer, bigger bends: every floor turns one way round the city, and the middle floor swings straight into the ring road (1.7 turns)
 "D": sk([(3300,340),(4100,330),(4900,330),(5500,560),(5720,1050),(5450,1530),(4900,1640),(4250,1420)], TN_, [(1950,1180),(1450,1000),(950,1050),(640,1500),(850,2000),(1400,2230)], [(1900,2290),(2700,2290),(3500,2290)],
         [(4300,2280),(5050,2230),(5600,1850),(5750,1250),(5450,680),(4850,450),(4200,620),(3760,980)], 4, [(3700,560),(4300,480),(4900,320),(5500,480),(5770,1000),(5700,1600),(5350,2100),(4700,2280),(3900,2290)], [(3100,2290),(2400,2280),(1700,2290),(1000,2280),(420,2020),(230,1450),(300,850)], (10, 625, 11))}
smooth = lambda x: onp.clip(x, 0, 1) ** 2 * (3 - 2 * onp.clip(x, 0, 1))
def halfw(s, L):
    """Half width along the lap, s = 0 at X0: opens to 640 mm for the start row, funnels back to 320 mm before corner 1."""
    q = (s + 300) % L - 300; return TW / 2 * (1 + smooth((q + 250) / 500) * (1 - smooth((q - 500) / 1500)))


def spline(p):
    from scipy.interpolate import CubicSpline
    p = onp.array(p, float); q = onp.r_[p, p[:1]]; u = onp.r_[0, onp.cumsum(onp.linalg.norm(onp.diff(q, axis=0), axis=1) ** .5)]; c = CubicSpline(u, q, bc_type="periodic")
    v = onp.linspace(0, u[-1], 4001); z = c(v); s = onp.r_[0, onp.cumsum(onp.linalg.norm(onp.diff(z, axis=0), axis=1))]; t = onp.arange(N) * s[-1] / N
    at = onp.interp(u, v, s)
    return onp.c_[onp.interp(t, s, z[:, 0]), onp.interp(t, s, z[:, 1])], s[-1], at


def solve(a):
    name, kmax, scale, seed = a; sk = SK[name]; fix = onp.zeros(len(sk["p"]), bool); fix[sk["ring"][0]:sk["ring"][1] + 1] = fix[sk["tun"][0]:sk["tun"][1] + 1] = fix[:4] = True; rng = onp.random.default_rng(seed); p = onp.array(sk["p"], float); p[~fix] += rng.normal(0, 90 * (seed > 0), (int((~fix).sum()), 2)); P, L, at = spline(p); at = at * scale * 1000 / L if scale > 1 else at; L = scale * 1000 if scale > 1 else L      # scale > 1: wanted lap length, m
    s = onp.arange(N) * L / N; Z = onp.zeros(N); z0 = 0.; end = 0.; prof = []; km = onp.full(N, kmax)
    for i, z1, gr in sk["hs"]:
        q = max(end + 150, at[i] + rng.uniform(-500, 500) * (seed > 0) * (z1 != 260)); RL = abs(z1 - z0) / gr + 150
        if z1 == 0: q = min(q, L - 700 - RL)
        if q < end + 100: return None
        Z = onp.where(s > q, z0 + (z1 - z0) * onp.clip((s - q) / RL, 0, 1), Z); km = onp.where((s > q) & (s < q + RL), onp.minimum(km, min(1.72, kmax - .02)), km); end = q + RL; prof.append((q, end, z1)); z0 = z1
    ds = onp.abs(s[:, None] - s[None]); ds = onp.minimum(ds, L - ds); dz = onp.abs(Z[:, None] - Z[None]); tri = onp.triu(onp.ones((N, N)), 1) > 0; h = L / N
    hw = halfw(s, L); pin = s < 2000; inr = (s > at[sk["ring"][0]] + 260) & (s < at[sk["ring"][1]] - 260); int_ = (s > at[sk["tun"][0]] - 60) & (s < at[sk["tun"][1]] + 60); free = ~inr & ~int_; need = hw[:, None] + hw[None] + GAP; near0 = (s < 1750) | (s > L - 250)
    pair = tri & (ds > 750) & ((dz < 80) | near0[:, None] | near0[None])        # nothing crosses over the start straight either
    ramp = km < kmax
    def cost(v, w, I, J):
        P = v.reshape(N, 2); d = np.roll(P, -1, 0) - P; l = np.sqrt(np.sum(d ** 2, 1) + 1e-6); t = d / l[:, None]; tp = np.roll(t, 1, 0)
        k = (tp[:, 0] * t[:, 1] - tp[:, 1] * t[:, 0]) / h * 1000.; c = np.sum((l / h - 1) ** 2) * 200
        dk = (np.roll(k, -1) - k) / (h / 1000); c = c + .5 * np.sum(k ** 2) / N + 6 * np.sum(np.maximum(0, np.abs(k) - km) ** 2) + SM * np.sum(dk ** 2) / N + SM * .5 * np.sum(np.maximum(0, np.abs(dk) - 5) ** 2)      # dk: how fast the bend changes; a hand on a phone, 50 ms late, can follow about 5 (1/m per m)
        D = np.sqrt(np.sum((P[I] - P[J]) ** 2, 1) + 1.); c = c + w * np.sum(np.maximum(0, need[I, J] - D) ** 2) / 1e4
        for q, B in ((0, BX), (1, BY)): e = hw + 50; c = c + w * np.sum(np.maximum(0, e - P[:, q]) ** 2 + np.maximum(0, P[:, q] - B + e) ** 2) / 1e3
        rr = np.sqrt((P[:, 0] - MC[0]) ** 2 + (P[:, 1] - MC[1]) ** 2 + 1.); c = c + np.sum((rr[inr] - MR) ** 2) / 1e3 + np.sum((P[int_, 1] - MC[1]) ** 2) / 1e3 + w * np.sum(np.maximum(0, MR - 25 - rr[free & (np.abs(P[:, 1] - MC[1]) > 150)]) ** 2) / 1e4
        return c + np.sum((P[pin, 1] - Y0) ** 2) / 1e3 + (P[0, 0] - X0) ** 2 / 1e3
    v = P.ravel()
    for w in (.05, .3, 1.5, 6, 20, 40, 40):              # only pairs that are close now are looked at; the list is renewed each round
        Q = v.reshape(N, 2); I, J = onp.where(pair & (onp.linalg.norm(Q[:, None] - Q[None], axis=2) < need + 260)); v = minimize(value_and_grad(lambda x: cost(x, w, I, J)), v, jac=True, method="L-BFGS-B", options=dict(maxiter=160)).x
    P = v.reshape(N, 2); d = onp.roll(P, -1, 0) - P; l = onp.linalg.norm(d, axis=1); t = d / l[:, None]; tp = onp.roll(t, 1, 0); k = onp.arcsin(tp[:, 0] * t[:, 1] - tp[:, 1] * t[:, 0]) / l
    D = onp.linalg.norm(P[:, None] - P[None], axis=2); sg = onp.sign(onp.where(abs(k) > 1 / 3000, k, 0)); sg = sg[sg != 0]
    r = dict(name=name, kmax=kmax, scale=scale, seed=seed, turn_deg_m=round(float(onp.degrees(abs(k * l).sum()) / l.sum() * 1000)), lap=round(l.sum() / 1000, 2), Rmin=round(1 / abs(k).max()), Rramp=round(1 / abs(k[ramp]).max()), sep=round((D - need)[pair].min()), edge=round((onp.minimum(P, [BX, BY] - P).min(1) - hw).min()),
             jerk=round(float(abs(onp.roll(k, -1) - k).max() / (l.mean() / 1000) * 1000), 1), turns=int((sg != onp.roll(sg, 1)).sum()), ring=[float(at[q] * l.sum() / L) for q in sk["ring"]], tun=[float(at[q] * l.sum() / L) for q in sk["tun"]], prof=[(float(a * l.sum() / L), float(b * l.sum() / L), z) for a, b, z in prof], pts=P.round(1).tolist(), Z=Z.round(1).tolist(), hw=hw.round(1).tolist())
    return r


def main(out, seeds=12, lap=41, kmax=18, only="A"):
    os.makedirs(out, exist_ok=True); J = [(n, kmax / 10, lap, q) for q in range(seeds) for n in (only or SK)]
    with Pool(4) as p: R = [r for r in p.imap_unordered(solve, J) if r]
    R.sort(key=lambda r: -(min(0, r["sep"] + 4) + min(0, r["edge"] + 6) + min(0, r["Rmin"] - 540) / 5 + r["turns"] * 1.5 + r["jerk"] * 6)); print(len(R), "solved,", sum(r["sep"] > -4 and r["edge"] > -6 for r in R), "feasible"); from PIL import Image, ImageDraw
    sc = .1; im = Image.new("RGB", (3 * 630, 4 * 300), (12, 14, 17)); dr = ImageDraw.Draw(im)
    for i, r in enumerate(R[:12]):
        ox, oy = i % 3 * 630 + 10, i // 3 * 300 + 10; dr.rectangle([ox, oy, ox + BX * sc, oy + BY * sc], outline=(120, 120, 120)); P = r["pts"]; Z = r["Z"]
        for q in sorted(range(N), key=lambda q: Z[q]):
            x, y = ox + P[q][0] * sc, oy + (BY - P[q][1]) * sc; w = r["hw"][q] * sc; c = int(60 + Z[q] / H * 130); dr.ellipse([x - w, y - w, x + w, y + w], fill=(c, c, c + 20))
        dr.line([(ox + x * sc, oy + (BY - y) * sc) for x, y in P], fill=(228, 255, 0))
        dr.text((ox, oy + 256), "#%d %s%d L%.1f R%d ramp%d sep%d edge%d turns%d %d deg/m jerk%.1f" % (i, r["name"], r["seed"], r["lap"], r["Rmin"], r["Rramp"], r["sep"], r["edge"], r["turns"], r["turn_deg_m"], r["jerk"]), fill=(255, 255, 255))
        json.dump(r, open(os.path.join(out, "c%02d.json" % i), "w"))
    im.save(os.path.join(out, "sheet.png"))


if __name__ == "__main__": main(sys.argv[1], *map(int, sys.argv[2:5]), *sys.argv[5:])
