"""Independent check of the files that go to the printer (the STL itself, not the CAD): <venv python> print_audit.py <file.stl> <wall> [voxel mm]
Fills the part with voxels and measures: overlapping walls, thin walls and where, narrow slots that can fuse, cavities whose powder cannot get out."""
import json, os, sys, numpy as np, trimesh, shapely
from scipy import ndimage as N
f, WALL = sys.argv[1], float(sys.argv[2]); g = trimesh.load(f); VX = float(sys.argv[3]) if len(sys.argv) > 3 else 0.1
r = dict(file=os.path.basename(f), mm=[round(float(x), 2) for x in g.extents], closed=bool(g.is_watertight), winding=bool(g.is_winding_consistent), volume_cm3=round(float(g.volume) / 1000, 3), faces=len(g.faces), sealed_shells=len(g.split(only_watertight=False)) - 1, MB=round(os.path.getsize(f) / 1e6, 1))
PAD = int(np.ceil(2.2 / VX)); lo, n = g.bounds[0] - PAD * VX, np.ceil(np.ptp(g.bounds, axis=0) / VX).astype(int) + 2 * PAD; V = np.zeros(n, bool); zs = lo[2] + (np.arange(n[2]) + .5) * VX + 1.3e-5; over = 0.
X, Y = lo[0] + (np.arange(n[0]) + .5) * VX, lo[1] + (np.arange(n[1]) + .5) * VX
# scan conversion: signed crossings along x for every (y, z) row; a count of 2 or more = two walls inside each other
O = np.stack(np.meshgrid([lo[0] - 1], Y + 1.7e-5, zs, indexing="ij"), -1).reshape(-1, 3); D = np.tile([1., 0, 0], (len(O), 1)); C = np.zeros((n[0] + 1, n[1] * n[2]), np.int8)
for k in range(0, len(O), 200000):
    loc, ri, ti = g.ray.intersects_location(O[k:k + 200000], D[k:k + 200000], multiple_hits=True); s = -np.sign(g.face_normals[ti][:, 0]).astype(np.int8); np.add.at(C, (np.clip(np.ceil((loc[:, 0] - X[0]) / VX).astype(int), 0, n[0]), k + ri), s)
W = np.cumsum(C, 0)[:-1].reshape(n); V = W > 0; r["row_errors"] = int((C.sum(0) != 0).sum()); r["overlap_mm3"] = round(float((W > 1).sum()) * VX ** 3, 3); r["voxel_volume_err_%"] = round(100 * (V.sum() * VX ** 3 / g.volume - 1), 2)
del W, C

def opened(A, d):      # what a ball of diameter d can reach inside A
    e = N.distance_transform_edt(A, sampling=VX).astype(np.float32) >= d / 2 - VX / 2; return N.distance_transform_edt(~e, sampling=VX).astype(np.float32) < d / 2 + VX / 2

def spots(T, least, k=6):
    L, c = N.label(T, np.ones((3, 3, 3))); 
    if not c: return []
    q = np.bincount(L.ravel())[1:] * VX ** 3; o = np.argsort(-q)[:k]; cc = N.center_of_mass(T, L, o + 1); return [dict(mm3=round(float(q[i]), 2), at=[round(float(lo[a] + c_[a] * VX), 1) for a in range(3)]) for i, c_ in zip(o, cc) if q[i] > least]

if __name__ == "__main__":
    for nm, d in (("wall_under_rule", WALL - .1), ("wall_under_0.8", .8), ("wall_under_0.6", .6)):
        T = V & ~opened(V, d); r[nm + "_%"] = round(100 * T.sum() / V.sum(), 2); r[nm] = spots(T, .15)
    A = ~V; out = opened(A, .5); r["slots_under_0.5"] = spots(A & ~out, .3)
    for d in (1.5, 1.0):      # powder: open space joined to the outside through openings of d or more
        e = N.distance_transform_edt(A, sampling=VX).astype(np.float32) >= d / 2 - VX / 2; L, _ = N.label(e); q = L[0, 0, 0]; reach = N.distance_transform_edt(L != q, sampling=VX).astype(np.float32) < d / 2 + VX; r["powder_behind_%.1f" % d] = spots(e & (L != q), .05)
    json.dump(r, open(sys.argv[1] + ".audit.json", "w"), indent=1); print(json.dumps(r))
