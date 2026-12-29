"""Work files for studio_wr1.py:   python studio_prep.py <WR1.stl or an OUTER=1 stl> <q0.pkl from shell_wr1_parts.py> <work dir>
Smooth, exact surface normals come from the shell's own field (shell_wr1.skin), so gloss reflections show the real curves and not mesh facets."""
import os, pickle, sys
import numpy as np, trimesh
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")); import shell_wr1 as W
stl, pkl, wd = sys.argv[1:4]; os.makedirs(wd, exist_ok=True)
t = trimesh.load(stl)
if t.extents.max() > 10: v = t.vertices; t.vertices = np.c_[v[:, 1] - W.YF_STL, -v[:, 0], v[:, 2] + W.BODY_DZ] / W.S
v, f = np.asarray(t.vertices), np.asarray(t.faces); g = W.classify(t.triangles_center)
e = .0035; a = np.abs(v[:, 1]); F = lambda dx, dy, dz: W.skin(v[:, 0] + dx, np.abs(a + dy), v[:, 2] + dz)
n = np.c_[F(e, 0, 0) - F(-e, 0, 0), (F(0, e, 0) - F(0, -e, 0)) * np.sign(v[:, 1]), F(0, 0, e) - F(0, 0, -e)]; n /= np.linalg.norm(n, axis=1)[:, None] + 1e-12
fn = t.face_normals; ln = n[f]; ok = np.einsum("ijk,ik->ij", ln, fn) > .80; import shapely                                     # the boot relief is a crisp cut, not part of the smooth field: true facet normals there
d = t.triangles_center - W.REAR_C; art = (np.abs(d @ W.REAR_N) < .08) & shapely.contains_xy(W.rear_art().buffer(.014), d[:, 1], d @ W.REAR_UP); ok[art] = False
ok[W.skin(t.triangles_center[:, 0], np.abs(t.triangles_center[:, 1]), t.triangles_center[:, 2]) < -.004] = False; ok[(shapely.contains_xy(shapely.union(W.SLOT, W.GILLS_ALL).buffer(-.0006), t.triangles_center[:, 0], t.triangles_center[:, 2]) & (np.abs(v[f[:, 0], 1]) > .45))] = False      # ramps and holes under the skin are flat cuts
c_ = t.triangles_center; rz = (c_[:, 0] > -.10) & (c_[:, 0] < .36) & (np.abs(c_[:, 1]) < .48) & (c_[:, 2] > .80)      # bonnet round the two intakes: normals of the plain bonnet where the skin is plain, facets in the sunk part
br, W.bonnet_ramp = W.bonnet_ramp, lambda x, y, grow=0.: 0 * x * y; n2 = np.c_[F(e, 0, 0) - F(-e, 0, 0), (F(0, e, 0) - F(0, -e, 0)) * np.sign(v[:, 1]), F(0, 0, e) - F(0, 0, -e)]; W.bonnet_ramp = br
n2 /= np.linalg.norm(n2, axis=1)[:, None] + 1e-12; ln[rz] = n2[f[rz]]; ok[rz] = (np.einsum("ijk,ik->ij", ln, fn)[rz] > .97) & (br(c_[rz, 0], np.abs(c_[rz, 1])) < .0008)[:, None]
ln = np.where(ok[..., None], ln, fn[:, None])
np.savez(os.path.join(wd, "shell.npz"), v=v.astype("f4"), f=f.astype("i4"), g=g.astype("i4"), n=ln.astype("f4"))
pickle.dump([(k, (p / W.S).astype("f4"), q.astype("i4"), c) for (k, s), (p, q, c) in pickle.load(open(pkl, "rb")).items() if len(p) and not k.startswith(("body", "plate_engrave"))], open(os.path.join(wd, "chassis.pkl"), "wb"))
print(np.bincount(g), "%.1f %% smooth" % (ok.mean() * 100))
