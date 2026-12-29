"""VEXAR GX-1: the GT-R reference shell (ref/V2.stl) made printable and redesigned away from its source.
Owner 2026-12-22: "first make the adjustments, change the design so it moves us away from copyright, and do
not spoil the car's visual proportions".

What stays: the whole silhouette, plan, arches, glasshouse, hood and side surfaces (the visible skin is
put back exactly onto V2 wherever nothing was edited, polish()), so the proportions are V2's.

What changes (the recognisable GT-R cues are removed and replaced by VEXAR's own "light blade" language):
  front   the swept headlamp openings, the upper grille, the three lower intakes and the splitter slot are
          filled; in their place one slim lamp slot each side, cut THROUGH in front of the real front LEDs
          (V2 had a solid bumper bar in front of them: no light got out), joined by a 0.8 mm groove across
          the nose (one light line), and one trapezoid lower intake. The separate bonnet badge piece is dropped.
  rear    the four round tail lamps and the twin round exhaust bezels are filled; a through slot in front of
          each real rear LED (also blocked by V2), joined by a groove across the tail, and one rectangular
          centre outlet recess.
  side    the rear quarter windows (the GT-R's kinked C-pillar graphic) are filled: the side glass now ends at
          the B-bar. The separate tail-lamp housings inside the shell (x 70.6-73) are dropped.

Printability (MJF PA12): the same voxel route as shell_v2print.py (sample V2 at 0.1 mm, seal, fill walls,
thicken inward to 1.0 without moving the skin or crowding the chassis, grow thin features, cut the tyre sweep),
plus the edits above, applied in the voxel grid before meshing. Cuts follow the MJF rule: no cut under 0.6
deep or 0.8 wide, no rib under 1.0.

    python shell_gx1.py            # writes ref/GX1.stl (~6 min); then python shell_check.py ref/GX1.stl
"""
import os
import sys
import numpy as np
from scipy import ndimage
from matplotlib.path import Path

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import shell_v2print as vp                     # noqa: E402  (same voxel parameters and chassis sampling)

P = vp.P
vp.KEEP, vp.TRIM = 0.70, 0.60
vp.FEAT_HALF, vp.FEAT_GROW = 0.5, 0.45   # pillars and lips: the polish takes ~0.1 off, so grow to >= 1.0 before it
# ------------------------------------------------------------------ design edits (chassis frame, mm)
# pieces of V2 that are dropped before voxelising: (x0, x1, |y| min, |y| max, z0, z1) of their bounds
DROP = [(-3.6, -0.9, 0.0, 1.3, 17.9, 20.2),          # bonnet badge
        (70.5, 73.1, 14.7, 17.3, 17.9, 22.7)]        # tail-lamp housings inside the shell
# fills: morphological closing of radius R inside a box, both sides mirrored when sym
FILLS = [  # (x0, x1, y0, y1, z0, z1, R, sym)
    (-22.5, -6.0, 11.0, 19.5, 12.0, 19.5, 3.5, True),    # swept headlamp openings
    (-22.5, -12.0, -10.0, 10.0, 12.0, 16.5, 2.5, False),  # upper grille
    (-22.5, -12.0, -17.5, 17.5, 7.6, 11.8, 2.5, False),   # centre + corner lower intakes
    (-22.5, -14.0, -9.8, 9.8, 3.4, 6.6, 2.2, False),      # splitter slot
    (74.0, 85.5, 8.0, 19.5, 18.2, 23.6, 2.5, True),       # four round tail lamps
    (76.0, 85.5, 5.0, 19.5, 6.0, 12.2, 3.0, True),        # twin round exhaust bezels
    (77.0, 85.5, -6.5, 6.5, 6.0, 13.0, 3.5, False),       # number-plate recess
    (43.0, 56.0, 13.0, 22.0, 21.5, 31.0, 7.5, True),      # rear quarter windows (kinked C-pillar graphic)
]
# cuts: (kind, side, polygon in (y, z) for y >= 0 (mirrored if sym), x range, depth, sym)
#   kind "thru": remove all material in the prism over the x range
#   kind "groove": remove `depth` mm of material, measured from the outer face seen from `side`
FRONT_LAMP = [(8.2, 10.0), (13.4, 10.0), (15.4, 11.3), (15.4, 12.2), (13.2, 11.4), (8.2, 11.4)]   # LED y 10.2-11.8, z 10.2-11.2
REAR_LAMP = [(8.6, 11.0), (14.2, 11.0), (15.4, 12.2), (8.6, 12.2)]                                 # LED y 10.8-12.4, z 11.1-12.1
CUTS = [
    ("thru", "front", FRONT_LAMP, (-23.5, -13.4), None, True),
    ("groove", "front", [(-8.4, 10.3), (8.4, 10.3), (8.4, 11.1), (-8.4, 11.1)], None, 0.6, False),   # light line
    ("thru", "front", [(-8.0, 7.8), (8.0, 7.8), (9.6, 5.0), (-9.6, 5.0)], (-23.5, -15.0), None, False),  # lower intake
    ("thru", "rear", REAR_LAMP, (78.6, 90.0), None, True),
    ("groove", "rear", [(-8.8, 11.2), (8.8, 11.2), (8.8, 12.0), (-8.8, 12.0)], None, 0.6, False),    # light line
    ("groove", "rear", [(-4.6, 6.6), (4.6, 6.6), (4.6, 8.4), (-4.6, 8.4)], None, 0.8, False),        # centre outlet
]
PAD_R, PAD_Z = 2.4, 18.0     # rear magnet seats (see main)
SIGMA = float(os.environ.get("VEXAR_GX1_SIGMA", 1.2))   # voxels: field blur before meshing


