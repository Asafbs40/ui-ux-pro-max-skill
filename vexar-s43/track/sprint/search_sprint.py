"""How the test track "Sprint" (4.0 x 3.0 m) was found. Hand sketches of the lap -> optimiser: keep the corners and the direction
changes of the sketch, but no corner tighter than KMAX, lanes apart, inside the table, gentle bends on the ramps.
Run: python search_sprint.py <outdir>     (numpy, scipy, autograd; ~1 min on 4 cores) -> <outdir>/<name>.json + contact sheet"""
import autograd.numpy as np, numpy as onp, json, math, os, sys
from autograd import value_and_grad
from scipy.optimize import minimize
from multiprocessing import Pool
os.environ.setdefault("OMP_NUM_THREADS", "1")
BX, BY, N, TW, GAP, H = 4000., 3000., 320, 320., 52., 260.
GR, GD = .088, .075                           # grades of the ramps up / down on the centreline (the inside line is steeper)
X0, Y0 = 650., 372.                             # the start straight: from (X0, Y0) running +X; one row of 8 cars, then a funnel
# sketches: centreline points in driving order, the first four are the pinned start straight; u / d = point where the ramp up / down begins
S4 = [(650, 372), (1400, 372), (2200, 372), (2900, 372)]
SK = {       # hs = [(point index where the ramp begins, height it goes to), ...]
 "F": dict(p=S4+[(3450,520),(3750,1000),(3500,1480),(2950,1400),(2450,1100),(1850,1100),(1450,1450),(1700,1950),(2300,2000),(2900,2050),(3500,2250),(3650,2600),(3150,2770),(2400,2700),(1700,2700),(1000,2740),(400,2500),(260,1900),(350,1300),(850,1100),(1400,1300),(1900,1700),(2500,1750),(3000,1350),(3500,1250),(3750,1700),(3700,2300),(3250,2600),(2700,2400),(2200,2000),(1700,2150),(1350,2650),(750,2650),(400,2150),(700,1600),(1300,1550),(1900,1200),(2600,1050),(3200,1350),(3250,1950),(2750,2200),(2200,1700),(1600,1900),(1200,2350),(700,2300),(260,1700),(250,1100),(300,650)], hs=[(17,130),(30,260),(42,0)]),
 "G": dict(p=S4+[(3450,520),(3750,1000),(3500,1480),(2950,1400),(2450,1050),(1850,1050),(1400,1350),(1050,1850),(1350,2350),(1950,2200),(2300,1750),(2900,1800),(3500,2100),(3700,2550),(3150,2770),(2400,2700),(1700,2720),(1000,2740),(400,2500),(260,1900),(500,1350),(1100,1250),(1600,1650),(2100,2050),(2600,2350),(3200,2250),(3500,1750),(3250,1250),(2700,1100),(2250,1450),(1950,2000),(1500,2500),(900,2600),(450,2200),(700,1650),(1300,1750),(1800,1500),(2300,1050),(3000,950),(3650,1250),(3700,2000),(3250,2600),(2500,2650),(1800,2700),(1000,2700),(400,2400),(260,1700),(250,1100),(300,650)], hs=[(19,130),(29,260),(42,0)]),
 "H": dict(p=S4+[(3450,520),(3750,1100),(3750,2000),(3600,2600),(3100,2750),(2750,2300),(2850,1700),(2500,1150),(1950,1050),(1650,1500),(1850,2050),(2150,2500),(1700,2770),(1000,2740),(400,2450),(300,1850),(700,1450),(1250,1250),(1900,1500),(2400,1850),(3000,1900),(3500,1500),(3500,1000),(2950,950),(2400,1250),(2150,1800),(2550,2300),(3100,2550),(3700,2300),(3740,1650),(3250,1300),(2600,1450),(2200,2100),(1700,2500),(1000,2450),(700,1950),(1000,1400),(1550,1350),(1800,1850),(1450,2300),(900,2700),(350,2350),(250,1700),(250,1100),(300,650)], hs=[(16,130),(29,260),(37,0)])}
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
    name, kmax, scale, seed = a; sk = SK[name]; rng = onp.random.default_rng(seed); p = onp.array(sk["p"], float); p[4:] += rng.normal(0, 90 * (seed > 0), (len(p) - 4, 2)); P, L, at = spline(p); at = at * scale * 1000 / L if scale > 1 else at; L = scale * 1000 if scale > 1 else L      # scale > 1: wanted lap length, m
    s = onp.arange(N) * L / N; Z = onp.zeros(N); z0 = 0.; end = 0.; prof = []; km = onp.full(N, kmax)
    for i, z1 in sk["hs"]:
        q = max(end + 150, at[i] + rng.uniform(-900, 900) * (seed > 0)); RL = abs(z1 - z0) / (GR if z1 > z0 else GD) + 150
        if z1 == 0: q = min(q, L - 1000 - RL)
        if q < end + 100: return None
        Z = onp.where(s > q, z0 + (z1 - z0) * onp.clip((s - q) / RL, 0, 1), Z); km = onp.where((s > q) & (s < q + RL), onp.minimum(km, 1.85 if z1 > z0 else 2.0), km); end = q + RL; prof.append((q, end, z1)); z0 = z1
    ds = onp.abs(s[:, None] - s[None]); ds = onp.minimum(ds, L - ds); dz = onp.abs(Z[:, None] - Z[None]); tri = onp.triu(onp.ones((N, N)), 1) > 0; h = L / N
    hw = halfw(s, L); pin = s < 2350; need = hw[:, None] + hw[None] + GAP; near0 = (s < 2100) | (s > L - 250)
    pair = tri & (ds > 750) & ((dz < 80) | near0[:, None] | near0[None])        # nothing crosses over the start straight either
    ramp = km < kmax
    def cost(v, w, I, J):
        P = v.reshape(N, 2); d = np.roll(P, -1, 0) - P; l = np.sqrt(np.sum(d ** 2, 1) + 1e-6); t = d / l[:, None]; tp = np.roll(t, 1, 0)
        k = (tp[:, 0] * t[:, 1] - tp[:, 1] * t[:, 0]) / h * 1000.; c = np.sum((l / h - 1) ** 2) * 200
        c = c + .5 * np.sum(k ** 2) / N + 6 * np.sum(np.maximum(0, np.abs(k) - km) ** 2) + .35 * np.sum(((np.roll(k, -1) - k) / (h / 1000)) ** 2) / N
        D = np.sqrt(np.sum((P[I] - P[J]) ** 2, 1) + 1.); c = c + w * np.sum(np.maximum(0, need[I, J] - D) ** 2) / 1e4
        for q, B in ((0, BX), (1, BY)): e = hw + 50; c = c + w * np.sum(np.maximum(0, e - P[:, q]) ** 2 + np.maximum(0, P[:, q] - B + e) ** 2) / 1e3
        return c + np.sum((P[pin, 1] - Y0) ** 2) / 1e3 + (P[0, 0] - X0) ** 2 / 1e3
    v = P.ravel()
    for w in (.05, .3, 1.5, 6, 20, 40, 40):              # only pairs that are close now are looked at; the list is renewed each round
        Q = v.reshape(N, 2); I, J = onp.where(pair & (onp.linalg.norm(Q[:, None] - Q[None], axis=2) < need + 260)); v = minimize(value_and_grad(lambda x: cost(x, w, I, J)), v, jac=True, method="L-BFGS-B", options=dict(maxiter=220)).x
    P = v.reshape(N, 2); d = onp.roll(P, -1, 0) - P; l = onp.linalg.norm(d, axis=1); t = d / l[:, None]; tp = onp.roll(t, 1, 0); k = onp.arcsin(tp[:, 0] * t[:, 1] - tp[:, 1] * t[:, 0]) / l
    D = onp.linalg.norm(P[:, None] - P[None], axis=2); sg = onp.sign(onp.where(abs(k) > 1 / 3000, k, 0)); sg = sg[sg != 0]
    r = dict(name=name, kmax=kmax, scale=scale, seed=seed, turn_deg_m=round(float(onp.degrees(abs(k * l).sum()) / l.sum() * 1000)), lap=round(l.sum() / 1000, 2), Rmin=round(1 / abs(k).max()), Rramp=round(1 / abs(k[ramp]).max()), sep=round((D - need)[pair].min()), edge=round((onp.minimum(P, [BX, BY] - P).min(1) - hw).min()),
             turns=int((sg != onp.roll(sg, 1)).sum()), prof=[(float(a * l.sum() / L), float(b * l.sum() / L), z) for a, b, z in prof], pts=P.round(1).tolist(), Z=Z.round(1).tolist(), hw=hw.round(1).tolist())
    return r


