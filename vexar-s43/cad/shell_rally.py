"""VEXAR RALLY PROTO 01: the 1:43 shell from Asaf's illustration (ref/RALLY_PROTO_01.png), fitted
to the S-43 v2 chassis.

How it is made:
- The side and top views of the illustration are traced in pixels: the side outline, the arches,
  the belt line, the plan outline, the greenhouse width, and where each feature sits. The tables
  below keep the pixel values, so every dimension can be traced back to the picture.
- Scale: the two arch centres are 616.2 px apart in the side view, which is our wheelbase 61.5 mm
  (0.0998 mm/px). The top view is scaled to the same overall length (0.1006 mm/px).
- The camera does NOT move (lens x 26.3, z 24.8). To give it a view over the hood, the shell sits
  0.8 mm lower on the wheels than the picture's arch centre, and the rear of the hood falls 1.6 mm
  more toward the windscreen (HOOD_DROP, tapering to 0 at the nose and at the roof). Those are the
  only deviations from the illustration. The roof pod is kept as a styling element.
- The solid is built from those laws on a 0.25 mm voxel grid, rounded (about R1), hollowed to a
  1.0 mm wall with an open bottom, then the features are cut or added. The surface comes from
  marching cubes with Taubin smoothing and is decimated to about 120 k faces
  (plus a 30 k display mesh, ref/RALLY01_view.stl, for the assembly GLB). The traced tables are
  smoothed along x (slerp) so the pixel knots leave no creases.
- Open windscreen and side windows (no glazing), as on V2. Badges and the number-plate emblem are
  left off the shell; branding comes from the livery.

Output: ref/RALLY01.stl in the shell-STL frame that s43v2.body_mesh() expects
(x_stl = -y, y_stl = x + YF_STL, z_stl = z - BODY_DZ).

    python shell_rally.py
"""
import os
import numpy as np
from scipy import ndimage

P = float(os.environ.get("VEXAR_SHELL_P", 0.25))
YF_STL, BODY_DZ = 26.25, 0.5
WALL = 1.0
HOOD_DROP = 1.6

# ---------------------------------------------------------------- pixel -> mm
SX, SCOL, SROW, SZ0 = 0.0998, 278.0, 442.0, 7.1            # side view: front axle col 278; arch centre row 442 at z 7.1 (axle 7.5)
TX, TCOL, TROW = 0.1006, 67.0, 416.0                        # top view: nose col 67, centre line row 416
TX0 = (59 - SCOL) * SX                                      # nose x (side col 59)


def sx(c): return (np.asarray(c, float) - SCOL) * SX
def sz(r): return SZ0 + (SROW - np.asarray(r, float)) * SX
def tx(c): return TX0 + (np.asarray(c, float) - TCOL) * TX
def ty(r): return (TROW - np.asarray(r, float)) * TX
def side_tab(pts): return [(float(sx(c)), float(sz(r))) for c, r in pts]
def top_tab(pts): return [(float(tx(c)), float(ty(r))) for c, r in pts]


# side view, panel pixels (col, row)
TOPLINE = side_tab([(59, 470), (66, 445), (76, 410), (88, 378), (100, 350), (109, 334), (134, 317), (159, 306),
                    (184, 297), (209, 287), (259, 279), (334, 271), (362, 273), (384, 270), (409, 256), (434, 242),
                    (459, 228), (484, 214), (505, 190), (520, 175), (640, 172), (860, 173), (905, 205), (950, 250),
                    (1000, 257), (1040, 262), (1062, 274), (1078, 298), (1084, 340), (1082, 420), (1072, 455)])
BOTLINE = side_tab([(59, 474), (84, 487), (110, 491), (190, 493), (380, 491), (800, 490), (990, 468),
                    (1060, 465), (1075, 455)])
