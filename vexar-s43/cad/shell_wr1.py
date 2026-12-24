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
R_ARCH, FLARE, WALL = .356, .040, 1.20
crv = lambda *p: PchipInterpolator(*np.array(p, float).T, extrapolate=True)


def smax(a, b, k): h = np.maximum(k - np.abs(a - b), 0) / k; return np.maximum(a, b) + h * h * k * .25
def smin(a, b, k): return -smax(-a, -b, k)


# ------------------------------------------------------------------ 1. skin, metres; x aft of the front axle, z from the ground
HOOD = crv((-1.0, .52), (-.95, .565), (-.868, .635), (-.80, .692), (-.727, .735), (-.535, .793), (-.279, .829), (0, .860), (.202, .882), (.5, .90), (2.7, .932), (2.937, .939), (3.195, .936), (3.383, .905), (3.5, .87))
DROP = crv((-.9, .035), (-.6, .110), (-.25, .078), (.2, .045), (.55, .030), (2.4, .035), (2.8, .045), (3.4, .035))
ROOF = crv((.9, 1.30), (1.045, 1.328), (1.26, 1.350), (1.588, 1.361), (1.932, 1.359), (2.251, 1.340), (2.419, 1.290), (2.628, 1.160), (2.81, 1.028), (2.937, .938), (3.2, .77))
PLAN = crv((-1, .760), (-.6, .806), (-.3, .815), (0, .822), (.6, .835), (2.0, .845), (2.6, .850), (2.8, .838), (3.0, .808), (3.3, .765), (3.5, .73))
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


# Side intakes (owner's picture, 2026-12-24), both sides, between the door and the rear arch: a ramp sinks into the panel, a leaning pod lip stands proud
# behind it and fades into the arch, one blade across, a fin below, a kick on the sill. The slot is open right through (air to the motor on the right,
# to the electronics on the left). SIDE_MAX: the pod may not make the car wider than its arches.
SI_Z, SI_RAMP, SI_DEEP, SI_OUT, SIDE_MAX = (.350, .785), .30, .052, .046, .888
si_x = lambda z: 1.830 + (z - .355) * .52                    # leaning mouth line
SI_BLADE = .572


def side_intake(x, y, z, side, body):
    u = x - si_x(z); zc, hz = (SI_Z[0] + SI_Z[1]) / 2, (SI_Z[1] - SI_Z[0]) / 2
    ramp = np.maximum(np.maximum(side - SI_DEEP * np.clip(1 + u / SI_RAMP, 0, 1) - y, u - .004), np.abs(z - zc) - hz)
    body = smax(body, -np.maximum(ramp, -u - SI_RAMP), .010)
    out = np.minimum(side + SI_OUT * np.clip(1 - u / .34, 0, 1) ** 1.2, SIDE_MAX)
    zt = SI_Z[1] + .030 + .10 * np.clip(u, 0, .4)             # top edge climbs to the rear
    pod = smax(smax(y - out, -u, .010), np.maximum(z - zt, SI_Z[0] - .030 - z), .022); pod = np.maximum(pod, np.maximum(u - .36, side - .06 - y))
    body = smin(body, pod, .012)
    lead = np.clip(1 + u / .235, 0, 1)
    bl = np.maximum(np.maximum(np.abs(z - SI_BLADE - .06 * u) - .0175, y - np.minimum(side - .012 + .036 * lead, SIDE_MAX)), np.maximum(np.maximum(-.235 - u, u - .02), side - .10 - y))
    fin = smax(smax(poly_sd(x, z, [(1.500, .296), (1.90, .308), (1.93, .368), (1.80, .368)]), y - np.minimum(side + .030, SIDE_MAX), .014), side - .06 - y, .004)
    kick = smax(smax(poly_sd(x, z, [(1.70, .186), (2.20, .186), (2.20, .345), (2.06, .318)]), y - np.minimum(.892 - (z - .20) * .20, SIDE_MAX), .014), .78 - y, .004)
    return smin(np.minimum(body, bl), np.minimum(fin, kick), .008)


def si_slot():
    """the open slot, plane (x, z): two windows, one above and one below the blade"""
    q = lambda a, b: sg.Polygon([(si_x(a) - .128, a), (si_x(a) - .006, a), (si_x(b) - .006, b), (si_x(b) - .128, b)]).buffer(-.012).buffer(.012, 8)
    return unary_union([q(SI_Z[0] + .022, SI_BLADE - .024), q(SI_BLADE + .012, SI_Z[1] - .020)])


