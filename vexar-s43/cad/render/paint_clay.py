"""Clay paint for any shell STL (shell-STL frame): white, with the curvature shaded grey so the forms read.
Owner rule 2026-12-22: the shell is unbranded, plain white, curves emphasised in grey.

    VEXAR_PAINT_SRC=../ref/GX1.stl python render/paint_clay.py     # writes render/paint.js (temporary)

Grey = how far each vertex sits off a Laplacian-smoothed copy of the surface (creases, feature lines, lamp
and vent edges darken; broad panels stay white). VEXAR_CLAY_IT (25) smoothing passes, VEXAR_CLAY_K (0.35) mm
for full grey, VEXAR_CLAY_MAX (0.55) the darkest shade.
"""
import base64
import os
import sys
import numpy as np
import trimesh

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
YF_STL, BODY_DZ = 26.25, 0.5                       # = s43v2.YF_STL / BODY_DZ (no CAD import needed here)
src = os.environ.get("VEXAR_PAINT_SRC") or os.path.join(os.path.dirname(HERE), "ref", "V2.stl")
MAXF = int(os.environ.get("VEXAR_CLAY_FACES", 160000))
IT, K, MX = int(os.environ.get("VEXAR_CLAY_IT", 25)), float(os.environ.get("VEXAR_CLAY_K", 0.35)), float(os.environ.get("VEXAR_CLAY_MAX", 0.55))
m = trimesh.load(src, process=False)
key = np.round(np.asarray(m.vertices), 4)
u, inv = np.unique(key, axis=0, return_inverse=True)
sm = trimesh.Trimesh(u, inv.reshape(-1)[m.faces], process=False)        # welded
n0 = sm.vertex_normals.copy()
sv = sm.copy()
trimesh.smoothing.filter_laplacian(sv, lamb=0.5, iterations=IT, volume_constraint=False)   # no global rescale: only local creases count
dv = np.einsum("ij,ij->i", sm.vertices - sv.vertices, n0)
g = np.clip(np.abs(dv) / K, 0, 1) ** 0.8
shade = 1 - MX * g
if len(sm.faces) > MAXF:              # display copy (a 35 MB paint.js chokes the browser): shade on the full mesh, then decimate
    import fast_simplification
    from scipy.spatial import cKDTree
    vv, ff = fast_simplification.simplify(np.asarray(sm.vertices, np.float32), np.asarray(sm.faces, np.int32), 1 - MAXF / len(sm.faces))
    dm = trimesh.Trimesh(vv, ff, process=True)
    trimesh.repair.fix_normals(dm)                                       # decimation leaves mixed winding: black facets
    shade = shade[cKDTree(sm.vertices).query(dm.vertices)[1]]
    sm = dm
nrm = sm.copy()
trimesh.smoothing.filter_taubin(nrm, iterations=8)
F = sm.faces
tri = sm.vertices[F].reshape(-1, 3)
X, Y, Z = tri.T
N = nrm.vertex_normals[F].reshape(-1, 3)
base = np.array([240, 240, 238.0])
col = base[None, :] * np.repeat(shade[F].reshape(-1), 1)[:, None]
vc = 255.0 * (col / 255.0) ** 2.2                                       # glTF vertex colours are linear
cm = trimesh.Trimesh(np.c_[Y - YF_STL, -X, Z + BODY_DZ], np.arange(len(tri)).reshape(-1, 3), process=False)
cm.vertex_normals = np.c_[N[:, 1], -N[:, 0], N[:, 2]]
cm.visual = trimesh.visual.ColorVisuals(cm, vertex_colors=np.c_[vc, np.full(len(vc), 255)].astype(np.uint8))
glb = cm.export(file_type="glb", include_normals=True)
open(os.path.join(HERE, "paint.js"), "w").write('window.VEXAR_CLAY=1;window.VEXAR_PAINT="%s";' % base64.b64encode(glb).decode())
print("paint.js", len(glb) // 1024, "kB,", len(cm.faces), "faces, grey p50/p95 %.2f/%.2f" % tuple(np.percentile(1 - shade, [50, 95])))
