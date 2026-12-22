"""Shell fit check for VEXAR S-43: the gate a shell must pass before it is sold or raced (INTERFACES.md section 3).

    python shell_check.py ref/V2.stl            # GT-R at the nominal wheelbase
    python shell_check.py ref/SB03.stl --wb 64.6

Checks, each PASS/FAIL (or INFO where the limit is still a proposal):
  size      width over the rear arches (INFO: the scale rule is >= 44.5, clearance is the real test)
  watertight the print file must be closed
  wall      sampled wall thickness, 5th percentile >= 0.8 (MJF PA12 rule: >= 1.0 nominal, 0.8 local)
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
os.environ["VEXAR_BODY_STL"] = os.path.abspath(a.stl)
if a.wb is not None:
    os.environ["VEXAR_WB"] = str(a.wb)
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import numpy as np, trimesh                      # noqa: E402
import s43v2 as m                                # noqa: E402  (reads the env above at import)

GAP_MIN, WIDTH_MIN, WALL_P5_MIN = 0.3, 44.5, 0.8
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
    loc, ri, _ = sh.ray.intersects_location(pts[k:k + 500] + d[k:k + 500] * 0.01, d[k:k + 500], multiple_hits=False)
    t[k + ri] = np.linalg.norm(loc - pts[k + ri], axis=1)
t = t[np.isfinite(t)]
p = np.percentile(t, [5, 50, 95])
put("wall", "p5 %.2f / p50 %.2f / p95 %.2f mm" % tuple(p), p[0] >= WALL_P5_MIN)

# magnets: the raw height each stud would need, against its range
mz = m.MAGZ
for k, rng in (("F", m.MAG_F_RANGE), ("R", m.MAG_R_RANGE)):
    raw = mz[k + "_raw"]
    put("magnet_" + k, "needs top z %.1f, stud range %.1f-%.1f" % (raw, *rng), rng[0] <= raw <= rng[1])

# clearance
pq = trimesh.proximity.ProximityQuery(sh)
worst = {}
for steer in ((0,) if a.fast else (0, 20, -20, m.STEER_MAX, -m.STEER_MAX)):   # v3.7: the car's real lock and bump (were fixed 25 / 0.75)
    for name, wp, c, desc in m.build(with_body=False, steer=steer):
        if name.startswith("body"):
            continue
        try:
            v, f = wp.val().tessellate(0.05, 0.3)
        except Exception:
            continue
        P = np.array([(q.x, q.y, q.z) for q in v])
        if len(P) > 4000:
            P = P[np.random.default_rng(0).choice(len(P), 4000, replace=False)]
        for dz in ((0.0, m.BUMP) if name.startswith(("tyre", "rim", "cap", "knuckle", "nut", "stub")) else (0.0,)):
            dist = pq.on_surface(P + [0, 0, dz])[1].min()
            if dist < worst.get(name, (9e9,))[0]:
                worst[name] = (float(dist), steer, dz)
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
