"""VEXAR RX-1 "NEGEV": an original 1:43 rally shell for the S-43 chassis (no real car's design).

Why: the GT-R V2 and Subaru shells are copies of real, protected car designs (and V2 is a third-party
model). RX-1 is drawn from scratch around the chassis. It borrows rally *ideas*, never a car's look:

  short overhangs + raised nose/tail (approach/departure)  - 80s Group B and modern Rally1 practice
  separate box flares over wide tracks                     - Group A homologation flares
  roof scoop (cabin air)                                   - classic rally cooling
  hood louvres (heat extraction)                           - Rally1 / 90s WRC practice
  ducktail and diffuser fins                               - rally / muscle aero (v3.4: no wing)
  mud flaps, light bar                                      - rally kit (v3.4: flaps gone with the higher cut)
VEXAR's own: falcon-eye tail sockets, (brand v2, 2026-12-22: the Apex V emblem replaces the falcon) in hood, tail and door, door and fuel-cap details
sized for MJF PA12 (>= 0.4 mm features).

v3.4 (owner, 2026-12-19), each line an owner request:
  * front and rear redone in the spirit of a 70s muscle car (owner photo "as inspiration"; the face is
    ours, not that car's): shark nose, full-width deep mouth with the round lamps on the chassis LEDs,
    a horizontal grille, a bright bumper blade, a black chin lip.
  * v3.4e rear, redone again ("I don't like the rear", owner photos of a front-engine supercar as
    inspiration only): a smooth body-colour tail, one dark "falcon-eye" socket a side pointed inboard
    holding the two round lamps, the falcon debossed between them, the ducktail as the lip, a wide
    0.8 mm-deep black diffuser (|y| < 15) with five fins. No exhausts: the car is electric.
  * the hood drop ahead of the front axle halved ("front slope 50% gentler").
  * "not wider than the wheels": everything inside the tyre outer faces (front 19.25, rear 21.25 half
    width): body core 18.0-19.6, flares flush (18.9 / 20.9), mirrors pulled in.
  * "a sportier body-to-flare joint": crisp 0.35 blend (was 1.5) and a 10 mm rear haunch.
  * scoops: a raised roof scoop with an open mouth, a low hood scoop (1.1 proud, the camera looks over
    it), forward-facing intakes in the rear haunches.
  * "cut the body at the red line" (three markups): a side-profile cut CUT_X/CUT_Z at z 4.3-5.0, no
    skirts left near the arches; mud flaps and splitter gone.
  * "wheel-to-body gap as small as possible without hurting the driving": elliptical arch openings
    ARCH_E hugging the tyre, checked in the gate at full steer and bump.
  * hood shaped closer to the photo: a centre power dome on a crowned hood (hood_top).
  * "no rear wing, the ducktail is enough": wing removed, the deck kicks up to 26.9 at the tail, the
    VEXAR wordmark moved onto the ducktail.

v3.5 (chassis change, owner: "the rear magnet mount is too high"): rear LEDs down to z 11.6, so the tail
  sockets, the falcon (now above them) and the diffuser top (8.2) moved with them; two Dia 4.8 pads drop
  to z 17.8 for the outboard rear magnets at (WB + 10.5, +-14).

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
Z_CUT = 3.0                    # flat floor cut (ground clearance); the owner's red-line profile CUT_X/CUT_Z cuts higher
# v3.4c owner's second red line: the cut follows a profile (x, z) instead of one plane; it dips
# beside the arches and is never below 3.0 (ground clearance, the chassis lowest point is 2.3)
CUT_X = [-30.0, -14.0, -9.0, 6.5, 9.5, 20.0, 28.0, 47.0, 52.0, 72.0, 79.0, 92.0]   # v3.4d third red line: no skirts
CUT_Z = [4.4, 4.4, 4.3, 4.5, 4.6, 4.8, 4.9, 5.0, 5.0, 4.4, 4.4, 4.4]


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


HOOD_EMBLEM = (-10.8, 10.0)       # centre x, width across the car (brand v2 Apex V)


def logo(name, u, v, width):
    """Signed distance (mm) to the VEXAR mark `name` ('emblem', 'emblem_v', 'wordmark', ...) drawn `width` mm wide,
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
# v3.6 owner: "the hood is too long and deformed; the rear is very high, take 30 % off its height; act as a car
# designer". Hood: the cowl moves forward 14.2 -> 4.0 (cab-forward hatch proportion, hood 35 -> 25 mm, now a
# third of the length instead of a half); no dome, no scoop, one clean surface rising 1:9 to the screen. Rear:
# the tail face 22.5 -> 15.8 tall (-30 %), deck z 26.9 -> 20.2, a short steep hatch instead of the long fastback.
# The magnet seats (front top 18.0) and the cockpit cover (23.8 to x 56) set the floor of every line.
Z_HOOD = Pchip([-21, -18.5, -14, -8, 0, 4, 8, 12, 15, 20, 30, 46, 56, 64, 72, 78, 82.5],
               [16.9, 18.3, 19.4, 20.0, 20.7, 21.1, 22.2, 22.8, 23.0, 22.8, 22.4, 22.2, 21.8, 20.6, 20.0, 20.0, 20.2])
