"""VEXAR WR-1: the 1999-style two-door WRC rally shell the owner asked for (2026-12-24), drawn in REAL METRES from their photos.

There is no mesh of this car in the repo, so the shape is measured: both photos' cameras are solved from the wheels (wheelbase 2.520 m,
tyre 650 mm; residual 1.5 px) and the key points are triangulated from the two views. The rear face and the plan view are not in the
photos: those are drawn from the car type, not measured. The only badge is VEXAR's own Apex V (lower intake, boot-lid relief). The roof is 1.4 mm lower than the photo on purpose (ROOF_K). OPEN LEGAL FLAG: a real car's design (SHELLS.md).

1. skin: one smooth field F(x, |y|, z) (inside < 0) -> marching cubes; proportions are never squashed to fit the chassis
2. detail: lamps, grille and windows are straight prisms cut to a constant depth under the skin (exact booleans, crisp edges)
3. inside: hollow at WALL, windscreen open for the camera, wheels free, pockets for the chassis (chassis STLs from shell_wr1_parts.py)

    python shell_wr1.py [grid mm]      -> ref/WR1.stl        OUTER=1: steps 1-2 only, for shape work
"""
import os, sys
import numpy as np, shapely, trimesh, manifold3d as m3
import shapely.geometry as sg
from shapely.ops import unary_union
from shapely.affinity import scale as sscale
from scipy.interpolate import PchipInterpolator
HERE = os.path.dirname(os.path.abspath(__file__))
WB_REAL, WB = 2.520, 61.5
S = WB / WB_REAL                    # 24.40 mm per metre = 1:41, uniform: the shell grows to the chassis (owner: widen the shell, do not narrow the chassis)
YF_STL, BODY_DZ = 26.25, 0.5       # frame that s43v2.body_mesh() expects
AZ_M, GROUND_M = 7.5 / S, -.5 / S      # axle height and the ground, on this drawing's z axis: 16 mm tyres (2026-12-28) reach 0.5 mm further down, the chassis did not move
R_ARCH, FLARE, WALL = .374, .040, 1.34      # openings centred on the axle (they sat 0.43 mm above it); the top of each lip is where it was
R_FRONT = R_ARCH + .70 / S      # owner 2026-12-27: front wheel opening 0.45 mm wider all round (air round the steered tyre); the lip keeps its distance from the centre line
Y_LIP = 20.80 / 24.40            # the bevel behind the front arch lip starts here
crv = lambda *p: PchipInterpolator(*np.array(p, float).T, extrapolate=True)


def smax(a, b, k): h = np.maximum(k - np.abs(a - b), 0) / k; return np.maximum(a, b) + h * h * k * .25
def smin(a, b, k): return -smax(-a, -b, k)


# ------------------------------------------------------------------ 1. skin, metres; x aft of the front axle, z from the ground
# Bonnet line and nose, owner 2026-12-24 ("make sure the slope is exactly as in the picture"): the top line of the side picture, measured with both wheel
# centres laid on ours (209 px per metre in the 923 px wide picture) and lowered evenly by .040 so that it meets our lamps and belt line. NOSE: the face is that
# much further back than in the first WR-1; the chassis ends at x -.524, behind it. SC: the scoop sits that much further back too.
NOSE, SC, SM, SMH = .110, .020, .868, .052                                                     # SM, SMH: lower edge and height of the scoop mouth
HOOD = crv((-.895, .50), (-.805, .570), (-.760, .628), (-.735, .682), (-.706, .713), (-.620, .766), (-.495, .806), (-.355, .832), (-.216, .853), (-.056, .872), (.10, .889), (.296, .912), (.42, .920), (.62, .914), (.9, .912), (2.7, .932), (2.937, .939), (3.195, .936), (3.383, .905), (3.5, .87))
DROP = crv((-.745, .000), (-.50, .012), (-.22, .022), (.2, .026), (.55, .026), (2.4, .035), (2.8, .045), (3.4, .035))
ROOF = crv((.9, 1.30), (1.045, 1.328), (1.26, 1.350), (1.588, 1.361), (1.932, 1.356), (2.16, 1.337), (2.33, 1.283), (2.60, 1.118), (2.80, .996), (2.937, .938), (3.2, .77))
PLAN = crv((-.845, .760), (-.52, .806), (-.3, .815), (0, .822), (.6, .835), (2.0, .845), (2.6, .850), (2.8, .838), (3.0, .808), (3.3, .765), (3.5, .73))
# The bonnet is flat from side to side and turns down only near the wing (2026-12-28). With 2.6 all along it was a round mound and the vents hung down outwards.
HOOD_FLAT = crv((-.8, 5.5), (.10, 5.5), (.55, 2.6), (3.5, 2.6))
# Shoulder line (owner's red line, 2026-12-24): one calm line from the lamp over the front arch and along the door, rising all the way. Above it the wing and
# the door lean inwards, below it they stand. Without it the edge of the wing climbed to the mirror and dropped again at the door.
# 2026-12-28, the owner's violet line (measured on both cars): in the picture it is up at the front axle and then level to the tail; ours only got there 0.5 m further
# back, 0.7 mm low over the front wheel, so the nose looked as if it hung down.
SHOULDER = crv((-.72, .722), (-.60, .745), (-.41, .770), (-.24, .785), (-.06, .794), (.11, .798), (.30, .799), (.80, .799), (1.20, .804), (1.50, .826), (1.72, .870), (1.90, .960), (3.5, 1.5))
SECT = crv((.15, -.030), (.30, -.012), (.45, -.002), (.56, 0), (.68, -.008), (.78, -.030), (.88, -.072), (.95, -.11))


# Owner 2026-12-24: the roof sat too high, so the cabin above the belt line is ROOF_K of the height solved from the photo (roof 1.361 -> 1.304 m, 1.4 mm lower on the
# model). The camera's top (z 29.6 mm) sets the limit. ROOF_K = 1 gives the photo's roof back.
BELT, ROOF_K = .900, .876
low = lambda z: np.where(z > BELT, BELT + (z - BELT) * ROOF_K, z)          # photo height -> model height
ROOF_MOUTH = (1.290, 1.318)                                                       # roof vent mouth


