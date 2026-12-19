"""VEXAR RX-1 "NEGEV": an original 1:43 rally shell for the S-43 chassis (no real car's design).

Why: the GT-R V2 and Subaru shells are copies of real, protected car designs (and V2 is a third-party
model). RX-1 is drawn from scratch around the chassis. It borrows rally *ideas*, never a car's look:

  short overhangs + raised nose/tail (approach/departure)  - 80s Group B and modern Rally1 practice
  separate box flares over wide tracks                     - Group A homologation flares
  roof scoop (cabin air)                                   - classic rally cooling
  hood louvres (heat extraction)                           - Rally1 / 90s WRC practice
  big rear wing on endplates, diffuser fins                - Rally1 aero
  mud flaps behind every wheel, light bar at the rear      - rally kit
VEXAR's own: a chevron "V" intake (the eagle's V), slot headlamps where the chassis LEDs sit, a
full-width rear light bar, door and fuel-cap details sized for MJF PA12 (>= 0.4 mm features).

Method (the lessons from SB01-SB03 and V2_print, SHELLS.md):
  outer skin = marching cubes of a designed signed-distance field (smooth blends with chosen radii,
               no traced or resampled real car), P_OUT 0.15 mm, then manifold simplify
  minus      = shell_sb3.cavity(): the hidden inner volume deeper than WALL + clearance pockets around
               every chassis part (steer 0/+-25, wheels at bump +0.75), never through the outer skin
  minus      = open bottom (z < 2.4), open windscreen in front of the fixed lens (camera NOT moved)
Frame: chassis frame while building (x rearward from the front axle, front of the car at -x).
Output ref/RX1.stl in the shell-STL frame s43v2.body_mesh() reads, and ref/RX1_view.stl (display).
Gate: python shell_check.py ref/RX1.stl
"""
import os
import sys
import numpy as np
from scipy.interpolate import PchipInterpolator as Pchip

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

P_OUT = float(os.environ.get("VEXAR_RX1_P", "0.15"))
WB = 61.5
YF_STL, BODY_DZ = 26.25, 0.5          # s43v2 shell frame
AXLE_Z = 7.5
WALL = 1.35
Z_CUT = 3.0                    # open bottom: every shell edge >= 3.0 above the ground (chassis lowest point 2.3)


# ------------------------------------------------------------------ SDF helpers
def smin(a, b, k):
    h = np.clip(0.5 + 0.5 * (b - a) / k, 0, 1)
    return b * (1 - h) + a * h - k * h * (1 - h)


def smax(a, b, k):
    return -smin(-a, -b, k)


def smax_all(ds, k):
    d = ds[0]
    for e in ds[1:]:
        d = smax(d, e, k)
    return d


def box(x, y, z, lo, hi, r=0.0):
    """Rounded box SDF between corners lo, hi (radius r)."""
    c = [(l + h) / 2 for l, h in zip(lo, hi)]
    e = [(h - l) / 2 - r for l, h in zip(lo, hi)]
    q = [np.abs(p - ci) - ei for p, ci, ei in zip((x, y, z), c, e)]
    out = np.sqrt(sum(np.maximum(qi, 0) ** 2 for qi in q))
    return out + np.minimum(np.maximum(np.maximum(q[0], q[1]), q[2]), 0) - r


def line2(px, pz, a, b):
    """Signed distance to the line a->b in the x-z plane, positive on the left of a->b."""
    t = np.array(b, float) - np.array(a, float)
    t /= np.linalg.norm(t)
    return (px - a[0]) * (-t[1]) + (pz - a[1]) * t[0]


# ------------------------------------------------------------------ brand marks (official outlines, brand_vec.json)
_LOGO = {}


def logo(name, u, v, width):
    """Signed distance (mm) to the VEXAR mark `name` ('eagle' / 'wordmark') drawn `width` mm wide,
    centred on (u, v) = (0, 0), u to the right, v up as on the brand sheet. Negative inside."""
    from scipy import ndimage
    if name not in _LOGO:
        import json
        from PIL import Image, ImageDraw
        d = json.load(open(os.path.join(HERE, "brand_vec.json")))
        asp, W, pad = d["_" + name + "_aspect"], 2400, 60
        H = int(W * asp) + 2 * pad
        im = Image.new("L", (W + 2 * pad, H), 0)
        dr = ImageDraw.Draw(im)
        tr = lambda pts: [((x + 0.5) * W + pad, (-y + asp / 2) * W + pad) for x, y in pts]
        for ext, holes in d[name]:
            dr.polygon(tr(ext), fill=255)
            for h in holes:
                dr.polygon(tr(h), fill=0)
        a = np.asarray(im) > 127
        sd = (ndimage.distance_transform_edt(~a) - ndimage.distance_transform_edt(a)) / W     # units of the width
        _LOGO[name] = (sd.astype(np.float32), W, pad, asp)
    sd, W, pad, asp = _LOGO[name]
    col = (u / width + 0.5) * W + pad
    row = (-v / width + asp / 2) * W + pad
    out = ndimage.map_coordinates(sd, [row.ravel(), col.ravel()], order=1, mode="nearest").reshape(np.shape(u))
    return out * width


