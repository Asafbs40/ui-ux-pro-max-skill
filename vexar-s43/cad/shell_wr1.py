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
R_SWEEP = R_ARCH + .70 / S      # inside the wing: air round the steered tyre at full bump
# Owner 2026-12-29: with the round tyre shoulders the front opening closes in on the wheel, like the rear one: radius 9.50 mm at the lip (was 9.83; rear 9.13).
# The bevel behind it follows the swept tyre (steer +-25, bump 0.6, track +0.5 a side): a thin lip outside, room inside.
R_FRONT, Y_LIP, BEVEL = 9.50 / 24.40, 20.40 / 24.40, .72
crv = lambda *p: PchipInterpolator(*np.array(p, float).T, extrapolate=True)


def smax(a, b, k): h = np.maximum(k - np.abs(a - b), 0) / k; return np.maximum(a, b) + h * h * k * .25
def smin(a, b, k): return -smax(-a, -b, k)


# ------------------------------------------------------------------ 1. skin, metres; x aft of the front axle, z from the ground
# Bonnet line and nose, owner 2026-12-24 ("make sure the slope is exactly as in the picture"): the top line of the side picture, measured with both wheel
# centres laid on ours (209 px per metre in the 923 px wide picture) and lowered evenly by .040 so that it meets our lamps and belt line. NOSE: the face is that
# much further back than in the first WR-1; the chassis ends at x -.524, behind it.
NOSE = .110
HOOD = crv((-.895, .50), (-.805, .570), (-.760, .628), (-.735, .682), (-.706, .713), (-.620, .766), (-.495, .806), (-.355, .832), (-.216, .853), (-.056, .872), (.10, .889), (.296, .912), (.42, .920), (.62, .914), (.9, .912), (2.7, .932), (2.937, .939), (3.195, .936), (3.383, .905), (3.5, .87))
DROP = crv((-.745, .000), (-.50, .012), (-.22, .022), (.2, .026), (.55, .026), (2.4, .035), (2.8, .045), (3.4, .035))
ROOF = crv((.9, 1.30), (1.045, 1.328), (1.26, 1.350), (1.588, 1.361), (1.932, 1.356), (2.20, 1.340), (2.42, 1.283), (2.70, 1.118), (2.90, .996), (3.037, .938), (3.3, .77))      # from 2.2 aft moved 0.1 m (2.4 mm) towards the ducktail (owner, 2026-12-28)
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


def poly_sd(u, v, P):
    d = np.full(np.broadcast(u, v).shape, 9., np.float32); ins = np.zeros(d.shape, bool); P = np.array(P, float)
    for a, b in zip(P, np.roll(P, -1, 0)):
        e = b - a; t = np.clip(((u - a[0]) * e[0] + (v - a[1]) * e[1]) / (e @ e), 0, 1); d = np.minimum(d, np.hypot(u - a[0] - t * e[0], v - a[1] - t * e[1]))
        ins ^= ((a[1] > v) != (b[1] > v)) & (u < e[0] * (v - a[1]) / (e[1] if e[1] else 1e-9) + a[0])
    return np.where(ins, -d, d)


# Form pass (owner's design picture, 2026-12-24): the curves are SHAPE, never drawn lines. Bonnet: a centre dome between two creases, a crown over each
# front wheel. Side: one soft crease along the door, muscle over both arches, a sill that climbs into the rear arch.
# Lower body, 2026-12-28: everything under z .50 is stretched down (1.1 mm at the sills), so the skirt line sits as low against the wheels as in the owner's picture.
Z_LOW, K_LOW = .50, .15
down = lambda z: np.where(z < Z_LOW, z - K_LOW * (Z_LOW - z), z)             # drawn height -> model height
undown = lambda z: np.where(z < Z_LOW, Z_LOW - (Z_LOW - z) / (1 + K_LOW), z)
sst = lambda t: (lambda q: q * q * (3 - 2 * q))(np.clip(t, 0, 1))
# Bonnet and rear screen measured from the owner's six-view picture (2026-12-24, plan view 274 px per metre): one calm power bulge whose edges run straight
# from the inner lamp corner to the foot of the screen, two near-rectangular vents on those edges, a wide short scoop in the middle.
DOME_Y = crv((-.80, .355), (-.66, .380), (-.30, .455), (-.12, .520), (.28, .590), (.45, .605))


# Front after the owner's picture (2026-12-28, evening): four louvred vents in the bonnet, two plain intakes behind the inner pair in place of the one wide scoop, and
# front wings that stand up over the wheels with a crease between wing and bonnet. Vents: (x, y) corners of one side, number of slats. The inner pair starts behind the
# magnet pads (x -.373, y .27), which need the closed skin.
# Sizes measured on the picture against the length and width of the bonnet (2026-12-29): outer vents 34 x 8 %, inner 20 x 11 %, intakes 24 x 10 %.
HV = [([(-.300, .425), (-.252, .555), (.080, .612), (.040, .478)], 3), ([(-.222, .145), (-.206, .328), (-.019, .354), (-.031, .150)], 2)]
# Bonnet intakes (owner's picture, 2026-12-29 evening: "they are level with the bonnet, not above it"): a dark slot in front, and behind it a floor in body colour that
# climbs back to the bonnet. Nothing stands above the bonnet line, so the vents have no raised frame any more either. SCOOP = the open slot; RAMP: x front, x rear, y in, y out, depth.
SCOOP, RAMP = [(.011, .160), (.025, .332), (.082, .332), (.068, .160)], (.011, .242, .160, .332, .034)


def bonnet_ramp(x, y, grow=0.):
    """depth of the sunk floor behind the slot; grow widens it for the inside of the shell, so the steps keep their wall"""
    a, b, y0, y1, d = RAMP; u = x - .081 * (y - y0); sides = sst((y - y0 + grow + .004) / .018) * (1 - sst((y - y1 - grow + .014) / .018))
    q = np.clip((b - u) / (b - a - .03), 0, 1); return d * q * q * (3 - 2 * q) ** .5 / 1.0 * sst((u - a + .004) / .008) * sides


wing_x = lambda x: np.exp(-np.abs((x - .00) / .42) ** 2.8)      # how the wing rises and falls along the car


# Stronger curves (owner, 2026-12-29: "yes" to sharper body curves, for shells printed in one colour). Shape only, 0.2 to 0.4 mm: no groove, no line, no paint. The light draws them.
# FORM = 0 gives the calmer shell back. The arch lips, the widest point and the roof height do not move.
FORM = float(os.environ.get("FORM", 1))
CREASE_Y = crv((-.70, .290), (-.26, .365), (-.02, .405), (.20, .450))      # bonnet: the middle stands a step above the sides, edge between inner and outer vents


def bonnet_form(x, y):
    step = FORM * .016 * sst((x + .70) / .40) * (1 - sst((y - CREASE_Y(x) + .025) / .050)) * (1 - sst((x - .10) / .16))
    dome = .003 * sst((x + .90 - NOSE) / .26) * (1 - sst((y - DOME_Y(x) + .075) / .150)) * (1 - sst((x - .11) / .17))
    crown = wing_x(x) * (.086 * sst((y - .622) / .115) - (.014 + .008 * FORM) * np.exp(-((y - .615) / .035) ** 2))      # the wing over the wheel: steep on the bonnet side, that edge is the crease
    return dome + crown + step


