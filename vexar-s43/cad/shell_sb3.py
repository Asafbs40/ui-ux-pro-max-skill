"""VEXAR SB-03: Subaru Impreza WRX STI (GD) shell that KEEPS THE SOURCE SURFACE.

SB-01/SB-02 rebuilt the whole body from 0.25 mm voxels with blur + smoothing: every lamp, grille
and panel edge melted (owner: "looks very bad"). SB-03 never resamples a visible surface:

  outer skin = the source's own triangles, only an affine map (real-proportion correction and
               uniform scale from shell_sb.py: KW 0.903, KH 0.898, 1:38.9, WB 64.6)
  minus      = a hidden cavity (voxel solid deeper than WALL under the outer envelope; nobody sees it)
  minus      = clearance pockets: every chassis part (steer 0/+-25, wheels at bump +0.75) grown by KEEP,
               cut through the source's inner skins (beltline floor, engine-bay lid), never through the
               outer skin band (crash box and rear magnet columns excepted, see SHELLS.md)
  minus      = clean geometric cutters: everything under z 2.4, a windscreen opening for the camera
               (optional arches r 9.5 with VEXAR_SB3_ARCH; off: the source arches pass the fit check)
Side windows stay closed (painted dark, as tinted glass), which is also stiffer. The shell rides
RIDE_UP 0.25 higher (real GD ground clearance). Gate: python shell_check.py ref/SB03.stl --wb 64.6
Booleans with manifold3d. Output ref/SB03.stl in the shell-STL frame s43v2.body_mesh() expects.

    VEXAR_SB_HOOD=0 python shell_sb3.py
"""
import os
import sys
import numpy as np
from scipy import ndimage

os.environ.setdefault("VEXAR_SB_HOOD", "0")
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import shell_sb as sb                                     # noqa: E402

P = 0.25
WALL = 1.3                      # MJF PA12: >= 1.0 after the marching-cubes surface (1.1 gave p5 0.73)
CAV_STEP = 2                    # marching-cubes step for the hidden inner surface (keeps the STL small)
Z_CUT = 2.4
SEAL_Z = 4.5                    # just above the sill bottoms (3.6): seals the source's open underside cavity
ARCH_R, ARCH_Z = float(os.environ.get('VEXAR_SB3_ARCH', '0')), 7.1   # 0: keep the source's own arches (fit-checked)
# windscreen (final frame, measured on the corrected body): cowl x 8.0 z 25.3 -> roof header x 24.8 z 35.0
WS_BOT, WS_TOP = (8.0, 25.3, 15.5), (24.8, 35.0, 13.0)     # (x, z, glass half-width at that edge)
KEEP = 0.8                      # clearance pocket around every chassis part (steer 0/+-25, wheels also at bump +0.75)
RIDE_UP = 0.25                  # sill 3.6 -> 3.85 above the ground = 150 mm at 1:38.9, the real GD ground clearance
SKIN_BAND = 1.6                 # depth of the protected outer skin (wall ~1.0 + 0.6)


def chassis_points(wb):
    """Surface samples of every chassis part except the magnet studs (they are set to the shell), in the
    shell frame used here (= chassis frame). Uses the default GT-R shell only for s43v2's import."""
    import trimesh
    os.environ["VEXAR_WB"] = str(wb)
    os.environ.pop("VEXAR_BODY_STL", None)
    import s43v2 as m
    out, thru = [], []          # thru: may cut into the skin band from inside (crash box: meets the bumper by design)
    for steer in (0, 25, -25):
        for name, wp, c, d in m.build(with_body=False, steer=steer):
            if name.startswith(("body", "mag_")) or (steer and not name.startswith(("tyre", "rim", "cap", "knuckle", "nut", "stub", "tie", "rack"))):
                continue
            try:
                v, f = wp.val().tessellate(0.05, 0.3)
            except Exception:
                continue
            tm = trimesh.Trimesh(np.array([(q.x, q.y, q.z) for q in v]), np.array(f), process=False)
            pts = trimesh.sample.sample_surface_even(tm, int(tm.area / (P * P) * 3) + 10, seed=0)[0]
            (thru if name == "crash_box" else out).append(pts)
            if name.startswith(("tyre", "rim", "cap", "knuckle", "nut", "stub")):
                out.append(pts + [0, 0, 0.75])
    # rear magnet columns: the bumper's closed bottom sits right over the studs; open it up to the start
    # of the stud range, so the strike plates land on the inner face of the boot lid (front: already fine)
    for x, ys, rng in ((m.MAG_R_X, m.MAG_R_Y, m.MAG_R_RANGE),):
        for y in ys:
            zz = np.arange(0.0, rng[0], P / 2)
            for rr in np.arange(0, m.CUP_D / 2 + 0.01, P / 2):
                for a in np.linspace(0, 2 * np.pi, 24, endpoint=False):
                    thru.append(np.c_[np.full_like(zz, x + rr * np.cos(a)), np.full_like(zz, y + rr * np.sin(a)), zz])
    pts, pth = np.concatenate(out), np.concatenate(thru)
    pts[:, 2] -= RIDE_UP                                  # the shell sits RIDE_UP higher on the chassis
    pth[:, 2] -= RIDE_UP
    return pts, pth