# ------------------------------------------------------------------ the design
# centreline heights (chassis frame) -- every value checked against the chassis envelope (s43v2 parts
# + 0.8 pocket + 1.2 wall): hood >= 22.9 over the cockpit electronics at x 10-20, roof >= 31.7 at x 30
Z_HOOD = Pchip([-21, -18.5, -14, -8, 0, 8, 12, 15, 20, 30, 46, 56, 64, 72, 78, 82.5],
               [12.5, 15.4, 17.9, 19.3, 20.9, 22.5, 23.0, 23.2, 22.8, 22.4, 22.4, 23.6, 25.4, 26.0, 25.2, 23.4])
W_CORE = Pchip([-21.5, -19, -15, -9, 0, 40, 72, 78, 81, 83],
               [14.0, 16.8, 18.6, 19.3, 19.4, 19.3, 19.6, 19.3, 18.2, 15.0])
Z_ROOF = Pchip([22, 28, 34, 40, 47], [31.2, 32.0, 32.3, 32.1, 31.3])
COWL, HEADER = (14.2, 23.4), (24.5, 31.2)            # windscreen, side view
HATCH_A, HATCH_B = (45.0, 31.6), (66.0, 26.9)        # fastback line to the wing deck
FLARES = ((0.0, 12.8, 22.4, 19.4), (WB, 13.4, 23.0, 20.6))     # (axle x, half length, half width, top z)
ARCH_R = (9.7, 9.7)