def side_form(x, z):
    zr = .520 + .022 * (x - 1.2); w = sst((x - .42) / .30) * (1 - sst((x - 1.62) / .30))
    q = np.sqrt((z - zr) ** 2 + .014 ** 2) - .014; crease = (.021 + .014 * FORM) * w * np.where(z > zr, np.clip(1 - q / .20, 0, 1) ** (1.7 + .5 * FORM), np.clip(1 - q / .085, 0, 1) ** (1.4 + .3 * FORM))
    tuck = -(.006 + .006 * FORM) * w * np.exp(-((z - .385) / .055) ** 2)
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


# Front bumper after the owner's picture (2026-12-29): its upper edge dips under the grille, the face sinks softly round the side openings and the lower intake, and the
# two lower corners step forward a little. All of it fades out before the front arch: lip, wing and bonnet are the ones from before.
def bumper_form(y, z, grow=0.):
    q = poly_sd(y, z, [(.500, .300), (.505, .372), (.560, .425), (.95, .425), (.95, .262), (.560, .262)]); hollow_ = .022 * (1 - sst((q - grow * .6 + .012) / .050))
    i = poly_sd(y, z, [(-1, .263), (.350, .263), (.456, .345), (.449, .390), (-1, .390)]); foot = .016 * sst((y - .40) / .16) * (1 - sst((z - .225) / .055))
    return np.maximum(hollow_, .012 * (1 - sst(i / .032))) * (1 - .0 * y) - foot


def skin(x, y, z, extras=True, floor=True, intake=True, grow=0.):
    za = z; z = undown(z)
    f_up = NOSE - .868 + CORNER[0] * y ** 2 + CORNER[1] * y ** 4 + np.clip(z - .55, 0, None) * .06                        # nose with lamps and grille
    f_bu = NOSE - .950 + CORNER[0] * y ** 2 + CORNER[2] * y ** 4 + np.clip(.40 - z, 0, None) * .12                         # bumper
    near = 1 - sst((x + .60) / .14); f_bu = f_bu + bumper_form(y, z, grow) * near
    r_up = 3.345 - .16 * y ** 2 - .33 * y ** 4 - np.clip(z - .80, 0, None) * .35
    r_bu = 3.440 - .12 * y ** 2 - .36 * y ** 4 - np.clip(.42 - z, 0, None) * .45
    side = PLAN(x) + SECT(z) + side_form(x, z); top = HOOD(x) - DROP(x) * (y / .72) ** HOOD_FLAT(x) + np.where(x < .75, bonnet_form(x, y) - bonnet_ramp(x, y, grow), 0)
    zz = (za - AZ_M) * np.where(za > AZ_M, 1, .75); fl = lambda r, w, ra=R_ARCH: np.clip(1 - (r - ra) / w, 0, 1.0) ** 1.6      # blistered arches
    side = side + FLARE * np.maximum(fl(np.hypot(x, zz), .46), fl(np.hypot(x - WB_REAL, zz), .30))
    up = smax(smax(f_up - x, x - r_up, .02), smax(y - side, (z - SHOULDER(x) - .100 * wing_x(x)) * .66 + (y - side) * .75, .055 - .025 * FORM), .10); up = smax(up, (z - top) * .97, .036 + .039 * sst((x + .66) / .20))      # tighter edge over the lamps than along the bonnet
    bs = side + .010
    bf = smax(smax(f_bu - x, y - bs, CORNER_R), z - (.512 - .012 * np.clip(y / .8, 0, 1) - .052 * (1 - sst((y - .30) / .15))), .018); bf = np.maximum(bf, x - .02)
    br = smax(smax(x - r_bu, y - bs, .16), z - .598, .018); br = np.maximum(br, 2.5 - x)
    body = np.minimum(np.minimum(up, bf), br)
    if intake and extras: body = side_intake(x, y, z, side, body)      # before the sill, which stays whole
    rise = sst((x - 1.50) / .62); sk = smax(smax(y - (.866 + .020 * rise - np.clip(z - .20, 0, None) * (.28 - .16 * rise)), z - (.285 + .060 * rise), .034), np.maximum(.2 - x, x - 2.35), .01); body = np.minimum(body, sk)      # sill
    lip = smax(NOSE - .980 + CORNER[0] * y ** 2 + CORNER[3] * y ** 4 - x, y - (side + .018), .07); lip = np.maximum(smax(lip, np.abs(z - .220) - .022, .012), x + .30); body = smin(body, lip, .014 + .016 * near)
    if floor: body = np.maximum(body, np.where(x < 0, .198 + .012 * near * (1 - sst((y - .36) / .08)), np.where(x > WB_REAL, .205 + np.clip(x - 3.05, 0, None) * .10, .185)) - z)
    zp = np.where(z > BELT, BELT + (z - BELT) / ROOF_K, z)                                                # back to the photo's height
    ws = .202 + (zp - .882) * 1.90 + (.46 + np.clip(zp - .89, 0, None) * .5) * y ** 2                      # screen
    gs = .712 - np.clip(zp - .87, -.2, None) * .36 - np.clip(zp - 1.20, 0, None) * .40 - .030 * np.clip((1.0 - x) / .8, 0, 1) ** 2 - .240 * np.clip((x - 1.75) / 1.24, 0, 1.1) ** 2      # owner's red line in the top view, 2026-12-28: the whole upper part closes towards the tail in the curve of the rear screen
    zr = ROOF(x + .22 * y ** 2 * np.clip((x - 2.0) / .5, 0, 1)) - .028 * (y / .5) ** 2.4
    gh = smax(smax((ws - x) * .46, y - gs, .036 - .014 * FORM), (zp - zr) * ROOF_K * np.where(x > 2.3, .80, .98), .055); gh = np.maximum(gh, .80 - z); body = smin(body, gh, .028)
    if not extras: return body
    return smin(smin(body, tail(x, y, z, side), .014), mirror(x, y, z), .030)


# Ducktail (owner, 2026-12-28, instead of the wing on end plates: "see how it sits on the car"): the boot lid itself sweeps up to one thin lip that stands a little
# behind the tail, runs level across the car and falls to the shoulders at both ends, so it wraps round the corners. Underneath it curves back into the rear panel.
# One solid piece with the lid, nothing that can snap off. studio_wr1.py masks the paint with the same numbers.
TAIL_X, TAIL_RISE, TAIL_OUT, TAIL_Z0 = 2.985, .170, .075, .800      # where the sweep starts, height of the lip over the lid, how far it stands out, where the underside starts
tail_plan = lambda y: 3.345 - .16 * y ** 2 - .33 * y ** 4
tail_rise = lambda y: TAIL_RISE * (1 - .10 * (y / .5) ** 2) * (1 - sst((y - .47) / .27))