def to_manifold(m):
    import manifold3d as mf
    return mf.Manifold(mf.Mesh(vert_properties=np.asarray(m.vertices, np.float32), tri_verts=np.asarray(m.faces, np.uint32)))


def from_manifold(M):
    import trimesh
    mm = M.to_mesh()
    return trimesh.Trimesh(np.asarray(mm.vert_properties)[:, :3], np.asarray(mm.tri_verts), process=True)


def cavity(body):
    """Voxel envelope of the body (columns filled to the top surface; under the wing only to the
    boot lid; mirrors not filled), then everything deeper than WALL from outside air: the hidden
    inner volume to subtract."""
    from skimage.measure import marching_cubes
    import trimesh
    vg = body.voxelized(P).fill()
    solid = np.pad(vg.matrix, 4)
    origin = vg.transform[:3, 3] - 4 * P
    nx, ny, nz = solid.shape
    xs, ys, zs = (origin[i] + np.arange(n) * P for i, n in enumerate(solid.shape))
    # Inside = the source's hidden underside cavity: air that cannot be reached from the front, back,
    # sides or top when the ground plane (z < Z_CUT - 1) is treated as a wall. Recesses in the visible
    # surface (intake, grille, fog lamps, under the bumper lip) connect to the outside and stay outside,
    # so their walls keep a skin. (Filling columns up to the top surface closed them: holes in the bumper.)
    kcut = int(np.floor((Z_CUT - 1.0 - zs[0]) / P))
    kseal = int(np.floor((SEAL_Z - zs[0]) / P))          # the open underside is sealed here for the labelling
    cand = ~solid
    cand[:, :, :max(kseal, 0)] = False
    lab, _ = ndimage.label(cand)
    edge = np.unique(np.concatenate([lab[0].ravel(), lab[-1].ravel(), lab[:, 0].ravel(), lab[:, -1].ravel(), lab[:, :, -1].ravel(),
                                     lab[:, :, max(kseal, 0)][[0, -1], :].ravel(), lab[:, :, max(kseal, 0)][:, [0, -1]].ravel()]))
    outside = np.isin(lab, edge[edge > 0])
    del lab, cand
    env = ~outside
    env[:, :, :max(kcut, 0)] = False
    print("inside air voxels:", int((env & ~solid).sum()))
    dist = ndimage.distance_transform_edt(env) * P            # distance to the nearest air voxel
    cav = env & (dist > WALL)
    # clearance pockets: chassis parts dilated by KEEP, carved from the inside of the wall
    def vox(pts):
        idx = np.floor((pts - origin) / P).astype(int)
        ok = np.all((idx >= 0) & (idx < np.array(solid.shape)), axis=1)
        k = np.zeros_like(solid)
        k[tuple(idx[ok].T)] = True
        return ndimage.distance_transform_edt(~k) * P <= KEEP + P
    pts, pth = chassis_points(sb.WB_SB)
    keep, keep_thru = vox(pts), vox(pth)
    # The source has inner skins (a floor at the beltline, the engine-bay lid) that open to the outside
    # through the glass and the grille, so they count as visible above. For the pockets the outer skin is
    # the first solid met from the top, the front, the back and both sides, SKIN_BAND deep: inner skins
    # under it can be cut, the outer skin cannot.
    nb = int(np.ceil(SKIN_BAND / P))
    skin = np.zeros_like(solid)
    for ax in (0, 1, 2):
        for flip in ((False, True) if ax < 2 else (True,)):                 # z: from the top only
            sv = np.flip(solid, ax) if flip else solid
            first = np.argmax(sv, axis=ax)                                    # index of the first solid voxel
            hasany = sv.any(axis=ax)
            k = np.arange(sv.shape[ax]).reshape([-1 if i == ax else 1 for i in range(3)])
            band = (k >= np.expand_dims(first, ax)) & (k < np.expand_dims(first, ax) + nb) & np.expand_dims(hasany, ax)
            skin |= np.flip(band, ax) if flip else band
    skin &= solid | env
    lo = kseal + int(1.0 / P)                                  # the open underside is not a skin
    thin = keep & skin
    thin[:, :, :lo] = False
    if thin.any():
        q = np.argwhere(thin) * P + origin
        print("CONFLICT: chassis within %.1f mm of the outer skin band at %d voxels" % (KEEP, len(q)))
        for xb in np.unique(np.round(q[:, 0] / 5) * 5):
            rr = q[np.abs(q[:, 0] - xb) <= 2.5]
            print("   x~%5.1f: %4d vox  y %.1f..%.1f z %.1f..%.1f" % (xb, len(rr), rr[:, 1].min(), rr[:, 1].max(), rr[:, 2].min(), rr[:, 2].max()))
    pocket = (keep & ~skin) | keep_thru                    # cutting air is harmless; added after the component filter
    cav[:, :, :max(kcut, 0) + 1] = False
    lab, n = ndimage.label(cav)
    if n > 1:                                                 # the main cavity only (no pockets inside mirrors/wing)
        cav = lab == (np.argmax(np.bincount(lab.ravel())[1:]) + 1)
    del lab
    cav |= pocket                                             # pockets may be separate pieces (bumper bottom, sills)
    if os.environ.get("VEXAR_SB3_DEBUG"):
        for (px, py) in ((75.1, 9.6), (37.0, 15.5)):
            i, j = int((px - origin[0]) / P), int((py - origin[1]) / P)
            col = lambda a: "".join("#" if v else "." for v in a[i, j, :int((26 - origin[2]) / P)])
            print("x %.1f y %.1f  z from %.2f step %.2f" % (px, py, origin[2], P))
            for nm, a in (("solid", solid), ("env", env), ("skin", skin), ("keep", keep), ("cav", cav)):
                print("  %-6s %s" % (nm, col(a)))
    v = ndimage.gaussian_filter(cav.astype(np.float32), 0.6)
    verts, faces, _, _ = marching_cubes(np.pad(v, 2), 0.5, spacing=(P, P, P), step_size=CAV_STEP)
    m = trimesh.Trimesh(verts - 2 * P + origin, faces, process=True)
    m = trimesh.util.concatenate([c for c in m.split(only_watertight=True) if len(c.faces) >= 24])
    trimesh.repair.fix_normals(m)
    # extend it down through the cut plane, so the bottom ends up open
    return m


