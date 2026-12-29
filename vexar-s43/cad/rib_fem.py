"""Did the ribs cost stiffness or strength? Voxel FEM (8-node bricks, linear static), the same mesh size and loads for the
full part and the ribbed part, so the RATIO is what to trust. Absolute numbers are estimates (isotropic print, no notch data).
    python rib_fem.py <case> <old.stl> <new.stl>      cases: plate_twist plate_bend camera pod crash
"""
import json, sys, time
import numpy as np, scipy.sparse as sp, scipy.sparse.linalg as sl, trimesh, manifold3d as m3

E_AL, E_PA, NU = 68900., 1700., 0.33


def voxels(path, h):
    g = trimesh.load(path); g.merge_vertices()
    M = m3.Manifold(m3.Mesh(g.vertices.astype("f4"), g.faces.astype("u4")))
    lo, hi = g.bounds; n = np.ceil((hi - lo) / h - 1e-6).astype(int)
    from shapely import contains_xy
    from shapely.geometry import Polygon
    from shapely.ops import unary_union
    X, Y = np.meshgrid(lo[0] + (np.arange(n[0]) + .5) * h, lo[1] + (np.arange(n[1]) + .5) * h, indexing="ij")
    out = np.zeros(n, bool)
    for k in range(n[2]):
        acc = np.zeros(X.shape, bool)
        for p in M.slice(lo[2] + (k + .5) * h).to_polygons():      # even-odd over the contours
            acc ^= contains_xy(Polygon(p), X, Y)
        out[:, :, k] = acc
    from scipy.ndimage import label
    L, c = label(out)
    if c > 1: out = L == 1 + np.argmax(np.bincount(L.ravel())[1:])
    return out, lo


def ke(E, h):
    D = np.zeros((6, 6)); lam = E * NU / ((1 + NU) * (1 - 2 * NU)); mu = E / (2 * (1 + NU))
    D[:3, :3] = lam; D[range(3), range(3)] += 2 * mu; D[range(3, 6), range(3, 6)] = mu
    S = np.array([[i, j, k] for i in (0, 1) for j in (0, 1) for k in (0, 1)]) * 2 - 1.
    def B(q):
        dN = np.stack([S[:, a] * np.prod([1 + S[:, b] * q[b] for b in range(3) if b != a], axis=0) / 8 for a in range(3)]) * 2 / h
        b = np.zeros((6, 24)); i = np.arange(8) * 3
        b[0, i], b[1, i + 1], b[2, i + 2] = dN; b[3, i], b[3, i + 1] = dN[1], dN[0]
        b[4, i + 1], b[4, i + 2] = dN[2], dN[1]; b[5, i], b[5, i + 2] = dN[2], dN[0]; return b
    g = 1 / 3 ** .5
    K = sum(B((a, b, c)).T @ D @ B((a, b, c)) for a in (-g, g) for b in (-g, g) for c in (-g, g)) * (h / 2) ** 3
    return K, D @ B((0, 0, 0))