# v3.4 owner: "the shell must not be wider than the wheels". Tyre outer faces: front 19.25, rear 21.25
# (TRACK/2 + TYRE_W/2). Body core sits inside them; the flares end flush with the tyre faces.
W_CORE = Pchip([-21.5, -19, -15, -9, 0, 12, 40, 72, 78, 81, 83],
               [13.4, 15.8, 17.4, 17.9, 18.0, 18.2, 18.9, 19.6, 19.3, 18.2, 15.0])
Z_ROOF = Pchip([22, 28, 34, 40, 47], [31.2, 32.0, 32.3, 32.1, 31.3])
COWL, HEADER = (4.0, 21.1), (23.0, 31.2)             # v3.6 windscreen: base 10.2 forward, raked 28 deg (was 37)
HATCH_A, HATCH_B = (44.0, 31.6), (63.0, 23.2)        # v3.6 short steep hatch (was 45/31.6 -> 66/26.9 fastback)
FLARES = ((0.0, 12.8, 18.9, 19.4), (WB, 13.4, 20.9, 20.6))     # v3.4: flush with the tyre faces     # (axle x, half length, half width, top z)
ARCH_R = (9.7, 9.7)                 # flare sizing (unchanged)
# v3.4c owner: "the gap between wheel and body as small as you can without hurting the driving".
# Arch opening = ellipse (half length, half height) around (axle x, AXLE_Z + 0.3): height = tyre 7.5 + bump
# 0.75 + 0.6 margin; length front = the tyre's side-view reach at full lock (25 deg about the kingpin
# 3.1 inboard: 7.5 cos25 + 2.75 sin25 + 3.1 sin25 = 9.3) + 0.4; rear (no steer) 7.5 + 1.0.
# v3.4e gate: at full lock + bump the tyre's inner top corner came to 0.04 of the front arch edge (x -3.8 and
# +5.2, z 15-15.7); front opened to 10.6 x 9.0 for >= 0.3 there.
ARCH_E = ((10.6, 9.0), (8.6, 8.6))


# v3.4b front and rear: the IDEA of a 70s muscle car (owner sent a muscle-car photo "as inspiration"),
# drawn our own way, not that car's face: a near-vertical shark nose with a full-width deep mouth, the
# round lamps on the chassis LEDs inside it, a horizontal grille, a thin bright bumper blade and a black
# chin lip; a cut-off tail under the ducktail, a black lamp panel with two round lamps a side, the falcon
# between them, a bright bumper blade. Every lens sits on the fixed chassis LED (front y 11 z 10.7,
# rear y 11.6 z 16.7).
FRONT_LAMP = (11.0, 11.2, 2.6, 2.0)            # y, z, bezel r, lens r
REAR_LAMPS = ((11.6, 11.6), (7.0, 11.6))       # v3.5: chassis rear LEDs down to z 11.6 (tail plate lowered)       # (y, z) per side; bezel r 2.4, lens r 1.8


def nose_x(y, z):
    """Nose face x: near vertical, the top edge leaning forward (shark nose)."""
    return -21.0 + 0.08 * np.maximum(16.0 - z, 0) + 0.30 * np.maximum(z - 16.0, 0) + 0.004 * y * y   # v3.6 upright face, rounded top edge (no shark lean)


def tail_x(y, z):
    """Tail face x: a cut-off (Kamm) tail, near vertical, under the ducktail."""
    return 82.2 - 0.05 * np.abs(z - 17.0) - 0.25 * np.maximum(z - 21.0, 0) - 0.003 * y * y


def mouth(y, z):
    """v3.4b full-width front mouth (retired in v3.6, kept for reference). <0 inside."""
    return np.hypot(np.maximum(np.abs(y) - 13.8, 0), np.maximum(np.abs(z - 11.4) - 1.4, 0)) - 1.4