def skin(x, y, z, extras=True, floor=True, intake=True):
    f_up = -.868 + .108 * y ** 2 + .40 * y ** 4 + np.clip(z - .55, 0, None) * .30                        # nose with lamps and grille
    f_bu = -.950 + .10 * y ** 2 + .43 * y ** 4 + np.clip(.40 - z, 0, None) * .12                         # bumper
    r_up = 3.345 - .16 * y ** 2 - .33 * y ** 4 - np.clip(z - .80, 0, None) * .35
    r_bu = 3.440 - .12 * y ** 2 - .36 * y ** 4 - np.clip(.42 - z, 0, None) * .45
    side = PLAN(x) + SECT(z); top = HOOD(x) - DROP(x) * (y / .72) ** 2.6
    zz = (z - .325) * np.where(z > .325, 1, .75); fl = lambda r, w: np.clip(1 - (r - R_ARCH) / w, 0, 1.0) ** 1.6      # blistered arches
    side = side + FLARE * np.maximum(fl(np.hypot(x, zz), .27), fl(np.hypot(x - WB_REAL, zz), .30))
    up = smax(smax(f_up - x, x - r_up, .02), y - side, .10); up = smax(up, (z - top) * .97, .075)
    bs = side + .010
    bf = smax(smax(f_bu - x, y - bs, .16), z - (.530 - .012 * np.clip(y / .8, 0, 1)), .018); bf = np.maximum(bf, x - .02)
    br = smax(smax(x - r_bu, y - bs, .16), z - .598, .018); br = np.maximum(br, 2.5 - x)
    body = np.minimum(np.minimum(up, bf), br)
    sk = smax(np.maximum(y - (.866 - np.clip(z - .20, 0, None) * .28), z - .285), np.maximum(.2 - x, x - 2.35), .01); body = np.minimum(body, sk)      # sill
    lip = smax(-.962 + .10 * y ** 2 + .38 * y ** 4 - x, y - (side + .018), .09); lip = np.maximum(smax(lip, np.abs(z - .220) - .022, .012), x + .30); body = smin(body, lip, .014)
    if floor: body = np.maximum(body, np.where(x < 0, .198, np.where(x > WB_REAL, .205 + np.clip(x - 3.05, 0, None) * .10, .185)) - z)
    zp = np.where(z > BELT, BELT + (z - BELT) / ROOF_K, z)                                                # back to the photo's height
    ws = .202 + (zp - .882) * 1.90 + (.46 + np.clip(zp - .89, 0, None) * .5) * y ** 2                      # screen
    gs = .702 - np.clip(zp - .87, -.2, None) * .40 - np.clip(zp - 1.20, 0, None) * .40 - .085 * np.clip((x - 1.7) / 1.1, 0, 1) ** 1.5 - .030 * np.clip((1.0 - x) / .8, 0, 1) ** 2
    zr = ROOF(x + .22 * y ** 2 * np.clip((x - 2.0) / .5, 0, 1)) - .034 * (y / .5) ** 2.4
    gh = smax(smax((ws - x) * .46, y - gs, .045), (zp - zr) * ROOF_K * np.where(x > 2.3, .80, .98), .055); gh = np.maximum(gh, .80 - z); body = smin(body, gh, .028)
    if not extras: return body
    if intake: body = side_intake(x, y, z, side, body)
    # bonnet scoop and roof vent: volumes that grow out of the surface, mouth cut in step 2
    sx = np.clip((x + .21) / .46, 0, 1); hw = .285 - .05 * sx
    sc = smax(z - (HOOD(x) + .054 * (1 - sx) ** .85), (y - hw) * .8, .05); sc = np.maximum(smax(sc, -.215 + .12 * y ** 2 - x, .010), x - .26); body = smin(body, np.maximum(sc, .70 - z), .024)
    vx = np.clip((x - 1.10) / .46, 0, 1); vh = low(ROOF(x)) + .050 * np.clip((x - 1.06) / .10, .85, 1) ** .5 * (1 - vx ** 1.8) - .5 * y ** 2
    rv = smax(z - vh, (y - (.172 - .06 * vx)) * .8, .05); rv = np.maximum(smax(rv, 1.085 + .8 * y ** 2 - x, .010), x - 1.56); body = smin(body, np.maximum(rv, 1.16 - z), .020)
    # wing: leaning end plates on the boot corners, one blade
    ye = .600 - (z - .935) * .38
    ep = smax(poly_sd(x, z, [(2.90, .90), (3.165, .90), (3.185, .955), (3.292, 1.135), (3.272, 1.160), (3.085, 1.156), (3.045, 1.135), (2.925, .965)]), np.abs(y - ye) - .044, .016)
    foot = smax(poly_sd(x, z, [(2.88, .86), (3.18, .86), (3.18, .930), (2.905, .945)]), np.abs(y - .600) - .050, .02)
    bl = np.maximum(np.abs(z - (1.122 + (x - 3.03) * .05 + .25 * (x - 3.03) ** 2)) - np.interp(x, [3.01, 3.05, 3.12, 3.27], [.019, .022, .023, .019]), np.maximum(np.abs(x - 3.14) - .130, y - .55))
    body = np.minimum(body, np.minimum(np.minimum(ep, foot), bl))
    # mirrors
    q = (np.abs((x - .690 - .30 * (y - .78)) / .085) ** 2.6 + np.abs((y - .795) / .090) ** 2.6 + np.abs((z - .948 - .15 * (y - .795)) / .066) ** 2.6) ** (1 / 2.6)
    mi = np.maximum((q - 1) * .066, x - (.735 + .30 * (y - .78))); ms = np.maximum(np.maximum(np.abs(x - .69) - .045, np.abs(z - .895) - .020), np.maximum(y - .80, .60 - y)); return np.minimum(body, smin(mi, ms, .02))


