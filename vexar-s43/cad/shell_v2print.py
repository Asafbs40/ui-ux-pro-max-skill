"""EXPERIMENT (rejected on looks, see SHELLS.md): VEXAR GT-R shell V2 -> a print file (ref/V2_print.stl).
It passes shell_check.py, but the pillars come out lumpy and the headlight recesses fill in: not the GT-R.

ref/V2.stl is the reference/display mesh: 236 pieces, 450 open edges, 259 non-manifold edges, walls down
to 0.44. MeshFix closes it but deletes a third of the body, so instead:

  1. sample the original surface at P = 0.1 mm into voxels (the original pieces, mirrors and lamps included)
  2. morphological closing, CLOSE_R: seals the small gaps in the mesh without moving the surface
  3. material = everything the outside air cannot reach (each wall becomes solid)
  4. thicken INWARD only: interior air within WALL of the outer air AND of an existing wall becomes material,
     except where a chassis part (grown by KEEP) is: the visible skin does not move and no clearance gets smaller
  4b. features with air on both faces that are under 0.8 (wing blade, vent slats, lip) grow <= 0.35 per side
  5. front arches: the tyre sweep (steer +-25, bump +0.75) grown by ARCH_KEEP is cut out (lip trim <= 0.1)
  7. vertices within SNAP of the original surface are snapped onto it (the visible skin is the original)
  6. marching cubes with a light blur (0.5 voxel = 0.05 mm, not the SB02 0.7 x 0.25 mm + Taubin that melted it)

    python shell_v2print.py            # writes ref/V2_print.stl; then: python shell_check.py ref/V2_print.stl
"""
import os
import sys
import numpy as np
from scipy import ndimage

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
P = 0.1
CLOSE_R = 2            # voxels (0.2 mm): gaps up to ~0.4 mm sealed
WALL = 1.0             # minimum wall after thickening (MJF PA12)
KEEP = 0.55            # no thickening this close to a chassis part (magnets excluded: their height is set to the shell)
TRIM = 0.45            # final trim round the chassis, inner side only (outer SKIN untouched): smoothing costs ~0.08
SKIN = 0.6
SNAP = 0.2             # print-surface vertices this close to the original surface are put exactly on it
FEAT_HALF = 0.4        # features thinner than 0.8 ...
FEAT_GROW = 0.35       # ... grow by up to 0.35 per side (visible, small; MJF minimum wall)
ARCH_KEEP = 0.45       # tyre sweep clearance cut into the arches
TARGET_FACES = 400000


def chassis(m):
    """(all parts, tyre sweep) surface samples in the chassis frame."""
    import trimesh
    pts, tyre = [], []
    for steer in (0, 25, -25):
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
                pts.append(s + [0, 0, 0.75])
            if name.startswith("tyre"):
                tyre += [s, s + [0, 0, 0.75]]
    return np.concatenate(pts), np.concatenate(tyre)


