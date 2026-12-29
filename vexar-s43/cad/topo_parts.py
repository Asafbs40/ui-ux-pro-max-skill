"""Topology optimization of the S-43's own parts, the plate excepted (that is topo_plate.py).
    python topo_parts.py stl <dir>                         write each part as it is (now) and with every rib window closed (full)
    python topo_parts.py run <part> <dir> [volume]         BESO inside `full`; volume = share of the metal/plastic `now` uses (default 1.0)
    python topo_parts.py cmp <part> <dir> <a.stl> ...      same loads, stiffness of other versions against `now` = 100
BESO: 8-node bricks, solid or empty, one element decision at a time on filtered strain energy, all load cases together, each divided by what `now`
gives. Walls up to 2 mm are kept or opened through their whole thickness, so the answer is a set of windows, never a wall thinned under the print rule.
Loads are estimates of real events (N). They compare shapes; they are not a crash test."""
import json, os, sys, time
import numpy as np, scipy.sparse as sp
from pypardiso import PyPardisoSolver
from scipy.ndimage import gaussian_filter, label, binary_dilation
import rib_fem as R
import s43v2 as m

E_AL = 69000.       # v4.5: rims are SLM aluminium 6061
E_TI = 110000.      # v4.5: bridge and cage are SLM TC4
near = R.near


def cyl(P, x, y, r, z=(-99, 99)): return (np.hypot(P[:, 0] - x, P[:, 1] - y) <= r) & (P[:, 2] >= z[0]) & (P[:, 2] <= z[1])


def cylx(P, y, z, r, x): return (np.hypot(P[:, 1] - y, P[:, 2] - z) <= r) & (P[:, 0] >= x[0]) & (P[:, 0] <= x[1])


def cyly(P, x, z, r, y): return (np.hypot(P[:, 0] - x, P[:, 2] - z) <= r) & (P[:, 1] >= y[0]) & (P[:, 1] <= y[1])


def low(P, d=.7): return P[:, 2] < P[:, 2].min() + d


def any_(*a): return np.logical_or.reduce(a)