BELT = side_tab([(362, 273), (420, 301), (600, 291), (800, 282), (860, 274), (905, 262), (950, 252)])
GREEN_X = (float(sx(362)), float(sx(950)))                  # windscreen base .. C-pillar foot
ARCHES = [(float(sx(278.0)), 95.3 * SX), (float(sx(894.2)), 95.5 * SX)]
# top view, panel pixels (col, upper edge row); the mirrors are left out of the plan (added as parts)
PLAN = top_tab([(67, 330), (75, 290), (90, 255), (109, 238), (149, 218), (189, 203), (229, 195), (269, 193),
                (349, 193), (389, 202), (709, 201), (749, 198), (789, 190), (869, 189), (909, 191), (949, 194),
                (975, 205), (1000, 228), (1040, 246), (1070, 250), (1085, 262)])
GLASS_HALF = 181 * TX                                       # side glass line seen from above, row 235
ROOF_HALF = 144 * TX                                        # roof panel edge, row 272


def lerp(tab, x):
    a = np.array(tab, float)
    return np.interp(x, a[:, 0], a[:, 1])


_XS = np.arange(-30.0, 95.0, 0.05)
_SM = {}


def slerp(tab, x, sig=0.9):
    """The traced table, smoothed along x (Gaussian, sig mm): straight segments between pixel
    knots would leave a crease at every knot. Moves the outline by well under 0.1 mm elsewhere."""
    k = (id(tab), sig)
    if k not in _SM:
        from scipy.ndimage import gaussian_filter1d
        _SM[k] = gaussian_filter1d(lerp(tab, _XS), sig / 0.05, mode="nearest")
    return np.interp(x, _XS, _SM[k])


def smoothstep(e0, e1, x):
    t = np.clip((x - e0) / (e1 - e0), 0, 1)
    return t * t * (3 - 2 * t)


def hood_drop(x):
    return HOOD_DROP * smoothstep(float(sx(100)), float(sx(355)), x) * (1 - smoothstep(float(sx(384)), float(sx(505)), x))


def topline(x):
    return slerp(TOPLINE, x) - hood_drop(x)