def tail(x, y, z, side):
    rise = np.maximum(tail_rise(y), 0); lid = HOOD(x) - DROP(x) * (y / .72) ** HOOD_FLAT(x); xl = tail_plan(y) + TAIL_OUT * rise / TAIL_RISE; xs = TAIL_X - .10 * y ** 2
    u = np.clip((x - xs) / (xl - xs), 0, 1.1); top = (z - lid - rise * u ** 2.1 + .006) * .80
    zl = HOOD(xl) - DROP(xl) * (y / .72) ** HOOD_FLAT(xl) + rise; back = (x - tail_plan(y) - (xl - tail_plan(y)) * np.clip((z - TAIL_Z0) / np.maximum(zl - TAIL_Z0, .05), 0, 1) ** 1.7) * .92
    low_ = .022 * sst((.795 - z) / .045)      # it sinks into the rear panel lower down, so no edge shows
    return np.maximum(smax(smax(top, back + low_, .010), y - side + .012 + low_, .05), np.maximum(TAIL_Z0 - .05 - z, xs - x))


# Mirrors (owner, 2026-12-28: "like in the picture, tight against the shell, so they break less"): a teardrop that grows out of the door and the window corner,
# pointed in front, flat behind, no stalk. Inside the width of the arches. studio_wr1.py masks the paint with the same numbers.
def mirror(x, y, z):
    r = np.clip((x - .53) / .275, .02, 1) ** .60; q = (np.abs((y - .66) / (.215 * r)) ** 2.4 + np.abs((z - .945 - .06 * (y - .66)) / (.083 * r)) ** 2.4) ** (1 / 2.4)
    return smax(np.maximum((q - 1) * .083 * r, .53 - x), x - (.805 - .10 * (y - .66)), .012)


# ------------------------------------------------------------------ 2. detail: (name, plane, shapes, range along the normal, depth)
R = lambda P, r=.012: sg.Polygon(P).buffer(-r).buffer(r, 12)
L = lambda P, w=.0060: sg.LineString(P).buffer(w, cap_style=2, join_style=1)
B2 = lambda s: unary_union([s, sscale(s, xfact=-1, origin=(0, 0))])          # both sides, plane (y, z)
Y2 = lambda s: unary_union([s, sscale(s, yfact=-1, origin=(0, 0))])          # both sides, plane (x, y)
ring = lambda s, w=.0065: s.buffer(w).difference(s.buffer(-w))
ys = np.linspace(-.85, .85, 41)
_hex = lambda P, r_: R(P + [(-a, b) for a, b in P[::-1]], r_)
GRILLE = _hex([(.292, .638), (.345, .545), (.290, .479)], .012)
INTAKE = _hex([(.449, .390), (.456, .345), (.350, .263)], .014)
DUCT = R([(.568, .384), (.735, .395), (.742, .321), (.722, .295), (.575, .285)], .016)
PANEL = R([(.326, .648), (.628, .682), (.722, .678), (.762, .650), (.768, .580), (.762, .536), (.745, .514), (.418, .510)], .016)      # headlamp: one dark panel a side, 0.54 mm deep
PLATE = R([(-.262, .640), (.262, .640), (.262, .765), (-.262, .765)]); DIFF = R([(-.36, .10), (.36, .10), (.36, .235), (.32, .325), (-.32, .325), (-.36, .235)], .015)
spl = lambda *p: [tuple(q) for q in np.c_[np.linspace(0, 1, 25), np.linspace(0, 1, 25)] * 0 + np.c_[PchipInterpolator(np.linspace(0, 1, len(p)), np.array(p)[:, 0])(np.linspace(0, 1, 25)), PchipInterpolator(np.linspace(0, 1, len(p)), np.array(p)[:, 1])(np.linspace(0, 1, 25))]]
WIN_F = R([(1.785, .902), (.735, .902)] + spl((.735, .902), (.93, 1.070), (1.09, 1.195), (1.25, 1.268), (1.45, 1.290), (1.675, 1.291)), .014); WIN_Q = R([(2.475, .902), (1.848, .902), (1.722, 1.291)] + spl((1.722, 1.291), (1.86, 1.281), (2.02, 1.228), (2.18, 1.120), (2.32, 1.015), (2.475, .902)), .014)
WIN_F = R(WIN_F.difference(sg.box(.70, .80, .822, 1.06)).exterior.coords, .010)      # the panel behind the mirror
SCREEN = R([(-.640, .908), (-.45, .922), (0, .934), (.45, .922), (.640, .908), (.512, 1.250), (.40, 1.285), (0, 1.300), (-.40, 1.285), (-.512, 1.250)], .025); REARW = R([(-.545, .985), (.545, .985), (.40, 1.262), (0, 1.285), (-.40, 1.262)], .03)
WIN_F, WIN_Q, SCREEN, REARW = (shapely.transform(q.segmentize(.02), lambda c: np.c_[c[:, 0], low(c[:, 1])]) for q in (WIN_F, WIN_Q, SCREEN, REARW))
DOOR = [(.590, .885), (.525, .80), (.490, .55), (.500, .300), (1.800, .300), (1.840, .42), (1.910, .60), (1.900, .78), (1.835, .895)]
FR, RE = (-1.2, -.30), (3.0, 3.7)
LOU_N, LOU_LO, LOU_HI, LOU_T, LOU_END = 5, -.041, .045, 1.05 / S, 1.04      # louvred rear screen: slats, front edge under / rear edge over the skin, thickness, end of the opening
lou_x = lambda t, y: (2.375 - .045 * (y / .5) ** 2) * (1 - t) + (2.915 - .62 * y ** 2) * t
lou_w = lambda t: .480 - .165 * np.clip(t, 0, 1.1) ** 1.5      # narrows towards the tail with a round end (owner's top view, 2026-12-28)


def lou_zone(t0, t1, grow=0.):
    """plan view of the rear screen between two slat positions (0 = roof end, 1 = boot end); it narrows towards the boot"""
    e = lambda t, k: [(float(lou_x(t, k * u * (lou_w(t) + grow))), k * u * (lou_w(t) + grow)) for u in np.linspace(-1, 1, 41)]
    side = lambda k, ts: [(float(lou_x(t, lou_w(t) + grow)), k * (lou_w(t) + grow)) for t in ts]; ts = np.linspace(t0, t1, 14)[1:-1]
    return R(e(t0, 1) + side(1, ts) + e(t1, -1) + side(-1, ts[::-1]), .012 if grow else .002)