# ------------------------------------------------------------------ 2. detail: (name, plane, shapes, range along the normal, depth)
R = lambda P, r=.012: sg.Polygon(P).buffer(-r).buffer(r, 12)
L = lambda P, w=.0060: sg.LineString(P).buffer(w, cap_style=2, join_style=1)
B2 = lambda s: unary_union([s, sscale(s, xfact=-1, origin=(0, 0))])          # both sides, plane (y, z)
Y2 = lambda s: unary_union([s, sscale(s, yfact=-1, origin=(0, 0))])          # both sides, plane (x, y)
ring = lambda s, w=.0065: s.buffer(w).difference(s.buffer(-w))
ys = np.linspace(-.85, .85, 41)
LAMP = R([(.365, .553), (.95, .545), (.95, .640), (.388, .655)]); GRILLE = R([(-.262, .556), (.262, .556), (.318, .652), (-.318, .652)])
INTAKE = R([(-.262, .262), (.262, .262), (.330, .476), (-.330, .476)], .015); IND = R([(.565, .400), (.95, .400), (.95, .440), (.545, .446)])
DUCT = R([(.580, .382), (.95, .382), (.95, .362), (.83, .325), (.72, .287), (.63, .287)], .018); TAIL = R([(.440, .632), (.95, .632), (.95, .770), (.70, .785), (.470, .785)], .015)
PLATE = R([(-.262, .640), (.262, .640), (.262, .765), (-.262, .765)]); DIFF = R([(-.36, .10), (.36, .10), (.36, .235), (.32, .325), (-.32, .325), (-.36, .235)], .015)
spl = lambda *p: [tuple(q) for q in np.c_[np.linspace(0, 1, 25), np.linspace(0, 1, 25)] * 0 + np.c_[PchipInterpolator(np.linspace(0, 1, len(p)), np.array(p)[:, 0])(np.linspace(0, 1, 25)), PchipInterpolator(np.linspace(0, 1, len(p)), np.array(p)[:, 1])(np.linspace(0, 1, 25))]]
WIN_F = R([(1.785, .902), (.735, .902)] + spl((.735, .902), (.93, 1.070), (1.09, 1.195), (1.25, 1.252), (1.45, 1.268), (1.665, 1.268)), .014); WIN_Q = R([(2.475, .902), (1.848, .902), (1.713, 1.268)] + spl((1.713, 1.268), (1.86, 1.262), (2.02, 1.215), (2.18, 1.120), (2.32, 1.015), (2.475, .902)), .014)
SCREEN = R([(-.640, .900), (.640, .900), (.480, 1.250), (.38, 1.283), (0, 1.300), (-.38, 1.283), (-.480, 1.250)], .025); REARW = R([(-.545, .985), (.545, .985), (.40, 1.262), (0, 1.285), (-.40, 1.262)], .03)
WIN_F, WIN_Q, SCREEN, REARW = (shapely.transform(q.segmentize(.02), lambda c: np.c_[c[:, 0], low(c[:, 1])]) for q in (WIN_F, WIN_Q, SCREEN, REARW))
DOOR = [(.590, .885), (.525, .80), (.490, .55), (.500, .300), (1.800, .300), (1.840, .42), (1.910, .60), (1.900, .78), (1.835, .895)]
VENT = R([(-.33, .335), (-.12, .315), (-.02, .455), (-.21, .490)])
FR, RE = (-1.2, -.30), (3.0, 3.7)
CUTS = [("lamp", "yz", B2(ring(LAMP)), (-1.2, -.505), .010), ("lamp_end", "xy", Y2(sg.box(-.530, .6, -.518, .95)), (.545, .650), .010), ("lampdiv", "yz", B2(sg.box(.600, .55, .612, .66)), (-1.2, -.53), .010),
        ("grille", "yz", GRILLE, FR, .040), ("intake", "yz", INTAKE, FR, .060), ("cheek", "yz", B2(L([(.385, .478), (.325, .25)], .008)), FR, .011),
        ("ind", "yz", B2(ring(IND)), (-1.2, -.60), .010), ("ind_end", "xy", Y2(sg.box(-.612, .6, -.600, .95)), (.394, .449), .010), ("duct", "yz", B2(DUCT), (-1.2, -.605), .045), ("shelf", "yz", B2(sg.box(.35, .491, .95, .503)), FR, .008),
        ("tail", "yz", B2(ring(TAIL)), (2.975, 3.7), .010), ("tail_end", "xy", Y2(sg.box(2.969, .6, 2.982, .95)), (.628, .785), .010), ("taildiv", "yz", B2(sg.box(.45, .703, .95, .713)), (2.98, 3.7), .009),
        ("plate", "yz", PLATE, RE, .012), ("diff", "yz", DIFF, RE, .038), ("side_glass", "xz", unary_union([WIN_F, WIN_Q]), None, .010), ("rear_glass", "yz", REARW, (2.22, 3.0), .010), ("screen", "yz", SCREEN, (.0, 1.35), .010),
        ("door", "xz", L(DOOR), None, .010), ("crease", "xz", sg.box(.53, .514, 2.12, .525), None, .008), ("handle", "xz", ring(R([(1.60, .742), (1.755, .742), (1.755, .780), (1.60, .780)], .015), .005), None, .010),
        ("sill", "xz", sg.box(.40, .286, 2.14, .298), None, .010),
        ("bonnet", "xy", Y2(L([(-.80, .335), (-.62, .400), (-.3, .530), (.10, .640), (.36, .700)])), (.62, 1.0), .010), ("bonnet_f", "xy", L([(-.800 + .108 * y ** 2 + .3 * y ** 4, y) for y in ys if abs(y) < .345]), (.62, 1.0), .010),
        ("boot_s", "xy", Y2(L([(2.99, .515), (3.6, .515)])), (.80, 1.1), .010), ("boot_f", "xy", L([(2.99 - .10 * y ** 2, y) for y in ys if abs(y) < .52]), (.80, 1.0), .010), ("vents", "xy", Y2(VENT), (.70, 1.0), .010)]