def sdf(x, y, z, arches=True):
    ay = np.abs(y)
    # lower body: hood/deck on top, bodyside crown, curved nose and tail faces, raised under nose/tail
    top = z - (Z_HOOD(x) - 0.0032 * y * y - 0.02 * np.maximum(ay - 11.0, 0) ** 2)
    side = ay - (W_CORE(x) - 0.006 * (z - 10.0) ** 2 - 0.02 * np.maximum(z - 17.0, 0) ** 2 - 0.25 * np.maximum(5.0 - z, 0) ** 2)
    nose = (-19.6 - x) + 0.008 * (z - 8.0) ** 2 + 0.03 * np.maximum(z - 9.0, 0) ** 2 + 0.006 * y * y
    tail = (x - 81.2) + 0.008 * (z - 15.0) ** 2 + 0.004 * y * y
    zb = np.interp(x, [-22, -16, -11, -7, 70, 74, 78, 84], [6.5, 4.6, 3.2, -1.5, -1.5, 3.2, 4.6, 7.0])   # below the cut: no floor film   # approach / departure
    d_low = smax_all([top, side, nose, tail, zb - z], 1.3)
    # greenhouse: steep windscreen, crowned roof, fastback, tumblehome sides
    ws = line2(x, z, COWL, HEADER)
    roof = z - (Z_ROOF(x) - 0.006 * y * y)
    hatch = line2(x, z, HATCH_B, HATCH_A) * -1.0
    cab_side = ay - (17.6 - 0.31 * (z - 23.0))
    d_cab = smax_all([ws, roof, hatch, cab_side, 16.0 - z, x - 70.0, 12.0 - x], 1.1)
    d = smin(d_low, d_cab, 0.9)
    # box flares, blended into the body sides
    for (xa, hl, hw, zt), r in zip(FLARES, ARCH_R):
        ring = np.sqrt((x - xa) ** 2 + (z - AXLE_Z - 0.3) ** 2) - (r + hl - 9.4)    # fender follows the arch
        f = smax_all([ay - hw, ring, z - zt, -1.5 - z, 6.0 - ay, np.abs(x - xa) - hl], 1.0)
        d = smin(d, f, 1.5)
    # roof scoop (cabin air), mirrors
    scoop = box(x, y, z, (27.0, -3.6, 30.0), (36.0, 3.6, 33.9), 0.9)
    scoop = smax(scoop, line2(x, z, (27.0, 32.0), (36.0, 34.4)), 0.4)
    d = smin(d, scoop, 0.8)
    lip = smax(box(x, y, z, (43.0, -14.0, 30.0), (48.6, 14.0, 32.4), 0.6), line2(x, z, (43.0, 31.8), (48.6, 32.6)), 0.3)
    d = smin(d, lip, 0.6)
    for s in (1, -1):
        mir = box(x, s * y, z, (20.2, 17.6, 23.2), (23.4, 20.8, 25.4), 0.8)
        d = smin(d, mir, 0.5)
    # rear wing: two uprights, a cambered blade, big endplates
    for s in (1, -1):
        up = box(x, s * y, z, (70.0, 7.3, 24.0), (73.6, 8.7, 30.2), 0.4)
        d = smin(d, up, 0.6)
        ep = box(x, s * y, z, (67.6, 20.4, 26.8), (78.6, 21.8, 32.2), 0.5)
        ep = smax(ep, line2(x, z, (67.6, 29.2), (71.0, 32.8)), 0.3)      # raked leading edge
        d = smin(d, ep, 0.3)
    camber = 0.012 * (x - 73.0) ** 2 - 0.105 * (x - 73.1)                         # camber + 6 deg angle of attack
    blade = box(x, y, z + camber, (68.4, -21.0, 29.8), (77.8, 21.0, 31.2), 0.5)    # 1.4 thick everywhere
    d = smin(d, blade, 0.35)
    # mud flaps behind every wheel, rear diffuser fins
    for xa, r in zip((0.0, WB), ARCH_R):
        for s in (1, -1):
            fl = box(x, s * y, z, (xa + r + 0.3, 15.6, 1.0), (xa + r + 1.7, 21.6, 6.6), 0.3)
            d = smin(d, fl, 0.4)
    for yf in (-8.0, -4.0, 0.0, 4.0, 8.0):
        fin = box(x, y, z, (74.0, yf - 0.65, 3.4), (80.6, yf + 0.65, 6.2), 0.3)
        d = smin(d, fin, 0.3)
    # front splitter lip
    d = smin(d, box(x, y, z, (-21.2, -17.0, 4.4), (-16.0, 17.0, 5.8), 0.5), 0.6)       # high rally splitter: clears ramps
    # ---------------------------------------------------------------- cuts (all outside air: the cavity keeps WALL behind them)
    for (xa, r) in zip((0.0, WB), ARCH_R) if arches else ():
        arch = np.sqrt((x - xa) ** 2 + (z - AXLE_Z - 0.3) ** 2) - r
        d = smax(d, -arch, 0.4)                         # through the whole width: no inner arch liners
    # chevron "V" intake on the nose (recess 0.9) and a lower intake slot
    vx = x + 19.6
    chev = smax_all([np.abs(np.abs(y) * 0.42 + z - 9.6) - 0.85, ay - 8.5, -vx - 2.0, vx - 0.9], 0.25)
    d = smax(d, -chev, 0.2)
    # slot headlamps where the chassis LEDs are (y +-11, z 10.7): through the wall, 5.2 x 1.8
    for s in (1, -1):
        d = smax(d, -box(x, s * y, z, (-24.0, 8.6, 9.8), (-17.6, 13.8, 11.6), 0.6), 0.2)
        d = smax(d, -box(x, s * y, z, (-24.0, 14.2, 9.9), (-18.0, 15.4, 11.5), 0.5), 0.2)    # second lamp
    # rear light bar (recess) with the two tail-lamp slots through it (LEDs at y +-11.6, z 16.7)
    d = smax(d, -box(x, y, z, (80.0, -14.0, 16.0), (86.0, 14.0, 17.4), 0.5), 0.2)
    for s in (1, -1):
        d = smax(d, -box(x, s * y, z, (79.6, 9.4, 15.6), (86.0, 14.0, 17.8), 0.5), 0.2)
    # hood louvres: two banks of 4 slots (where the hood is high over the chassis)
    for s in (1, -1):
        for i in range(4):
            xl = -1.6 + 2.0 * i
            slot = box(x, s * y, z, (xl, 5.0, 10.0), (xl + 0.9, 11.5, 40.0), 0.3)
            d = smax(d, -smax(slot, -(z - (Z_HOOD(x) - 0.0032 * y * y - 0.7)), 0.2), 0.15)
    # side vents behind the front flare: 3 slanted slots
    for s in (1, -1):
        for i in range(3):
            xs = 13.5 + 1.6 * i
            sl = smax_all([np.abs(line2(x, z, (xs, 8.0), (xs + 2.4, 15.0))) - 0.35, 8.5 - z, z - 14.5, 19.3 - s * y], 0.15)
            d = smax(d, -sl, 0.15)
    # side glass recess (0.35 deep, for tinted livery) and door shut lines (0.4 wide, 0.35 deep)
    win = smax_all([ws + 1.5, z - (Z_ROOF(x) - 0.006 * y * y) + 1.4, 22.9 - z, hatch + 2.0, x - 47.0], 0.6)
    win = smax(win, (17.6 - 0.31 * (z - 23.0)) - 0.35 - ay, 0.1)
    d = smax(d, -win, 0.1)
    door = np.minimum(np.abs(x - 19.6), np.abs(x - 41.6))
    shut = smax_all([door - 0.2, 5.0 - z, z - 23.4, 19.0 - ay], 0.1)
    sill = smax_all([np.abs(z - 5.0) - 0.2, 19.6 - x, x - 41.6, 19.0 - ay], 0.1)
    d = smax(d, -np.minimum(shut, sill), 0.1)
    # door handles (recess) and fuel cap ring (right rear quarter)
    for s in (1, -1):
        d = smax(d, -box(x, s * y, z, (37.0, 18.0, 19.6), (39.4, 30.0, 20.3), 0.3), 0.1)
    fc = smax_all([np.abs(np.sqrt((x - 52.0) ** 2 + (z - 20.5) ** 2) - 1.5) - 0.2, 18.0 + y], 0.1)
    d = smax(d, -fc, 0.1)
    # brand: eagle debossed on the hood (beak forward), VEXAR on the wing, eagle on the tail panel (0.3-0.35 deep)
    near = (x > -18) & (x < -3.5) & (ay < 5.5) & (z > 14)
    if near.any():
        e = np.full(x.shape, 9.0)
        e[near] = logo("eagle", -(x[near] + 10.8), -y[near], 11.6)
        hood_s = Z_HOOD(x) - 0.0032 * y * y - 0.35
        d = smax(d, -smax(e, hood_s - z, 0.05), 0.05)
    camber_top = 31.2 - 0.012 * (x - 73.0) ** 2 + 0.105 * (x - 73.1)
    near = (x > 68.0) & (x < 78.2) & (ay < 17.5) & (z > 29.0) & (z < 33.0)
    if near.any():
        w = np.full(x.shape, 9.0)
        w[near] = logo("wordmark", y[near], -(x[near] - 73.1), 30.0)
        d = smax(d, -smax(w, camber_top - 0.3 - z, 0.05), 0.05)
    tail_s = 81.2 - 0.008 * (z - 15.0) ** 2 - 0.004 * y * y - 0.35
    near = (x > 78.0) & (ay < 6.5) & (z > 7.0) & (z < 15.4)
    if near.any():
        t = np.full(x.shape, 9.0)
        t[near] = logo("eagle", y[near], z[near] - 11.0, 11.0)
        d = smax(d, -smax(t, tail_s - x, 0.05), 0.05)
    return d


