"""Shell fit check for VEXAR S-43: the gate a shell must pass before it is sold or raced (INTERFACES.md section 3).

    python shell_check.py ref/V2.stl            # GT-R at the nominal wheelbase
    python shell_check.py ref/SB03.stl --wb 64.6

Checks, each PASS/FAIL (or INFO where the limit is still a proposal):
  size      width over the rear arches (INFO: the scale rule is >= 44.5, clearance is the real test)
  watertight the print file must be closed
  wall      sampled wall thickness, 5th percentile >= 1.0 (JLC3DP rule for MJF PA12)
  mass      PA12 mass (proposal, INFO only)
  magnets   strike plates in reach of the adjustable studs, front and rear
  clearance every chassis part to the shell at steer 0 / +-20 / +-STEER_MAX (the GT-R arch is tightest at 20-22 deg), wheels also at the car's bump travel (BUMP): >= 0.3
  camera    share of the 55 deg FPV view the shell covers (INFO: the GT-R V2 reference is ~42 %)
Writes a JSON report next to the STL (<name>_check.json). Exit code 1 if any check fails.
Clearance is the unsigned distance to the shell surface: a part that crosses the wall shows as ~0, so it still fails.
"""
import argparse, json, os, sys

ap = argparse.ArgumentParser()
ap.add_argument("stl")
ap.add_argument("--wb", type=float, default=None, help="wheelbase to check at (59-66); default: nominal")
ap.add_argument("--fast", action="store_true", help="steer 0 only (quick look, not a sign-off)")
a = ap.parse_args()
os.environ["VEXAR_BODY_STL"] = os.path.abspath(a.stl)      # s43v2 picks the matching chassis (track, cover, rims) from the FILE NAME: WR1*.stl, GX1*.stl ...
if a.wb is not None:
    os.environ["VEXAR_WB"] = str(a.wb)
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import numpy as np, trimesh                      # noqa: E402
import s43v2 as m                                # noqa: E402  (reads the env above at import)

GAP_MIN, WIDTH_MIN, WALL_P5_MIN = 0.3, 44.5, 1.0        # wall: JLC3DP MJF PA12 wants 1.0 (was 0.8)
sh = m.body_mesh()
V = sh.vertices
res, ok = {"stl": os.path.basename(a.stl), "wb": m.WB}, True


def put(key, value, passed=None, note=""):
    global ok
    res[key] = {"value": value, "result": "INFO" if passed is None else ("PASS" if passed else "FAIL"), "note": note}
    if passed is False:
        ok = False
    print("%-10s %-5s %s %s" % (key, res[key]["result"], value, note))


# size and mass
L, W, H = np.ptp(V[:, 0]), np.ptp(V[:, 1]), V[:, 2].max()
rear = V[np.abs(V[:, 0] - m.WB) < 8]
put("size", "L %.1f W %.1f top %.1f, width over rear arches %.1f" % (L, W, H, np.ptp(rear[:, 1])), None,
    "scale rule >= %.1f; the clearance check below is the real test" % WIDTH_MIN)
put("watertight", sh.is_watertight, sh.is_watertight)
put("mass", "%.1f g PA12" % (abs(sh.volume) * 1.01e-3), None, "proposal <= 12 g for the GT-R class")

# wall thickness: from area-weighted surface samples, cast inward along -normal to the next wall
pts, fi = trimesh.sample.sample_surface(sh, 6000, seed=1)
d = -sh.face_normals[fi]
t = np.full(len(pts), np.inf)
for k in range(0, len(pts), 500):                 # chunked: a 400k-face mesh without embree runs out of memory
    loc, ri, ti = sh.ray.intersects_location(pts[k:k + 500] + d[k:k + 500] * 0.01, d[k:k + 500], multiple_hits=False)
    ln = np.linalg.norm(loc - pts[k + ri], axis=1)
    wall = (sh.face_normals[ti] * d[k + ri]).sum(1) > 0.7      # v4.5: a wall has two faces that look away from each other; a ray across an edge or a corner measures no wall
    t[k + ri[wall]] = ln[wall]
t = t[np.isfinite(t)]
p = np.percentile(t, [5, 50, 95])
put("wall", "p5 %.2f / p50 %.2f / p95 %.2f mm, %.1f %% under 0.95" % (*p, 100 * (t < 0.95).mean()), p[0] >= WALL_P5_MIN)

# magnets: the raw height each stud would need, against its range
mz = m.MAGZ
for k, rng in (("F", m.MAG_F_RANGE), ("R", m.MAG_R_RANGE)):
    raw = mz[k + "_raw"]
    put("magnet_" + k, "needs top z %.1f, stud range %.1f-%.1f" % (raw, *rng), rng[0] <= raw <= rng[1])

