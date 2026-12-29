"""Topology optimization of the S-43 chassis plate (6061-T6, 1.6 mm).   python topo_plate.py run <mass_fraction_of_v41> <out.json> | compare <a.json> ...
SIMP on Mindlin plate + membrane elements (MITC4, 0.5 mm), six load cases at once, each divided by what the v4.1 plate gives:
the result has to beat v4.1 in the sum of all of them, at the metal the caller allows. Fixed metal: every hole, slot and foot, the kingpin beam's
tabs, the skids, the nameplate with the logo and a rim along the whole edge. What comes out is a set of windows like lattice.windows(), so the CAD
stays the same: one flat sheet, laser or waterjet cut, every rib at least PLATE_MIN wide. The bolted cockpit and pod are not counted (they only help)."""
import json, math, sys, time
import numpy as np, scipy.sparse as sp, scipy.sparse.linalg as sl
from scipy.ndimage import gaussian_filter, zoom, label
from shapely import contains_xy
from shapely.geometry import Point, LineString, Polygon, box as sbox
from shapely.ops import unary_union
import s43v2 as m

CELL, GUARD = (24.0, 54.4, -4.8, 13.9), 1.2e-3      # the cell guard, 0.25 FR4 bonded on the plate: (22 / 69) * (0.25 / 1.6) ** 3 of the plate's bending stiffness
H, T, E, NU = .5, m.PCB_T, 68900., .33; PLATE_MIN, RIM = 1.6, 1.6


def region():
    """(sheet outline with its holes, metal that must stay)"""
    g = m.board_poly().difference(unary_union(m._board_voids()))
    k = [Point(x, y).buffer((m.CSK_D / 2 if (x, y) in m.CSK_XY else .75) + 1.5) for x, y in m.PCB_HOLES] + [Point(x, y).buffer(2.0) for x, y in m.SKIDS]
    k += [sbox(-2.6, s * 9.4 - 0 if s > 0 else -20, 2.6, 20 if s > 0 else -9.4) for s in (1, -1)] + [Point(m.MAG_F_X, y).buffer(2.5) for y in (6.6, -6.6)]
    k += [LineString([(x0, y), (x1, y)]).buffer(.75 + 1.7) for x0, x1, y in m.POD_SLOTS] + [sbox(-6.4, min(s * 6.4, s * 11), -2.4, max(s * 6.4, s * 11)) for s in (1, -1)]
    k += [sbox(24.6, -20, 35.2, 20), sbox(55.2, -20, 80, 20)]      # nameplate; tail with the serial number and the wheelbase scale
    return g, unary_union(k + [g.difference(g.buffer(-RIM))]).intersection(g)


def grid(g):
    x0, y0, x1, y1 = g.bounds; nx, ny = int(math.ceil((x1 - x0) / H)), int(math.ceil((y1 - y0) / H)); X, Y = np.meshgrid(x0 + (np.arange(nx) + .5) * H, y0 + (np.arange(ny) + .5) * H, indexing="ij"); return X, Y, x0, y0


def ke():
    """20x20 stiffness, dofs per node u v w rx ry (rx = slope of w along x sign: bx, by are the rotations of the normal)"""
    a = H / 2; D = E / (1 - NU ** 2) * np.array([[1, NU, 0], [NU, 1, 0], [0, 0, (1 - NU) / 2]]); G = E / 2 / (1 + NU) * 5 / 6 * T; S = np.array([[-1, -1], [1, -1], [1, 1], [-1, 1]]); K = np.zeros((20, 20)); q = 1 / 3 ** .5
    def sh(r, s):
        N = (1 + S[:, 0] * r) * (1 + S[:, 1] * s) / 4; dx = S[:, 0] * (1 + S[:, 1] * s) / 4 / a; dy = S[:, 1] * (1 + S[:, 0] * r) / 4 / a; bx, by = np.zeros(20), np.zeros(20); bx[2::5] = dx; bx[3::5] = N; by[2::5] = dy; by[4::5] = N; return N, dx, dy, bx, by
    for r in (-q, q):
        for s in (-q, q):
            N, dx, dy, *_ = sh(r, s); Bm, Bb = np.zeros((3, 20)), np.zeros((3, 20)); Bm[0, 0::5] = dx; Bm[1, 1::5] = dy; Bm[2, 0::5] = dy; Bm[2, 1::5] = dx; Bb[0, 3::5] = dx; Bb[1, 4::5] = dy; Bb[2, 3::5] = dy; Bb[2, 4::5] = dx
            gx = (1 - s) / 2 * sh(0, -1)[3] + (1 + s) / 2 * sh(0, 1)[3]; gy = (1 - r) / 2 * sh(-1, 0)[4] + (1 + r) / 2 * sh(1, 0)[4]      # MITC4: no shear locking
            K += (Bm.T @ D @ Bm * T + Bb.T @ D @ Bb * T ** 3 / 12 + G * (np.outer(gx, gx) + np.outer(gy, gy))) * a * a
    return K


