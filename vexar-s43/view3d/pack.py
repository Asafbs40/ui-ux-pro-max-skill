"""Shared by build_car.py and build_track.py: triangles -> decimated, creased normals, quantised, gzipped; then one self-contained HTML file (three.js inside, opens offline)."""
import base64, gzip, json, os, subprocess
import bpy
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
NODE = os.environ.get("NODE_DIR", os.path.join(HERE, "node_modules"))      # needs: npm i three esbuild


def simplify(v, f, target=None, crease=35.0):
    """Collapse to about `target` triangles, then split normals at `crease` degrees. Returns vertices, normals, faces."""
    me = bpy.data.meshes.new("m"); me.from_pydata(np.asarray(v, float).tolist(), [], np.asarray(f).tolist()); me.validate(); me.update()
    if target and len(f) > target * 1.1:
        o = bpy.data.objects.new("o", me); bpy.context.scene.collection.objects.link(o)
        w = o.modifiers.new("w", "WELD"); w.merge_threshold = 1e-3
        m = o.modifiers.new("d", "DECIMATE"); m.ratio = target / len(f); dg = bpy.context.evaluated_depsgraph_get(); me2 = bpy.data.meshes.new_from_object(o.evaluated_get(dg)); bpy.data.objects.remove(o); me = me2
    me.polygons.foreach_set("use_smooth", [True] * len(me.polygons)); me.set_sharp_from_angle(angle=np.radians(crease)); me.calc_loop_triangles()
    n = len(me.loop_triangles); V = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get("co", V); V = V.reshape(-1, 3)
    F = np.empty(n * 3, np.int32); me.loop_triangles.foreach_get("vertices", F); L = np.empty(n * 3, np.int32); me.loop_triangles.foreach_get("loops", L)
    N = np.empty(len(me.loops) * 3, np.float32); me.corner_normals.foreach_get("vector", N); N = N.reshape(-1, 3)[L]; bpy.data.meshes.remove(me)
    return weld(V, N, F)


def weld(V, N, F):
    """One vertex per (position, normal) pair. N is per corner."""
    F = np.asarray(F).reshape(-1); key = np.c_[F, np.round(np.asarray(N).reshape(-1, 3) * 200).astype(np.int32)]
    _, i, inv = np.unique(key, axis=0, return_index=True, return_inverse=True)
    return np.asarray(V)[F[i]], np.asarray(N).reshape(-1, 3)[i], inv.reshape(-1, 3)


def liveries(wd, ld, size, budget=None, outer=False):
    """The car of the livery set for three.js: meshes and, for every livery, its picture and its loose colours."""
    import io, sys; from glob import glob
    sys.path.insert(0, os.path.join(HERE, "..", "cad", "render")); from livery_atlas import atlas
    M, P = atlas(wd, ld, simplify, size, budget, outer); L = []
    for js in sorted(glob(os.path.join(ld, "0*.json"))):
        k = os.path.basename(js)[:-5]; q = json.load(open(js)); b = io.BytesIO(); P[k].save(b, "WEBP", quality=88); L.append(dict(k=k[3:], n=q["n"], sp=q["sp"], c=q["body"], rim=q["rim"], nut=q["nut"], r=q["fin"][0], m=q["fin"][1], img="data:image/webp;base64," + base64.b64encode(b.getvalue()).decode()))
    return M, L


class Pack:
    def __init__(self): self.buf, self.meta, self.tris = [], [], 0
    def _put(self, a):
        off = sum(map(len, self.buf)); b = a.tobytes(); b += b"\0" * (-len(b) % 4); self.buf.append(b); return off
    def add(self, V, N, F, uv=None, **meta):
        """Positions 16 bit in the part's own box, normals 16 bit, indices 16 or 32 bit. Delta-coded so that gzip works."""
        lo, hi = V.min(0), V.max(0); sp = np.maximum(hi - lo, 1e-6); q = np.round((V - lo) / sp * 65535).astype(np.int64)
        d = lambda a: np.diff(a, axis=0, prepend=np.zeros((1, a.shape[1]), a.dtype))
        if uv is not None: meta["uv"] = self._put(d(np.round(np.clip(uv, 0, 1) * 65535).astype(np.int64)[:, [0, 1]]).T.astype(np.uint16)) if len(uv) else 0
        I = F.reshape(-1).astype(np.int64); di = np.diff(I, prepend=0)
        self.meta.append(dict(meta, n=len(V), t=len(F), lo=[round(float(x), 4) for x in lo], sp=[round(float(x), 5) for x in sp], p=self._put(d(q).T.astype(np.uint16)), nn=self._put(np.round(N * 32767).astype(np.int16).T >> 4 << 4), i=self._put(di.astype(np.int32)))); self.tris += len(F)
    def html(self, js, css, title, data, out):
        z = base64.b64encode(gzip.compress(b"".join(self.buf), 9)).decode()
        env = dict(os.environ, NODE_PATH=NODE)
        code = subprocess.run([os.path.join(NODE, ".bin", "esbuild"), os.path.join(HERE, js), "--bundle", "--minify", "--format=iife", "--target=es2020", "--legal-comments=eof"], env=env, capture_output=True, text=True); assert code.returncode == 0, code.stderr
        js_ = code.stdout.replace("</script", "<\\/script")
        meta = json.dumps(dict(data, meshes=self.meta), ensure_ascii=False).replace("</", "<\\/")
        doc = f"""<!DOCTYPE html>
<html lang="he" dir="rtl"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover"><title>{title}</title><style>{open(os.path.join(HERE, css)).read()}</style></head>
<body><div id="app"></div><script id="meta" type="application/json">{meta}</script><script id="geo" type="text/plain">{z}</script><script>{js_}</script></body></html>"""
        open(out, "w").write(doc); print("@", out, "%.1f MB" % (len(doc.encode()) / 1e6), self.tris, "triangles")