# Lamps (owner, 2026-12-28: "the lamps cannot be printed clear, replace them with holes", then "no trace of the lamps round the holes, simply holes in the shell"):
# three plain round openings a side (owner, same day: "three holes instead of two"), front and rear, in the smooth skin. One LED of the chassis stands on the axis of each hole: (y, z) and radius in mm, chassis frame;
# keep equal to LAMP_F / LAMP_R in s43v2.py (shell_check.py looks along every axis).
LAMP_HF, LAMP_HR = [(10.4, 14.45, 1.05), (13.5, 14.45, 1.05), (16.6, 14.45, 1.05)], [(11.1, 17.0, .95), (13.9, 17.0, .95), (16.7, 17.0, .95)]      # rear: middle of the panel between the tail line and the bumper edge (owner, 2026-12-29; was 0.8 higher)
PANEL_D, CONE = .022, (1.20, .60)      # headlamp panel: depth; each lamp opens forward like a small reflector: radius at the panel face, length of the cone (mm)
holes = lambda L: unary_union([sg.Point(k * y / S, z / S).buffer(r / S, 48) for y, z, r in L for k in (1, -1)])
CUTS = [("grille", "yz", GRILLE, FR, .040), ("intake", "yz", INTAKE, FR, .060), ("panel", "yz", B2(PANEL), (-1.2, -.50), PANEL_D),
        ("duct", "yz", B2(DUCT), (-1.2, -.605), .045), ("shelf", "yz", B2(sg.box(.35, .491, .95, .503)), FR, .008),
        ("diff", "yz", DIFF, RE, .038), ("side_glass", "xz", WIN_F, None, .010), ("screen", "yz", SCREEN, (.27, 1.35), .010),
        ("door", "xz", L(DOOR), None, .010), ("crease", "xz", sg.box(.53, .514, 2.12, .525), None, .008), ("handle", "xz", ring(R([(1.60, .742), (1.755, .742), (1.755, .780), (1.60, .780)], .015), .005), None, .010),
        ("sill", "xz", sg.box(.40, .286, 2.14, .298), None, .010),
        ("bonnet", "xy", Y2(L([(-.80, .335), (-.62, .400), (-.3, .530), (.10, .640), (.36, .700)])), (.62, 1.0), .010), ("bonnet_f", "xy", L([(-.800 + .108 * y ** 2 + .3 * y ** 4, y) for y in ys if abs(y) < .345]), (.62, 1.0), .010),
        ("boot_s", "xy", Y2(L([(2.99, .515), (3.6, .515)])), (.80, 1.1), .010), ("boot_f", "xy", L([(2.99 - .10 * y ** 2, y) for y in ys if abs(y) < .52]), (.80, 1.0), .010), ("trim", "xz", unary_union([WIN_F, WIN_Q]).buffer(.017, join_style=1), None, .003)]
# Owner 2026-12-24: no emphasised lines. The panel-gap, crease and divider grooves are not cut any more; the windows, openings and emblems stay.
_low = lambda sh, i: shapely.transform(sh.segmentize(.02), lambda c: np.c_[c[:, 0], down(c[:, 1])])
CUTS = [(n, pl, _low(sh, 1) if pl in ("yz", "xz") else sh, tuple(map(float, down(np.array(rg)))) if pl == "xy" else rg, d) for n, pl, sh, rg, d in CUTS]
DUCT, DIFF, INTAKE, GRILLE = (_low(q, 1) for q in (DUCT, DIFF, INTAKE, GRILLE))
CUTS = [c for c in CUTS if c[0] not in ("cheek", "shelf", "door", "crease", "handle", "sill", "bonnet", "bonnet_f", "boot_s", "boot_f")]
OPEN = ("duct", "diff")               # open right through: air for the motor (the light leaves through the lamp holes since 2026-12-28)
BLACK = ("grille", "intake", "duct", "diff", "panel")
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


# Name on the tail (owner 2026-12-29: "the emblem and the name will not come out well in real print; leave only the name VEXAR, at a size and thickness that
# print clear and perfect"). Letters 3.8 mm high, every stroke 0.7 to 0.8 mm, every gap at least 0.7 mm, 0.55 mm proud (0.8 hid the gaps when seen from the side), on the line of the lamps.
REAR_H, REAR_C, REAR_UP, REAR_N = .55 / S, np.array([3.320, 0, .770]), np.array([0, 0, 1.]), np.array([1., 0, 0])


def rear_art():
    """(y, up) polygons, mirrored against the front one: seen from behind y runs to the right."""
    return word_art()


WORD_Z, WORD_H, WORD_LW, WORD_BAR, WORD_GAP = 17.0 / S - .770, 3.80 / S, 2.58 / S, .78 / S, .74 / S      # centre, letter height and width, stroke, space between letters


def word_art():
    """VEXAR in the slant of the brand wordmark, drawn as even strokes so that every one of them prints."""
    b = WORD_BAR; h, w = WORD_H - b, WORD_LW - b; T = {"V": [[(-b * w * .5 / h, h + b), (w * .5, 0), (w + b * w * .5 / h, h + b)]], "E": [[(w, h), (0, h), (0, 0), (w, 0)], [(0, h / 2), (w * .9, h / 2)]], "X": [[(-b * w / h, -b), (w + b * w / h, h + b)], [(-b * w / h, h + b), (w + b * w / h, -b)]],
         "A": [[(-b * w * .5 / h, -b), (w * .5, h), (w + b * w * .5 / h, -b)]], "R": [[(0, -b), (0, h), (w * .82, h), (w, h * .82), (w, h * .60), (w * .82, h * .42), (0, h * .42)], [(w * .42, h * .42 + b * .2), (w * 1.0 + b * w * .55 / h, -b)]]}
    out = []
    for c in "VEXAR":
        g = unary_union([sg.LineString(q).buffer(b / 2, cap_style=2, join_style=2) for q in T[c]]).intersection(sg.box(-1, -b / 2, 1, h + b / 2))
        g = shapely.transform(g, lambda q: np.c_[q[:, 0] + (q[:, 1] - h / 2) * .20, q[:, 1] - h / 2 + WORD_Z])
        while out and g.distance(out[-1]) < WORD_GAP or out and g.bounds[0] < out[-1].bounds[0]: g = shapely.transform(g, lambda q: q + [.02 / S, 0])      # even space between neighbours, measured, so that it prints
        out.append(g)
    g = unary_union(out); return shapely.transform(g, lambda q: q - [(g.bounds[0] + g.bounds[2]) / 2, 0])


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


def sample(ax, extras=True, floor=True, intake=True, grow=0.):
    x, y, z = ax; h = len(y) // 2; F = np.concatenate([skin(x[a:a + 60, None, None], y[None, h:, None], z[None, None, :], extras, floor, intake, grow).astype(np.float32) for a in range(0, len(x), 60)]); return np.concatenate([F[:, ::-1], F], 1)


def outer(ax):
    F = sample(ax); G = F / np.clip(np.sqrt(sum(g ** 2 for g in np.gradient(F, ax[0][1] - ax[0][0]))), .6, 1.6)      # about a true distance near the skin
    body = iso(F, ax)
    arch = []                                                  # wheel openings: round top, straight sides down, open inside
    for cx, ra in ((0, R_FRONT), (WB_REAL, R_ARCH)):
        s = unary_union([sg.Point(cx, AZ_M).buffer(ra, 64), sg.box(cx - ra, -.1, cx + ra, AZ_M)])
        arch += [prism(s, "xz", .50, 1.0), prism(s, "xz", -1.0, -.50)]
    for k in (1, -1):                                          # hidden bevel behind the front arch lip: room for the steered tyre at full bump, the lip itself stays
        t = trimesh.creation.revolve([(0, .76), (R_FRONT + (Y_LIP - .76) * BEVEL, .76), (R_FRONT, Y_LIP), (0, Y_LIP)], sections=128); v = t.vertices.copy(); t.vertices = np.c_[v[:, 0], k * v[:, 2], AZ_M + v[:, 1]]; t.fix_normals(); arch.append(man(t))
    body = body - m3.Manifold.batch_boolean(arch, m3.OpType.Add)
    inner, cut = {}, {}
    for n, pl, sh, rg, d in CUTS:
        c = prism(sh, pl, *rg) if rg else prism(sh, pl, .40, 1.0) + prism(sh, pl, -1.0, -.40)
        cut.setdefault(d, []).append(c)
    for d, cs in cut.items(): body = body - (m3.Manifold.batch_boolean(cs, m3.OpType.Add) - iso(G + d, ax))
    body = body - prism(si_slot(), "xz", .60, 1.0) - prism(si_slot(), "xz", -1.0, -.60)
    body = body + si_solids(ax)
    body = body - lamp_cones(G, ax) + nose_mesh(G, ax)
    body = body + (iso(G - REAR_H, ax) ^ rear_prism())
    return body, F, G


