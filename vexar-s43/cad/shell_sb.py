"""VEXAR SB-01: the user's Subaru-style rally body (sarubaru_Gen2.stl) made into a 1:43 shell
for the S-43 v2 chassis.

The source is a display model about 60 mm long. Steps:
- Keep the main body (the 9 tiny loose bits are dropped).
- Scale it uniformly so its own wheel-arch centres sit on our axles (61.5 mm wheelbase): x1.790.
  Length 108, width 47.6.
- The camera does NOT move (lens x 26.3, z 24.8). At that scale the windscreen base would be at
  z 25.3, above the lens. So the body is lowered 2.0 mm and its height compressed to 92 % about
  the axle line (Z_SQUASH). The windscreen base ends at about z 22, the roof at about 33.
- Voxel solid at 0.25 mm. The source is a thick body (roof ~13 mm) over a stepped cavity, with a
  closed block in the nose. Only the OUTER skin is kept: an envelope is filled column by column
  (up to the top surface; under the wing only up to the boot lid; mirrors not filled) and its
  skin is taken. 1.1 mm, so 1.0 mm on horizontal panels after the squash. The bottom is open.
- Then the openings are cut: arches on our wheels, windscreen, side windows. Marching cubes,
  Taubin smoothing, about 120 k faces.

Output: ref/SB01.stl in the shell-STL frame that s43v2.body_mesh() expects
(x_stl = -y, y_stl = x + YF_STL, z_stl = z - BODY_DZ).

    python shell_sb.py [path/to/sarubaru_Gen2.stl]
"""
import os
import sys
import numpy as np
from scipy import ndimage

SRC = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(__file__), "ref", "sarubaru_Gen2.stl")
P = 0.25
YF_STL, BODY_DZ = 26.25, 0.5
WALL = 1.1
# source frame -> ours: arch centres of the source (length axis y), body centre x, source axle z
SRC_YF, SRC_YR, SRC_XC, SRC_ZA = -17.75, 16.6, 3.95, 5.39
S = 61.5 / (SRC_YR - SRC_YF)
AXLE_Z = 7.5
Z_SQUASH, Z_DROP = 0.92, 2.0
Z_CUT = 2.4                     # final ground clearance of the sill
ARCH_R, ARCH_Z = 9.5, 7.1       # our arches (final frame), as on the other shells
HOOD_DROP = 3.0                 # camera sightline: the source hood sits 2-3 mm into the 55 deg view
SIGHT_DEG = 10.0                # cowl lip trimmed under a plane this far below the lens (x 26.3, z 24.8)
HULL_D = 2.6                    # skin deeper than this under the slice hull is interior: dropped


def to_final_z(z, x=None):
    zf = AXLE_Z + (z - AXLE_Z) * Z_SQUASH - Z_DROP
    if x is None:
        return zf
    return zf - hood_drop(x, zf)


def _smooth(t):
    t = np.clip(t, 0.0, 1.0)
    return t * t * (3 - 2 * t)


def hood_drop(x, zf):
    """Lowers the hood and cowl (not the arches or the sills) so the fixed camera sees the road:
    HOOD_DROP at x < 6, fading to 0 at x 11 (the cockpit's front face, so the cowl over it stays
    where it was); nothing below z 12, full from z 20."""
    return HOOD_DROP * _smooth((11.0 - x) / 5.0) * _smooth((zf - 12.0) / 8.0)


def to_orig_z(z):
    return AXLE_Z + (z + Z_DROP - AXLE_Z) / Z_SQUASH


def load_body():
    import trimesh
    m = trimesh.load(SRC)
    b = max(m.split(only_watertight=False), key=lambda b: len(b.faces))
    v = b.vertices
    V = np.c_[(v[:, 1] - SRC_YF) * S, -(v[:, 0] - SRC_XC) * S, (v[:, 2] - SRC_ZA) * S + AXLE_Z]
    return trimesh.Trimesh(V, b.faces, process=True)


def top_center(solid, zs):
    """Roof line along x: highest solid z in a 4 mm band around the centre line."""
    c = solid.shape[1] // 2
    band = solid[:, c - 8:c + 9, :].any(axis=1)
    return np.where(band.any(axis=1), (zs[None, :] * band).max(axis=1), 0)