def poly_sd(u, v, P):
    d = np.full(np.broadcast(u, v).shape, 9., np.float32); ins = np.zeros(d.shape, bool); P = np.array(P, float)
    for a, b in zip(P, np.roll(P, -1, 0)):
        e = b - a; t = np.clip(((u - a[0]) * e[0] + (v - a[1]) * e[1]) / (e @ e), 0, 1); d = np.minimum(d, np.hypot(u - a[0] - t * e[0], v - a[1] - t * e[1]))
        ins ^= ((a[1] > v) != (b[1] > v)) & (u < e[0] * (v - a[1]) / (e[1] if e[1] else 1e-9) + a[0])
    return np.where(ins, -d, d)


# Form pass (owner's design picture, 2026-12-24): the curves are SHAPE, never drawn lines. Bonnet: a centre dome between two creases, a crown over each
# front wheel, soft pads round the vents. Side: one soft crease along the door, muscle over both arches, a sill that climbs into the rear arch.
# Lower body, 2026-12-28: everything under z .50 is stretched down (1.1 mm at the sills), so the skirt line sits as low against the wheels as in the owner's picture.
Z_LOW, K_LOW = .50, .15
down = lambda z: np.where(z < Z_LOW, z - K_LOW * (Z_LOW - z), z)             # drawn height -> model height
undown = lambda z: np.where(z < Z_LOW, Z_LOW - (Z_LOW - z) / (1 + K_LOW), z)
sst = lambda t: (lambda q: q * q * (3 - 2 * q))(np.clip(t, 0, 1))
# Bonnet and rear screen measured from the owner's six-view picture (2026-12-24, plan view 274 px per metre): one calm power bulge whose edges run straight
# from the inner lamp corner to the foot of the screen, two near-rectangular vents on those edges, a wide short scoop in the middle.
DOME_Y = crv((-.80, .355), (-.66, .380), (-.30, .455), (-.12, .520), (.28, .590), (.45, .605))


def bonnet_form(x, y):
    dome = .003 * sst((x + .90 - NOSE) / .26) * (1 - sst((y - DOME_Y(x) + .075) / .150)) * (1 - sst((x - .11) / .17))
    crown = .003 * np.exp(-((x - .02) / .36) ** 2) * np.exp(-((y - .720) / .085) ** 2)
    return dome + crown


def side_form(x, z):
    zr = .520 + .022 * (x - 1.2); w = sst((x - .42) / .30) * (1 - sst((x - 1.62) / .30))
    q = np.sqrt((z - zr) ** 2 + .014 ** 2) - .014; crease = .021 * w * np.where(z > zr, np.clip(1 - q / .20, 0, 1) ** 1.7, np.clip(1 - q / .085, 0, 1) ** 1.4)
    tuck = -.006 * w * np.exp(-((z - .385) / .055) ** 2)
    hip = .024 * np.exp(-((x - 2.47) / .36) ** 2 - ((z - .795) / .085) ** 2) + .0093 * np.exp(-((x + .02) / .36) ** 2 - ((z - .67) / .10) ** 2)      # the second one keeps the front arch lip where the wheels were set to it
    return crease + tuck + hip


# Side intakes, both sides, between the door and the rear arch: the door skin rolls inwards (no edge where it starts) to a tall leaning slot; behind it a
# crisp dark frame, flush with the arch. One blade. The slot is open right through (air to the motor on the right, to the electronics on the left).
# SIDE_MAX: nothing here may make the car wider than its arches.
SIDE_MAX, SI_DEEP, SI_BLADE = .888, .056, .560
SI_BOT, SI_TOP = .300, .800
# 2026-12-28, the owner's blue line: moved back 0.2 to 0.3 m so that it runs along the rear arch, and leaning further back at the top. Between the frame and the arch: 1 mm of body.
si_x = crv((.20, 1.880), (.30, 1.972), (.38, 2.034), (.48, 2.094), (.60, 2.172), (.72, 2.285), (.80, 2.372), (.95, 2.54))      # rear edge of the slot
si_w = crv((.28, .040), (.38, .078), (.52, .122), (.70, .160), (.80, .176))                                                       # slot width
si_l = crv((.25, .18), (.45, .30), (.80, .40))                                                                                          # length of the roll-in


def si_lip(x, z, side, fade=1): return np.minimum(side + .012 * np.clip(1 - (x - si_x(z)) / .16, 0, 1) ** 1.5 * sst((.90 - z) / .10) * sst((z - .25) / .10) - fade * .07 * sst((z - .79) / .08) - fade * .03 * (1 - sst((z - .27) / .06)), SIDE_MAX)


def side_intake(x, y, z, side, body):
    body0 = body
    u = x - si_x(z); up = sst((SI_TOP + .008 - z) / .030) * sst((z - SI_BOT + .012) / .07); ln = si_l(z)      # fairly crisp at the top, runs out softly into the sill
    roll = y - (side - SI_DEEP * sst((u + ln) / (ln - si_w(z) * .75)) * up)
    body = np.maximum(body, np.where((u > -.5) & (u < .008) & (z < SI_TOP + .02) & (z > SI_BOT - .06), roll, -9))
    blis = np.maximum(body0 - .016, np.maximum(y - si_lip(x, z, side), .008 - u)); blis = np.maximum(blis, np.maximum(np.maximum(u - .18, side - .055 - y), np.maximum(z - .87, .27 - z)))
    return np.minimum(body, blis)


def si_solids(ax):
    """frame and blade as exact solids: sharp edges, one piece with the body"""
    x, y, z = ax; X, Z = np.meshgrid(x, z, indexing="ij"); Zu = undown(Z); side = PLAN(X) + SECT(Zu) + side_form(X, Zu)
    zz = (Z - AZ_M) * np.where(Z > AZ_M, 1, .75); fl = lambda r, w_: np.clip(1 - (r - R_ARCH) / w_, 0, 1.0) ** 1.6; side = side + FLARE * fl(np.hypot(X - WB_REAL, zz), .30)
    lip = si_lip(X, Zu, side, 0) + .007; u = X - si_x(Zu); lead = np.clip(1 + u / .30, 0, 1); bl = np.minimum(side - .034 + .046 * lead ** .8, SIDE_MAX)
    ay = np.abs(y)[None, :, None]; vol = lambda o: iso(np.maximum(ay - np.minimum(o, SIDE_MAX + .003)[:, None, :], (side - .085)[:, None, :] - ay).astype(np.float32), ax)
    P = lambda s: prism(s, "xz", .5, 1.0) + prism(s, "xz", -1.0, -.5)
    return (P(SI_FRAME) ^ vol(lip)) + (P(SI_BLADE_XZ) ^ vol(bl))


