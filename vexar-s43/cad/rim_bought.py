"""Rims for a bought tyre (16 outside): <venv python> rim_bought.py <out dir> [tyre inside, 11.36] [tyre width, 6.3]
Bearings (front, 2 x 682), brass hex hub (rear), nut and axles stay as in s43v2.py: the tyre's offset sits in the rim, front 0.4 in, rear 0.4 out, so no chassis part
changes. Left and right are the same part. Drawn so that both MJF PA12 (first car, trial) and SLM Al6061 can make it: every load wall >= 1.5, the face relief >= 0.8.
Also measures the rims against everything near them, over the steering and the bump travel."""
import json, math, os, sys, tempfile
import cadquery as cq, numpy as np, trimesh
from scipy.spatial import cKDTree
import s43v2 as m

OUT = sys.argv[1]; DI = float(sys.argv[2]) if len(sys.argv) > 2 else 11.36; W = float(sys.argv[3]) if len(sys.argv) > 3 else 6.3
RD = round(DI + .24, 2)                          # 2 % stretch: the rubber grips the seat, a drop of CA holds it
OFF = {"front": -.4, "rear": .4}; WALL, LIP, WIN = 1.5, 1.0, 1.0
cyl = lambda d, a, b: cq.Workplane("XZ").circle(d / 2).extrude(-(b - a)).translate((0, a, 0))


def rim(front):
    """Axis y, wheel centre plane of the CAD at y 0, outside at +y."""
    o = OFF["front" if front else "rear"]; back, lip = max(o - W / 2 + .2, -2.35), o + W / 2 - .15; face = lip - .6; ri = RD / 2 - LIP
    r = cyl(RD, back, lip).edges().chamfer(.2).cut(cyl(RD - 2 * WALL, back - 1, m.RIM_BACK_IN)).cut(cyl(2 * ri, face, 9))
    r0, r1 = 3.3, ri - .1; w0, w1 = .92, 1.10      # twelve blades, short windows between them, as on the league rim
    w = cq.Workplane("XZ").polyline([(-w0 / 2, r0), (w0 / 2, r0), (w1 / 2, r1), (-w1 / 2, r1)]).close().extrude(-9).edges("|Y").fillet(.28).translate((0, face - WIN, 0))
    for i in range(m.RIM_N): r = r.cut(w.rotate((0, 0, 0), (0, 1, 0), i * 360 / m.RIM_N))
    r = r.cut(cyl(m.NUT_POCKET, m.nut_seat(0, 1, front), 9))
    if front: return r.cut(cyl(5.0, -1.4, 9)).cut(cyl(4.4, -9, 9)).cut(cyl(5.0, -9, -1.8))      # both 682 go in from outside, against a 0.4 step that holds their outer races: the wheel cannot walk off the bearings. Step 4.4, knuckle boss 4.0 (a cone from there on)
    hx = cq.Workplane("XZ").polygon(6, 4.05 / math.cos(math.pi / 6)).extrude(-(m.HUB_END + 9)).translate((0, -9, 0))
    return r.cut(hx).cut(cyl(2.1, -9, 9))


def mesh(w, tol=.01):
    f = tempfile.mktemp(".stl"); cq.exporters.export(w, f, tolerance=tol, angularTolerance=.1); g = trimesh.load(f); os.remove(f); return g


def gaps(R):
    B = {n: w for n, w, _, _ in m.build(with_body=False)}; near = {}
    skip = ("rim", "tyre", "cap", "spokepaint", "wire", "bearings_front", "stub", "rear_axle", "rear_hub", "letters", "shell")
    for n, w in B.items():
        if n.startswith(skip) or n.startswith("knuckle_R"): continue
        g = mesh(w, .02); near[n] = cKDTree(trimesh.sample.sample_surface(g, int(min(max(g.area / .006, 3000), 700000)), seed=0)[0])
    T = trimesh.transformations.rotation_matrix; res = {}
    for pos, g in R.items():
        p0 = trimesh.sample.sample_surface(g, 40000, seed=0)[0]
        for s in (1, -1):
            p = p0 * [1, s, 1] + [0 if pos == "front" else m.WB, s * (m.TRACK_F if pos == "front" else m.TRACK_R) / 2, m.AZ]
            for st in ((-25, -12, 0, 12, 25) if pos == "front" else (0,)):
                q = trimesh.transform_points(trimesh.transform_points(p, T(math.radians(st), (0, 0, 1), (0, s * m.KP_Y, 0))), T(math.radians(4), (0, 1, 0), (0, s * m.KP_Y, m.KP_PIVOT_Z))) if pos == "front" else p
                for dz in (0, m.BUMP) if pos == "front" else (0,):
                    for n, t in near.items():
                        if n.startswith("knuckle") and (st or dz or s < 0): continue      # it turns and rises with the wheel
                        d = float(t.query(q + [0, 0, dz], distance_upper_bound=1.2)[0].min())
                        if d < res.get((pos, n), (1.1,))[0]: res[pos, n] = (round(d, 2), s, st, dz)
    return res


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True); R = {}
    for pos in ("front", "rear"):
        w = rim(pos == "front"); f = f"{OUT}/rim_{pos}_16x{W}_seat{RD}__x2"; cq.exporters.export(w, f + ".step"); g = mesh(w); R[pos] = g.copy()
        g.apply_transform(trimesh.transformations.rotation_matrix(math.pi / 2, (1, 0, 0))); g.apply_translation(-g.bounds[0]); g.export(f + ".stl")
        print(pos, "closed", g.is_watertight, "bodies", len(g.split(only_watertight=False)), "size", g.extents.round(2).tolist(), "PA12 %.2f g, Al %.2f g" % (g.volume * 1.01e-3, g.volume * 2.7e-3))
    for k, v in sorted(gaps(R).items(), key=lambda i: i[1][0]): print("gap", k, v)