# lamps: every LED must look straight out through its hole, and see a cone of light round it
if len(m.LAMP_F) > 1:
    rows = []
    for name, L in (("front", [((m.LED_X - .6, k * y, z), -1) for y, z in m.LAMP_F for k in (1, -1)]), ("rear", [((m.REAR_LED_X + dx + .6, k * y, z), 1) for y, z, dx in m.LAMP_R for k in (1, -1)])):
        open_deg = []
        for o, sx in L:
            for deg in range(0, 41):
                w = np.linspace(0, 2 * np.pi, 16, endpoint=False); r = np.tan(np.radians(deg)); D = np.c_[np.full(16, float(sx)), r * np.cos(w), r * np.sin(w)]
                if sh.ray.intersects_any(np.repeat([o], 16, 0), D).any(): break
            open_deg.append(deg - 1)
        rows.append((name, min(open_deg)))
    put("lamps", ", ".join("%s: LED free to %d deg" % q for q in rows), min(q[1] for q in rows) >= 5, "clear cone round the axis of each LED, smallest of four")

# openings: every intake of WR-1 must be a real hole. Straight ones: free share of rays through the opening, 6 mm deep; mouths with a throat: rays must get in at the mouth and up the throat
if m._SHELL == "WR1":
    import shell_wr1 as W, shapely
    def free(P, D, depth):
        P, D = np.asarray(P, float) * W.S, np.repeat([D], len(P), 0).astype(float); hit = np.zeros(len(P), bool); loc, ri, _ = sh.ray.intersects_location(P, D); dd = np.linalg.norm(loc - P[ri], axis=1); hit[ri[dd < depth]] = True
        return 100 * (1 - hit.mean())
    def pts(shape, n=400):
        a, b, c_, d_ = shape.bounds; q = np.random.default_rng(0).uniform((a, b), (c_, d_), (4 * n, 2)); return q[shapely.contains_xy(shape, *q.T)][:n]
    yz = lambda s, x: [(x, *q) for q in pts(s)]; T = W.THROATS
    share = {"grille": free(yz(W.GRILLE, -1.0), (1, 0, 0), 10), "lower intake": free(yz(W.INTAKE, -1.0), (1, 0, 0), 10), "bumper ducts": free(yz(W.B2(W.DUCT), -1.0), (1, 0, 0), 8), "rear screen gaps": max(free([(2.60 + (1.235 - z) * 1.82, y, z) for y in np.linspace(-.28, .28, 24) for z in np.linspace(1.02, 1.20, 60)], (-1, 0, -q), 13) for q in (0., .15, .3)), "front wing slots": free([(q[0], .95, q[1]) for q in pts(W.FEND_S)], (0, -1, 0), 6), "rear quarters": free([(q[0], .95, q[1]) for q in pts(W.GILLS_ALL)], (0, -1, 0), 12), "side intakes": free([(q[0], .95, q[1]) for q in pts(W.si_slot())], (0, -1, 0), 6), **{"bonnet vents " + n_: free([(q[0] + .042, q[1], .955) for q in pts(v_)], (-.5, 0, -1), 4) for n_, v_ in zip(("outer", "inner"), W.VENTS)}}
    for k, (y, x, z), z1 in (("bonnet scoops", T[0], W.SM),):
        import shapely.geometry as sg
        share[k] = min(free(yz(sg.box(y[0] + .01, z1 + .004, y[1] - .01, z[1] - .004), x[0] - .10), (1, 0, 0), .10 * W.S + .6), free([(*q, z[0] - .01) for q in pts(sg.box(x[0] + .01, y[0] + .01, x[1] - .01, y[1] - .01))], (0, 0, 1), (z1 - z[0]) * W.S))
    put("openings", ", ".join("%s %.0f %%" % q for q in share.items()), min(share.values()) > 25, "free area of each intake, bars and emblem counted as closed")

# clearance
near = sh
if len(sh.faces) > 60000 and sh.is_watertight:      # distances only: the same skin within 0.01 mm, with far fewer triangles
    import manifold3d as m3
    q = m3.Manifold(m3.Mesh(np.asarray(sh.vertices, np.float32), np.asarray(sh.faces, np.uint32))).simplify(0.01).to_mesh()
    if len(q.tri_verts):
        near = trimesh.Trimesh(q.vert_properties[:, :3], q.tri_verts, process=False)
print("           clearance measured on %d of %d faces" % (len(near.faces), len(sh.faces)))
pq = trimesh.proximity.ProximityQuery(near)
from scipy.spatial import cKDTree
cloud = cKDTree(np.r_[trimesh.remesh.subdivide_to_size(near.vertices, near.faces, 0.25, max_iter=12)[0]])