def si_band(a, b, z0, z1, n=24):
    """strip between two offsets from the slot's rear edge, plane (x, z); a and b may be functions of z"""
    zz = np.linspace(z0, z1, n); f = lambda k: k(zz) if callable(k) else np.full(n, k)
    zd = down(zz); return sg.Polygon(np.r_[np.c_[si_x(zz) + f(a), zd], np.c_[si_x(zz) + f(b), zd][::-1]])


def si_slot():
    """the open slot, plane (x, z): two windows, one above and one below the blade"""
    q = lambda a, b: si_band(lambda z: -si_w(z), -.006, a, b).buffer(-.012).buffer(.012, 8)
    return unary_union([q(SI_BOT + .022, SI_BLADE - .0252), q(SI_BLADE + .0172, SI_TOP - .016)])


SI_FRAME = unary_union([si_band(-.008, lambda z: .010 + .032 * sst((z - .30) / .14), SI_BOT + .006, SI_TOP + .034, 40), si_band(lambda z: -si_w(z) - .05, .038, SI_TOP - .002, SI_TOP + .034, 6)]).buffer(.006).buffer(-.012).buffer(.006, 8)
_sx = float(si_x(SI_BLADE)); SI_BLADE_XZ = sg.Polygon([(_sx + .004, SI_BLADE + .0208), (_sx - .165, SI_BLADE + .0100), (_sx - .200, SI_BLADE - .012), (_sx - .165, SI_BLADE - .0308), (_sx + .004, SI_BLADE - .0208)])


# plan curve of the nose: y^2 and y^4 terms (upper face, bumper, lip). Squarer corners since 2026-12-28: they fell back 0.15 m, twice as much as in the picture.
CORNER, CORNER_R = (.080, .22, .24, .22), .11


def skin(x, y, z, extras=True, floor=True, intake=True):
    za = z; z = undown(z)
    f_up = NOSE - .868 + CORNER[0] * y ** 2 + CORNER[1] * y ** 4 + np.clip(z - .55, 0, None) * .06                        # nose with lamps and grille
    f_bu = NOSE - .950 + CORNER[0] * y ** 2 + CORNER[2] * y ** 4 + np.clip(.40 - z, 0, None) * .12                         # bumper
    r_up = 3.345 - .16 * y ** 2 - .33 * y ** 4 - np.clip(z - .80, 0, None) * .35
    r_bu = 3.440 - .12 * y ** 2 - .36 * y ** 4 - np.clip(.42 - z, 0, None) * .45
    side = PLAN(x) + SECT(z) + side_form(x, z); top = HOOD(x) - DROP(x) * (y / .72) ** HOOD_FLAT(x) + np.where(x < .75, bonnet_form(x, y) * 1, 0)
    zz = (za - AZ_M) * np.where(za > AZ_M, 1, .75); fl = lambda r, w, ra=R_ARCH: np.clip(1 - (r - ra) / w, 0, 1.0) ** 1.6      # blistered arches
    side = side + FLARE * np.maximum(fl(np.hypot(x, zz), .46), fl(np.hypot(x - WB_REAL, zz), .30))
    up = smax(smax(f_up - x, x - r_up, .02), smax(y - side, (z - SHOULDER(x)) * .66 + (y - side) * .75, .055), .10); up = smax(up, (z - top) * .97, .036 + .039 * sst((x + .66) / .20))      # tighter edge over the lamps than along the bonnet
    bs = side + .010
    bf = smax(smax(f_bu - x, y - bs, CORNER_R), z - (.512 - .012 * np.clip(y / .8, 0, 1)), .018); bf = np.maximum(bf, x - .02)
    br = smax(smax(x - r_bu, y - bs, .16), z - .598, .018); br = np.maximum(br, 2.5 - x)
    body = np.minimum(np.minimum(up, bf), br)
    if intake and extras: body = side_intake(x, y, z, side, body)      # before the sill, which stays whole
    rise = sst((x - 1.50) / .62); sk = smax(smax(y - (.866 + .020 * rise - np.clip(z - .20, 0, None) * (.28 - .16 * rise)), z - (.285 + .060 * rise), .034), np.maximum(.2 - x, x - 2.35), .01); body = np.minimum(body, sk)      # sill
    lip = smax(NOSE - .980 + CORNER[0] * y ** 2 + CORNER[3] * y ** 4 - x, y - (side + .018), .07); lip = np.maximum(smax(lip, np.abs(z - .220) - .022, .012), x + .30); body = smin(body, lip, .014)
    if floor: body = np.maximum(body, np.where(x < 0, .198, np.where(x > WB_REAL, .205 + np.clip(x - 3.05, 0, None) * .10, .185)) - z)
    zp = np.where(z > BELT, BELT + (z - BELT) / ROOF_K, z)                                                # back to the photo's height
    ws = .202 + (zp - .882) * 1.90 + (.46 + np.clip(zp - .89, 0, None) * .5) * y ** 2                      # screen
    gs = .712 - np.clip(zp - .87, -.2, None) * .36 - np.clip(zp - 1.20, 0, None) * .40 - .040 * np.clip((x - 1.7) / 1.1, 0, 1) ** 1.5 - .030 * np.clip((1.0 - x) / .8, 0, 1) ** 2
    zr = ROOF(x + .22 * y ** 2 * np.clip((x - 2.0) / .5, 0, 1)) - .028 * (y / .5) ** 2.4
    gh = smax(smax((ws - x) * .46, y - gs, .036), (zp - zr) * ROOF_K * np.where(x > 2.3, .80, .98), .055); gh = np.maximum(gh, .80 - z); body = smin(body, gh, .028)
    if not extras: return body
    # bonnet scoop and roof vent: volumes that grow out of the surface, mouth cut in step 2
    x_ = x; x = x - SC; sx = np.clip((x + .210) / .325, 0, 1); hw = .302 - .018 * sx
    sc = smax(z - (HOOD(x_) + .090 * (1 - sx ** 2.3) - .05 * (y / .3) ** 4 * .25), (y - hw) * .80, .040); sc = np.maximum(smax(sc, -.215 + .16 * y ** 2 - x, .012), x - .12); body = smin(body, np.maximum(sc, .70 - z), .026); x = x_
    vx = np.clip((x - 1.09) / .40, 0, 1); vh = low(ROOF(x)) + .050 * np.clip((x - 1.06) / .10, .85, 1) ** .5 * (1 - vx ** 2.4) - .28 * y ** 2
    rv = smax(z - vh, (y - (.200 - .022 * vx)) * .8, .045); rv = np.maximum(smax(rv, 1.085 + .8 * y ** 2 - x, .010), x - 1.50); body = smin(body, np.maximum(rv, 1.16 - z), .020)
    # wing: leaning end plates on the boot corners, one blade
    ye = .648 - (z - .935) * .30
    ep = smax(poly_sd(x, z, [(2.90, .90), (3.165, .90), (3.185, .955), (3.292, 1.135), (3.272, 1.160), (3.085, 1.156), (3.045, 1.135), (2.925, .965)]), np.abs(y - ye) - .044, .016)
    foot = smax(poly_sd(x, z, [(2.88, .86), (3.18, .86), (3.18, .930), (2.905, .945)]), np.abs(y - .648) - .050, .02)
    bl = np.maximum(np.abs(z - (1.122 + (x - 3.03) * .05 + .25 * (x - 3.03) ** 2)) - np.interp(x, [3.01, 3.05, 3.12, 3.27], [.019, .022, .023, .019]), np.maximum(np.abs(x - 3.14) - .130, y - .60))
    body = np.minimum(body, np.minimum(np.minimum(ep, foot), bl))
    # mirrors
    q = (np.abs((x - .690 - .30 * (y - .78)) / .085) ** 2.6 + np.abs((y - .795) / .090) ** 2.6 + np.abs((z - .948 - .15 * (y - .795)) / .056) ** 2.6) ** (1 / 2.6)
    mi = np.maximum((q - 1) * .066, x - (.735 + .30 * (y - .78))); ms = np.maximum(np.maximum(np.abs(x - .69) - .045, np.abs(z - .895) - .020), np.maximum(y - .80, .60 - y)); return np.minimum(body, smin(mi, ms, .02))


