# VEXAR S-43 DfAM check (own script): per-part process, watertightness, wall thickness by inward ray casting.
# Run from cad/: <venv python> dfam_check.py out.json
import sys, os, json, numpy as np, trimesh, tempfile
sys.path.insert(0, os.getcwd())
import s43v2 as m
parts = m.build(with_body=False)
# JLC3DP limits, read as search extracts of JLC's own pages on 2026-12-26 (the pages could not be opened from here; JLC's DFM at upload is the final word):
#   MJF PA12-HP  wall 1.0, hole 1.5, least part 5x5x5 or 10x2x2     jlc3dp.com/capabilities/3d-printing-service/multi-jet-fusion
#   SLM Al6061   wall 1.5 (2.0 recommended), least part 5x5x5          jlc3dp.com/help/article/aluminium6061
#   SLM TC4      wall 1.5, hole 1.5, least part 5x5x5               jlc3dp.com/events/titanium-tc4
#   MJF TPU      wall 1.0, hole 1.5    not at JLC (read 2026-12-30: TPU is FDM only, 30x30x15 and up): the tyre is a bought part, WHEELS_TYRES.md
RULE = {"SLM TC4": (1.5, 1.5, 5), "MJF PA12": (1.0, 1.5, 5), "MJF TPU": (1.0, 1.5, 5), "SLM Al6061": (1.5, 1.5, 5)}      # wall, hole, least part
PROC = {"front_bridge": "SLM TC4", "motor_cage": "SLM TC4", **{k: "MJF PA12" for k in ("crash_box", "servo_clamp", "knuckle_L", "knuckle_R", "rack_bar", "cockpit_module", "cockpit_cover", "harness_lid", "pod_housing")}}


RIM_BODY = lambda pos, side: m.rim(0.0 if pos == "front" else m.WB, side * (m.TRACK_F if pos == "front" else m.TRACK_R) / 2, side, pos == "front", face=False)


def proc(name, desc):
    return "SLM Al6061" if name.startswith("rim") else "MJF TPU" if name.startswith("tyre") else PROC.get(name)


def size_ok(e, least):
    a = sorted(e)
    return a[0] >= least - 0.01 or (a[2] >= 10 and a[1] >= 2 and a[0] >= 2)      # 5x5x5, or a stick of 10x2x2


out = []
for name, wp, col, desc in parts:
    p = proc(name, desc)
    if not p: continue
    if name.startswith("rim"):      # walls are judged on the body behind the face; the blades are 1.0 high relief on it, not walls
        _, pos, s = name.split("_"); wp = RIM_BODY(pos, 1 if s == "L" else -1)
    f = tempfile.mktemp(suffix=".stl")
    m.cq.exporters.export(wp, f, tolerance=0.01, angularTolerance=0.1)
    g = trimesh.load(f); os.remove(f)
    # wall thickness: ray from sampled face centres inward along -normal, first hit distance.
    # Faces are sampled with probability proportional to area, so the result is % of SURFACE AREA
    # below the rule (a plain triangle count over-weights finely meshed engraving).
    pa = g.area_faces / g.area_faces.sum()
    idx = np.random.default_rng(0).choice(len(g.faces), 6000, replace=True, p=pa)
    o = g.triangles_center[idx] - g.face_normals[idx] * 1e-4
    loc, ri, _ = g.ray.intersects_location(o, -g.face_normals[idx], multiple_hits=False)
    t = np.full(len(idx), np.inf); t[ri] = np.linalg.norm(loc - o[ri], axis=1)
    T0 = t; t = t[np.isfinite(t)]
    minw, hole, least = RULE[p]
    thin = (t < minw - 0.02).mean() * 100 if len(t) else 0
    if thin > 0.5:      # where: the thin spots: (x, y, z in 0.1 mm, ray axis)
        q = np.where(np.isfinite(T0) & (T0 < minw - 0.02))[0]; c = {}
        for k in q: c.setdefault((*map(int, np.round(o[k] / 1.5) * 15), "xyz"[int(np.argmax(np.abs(g.face_normals[idx[k]])))]), []).append(T0[k])
        print("   ", name, "; ".join(f"{k} n{len(v)} min {min(v):.2f} med {np.median(v):.2f}" for k, v in sorted(c.items(), key=lambda i: -len(i[1]))[:7]))
    out.append(dict(part=name, process=p, watertight=bool(g.is_watertight), vol_mm3=round(float(g.volume), 1),
                    bbox=[round(float(x), 1) for x in g.extents], wall_p02=round(float(np.percentile(t, 2)), 2) if len(t) else None,
                    size_ok=bool(size_ok(g.extents, least)), pct_below_min=round(float(thin), 1), min_wall_rule=minw, desc=desc))
json.dump(out, open(sys.argv[1], "w"), indent=1)
for r in out:
    flag = "!!" if r["pct_below_min"] > 2 or not r["size_ok"] or not r["watertight"] else "ok"
    print(f'{flag} {r["part"]:22s} {r["process"]:14s} wt={r["watertight"]!s:5s} vol={r["vol_mm3"]:8.1f} {"x".join(map(str, r["bbox"])):16s} size={"ok" if r["size_ok"] else "SMALL":5s} wall_p2={r["wall_p02"]} below_min={r["pct_below_min"]}% (rule {r["min_wall_rule"]})')
sys.exit(any(r["pct_below_min"] > 2 or not r["size_ok"] or not r["watertight"] for r in out))