def solve(path, h, E, fix, loads, crop=None):
    """fix(P) -> bool per node; loads(P) -> [(node mask, (Fx, Fy, Fz))]. Returns compliance (N mm) and stress p99.5."""
    V, lo = voxels(path, h)
    if crop: V = V.copy(); xs = lo[0] + (np.arange(V.shape[0]) + .5) * h; V[(xs < crop[0]) | (xs > crop[1])] = False
    el = np.argwhere(V)
    C = np.array([[i, j, k] for i in (0, 1) for j in (0, 1) for k in (0, 1)]); N = np.array(V.shape) + 1
    ids = (el[:, None] + C) @ np.array([N[1] * N[2], N[2], 1]); u, inv = np.unique(ids, return_inverse=True); inv = inv.reshape(ids.shape)
    P = np.stack(np.unravel_index(u, N), 1) * h + lo
    K0, SB = ke(E, h); dof = (inv[:, :, None] * 3 + np.arange(3)).reshape(len(el), 24)
    K = sp.csr_matrix((np.tile(K0.ravel(), len(el)), (np.repeat(dof, 24, 1).ravel(), np.tile(dof, (1, 24)).ravel())))
    f = np.zeros(K.shape[0])
    for mask, F in loads(P):
        assert mask.sum(), "load region empty"
        for a in range(3): f[np.flatnonzero(mask) * 3 + a] += F[a] / mask.sum()
    fx = fix(P); assert fx.sum(), "fix region empty"
    free = np.flatnonzero(~np.repeat(fx, 3)); A = K[free][:, free]
    import pyamg                                               # algebraic multigrid with the six rigid-body modes: thin plates converge too
    q = P - P.mean(0); R = np.zeros((len(f), 6))
    for a in range(3): R[a::3, a] = 1
    R[0::3, 3], R[1::3, 3] = -q[:, 1], q[:, 0]; R[1::3, 4], R[2::3, 4] = -q[:, 2], q[:, 1]; R[2::3, 5], R[0::3, 5] = -q[:, 0], q[:, 2]
    A = A.tobsr((3, 3)); ml = pyamg.smoothed_aggregation_solver(A, B=R[free], strength=("symmetric", {"theta": 0.0}), max_coarse=500)
    res = []; x = ml.solve(f[free], tol=1e-6, maxiter=400, accel="cg", residuals=res); info = int(res[-1] > 1e-5 * res[0])
    U = np.zeros(len(f)); U[free] = x
    s = U[dof] @ SB.T
    vm = np.sqrt(((s[:, 0] - s[:, 1]) ** 2 + (s[:, 1] - s[:, 2]) ** 2 + (s[:, 2] - s[:, 0]) ** 2) / 2 + 3 * (s[:, 3:] ** 2).sum(1))
    away = ~fx[inv].any(1)
    return float(f @ U), float(np.percentile(vm[away], 99.5)), len(el), info


def near(P, x=None, y=None, z=None):
    k = np.ones(len(P), bool)
    for i, q in enumerate((x, y, z)):
        if q is not None: k &= (P[:, i] >= q[0] - 1e-6) & (P[:, i] <= q[1] + 1e-6)
    return k


CASES = {
    # tail held, the two kingpins pushed up / down 1 N: what a kerb does to steering accuracy
    "plate_twist": (0.4, E_AL, lambda P: near(P, x=(60, 80)), lambda P: [(near(P, x=(-1.5, 1.5), y=(11.5, 15)), (0, 0, 1)), (near(P, x=(-1.5, 1.5), y=(-15, -11.5)), (0, 0, -1))]),
    # tail held, the nose loaded: a 1.6 mm plate, 5 N (10 g on ~50 g)
    "plate_bend": (0.4, E_AL, lambda P: near(P, x=(60, 80)), lambda P: [(near(P, x=(-13, -9)), (0, 0, 5))]),
    # deck held, 1 g camera at 20 g, sideways and fore-aft: picture shake
    "camera_side": (0.2, E_PA, lambda P: near(P, z=(12.0, 13.4)), lambda P: [(near(P, x=(27, 33.2), y=(-6, 6), z=(20.6, 30)), (0, 0.2, 0))]),
    "camera_fore": (0.2, E_PA, lambda P: near(P, z=(12.0, 13.4)), lambda P: [(near(P, x=(27, 33.2), y=(-6, 6), z=(20.6, 30)), (0.2, 0, 0))]),
    # mounts held, 5 N rearward + 5 N up on the bearings: a rear hit
    "pod": (0.27, E_PA, lambda P: near(P, z=(5.5, 6.2)), lambda P: [(near(P, x=(59, 64), y=(s * 15 - 1.7, s * 15 + 1.7), z=(4, 11)), (2.5, 0, 2.5)) for s in (1, -1)]),
    # screw pad held, 20 N straight on the lamp grille: a wall at the front
    "crash": (0.2, E_PA, lambda P: near(P, x=(-11.4, -8.4), z=(5.1, 5.5)), lambda P: [(near(P, x=(-13, -12.1), z=(7, 12)), (20, 0, 0))]),
}
if __name__ == "__main__":
    c, a, b = sys.argv[1:4]; h, E, fix, loads = CASES[c]; t = time.time()
    (co, so, n0, i0), (cn, sn, n1, i1) = (solve(p, h, E, fix, loads, (26, 34) if c.startswith("camera") else None) for p in (a, b))
    print(json.dumps(dict(case=c, stiffness_kept_pct=round(co / cn * 100, 1), stress_full_MPa=round(so, 2), stress_ribs_MPa=round(sn, 2),
                          compliance_full=co, compliance_ribs=cn, bricks=[n0, n1], converged=not (i0 or i1), seconds=round(time.time() - t))))