# Owner 2026-12-24: no emphasised lines. The panel-gap, crease and divider grooves are not cut any more; the lamps, windows, openings and emblems stay.
CUTS = [c for c in CUTS if c[0] not in ("lampdiv", "cheek", "shelf", "taildiv", "door", "crease", "handle", "sill", "bonnet", "bonnet_f", "boot_s", "boot_f")]
OPEN = ("duct", "diff")               # open right through: front and rear LED light, and air for the motor
BLACK = ("grille", "intake", "duct", "diff", "vents")


# ------------------------------------------------------------------ the Apex V in the nose (owner, 2026-12-24): across grille and intake
LOGO_W, LOGO_C, MIN_BAR, MIN_GAP = 5.8 / S, (0, .369), .42 / S, .30 / S      # owner 2026-12-24: small, centred in the lower intake (was 13.6 mm across the bumper bar: too big)
LOGO_X, PLATE_X = -.942, -.914       # emblem face just behind the bumper face; it stands 0.7 mm off a dark carrier plate that is one piece with the slats




# The Apex V redrawn with clean edges over the traced artwork of brand_vec.json (which is too rough for a 5.8 mm badge); units: 1/860 of its width, y up
_V = [(22, 432), (292, 147), (312, 147), (604, 427), (482, 427), (309, 252), (165, 427)]
_VOLT = ([(150, 20), (305, 82), (430, 147), (620, 275), (725, 370), (778, 455), (782, 492), (742, 547), (665, 566), (565, 560), (430, 522)],
         [(430, 522), (512, 529), (565, 529), (625, 514), (668, 485), (680, 455), (675, 425), (642, 365), (575, 293), (480, 222), (360, 143), (240, 68), (150, 20)])