# Honeycomb in grille and lower intake (owner's picture, 2026-12-29; the emblem that stood in the intake is gone with it). It lies 0.7 mm behind the skin and follows it.
CELL, STRUT, MESH_T = 1.50 / S, 1.06 / S, 1.10 / S      # clear width of a cell, plastic between two cells, thickness: JLC's least hole and wall. Two full rows in each opening


def mesh_art():
    """plane (y, z): the honeycomb bars inside both openings"""
    p = CELL + STRUT; r_ = CELL / 3 ** .5; out = []
    for O in (GRILLE, INTAKE):
        b = O.bounds; zc = (b[1] + b[3]) / 2; h = [sg.Polygon([(a + r_ * np.sin(t), zc + (k + .5) * p * 3 ** .5 / 2 + r_ * np.cos(t)) for t in np.arange(6) * np.pi / 3]) for k in range(-3, 3) for i in range(-12, 13) for a in [(i + .5 * (k % 2)) * p]]
        out.append(O.buffer(.030).difference(unary_union(h)))
    return unary_union(out)


def nose_mesh(Gi, ax): return prism(mesh_art(), "yz", -.95, -.55) ^ (iso(Gi + .028, ax) - iso(Gi + .028 + MESH_T, ax))


def lamp_cones(ax_G, ax):
    """The front lamps open forward: seen from in front each LED sits in a small white bowl."""
    out = m3.Manifold(); x = ax[0]
    for y, z, r in LAMP_HF:
        for k in (1, -1):
            col = ax_G[:, np.argmin(abs(ax[1] - k * y / S)), np.argmin(abs(ax[2] - z / S))]; xf = float(np.interp(0, -(col[:np.argmax(col < -.03) + 1] + PANEL_D), x[:np.argmax(col < -.03) + 1]))
            R1, h = CONE[0] / S, CONE[1] / S; c = m3.Manifold.cylinder(h + .001, r / S, R1 + .0002, 64) + m3.Manifold.cylinder(.05, R1, R1, 64).translate([0, 0, h])      # along -x from the bottom of the cone
            out = out + c.transform([[0, 0, -1, xf + h], [0, 1, 0, k * y / S], [1, 0, 0, z / S]])
    return out


# Every intake is a real opening (owner, 2026-12-28: "I want all the intake holes to be real"). Grille, lower intake and the two bonnet intakes go straight through.
VENTS = [R(P, .010) for P, n in HV] + [R(SCOOP, .014)]; VENTS_ALL = unary_union([shapely.transform(v, lambda q, k=k: q * (1, k)) for v in VENTS for k in (1, -1)])


def vent_slats(Gi, ax):
    """The slats of the bonnet vents: 1.0 mm plates that lean back by 27 degrees (hot air leaves to the rear), 1.4 mm deep, 0.2 mm under the frame. Open between them."""
    out = m3.Manifold()
    for (P, n), v in zip(HV, VENTS):
        P = np.array(P); wide = v.buffer(.014)
        for k in (1, -1):
            st = []
            for i in range(1, n + 1):
                t = i / (n + 1); a, b = P[0] + (P[3] - P[0]) * t, P[1] + (P[2] - P[1]) * t; d = (b - a) / np.hypot(*(b - a)); st.append(sg.LineString([a - d * .05, b + d * .05]).buffer(.0232, cap_style=2))
            q = prism(shapely.transform(unary_union(st), lambda q: q * (1, k)), "xy", -.10, .10).transform([[1, 0, .5, 0], [0, 1, 0, 0], [0, 0, 1, float(HOOD(v.centroid.x)) - .035]])
            out = out + (q ^ prism(shapely.transform(wide, lambda q: q * (1, k)), "xy", .70, 1.05))
    return out ^ (iso(Gi + .008, ax) - iso(Gi + .066, ax))
# Front wing: only the blade behind the wheel. (The four scoops over the wheel were tried on 2026-12-28 and cancelled by the owner the same day.)
# In every opening with a ramp the skin dives in from the front edge; behind the ramp the hole is open. Plane (x, z), real metres.
FEND_D, FEND_T = .034, 1.10 / S                                                    # how deep the ramps dive; plastic left under their lowest edge
# The blade behind the wheel follows the line the owner drew on the picture (2026-12-28, measured back to shell coordinates): it leaves the shoulder,
# wraps the arch and runs out at the sill. _LINE: x, z, how far it reaches forward and backward of the line. One slim rib keeps the arch lip tied to the door.
_LINE = np.array([(.322, .704, 0, 0), (.372, .675, .017, .026), (.415, .625, .027, .055), (.446, .555, .031, .078), (.466, .480, .030, .078), (.486, .405, .027, .064), (.510, .330, .020, .042), (.545, .246, 0, 0)])
def _blade():
    from scipy.interpolate import CubicSpline
    u = np.r_[0, np.cumsum(np.hypot(*np.diff(_LINE[:, :2], axis=0).T))]; w = np.linspace(0, u[-1], 60); q = CubicSpline(u, _LINE)(w); n = np.gradient(q[:, :2], axis=0); n = np.c_[-n[:, 1], n[:, 0]] / np.hypot(*n.T)[:, None]
    return q[:, :2] - n * q[:, 2:3].clip(0), q[:, :2] + n * q[:, 3:4].clip(0)      # front edge, rear edge
BLADE_F, BLADE_R = _blade(); SLOT = sg.Polygon(np.r_[BLADE_F, BLADE_R[::-1]]).buffer(0)
RIB = sg.LineString([(.36, .462), (.62, .560)]).buffer(.0225, cap_style=2)
FEND_S = SLOT.difference(RIB)
# Rear quarter (owner, 2026-12-28: "cancel the rear window, put an intake in the shape of that window, in the car's colour"): the window's outline, cut by two ribs
# that run with the pillar in front of it, so it reads as four gills. Same ramps as the wing.
# Its upper edge runs back to the owner's second line (same day): from the pillar along the roof edge down to the shoulder ahead of the ducktail.
WIN_Q = R([(1.858, .902), (1.728, 1.236)] + spl((1.728, 1.236), (1.90, 1.232), (2.06, 1.218), (2.22, 1.182), (2.42, 1.106), (2.57, 1.018), (2.715, .902)), .012)
_q0, _q1 = np.array((1.858, .895)), np.array((1.716, 1.250)); _pil = (_q1 - _q0) / np.hypot(*(_q1 - _q0))
_ql = lambda dx: [tuple(_q0 + (dx, 0) - _pil * .05), tuple(_q1 + (dx, 0) + _pil * .05)]
GILL_X = [(-.05, .180), (.228, .402), (.450, .612), (.660, 1.20)]                                 # each gill, along x from the pillar; the ribs between them are 1.1 mm wide
GILLS = [WIN_Q.intersection(sg.Polygon(_ql(a) + _ql(b)[::-1])).buffer(-.008).buffer(.008) for a, b in GILL_X]
GILLS_ALL = unary_union(GILLS)