Z0, ZD, WB, AZ, MY, MZ = m.PCB_Z1, m.DECK_Z, m.WB, m.AZ, m.MOTOR_Y, m.MOTOR_Z
CX = m.CAM["x0"]; CZ0 = m.CAM["zc"] - m.CAM["s"] / 2; XI = m.XIAO
# part: h, E, g/cm3, fixed nodes, loads {name: [(nodes, force)]}, elements that must stay
PARTS = {
    "cockpit_module": (.3, R.E_PA, 1.01, lambda P: low(P) & any_(*[cyl(P, x, y, 1.6) for x, y in m.LEGS]), {
        "camera sideways": lambda P: [(near(P, (CX, CX + 7), (-6, 6), (CZ0 - .8, 40)), (0, .2, 0))], "camera fore-aft": lambda P: [(near(P, (CX, CX + 7), (-6, 6), (CZ0 - .8, 40)), (.2, 0, 0))],
        "cell pushes up": lambda P: [(near(P, (26, 55), (-4.8, 15), (ZD - .2, ZD + .2)), (0, 0, 1.2))],
        "side hit, left": lambda P: [(near(P, (28, 44), (m.SIDE["y1"] - .4, 99), (6, 12.5)), (0, -5, 0))], "side hit, right": lambda P: [(near(P, (22, 30), (-99, -16.1), (7, 13)), (0, 5, 0))],
        "USB plug": lambda P: [(near(P, (XI["x0"] - 1.1, XI["x0"]), None, (ZD + m.DECK_T, ZD + m.DECK_T + 1.7)), (-10, 0, 0))]},
        lambda P: any_(*[cyl(P, x, y, 1.9) for x, y in m.LEGS], near(P, None, None, (CZ0 - 1.6, 99)) & near(P, (0, 34)), near(P, (32.4, 55.4), (-3.9, 15.4), (ZD, ZD + 3)), near(P, (23, 34), (-9, -7.4)),
                      near(P, (m.SPINE["x0"] - .3, 99), None, (ZD + 1.6, 99)), low(P, .9), near(P, None, (-99, -7.8), (0, Z0 + .9)))),
    "pod_housing": (.3, R.E_PA, 1.01, lambda P: low(P, 99) & (P[:, 2] < Z0 + 1.0) & any_(*[cyl(P, x, y, 1.8) for x, y in m.POD_MOUNTS]), {
        "drive + kerb": lambda P: [(cyly(P, WB, AZ, 3.6, (s * 15 - 1.7, s * 15 + 1.7)), (2.5, 0, 2.5)) for s in (1, -1)], "one wheel": lambda P: [(cyly(P, WB, AZ, 3.6, (13.2, 16.7)), (0, 0, 3)), (cyly(P, WB, AZ, 3.6, (-16.7, -13.2)), (0, 0, -3))],
        "cornering": lambda P: [(cyly(P, WB, AZ, 3.6, (s * 15 - 1.7, s * 15 + 1.7)), (0, 2.5, 0)) for s in (1, -1)],
        "motor pushes": lambda P: [(cylx(P, MY, MZ, 5.5, (m.MOTOR_X0 - .5, m.MOTOR_X1)), (0, -2, 0))], "rear hit on the shell": lambda P: [(cyl(P, m.MAG_R_X, y, 1.9), (-2.5, 0, 0)) for y in m.MAG_R_Y], "shell pulled off": lambda P: [(cyl(P, m.MAG_R_X, y, 1.9), (0, 0, 2.5)) for y in m.MAG_R_Y]},
        lambda P: any_(*[cyly(P, WB, AZ, 3.6, (s * 15 - 2.2, s * 15 + 2.2)) for s in (1, -1)], *[cyl(P, x, y, 1.9, (0, Z0 + 3.4)) for x, y in m.POD_MOUNTS], *[cyl(P, m.MAG_R_X, y, 2.1) for y in m.MAG_R_Y], *[cyl(P, x, y, 1.8, (m.CAGE_Z - 3.2, 99)) for x, y in m.CAGE_XY],
                      near(P, (WB - 4.4, WB + 4.9), (MY - 3.5, MY + 3.5)), cylx(P, MY, MZ, 4.8, (m.MOTOR_X0 - 2, m.MOTOR_X0 + .7)), cylx(P, MY, MZ, 9, (m.MOTOR_X1 - 1.6, m.MOTOR_X1 + .2)) & near(P, None, (MY - 6, MY + 6)), near(P, (m.REAR_LED_X - 1.1, 99)))),
    "crash_box": (.2, R.E_PA, 1.01, lambda P: near(P, (-11.4, -8.4), (-4.7, 4.7), (Z0 - .1, Z0 + .3)), {
        "wall": lambda P: [(near(P, (-13, -12.1), None, (7, 12)), (20, 0, 0))], "corner hit": lambda P: [(near(P, (-13, -11.3), (7.5, 13), (7, 12)), (10, -3, 0))],
        "shell pushed": lambda P: [(cyl(P, m.MAG_F_X, y, 1.9, (Z0 + 3, 99)), (2.5, 0, 0)) for y in m.MAG_F_Y], "shell sideways": lambda P: [(cyl(P, m.MAG_F_X, y, 1.9, (Z0 + 3, 99)), (0, 2.5, 0)) for y in m.MAG_F_Y]},
        lambda P: any_(*[cyl(P, m.MAG_F_X, y, 1.95) for y in m.MAG_F_Y], near(P, (-11.5, -8.4), (-4.8, 4.8)), near(P, None, (9.5, 13)), near(P, None, (-13, -9.5)), near(P, None, None, (10.7, 13)))),
    "front_bridge": (.2, E_TI, 4.43, lambda P: low(P, .5), {
        "kerb": lambda P: [(cyl(P, 0, m.KP_Y, 1.3), (10, 0, 0))], "cornering": lambda P: [(cyl(P, 0, s * m.KP_Y, 1.3), (0, 3, 0)) for s in (1, -1)], "bump": lambda P: [(cyl(P, 0, s * m.KP_Y, 1.3), (0, 0, 3)) for s in (1, -1)]},
        lambda P: any_(*[cyl(P, 0, s * m.KP_Y, 1.45) for s in (1, -1)], *[cyl(P, x, y, 1.6) for x, y in m.BRIDGE_XY], low(P, .9), near(P, (-6.1, -1.9), (-3.4, 3.4), (m.KP_TOP - .8, 99)))),
    "motor_cage": (.2, E_TI, 4.43, lambda P: any_(*[cyl(P, x, y, 1.6, (m.CAGE_Z - .1, m.CAGE_Z + .3)) for x, y in m.CAGE_XY]), {
        "pad pushes up": lambda P: [(cylx(P, MY, MZ, m.PAD_R + .25, (m.MOTOR_X0, m.MOTOR_X1)), (0, 0, 5))], "motor sideways": lambda P: [(cylx(P, MY, MZ, m.PAD_R + .25, (m.MOTOR_X0, m.MOTOR_X1)), (0, 3, 0))], "pressed on the fins": lambda P: [(near(P, None, None, (m.CAGE_Z + 3, 99)), (0, 0, -10))]},
        lambda P: any_(*[cyl(P, x, y, 1.6) for x, y in m.CAGE_XY], P[:, 2] < m.CAGE_Z - .05, near(P, (m.MOTOR_X1 - .3, 99), (MY - 3.4, MY + 3.1)))),
    "servo_clamp": (.2, R.E_PA, 1.01, lambda P: low(P, .5), {
        "servo lifts": lambda P: [(near(P, (14.8, 17.6), (-8, 8)), (0, 0, 5))], "steering force": lambda P: [(near(P, (14.8, 17.6), None, (Z0 + m.SERVO["h"], 99)), (0, 4, 0))], "front hit": lambda P: [(near(P, (14.8, 17.6), None, (Z0 + m.SERVO["h"], 99)), (4, 0, 0))]},
        lambda P: any_(*[cyl(P, x, y, 1.7) for x, y in m.SCLAMP_XY], low(P, .9))),
}