# ------------------------------------------------------------------ 2. detail: (name, plane, shapes, range along the normal, depth)
R = lambda P, r=.012: sg.Polygon(P).buffer(-r).buffer(r, 12)
L = lambda P, w=.0060: sg.LineString(P).buffer(w, cap_style=2, join_style=1)
B2 = lambda s: unary_union([s, sscale(s, xfact=-1, origin=(0, 0))])          # both sides, plane (y, z)
Y2 = lambda s: unary_union([s, sscale(s, yfact=-1, origin=(0, 0))])          # both sides, plane (x, y)
ring = lambda s, w=.0065: s.buffer(w).difference(s.buffer(-w))
ys = np.linspace(-.85, .85, 41)
LAMP = R([(.352, .532), (.95, .530), (.95, .676), (.372, .640)], .010); GRILLE = R([(-.262, .536), (.262, .536), (.318, .646), (-.318, .646)])
INTAKE = R([(-.385, .258), (.385, .258), (.322, .452), (-.322, .452)], .022); IND = R([(.565, .400), (.95, .400), (.95, .440), (.545, .446)])
DUCT = R([(.580, .382), (.95, .382), (.95, .362), (.83, .325), (.72, .287), (.63, .287)], .018); TAIL = R([(.440, .648), (.95, .648), (.95, .798), (.70, .811), (.470, .811)], .015)
PLATE = R([(-.262, .640), (.262, .640), (.262, .765), (-.262, .765)]); DIFF = R([(-.36, .10), (.36, .10), (.36, .235), (.32, .325), (-.32, .325), (-.36, .235)], .015)
spl = lambda *p: [tuple(q) for q in np.c_[np.linspace(0, 1, 25), np.linspace(0, 1, 25)] * 0 + np.c_[PchipInterpolator(np.linspace(0, 1, len(p)), np.array(p)[:, 0])(np.linspace(0, 1, 25)), PchipInterpolator(np.linspace(0, 1, len(p)), np.array(p)[:, 1])(np.linspace(0, 1, 25))]]
WIN_F = R([(1.785, .902), (.735, .902)] + spl((.735, .902), (.93, 1.070), (1.09, 1.195), (1.25, 1.268), (1.45, 1.290), (1.675, 1.291)), .014); WIN_Q = R([(2.475, .902), (1.848, .902), (1.722, 1.291)] + spl((1.722, 1.291), (1.86, 1.281), (2.02, 1.228), (2.18, 1.120), (2.32, 1.015), (2.475, .902)), .014)
SCREEN = R([(-.640, .908), (-.45, .922), (0, .934), (.45, .922), (.640, .908), (.512, 1.250), (.40, 1.285), (0, 1.300), (-.40, 1.285), (-.512, 1.250)], .025); REARW = R([(-.545, .985), (.545, .985), (.40, 1.262), (0, 1.285), (-.40, 1.262)], .03)
WIN_F, WIN_Q, SCREEN, REARW = (shapely.transform(q.segmentize(.02), lambda c: np.c_[c[:, 0], low(c[:, 1])]) for q in (WIN_F, WIN_Q, SCREEN, REARW))
DOOR = [(.590, .885), (.525, .80), (.490, .55), (.500, .300), (1.800, .300), (1.840, .42), (1.910, .60), (1.900, .78), (1.835, .895)]
VENT = R([(-.443, .350), (-.387, .594), (-.203, .622), (-.237, .382)], .022)
VENT_BAR = [sg.Polygon([(-.350, .30), (-.295, .70), (-.258, .70), (-.313, .30)])]                      # one blade across each vent
VENT_RIM = VENT.buffer(.024, 12).difference(VENT)
FR, RE = (-1.2, -.30), (3.0, 3.7)
LOU_N, LOU_H = 5, .036                                 # louvred rear screen: slats, step height (0.88 mm)
lou_x = lambda t, y: (2.285 - .045 * (y / .5) ** 2) * (1 - t) + (2.800 - .100 * (y / .6) ** 2) * t
lou_w = lambda t: .478 + .117 * np.clip(t, -.1, 1.1)


def lou_zone(t0, t1, grow=0.):
    """plan view of the rear screen between two slat positions (0 = roof end, 1 = boot end); it widens towards the boot"""
    e = lambda t, k: [(float(lou_x(t, k * u * (lou_w(t) + grow))), k * u * (lou_w(t) + grow)) for u in np.linspace(-1, 1, 41)]
    return R(e(t0, 1) + e(t1, -1), .012 if grow else .002)