def _items():
    """(outline, ramp depth, [(edge the ramp starts from, ramp width)], a point on the open side)"""
    yield SLOT, .046, [(BLADE_F, .046)], (.60, .52)
    for i, (g, (a, _)) in enumerate(zip(GILLS, GILL_X)): yield g, .040, [(_ql(max(a, 0)), .046)], (3.2, 1.0)


def fend_ramps(Gi, ax):
    """The ramps: from depth d down to a level underside FEND_T below their lowest edge. d grows with the distance from the edge the ramp starts from."""
    out = m3.Manifold(); both = lambda s_: prism(s_, "xz", .44, 1.0) + prism(s_, "xz", -1.0, -.44)      # inside the box the fields are sampled in, or its closing face leaves a film
    arch = both(sg.Point(0, AZ_M).buffer(R_SWEEP + .012, 96).union(sg.box(-.42, .30, -.13, .686)).union(sg.box(.13, .30, .335, .686)))      # nothing may hang into the arch opening or reach the steered tyre at full bump
    def dist(edge, side, U, V):      # signed distance to the edge, prolonged at both ends, positive on the side of the point `side`: no kink at the edge itself
        e = np.asarray(edge, float); t0, t1 = e[0] - e[1], e[-1] - e[-2]; e = np.r_[[e[0] + t0 / np.hypot(*t0) * 3], e, [e[-1] + t1 / np.hypot(*t1) * 3]]; L_ = sg.LineString(e)
        sidepoly = [h for h in shapely.ops.split(sg.box(-9, -9, 9, 9).intersection(L_.envelope.buffer(2)), L_).geoms]; h = max(sidepoly, key=lambda h: h.contains(sg.Point(side))); pt = shapely.points(U.ravel(), V.ravel())
        return (shapely.distance(pt, L_) * np.where(shapely.contains(h, pt), 1, -1)).reshape(U.shape)
    import shapely.ops
    for k in (1, -1):
        for poly, D, edges, side in _items():
            b = poly.buffer(.05).bounds; Yr, Zr = (.41, .95), (b[1], b[3])
            xi, yi, zi = slice(*np.searchsorted(ax[0], (b[0], b[2]))), slice(*np.searchsorted(ax[1], sorted((k * Yr[0], k * Yr[1])))), slice(*np.searchsorted(ax[2], Zr)); loc = [ax[0][xi], ax[1][yi], ax[2][zi]]
            G = Gi[xi, yi, zi]; U, V = np.meshgrid(loc[0], loc[2], indexing="ij"); up = lambda d: d[:, None, :]
            F = lambda q_: iso(q_.astype(np.float32), loc)
            f = m3.Manifold()
            for e, w in edges: f = f + F(G + up(dist(e, side, U, V)) / w * D)      # flat ramps, kept apart so that their edges stay sharp
            f = f - F(G + D + FEND_T); strips = unary_union([sg.LineString(e).buffer(w) for e, w in edges]); hole = poly.difference(strips)
            base = poly.intersection(strips).buffer(-.001).buffer(.001); a = base.buffer(.012).difference(hole)      # the root reaches 0.3 mm into the wall around it, under the skin only
            out = out + ((f - arch) ^ ((both(base) ^ F(G)) + (both(a) ^ F(G + .014))))
    return out + (both(RIB.intersection(SLOT.buffer(.012))) ^ (iso(Gi + .008, ax) - iso(Gi + .060, ax)))      # the rib lies 0.2 mm under the skin


def louvres(Gi, ax):
    """Rear screen (owner, 2026-12-28: "open between its steps"): the skin is cut out and five slats of 1.05 mm stand in the frame like a blind. Each dives under the
    skin at its front edge and rises above it at its rear edge, so a real gap of about 1 mm stays between a slat and the next one. Two ribs underneath carry them."""
    sl = [slice(*np.searchsorted(ax[0], (2.10, 3.1))), slice(*np.searchsorted(ax[1], (-.75, .75))), slice(*np.searchsorted(ax[2], (.80, 1.42)))]; loc = [a[q] for a, q in zip(ax, sl)]; G = Gi[tuple(sl)]
    X, Y = np.meshgrid(loc[0], loc[1], indexing="ij"); a = lou_x(0, Y); T = ((X - a) / (lou_x(1, Y) - a) * LOU_N)[..., None]; F = lambda q_: iso(q_.astype(np.float32), loc); out = m3.Manifold()
    ribs = prism(unary_union([sg.box(2.2, k * .22 - .0215, 3.0, k * .22 + .0215) for k in (1, -1)]), "xy", .80, 1.42); zone = prism(lou_zone(-.03, LOU_END), "xy", .80, 1.42)
    for i in range(LOU_N):
        h = (0. if i == 0 else LOU_LO) + (LOU_HI - (0. if i == 0 else LOU_LO)) * np.clip(T - i, 0 if i == 0 else -.2, 1.05); own = prism(lou_zone(i / LOU_N - (.05 if i == 0 else 0), (i + 1) / LOU_N), "xy", .80, 1.42)
        wide = prism(lou_zone(i / LOU_N - (.05 if i == 0 else 0), (i + 1) / LOU_N, .020), "xy", .80, 1.42); top = F(G - h)
        slat = top - F(G - h + LOU_T); out = out + (slat ^ own) + (slat ^ wide ^ F(G + .008)) + ((top - F(G + .082)) ^ own ^ ribs)
    return out + ((F(G + .012) - F(G + .082)) ^ ribs ^ prism(lou_zone(.9, LOU_END + .03), "xy", .80, 1.42))      # the ribs end in the boot side of the frame


def openings():
    out = prism(GRILLE, "yz", -1.2, -.55) + prism(INTAKE, "yz", -1.2, -.55) + prism(lou_zone(0, LOU_END), "xy", .80, 1.42) + prism(unary_union([SLOT, GILLS_ALL]), "xz", .45, 1.0) + prism(unary_union([SLOT, GILLS_ALL]), "xz", -1.0, -.45)
    return out + prism(VENTS_ALL, "xy", .70, 1.05)


