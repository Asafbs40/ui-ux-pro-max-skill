"""Rolls the S-43 over the real ramps of the current track (track/track_plan.py) and reports the smallest gap
between the underside and the ground: approach (nose into a concave break), breakover (belly over a convex crest)
and departure (tail).

The underside comes from the built GLB (out_v2/VEXAR_S43_v2.glb): lowest point of every non-wheel part per 1 mm of
length, once for the bare chassis (the pass/fail result) and once with the shell. The ramps bend in plan, so a car on the
inside line climbs the same height over a shorter distance: three lines are rolled (inside, centre, outside; the car's edge
at the track edge). Front suspension: droop -0.3, static, full bump +0.75 (the body drops that much at the front axle).
Left/right twist of the bending ramp (about 0.15 mm at the wheels) is not in the gap: keep more than that.

Run: python ramp_check.py [v1]   (needs trimesh, numpy). "v1" = the old generic 10 % / 80 mm profile, sweeping R."""
import json
import math
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
WB, R_TYRE, AZ = 61.5, 8.0, 7.5      # 16 mm tyres since 2026-12-28; the axle stays at z 7.5, so the road is at z -0.5
GRADE, HEIGHT = 0.10, 80.0


SKIP = ("tyre", "rim", "cap_", "letters")
SHELL = ("body_ref",)


def underside(shell=True, glb=os.path.join(HERE, "..", "out_v2", "VEXAR_S43_v2.glb")):
    import trimesh
    sc = trimesh.load(glb)
    prof = {}
    for name in sc.graph.nodes_geometry:
        if name.startswith(SKIP + SHELL):
            continue
        T, gn = sc.graph[name]
        v = trimesh.transformations.transform_points(sc.geometry[gn].vertices, T)
        x, z = v[:, 0], v[:, 1]                       # glTF: x = CAD x (rearward), y = CAD z (up)
        b = np.floor(x).astype(int)
        order = np.lexsort((z, b))
        bu, first = np.unique(b[order], return_index=True)
        for bi, zi in zip(bu, z[order][first]):
            if zi < prof.get(int(bi), 99):
                prof[int(bi)] = float(zi)
    if shell:                                         # the current shell from ref/ (the GLB may still carry an older one), in chassis coordinates
        v = trimesh.load(os.environ.get("VEXAR_BODY_STL", os.path.join(HERE, "ref", "WR1.stl"))).vertices
        for bi, zi in zip(np.floor(v[:, 1] - 26.25).astype(int), v[:, 2] + 0.5):
            if zi < prof.get(int(bi), 99):
                prof[int(bi)] = float(zi)
    xs = np.array(sorted(prof), float)
    return xs + 0.5, np.array([prof[int(k)] for k in xs])


def ground(R):
    """Ground height along the direction of travel W (mm): flat, up 10 %, flat top, down 10 %,
    flat. Each break is a circular arc of radius R (vertical curve)."""
    a = math.atan(GRADE)
    run = HEIGHT / GRADE
    W = np.arange(-300, 2 * run + 1400, 0.25)
    w0, w1, w2, w3 = 0.0, run, run + 600, 2 * run + 600       # ramp foot, crest, crest, foot
    slope = np.zeros_like(W)
    slope[(W > w0) & (W < w1)] = GRADE
    slope[(W > w2) & (W < w3)] = -GRADE
    if R > 0:   # blend each break over its tangent length L = R * angle (constant curvature)
        L = R * a
        for wb, s0, s1 in ((w0, 0, GRADE), (w1, GRADE, 0), (w2, 0, -GRADE), (w3, -GRADE, 0)):
            m = (W > wb - L / 2) & (W < wb + L / 2)
            slope[m] = s0 + (s1 - s0) * (W[m] - (wb - L / 2)) / L
    g = np.concatenate([[0], np.cumsum((slope[1:] + slope[:-1]) / 2 * np.diff(W))])
    return W, g


def wheel_centre(Wc, W, g):
    """Height of a wheel centre at Wc resting on the profile (circle of R_TYRE on the ground)."""
    a, b = np.searchsorted(W, (Wc - R_TYRE + 1e-6, Wc + R_TYRE - 1e-6)); m = slice(a, b)
    return np.max(g[m] + np.sqrt(np.maximum(R_TYRE ** 2 - (W[m] - Wc) ** 2, 0)))