_BLUE = ([(502, 164), (560, 180), (660, 243), (812, 362), (860, 420), (880, 475), (878, 510), (835, 556), (768, 571)],
         [(768, 571), (802, 520), (808, 485), (797, 437), (745, 362), (670, 293), (540, 192), (502, 164)])


def logo():
    """The emblem, plane (y, z), for printing: tails never thinner than MIN_BAR, gaps never under MIN_GAP. Seen from the front of the car y runs to
    the LEFT, so the artwork is mirrored here to read correctly."""
    from scipy.interpolate import CubicSpline
    k = LOGO_W / 860; tr = lambda q: np.c_[-(np.asarray(q, float)[:, 0] - 450) * k + LOGO_C[0], (np.asarray(q, float)[:, 1] - 296) * k + LOGO_C[1]]
    def arc(q):
        q = tr(q); s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(q, axis=0), axis=1) ** .5)]; return CubicSpline(s, q)(np.linspace(0, s[-1], 60))
    def sw(two):
        a, b = map(arc, two); mid = sg.LineString((a + b[::-1]) / 2).buffer(MIN_BAR / 2, 12); return unary_union([sg.Polygon(np.r_[a, b[1:-1]]).buffer(0), mid]).buffer(.06 / S).buffer(-.06 / S)
    volt = sw(_VOLT); big = lambda p: max(getattr(p, "geoms", [p]), key=lambda q: q.area)
    return {"v": big(sg.Polygon(tr(_V)).difference(volt.buffer(MIN_GAP))), "volt": volt, "blue": big(sw(tuple([(x + 26, y - 14) for x, y in q] for q in _BLUE)).difference(volt.buffer(MIN_GAP)).buffer(-.15 / S).buffer(.15 / S, 12))}


# Rear emblem (owner 2026-12-24): the same mark as a relief on the boot lid's rear edge, above the plate recess. It follows the skin, REAR_H proud.
REAR_H, REAR_C, REAR_UP, REAR_N = .45 / S, np.array([3.272, 0, .900]), np.array([-.763, 0, .646]), np.array([.646, 0, .763])


def rear_art():
    """(y, up) polygons, mirrored against the front one: seen from behind y runs to the right."""
    from shapely.affinity import affine_transform
    return affine_transform(unary_union(list(logo().values())), [-1, 0, 0, 1, 0, -LOGO_C[1]])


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
    s = h / S; x = np.arange(-1.02, 3.50, s); n = int(np.ceil(.95 / s)); y = (np.arange(-n, n) + .5) * s; z = np.arange(.15, 1.44, s); return x, y, z


def sample(ax, extras=True, floor=True, intake=True):
    x, y, z = ax; h = len(y) // 2; F = np.concatenate([skin(x[a:a + 60, None, None], y[None, h:, None], z[None, None, :], extras, floor, intake).astype(np.float32) for a in range(0, len(x), 60)]); return np.concatenate([F[:, ::-1], F], 1)