def gap(Q):
    """Exact smallest distance from the points Q to the shell: a dense vertex cloud picks the 60 nearest points, the triangles decide."""
    d = cloud.query(Q, distance_upper_bound=1.7)[0]      # inf = farther than that: a part in the middle of the car costs nothing
    return min(d.min(), 1.7) if d.min() > 1.5 else pq.on_surface(Q[np.argsort(d)[:40]])[1].min()      # far parts: the cloud (within 0.13 mm) is enough


MOVES = ("tyre", "rim", "cap", "knuckle", "stub", "bearings_front", "tie_rods", "rack_bar", "servo_slider", "letters", "spokepaint")


def scan(steer):
    """Smallest gap per part at one steering angle, wheels and axles also at full bump."""
    worst = {}
    if steer:
        os.environ["VEXAR_NO_HARNESS"] = "1"                       # wires do not steer: they are measured once, at 0
    for name, wp, c, desc in m.build(with_body=False, steer=steer):
        if name.startswith("body") or (steer and not name.startswith(MOVES)):
            continue
        P = []
        for shp in wp.vals():                     # v4.5: every solid of the part (it used to be the first one only)
            try:
                v, f = shp.tessellate(0.05, 0.3)
            except Exception:
                continue
            q = np.array([(p.x, p.y, p.z) for p in v])
            if len(q):                            # v4.5: points all over the faces; corners alone missed a 0.04 gap on a flat wall
                P += [q, trimesh.sample.sample_surface(trimesh.Trimesh(q, np.array(f), process=False), 3000 // max(1, len(wp.vals())) + 200, seed=0)[0]]
        if not P:
            continue
        P = np.concatenate(P)
        for dz in ((0.0, m.BUMP) if name.startswith(("tyre", "rim", "cap", "knuckle", "nut", "stub")) else (0.0,)):
            dist = gap(P + [0, 0, dz])
            if dist < worst.get(name, (9e9,))[0]:
                worst[name] = (float(dist), steer, dz)
    return worst


import multiprocessing as mp
angles = (0,) if a.fast else (0, 10, -10, 20, -20, m.STEER_MAX, -m.STEER_MAX)      # +-10 added 2026-12-27: the lower rear edge of the front arch is tightest there; v3.7: the car's real lock and bump (were fixed 25 / 0.75)
pq.on_surface(np.zeros((1, 3)))      # build the search tree once, before the fork
with mp.get_context("fork").Pool(min(3, len(angles))) as pool:
    parts = pool.map(scan, angles, chunksize=1)
worst = {n: min((w[n] for w in parts if n in w), key=lambda q: q[0]) for n in {n for w in parts for n in w}}
tight = sorted(worst.items(), key=lambda kv: kv[1][0])[:8]
res["tightest"] = [{"part": n, "gap": round(g, 2), "steer": s, "bump": dz} for n, (g, s, dz) in tight]
for n, (g, s, dz) in tight:
    print("           %-26s gap %.2f  steer %+d bump %.2f" % (n, g, s, dz))
put("clearance", "min %.2f (%s)" % (tight[0][1][0], tight[0][0]), tight[0][1][0] >= GAP_MIN,
    "" if not a.fast else "steer 0 only")

# camera: lens and aim are fixed (do not move the camera); the shell has to live with them
lens = np.array([26.0, 0, 24.8])
Hf, Vf = np.radians(55), 2 * np.arctan(np.tan(np.radians(27.5)) * 0.75)
dirs = []
for vv in np.linspace(-1, 1, 60):
    for uu in np.linspace(-1, 1, 80):
        az, el = np.arctan(uu * np.tan(Hf / 2)), np.arctan(vv * np.tan(Vf / 2)) - np.radians(6)
        dirs.append([-np.cos(el) * np.cos(az), np.sin(az) * np.cos(el), np.sin(el)])
dirs = np.array(dirs)
hit = np.zeros(len(dirs), bool)
for k in range(0, len(dirs), 1500):
    hit[k:k + 1500] = sh.ray.intersects_any(np.repeat(lens[None], len(dirs[k:k + 1500]), 0), dirs[k:k + 1500])
put("camera", "%.1f %% of the view covered" % (100 * hit.mean()), None, "GT-R V2 reference ~42 %")

res["verdict"] = "PASS" if ok else "FAIL"
out = os.path.splitext(a.stl)[0] + "_check.json"
json.dump(res, open(out, "w"), indent=1)
print("verdict", res["verdict"], "->", out)
sys.exit(0 if ok else 1)