# v3.6 front (owner, 2026-12-22: a modern rally-hatchback face as reference, "with my V instead of their badge"),
# drawn our way: slim angular lamp slots over the chassis LEDs joined by a narrow upper grille, the Apex V in its
# centre, a big trapezoid lower grille with a mesh, vertical corner intakes, the black splitter. <0 inside.
def head_slot(y, z):
    """Slim angular headlamp: a parallelogram 6.6 x 2.4 around the LED (|y| 11, z 11.2), outer end 0.7 higher."""
    ay = np.abs(y)
    zc = 11.2 + 0.11 * (ay - 11.0)
    return np.maximum(np.abs(ay - 11.3) - 3.3, np.abs(z - zc) - 1.2)


def upper_grille(y, z):
    ay = np.abs(y)
    return np.maximum.reduce([ay - 7.9, 2.4 - ay, np.abs(z - 11.55) - 0.75])


def lower_grille(y, z):
    """Trapezoid, wider at the bottom: |y| 9.8 at z 9.9, 12.4 at z 6.9."""
    ay = np.abs(y)
    half = 9.8 + (9.9 - z) * (2.6 / 3.0)
    return np.maximum(ay - half, np.abs(z - 8.4) - 1.5)


def corner_intake(y, z):
    ay = np.abs(y)
    return np.maximum(np.abs(ay - 14.4) - 0.9, np.abs(z - 8.6) - 1.5)


FRONT_EMBLEM = (11.55, 4.2)        # z centre, width: the Apex V between the upper grille halves (debossed 0.3)
REAR_BAND = (8.75, 0.55)           # v3.6 rear: black band z 8.2-9.3 across the tail (over the diffuser, under the lamps), VEXAR painted on it


def tail_panel(y, z):
    """(retired in v3.6) v3.4e lamp sockets (owner: a supercar rear as inspiration, drawn our way): one dark falcon-eye socket a
    side, pointed inboard, holding the two round lamps. <0 inside."""
    ay = np.abs(y)
    c1 = np.hypot(ay - 11.6, z - 11.6) - 2.9
    c2 = np.hypot(ay - 7.0, z - 11.8) - 2.5
    c3 = np.hypot(ay - 4.2, z - 12.2) - 0.9
    return smin(smin(c1, c2, 1.2), c3, 1.6)


def _ss(a, b, x):
    t = np.clip((x - a) / (b - a), 0.0, 1.0)
    return t * t * (3 - 2 * t)


def hood_top(x, y):
    """v3.4c hood after the owner's muscle-car photo: long and flat (less crown), a central power dome
    0.8 high fading out before the cowl (the camera looks over the hood), sharp fender edges."""
    ay = np.abs(y)
    crown = 0.0015 + 0.0017 * _ss(14.0, 22.0, x)
    return Z_HOOD(x) - crown * y * y - 0.02 * np.maximum(ay - 11.0, 0) ** 2      # v3.6: no power dome