def outer(ax):
    F = sample(ax); G = F / np.clip(np.sqrt(sum(g ** 2 for g in np.gradient(F, ax[0][1] - ax[0][0]))), .6, 1.6)      # about a true distance near the skin
    body = iso(F, ax)
    arch = []                                                  # wheel openings: round top, straight sides down, open inside
    for cx in (0, WB_REAL):
        s = unary_union([sg.Point(cx, .325).buffer(R_ARCH, 64), sg.box(cx - R_ARCH, 0, cx + R_ARCH, .325)])
        arch += [prism(s, "xz", .50, 1.0), prism(s, "xz", -1.0, -.50)]
    body = body - m3.Manifold.batch_boolean(arch, m3.OpType.Add)
    inner, cut = {}, {}
    for n, pl, sh, rg, d in CUTS:
        c = prism(sh, pl, *rg) if rg else prism(sh, pl, .40, 1.0) + prism(sh, pl, -1.0, -.40)
        cut.setdefault(d, []).append(c)
    for d, cs in cut.items(): body = body - (m3.Manifold.batch_boolean(cs, m3.OpType.Add) - iso(G + d, ax))
    # mouths of the scoop and the roof vent
    body = body - prism(R([(-.216, .843), (.216, .843), (.208, .873), (-.208, .873)], .010), "yz", -.30, -.165) - prism(R([(-.112, ROOF_MOUTH[0]), (.112, ROOF_MOUTH[0]), (.100, ROOF_MOUTH[1]), (-.100, ROOF_MOUTH[1])], .011), "yz", 1.0, 1.125)
    body = body - prism(si_slot(), "xz", .60, 1.0) - prism(si_slot(), "xz", -1.0, -.60)
    # slats
    sl = []
    for zc, w, x0 in [(z, .30, -.838) for z in (.605,)] + [(z, .315, -.918) for z in (.316, .369, .422)]:
        sl.append(prism(sg.Polygon([(x0 + .10 * y * y, y) for y in np.linspace(-w, w, 21)] + [(x0 + .055 + .10 * y * y, y) for y in np.linspace(w, -w, 21)]), "xy", zc - .0172, zc + .0172))
    body = body + (m3.Manifold.batch_boolean(sl, m3.OpType.Add) ^ (prism(GRILLE.buffer(.004), "yz", *FR) + prism(INTAKE.buffer(.004), "yz", *FR)))
    # the emblem: solid bars standing on the carrier plate, one piece with the slats
    body = body + prism(badge(), "yz", PLATE_X, -.835) + prism(unary_union(list(logo().values())), "yz", LOGO_X, -.850)
    body = body + (iso(G - REAR_H, ax) ^ rear_prism())
    return body, F, G


def classify(c):
    """colour group of points on the skin: 0 white, 1 glass, 2 lamp lens, 3 dark opening, 5 emblem"""
    import shapely
    g = np.zeros(len(c), int); uv = dict(yz=c[:, [1, 2]], xz=c[:, [0, 2]], xy=c[:, [0, 1]]); lens = dict(lamp=(LAMP, (-1.2, -.53)), ind=(IND, (-1.2, -.612)), tail=(TAIL, (2.98, 3.7)))
    for n, pl, sh, rg, d in CUTS:
        w = c[:, dict(yz=0, xz=1, xy=2)[pl]]; m = shapely.contains_xy(sh.buffer(.0004), *uv[pl].T) & ((w > rg[0] - .001) & (w < rg[1] + .001) if rg else np.abs(w) > .40)
        g[m] = 1 if "glass" in n or n == "screen" else 3 if n in BLACK else 4
    for n, (sh, rg) in lens.items(): m = shapely.contains_xy(B2(sh.buffer(-.0066)), *uv["yz"].T) & (c[:, 0] > rg[0]) & (c[:, 0] < rg[1]) & (g != 4); g[m] = 2
    m = shapely.contains_xy(badge().buffer(.0004), *uv["yz"].T) & (c[:, 0] < -.834) & (c[:, 0] > PLATE_X - .0006); g[m] = 3
    m = shapely.contains_xy(unary_union(list(logo().values())).buffer(.0003), *uv["yz"].T) & (c[:, 0] < PLATE_X - .0004); g[m] = 5
    m = shapely.contains_xy(si_slot().buffer(.0004), *uv["xz"].T) & (np.abs(c[:, 1]) > .55); g[m] = 3
    d = c - REAR_C; uv2 = np.c_[c[:, 1], d @ REAR_UP]; n_ = np.abs(d @ REAR_N) < .08; art = rear_art()
    m = n_ & shapely.contains_xy(art, *uv2.T); g[m] = 5
    m = (np.abs(c[:, 1]) < .2162) & (c[:, 0] > -.23) & (c[:, 0] < -.163) & (c[:, 2] > .8428) & (c[:, 2] < .8732); m |= (np.abs(c[:, 1]) < .1122) & (c[:, 0] > 1.06) & (c[:, 0] < 1.127) & (c[:, 2] > ROOF_MOUTH[0] - .0002) & (c[:, 2] < ROOF_MOUTH[1] + .0002); g[m] = 3; g[g == 4] = 0      # the grooves around the lamps take the body colour
    return g