CUTS = [("lamp", "yz", B2(ring(LAMP)), (-1.2, -.505), .010), ("lamp_end", "xy", Y2(sg.box(-.530, .6, -.518, .95)), (.527, .670), .010), ("lampdiv", "yz", B2(sg.box(.600, .55, .612, .67)), (-1.2, -.53), .010),
        ("grille", "yz", GRILLE, FR, .040), ("intake", "yz", INTAKE, FR, .060), ("cheek", "yz", B2(L([(.385, .478), (.325, .25)], .008)), FR, .011),
        ("ind", "yz", B2(ring(IND)), (-1.2, -.60), .010), ("ind_end", "xy", Y2(sg.box(-.612, .6, -.600, .95)), (.394, .449), .010), ("duct", "yz", B2(DUCT), (-1.2, -.605), .045), ("shelf", "yz", B2(sg.box(.35, .491, .95, .503)), FR, .008),
        ("tail", "yz", B2(ring(TAIL)), (2.975, 3.7), .010), ("tail_end", "xy", Y2(sg.box(2.969, .6, 2.982, .95)), (.644, .811), .010), ("taildiv", "yz", B2(sg.box(.45, .703, .95, .713)), (2.98, 3.7), .009),
        ("diff", "yz", DIFF, RE, .038), ("side_glass", "xz", unary_union([WIN_F, WIN_Q]), None, .010), ("rear_glass", "xy", lou_zone(-.045, 1.045, .024), (.90, 1.36), .004), ("screen", "yz", SCREEN, (.27, 1.35), .010),
        ("door", "xz", L(DOOR), None, .010), ("crease", "xz", sg.box(.53, .514, 2.12, .525), None, .008), ("handle", "xz", ring(R([(1.60, .742), (1.755, .742), (1.755, .780), (1.60, .780)], .015), .005), None, .010),
        ("sill", "xz", sg.box(.40, .286, 2.14, .298), None, .010),
        ("bonnet", "xy", Y2(L([(-.80, .335), (-.62, .400), (-.3, .530), (.10, .640), (.36, .700)])), (.62, 1.0), .010), ("bonnet_f", "xy", L([(-.800 + .108 * y ** 2 + .3 * y ** 4, y) for y in ys if abs(y) < .345]), (.62, 1.0), .010),
        ("boot_s", "xy", Y2(L([(2.99, .515), (3.6, .515)])), (.80, 1.1), .010), ("boot_f", "xy", L([(2.99 - .10 * y ** 2, y) for y in ys if abs(y) < .52]), (.80, 1.0), .010), ("vents", "xy", Y2(VENT.difference(VENT_BAR[0])), (.70, 1.0), .014), ("trim", "xz", unary_union([WIN_F, WIN_Q]).buffer(.017, join_style=1), None, .003)]
# Owner 2026-12-24: no emphasised lines. The panel-gap, crease and divider grooves are not cut any more; the lamps, windows, openings and emblems stay.
_low = lambda sh, i: shapely.transform(sh.segmentize(.02), lambda c: np.c_[c[:, 0], down(c[:, 1])])
CUTS = [(n, pl, _low(sh, 1) if pl in ("yz", "xz") else sh, tuple(map(float, down(np.array(rg)))) if pl == "xy" else rg, d) for n, pl, sh, rg, d in CUTS]
IND, DUCT, DIFF, INTAKE = (_low(q, 1) for q in (IND, DUCT, DIFF, INTAKE))
CUTS = [c for c in CUTS if c[0] not in ("lampdiv", "cheek", "shelf", "taildiv", "door", "crease", "handle", "sill", "bonnet", "bonnet_f", "boot_s", "boot_f")]
OPEN = ("duct", "diff")               # open right through: front and rear LED light, and air for the motor
BLACK = ("grille", "intake", "duct", "diff", "vents")
CARBON = ("trim",)          # thin dark trim, colour only


# ------------------------------------------------------------------ the Apex V in the nose (owner, 2026-12-24): across grille and intake
LOGO_W, LOGO_C, MIN_BAR, MIN_GAP = 5.8 / S, (0, .338), .42 / S, .30 / S      # owner 2026-12-24: small, centred in the lower intake (was 13.6 mm across the bumper bar: too big)
LOGO_X, PLATE_X = NOSE - .942, NOSE - .914       # emblem face just behind the bumper face; it stands 0.7 mm off a dark carrier plate that is one piece with the slats




# The Apex V redrawn with clean edges over the traced artwork of brand_vec.json (which is too rough for a 5.8 mm badge); units: 1/860 of its width, y up
_V = [(22, 432), (292, 147), (312, 147), (604, 427), (482, 427), (309, 252), (165, 427)]
_VOLT = ([(150, 20), (305, 82), (430, 147), (620, 275), (725, 370), (778, 455), (782, 492), (742, 547), (665, 566), (565, 560), (430, 522)],
         [(430, 522), (512, 529), (565, 529), (625, 514), (668, 485), (680, 455), (675, 425), (642, 365), (575, 293), (480, 222), (360, 143), (240, 68), (150, 20)])
_BLUE = ([(502, 164), (560, 180), (660, 243), (812, 362), (860, 420), (880, 475), (878, 510), (835, 556), (768, 571)],
         [(768, 571), (802, 520), (808, 485), (797, 437), (745, 362), (670, 293), (540, 192), (502, 164)])


def logo(W=None, C=None, bar=None, gap=None):
    """The emblem, plane (y, z), for printing: tails never thinner than MIN_BAR, gaps never under MIN_GAP. Seen from the front of the car y runs to
    the LEFT, so the artwork is mirrored here to read correctly."""
    from scipy.interpolate import CubicSpline
    W, C, bar, gap = W or LOGO_W, C or LOGO_C, bar or MIN_BAR, gap or MIN_GAP; k = W / 860; tr = lambda q: np.c_[-(np.asarray(q, float)[:, 0] - 450) * k + C[0], (np.asarray(q, float)[:, 1] - 296) * k + C[1]]
    def arc(q):
        q = tr(q); s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(q, axis=0), axis=1) ** .5)]; return CubicSpline(s, q)(np.linspace(0, s[-1], 60))
    def sw(two):
        a, b = map(arc, two); mid = sg.LineString((a + b[::-1]) / 2).buffer(bar / 2, 12); return unary_union([sg.Polygon(np.r_[a, b[1:-1]]).buffer(0), mid]).buffer(.06 / S).buffer(-.06 / S)
    volt = sw(_VOLT); big = lambda p: max(getattr(p, "geoms", [p]), key=lambda q: q.area)
    return {"v": big(sg.Polygon(tr(_V)).difference(volt.buffer(gap))), "volt": volt, "blue": big(sw(tuple([(x + 26, y - 14) for x, y in q] for q in _BLUE)).difference(volt.buffer(gap)).buffer(-.15 / S).buffer(.15 / S, 12))}