def main():
    import trimesh
    from skimage.measure import marching_cubes
    import fast_simplification
    os.environ["VEXAR_BODY_STL"] = os.path.join(os.path.dirname(os.path.abspath(__file__)), "ref", "V2.stl")   # the source GT-R V2
    import s43v2 as m
    sh = m.body_mesh()                              # V2 in the chassis frame
    lo, hi = sh.bounds[0] - 1.0, sh.bounds[1] + 1.0
    shape = np.ceil((hi - lo) / P).astype(int) + 1
    print("grid", shape, "%.0f M voxels" % (np.prod(shape) / 1e6))

    def vox(pts):
        idx = np.floor((pts - lo) / P).astype(int)
        ok = np.all((idx >= 0) & (idx < shape), axis=1)
        g = np.zeros(shape, bool)
        g[tuple(idx[ok].T)] = True
        return g

    surf = vox(trimesh.sample.sample_surface_even(sh, int(sh.area / (P * P) * 6), seed=1)[0])
    ball = ndimage.generate_binary_structure(3, 1)
    surf = ndimage.binary_dilation(surf, ball, iterations=CLOSE_R)
    # outside air: from the x/y faces and the top; the underside is open, so below SEAL_Z it is outside too
    air = ~surf
    lab, _ = ndimage.label(air)
    edge = np.unique(np.concatenate([lab[0].ravel(), lab[-1].ravel(), lab[:, 0].ravel(), lab[:, -1].ravel(),
                                     lab[:, :, -1].ravel(), lab[:, :, 0].ravel()]))
    outside = np.isin(lab, edge[edge > 0])
    solid = ~outside                                                   # walls filled
    solid = ndimage.binary_erosion(solid, ball, iterations=CLOSE_R)   # undo the closing growth
    del lab, air, surf
    # interior air: wall above it, and wall on both sides along y and along x (the inside of the car connects
    # to the outside through the arches and the open underside, so a seal cannot separate them)
    air = ~solid
    def between(ax):
        c = np.cumsum(solid, axis=ax, dtype=np.int32)
        return (c > 0) & (c < c.take([-1], axis=ax))
    up = np.flip(np.cumsum(np.flip(solid, 2), axis=2, dtype=np.int32), 2) > 0      # solid somewhere above
    interior = air & up & between(0) & between(1)
    del up
    ext = air & ~interior
    print("solid %.1f mm3, interior air %.0f mm3" % (solid.sum() * P ** 3, interior.sum() * P ** 3))
    dist = ndimage.distance_transform_edt(~ext).astype(np.float32) * P   # depth under the outer skin
    pts, tyre = chassis(m)
    keep = ndimage.distance_transform_edt(~vox(pts)).astype(np.float32) * P <= KEEP
    near = ndimage.distance_transform_edt(~solid).astype(np.float32) * P <= WALL     # grow walls only
    add = interior & (dist <= WALL) & near & ~keep
    del near
    print("thickening adds %.0f mm3" % (add.sum() * P ** 3))
    solid |= add
    del add, interior, air
    # thin features with air on both faces (wing blade, fender-vent slats, lip, mirror stalks) cannot be
    # thickened inward: grow them by up to FEAT_GROW per side where the local thickness is under 2 * FEAT_HALF
    e_in = ndimage.distance_transform_edt(solid).astype(np.float32) * P
    w = int(round(0.5 / P)) * 2 + 1
    thin = solid & (ndimage.maximum_filter(e_in, size=w) < FEAT_HALF)
    del e_in
    grow = (ndimage.distance_transform_edt(~solid).astype(np.float32) * P <= FEAT_GROW)
    grow &= ndimage.distance_transform_edt(~thin).astype(np.float32) * P <= FEAT_GROW + 0.1
    grow &= ~keep & ~solid
    print("thin features: %.0f mm3 of solid, grown by %.0f mm3" % (thin.sum() * P ** 3, grow.sum() * P ** 3))
    solid |= grow
    del grow, thin, keep
    trim = (ndimage.distance_transform_edt(~vox(pts)).astype(np.float32) * P <= TRIM) & (dist > SKIN)
    print("inner trim removes %.1f mm3" % ((solid & trim).sum() * P ** 3))
    solid &= ~trim
    del trim, dist, ext
    cut = ndimage.distance_transform_edt(~vox(tyre)).astype(np.float32) * P <= ARCH_KEEP
    print("arch trim removes %.2f mm3" % ((solid & cut).sum() * P ** 3))
    solid &= ~cut
    del cut
    v = ndimage.gaussian_filter(solid.astype(np.float32), 0.5)
    verts, faces, _, _ = marching_cubes(np.pad(v, 2), 0.5, spacing=(P, P, P), allow_degenerate=False)
    verts = verts - 2 * P + lo
    mesh = trimesh.Trimesh(verts, faces, process=True)
    print("marching cubes faces", len(mesh.faces))
    vv, ff = fast_simplification.simplify(np.asarray(mesh.vertices, np.float32), np.asarray(mesh.faces, np.int32),
                                          max(0.0, 1 - TARGET_FACES / len(mesh.faces)))
    mesh = trimesh.Trimesh(vv, ff, process=True)
    import pymeshfix                                   # decimation leaves a few non-manifold spots: close them
    v2, f2 = pymeshfix.clean_from_arrays(np.ascontiguousarray(mesh.vertices, np.float64), np.ascontiguousarray(mesh.faces, np.int32))
    print("decimated %d faces -> repaired %d" % (len(mesh.faces), len(f2)))
    mesh = trimesh.Trimesh(v2, f2, process=True)
    trimesh.repair.fix_normals(mesh)
    # snap the visible skin back onto the original surface: vertices within SNAP of it go exactly onto it
    # (removes the voxel terracing and decimation noise; inner thickening and grown features are farther away)
    cp, dsn, _ = trimesh.proximity.ProximityQuery(sh).on_surface(mesh.vertices)
    sn = dsn < SNAP
    mesh.vertices[sn] = cp[sn]
    print("snapped %.0f %% of the vertices onto the original surface" % (100 * sn.mean()))
    mesh = trimesh.Trimesh(mesh.vertices, mesh.faces, process=True)          # merge what the snap made coincident
    v2, f2 = pymeshfix.clean_from_arrays(np.ascontiguousarray(mesh.vertices, np.float64), np.ascontiguousarray(mesh.faces, np.int32))
    print("after snap %d faces -> repaired %d" % (len(mesh.faces), len(f2)))
    mesh = trimesh.Trimesh(v2, f2, process=True)
    trimesh.repair.fix_normals(mesh)
    dev = trimesh.proximity.ProximityQuery(mesh).on_surface(sh.vertices[::2])[1]
    print("original vertices -> print surface: p50 %.3f p95 %.3f p99 %.3f mm" % tuple(np.percentile(dev, [50, 95, 99])))
    x, y, z = mesh.vertices.T                                          # back to the STL frame of V2
    out = trimesh.Trimesh(np.c_[-y, x + m.YF_STL, z - m.BODY_DZ], mesh.faces, process=False)
    if out.volume < 0:
        out.invert()
    out.export(os.path.join(HERE, "ref", "V2_print.stl"))
    print("V2_print faces", len(out.faces), "watertight", out.is_watertight, "vol %.0f mm3 (PA12 %.1f g)" % (out.volume, out.volume * 1.01e-3))


if __name__ == "__main__":
    main()