def sdf(x, y, z, arches=True):
    ay = np.abs(y)
    # lower body: hood/deck on top, bodyside crown, curved nose and tail faces, raised under nose/tail
    top = z - hood_top(x, y)
    side = ay - (W_CORE(x) - 0.006 * (z - 10.0) ** 2 - 0.02 * np.maximum(z - 17.0, 0) ** 2 - 0.25 * np.maximum(5.0 - z, 0) ** 2)
    nose = nose_x(y, z) - x
    tail = x - tail_x(y, z)
    zb = np.interp(x, [-22, -16, -11, -7, 70, 74, 78, 84], [6.5, 4.6, 3.2, -1.5, -1.5, 3.2, 4.6, 7.0])   # below the cut: no floor film   # approach / departure
    d_low = smax(smax(smax_all([top, side, zb - z], 1.3 - 0.6 * (1.0 - _ss(16.0, 24.0, x))), nose, 0.7), tail, 0.7)   # v3.4c sharp fender edges up front   # v3.4: crisper nose / tail corners
    # greenhouse: steep windscreen, crowned roof, fastback, tumblehome sides
    ws = line2(x, z, COWL, HEADER)
    roof = z - (Z_ROOF(x) - 0.006 * y * y)
    hatch = line2(x, z, HATCH_B, HATCH_A) * -1.0
    cab_side = ay - np.minimum(17.6 - 0.31 * (z - 23.0), W_CORE(x) - 0.2)     # v3.4: never wider than the bodyside
    d_cab = smax_all([ws, roof, hatch, cab_side, 16.0 - z, x - 70.0, 2.0 - x], 1.1)
    d = smin(d_low, d_cab, 0.9)
    # box flares, blended into the body sides
    for (xa, hl, hw, zt), r in zip(FLARES, ARCH_R):
        ring = np.sqrt((x - xa) ** 2 + (z - AXLE_Z - 0.3) ** 2) - (r + hl - 9.4)    # fender follows the arch
        f = smax_all([ay - hw, ring, z - zt, -1.5 - z, 6.0 - ay, np.abs(x - xa) - hl], 0.6)
        d = smin(d, f, 0.35)          # v3.4 owner: "a sportier body-to-flare joint": crisp shadow line, not a 1.5 blend
    # v3.4 rear haunch: the bodyside rises into the rear flare over 10 mm (a muscular hip, not a stuck-on box)
    xh0, xh1 = WB - FLARES[1][1] - 10.0, WB - FLARES[1][1] + 1.0
    t = np.clip((x - xh0) / (xh1 - xh0), 0.0, 1.0)
    hip = smax_all([ay - (W_CORE(x) - 0.4 + (FLARES[1][2] - W_CORE(x) + 0.4) * t ** 1.6), xh0 - x, x - xh1,
                    7.5 - z, z - (FLARES[1][3] - 1.2 + 1.2 * t), 6.0 - ay], 0.4)
    d = smin(d, hip, 0.35)
    # roof scoop (cabin air), mirrors
    # v3.4 owner: "a sporty scoop on the roof": vertical open mouth 1.5 high, crisp, tapering rearward
    scoop = box(x, y, z, (27.0, -3.8, 30.0), (36.0, 3.8, 34.6), 0.5)
    scoop = smax(scoop, ay - (3.8 - 0.12 * np.maximum(x - 27.0, 0)), 0.3)
    scoop = smax(scoop, line2(x, z, (27.0, 33.4), (36.0, 34.2)), 0.3)
    d = smin(d, scoop, 0.4)
    # v3.4 hood scoop: low (1.1 proud: the FPV camera looks over it), open mouth forward, behind the hood falcon
    # v3.6: hood scoop removed (owner: the hood read deformed)
    lip = smax(box(x, y, z, (43.0, -14.0, 30.0), (48.6, 14.0, 32.4), 0.6), line2(x, z, (43.0, 31.8), (48.6, 32.6)), 0.3)
    d = smin(d, lip, 0.6)
    for s in (1, -1):
        mir = box(x, s * y, z, (8.6, 16.6, 22.0), (11.8, 19.4, 24.2), 0.8)   # v3.6 at the new A-pillar base
        d = smin(d, mir, 0.5)
    # v3.4b owner: "no rear wing, the ducktail is enough" (wing, uprights and endplates removed)
    # mud flaps behind every wheel, rear diffuser fins
    # v3.4: no mud flaps (they hung below the new Z_CUT line)
    for yf in (-8.0, -4.0, 0.0, 4.0, 8.0):
        fin = box(x, y, z, (74.0, yf - 0.65, 5.0), (80.6, yf + 0.65, 8.2), 0.3)     # v3.4: above the new cut
        d = smin(d, fin, 0.3)
    # v3.4b bumper blades (bright) and the black chin lip; all >= 0.8 thick (MJF)
    lip = np.maximum.reduce([x + 18.0, (-21.5 + 0.004 * y * y) - x, np.abs(z - 6.65) - 0.45, ay - 15.6])
    d = smin(d, lip, 0.2)                          # v3.6: black splitter only (the bright front blade would cross the grille)
    # ---------------------------------------------------------------- cuts (all outside air: the cavity keeps WALL behind them)
    for (xa, (ax, az)) in zip((0.0, WB), ARCH_E) if arches else ():
        arch = (np.sqrt(((x - xa) / ax) ** 2 + ((z - AXLE_Z - 0.3) / az) ** 2) - 1.0) * min(ax, az)
        d = smax(d, -arch, 0.4)                         # through the whole width: no inner arch liners
    # v3.4b front mouth 1.0 deep; slats and lamp bezels stand in it (0.25 / 0.3 below the face)
    fz = (x - nose_x(y, z))                                      # depth into the nose face (>0 inside)
    lyz = np.hypot(ay - FRONT_LAMP[0], z - FRONT_LAMP[1])
    fr = x + 12.0                                                                           # only the nose face
    d = smax(d, -np.maximum.reduce([head_slot(y, z), fz - 0.45, fr]), 0.06)                 # v3.6 lamp slots 0.45 deep
    d = smax(d, -np.maximum.reduce([lyz - FRONT_LAMP[3], fz - 0.75, fr]), 0.06)             # LED lens pocket (lamp path)
    slat = np.abs(z - 11.55) - 0.25                                                         # one 0.5 slat across the upper grille
    d = smax(d, -smax(np.maximum.reduce([upper_grille(y, z), fz - 0.6, fr]), -np.maximum(slat, fz - 0.3), 0.04), 0.06)
    mesh = np.minimum(np.abs(np.mod(z - 6.9 + 0.6, 1.2) - 0.6) - 0.25,                      # 0.5 bars, 1.2 pitch
                      np.abs(np.mod(y + 0.6, 1.2) - 0.6) - 0.25)
    d = smax(d, -smax(np.maximum.reduce([lower_grille(y, z), fz - 1.0, fr]), -np.maximum(mesh, fz - 0.45), 0.04), 0.1)
    d = smax(d, -np.maximum.reduce([corner_intake(y, z), fz - 0.8, fr]), 0.1)
    near = (x < -12.0) & (ay < 2.6) & (np.abs(z - FRONT_EMBLEM[0]) < 1.8)
    if np.any(near):
        em = np.full(np.shape(x), 9.0)
        em[near] = logo("emblem", -y[near], z[near] - FRONT_EMBLEM[0], FRONT_EMBLEM[1])
        d = smax(d, -np.maximum.reduce([em, fz - 0.3, fr]), 0.04)                          # Apex V, the grille badge
    # v3.4b tail lamp panel 0.7 deep, round bezels to 0.2, lenses 0.5, the falcon proud between them
    tz = tail_x(y, z) - x
    ryz = np.minimum.reduce([np.hypot(ay - yl, z - zl) for yl, zl in REAR_LAMPS])
    near = (x > 74.0) & (ay < 2.5) & (z > 13.6) & (z < 17.4)
    if np.any(near):
        fal = np.full(np.shape(x), 9.0)
        fal[near] = logo("emblem", y[near], z[near] - 15.5, 4.4)
        d = smax(d, -np.maximum.reduce([fal, tz - 0.3, 70.0 - x]), 0.05)   # brand v2: Apex V debossed 0.3 between the sockets
    # v3.6 rear (owner, 2026-12-22: a 70s mid-engine rally car's tail as reference, drawn our way): two round lamps a
    # side straight in the body-colour face (bezel step 0.2, lens 0.5 deep), a black band 0.3 deep across the tail
    # under them carrying the VEXAR wordmark (paint)
    d = smax(d, -np.maximum.reduce([ryz - 2.2, tz - 0.2, 70.0 - x]), 0.06)
    d = smax(d, -np.maximum.reduce([ryz - 1.8, tz - 0.5, 70.0 - x]), 0.08)
    band = np.maximum(ay - (W_CORE(x) - 1.0), np.abs(z - REAR_BAND[0]) - REAR_BAND[1])
    d = smax(d, -np.maximum.reduce([band, tz - 0.3, 74.0 - x]), 0.08)
    # v3.4 rear outlet vents behind the rear wheels: 3 vertical slots, 0.6 deep in the body side
    for s_ in (1, -1):
        for i in range(3):
            xv = 73.4 + 1.5 * i
            sl = np.maximum.reduce([np.abs(x - xv) - 0.35, 8.0 - z, z - 13.5, (W_CORE(x) - 0.6) - s_ * y])
            d = smax(d, -sl, 0.1)
    # v3.4e big diffuser: the lower tail recessed 0.8 (|y| < 15, z < 8.2; v3.5 under the lowered lamps), the fins stand in it
    dif = np.maximum.reduce([ay - 15.0, z - 8.2, tz - 0.8, 74.0 - x])
    finz = np.minimum.reduce([np.abs(y - yf) - 0.5 for yf in (-10.0, -5.0, 0.0, 5.0, 10.0)])
    d = smax(d, -smax(dif, -finz, 0.05), 0.15)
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
    fc = smax_all([np.abs(np.sqrt((x - 52.0) ** 2 + (z - 19.0) ** 2) - 1.5)- 0.2, 18.0 + y], 0.1)
    d = smax(d, -fc, 0.1)
    # v3.4 scoop mouths (outside air; the cavity keeps the wall behind them)
    m_roof = smax_all([26.4 - x, x - 29.2, ay - 2.9, (Z_ROOF(x) - 0.006 * y * y + 0.25) - z, z - 33.0], 0.15)
    # rear flare scoops: forward-facing intakes in the haunch, ramped floor, the rear wall is the lip
    xs0, xs1 = WB - FLARES[1][1] - 5.5, WB - FLARES[1][1] + 0.2
    m_rear = smax_all([xs0 - x, x - xs1, 11.6 - z, z - 15.2, (W_CORE(x) - 0.55) - ay], 0.2)
    d = smax(d, -np.minimum.reduce([m_roof, m_rear]), 0.1)
    # brand v2 (2026-12-22): Apex V emblem debossed on the hood (upright seen from above, nose up), VEXAR on the
    # ducktail, the emblem on the tail panel (0.3-0.35 deep)
    near = (x > -18) & (x < -3.5) & (ay < 5.5) & (z > 14)
    if near.any():
        e = np.full(x.shape, 9.0)
        e[near] = logo("emblem", -y[near], -(x[near] - HOOD_EMBLEM[0]), HOOD_EMBLEM[1])
        hood_s = hood_top(x, y) - 0.35
        d = smax(d, -smax(e, hood_s - z, 0.05), 0.05)
    # v3.4b VEXAR wordmark debossed 0.3 on the ducktail deck (it was on the wing)
    deck = hood_top(x, y)
    near = (x > 72.0) & (x < 79.0) & (ay < 12.5) & (z > 22.0)
    if near.any():
        w = np.full(x.shape, 9.0)
        w[near] = logo("wordmark", y[near], -(x[near] - 75.4), 22.0)
        d = smax(d, -smax(w, deck - 0.3 - z, 0.05), 0.05)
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
    prof = ([(CUT_X[0], -10.0)] + list(zip(CUT_X, CUT_Z)) + [(CUT_X[-1], -10.0)])[::-1]   # CCW for manifold
    cut = mf.Manifold.extrude(mf.CrossSection([[(float(a), float(b)) for a, b in prof]]), 60.0)
    S = S - cut.rotate([90.0, 0.0, 0.0]).translate([0.0, 30.0, 0.0])          # v3.4c red-line profile
    # lamp light tunnels, cut AFTER the cavity (as SDF cuts they moved the protected skin band onto the LEDs):
    # from the lamp recess to 0.5 in front of each chassis LED (front LEDs x -12.8, rear x 77.4)
    for s_ in (1, -1):
        for lo, hi in (((-24.0, 9.4, 10.0), (-13.3, 13.0, 11.4)), ((77.9, 10.0, 10.85), (86.0, 13.2, 12.35))):
            a, b = np.array(lo), np.array(hi)
            if s_ < 0:
                a[1], b[1] = -hi[1], -lo[1]
            S = S - mf.Manifold.cube(list(map(float, b - a))).translate(list(map(float, a)))
    # v3.5 rear magnet seats: the chassis' rear magnets moved outboard to (WB + 10.5, +-14) and lower
    # (top 13.6-19.6). Two Dia 4.8 pads drop from the deck to z 17.8 for the Dia 4.4 strike discs
    # (magnet top 17.1, mid-range). Dia 4.8 kept 0.4 off the v3.4 antenna tip (69.6, 12, 21.4); since v3.5 the tip is at (71.5, 9, 21.4), 2.6 off.
    for s_ in (1, -1):
        pad = mf.Manifold.cylinder(14.0, 2.4, 2.4, 48).translate([WB + 10.5, s_ * 14.0, 17.8])
        S = S + (pad ^ B)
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
    for nm, o, dv in (("front", (-12.9, 11.0, 10.7), -1), ("rear", (77.5, 11.6, 11.6), 1)):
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
        import manifold3d as mf, shell_sb3 as s3
        prof = ([(CUT_X[0], -10.0)] + list(zip(CUT_X, CUT_Z)) + [(CUT_X[-1], -10.0)])[::-1]   # CCW for manifold
        cut = mf.Manifold.extrude(mf.CrossSection([[(float(a), float(c)) for a, c in prof]]), 60.0)
        b = s3.from_manifold(s3.to_manifold(b) - cut.rotate([90.0, 0.0, 0.0]).translate([0.0, 30.0, 0.0]))
        x, y, z = b.vertices.T
        trimesh.Trimesh(np.c_[-y, x + YF_STL, z - BODY_DZ], b.faces).export(os.environ["VEXAR_RX1_PREVIEW"])
        print("preview", len(b.faces), b.is_watertight)
    else:
        main()
