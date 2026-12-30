"""Reads a scene written by scene2.py and writes data from it (bpy).
    python export2.py <scene.blend> <out dir> dump       scene.pkl: every object as plain triangles in mm, for the 3D document (../../view3d/build_track.py)
    python export2.py <scene.blend> <out dir> measure    visibility.json: what share of each camera's picture each advertising panel fills (ray casting in the model, not a real broadcast)"""
import json, math, os, pickle, sys
import bpy, numpy as np
from mathutils import Vector as V
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, H); import track_plan as T
src, OUT, what = sys.argv[-3:]; bpy.ops.wm.open_mainfile(filepath=os.path.abspath(src)); sc = bpy.context.scene; dg = bpy.context.evaluated_depsgraph_get()
if what == "measure":
    out = {}; nx, ny = 240, 135
    for o in sc.objects: o.hide_viewport = o.hide_render or o.name.startswith("rail")      # clear fence
    bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get()
    for cid, x, y, z, t, fov, _ in T.CAMS:
        p = V((x, y, z)) / 1000; f = (V(t) / 1000 - p).normalized(); r = f.cross(V((0, 0, 1))).normalized() if cid != "C1" else V((1, 0, 0)); u = r.cross(f); tx = math.tan(math.radians(fov / 2)); hit = {}
        for j in range(ny):
            for i in range(nx):
                ok, _l, _n, k, o, _m = sc.ray_cast(dg, p, f + r * (tx * (2 * (i + .5) / nx - 1)) + u * (tx * ny / nx * (1 - 2 * (j + .5) / ny)))
                if ok and o.type == "MESH" and o.data.materials:
                    n = o.data.materials[o.data.polygons[k].material_index].name
                    if n.startswith("ad_"): hit.setdefault(n[3:], {}).setdefault(i, []).append(j)
        out[cid] = {k: dict(frame_pct=round(100 * sum(map(len, q.values())) / nx / ny, 2), px_high_1080=round(1080 / ny * float(np.percentile([len(v) for v in q.values()], 80)))) for k, q in sorted(hit.items())}; print("@", cid, out[cid], flush=True)
    json.dump(out, open(os.path.join(OUT, "visibility.json"), "w"), indent=1)
else:
    def col(m):
        if m is None: return ("none", (.5, .5, .5), 0, .6)
        b = next((n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)
        if b is None: e = next((n for n in m.node_tree.nodes if n.type == "EMISSION"), None); return (m.name, tuple(e.inputs[0].default_value)[:3] if e else (.5, .5, .5), 0, .6, tuple(e.inputs[0].default_value)[:3] if e else (0, 0, 0), 1.) if not e else (m.name, tuple(e.inputs[0].default_value)[:3], float(e.inputs[1].default_value), .6, tuple(e.inputs[0].default_value)[:3], 1.)
        g = lambda k: b.inputs[k]; bc = g("Base Color"); em = g("Emission Strength"); return (m.name, tuple(bc.default_value)[:3] + (("tex",) if bc.is_linked else ()), 0 if em.is_linked else float(em.default_value), float(g("Roughness").default_value), tuple(g("Emission Color").default_value)[:3], float(g("Alpha").default_value))
    out = []
    for ins in dg.object_instances:
        o = ins.object
        if o.type != "MESH" or o.hide_render: continue
        me = o.to_mesh(); me.calc_loop_triangles(); n = len(me.loop_triangles)
        if n:
            v = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get("co", v); f = np.empty(n * 3, np.int32); me.loop_triangles.foreach_get("vertices", f); mi = np.empty(n, np.int32); me.loop_triangles.foreach_get("material_index", mi)
            M = np.array(ins.matrix_world); out.append((o.name, ((v.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3]) * 1000).astype(np.float32), f.reshape(-1, 3), mi, [col(q.material) for q in o.material_slots]))
        o.to_mesh_clear()
    pickle.dump(out, open(os.path.join(OUT, "scene.pkl"), "wb")); print("@dump", len(out), sum(len(q[2]) for q in out))