def cutters(wb):
    import manifold3d as mf
    cs = []
    big = 200.0
    cs.append(mf.Manifold.cube([big, big, Z_CUT + 50]).translate([-big / 2 + 30, -big / 2, -50]))     # under z 2.4: open bottom
    for xa in ((0.0, wb) if ARCH_R > 0 else ()):
        cyl = mf.Manifold.cylinder(80.0, ARCH_R, ARCH_R, 128).rotate([90, 0, 0]).translate([xa, 40.0, ARCH_Z])
        cs.append(cyl)
    # windscreen: hull of the glass quad pushed 2.5 out and 6 in along the screen normal
    (xb, zb, hb), (xt, zt, ht) = WS_BOT, WS_TOP
    t = np.array([xt - xb, 0, zt - zb]); t /= np.linalg.norm(t)
    nrm = np.array([-t[2], 0, t[0]])                          # up-forward
    quad = [np.array([xb, s * hb, zb]) for s in (1, -1)] + [np.array([xt, s * ht, zt]) for s in (1, -1)]
    pts = [q + k * nrm for q in quad for k in (2.5, -6.0)]
    cs.append(mf.Manifold.hull_points([list(map(float, p)) for p in pts]))
    return cs


def main():
    import trimesh
    body = sb.load_body()                                    # source triangles, affine map only
    assert body.is_watertight
    B = to_manifold(body)
    cav = cavity(body)
    print("body faces", len(body.faces), "cavity faces", len(cav.faces), "cavity watertight", cav.is_watertight)
    S = B - to_manifold(cav)
    for c in cutters(sb.WB_SB):
        S = S - c
    m = from_manifold(S)
    m = max(m.split(only_watertight=False), key=lambda c: len(c.faces))
    x, y, z = m.vertices.T
    out = trimesh.Trimesh(np.c_[-y, x + sb.YF_STL, z - sb.BODY_DZ + RIDE_UP], m.faces, process=False)
    if out.volume < 0:
        out.invert()
    out.export(os.path.join(HERE, "ref", os.environ.get("VEXAR_SB3_OUT", "SB03.stl")))
    print("SB03 faces", len(out.faces), "L %.1f W %.1f z %.1f..%.1f" % (np.ptp(x), np.ptp(y), z.min(), z.max()),
          "vol %.0f mm3 (PA12 %.1f g)" % (abs(out.volume), abs(out.volume) * 1.01e-3), "watertight", out.is_watertight)


if __name__ == "__main__":
    main()