def outer_mesh(arches=True, p=None):
    from skimage.measure import marching_cubes
    import trimesh
    P = p or P_OUT
    lo, hi = np.array([-24.0, -25.5, -2.0]), np.array([86.0, 25.5, 36.0])
    n = np.ceil((hi - lo) / P).astype(int) + 1
    xs, ys, zs = (lo[i] + np.arange(n[i]) * P for i in range(3))
    vol = np.empty(n, np.float32)
    Y, Z = np.meshgrid(ys, zs, indexing="ij")
    for i, xv in enumerate(xs):
        vol[i] = sdf(np.full_like(Y, xv), Y, Z, arches)
    vol[:, :, 0] = np.maximum(vol[:, :, 0], 0.01)        # closed at the bottom of the grid (cut away later)
    verts, faces, _, _ = marching_cubes(np.pad(vol, 1, constant_values=1.0), 0.0, spacing=(P,) * 3)
    del vol
    m = trimesh.Trimesh(verts + lo - P, faces[:, ::-1], process=True)
    m = max(m.split(only_watertight=False), key=lambda c: len(c.faces))
    if not m.is_watertight:                              # MC ambiguities on sub-voxel slivers: repair
        import pymeshfix
        mf = pymeshfix.MeshFix(np.asarray(m.vertices), np.asarray(m.faces))
        mf.repair()
        m = trimesh.Trimesh(mf.points, mf.faces, process=True)
        print("outer repaired: watertight", m.is_watertight)
    if m.volume < 0:
        m.invert()
    return m