# Rear emblem (owner 2026-12-24: "it sits badly, and make it a size that is clear in 3D printing"): on the flat face between the tail lamps, no longer over the
# rounded edge of the boot lid. 8.1 x 5.4 mm, main stroke
# 0.66 mm (was 0.42), gaps 0.42 mm, 0.6 mm proud. Only the outer swoosh runs down to 0.4 mm at its two tips. Thicker strokes would swallow the V.
REAR_W, REAR_BAR, REAR_GAP = 7.8 / S, .56 / S, .52 / S
REAR_H, REAR_C, REAR_UP, REAR_N = .60 / S, np.array([3.320, 0, .731]), np.array([0, 0, 1.]), np.array([1., 0, 0])


def rear_art():
    """(y, up) polygons, mirrored against the front one: seen from behind y runs to the right."""
    from shapely.affinity import affine_transform
    return affine_transform(unary_union([g.buffer(.05 / S, 12) for g in logo(REAR_W, (0, 0), REAR_BAR, REAR_GAP).values()]), [-1, 0, 0, 1, 0, 0])


def rear_prism():
    out = []
    for g in rear_art().geoms:
        t = trimesh.creation.extrude_polygon(g, .16); v = t.vertices; t.vertices = REAR_C + v[:, :1] * [[0, 1, 0]] + v[:, 1:2] * REAR_UP + (v[:, 2:] - .08) * REAR_N; out.append(man(t))
    return m3.Manifold.batch_boolean(out, m3.OpType.Add)


def badge(): return unary_union(list(logo().values())).convex_hull.buffer(.35 / S, 16)      # carrier plate


def prism(shape, plane, lo, hi):
    out = []
    for g in getattr(shape, "geoms", [shape]):
        t = trimesh.creation.extrude_polygon(g, hi - lo); v = t.vertices; w = v[:, 2] + lo
        t.vertices = np.c_[w, v[:, 0], v[:, 1]] if plane == "yz" else np.c_[v[:, 0], v[:, 1], w] if plane == "xy" else np.c_[v[:, 0], -w, v[:, 1]]
        out.append(man(t))
    return m3.Manifold.batch_boolean(out, m3.OpType.Add) if len(out) > 1 else out[0]


def man(t): return m3.Manifold(m3.Mesh(np.asarray(t.vertices, np.float32), np.asarray(t.faces, np.uint32)))
def tri(m): q = m.to_mesh(); return trimesh.Trimesh(q.vert_properties[:, :3], q.tri_verts, process=False)


def iso(F, ax):
    from skimage.measure import marching_cubes
    x, y, z = ax; P = np.pad(F, 1, constant_values=.05); v, f, _, _ = marching_cubes(P, 0); t = trimesh.Trimesh((v - 1) * (x[1] - x[0]) + [x[0], y[0], z[0]], f[:, ::-1], process=False)
    if t.volume < 0: t.invert()
    return man(t)


def grid(h):
    s = h / S; x = np.arange(-1.02, 3.50, s); n = int(np.ceil(.95 / s)); y = (np.arange(-n, n) + .5) * s; z = np.arange(.10, 1.44, s); return x, y, z


def sample(ax, extras=True, floor=True, intake=True):
    x, y, z = ax; h = len(y) // 2; F = np.concatenate([skin(x[a:a + 60, None, None], y[None, h:, None], z[None, None, :], extras, floor, intake).astype(np.float32) for a in range(0, len(x), 60)]); return np.concatenate([F[:, ::-1], F], 1)


def outer(ax):
    F = sample(ax); G = F / np.clip(np.sqrt(sum(g ** 2 for g in np.gradient(F, ax[0][1] - ax[0][0]))), .6, 1.6)      # about a true distance near the skin
    body = iso(F, ax)
    arch = []                                                  # wheel openings: round top, straight sides down, open inside
    for cx, ra in ((0, R_FRONT), (WB_REAL, R_ARCH)):
        s = unary_union([sg.Point(cx, AZ_M).buffer(ra, 64), sg.box(cx - ra, -.1, cx + ra, AZ_M)])
        arch += [prism(s, "xz", .50, 1.0), prism(s, "xz", -1.0, -.50)]
    for k in (1, -1):                                          # hidden bevel behind the front arch lip: room for the steered tyre at full bump, the lip itself stays
        t = trimesh.creation.revolve([(0, .76), (R_FRONT + .0055 + (Y_LIP - .76) * .54, .76), (R_FRONT, Y_LIP), (0, Y_LIP)], sections=128); v = t.vertices.copy(); t.vertices = np.c_[v[:, 0], k * v[:, 2], AZ_M + v[:, 1]]; t.fix_normals(); arch.append(man(t))
    body = body - m3.Manifold.batch_boolean(arch, m3.OpType.Add)
    inner, cut = {}, {}
    for n, pl, sh, rg, d in CUTS:
        c = prism(sh, pl, *rg) if rg else prism(sh, pl, .40, 1.0) + prism(sh, pl, -1.0, -.40)
        cut.setdefault(d, []).append(c)
    for d, cs in cut.items(): body = body - (m3.Manifold.batch_boolean(cs, m3.OpType.Add) - iso(G + d, ax))
    # mouths of the scoop and the roof vent
    body = body - prism(R([(-.248, SM), (.248, SM), (.236, SM + SMH), (-.236, SM + SMH)], .010), "yz", SC - .32, SC - .161) - prism(R([(-.145, ROOF_MOUTH[0]), (.145, ROOF_MOUTH[0]), (.133, ROOF_MOUTH[1]), (-.133, ROOF_MOUTH[1])], .011), "yz", 1.0, 1.125)
    body = body - prism(si_slot(), "xz", .60, 1.0) - prism(si_slot(), "xz", -1.0, -.60)
    body = body + si_solids(ax)
    # slats
    sl = []
    for zc, w, x0 in [(z, .30, NOSE - .838) for z in (.605,)] + [(z, .40, NOSE - .918) for z in (.281, .338, .395)]:
        sl.append(prism(sg.Polygon([(x0 + .10 * y * y, y) for y in np.linspace(-w, w, 21)] + [(x0 + .055 + .10 * y * y, y) for y in np.linspace(w, -w, 21)]), "xy", zc - .0208, zc + .0208))
    body = body + (m3.Manifold.batch_boolean(sl, m3.OpType.Add) ^ (prism(GRILLE.buffer(.004), "yz", *FR) + prism(INTAKE.buffer(.004), "yz", *FR)))
    # rear screen louvres: each slat is the skin lifted along its length, so its trailing edge is a crisp 0.9 mm step
    X, Y = np.meshgrid(ax[0], ax[1], indexing="ij"); a = lou_x(0, Y); T = (X - a) / (lou_x(1, Y) - a) * LOU_N; i0, i1 = np.searchsorted(ax[0], (2.10, 3.0)); k0 = np.searchsorted(ax[2], .86); sub = (ax[0][i0:i1], ax[1], ax[2][k0:])
    for i in range(LOU_N): body = body + (iso((G - .004 - (LOU_H - .004) * np.clip(T - i, 0, 1)[..., None])[i0:i1, :, k0:], sub) ^ prism(lou_zone(i / LOU_N, (i + 1) / LOU_N - .012), "xy", .88, 1.40))
    vb = prism(Y2(VENT_RIM), "xy", .70, 1.0); body = body + (iso(G - .010, ax) ^ vb)          # soft raised rim round each vent
    # the emblem: solid bars standing on the carrier plate, one piece with the slats
    body = body + prism(badge(), "yz", PLATE_X, NOSE - .835) + prism(unary_union(list(logo().values())), "yz", LOGO_X, NOSE - .850)
    body = body + (iso(G - REAR_H, ax) ^ rear_prism())
    return body, F, G