def _mirror(poly):
    return [(-y, z) for y, z in poly]


def chassis(m):
    """vp.chassis with the whole steering range (0, +-10, +-20, +-STEER_MAX) and the car's bump (m.BUMP):
    vp.chassis sweeps only 0 / +-25 at 0.75, and a tyre at 20 deg reaches places neither end does."""
    import trimesh
    pts, tyre = [], []
    for steer in (0, 10, -10, 20, -20, m.STEER_MAX, -m.STEER_MAX):
        for name, wp, c, d in m.build(with_body=False, steer=steer):
            wheel = name.startswith(("tyre", "rim", "cap", "knuckle", "nut", "stub"))
            if name.startswith(("body", "mag")) or (steer and not wheel and not name.startswith(("tie", "rack"))):
                continue
            try:
                v, f = wp.val().tessellate(0.03, 0.2)
            except Exception:
                continue
            tm = trimesh.Trimesh(np.array([(q.x, q.y, q.z) for q in v]), np.array(f), process=False)
            s = trimesh.sample.sample_surface_even(tm, int(tm.area / (P * P) * 2) + 10, seed=0)[0]
            pts.append(s)
            if wheel:
                for dz in (0.3, m.BUMP):
                    pts.append(s + [0, 0, dz])
            if name.startswith("tyre"):
                tyre += [s, s + [0, 0, 0.3], s + [0, 0, m.BUMP]]
    return np.concatenate(pts), np.concatenate(tyre)


def in_edit(V, margin=0.6, split=False):
    """Vertices (chassis frame) inside an edited region: the fill boxes and the cut prisms, grown by margin.
    split=True: (in a fill, in a cut) separately."""
    x, y, z = V.T
    e = np.zeros(len(V), bool)
    for x0, x1, y0, y1, z0, z1, R, sym in FILLS:
        for sg in ((1, -1) if sym else (1,)):
            ya, yb = sorted((sg * y0, sg * y1))
            e |= (x > x0 - margin) & (x < x1 + margin) & (y > ya - margin) & (y < yb + margin) & (z > z0 - margin) & (z < z1 + margin)
    fill, e = e, np.zeros(len(V), bool)
    for kind, side, poly, xr, depth, sym in CUTS:
        xr = xr or ((-23.5, -14.0) if side == "front" else (76.0, 90.0))
        for pg in ((poly, _mirror(poly)) if sym else (poly,)):
            pa = Path(pg)
            ok = (x > xr[0] - margin) & (x < xr[1] + margin)
            e[ok] |= pa.contains_points(np.c_[y[ok], z[ok]], radius=2 * margin) | pa.contains_points(np.c_[y[ok], z[ok]], radius=-2 * margin)
    return (fill, e) if split else fill | e