def rim(x, y0, y1):
    """aluminium wheel, hub held: the ground pushes at twelve places round the rim, sideways load, drive torque"""
    r = lambda P: np.hypot(P[:, 0] - x, P[:, 2] - AZ); an = lambda P: np.arctan2(P[:, 2] - AZ, P[:, 0] - x); at = lambda P, a: (r(P) > 5.0) & (np.cos(an(P) - a) > .985); A = np.arange(12) * np.pi / 6
    L = {"ground, %d" % (30 * k): (lambda P, a=A[k]: [(at(P, a), (-5 * np.cos(a), 0, -5 * np.sin(a)))]) for k in range(12)}
    L["sideways"] = lambda P: [(at(P, a), (0, .5, 0)) for a in A]; L["torque"] = lambda P: [(at(P, a), (-.4 * np.sin(a), 0, .4 * np.cos(a))) for a in A]
    return (.15, E_AL, 2.70, lambda P: r(P) < 2.75, L, lambda P: (r(P) < 3.05) | (r(P) > 4.95))


PARTS["rim_rear_L"], PARTS["rim_front_L"] = rim(WB, 16, 22), rim(0, 16, 21)


class Part:
    def __init__(s, name, path):
        s.name = name; s.h, s.E, s.rho, s.fix, s.loads, s.keepf = PARTS[name]; s.V, s.lo = R.voxels(path, s.h); s.K0, s.SB = R.ke(s.E, s.h)

    def centres(s, idx): return s.lo + (idx + .5) * s.h

    def solve(s, V):
        """compliance per load and strain energy per element (grid)"""
        L, c = label(V); V = L == 1 + np.argmax(np.bincount(L.ravel())[1:]); el = np.argwhere(V); C = np.array([[i, j, k] for i in (0, 1) for j in (0, 1) for k in (0, 1)]); N = np.array(V.shape) + 1
        ids = (el[:, None] + C) @ np.array([N[1] * N[2], N[2], 1]); u, inv = np.unique(ids, return_inverse=True); inv = inv.reshape(ids.shape); P = np.stack(np.unravel_index(u, N), 1) * s.h + s.lo; dof = (inv[:, :, None] * 3 + np.arange(3)).reshape(len(el), 24); nd = 3 * len(P)
        fx = s.fix(P); assert fx.sum() > 3, "nothing held"; free = np.flatnonzero(~np.repeat(fx, 3))
        K = sp.csr_matrix((np.tile(s.K0.ravel(), len(el)), (np.repeat(dof, 24, 1).ravel(), np.tile(dof, (1, 24)).ravel())), (nd, nd)); A = sp.triu(K[free][:, free], format="csr"); F = np.zeros((nd, len(s.loads))); hits = []
        for c, fl in enumerate(s.loads.values()):
            hit = np.zeros(len(P), bool)
            for mask, Q in fl(P):
                assert mask.sum(), "load region empty"; hit |= mask
                for a in range(3): F[np.flatnonzero(mask) * 3 + a, c] += Q[a] / mask.sum()
            hits.append(hit)
        U = np.zeros_like(F); pd = PyPardisoSolver(mtype=2); U[free] = pd.solve(A, F[free]).reshape(len(free), -1); pd.free_memory(everything=True); Co, W, S = {}, {}, {}; away = ~fx[inv].any(1)
        for c, k in enumerate(s.loads):
            ue = U[:, c][dof]; Co[k] = float(F[:, c] @ U[:, c]); w = np.zeros(V.shape); w[V] = np.einsum("ij,jk,ik->i", ue, s.K0, ue); W[k] = w; t = ue @ s.SB.T
            vm = np.sqrt(((t[:, 0] - t[:, 1]) ** 2 + (t[:, 1] - t[:, 2]) ** 2 + (t[:, 2] - t[:, 0]) ** 2) / 2 + 3 * (t[:, 3:] ** 2).sum(1)); S[k] = float(np.percentile(vm[away & ~hits[c][inv].all(1)], 99.5))
        return Co, W, S, V