def classify(c):
    """colour group of points on the skin: 0 white, 1 glass, 2 lamp lens, 3 dark opening, 5 emblem"""
    import shapely
    g = np.zeros(len(c), int); uv = dict(yz=c[:, [1, 2]], xz=c[:, [0, 2]], xy=c[:, [0, 1]]); lens = dict(lamp=(LAMP, (-1.2, -.53)), ind=(IND, (-1.2, -.612)), tail=(TAIL, (2.98, 3.7)))
    for n, pl, sh, rg, d in CUTS:
        w = c[:, dict(yz=0, xz=1, xy=2)[pl]]; m = shapely.contains_xy(sh.buffer(.0004), *uv[pl].T) & ((w > rg[0] - .001) & (w < rg[1] + .001) if rg else np.abs(w) > .40)
        g[m] = np.where(g[m] == 1, 1, 6) if n in CARBON else 1 if "glass" in n or n == "screen" else 3 if n in BLACK else 4
    for n, (sh, rg) in lens.items(): m = shapely.contains_xy(B2(sh.buffer(-.0066)), *uv["yz"].T) & (c[:, 0] > rg[0]) & (c[:, 0] < rg[1]) & (g != 4); g[m] = 2
    m = shapely.contains_xy(badge().buffer(.0004), *uv["yz"].T) & (c[:, 0] < NOSE - .834) & (c[:, 0] > PLATE_X - .0006); g[m] = 3
    m = shapely.contains_xy(unary_union(list(logo().values())).buffer(.0003), *uv["yz"].T) & (c[:, 0] < PLATE_X - .0004); g[m] = 5
    m = shapely.contains_xy(unary_union([SI_FRAME, SI_BLADE_XZ]).buffer(.0004), *uv["xz"].T) & (np.abs(c[:, 1]) > .70); g[m] = 6
    m = shapely.contains_xy(si_slot().buffer(.0004), *uv["xz"].T) & (np.abs(c[:, 1]) > .55); g[m] = 3
    m = shapely.contains_xy(lou_zone(0, 1).buffer(.001), *uv["xy"].T) & (c[:, 2] > .88) & (c[:, 0] > 2.1); g[m] = 6
    m = shapely.contains_xy(Y2(unary_union([VENT_RIM, VENT_BAR[0].intersection(VENT)])).buffer(.0005), *uv["xy"].T) & (c[:, 2] > .70); g[m] = 6
    d = c - REAR_C; uv2 = np.c_[c[:, 1], d @ REAR_UP]; n_ = np.abs(d @ REAR_N) < .08; art = rear_art()
    m = n_ & shapely.contains_xy(art, *uv2.T); g[m] = 5
    m = (np.abs(c[:, 1]) < .2495) & (c[:, 0] > SC - .2135 + .16 * c[:, 1] ** 2) & (c[:, 0] < SC - .1595) & (c[:, 2] > SM - .0002) & (c[:, 2] < SM + SMH + .0002); m |= (np.abs(c[:, 1]) < .1452) & (c[:, 0] > 1.06) & (c[:, 0] < 1.127) & (c[:, 2] > ROOF_MOUTH[0] - .0002) & (c[:, 2] < ROOF_MOUTH[1] + .0002); g[m] = 3; g[g == 4] = 0      # the grooves around the lamps take the body colour
    return g


def to_stl(t):                                      # metres -> shell frame of s43v2.body_mesh()
    v = t.vertices * S; t = t.copy(); t.vertices = np.c_[-v[:, 1], v[:, 0] + YF_STL, v[:, 2] - BODY_DZ]; return t


# ------------------------------------------------------------------ 3. inside
PAD = (70.0, 14.0, 18.6)                          # rear magnets: x, y, pad face z (chassis frame, mm)
NEAR, KEEP = .43, 1.03                              # mm: air around the chassis, least wall left by a pocket


def true_dist(F, ax): return F / np.clip(np.sqrt(sum(g ** 2 for g in np.gradient(F, ax[0][1] - ax[0][0]))), .6, 1.6)


def chassis_points(files):
    """dense points on the chassis (steer 0 / +-25, wheels also at full bump), metres"""
    import pickle
    P = []
    for f in files:
        for (n, s), (v, q, c) in pickle.load(open(f, "rb")).items():
            if not len(v) or "strike" in n or n.startswith(("mag", "letters")): continue
            t = trimesh.Trimesh(v, q, process=False); p = trimesh.sample.sample_surface(t, int(t.area / .02) + 10, seed=1)[0]; P.append(p)
            if n.startswith(("tyre", "rim", "cap", "knuckle", "nut", "stub")): P.append(p + [0, 0, .60])
    return np.concatenate(P) / S