def run(R, bump, ux, uz, W, g, step=1.0):
    worst = (1e9, None, None)
    for Wf in np.arange(W[0] + 150, W[-1] - 300 if R is not None else W[-1] - 60, step):              # front axle position, driving +W
        hf = wheel_centre(Wf, W, g)
        Wr = Wf - WB
        for _ in range(3):                                     # rear axle a wheelbase behind, along the body
            hr = wheel_centre(Wr, W, g)
            th = math.atan2(hf - hr, Wf - Wr)
            Wr = Wf - WB * math.cos(th)
        # car point (x rearward, z up) -> world: front axle centre (Wf, hf) is car (0, AZ - bump)
        zc = uz - AZ - bump * (1 - ux / WB)               # bump: the body pivots down about the rear axle
        Pw = Wf - ux * math.cos(th) - zc * math.sin(th)
        Pz = hf - ux * math.sin(th) + zc * math.cos(th)
        gap = Pz - np.interp(Pw, W, g)
        i = int(np.argmin(gap))
        if gap[i] < worst[0]:
            worst = (float(gap[i]), float(ux[i]), float(Wf))
    return worst


def main_v1():
    ux, uz = underside()
    flat = float(uz.min()) + R_TYRE - AZ
    print(f"underside lowest point on flat ground: {flat:.2f} mm at x {ux[np.argmin(uz)]:.1f}")
    out = []
    for R in (0, 200, 400, 800, 1200, 1600):
        W, g = ground(R)
        row = {"R_mm": R}
        for bump in (-0.3, 0.0, 0.75):
            gap, x, wf = run(R, bump, ux, uz, W, g)
            where = "nose" if x < 0 else "tail" if x > WB else "belly"
            row[f"bump {bump:+.2f}"] = f"{gap:.2f} ({where} x {x:.0f})"
        out.append(row)
        print(row)


def track_profiles():
    """(ramp, line, W, height, steepest grade) along each ramp for the inside, centre and outside lines."""
    sys.path.insert(0, os.path.join(HERE, "..", "track"))
    import track_plan as T
    e_max = T.TW / 2 - 23.0
    so = (T.s + T.S_START) % T.LAP; o = np.argsort(so)
    for ramp, s0 in (("up", T.RAMP_UP0), ("down", T.RAMP_DN1 - T.RAMP_L)):
        s = np.arange(s0 - 300, s0 + T.RAMP_L + 300, 0.2)
        z = T._ramp(s - s0) if ramp == "up" else T._ramp(T.RAMP_DN1 - s)
        kap = np.interp(s, so[o], T.k[o], period=T.LAP)
        for line, e in (("inside", e_max), ("centre", 0.0), ("outside", -e_max)):
            f = 1 - np.sign(kap) * e * kap                     # length of the line per mm of centreline
            W = np.r_[0, np.cumsum((f[1:] + f[:-1]) / 2 * np.diff(s))]
            yield ramp, line, W, z, float(np.abs(np.gradient(z, W)).max())


def job(a):
    shell, ramp, line, bump, W, g, slope = a
    ux, uz = underside(shell)
    gap, x, _ = run(None, bump, ux, uz, W, g, step=2.0)
    return dict(part="with shell" if shell else "chassis", ramp=ramp, line=line, grade_pct=round(100 * slope, 1), bump=bump, gap_mm=round(gap, 2), at_x=round(x))


def main():
    from multiprocessing import Pool
    J = [(sh, r, l, b, W, g, m) for sh in (False, True) for r, l, W, g, m in track_profiles() for b in (-0.3, 0.0, 0.75)]
    with Pool(min(4, os.cpu_count() or 1)) as p:
        rows = p.map(job, J)
    for q in rows:
        print(q)
    worst = {part: {b: min(q["gap_mm"] for q in rows if q["part"] == part and q["bump"] == b) for b in (-0.3, 0.0, 0.75)} for part in ("chassis", "with shell")}
    flat = {part: round(float(underside(part != "chassis")[1].min()) + R_TYRE - AZ, 2) for part in worst}
    ok = min(worst["chassis"].values()) > 0.15
    print("flat ground:", flat, "worst:", worst, "PASS" if ok else "FAIL")
    json.dump(dict(flat_ground_mm=flat, worst_mm=worst, chassis_pass=ok, rows=rows), open(os.path.join(HERE, "..", "out_v2", "ramp_check.json"), "w"), indent=1)


if __name__ == "__main__":
    main_v1() if "v1" in sys.argv else main()