def walls(D, h, tmax=2.0):
    """group number per voxel: the run through the wall along its thinnest axis (walls thicker than tmax stay single voxels)"""
    best = np.full(D.shape, 10 ** 6); gid = np.arange(D.size).reshape(D.shape).copy(); base = D.size
    for a in range(3):
        d = np.moveaxis(D, a, 2); st = d & ~np.pad(d, ((0, 0), (0, 0), (1, 0)))[:, :, :-1]; r = np.cumsum(st.ravel()).reshape(d.shape) * d; n = np.bincount(r.ravel()); ln = n[r] * d; ln[~d] = 10 ** 6
        ln = np.moveaxis(ln, 2, a); r = np.moveaxis(r, 2, a); t = (ln < best) & (ln * h <= tmax); gid[t] = base + r[t]; best[t] = ln[t]; base += n.size
    return gid


def run(name, d, share=1.0, rate=.05, rmin=.75):
    full, now = Part(name, f"{d}/{name}_full.stl"), Part(name, f"{d}/{name}_now.stl"); D = full.V; C0, _, S0, _ = now.solve(now.V); goal = int(share * now.V.sum()); idx = np.argwhere(D); keep = np.zeros(D.shape, bool); keep[D] = full.keepf(full.centres(idx)); gid = walls(D, full.h)[D]
    gid = np.unique(gid, return_inverse=True)[1]; cnt = np.bincount(gid); kg = np.bincount(gid, keep[D]) > 0; sg = rmin / full.h / 2; V = D.copy(); old = None; best = None; t = time.time()
    for it in range(60):
        C, W, _, V = full.solve(V); e = sum(W[k] / C0[k] for k in C); e = gaussian_filter(e, sg) / (gaussian_filter(D.astype(float), sg) + 1e-9); g = np.bincount(gid, e[D]) / cnt; old = g if old is None else (g + old) / 2; n = V.sum()
        rel = {k: C0[k] / C[k] * 100 for k in C}
        print(it, "volume %.3f" % (n / now.V.sum()), {k: round(v) for k, v in rel.items()}, "%.0fs" % (time.time() - t), flush=True)
        if n <= goal * 1.005: best = V.copy(); done = it if best is None else it; stay = locals().get("stay", 0) + 1
        else: stay = 0
        if stay >= 5: break
        tgt = max(goal, int(n * (1 - rate))); o = np.argsort(-np.where(kg, np.inf, old)); cs = np.cumsum(cnt[o]); on = np.zeros(len(cnt), bool); on[o[cs <= tgt]] = True; on |= kg; V = np.zeros(D.shape, bool); V[D] = on[gid]
    C, _, S, V = full.solve(best if best is not None else V); np.savez_compressed(f"{d}/{name}_{share:.2f}.npz", V=V, D=D, now=now.V, lo=full.lo, lon=now.lo, h=full.h, keep=keep)
    print(json.dumps(dict(part=name, share=share, grams_now=round(now.V.sum() * full.h ** 3 * full.rho / 1000, 3), grams=round(V.sum() * full.h ** 3 * full.rho / 1000, 3), keep_share=round(float(keep.sum() / now.V.sum()), 2),
                          stiffness={k: round(C0[k] / C[k] * 100) for k in C}, stress_now={k: round(v, 2) for k, v in S0.items()}, stress={k: round(v, 2) for k, v in S.items()})), flush=True)