def polish(mesh, ref, snap=0.35, iters=30, fill_iters=70, hold_pts=None, hold_r=0.0):
    """Visible skin back onto V2, the rest smoothed: every vertex within `snap` of V2 whose normal agrees with
    V2's there goes exactly onto V2 (outside edits); all other vertices (inner thickening, grown thin features,
    fills) get umbrella smoothing with the snapped ones held fixed, so there is no rope where the two meet."""
    import trimesh
    V = mesh.vertices.copy()
    cp, d, tri = trimesh.proximity.ProximityQuery(ref).on_surface(V)
    agree = np.abs(np.einsum("ij,ij->i", mesh.vertex_normals, ref.face_normals[tri])) > 0.6
    fill, cut = in_edit(V, split=True)
    fixed = (d < snap) & agree & ~fill & ~cut
    V[fixed] = cp[fixed]
    nb = mesh.vertex_neighbors
    if hold_pts is not None:                                             # arch lips: never move toward the tyre
        from scipy.spatial import cKDTree
        cut |= cKDTree(hold_pts).query(V, distance_upper_bound=hold_r)[0] < hold_r
    free = np.nonzero(~fixed & ~cut)[0]
    ff = np.nonzero(fill[free])[0]
    for k in range(max(iters, fill_iters)):                              # Taubin (shrink-free): walls keep their thickness
        idx = free if k < iters else free[ff]                            # the fills get extra passes
        for lam in (0.5, -0.53):
            avg = np.array([V[nb[i]].mean(0) if len(nb[i]) else V[i] for i in idx])
            V[idx] += lam * (avg - V[idx])
    print("polish: %.0f %% of the vertices on V2, %.0f %% smoothed (%d passes)" % (100 * fixed.mean(), 100 * (~fixed).mean(), iters))
    return trimesh.Trimesh(V, mesh.faces, process=False)