def build():
    body = load_body()
    vg = body.voxelized(P).fill()
    solid = np.pad(vg.matrix, 4)
    origin = vg.transform[:3, 3] - 4 * P
    nx, ny, nz = solid.shape
    xs = origin[0] + np.arange(nx) * P
    ys = origin[1] + np.arange(ny) * P
    zs = origin[2] + np.arange(nz) * P
    X, Y, Z = np.meshgrid(xs, ys, zs, indexing="ij", sparse=True)
    ay = np.abs(Y)

    # outer skin only. The envelope fills each column from the cut plane up to the body's top
    # surface (so the cavity, the inner steps and the nose block become solid). Under the wing
    # (x > 70.5) it fills only to the top of the first run from below (the boot lid), so the wing
    # gap stays open; mirrors (|y| > 23.4) are not filled at all.
    kz = np.arange(nz)[None, None, :]
    has = solid.any(axis=2)
    ktop = nz - 1 - np.argmax(solid[:, :, ::-1], axis=2)
    k0 = np.argmax(solid, axis=2)
    kend = np.argmax(~solid & (kz > k0[:, :, None]), axis=2) - 1        # end of the first run
    kfill = np.where((xs > 70.5)[:, None], kend, ktop)
    kcut = int(np.floor((to_orig_z(Z_CUT) - zs[0]) / P))
    fill = has[:, :, None] & (kz >= kcut) & (kz <= kfill[:, :, None]) & (np.abs(ys) < 23.4)[None, :, None]
    env = solid | fill
    cand = ~env & (Z >= to_orig_z(Z_CUT))             # below the cut is not air: no floor
    lab, _ = ndimage.label(cand)
    edge = np.unique(np.concatenate([lab[0].ravel(), lab[-1].ravel(), lab[:, 0].ravel(), lab[:, -1].ravel(), lab[:, :, -1].ravel()]))
    air = np.isin(lab, edge[edge > 0])                 # only air reachable from outside: no skins round sealed voids
    del lab, cand
    dist = ndimage.distance_transform_edt(~air) * P
    shell = env & (dist <= WALL) & (Z >= to_orig_z(Z_CUT))
    del dist, air, fill
    # The source's open windows let outside air reach the dash and inner tunnel, which then grow
    # skins inside the chassis space. Keep only skin within HULL_D of each x-slice's convex hull
    # (mirrors left out of the hull, so they stay).
    from skimage.morphology import convex_hull_image
    hull = np.zeros_like(env)
    core = env & (Z >= to_orig_z(Z_CUT)) & (np.abs(ys) < 23.4)[None, :, None]
    for i in range(env.shape[0]):
        if core[i].any():
            hull[i] = convex_hull_image(core[i])
    dh = ndimage.distance_transform_edt(hull) * P
    shell &= dh <= HULL_D
    del hull, core, dh

    # our arches (a circle in the final frame is an ellipse here)
    for xa in (0.0, 61.5):
        shell &= ~((X - xa) ** 2 + (Z_SQUASH * (Z - to_orig_z(ARCH_Z))) ** 2 < ARCH_R ** 2)

    # outer half-width of the body at each (x, z), for the A-pillars
    W = (np.abs(ys)[None, :, None] * solid).max(axis=1)[:, None, :]
    # windscreen: the glass runs from the cowl (x 11, z 25) up x = 11 + 1.24 (z - 25) to the roof
    # front (x ~24.5, z ~35.5). Cut that band and keep 2.0 mm A-pillars.
    xg = 11.0 + (Z - 25.0) * 1.24
    shell &= ~((X > 10.6) & (X < xg + 2.6) & (X < 25.0) & (Z > 25.4) & (Z < 35.0) & (ay < W - 2.0))
    # side windows: front from the A-pillar to 36.3, rear from 38.4 to the C-pillar; belt z 25.2,
    # 2.0 under the roof line
    xa = xg + 2.2
    xc = 58.0 - (Z - 25.5) * 0.8 - 1.2
    side = (ay > 9.0) & (Z > 25.2) & (Z < top_center(solid, zs)[:, None, None] - 2.0)
    shell &= ~(side & (((X > xa) & (X < 36.3)) | ((X > 38.4) & (X < xc))))
    # camera sightline: trim the cowl lip (x < 11.5, between the A-pillars) under a plane that
    # falls SIGHT_DEG from the lens. Final-frame z, so the hood drop is counted.
    sight = 24.8 - np.tan(np.radians(SIGHT_DEG)) * (26.3 - X)
    shell &= ~((X < 11.5) & (X > 2.0) & (ay < W - 2.0) & (to_final_z(Z, X) > sight))   # hood scoop (x < 2) kept whole
    # glass left along the pillars is a sheet under 1 mm that meshes as lace: open it away
    # (one-voxel opening: drops sheets under ~0.75 mm, the 1.1 mm skin stays)
    ball = ndimage.generate_binary_structure(3, 1)
    shell = ndimage.binary_opening(shell, ball, iterations=1)
    shell = keep_out(shell, xs, ys, zs)
    lab, n = ndimage.label(shell)                      # drop loose crumbs left by the cuts
    if n > 1:
        shell = lab == (np.argmax(np.bincount(lab.ravel())[1:]) + 1)
    return shell, origin