def compare(name, d, files):
    a = Part(name, f"{d}/{name}_now.stl"); C0, _, S0, V0 = a.solve(a.V); g = lambda V: round(V.sum() * a.h ** 3 * a.rho / 1000, 3); print(name, "now", g(V0), "g", {k: "%.2f MPa" % v for k, v in S0.items()})
    for f in files: b = Part(name, f); C, _, S, V = b.solve(b.V); print(os.path.basename(f), g(V), "g", {k: "%d (%.2f MPa)" % (round(C0[k] / C[k] * 100), S[k]) for k in C}, flush=True)


if __name__ == "__main__":
    c = sys.argv[1]
    if c == "stl":
        d = sys.argv[2]; ex = lambda wp, f: m.cq.exporters.export(wp, f, tolerance=.02, angularTolerance=.15)
        now = {p[0]: p[1] for p in m.build(with_body=False)}; L = dict(m.LIGHT); m.LIGHT.clear(); full = {p[0]: p[1] for p in m.build(with_body=False)}; m.LIGHT.update(L)
        for k in PARTS:
            ex(now[k], f"{d}/{k}_now.stl"); fu = full[k]
            if k == "crash_box": fu = fu.union(m.lamp_board_front())
            if k == "pod_housing": fu = fu.union(m.lamp_board_rear().union(m.box(m.REAR_LED_X - 1.0, m.REAR_LED_X + 0.8, -12.4, 12.4, m.TAIL_Z + 3.3, m.TAIL_Z + 4.5)))
            if k == "cockpit_module":                                                              # the two side guards without slots
                s, zt = m.SIDE, m.DECK_Z + m.DECK_T; pl = lambda q, y, a: m.cq.Workplane("XZ").polyline(q).close().extrude(-a).translate((0, y, 0))
                fu = fu.union(pl([(s["x0"] + 3.4, s["z0"]), (s["x1"] - 1.6, s["z0"]), (s["x1"], s["z0"] + 2.6), (s["x1"], zt), (s["x0"], zt), (s["x0"], zt - 2.4)], s["y0"], s["y1"] - s["y0"]))
                fu = fu.union(pl([(20.6, 4.7), (33.0, 4.7), (33.0, 17.4), (29.0, 17.4), (18.0, 13.8), (18.0, 11.4)], -17.05, 1.0))
            ex(fu, f"{d}/{k}_full.stl"); print(k, round(now[k].val().Volume() if len(now[k].vals()) == 1 else sum(v.Volume() for v in now[k].vals())), round(sum(v.Volume() for v in fu.vals())))
    elif c == "run": run(sys.argv[2], sys.argv[3], float(sys.argv[4]) if len(sys.argv) > 4 else 1.0)
    else: compare(sys.argv[2], sys.argv[3], sys.argv[4:])