def classify(c):
    """colour group of points on the skin: 0 white, 1 glass, 3 dark opening, 5 emblem"""
    import shapely
    g = np.zeros(len(c), int); uv = dict(yz=c[:, [1, 2]], xz=c[:, [0, 2]], xy=c[:, [0, 1]])
    for n, pl, sh, rg, d in CUTS:
        w = c[:, dict(yz=0, xz=1, xy=2)[pl]]; m = shapely.contains_xy(sh.buffer(.0004), *uv[pl].T) & ((w > rg[0] - .001) & (w < rg[1] + .001) if rg else np.abs(w) > .40)
        g[m] = np.where(g[m] == 1, 1, 6) if n in CARBON else 1 if "glass" in n or n == "screen" else 3 if n in BLACK else 4
    m = np.any([np.hypot(np.abs(c[:, 1]) - y / S, c[:, 2] - z / S) < CONE[0] / S + .0008 for y, z, r in LAMP_HF], 0) & (c[:, 0] < -.50); m[m] = skin(c[m, 0], np.abs(c[m, 1]), c[m, 2]) < -.0232; g[m] = 7      # the bowls of the lamps stay white
    m = shapely.contains_xy(unary_union([shapely.transform(v, lambda q, k=k: q * (1, k)) for v in VENTS[:2] for k in (1, -1)]).buffer(.002), *uv["xy"].T) & (c[:, 2] > .74) & (c[:, 0] < .2); m[m] = skin(c[m, 0], np.abs(c[m, 1]), c[m, 2]) < -.004; g[m] = 3      # dark slats, level with the bonnet
    m = shapely.contains_xy(unary_union([shapely.transform(VENTS[2], lambda q, k=k: q * (1, k)) for k in (1, -1)]).buffer(.003), *uv["xy"].T) & (c[:, 2] > .74); m[m] = skin(c[m, 0], np.abs(c[m, 1]), c[m, 2]) < -.003; g[m] = 3      # the slot in front of each ramp
    m = shapely.contains_xy(unary_union([SI_FRAME, SI_BLADE_XZ]).buffer(.0004), *uv["xz"].T) & (np.abs(c[:, 1]) > .70); g[m] = 6
    m = shapely.contains_xy(si_slot().buffer(.0004), *uv["xz"].T) & (np.abs(c[:, 1]) > .55); g[m] = 3
    m = shapely.contains_xy(lou_zone(1 / LOU_N, 1).buffer(.001), *uv["xy"].T) & (c[:, 2] > .88) & (c[:, 0] > 2.1); g[m] = 6      # the first slat runs flush out of the roof and keeps its paint
    d = c - REAR_C; uv2 = np.c_[c[:, 1], d @ REAR_UP]; n_ = np.abs(d @ REAR_N) < .08; art = rear_art()
    m = n_ & shapely.contains_xy(art.buffer(.0015), *uv2.T); m[m] = skin(c[m, 0], np.abs(c[m, 1]), c[m, 2]) > .0015; g[m] = 5      # the letters with their sides
    m = shapely.contains_xy(GILLS_ALL.buffer(.004), *uv["xz"].T) & (np.abs(c[:, 1]) > .30); m[m] = skin(c[m, 0], np.abs(c[m, 1]), c[m, 2]) < -.003; g[m] = 6      # the ramps of the gills lie under the skin: one colour, no scraps of the livery
    g[g == 4] = 0      # grooves take the body colour
    return g


def to_stl(t):                                      # metres -> shell frame of s43v2.body_mesh()
    v = t.vertices * S; t = t.copy(); t.vertices = np.c_[-v[:, 1], v[:, 0] + YF_STL, v[:, 2] - BODY_DZ]; return t


# ------------------------------------------------------------------ 3. inside
PAD_F = (-9.1, 6.6, 18.45)                        # front magnets (needed since the bonnet vents, whose rims stood here, are gone)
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
            t = trimesh.Trimesh(v, q, process=False); p = np.r_[trimesh.sample.sample_surface(t, int(t.area / (.002 if n.startswith('leds') else .02)) + 10, seed=1)[0], t.vertices]; P.append(p)      # corners too: small parts are missed between random points
            if n.startswith(("tyre", "rim", "cap", "knuckle", "nut", "stub")): P.append(p + [0, 0, .60])
    return np.concatenate(P) / S


def screen_cut():
    """The windscreen opening, cut square to the glass (a plain cut along x would leave knife edges at the cowl and the header)."""
    from shapely.geometry.polygon import orient
    P = orient(SCREEN.segmentize(.02)); q = np.array(P.exterior.coords)[:-1]; y, z = q.T; zp = np.where(z > BELT, BELT + (z - BELT) / ROOF_K, z); xs = .202 + (zp - .882) * 1.90 + (.46 + np.clip(zp - .89, 0, None) * .5) * y ** 2
    v2, f2 = trimesh.creation.triangulate_polygon(P); from scipy.spatial import cKDTree; idx = cKDTree(q).query(v2)[1]; n = len(q); f2 = idx[f2]
    ring = lambda u: np.c_[xs + .46 * u, y, z - .88 * u]; a, b = ring(-.05), ring(1.7 * WALL / S); i = np.arange(n); j = (i + 1) % n
    t = trimesh.Trimesh(np.r_[a, b], np.r_[f2, f2[:, ::-1] + n, np.c_[i, i + n, j], np.c_[j, i + n, j + n]], process=False); t.fix_normals(); return man(t)


# Crash sockets (owner, 2026-12-28: "there will be collisions with the wall, maybe it needs strengthening"). A magnet holds against a pull, hardly against a push
# from the side. So the shell gets a collar round each of the four magnet posts: the hit goes post to shell, plastic on plastic, and the magnets only keep it down.
# (x, y, lower edge) mm, chassis frame. The rear ones are open to the back: the lamp carrier stands there, and a hit from behind is taken by the front pair.
SOCKETS, SOCK_R, SOCK_GAP = [(-9.1, 6.6, 15.8), (70.0, 14.0, 16.5)], (2.55, 4.20), .45


def sockets(T, Gi, ax):
    out = m3.Manifold()
    for cx, cy, z0 in SOCKETS:
        for k in (1, -1):
            a = sg.Point(cx, k * cy).buffer(SOCK_R[1], 48).difference(sg.Point(cx, k * cy).buffer(SOCK_R[0], 48))
            a = a.intersection(sg.box(-40, -40, cx + (1.6 if cx > 40 else 3.65), 40))      # the front ones keep 1.1 mm at the back, clear of the inner bonnet vents
            h = .18; g = [np.arange(c - 4.6, c + 4.6, h) for c in (cx, k * cy)] + [np.arange(z0 - .6, z0 + 5.4, h)]; M = np.stack(np.meshgrid(*g, indexing="ij"), -1) / S      # free of every chassis part, steered and at full bump
            D = (T.query(M.reshape(-1, 3), distance_upper_bound=.08, workers=4)[0].clip(0, .08).reshape(M.shape[:3]) - SOCK_GAP / S).astype(np.float32)
            c = prism(shapely.transform(a, lambda q: q / S), "xy", z0 / S, (z0 + 4.5) / S) - iso(D, [q / S for q in g]); out = out + max(c.decompose(), key=lambda q: q.volume())
    return out ^ iso(Gi + .3 / S, ax)