def build():
    xs = np.arange(-24.0, 85.0 + P, P)
    ys = np.arange(-25.5, 25.5 + P, P)
    zs = np.arange(0.0, 38.0 + P, P)
    X, Y, Z = np.meshgrid(xs, ys, zs, indexing="ij", sparse=True)
    ay = np.abs(Y)
    x0, x1 = TOPLINE[0][0], TOPLINE[-3][0]

    top = topline(X)
    half = slerp(PLAN, X)
    belt = slerp(BELT, X)
    g0, g1 = GREEN_X
    ingreen = (X > g0) & (X < g1)
    crown = 1.0 * (ay / np.maximum(half, 1)) ** 2                   # hood/deck/roof fall ~1 mm to the sides
    # section law: full plan width up to the belt, then the greenhouse tapers glass line -> roof edge
    gh = np.where(ingreen, GLASS_HALF - (GLASS_HALF - ROOF_HALF) * np.clip((Z - belt) / np.maximum(top - belt, 1), 0, 1), half)
    shoulder = np.where(ingreen, smoothstep(belt - 1.4, belt + 0.2, Z), 0)
    w = half * (1 - shoulder) + np.minimum(gh, half) * shoulder
    w = w - np.clip(5.0 - Z, 0, None) * 0.30                            # sill tuck
    solid = (Z <= top - crown) & (ay <= w) & (X >= x0) & (X <= x1 + 1.3)
    solid = ndimage.gaussian_filter(solid.astype(np.float32), 0.8 / P) > 0.5

    # ---- parts joined before hollowing (hollow, light)
    roof = sz(172)
    pod = (X >= sx(505)) & (X <= sx(642)) & (ay <= 4.6 - np.clip(X - sx(620), 0, None) * 0.3) & (Z <= roof + 1.4) & (Z >= roof - 3)
    solid |= ndimage.gaussian_filter(pod.astype(np.float32), 0.5 / P) > 0.5
    hs = (X >= tx(140)) & (X <= tx(265)) & (ay <= 6.0 - (X - tx(140)) * 0.08)          # hood scoop
    hz = topline(X) - 1.0 * (ay / 20) ** 2 + 1.2 * (1 - smoothstep(tx(210), tx(265), X))
    solid |= ndimage.gaussian_filter((hs & (Z <= hz) & (Z >= hz - 3)).astype(np.float32), 0.4 / P) > 0.5
    for s in (1, -1):                                                     # mirrors, side cols 430..470
        e = ((X - sx(450)) / 1.9) ** 2 + ((Y - s * 22.0) / 1.6) ** 2 + ((Z - sz(292)) / 1.25) ** 2 <= 1
        st = (np.abs(X - sx(452)) <= 0.5) & (Y * s >= 19.0) & (Y * s <= 21.2) & (np.abs(Z - sz(305)) <= 0.5)
        solid |= e | st

    inside = ndimage.distance_transform_edt(solid) * P
    shell = solid & (inside <= WALL) & (Z >= lerp(BOTLINE, X))
    del inside
    outside = ndimage.distance_transform_edt(~solid) * P               # for raised lenses

    # ---- openings
    for xa, ra in ARCHES:
        shell &= ~(np.sqrt((X - xa) ** 2 + (Z - SZ0) ** 2) < ra)
    zt = topline(X)
    # windscreen (open): between the A-pillars, above the cowl, below the header
    shell &= ~((X > sx(372)) & (X < sx(503)) & (Z > topline(sx(372)) + 0.3) & (ay < GLASS_HALF - 1.9 - np.clip(Z - belt, 0, None) * 0.25) & (Z < sz(196)))
    # side windows (open): front + rear door glass, B-pillar at side cols 643..667
    sideg = (ay > 9.0) & (Z > belt + 0.4) & (Z < sz(203))
    fw = (X > sx(425) - (Z - sz(300)) * 1.25) & (X < sx(643))
    rw = (X > sx(667)) & (X < sx(858) + (sz(205) - Z) * 1.6)
    shell &= ~(sideg & (fw | rw))
    # hood louvres: top cols 190..290, rows 255..300 -> 6 raked slots per side
    for i in range(6):
        c0 = float(tx(192 + i * 16))
        for s in (1, -1):
            u = X - (Y * s - ty(300)) * 0.45
            shell &= ~((u > c0) & (u < c0 + 0.75) & (Y * s > ty(300)) & (Y * s < ty(255)) & (Z > zt - 2.0))
    shell &= ~((X > tx(138)) & (X < tx(146)) & (ay < 5.2) & (Z > zt) & (Z < zt + 1.0))      # scoop mouth
    # front: upper grille, wide lower intake (the front LEDs show through it), fog-lamp pockets
    fr = X < sx(100)
    shell &= ~(fr & (ay < 6.5) & (Z > sz(372)) & (Z < sz(342)))
    shell &= ~(fr & (ay < 12.2) & (Z > sz(455)) & (Z < sz(405)))
    for s in (1, -1):
        shell &= ~(fr & (Y * s > 13.2) & (Y * s < 16.6) & (Z > sz(440)) & (Z < sz(412)))
    # fender vent behind the front wheel (cols 380..392) and rear-door intake (cols 735..772)
    pl = slerp(PLAN, X)
    shell &= ~((X > sx(381)) & (X < sx(392)) & (Z > sz(458)) & (Z < sz(335)) & (ay > pl - 1.8))
    shell &= ~((X > sx(735) + (Z - sz(410)) * 0.5) & (X < sx(772)) & (Z > sz(410)) & (Z < sz(352)) & (ay > pl - 1.8))
    # diffuser slots
    rr = X > sx(1040)
    for k in range(-3, 4):
        shell &= ~(rr & (np.abs(Y - k * 3.4) < 0.4) & (Z < sz(440)))
    # raised lamp lenses (0.3): headlights side cols 100..200 rows 335..372, tail lamps cols 975.. rows 287..335
    hl = (X > sx(100)) & (X < sx(200) - (Z - sz(372)) * 1.8) & (Z > sz(372)) & (Z < sz(335)) & (ay > 9.0)
    tl = (X > sx(975)) & (Z > sz(335)) & (Z < sz(287)) & (ay > 10.5)
    shell |= (hl | tl) & ~solid & (outside <= 0.3)

    # ---- rear wing (side cols 850..1085, top cols 940..1080, span to row 245) on two stalks
    xb0, xb1 = float(tx(940)), float(sx(1085))
    t = (X - xb0) / (xb1 - xb0)
    zb = sz(176) + 0.25 * t
    camber = 0.6 * np.sin(np.clip(t, 0, 1) * np.pi)
    blade = (X >= xb0) & (X <= xb1) & (ay <= ty(245)) & (Z <= zb + camber) & (Z >= zb + camber - 1.25 + 0.5 * t)
    ends = (X >= sx(965)) & (X <= xb1 + 0.6) & (ay >= ty(245) - 0.8) & (ay <= ty(245)) & (Z >= sz(262) + (X - sx(965)) * 0.18) & (Z <= zb + 1.0)
    strakes = np.zeros(blade.shape, bool)
    for yy in (ty(300), -ty(300)):                                       # two wing stalks on the boot lid
        strakes |= (np.abs(Y - yy) <= 0.45) & (X >= xb0 + 1.0) & (X <= xb1 - 1.5) & (Z <= zb) & (Z >= topline(X) - 1.0)
    shell |= blade | ends | strakes
    return shell, (xs[0], ys[0], zs[0])