def to_stl(t):                                      # metres -> shell frame of s43v2.body_mesh()
    v = t.vertices * S; t = t.copy(); t.vertices = np.c_[-v[:, 1], v[:, 0] + YF_STL, v[:, 2] - BODY_DZ]; return t


# ------------------------------------------------------------------ 3. inside
PAD = (70.0, 14.0, 18.6)                          # rear magnets: x, y, pad face z (chassis frame, mm)
NEAR, KEEP = .43, .86                               # mm: air around the chassis, least wall left by a pocket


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
    deep = {.010: [], .040: [], .060: []}
    for n, pl, sh, rg, d in CUTS:
        if n in BLACK and n not in OPEN: deep[d].append(prism(sh.buffer(w), pl, *rg))
    for d, cs in deep.items():
        if cs: cav = cav - (m3.Manifold.batch_boolean(cs, m3.OpType.Add) - iso(Gi + d + w, ax))
    cav = cav - prism(sg.box(-.216, .843, .216, .873).buffer(w), "yz", -.32, -.165 + w) - prism(sg.box(-.112, ROOF_MOUTH[0], .112, ROOF_MOUTH[1]).buffer(w), "yz", 1.0, 1.125 + w)
    if files:                                       # pockets where the chassis comes close to the skin
        T = cKDTree(chassis_points(files)); band = np.argwhere((Gi < 0) & (Gi > -w - 1.6 * NEAR / S)); D = np.full(Gi.shape, .05, np.float32)
        q = np.c_[x[band[:, 0]], y[band[:, 1]], z[band[:, 2]]]; D[tuple(band.T)] = np.clip(T.query(q, distance_upper_bound=2 / S, workers=4)[0], 0, .1) - NEAR / S
        D[Gi <= -w - 1.6 * NEAR / S] = np.minimum(D[Gi <= -w - 1.6 * NEAR / S], -.001)          # the cavity side is already air
        pk = pk0 = iso(np.maximum(D, Gi + KEEP / S), ax)
        for d, cs in deep.items():      # a pocket may not break into the wall behind a grille, plate or vent either
            if cs: pk = pk - (m3.Manifold.batch_boolean(cs, m3.OpType.Add) - iso(Gi + d + .70 / S, ax))
        cav = cav + (pk ^ (cav + pk0))
    out = body - cav - screen_cut() - prism(B2(DUCT), "yz", -.90, -.56) - prism(DIFF, "yz", 3.15, 3.6) - prism(si_slot(), "xz", .60, 1.0) - prism(si_slot(), "xz", -1.0, -.60)      # windscreen open for the camera
    pads = prism(unary_union([sg.Point(PAD[0] / S, k * PAD[1] / S).buffer(2.9 / S, 32) for k in (1, -1)]), "xy", PAD[2] / S, .95)     # rear strike pads hang under the boot lid
    return out + (pads ^ iso(Gi + .3 / S, ax))


if __name__ == "__main__":
    ax = grid(float(sys.argv[1]) if len(sys.argv) > 1 else .16); body, F, G = outer(ax)
    if not os.environ.get("OUTER"): body = hollow(body, G, ax, sys.argv[2:])
    parts = sorted(body.decompose(), key=lambda q: -abs(q.volume())); print("pieces", len(parts), "dropped mm3", round(sum(q.volume() for q in parts[1:]) * S ** 3, 3))
    out = os.environ.get("OUT", os.path.join(HERE, "ref", "WR1.stl"))
    for eps in (.008, .006, .004, .002, .001, 0):                       # lighter mesh, but only one that is still closed after the STL round trip
        t = tri(parts[0].simplify(eps / S) if eps else parts[0]); (t if os.environ.get("OUTER") else to_stl(t)).export(out); q = trimesh.load(out)
        if q.is_watertight: break
    print(len(q.faces), "faces, simplified", eps, "mm", (t.extents * S).round(2), "watertight", q.is_watertight, "%.1f g PA12" % (t.volume * S ** 3 * 1.01e-3))
