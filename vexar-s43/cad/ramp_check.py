"""Rolls the S-43 (GT-R shell) over the bridge ramp profile and reports the smallest gap
between the underside and the ground: approach (nose into a concave break), breakover
(belly over a convex crest) and departure (tail).

The underside comes from the built GLB (out_v2/VEXAR_S43_v2.glb): lowest point of every
non-wheel part per 1 mm of length. Ramp: 10 % grade (track/README.md), 80 mm high, with the
breaks rounded to radius R (0 = sharp). Front suspension is checked at droop -0.3, static and
full bump +0.75 (the body drops that much at the front axle).

Run: python ramp_check.py   (needs trimesh, numpy)"""
import json
import math
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
WB, R_TYRE = 61.5, 7.5
GRADE, HEIGHT = 0.10, 80.0


def underside(glb=os.path.join(HERE, "..", "out_v2", "VEXAR_S43_v2.glb")):
    import trimesh
    sc = trimesh.load(glb)
    prof = {}
    for name in sc.graph.nodes_geometry:
        if name.startswith(("tyre", "rim", "cap_", "letters")):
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
    m = np.abs(W - Wc) < R_TYRE
    return np.max(g[m] + np.sqrt(np.maximum(R_TYRE ** 2 - (W[m] - Wc) ** 2, 0)))


def run(R, bump, ux, uz, W, g):
    worst = (1e9, None, None)
    for Wf in np.arange(-150, W[-1] - 300, 1.0):              # front axle position, driving +W
        hf = wheel_centre(Wf, W, g)
        Wr = Wf - WB
        for _ in range(3):                                     # rear axle a wheelbase behind, along the body
            hr = wheel_centre(Wr, W, g)
            th = math.atan2(hf - hr, Wf - Wr)
            Wr = Wf - WB * math.cos(th)
        # car point (x rearward, z up) -> world: front axle centre (Wf, hf) is car (0, R_TYRE - bump)
        zc = uz - R_TYRE - bump * (1 - ux / WB)               # bump: the body pivots down about the rear axle
        Pw = Wf - ux * math.cos(th) - zc * math.sin(th)
        Pz = hf - ux * math.sin(th) + zc * math.cos(th)
        gap = Pz - np.interp(Pw, W, g)
        i = int(np.argmin(gap))
        if gap[i] < worst[0]:
            worst = (float(gap[i]), float(ux[i]), float(Wf))
    return worst


def main():
    ux, uz = underside()
    flat = float(uz.min())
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
    json.dump(out, open(os.path.join(HERE, "..", "out_v2", "ramp_check.json"), "w"), indent=1)


if __name__ == "__main__":
    main()