def to_mesh(vox, origin, target_faces=120000):
    from skimage.measure import marching_cubes
    import trimesh
    import fast_simplification
    v = ndimage.gaussian_filter(vox.astype(np.float32), 0.7)
    verts, faces, _, _ = marching_cubes(np.pad(v, 2), 0.5, spacing=(P, P, P), allow_degenerate=False)
    verts = verts - 2 * P + np.array(origin)
    m = trimesh.Trimesh(verts, faces, process=True)
    vv, ff = fast_simplification.simplify(m.vertices, m.faces, target_reduction=max(0.0, 1 - target_faces / len(m.faces)))
    m = trimesh.Trimesh(vv, ff, process=True)
    trimesh.smoothing.filter_taubin(m, lamb=0.5, nu=-0.53, iterations=25)
    trimesh.repair.fix_normals(m)
    return m


def main():
    import trimesh
    here = os.path.dirname(os.path.abspath(__file__))
    vox, origin = build()
    m = to_mesh(vox, origin)
    x, y, z = m.vertices.T
    trimesh.Trimesh(np.c_[-y, x + YF_STL, z - BODY_DZ], m.faces, process=False).export(os.path.join(here, "ref", "RALLY01.stl"))
    import fast_simplification
    vv, ff = fast_simplification.simplify(m.vertices, m.faces, target_reduction=1 - 30000 / len(m.faces))
    v = trimesh.Trimesh(vv, ff, process=True)
    trimesh.smoothing.filter_taubin(v, lamb=0.5, nu=-0.53, iterations=8)
    trimesh.repair.fix_normals(v)
    x2, y2, z2 = v.vertices.T                  # display mesh for the assembly GLB (s43v2.body_shape)
    trimesh.Trimesh(np.c_[-y2, x2 + YF_STL, z2 - BODY_DZ], v.faces, process=False).export(os.path.join(here, "ref", "RALLY01_view.stl"))
    print("faces", len(m.faces), "L %.1f W %.1f H %.1f" % (np.ptp(x), np.ptp(y), z.max()), "x %.1f..%.1f" % (x.min(), x.max()))


if __name__ == "__main__":
    main()