def screen_cut():
    """The windscreen opening, cut square to the glass (a plain cut along x would leave knife edges at the cowl and the header)."""
    from shapely.geometry.polygon import orient
    P = orient(SCREEN.segmentize(.02)); q = np.array(P.exterior.coords)[:-1]; y, z = q.T; zp = np.where(z > BELT, BELT + (z - BELT) / ROOF_K, z); xs = .202 + (zp - .882) * 1.90 + (.46 + np.clip(zp - .89, 0, None) * .5) * y ** 2
    v2, f2 = trimesh.creation.triangulate_polygon(P); from scipy.spatial import cKDTree; idx = cKDTree(q).query(v2)[1]; n = len(q); f2 = idx[f2]
    ring = lambda u: np.c_[xs + .46 * u, y, z - .88 * u]; a, b = ring(-.05), ring(1.7 * WALL / S); i = np.arange(n); j = (i + 1) % n
    t = trimesh.Trimesh(np.r_[a, b], np.r_[f2, f2[:, ::-1] + n, np.c_[i, i + n, j], np.c_[j, i + n, j + n]], process=False); t.fix_normals(); return man(t)


def hollow(body, G, ax, files):
    from scipy.spatial import cKDTree
    Gi = np.maximum(true_dist(sample(ax, floor=False), ax), true_dist(sample(ax, floor=False, intake=False), ax)); w = WALL / S; x, y, z = ax      # the cavity ignores the intake pods: their lips stay solid
    cav = iso(Gi + w, ax)
    deep = {.010: [], .014: [], .040: [], .060: []}
    for n, pl, sh, rg, d in CUTS:
        if n in BLACK and n not in OPEN: deep[d].append(prism(sh.buffer(w), pl, *((rg[0], NOSE - .72) if rg == FR else rg)))      # backs of grille and intake only: further aft it would leave a thin shelf under the bonnet
    for d, cs in deep.items():
        if cs: cav = cav - (m3.Manifold.batch_boolean(cs, m3.OpType.Add) - iso(Gi + d + w, ax))
    cav = cav - prism(sg.box(-.248, SM, .248, SM + SMH).buffer(w), "yz", SC - .34, SC - .161 + w) - prism(sg.box(-.145, ROOF_MOUTH[0], .145, ROOF_MOUTH[1]).buffer(w), "yz", 1.0, 1.125 + w)
    if files:                                       # pockets where the chassis comes close to the skin
        T = cKDTree(chassis_points(files)); band = np.argwhere((Gi < 0) & (Gi > -w - 1.6 * NEAR / S)); D = np.full(Gi.shape, .05, np.float32)
        q = np.c_[x[band[:, 0]], y[band[:, 1]], z[band[:, 2]]]; D[tuple(band.T)] = np.clip(T.query(q, distance_upper_bound=2 / S, workers=4)[0], 0, .1) - NEAR / S
        D[Gi <= -w - 1.6 * NEAR / S] = np.minimum(D[Gi <= -w - 1.6 * NEAR / S], -.001)          # the cavity side is already air
        pk = pk0 = iso(np.maximum(D, Gi + KEEP / S), ax)
        for d, cs in deep.items():      # a pocket may not break into the wall behind a grille, plate or vent either
            if cs: pk = pk - (m3.Manifold.batch_boolean(cs, m3.OpType.Add) - iso(Gi + d + 1.02 / S, ax))
        cav = cav + (pk ^ (cav + pk0))
    rib = unary_union([si_band(-.02, .050, SI_BOT - .03, SI_TOP + .045), si_band(lambda z: -si_w(z) - .07, .050, SI_TOP - .020, SI_TOP + .050, 6)])      # solid rib round each intake
    cav = cav - prism(rib, "xz", .750, 1.0) - prism(rib, "xz", -1.0, -.750)
    burr = unary_union([si_band(-.03, .060, SI_BOT - .04, SI_TOP + .05), si_band(lambda z: -si_w(z) - .08, .060, SI_TOP - .040, SI_TOP + .055, 6)])       # flat inner face, no burrs
    cav = cav + ((prism(burr, "xz", .55, .750) + prism(burr, "xz", -.750, -.55)) ^ iso(Gi + 1.03 / S, ax))
    leaf = burr.intersection(sg.box(0, 0, 4, SI_TOP + .006)); cav = cav + prism(leaf, "xz", .55, .750) + prism(leaf, "xz", -.750, -.55)      # behind the slot nothing may hang
    air = sorted(cav.decompose(), key=lambda q: -q.volume()); print("closed voids dropped (trapped powder):", len(air) - 1, [round(q.volume() * S ** 3, 2) for q in air[1:]]); cav = air[0]
    out = body - cav - screen_cut() - prism(B2(DUCT), "yz", -.90, -.56) - prism(DIFF, "yz", 3.15, 3.6) - prism(si_slot(), "xz", .60, 1.0) - prism(si_slot(), "xz", -1.0, -.60)      # windscreen open for the camera
    pads = prism(unary_union([sg.Point(PAD[0] / S, k * PAD[1] / S).buffer(2.9 / S, 32) for k in (1, -1)]), "xy", PAD[2] / S, .95)     # rear strike pads hang under the boot lid
    return out + (pads ^ iso(Gi + .3 / S, ax))


if __name__ == "__main__":
    ax = grid(float(sys.argv[1]) if len(sys.argv) > 1 else .16); body, F, G = outer(ax)
    if not os.environ.get("OUTER"): body = hollow(body, G, ax, sys.argv[2:])
    parts = sorted(body.decompose(), key=lambda q: -abs(q.volume())); print("pieces", len(parts), "dropped mm3", round(sum(q.volume() for q in parts[1:]) * S ** 3, 3))
    out = os.environ.get("OUT", os.path.join(HERE, "ref", "WR1.stl"))
    for eps in (.008, .006, .004, .002, .001, 0):                       # lighter mesh, but only one that is still closed after the STL round trip
        t = max(tri(parts[0].simplify(eps / S) if eps else parts[0]).split(only_watertight=False), key=lambda q: q.volume);      # outer skin only: a closed void would trap powder
        (t if os.environ.get("OUTER") else to_stl(t)).export(out); q = trimesh.load(out)
        if q.is_watertight: break
    print(len(q.faces), "faces, simplified", eps, "mm", (t.extents * S).round(2), "watertight", q.is_watertight, "%.1f g PA12" % (t.volume * S ** 3 * 1.01e-3))