# Print check for the JLC order (2026-12-30): two thin fins hung on the inside, under the rear edge of the roof and behind the bonnet slots (0.3-0.6 mm thick, up to 1.7 long).
# They carried nothing and would break off. Inside these boxes (file frame, mm: |x|, y, z) nothing stays deeper than FIN_D under the skin.
FIN_D, FINS = 1.40, [((0, 14.7), (81.9, 82.75), (26.5, 29.2)), ((2.2, 9.8), (26.2, 30.2), (18.2, 20.3))]


def fins(ax):
    """The depth is taken straight down from the top of the skin: the distance field itself has the crease that made the fins."""
    x, y, z = ax; h = z[1] - z[0]; out = m3.Manifold()
    for (a, b), (c, d), (e, f) in FINS:
        i = slice(*np.searchsorted(x, ((c - YF_STL) / S - .02, (d - YF_STL) / S + .02))); j = slice(*np.searchsorted(y, (-b / S - .02, b / S + .02))); g = sample([x[i], y[j], z], floor=False, intake=False); up = z > .6
        n = np.where((g < 0) & up, np.arange(len(z)), -1).max(2); g0, g1 = (np.take_along_axis(g, (n + k)[..., None], 2)[..., 0] for k in (0, 1)); top = z[n] + h * g0 / (g0 - g1); gx, gy = np.gradient(top, h)
        F = z - (top - FIN_D / S * np.sqrt(1 + gx ** 2 + gy ** 2))[..., None]; q = unary_union([sg.box((c - YF_STL) / S, min(k * a, k * b) / S, (d - YF_STL) / S, max(k * a, k * b) / S) for k in (1, -1)])
        out = out + (prism(q, "xy", (e + BODY_DZ) / S, (f + BODY_DZ) / S) ^ iso(F.astype(np.float32), [x[i], y[j], z]))
    return out


def hollow(body, G, ax, files):
    from scipy.spatial import cKDTree
    w = WALL / S; x, y, z = ax; Go = true_dist(sample(ax, floor=False), ax); Gi = np.maximum.reduce([Go, true_dist(sample(ax, floor=False, grow=w), ax), true_dist(sample(ax, floor=False, intake=False), ax)])      # the cavity ignores the intake pods: their lips stay solid
    cav = iso(Gi + w, ax)
    deep = {.010: [], .014: [], .040: [], .060: [], PANEL_D: []}
    for n, pl, sh, rg, d in CUTS:
        if n == "panel":      # solid behind the lamp panels, clear of the bonnet: no thin shelf under it
            q = sh.buffer(w).intersection(sg.box(-1, 0, 1, .698)); deep[d] += [prism(q.intersection(sg.box(-.62, 0, .62, 1)), pl, -1.2, NOSE - .73), prism(q.difference(sg.box(-.62, 0, .62, 1)), pl, -1.2, -.545)]
        elif n in BLACK and n not in OPEN: deep[d].append(prism(sh.buffer(w), pl, *((rg[0], NOSE - .72) if rg == FR else rg)))      # backs of grille and intake only: further aft it would leave a thin shelf under the bonnet
    for d, cs in deep.items():
        if cs: cav = cav - (m3.Manifold.batch_boolean(cs, m3.OpType.Add) - iso(Gi + d + w, ax))
    if files:                                       # pockets where the chassis comes close to the skin
        T = cKDTree(chassis_points(files)); band = np.argwhere((Gi < 0) & (Gi > -4.8 / S)); D = np.full(Gi.shape, .05, np.float32)
        q = np.c_[x[band[:, 0]], y[band[:, 1]], z[band[:, 2]]]; D[tuple(band.T)] = np.clip(T.query(q, distance_upper_bound=2 / S, workers=4)[0], 0, .1) - NEAR / S
        air_ = D.copy()
        D[Gi <= -w - 1.6 * NEAR / S] = np.minimum(D[Gi <= -w - 1.6 * NEAR / S], -.001)          # the cavity side is already air
        keep = np.where((x > 2.96) & (x < 3.12), KEEP - .09, KEEP).astype(np.float32)[:, None, None] / S      # 0.94 round the two tail corners, where the outer lamps stand
        pk = pk0 = iso(np.maximum(D, Gi + keep), ax)
        for d, cs in deep.items():      # a pocket may not break into the wall behind a grille, plate or vent either
            if cs: pk = pk - (m3.Manifold.batch_boolean(cs, m3.OpType.Add) - iso(Gi + d + 1.02 / S, ax))
        cav = cav + (pk ^ (cav + pk0))
    rib = unary_union([si_band(-.02, .050, SI_BOT - .03, SI_TOP + .045), si_band(lambda z: -si_w(z) - .07, .050, SI_TOP - .020, SI_TOP + .050, 6)])      # solid rib round each intake
    cav = cav - prism(rib, "xz", .750, 1.0) - prism(rib, "xz", -1.0, -.750)
    burr = unary_union([si_band(-.03, .060, SI_BOT - .04, SI_TOP + .05), si_band(lambda z: -si_w(z) - .08, .060, SI_TOP - .040, SI_TOP + .055, 6)])       # flat inner face, no burrs
    cav = cav + ((prism(burr, "xz", .55, .750) + prism(burr, "xz", -.750, -.55)) ^ iso(Gi + 1.03 / S, ax))
    leaf = burr.intersection(sg.box(0, 0, 4, SI_TOP + .006)); cav = cav + prism(leaf, "xz", .55, .750) + prism(leaf, "xz", -.750, -.55)      # behind the slot nothing may hang
    air = sorted(cav.decompose(), key=lambda q: -q.volume()); print("closed voids dropped (trapped powder):", len(air) - 1, [round(q.volume() * S ** 3, 2) for q in air[1:]]); cav = air[0]
    out = body - cav - prism(holes(LAMP_HF), "yz", -.90, -.45) - prism(holes(LAMP_HR), "yz", 2.95, 3.6) - lamp_cones(Go, ax) - openings() - screen_cut() - prism(B2(DUCT), "yz", -.90, -.56) - prism(DIFF, "yz", 3.15, 3.6) - prism(si_slot(), "xz", .60, 1.0) - prism(si_slot(), "xz", -1.0, -.60)      # windscreen open for the camera
    added = nose_mesh(Gi, ax) + vent_slats(Gi, ax) + fend_ramps(Gi, ax) + louvres(Gi, ax)
    pads = prism(unary_union([sg.Point(PAD_F[0] / S, k * PAD_F[1] / S).buffer(2.2 / S, 32) for k in (1, -1)]), "xy", PAD_F[2] / S, .95) + prism(unary_union([sg.Point(PAD[0] / S, k * PAD[1] / S).buffer(2.9 / S, 32) for k in (1, -1)]), "xy", PAD[2] / S, .95)     # rear strike pads hang under the boot lid
    added = added + (pads ^ iso(Gi + .3 / S, ax))
    if files: added = added - iso(air_, ax)      # slats, gills and pads keep the same distance from the chassis as the pockets
    out = out + added
    if files: out = out - iso(np.maximum(air_, Gi + (KEEP - .09) / S), ax)      # last: whatever still stands closer than NEAR to the chassis goes, down to a wall of 0.94
    out = out - fins(ax)
    return out + sockets(T, Gi, ax) if files else out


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