def main():
    import trimesh
    from skimage.measure import marching_cubes
    import fast_simplification
    import pymeshfix
    os.environ["VEXAR_BODY_STL"] = os.path.join(HERE, "ref", "V2.stl")   # the source is always the original V2 (s43v2 now defaults to GX1)
    import s43v2 as m
    sh0 = m.body_mesh()
    keep = []
    for p in sh0.split(only_watertight=False):
        (x0, y0, z0), (x1, y1, z1) = p.bounds
        drop = any(x0 >= a - 0.05 and x1 <= b + 0.05 and min(abs(y0), abs(y1)) >= c - 0.05 and max(abs(y0), abs(y1)) <= d + 0.05
                   and z0 >= e - 0.05 and z1 <= f + 0.05 and len(p.faces) < 1000 for a, b, c, d, e, f in DROP)
        if not drop:
            keep.append(p)
    sh = trimesh.util.concatenate(keep)
    print("V2 pieces kept %d of %d" % (len(keep), len(keep) + (len(sh0.split(only_watertight=False)) - len(keep))))
    lo, hi = sh0.bounds[0] - 1.0, sh0.bounds[1] + 1.0
    shape = np.ceil((hi - lo) / P).astype(int) + 1
    print("grid", shape, "%.0f M voxels" % (np.prod(shape) / 1e6))
    ax = [lo[i] + P * np.arange(shape[i]) for i in range(3)]

    def idx(v, i):
        return int(np.clip(round((v - lo[i]) / P), 0, shape[i] - 1))

    def vox(pts):
        ii = np.floor((pts - lo) / P).astype(int)
        ok = np.all((ii >= 0) & (ii < shape), axis=1)
        g = np.zeros(shape, bool)
        g[tuple(ii[ok].T)] = True
        return g

    # 1-3: seal and fill the walls (as shell_v2print)
    surf = vox(trimesh.sample.sample_surface_even(sh, int(sh.area / (P * P) * 6), seed=1)[0])
    ball = ndimage.generate_binary_structure(3, 1)
    surf = ndimage.binary_dilation(surf, ball, iterations=vp.CLOSE_R)
    air = ~surf
    lab, _ = ndimage.label(air)
    edge = np.unique(np.concatenate([lab[0].ravel(), lab[-1].ravel(), lab[:, 0].ravel(), lab[:, -1].ravel(),
                                     lab[:, :, -1].ravel(), lab[:, :, 0].ravel()]))
    solid = ~np.isin(lab, edge[edge > 0])
    del lab, air, surf
    solid = ndimage.binary_erosion(solid, ball, iterations=vp.CLOSE_R)

    # design fills: closing inside each box (EDT on a crop: dilate by R, erode by R)
    edited = np.zeros(shape, bool)
    for x0, x1, y0, y1, z0, z1, R, sym in FILLS:
        for s in ((1, -1) if sym else (1,)):
            ya, yb = sorted((s * y0, s * y1))
            sl = tuple(slice(idx(a, i), idx(b, i) + 1) for i, (a, b) in enumerate(((x0, x1), (ya, yb), (z0, z1))))
            mg = int(np.ceil(R / P)) + 2
            cs = tuple(slice(max(q.start - mg, 0), min(q.stop + mg, shape[i])) for i, q in enumerate(sl))
            crop = solid[cs]
            dil = ndimage.distance_transform_edt(~crop) * P <= R
            clo = ndimage.distance_transform_edt(dil) * P > R
            inner = tuple(slice(q.start - c.start, q.stop - c.start) for q, c in zip(sl, cs))
            add = clo[inner] & ~crop[inner]
            solid[sl] |= add
            edited[sl] |= add
            print("fill x %.1f..%.1f y %.1f..%.1f z %.1f..%.1f R %.1f: +%.1f mm3" % (x0, x1, ya, yb, z0, z1, R, add.sum() * P ** 3))

    # 4: thicken inward to WALL (as shell_v2print)
    air = ~solid

    def between(a):
        c = np.cumsum(solid, axis=a, dtype=np.int32)
        return (c > 0) & (c < c.take([-1], axis=a))
    up = np.flip(np.cumsum(np.flip(solid, 2), axis=2, dtype=np.int32), 2) > 0
    interior = air & up & between(0) & between(1)
    del up
    ext = air & ~interior
    dist = ndimage.distance_transform_edt(~ext).astype(np.float32) * P
    pts, tyre = chassis(m)
    keepc = ndimage.distance_transform_edt(~vox(pts)).astype(np.float32) * P <= vp.KEEP
    near = ndimage.distance_transform_edt(~solid).astype(np.float32) * P <= vp.WALL
    add = interior & (dist <= vp.WALL) & near & ~keepc
    del near
    print("thickening adds %.0f mm3" % (add.sum() * P ** 3))
    solid |= add
    del add, interior, air
    e_in = ndimage.distance_transform_edt(solid).astype(np.float32) * P
    w = int(round(0.5 / P)) * 2 + 1
    thin = solid & (ndimage.maximum_filter(e_in, size=w) < vp.FEAT_HALF)
    del e_in
    grow = (ndimage.distance_transform_edt(~solid).astype(np.float32) * P <= vp.FEAT_GROW)
    grow &= ndimage.distance_transform_edt(~thin).astype(np.float32) * P <= vp.FEAT_GROW + 0.1
    grow &= ~keepc & ~solid
    print("thin features grown by %.0f mm3" % (grow.sum() * P ** 3))
    solid |= grow
    del grow, thin, keepc
    # rear magnet seats: V2's tail-lamp housings (dropped) were what the rear magnets met. Two Ø4.8 pads now
    # drop from the deck to PAD_Z (strike disc Ø4.4 x 0.5 bonded under them: magnet top PAD_Z - 0.65)
    X3, Y3 = np.meshgrid(ax[0], ax[1], indexing="ij")
    for yy in m.MAG_R_Y:
        disc = (X3 - m.MAG_R_X) ** 2 + (Y3 - yy) ** 2 <= PAD_R ** 2
        k0, k1 = idx(PAD_Z, 2), idx(PAD_Z + 9.0, 2)
        col = disc[:, :, None] & ~ext[:, :, k0:k1]
        solid[:, :, k0:k1] |= col
        print("rear magnet pad y %+.1f: +%.1f mm3" % (yy, col.sum() * P ** 3))
    del X3, Y3
    trim = (ndimage.distance_transform_edt(~vox(pts)).astype(np.float32) * P <= vp.TRIM) & (dist > vp.SKIN)
    solid &= ~trim
    del trim, dist, ext
    cut = ndimage.distance_transform_edt(~vox(tyre)).astype(np.float32) * P <= vp.ARCH_KEEP
    solid &= ~cut
    del cut

    # design cuts
    Yg, Zg = np.meshgrid(ax[1], ax[2], indexing="ij")
    YZ = np.c_[Yg.ravel(), Zg.ravel()]
    for kind, side, poly, xr, depth, sym in CUTS:
        for pg in ((poly, _mirror(poly)) if sym else (poly,)):
            msk = Path(pg).contains_points(YZ).reshape(Yg.shape)
            if kind == "thru":
                i0, i1 = idx(xr[0], 0), idx(xr[1], 0) + 1
                sub = solid[i0:i1]
                rem = sub & msk[None]
                sub &= ~rem
                edited[i0:i1] |= rem
                print("%s %s thru: -%.1f mm3" % (side, "L" if pg is poly else "R", rem.sum() * P ** 3))
            else:
                n = int(round(depth / P))
                jj, kk = np.nonzero(msk)
                col = solid[:, jj, kk]                                  # x along axis 0
                has = col.any(0)
                if side == "front":
                    first = np.argmax(col, axis=0)
                    rng = [np.arange(f, f + n) for f in first]
                else:
                    first = shape[0] - 1 - np.argmax(col[::-1], axis=0)
                    rng = [np.arange(f - n + 1, f + 1) for f in first]
                cnt = 0
                for c, (h, r) in enumerate(zip(has, rng)):
                    if h:
                        solid[r, jj[c], kk[c]] = False
                        edited[r, jj[c], kk[c]] = True
                        cnt += len(r)
                print("%s groove %.1f deep: -%.1f mm3" % (side, depth, cnt * P ** 3))

    # 6: mesh (as shell_v2print), then snap the untouched skin back onto V2
    # smooth surface: marching cubes on a SIGNED distance field (lightly blurred), not on a blurred binary grid
    # (the binary route + snapping half the vertices back onto V2 gave the beaded pillars and wavy panels)
    v = (ndimage.distance_transform_edt(~solid).astype(np.float32) - ndimage.distance_transform_edt(solid).astype(np.float32))
    del solid
    v = ndimage.gaussian_filter(v, SIGMA)
    verts, faces, _, _ = marching_cubes(np.pad(v, 2, constant_values=5.0), 0.0, spacing=(P, P, P), allow_degenerate=False)
    del v
    verts = verts - 2 * P + lo
    mesh = trimesh.Trimesh(verts, faces, process=True)
    vv, ff = fast_simplification.simplify(np.asarray(mesh.vertices, np.float32), np.asarray(mesh.faces, np.int32),
                                          max(0.0, 1 - vp.TARGET_FACES / len(mesh.faces)))
    v2, f2 = pymeshfix.clean_from_arrays(np.asarray(vv, np.float64), np.asarray(ff, np.int32))
    mesh = trimesh.Trimesh(v2, f2, process=True)
    trimesh.repair.fix_normals(mesh)
    mesh = polish(mesh, sh, hold_pts=tyre, hold_r=vp.ARCH_KEEP + 0.6)
    parts = sorted(mesh.split(only_watertight=False), key=lambda q: -len(q.faces))
    print("dropped %d marching-cubes crumbs (%d faces)" % (len(parts) - 1, sum(len(q.faces) for q in parts[1:])))
    mesh = parts[0]
    x, y, z = mesh.vertices.T
    out = trimesh.Trimesh(np.c_[-y, x + m.YF_STL, z - m.BODY_DZ], mesh.faces, process=False)
    if out.volume < 0:
        out.invert()
    fn = os.path.join(HERE, "ref", os.environ.get("VEXAR_GX1_OUT", "GX1.stl"))
    out.export(fn)
    back = trimesh.load(fn)                 # the STL round-trip welds near-coincident vertices into a few crumbs:
    parts = sorted(back.split(only_watertight=False), key=lambda q: -len(q.faces))
    parts[0].export(fn)                     # keep the shell only
    print("STL round-trip: dropped %d crumbs, watertight %s" % (len(parts) - 1, parts[0].is_watertight))
    print("GX1 faces", len(out.faces), "watertight", out.is_watertight, "vol %.0f mm3 (PA12 %.1f g)" % (out.volume, out.volume * 1.01e-3))


if __name__ == "__main__":
    main()