def main(out, seeds=22, lap=31, kmax=19):
    os.makedirs(out, exist_ok=True); J = [(n, kmax / 10, lap, q) for q in range(seeds) for n in SK]
    with Pool(4) as p: R = [r for r in p.imap_unordered(solve, J) if r]
    ok = [r for r in R if r["sep"] > -4 and r["edge"] > -6 + 0]; print(len(R), "solved,", len(ok), "feasible")
    ok.sort(key=lambda r: -(r["turn_deg_m"] / 10 + r["turns"] * .3 + min(0, r["Rmin"] - 540) / 10)); from PIL import Image, ImageDraw
    sc = .11; im = Image.new("RGB", (4 * 460, 4 * 370), (12, 14, 17)); dr = ImageDraw.Draw(im)
    for i, r in enumerate(ok[:16]):
        ox, oy = i % 4 * 460 + 10, i // 4 * 370 + 10; dr.rectangle([ox, oy, ox + BX * sc, oy + BY * sc], outline=(120, 120, 120)); P = r["pts"]; Z = r["Z"]
        for q in sorted(range(N), key=lambda q: Z[q]):
            x, y = ox + P[q][0] * sc, oy + (BY - P[q][1]) * sc; w = r["hw"][q] * sc; c = int(60 + Z[q] / H * 130); dr.ellipse([x - w, y - w, x + w, y + w], fill=(c, c, c + 20))
        dr.line([(ox + x * sc, oy + (BY - y) * sc) for x, y in P], fill=(228, 255, 0))
        dr.text((ox, oy + 334), "#%d %s%d L%.1f R%d ramp%d sep%d turns%d %d deg/m" % (i, r["name"], r["seed"], r["lap"], r["Rmin"], r["Rramp"], r["sep"], r["turns"], r["turn_deg_m"]), fill=(255, 255, 255))
        json.dump(r, open(os.path.join(out, "c%02d.json" % i), "w"))
    im.save(os.path.join(out, "sheet.png"))


if __name__ == "__main__": main(sys.argv[1], *map(int, sys.argv[2:]))