def main():
    import trimesh
    import manifold3d as mf
    import shell_sb3 as s3
    s3.RIDE_UP = 0.0
    s3.WALL = WALL
    s3.Z_CUT = 0.6                  # cavity runs down below the cut (no floor film); the cut itself is Z_CUT
    _cp = s3.chassis_points
    s3.chassis_points = lambda wb: _cp(WB)
    s3.WS_BOT = (COWL[0] + 0.4, COWL[1] + 0.3, 14.6)
    s3.WS_TOP = (HEADER[0] - 0.4, HEADER[1] - 0.6, 12.6)
    if os.environ.get("VEXAR_RX1_OUTER"):                # reuse a preview of the same design (shell frame)
        b = trimesh.load(os.environ["VEXAR_RX1_OUTER"])
        X, Y, Z = b.vertices.T
        body = trimesh.Trimesh(np.c_[Y - YF_STL, -X, Z + BODY_DZ], b.faces, process=True)
    else:
        body = outer_mesh()
    print("outer faces %d watertight %s" % (len(body.faces), body.is_watertight))
    B = s3.to_manifold(body)
    B = B.simplify(0.012)
    body = s3.from_manifold(B)
    print("outer simplified %d faces, watertight %s" % (len(body.faces), body.is_watertight))
    # the cavity comes from the same body WITHOUT the wheel arches: the arches are then cut from the outer
    # skin only, so no arch-liner walls are left across the inside of the car (they hit the rack, knuckles,
    # front magnets and the tail badge in v2 of this script)
    cav = s3.cavity(outer_mesh(arches=False, p=0.25))
    print("cavity faces", len(cav.faces), "watertight", cav.is_watertight)
    S = B - s3.to_manifold(cav)
    s3.Z_CUT = Z_CUT
    for c in s3.cutters(WB):
        S = S - c
    # lamp light tunnels, cut AFTER the cavity (as SDF cuts they moved the protected skin band onto the LEDs):
    # from the lamp recess to 0.5 in front of each chassis LED (front LEDs x -12.8, rear x 77.4)
    for s_ in (1, -1):
        for lo, hi in (((-24.0, 9.4, 10.0), (-13.3, 13.0, 11.4)), ((77.9, 10.0, 15.95), (86.0, 13.2, 17.45))):
            a, b = np.array(lo), np.array(hi)
            if s_ < 0:
                a[1], b[1] = -hi[1], -lo[1]
            S = S - mf.Manifold.cube(list(map(float, b - a))).translate(list(map(float, a)))
    m = s3.from_manifold(S)
    m = max(m.split(only_watertight=False), key=lambda c: len(c.faces))
    x, y, z = m.vertices.T
    out = trimesh.Trimesh(np.c_[-y, x + YF_STL, z - BODY_DZ], m.faces, process=False)
    if out.volume < 0:
        out.invert()
    name = os.environ.get("VEXAR_RX1_OUT", "RX1")
    out.export(os.path.join(HERE, "ref", name + ".stl"))
    print("RX1 faces", len(out.faces), "L %.1f W %.1f z %.1f..%.1f" % (np.ptp(x), np.ptp(y), z.min(), z.max()),
          "vol %.0f mm3 (PA12 %.1f g)" % (abs(out.volume), abs(out.volume) * 1.01e-3), "watertight", out.is_watertight)
    # lamp light paths: from each chassis LED straight out, the first shell surface must be the outer skin
    # (i.e. the ray must not meet a wall before the slot)
    chk = trimesh.Trimesh(np.c_[out.vertices[:, 1] - YF_STL, -out.vertices[:, 0], out.vertices[:, 2] + BODY_DZ], out.faces)
    for nm, o, dv in (("front", (-12.9, 11.0, 10.7), -1), ("rear", (77.5, 11.6, 16.7), 1)):
        for sgn in (1, -1):
            loc, _, _ = chk.ray.intersects_location([[o[0], sgn * o[1], o[2]]], [[dv, 0, 0]])
            print("lamp path %s %+d: %s" % (nm, sgn, "CLEAR" if len(loc) == 0 else "BLOCKED at x %s" % np.round(np.sort(loc[:, 0]), 2)))
    import fast_simplification
    vv, ff = fast_simplification.simplify(np.asarray(out.vertices, np.float32), np.asarray(out.faces), target_reduction=max(0.0, 1 - 60000 / len(out.faces)))
    trimesh.Trimesh(vv, ff).export(os.path.join(HERE, "ref", name + "_view.stl"))


if __name__ == "__main__":
    if os.environ.get("VEXAR_RX1_PREVIEW"):              # outer skin only, shell frame, for quick looks
        import trimesh
        b = outer_mesh()
        x, y, z = b.vertices.T
        trimesh.Trimesh(np.c_[-y, x + YF_STL, z - BODY_DZ], b.faces).export(os.environ["VEXAR_RX1_PREVIEW"])
        print("preview", len(b.faces), b.is_watertight)
    else:
        main()