def keep_out(shell, xs, ys, zs, clear=1.6):
    """The cockpit module (camera tower, cell cage) rises to z 28.5 under the cowl: clear the
    shell from it by `clear` mm (voxel centres; ~0.8 mm left after smoothing), measured on the real part in the final frame."""
    import trimesh
    import cadquery as cq
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import s43v2
    tmp = os.path.join(os.path.dirname(os.path.abspath(__file__)), "ref", "_ko.stl")
    cq.exporters.export(s43v2.cockpit_module(), tmp, tolerance=0.05)
    ko = trimesh.load(tmp)
    os.remove(tmp)
    lo, hi = ko.bounds[0] - clear - P, ko.bounds[1] + clear + P
    i, j, k = np.nonzero(shell)
    zf = to_final_z(zs[k], xs[i])
    sel = ((xs[i] > lo[0]) & (xs[i] < hi[0]) & (ys[j] > lo[1]) & (ys[j] < hi[1]) & (zf > lo[2]) & (zf < hi[2]))
    pts = np.c_[xs[i[sel]], ys[j[sel]], zf[sel]]
    d = trimesh.proximity.signed_distance(ko, pts)          # + inside, - outside
    hit = d > -clear
    shell[i[sel][hit], j[sel][hit], k[sel][hit]] = False
    print("keep-out: cleared", int(hit.sum()), "voxels round cockpit_module")
    return shell


def to_mesh(vox, origin, target_faces=120000):
    from skimage.measure import marching_cubes
    import trimesh
    import fast_simplification
    v = ndimage.gaussian_filter(vox.astype(np.float32), 0.7)
    verts, faces, _, _ = marching_cubes(np.pad(v, 2), 0.5, spacing=(P, P, P), allow_degenerate=False)
    verts = verts - 2 * P + np.array(origin)
    m = trimesh.Trimesh(verts, faces, process=True)
    m = max(m.split(only_watertight=False), key=lambda c: len(c.faces))   # no loose crumbs
    # smooth on the even marching-cubes mesh, THEN decimate: Taubin on the decimated mesh slid
    # vertices up to 20 mm along its long triangles and pushed the cowl into the cockpit
    trimesh.smoothing.filter_taubin(m, lamb=0.5, nu=-0.53, iterations=20)
    vv, ff = fast_simplification.simplify(m.vertices, m.faces, target_reduction=max(0.0, 1 - target_faces / len(m.faces)))
    m = trimesh.Trimesh(vv, ff, process=True)
    m = max(m.split(only_watertight=False), key=lambda c: len(c.faces))
    trimesh.repair.fix_normals(m)
    return m


def main():
    import trimesh
    here = os.path.dirname(os.path.abspath(__file__))
    vox, origin = build()
    m = to_mesh(vox, origin)
    x, y, z = m.vertices.T
    z = to_final_z(z, x)
    out = trimesh.Trimesh(np.c_[-y, x + YF_STL, z - BODY_DZ], m.faces, process=False)
    if out.volume < 0:
        out.invert()                                    # outward normals
    out.export(os.path.join(here, "ref", "SB01.stl"))
    print("faces", len(m.faces), "L %.1f W %.1f z %.1f..%.1f" % (np.ptp(x), np.ptp(y), z.min(), z.max()),
          "x %.1f..%.1f" % (x.min(), x.max()), "vol %.0f" % abs(out.volume))


if __name__ == "__main__":
    main()