class Plate:
    def __init__(s):
        s.g, s.keep = region(); s.X, s.Y, s.x0, s.y0 = grid(s.g); s.inside = contains_xy(s.g, s.X, s.Y); s.solid = contains_xy(s.keep, s.X, s.Y) & s.inside; s.floor = np.where((s.X > CELL[0]) & (s.X < CELL[1]) & (s.Y > CELL[2]) & (s.Y < CELL[3]), GUARD, 1e-4); s.n = s.X.shape; i, j = np.nonzero(s.inside); s.el = (i, j); my = s.n[1] + 1
        q = np.stack([i * my + j, (i + 1) * my + j, (i + 1) * my + j + 1, i * my + j + 1], 1); u, inv = np.unique(q, return_inverse=True); inv = inv.reshape(q.shape); s.P = np.c_[s.x0 + (u // my) * H, s.y0 + (u % my) * H]; s.dof = (inv[:, :, None] * 5 + np.arange(5)).reshape(len(i), 20); s.K0 = ke(); s.nd = 5 * len(u)
        s.I, s.J = np.repeat(s.dof, 20, 1).ravel(), np.tile(s.dof, (1, 20)).ravel(); s.cases()

    def at(s, x, y, r): return np.flatnonzero(np.hypot(s.P[:, 0] - x, s.P[:, 1] - y) <= r)

    def cases(s):
        """name -> (fixed dofs, load vector). Forces in N. The plate alone, held where the pod bolts to it or at the wheels."""
        pod = np.unique(np.concatenate([s.at((a + b) / 2, y, 2.6) for a, b, y in m.POD_SLOTS])); full = lambda n: (n[:, None] * 5 + np.arange(5)).ravel(); kp = [s.at(0, y * m.KP_Y, 1.4) for y in (1, -1)]; nose = np.concatenate([s.at(-10, y, 2.4) for y in (3.2, -3.2)]); legs = [s.at(x, y, 2.4) for x, y in ((22, 15.2), (24.6, -6.4), (56.5, 11.6), (56.5, -2.6))]; sv = [s.at(x, y, 2.4) for x, y in m.SCLAMP_XY]
        def f(*L):
            v = np.zeros(s.nd)
            for n, d, q in L: assert len(n); v[n * 5 + d] += q / len(n)
            return v
        w = lambda n: n * 5 + 2; s.C = {
            "twist": (full(pod), f((kp[0], 2, 1), (kp[1], 2, -1))),                                                        # one front wheel on a kerb: steering accuracy
            "nose": (full(pod), f((nose, 2, 5))),                                                                           # a bump on the nose
            "landing": (np.concatenate([full(pod), w(kp[0]), w(kp[1])]), f(*[(l, 2, -1.5) for l in legs], *[(l, 2, -.5) for l in sv])),   # 30 g of cell, cockpit and shell at 20 g, wheels down
            "front hit": (full(pod), f((nose, 0, 20), (nose, 4, 0))),                                                      # a wall, in the plane of the plate
            "side hit": (full(pod), f((kp[0], 1, -10))),                                                                   # a wall on a front wheel
            "tail twist": (np.concatenate([full(l) for l in legs]), f(*[(s.at((a + b) / 2, y, 2.6), 2, (1 if y > 0 else -1)) for a, b, y in m.POD_SLOTS])),      # drive and kerb loads of the pod
            "skids": (np.concatenate([full(l) for l in legs]), f(*[(s.at(x, y, 1.6), 2, 1) for x, y in m.SKIDS])),                                              # the plate bottoms out on its skids
            "cell": (np.concatenate([full(l) for l in legs]), f((np.flatnonzero((s.P[:, 0] > CELL[0]) & (s.P[:, 0] < CELL[1]) & (s.P[:, 1] > CELL[2]) & (s.P[:, 1] < CELL[3])), 2, 5)))}      # something from the track pushes on the guard under the cell
        s.free = {}; s.fac = {}
        for k, (fx, v) in s.C.items(): s.free.setdefault(tuple(np.unique(fx)), []).append(k)

    def solve(s, rho, p=3.0):
        """compliance and element energy per case"""
        fl = s.floor[s.el]; r = fl + rho[s.el] ** p * (1 - fl); K = sp.csc_matrix(((r[:, None] * s.K0.ravel()).ravel(), (s.I, s.J)), (s.nd, s.nd)); C, W = {}, {}
        for fx, names in s.free.items():
            fr = np.setdiff1d(np.arange(s.nd), fx); lu = sl.splu(K[fr][:, fr], permc_spec="MMD_AT_PLUS_A", options=dict(SymmetricMode=True, DiagPivotThresh=0.0))
            for k in names: v = s.C[k][1]; U = np.zeros(s.nd); U[fr] = lu.solve(v[fr]); C[k] = float(v @ U); u = U[s.dof]; W[k] = np.einsum("ij,jk,ik->i", u, s.K0, u) * p * rho[s.el] ** (p - 1)
        return C, W


def raster(P, wins):
    r = P.inside.astype(float)
    if wins: r[contains_xy(unary_union(wins), P.X, P.Y)] = 0
    return r


def optimise(P, frac, iters=62, rmin=1.5, log=True):
    ref = raster(P, m.plate_windows_v41()); C0, _ = P.solve(ref); vol = frac * ref.sum(); L = ("twist", 1.6), ("nose", 1), ("landing", 1), ("front hit", .7), ("side hit", .7), ("tail twist", 1), ("skids", .7), ("cell", 1); front = P.X[:, 0] < 24.6; sym = lambda a: np.where(front[:, None], (a + a[:, ::-1]) / 2, a)      # left and right alike ahead of the cockpit
    x = np.where(P.solid, 1., P.inside * max(.1, (vol - P.solid.sum()) / (P.inside & ~P.solid).sum())); d = P.inside & ~P.solid
    s = rmin / H / 2; ins = gaussian_filter(P.inside.astype(float), s) + 1e-9; F = lambda a: gaussian_filter(a * P.inside, s) / ins * P.inside; Ft = lambda a: gaussian_filter(a / ins * P.inside, s) * P.inside
    for it in range(iters):
        b = [1, 2, 4, 8, 16, 32][min(5, it // 12)]; q = F(x); pr = lambda a: (np.tanh(b * .5) + np.tanh(b * (a - .5))) / (2 * np.tanh(b * .5)); rho = np.where(P.solid, 1., pr(q) * P.inside); C, W = P.solve(rho); g = np.zeros(P.n); obj = 0
        for k, w in L: e = np.zeros(P.n); e[P.el] = W[k]; g -= w * e / C0[k]; obj += w * C[k] / C0[k] / sum(q[1] for q in L)
        g = sym(g)
        dp = b * (1 - np.tanh(b * (q - .5)) ** 2) / (2 * np.tanh(b * .5)); dc = Ft(np.where(d, g * dp, 0)); dv = Ft(np.where(d, dp, 0)); lo, hi = 1e-12, 1e6; mv = .2 if it < 48 else .12; r = np.sqrt(np.maximum(-dc, 0) / np.maximum(dv, 1e-9))
        while hi / lo > 1.0005:
            lm = math.sqrt(lo * hi); xn = np.where(d, np.clip(np.clip(x * r / math.sqrt(lm), x - mv, x + mv), 0, 1), x)
            if np.where(P.solid, 1., pr(F(xn)) * P.inside).sum() > vol: lo = lm
            else: hi = lm
        x = xn
        if log and it % 10 == 9: print(it + 1, "beta", b, "objective %.3f" % obj, "metal %.3f" % (rho.sum() / ref.sum()), flush=True)
    return rho


def windows(P, rho, amin=4.0):
    """Density field -> smooth window polygons: contour at 0.5, corners R0.8, ribs under PLATE_MIN made wide enough."""
    import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
    pad = np.pad(np.where(P.inside, rho, 1.0), 1, constant_values=1); z = gaussian_filter(zoom(pad, 4, order=1), 4); xs, ys = (np.linspace(o - H / 2, o + (n + .5) * H, z.shape[a]) for a, (o, n) in enumerate(((P.x0, P.n[0]), (P.y0, P.n[1])))); cs = plt.contour(xs, ys, z.T, [.5]); A = Polygon()
    for q in cs.allsegs[0]:
        if len(q) > 6: A = A.symmetric_difference(Polygon(q).buffer(0))
    A = A.intersection(P.g).difference(P.keep.buffer(1e-3)); A = A.buffer(-1.2, join_style=1).buffer(1.2, quad_segs=8); G = sorted((p for p in (A.geoms if hasattr(A, "geoms") else [A]) if p.area >= amin), key=lambda p: -p.area)
    for a in range(len(G)):
        for b in range(a + 1, len(G)):
            if G[a].distance(G[b]) < PLATE_MIN: k = G[a].buffer(PLATE_MIN); q = G[b].difference(k); q = q.buffer(-.8).buffer(.8, quad_segs=6); G[b] = max(q.geoms, key=lambda t: t.area) if hasattr(q, "geoms") and len(q.geoms) else q
    G = [Polygon(p.exterior).simplify(.02) for p in G if not p.is_empty and p.area >= amin]; return G


def widest(wins):
    """largest round thing that fits through a window under the cell, mm"""
    u = unary_union(wins).intersection(sbox(CELL[0], CELL[2], CELL[1], CELL[3])) if wins else Polygon(); d = 0
    while not u.is_empty and not u.buffer(-(d + .1) / 2).is_empty: d += .1
    return round(d, 1)


def report(P, wins, C0=None):
    r = raster(P, wins); C, _ = P.solve(r); return dict(grams=round((P.g.area - (unary_union(wins).area if wins else 0)) * T * 2.70e-3, 2), windows=len(wins), narrowest=round(min([a.distance(b) for i, a in enumerate(wins) for b in wins[i + 1:]] or [9]), 2), under_cell=widest(wins), C=C)


if __name__ == "__main__":
    P = Plate(); t = time.time()
    if sys.argv[1] == "run":
        fr = float(sys.argv[2]); rho = optimise(P, fr); W = windows(P, rho); r = report(P, W); r["win"] = [[[round(a, 3) for a in q] for q in p.exterior.coords] for p in W]; r["rho"] = np.round(rho, 2).tolist(); json.dump(r, open(sys.argv[3], "w")); print("seconds", round(time.time() - t))
    full, v41 = report(P, []), report(P, m.plate_windows_v41()); rows = [("full", full), ("v4.1", v41), ("v4.2 (in the CAD)", report(P, m.plate_windows()))] + [(f, json.load(open(f))) for f in sys.argv[3 if sys.argv[1] == "run" else 2:]]
    print("%-28s %6s %4s %6s  " % ("", "grams", "win", "narrow") + "under cell " + "  ".join("%10s" % k for k in P.C) + "   (stiffness, v4.1 = 100)")
    for n, r in rows: print("%-28s %6.2f %4d %6.2f  " % (n.split("/")[-1], r["grams"], r["windows"], r["narrowest"]) + "%9.1f  " % r["under_cell"] + "  ".join("%10.0f" % (100 * v41["C"][k] / r["C"][k]) for k in P.C))
