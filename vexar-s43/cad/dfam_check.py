# VEXAR S-43 DfAM check (own script): per-part process, watertightness, wall thickness by inward ray casting.
# Run from cad/: <venv python> dfam_check.py out.json
import sys, os, json, numpy as np, trimesh, tempfile
sys.path.insert(0, os.getcwd())
import s43v2 as m
parts = m.build(with_body=False)
def proc(name, desc):
    d = desc.lower()
    if "ti-6al-4v" in d or name.startswith("rim"): return "SLM Ti-6Al-4V"
    if "stock silicone" in d or "turned brass" in d: return None
    if name.startswith("tyre") or "tpu" in d: return "TPU 85A"
    if name.startswith("letters_") or "pad-printed" in d: return None
    if name.startswith("cap_"): return None      # stock M1.6 thin hexagon nut
    if "sla" in d: return "resin (SLA)"
    if "pa12" in d or "printed" in d: return "MJF PA12"
    return None
RULE = {"MJF PA12": (0.8, 1.5), "SLM Ti-6Al-4V": (0.4, 0.5), "TPU 85A": (1.0, 1.5), "resin (SLA)": (0.3, 0.5)}  # min wall, min hole (from additive-manufacturing + 3d-printing skills)
out = []
for name, wp, col, desc in parts:
    p = proc(name, desc)
    if not p: continue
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
    t = t[np.isfinite(t)]
    minw, hole = RULE[p]
    thin = (t < minw - 0.02).mean() * 100 if len(t) else 0
    out.append(dict(part=name, process=p, watertight=bool(g.is_watertight), vol_mm3=round(float(g.volume), 1),
                    bbox=[round(float(x), 1) for x in g.extents], wall_p02=round(float(np.percentile(t, 2)), 2) if len(t) else None,
                    pct_below_min=round(float(thin), 1), min_wall_rule=minw, desc=desc))
json.dump(out, open(sys.argv[1], "w"), indent=1)
for r in out:
    flag = "!!" if r["pct_below_min"] > 2 else "ok"
    print(f'{flag} {r["part"]:22s} {r["process"]:14s} wt={r["watertight"]!s:5s} vol={r["vol_mm3"]:8.1f} wall_p2={r["wall_p02"]} below_min={r["pct_below_min"]}% (rule {r["min_wall_rule"]})')
