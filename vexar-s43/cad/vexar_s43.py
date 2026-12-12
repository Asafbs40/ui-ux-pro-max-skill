"""
VEXAR S-43 - 1:43 spec racing chassis for the VEXAR league (no gyro), CadQuery.

Grown from the D-43 platform. What is new:
  * Variable wheelbase 58-66 mm in 2 mm steps: the whole rear pod (gearbox, motor,
    side plates, bridge, rear axle and wheels) slides on a tongue of the main
    plate and locks with a carbon clamp through staggered indexed holes, so one
    chassis fits many 1:43 body shells. League cars run one sealed setting.
  * Magnetic body mounts, no posts: 4 CNC towers with Ø3x1.5 neodymium magnets,
    2 on the bumper, 2 on the rear bridge (they ride on the pod, so they stay
    matched to the body's rear axle). Height set with 0.5 mm shims.
  * FPV camera in a CNC housing at driver-eye height, on a height-adjustable mast.
  * External Wi-Fi antenna on a POM mast above the carbon and aluminium, which
    would otherwise shield it (latency rule: a weak link means retries = jitter).
  * Rubber grip tyres; no gyro; XIAO ESP32S3 Sense controller envelope.
  * Brand work: VEXAR mark on the camera housing and shock tower, wordmark on the
    deck and side plates, titanium build plaque with the chassis number, engraved
    wheelbase scale on the tongue.

Coordinate system (mm): X longitudinal, 0 at the front axle, + toward the rear;
Y lateral, + = left; Z vertical, 0 on the ground.

Run:  python vexar_s43.py [output_dir] [wheelbase]
"""
import json
import math
import os
import sys

import cadquery as cq
from cadquery import Vector

SCALE = 43
WB_RANGE = (58.0, 66.0)
WB_STEP = 2.0
WB_NOMINAL = 62.0
P = dict(
    front_track=35.0, rear_track=36.0,
    tyre_d=15.0, front_tyre_w=6.5, rear_tyre_w=7.0,
    rim_d=11.0, rim_wall=0.7,
    axle_z=7.5,
    plate_z=2.5, plate_t=1.5,       # 7075-T6 main plate and pod plate
    deck_z=12.6, deck_t=1.2,        # carbon upper deck (raised for a taller battery)
    kingpin_y=15.5, lower_ball_z=4.9, upper_ball_z=10.7,
    steer_max=30.0,                 # swept clean at ±30 (arm/rim touch from 31)
    motor_d=8.5, motor_l=20.0,      # 8520 coreless
    module=0.3,
    z_pinion=8, z_idler_big=26, z_idler_small=10, z_spur=28,
    tongue_half=5.0, slot_half=5.1, clamp_t=1.0,
)
AZ = P["axle_z"]
PZ0, PZ1 = P["plate_z"], P["plate_z"] + P["plate_t"]
DZ0, DZ1 = P["deck_z"], P["deck_z"] + P["deck_t"]
KP = P["kingpin_y"]
M = P["module"]
CD2 = M * (P["z_idler_small"] + P["z_spur"]) / 2
CD1 = M * (P["z_pinion"] + P["z_idler_big"]) / 2
RATIO = (P["z_idler_big"] / P["z_pinion"]) * (P["z_spur"] / P["z_idler_small"])
PLANE_B = (7.0, 8.2)
PLANE_A = (8.3, 9.5)
MOTOR_Y = (-13.6, 6.4)

WB = WB_NOMINAL
IDLER = MOTOR = None


def set_wheelbase(wb):
    """Every rear-pod part is drawn relative to WB; call before build()."""
    global WB, IDLER, MOTOR
    lo, hi = WB_RANGE
    if not (lo <= wb <= hi) or abs((wb - lo) / WB_STEP - round((wb - lo) / WB_STEP)) > 1e-6:
        raise ValueError(f"wheelbase must be {lo}-{hi} in {WB_STEP} mm steps")
    WB = wb
    IDLER = (WB - CD2 / math.sqrt(2), AZ + CD2 / math.sqrt(2))
    MOTOR = (IDLER[0] - CD1 / math.sqrt(2), IDLER[1] + CD1 / math.sqrt(2))


set_wheelbase(WB_NOMINAL)

# tongue indexed holes: staggered rows so 2 mm steps keep a thick web
TONGUE_HOLES = [(x, 2.5 if ((x - 44) // 2) % 2 == 0 else -2.5) for x in range(44, 57, 2)]
TONGUE_END = 58.5
POD_FRONT = -17.0           # pod plate front edge, relative to the rear axle
CLAMP_RX = (-17.0, -10.6)   # carbon wheelbase lock, relative to the rear axle

ELEC = {  # fit-check envelopes: verify against the parts you buy
    "servo": dict(x=7.4, l=14.0, w=18.0, h=7.0, z=PZ1, colour="#1f2328",
                  label="Micro linear servo 1.7-2 g, 1S, proportional (18x14x7 envelope)"),
    "battery": dict(x=21.8, l=24.0, w=17.0, h=7.0, z=PZ1 + 1.3, colour="#b9bec6",
                    label="LiPo 1S ~250 mAh (24x17x7 envelope, verify)"),
}


# ------------------------------------------------------------------ helpers
def box(x0, x1, y0, y1, z0, z1):
    return (cq.Workplane("XY").box(x1 - x0, y1 - y0, z1 - z0, centered=False)
            .translate((x0, y0, z0)))


def cyl_y(d, y0, y1, x, z):
    return (cq.Workplane("XZ").circle(d / 2).extrude(-(y1 - y0))
            .translate((x, y0, z)))


def cyl_z(d, z0, z1, x, y):
    return cq.Workplane("XY").circle(d / 2).extrude(z1 - z0).translate((x, y, z0))


def cyl_x(d, x0, x1, y, z):
    return (cq.Workplane("YZ").circle(d / 2).extrude(x1 - x0)
            .translate((x0, y, z)))


def rod(p0, p1, d):
    a, b = Vector(*p0), Vector(*p1)
    s = cq.Solid.makeCylinder(d / 2, (b - a).Length, a, (b - a).normalized())
    return cq.Workplane("XY").add(s)


def poly_plate(pts, z0, z1):
    return (cq.Workplane("XY").polyline(pts).close().extrude(z1 - z0)
            .translate((0, 0, z0)))


def mirror_y(pts):
    return [(x, y) for x, y in pts] + [(x, -y) for x, y in reversed(pts)]


def fy(pts, side):
    return [(x, side * y) for x, y in pts]


def union_all(items):
    out = None
    for it in items:
        out = it if out is None else out.union(it)
    return out


# ---------------------------------------------------------------- branding
def face_plane(origin, x_dir, normal):
    return cq.Workplane(cq.Plane(origin=origin, xDir=x_dir, normal=normal))


def mark_pts(h):
    """VEXAR mark: a V of two tapered blades with a split apex (speed cut)."""
    w = h * 1.05
    left = [(-w / 2, h / 2), (-w / 2 + h * 0.26, h / 2), (-h * 0.03, -h * 0.12), (-h * 0.09, -h / 2)]
    right = [(w / 2, h / 2), (w / 2 - h * 0.26, h / 2), (h * 0.03, -h * 0.12), (h * 0.09, -h / 2)]
    return [left[0], left[1], left[2], left[3]], [right[0], right[3], right[2], right[1]]


def mark_solid(origin, x_dir, normal, h, depth):
    """Mark cut `depth` into a face. Returns the inlay solid (same volume as the cut)."""
    out = None
    for pts in mark_pts(h):
        s = face_plane(origin, x_dir, normal).polyline(pts).close().extrude(-depth)
        out = s if out is None else out.union(s)
    return out


def text_solid(txt, origin, x_dir, normal, h, depth, bold=True):
    return face_plane(origin, x_dir, normal).text(
        txt, h, -depth, kind="bold" if bold else "regular", halign="center", valign="center")


# -------------------------------------------------------------- main plate
PLATE_HALF = [
    (-9.5, 4.5), (-9.5, 6.0), (-6.5, 8.6), (-3.5, 8.6), (-1.0, 6.0), (4.0, 6.0),
    (7.5, 9.2), (16.0, 9.2), (18.0, 11.5), (38.0, 11.5), (40.5, 9.0),
    (40.5, P["tongue_half"]), (TONGUE_END - 1.0, P["tongue_half"]),
    (TONGUE_END, P["tongue_half"] - 1.0),
]
STANDOFFS = [(18.0, 10.3), (18.0, -10.3), (38.0, 10.3), (38.0, -10.3)]
SCREWS_FRONT = [(-8.0, 3.5), (-8.0, -3.5), (-2.5, 3.0), (-2.5, -3.0), (2.5, 3.0), (2.5, -3.0)]


def wheelbase_scale():
    """Engraved ticks + numbers on the tongue: the pod front edge reads the wheelbase."""
    cuts = []
    for i, wb in enumerate(range(int(WB_RANGE[0]), int(WB_RANGE[1]) + 1, int(WB_STEP))):
        x = wb + POD_FRONT
        long_tick = wb in (58, 62, 66)
        cuts.append(box(x - 0.12, x + 0.12, -4.6, -4.6 + (1.3 if long_tick else 0.8), PZ1 - 0.15, PZ1 + 0.01))
        if long_tick:
            cuts.append(text_solid(str(wb), (x, -2.6, PZ1), (0, 1, 0), (0, 0, 1), 0.95, 0.15))
    return union_all(cuts)


def main_plate():
    plate = poly_plate(mirror_y(PLATE_HALF), PZ0, PZ1)
    plate = plate.edges("|Z").fillet(0.6)
    for (x0, x1) in [(24.0, 31.0), (33.0, 39.0)]:              # battery bay pockets
        plate = plate.cut(cq.Workplane("XY").center((x0 + x1) / 2, 0)
                          .slot2D(x1 - x0, 5.5, 0).extrude(5).translate((0, 0, PZ0 - 1)))
    for y in (7.4, -7.4):
        plate = plate.cut(cq.Workplane("XY").center(31.0, y).slot2D(13.0, 2.2, 0)
                          .extrude(5).translate((0, 0, PZ0 - 1)))
    for (x, y) in [(10.0, 0.0), (14.0, 4.5), (14.0, -4.5)]:
        plate = plate.cut(cyl_z(3.0, PZ0 - 1, PZ1 + 1, x, y))
    for x, y in SCREWS_FRONT + STANDOFFS + TONGUE_HOLES:
        plate = plate.cut(cyl_z(1.5, PZ0 - 1, PZ1 + 1, x, y))
    plate = plate.cut(wheelbase_scale())
    return plate


# ------------------------------------------------------------- front end (D-43)
TOWER_X = (-6.2, -5.0)
PIN_Y = 5.9


def front_bulkhead():
    bh = box(-5.0, 4.0, -5.0, 5.0, PZ1, 12.5)
    bh = bh.edges("|X").fillet(1.0)
    bh = bh.cut(box(-3.5, 2.5, -3.5, 3.5, PZ1 + 1.5, 11.0))
    bh = bh.union(box(-5.0, 4.0, -3.5, 3.5, PZ1, PZ1 + 1.5))
    for side in (1, -1):
        y0, y1 = sorted((side * 4.6, side * 7.2))
        bh = bh.union(box(4.2, 5.4, y0, y1, PZ1, PZ1 + 1.8))
        bh = bh.union(box(4.2, 5.4, y0, y1, 10.0, 11.6))
        bh = bh.union(box(4.0, 4.2, *sorted((side * 4.6, side * 5.0)), PZ1, 11.6))
    for side in (1, -1):
        for z in (P["lower_ball_z"], P["upper_ball_z"]):
            bh = bh.cut(cyl_x(1.0, -8, 7, side * PIN_Y, z))
    return bh


TOWER_MARK = dict(origin=(TOWER_X[0], 0.0, 8.0), x_dir=(0, -1, 0), normal=(-1, 0, 0), h=4.2, depth=0.3)


def shock_tower():
    pts = [(-8.6, PZ1), (8.6, PZ1), (8.6, 12.0), (7.6, 16.6), (-7.6, 16.6), (-8.6, 12.0)]
    t = (cq.Workplane("YZ").polyline(pts).close().extrude(TOWER_X[1] - TOWER_X[0])
         .translate((TOWER_X[0], 0, 0)))
    t = t.cut(cq.Workplane("YZ").center(0, 13.6).slot2D(7.0, 2.4, 0)
              .extrude(5).translate((TOWER_X[0] - 1, 0, 0)))
    for side in (1, -1):
        for z in (P["lower_ball_z"], P["upper_ball_z"]):
            t = t.cut(cyl_x(1.0, -8, 0, side * PIN_Y, z))
        t = t.cut(cyl_x(1.2, -8, 0, side * 6.6, 15.0))
    return t.cut(mark_solid(**TOWER_MARK))


def lower_arm(side):
    pts = [(-4.0, 5.2), (4.0, 5.2), (3.6, 9.0), (0.7, 15.6), (-0.7, 15.6), (-3.6, 11.5)]
    z0 = P["lower_ball_z"] - 0.5
    a = poly_plate(fy(pts, side), z0, z0 + 1.0)
    a = a.cut(poly_plate(fy([(-2.2, 7.0), (2.2, 7.0), (0.3, 11.5), (-1.4, 10.6)], side),
                         z0 - 1, z0 + 2))
    a = a.union(cyl_z(2.2, z0, z0 + 1.8, -3.2, side * 10.5))
    a = a.cut(cyl_x(1.0, -6, 6, side * PIN_Y, P["lower_ball_z"]))
    a = a.cut(cyl_z(1.0, z0 - 1, z0 + 3, 0.0, side * KP))
    return a


def upper_arm(side):
    pts = [(-2.0, 5.2), (2.0, 5.2), (0.7, 15.6), (-0.7, 15.6)]
    z0 = P["upper_ball_z"] - 0.5
    a = poly_plate(fy(pts, side), z0, z0 + 1.0)
    a = a.cut(cyl_x(1.0, -6, 6, side * PIN_Y, P["upper_ball_z"]))
    a = a.cut(cyl_z(1.0, z0 - 1, z0 + 2, 0.0, side * KP))
    return a


ARM_END = (6.4, 12.4)


def knuckle(side):
    y = side * KP
    k = box(-1.3, 1.3, min(y - side * 0.6, y + side * 0.9), max(y - side * 0.6, y + side * 0.9),
            5.5, 10.1)
    k = k.edges("|Y").fillet(0.5)
    arm = poly_plate(fy([(0.3, 15.8), (1.3, 15.8), (6.9, 12.9), (6.9, 11.9),
                         (5.9, 11.9), (0.3, 14.9)], side), 6.0, 7.0)
    stub_end = side * (P["front_track"] / 2 + P["front_tyre_w"] / 2 - 0.7)
    stub = cyl_y(2.0, min(y, stub_end), max(y, stub_end), 0.0, AZ)
    k = k.union(arm).union(stub)
    return k.cut(cyl_z(1.0, 4, 12, 0.0, y))


def kingpins():
    return union_all(cyl_z(1.0, P["lower_ball_z"] - 0.5, P["upper_ball_z"] + 0.5, 0.0, s * KP)
                     for s in (1, -1))


def hinge_pins():
    return union_all(cyl_x(1.0, TOWER_X[0], 5.4, s * PIN_Y, z)
                     for s in (1, -1) for z in (P["lower_ball_z"], P["upper_ball_z"]))


def shocks():
    bodies, springs = None, None
    for side in (1, -1):
        lo = (-3.2, side * 10.5, P["lower_ball_z"] + 1.4)
        hi = (-3.2, side * 6.6, 15.0)
        d = Vector(*hi) - Vector(*lo)
        L = d.Length
        u = d.normalized()
        pt = lambda t: (lo[0] + u.x * t, lo[1] + u.y * t, lo[2] + u.z * t)  # noqa: E731
        body = rod(pt(0), pt(L * 0.55), 1.0).union(rod(pt(L * 0.45), pt(L), 1.6))
        body = body.union(rod(pt(L - 0.9), pt(L), 2.2))
        spring = rod(pt(L * 0.12), pt(L * 0.78), 2.4).cut(rod(pt(L * 0.1), pt(L * 0.8), 1.7))
        stud = rod(hi, (TOWER_X[1], hi[1], hi[2]), 1.0)
        bodies = body.union(stud) if bodies is None else bodies.union(body).union(stud)
        springs = spring if springs is None else springs.union(spring)
    return bodies, springs


def steering_rack():
    return box(5.9, 6.9, -8.6, 8.6, 6.3, 7.1).union(box(6.9, 7.4, -1.0, 1.0, 6.3, 7.1))


TIE_Z = 7.9


def tie_rods():
    out = None
    for side in (1, -1):
        r = rod((ARM_END[0], side * 8.0, TIE_Z), (ARM_END[0], side * ARM_END[1], TIE_Z), 0.9)
        for yy in (8.0, ARM_END[1]):
            r = r.union(cq.Workplane("XY").sphere(0.8).translate((ARM_END[0], side * yy, TIE_Z)))
        out = r if out is None else out.union(r)
    return out


def front_bumper():
    pts = [(-11.5, -8.5), (-7.0, -8.5), (-7.0, 8.5), (-11.5, 8.5)]
    b = poly_plate(pts, PZ1, PZ1 + 2.6).edges("|Z").fillet(1.2)
    b = b.union(box(-11.5, -9.6, -7.5, 7.5, PZ0 + 0.5, PZ1))
    for y in (3.5, -3.5):
        b = b.cut(cyl_z(1.5, PZ0, PZ1 + 3, -8.0, y))
    for y in MAG_FRONT_Y:
        b = b.cut(cyl_z(1.5, PZ0, PZ1 + 3, MAG_FRONT_X, y))           # magnet-tower screw
    return b


def led_front():
    pcb = box(-12.1, -11.5, -6.0, 6.0, PZ1 + 0.2, PZ1 + 2.4)
    leds = union_all(box(-12.4, -12.1, y - 0.8, y + 0.8, PZ1 + 0.8, PZ1 + 1.8) for y in (4.2, -4.2))
    return pcb, leds


# ------------------------------------------------------- magnetic body mounts
MAG_D, MAG_T = 3.0, 1.5                 # N52 neodymium disc, Ø3 x 1.5 (verify pull force)
TOWER_D = 3.8
MAG_FRONT_X, MAG_FRONT_Y = -9.8, (6.5, -6.5)
MAG_FRONT_Z = (PZ1 + 2.6, 14.0)         # bumper top -> below the FPV line of sight
MAG_REAR_RX, MAG_REAR_Y = 4.6, (6.2, -6.2)
MAG_REAR_Z = (19.8, 24.0)               # rear bridge top


def mag_tower(x, y, z0, z1):
    """CNC 7075 tower: flange, knurled collar, magnet pocket, self-centring cone top."""
    t = cyl_z(TOWER_D + 0.4, z0, z0 + 0.6, x, y)
    t = t.union(cyl_z(TOWER_D, z0, z1, x, y).faces(">Z").edges().chamfer(0.45))
    for i in range(12):                                         # knurled collar
        a = math.radians(i * 30)
        cx, cy = x + (TOWER_D / 2) * math.cos(a), y + (TOWER_D / 2) * math.sin(a)
        t = t.cut(cyl_z(0.3, z1 - 2.4, z1 - 0.9, cx, cy))
    t = t.cut(cyl_z(MAG_D + 0.05, z1 - MAG_T - 0.05, z1 + 1, x, y))  # magnet pocket
    return t.cut(cyl_z(1.0, z0 - 1, z0 + 3, x, y))               # M1.4 thread from below


def magnet(x, y, z1):
    return cyl_z(MAG_D, z1 - MAG_T - 0.05, z1 - 0.05, x, y)


def mounts_front():
    return union_all(mag_tower(MAG_FRONT_X, y, *MAG_FRONT_Z) for y in MAG_FRONT_Y)


def mounts_rear():
    return union_all(mag_tower(WB + MAG_REAR_RX, y, *MAG_REAR_Z) for y in MAG_REAR_Y)


def magnets_front():
    return union_all(magnet(MAG_FRONT_X, y, MAG_FRONT_Z[1]) for y in MAG_FRONT_Y)


def magnets_rear():
    return union_all(magnet(WB + MAG_REAR_RX, y, MAG_REAR_Z[1]) for y in MAG_REAR_Y)


# ------------------------------------------------------------- rear pod
def pod_plate():
    half = [(POD_FRONT, 9.0), (POD_FRONT + 1.5, 11.6), (6.0, 11.6), (7.5, 9.0), (7.5, 0.0)]
    pts = [(WB + x, y) for x, y in half]
    pl = poly_plate(pts + [(x, -y) for x, y in reversed(pts)][1:], PZ0, PZ1)
    pl = pl.edges("|Z").fillet(0.6)
    pl = pl.cut(box(WB + POD_FRONT - 1, WB + 1.0, -P["slot_half"], P["slot_half"], PZ0 - 1, PZ1 + 1))
    pl = pl.cut(box(WB - 5.4, WB + 5.4, 6.2, 10.4, PZ0 - 1, PZ1 + 1))    # spur window
    for x, y in POD_SCREWS:
        pl = pl.cut(cyl_z(1.5, PZ0 - 1, PZ1 + 1, WB + x, y))
    for x, y in CLAMP_SCREWS_POD:
        pl = pl.cut(cyl_z(1.5, PZ0 - 1, PZ1 + 1, WB + x, y))
    return pl


POD_SCREWS = [(-11.0, 10.8), (-11.0, -10.8), (4.5, 10.8), (4.5, -10.8)]
CLAMP_SCREWS_POD = [(-16.0, 7.6), (-16.0, -7.6), (-11.6, 7.6), (-11.6, -7.6)]
CLAMP_SCREWS_TONGUE = [(rx, y) for rx in (-14.0, -12.0) for y in (2.5, -2.5)]


def wb_clamp():
    """Carbon splice plate: locks pod to tongue at one indexed wheelbase."""
    x0, x1 = WB + CLAMP_RX[0], WB + CLAMP_RX[1]
    c = box(x0, x1, -9.0, 9.0, PZ1, PZ1 + P["clamp_t"]).edges("|Z").fillet(1.0)
    top = PZ1 + P["clamp_t"]
    for x, y in CLAMP_SCREWS_POD + CLAMP_SCREWS_TONGUE:
        c = c.cut(cyl_z(1.5, PZ1 - 1, PZ1 + 2, WB + x, y))
        c = c.cut(cyl_z(2.4, top - 0.6, top + 1, WB + x, y))       # counterbore: flush heads
    return c.cut(clamp_mark())


def clamp_mark():
    return text_solid("WB", (WB - 13.0, 5.6, PZ1 + P["clamp_t"]), (1, 0, 0), (0, 0, 1), 1.3, 0.2)


def gear_case():
    y0, y1 = MOTOR_Y[1], 10.2
    outer = box(WB - 10.0, WB + 6.0, y0, y1, PZ1, 18.4).edges("|Y").fillet(1.2)
    outer = outer.union(box(WB - 5.0, WB + 5.0, y0 + 0.2, y1 - 0.2, PZ0 + 0.1, PZ1 + 0.1))
    inner = box(WB - 9.5, WB + 5.5, y0 + 0.5, y1 + 1, PZ1 + 0.4, 17.9).union(
        box(WB - 4.6, WB + 4.6, y0 + 0.6, y1 + 1, PZ0 + 0.5, PZ1 + 1))
    case = outer.cut(inner)
    case = case.cut(cyl_y(2.4, y0 - 1, y1, WB, AZ))
    case = case.cut(cyl_y(1.6, y0 - 1, y1, *IDLER))
    return case.cut(cyl_y(2.0, y0 - 1, y1, *MOTOR))


SIDE_TEXT = {  # outer-face engravings
    1: dict(txt="VEXAR", rx=-6.0, z=17.6, h=1.9),
    -1: dict(txt="S-43", rx=1.6, z=17.7, h=1.6),
}


def side_text(side):
    s = SIDE_TEXT[side]
    y = 11.4 if side > 0 else -11.4
    x_dir = (-1, 0, 0) if side > 0 else (1, 0, 0)
    return text_solid(s["txt"], (WB + s["rx"], y, s["z"]), x_dir, (0, side, 0), s["h"], 0.2)


def side_plates():
    out = None
    for side in (1, -1):
        y0, y1 = (10.2, 11.4) if side > 0 else (-11.4, -10.2)
        pts = [(WB - 12.5, PZ1), (WB + 6.0, PZ1), (WB + 6.0, 19.8), (WB - 2.0, 19.8),
               (WB - 4.5, 21.0), (WB - 11.5, 21.0), (WB - 12.5, 19.0)]
        pl = (cq.Workplane("XZ").polyline(pts).close().extrude(-(y1 - y0))
              .translate((0, y0, 0)))
        pl = pl.cut(cyl_y(5.0, y0 - 1, y1 + 1, WB, AZ))
        if side < 0:
            pl = pl.cut(cyl_y(P["motor_d"], y0 - 1, y1 + 1, *MOTOR))
            pl = pl.cut(box(MOTOR[0] - 0.3, MOTOR[0] + 0.3, y0 - 1, y1 + 1, 19.0, 22))
        else:
            pl = pl.cut(cyl_y(4.0, y0 - 1, y1 + 1, *IDLER))
        pl = pl.cut(cyl_y(3.2, y0 - 1, y1 + 1, WB + 2.5, 14.5))
        pl = pl.cut(side_text(side))
        out = pl if out is None else out.union(pl)
    return out


def rear_bridge():
    br = box(WB - 2.0, WB + 6.5, -10.2, 10.2, 18.6, 19.8).edges("|Z").fillet(0.6)
    for y in MAG_REAR_Y:
        br = br.cut(cyl_z(1.5, 18, 21, WB + MAG_REAR_RX, y))
    return br


def plaque():
    x0, x1 = WB - 1.6, WB + 2.3
    p = box(x0, x1, -9.4, -1.0, 19.8, 20.2).edges("|Z").fillet(0.5)
    return p


def plaque_text():
    zt = 20.2
    t1 = text_solid("VEXAR S-43", (WB - 0.6, -5.2, zt), (0, 1, 0), (0, 0, 1), 0.95, 0.12)
    t2 = text_solid("No. 001", (WB + 1.2, -5.2, zt), (0, 1, 0), (0, 0, 1), 0.85, 0.12, bold=False)
    return t1.union(t2)


def driver_board():
    return box(WB - 1.5, WB + 2.3, 1.0, 9.0, 19.8, 20.8)


def led_rear():
    pcb = box(WB + 6.0, WB + 6.6, -8.0, 8.0, 15.4, 18.4)
    leds = union_all(box(WB + 6.6, WB + 6.9, y - 1.6, y + 1.6, 16.4, 17.4) for y in (5.8, -5.8))
    return pcb, leds


def rear_axle():
    half = P["rear_track"] / 2 + P["rear_tyre_w"] / 2 - 0.7
    return cyl_y(2.0, -half, half, WB, AZ)


def bearings():
    out = union_all(cyl_y(5.0, y - 1.25, y + 1.25, WB, AZ).cut(cyl_y(2.0, y - 2, y + 2, WB, AZ))
                    for y in (10.8, -10.8))
    return out.union(cyl_y(4.0, 10.2, 11.4, *IDLER).cut(cyl_y(1.55, 10, 12, *IDLER)))


def gear(z, plane, centre, bore):
    od = M * (z + 2)
    return cyl_y(od, plane[0], plane[1], *centre).cut(cyl_y(bore, plane[0] - 1, plane[1] + 1, *centre))


def gears():
    g = gear(P["z_spur"], PLANE_B, (WB, AZ), 2.0)
    g = g.union(gear(P["z_idler_small"], PLANE_B, IDLER, 1.5))
    g = g.union(gear(P["z_idler_big"], PLANE_A, IDLER, 1.5))
    return g.union(cyl_y(1.5, MOTOR_Y[1] + 0.5, 11.4, *IDLER))


def pinion():
    return gear(P["z_pinion"], PLANE_A, MOTOR, 0.8)


def motor():
    m = cyl_y(P["motor_d"], MOTOR_Y[0], MOTOR_Y[1], *MOTOR)
    m = m.union(cyl_y(0.8, MOTOR_Y[1], PLANE_A[1] + 0.2, *MOTOR))
    return m.union(cyl_y(3.0, MOTOR_Y[0] - 0.6, MOTOR_Y[0], *MOTOR))


def rear_hubs():
    out = None
    for side in (1, -1):
        y0, y1 = sorted((side * 12.15, side * 14.9))
        h = cq.Workplane("XZ").polygon(6, 4.0).extrude(-(y1 - y0)).translate((WB, y0, AZ))
        h = h.cut(cyl_y(2.0, y0 - 1, y1 + 1, WB, AZ))
        out = h if out is None else out.union(h)
    return out


# --------------------------------------------------------------- wheels
def wheel(w, x, yc, side, spokes=6):
    d, rd, wall = P["tyre_d"], P["rim_d"], P["rim_wall"]
    y0, y1 = yc - w / 2, yc + w / 2
    tyre = cyl_y(d, y0, y1, x, AZ).cut(cyl_y(rd, y0 - 1, y1 + 1, x, AZ))
    for k in range(3):                                   # grip tyre: circumferential grooves
        yy = y0 + w * (k + 1) / 4
        groove = cyl_y(d + 1, yy - 0.15, yy + 0.15, x, AZ).cut(cyl_y(d - 0.5, yy - 1, yy + 1, x, AZ))
        tyre = tyre.cut(groove)
    rim = cyl_y(rd, y0 + 0.2, y1 - 0.2, x, AZ)
    face = 1.6
    if side > 0:
        back, front = (y0, y1 - face - 0.6), (y1 - 0.6, y1 + 0.1)
    else:
        back, front = (y0 + face + 0.6, y1), (y0 - 0.1, y0 + 0.6)
    rim = rim.cut(cyl_y(rd - 2 * wall, back[0] - 0.1, back[1] + 0.1, x, AZ))
    rim = rim.cut(cyl_y(rd - 1.0, front[0], front[1], x, AZ))
    ys = (y1 - face - 0.7, y1 + 0.2) if side > 0 else (y0 - 0.2, y0 + face + 0.7)
    for i in range(spokes):
        a = math.radians(i * 360 / spokes + 30)
        rim = rim.cut(cyl_y(1.9, ys[0], ys[1], x + 3.15 * math.cos(a), AZ + 3.15 * math.sin(a)))
    rim = rim.cut(cyl_y(2.0, y0 - 1, y1 + 1, x, AZ))
    nut = cyl_y(2.8, *(sorted((y1 - 0.6, y1 + 0.4)) if side > 0 else sorted((y0 - 0.4, y0 + 0.6))), x, AZ)
    nut = nut.cut(cyl_y(1.0, y0 - 2, y1 + 2, x, AZ))
    return rim.union(nut), tyre


def all_wheels():
    out = []
    for side, s in ((1, "L"), (-1, "R")):
        r, t = wheel(P["front_tyre_w"], 0.0, side * P["front_track"] / 2, side)
        out += [(f"rim_front_{s}", r), (f"tyre_front_{s}", t)]
        r, t = wheel(P["rear_tyre_w"], WB, side * P["rear_track"] / 2, side)
        out += [(f"rim_rear_{s}", r), (f"tyre_rear_{s}", t)]
    return out


# ------------------------------------------------------------- top deck
DECK_TEXT = [  # (text, x, y, x_dir) on the side strips beside the controller
    ("VEXAR", 28.0, 10.15, (-1, 0, 0)),
    ("RACING", 28.0, -10.15, (1, 0, 0)),
]


def deck_text():
    return union_all(text_solid(t, (x, y, DZ1), d, (0, 0, 1), 1.55, 0.25) for t, x, y, d in DECK_TEXT)


def upper_deck():
    half = [(16.4, 8.0), (17.0, 11.4), (39.5, 11.4), (39.5, 7.0)]
    d = poly_plate(mirror_y(half), DZ0, DZ1).edges("|Z").fillet(1.0)
    for x, y in STANDOFFS:
        d = d.cut(cyl_z(1.5, DZ0 - 1, DZ1 + 1, x, y))
    for x, y in [(16.9, 2.6), (16.9, -2.6)]:                    # camera mast screws
        d = d.cut(cyl_z(1.2, DZ0 - 1, DZ1 + 1, x, y))
    return d.cut(deck_text())


def standoffs():
    out = None
    for x, y in STANDOFFS:
        s = cq.Workplane("XY").polygon(6, 2.6).extrude(DZ0 - PZ1).translate((x, y, PZ1))
        s = s.cut(cyl_z(1.0, PZ1 - 1, DZ0 + 1, x, y))
        out = s if out is None else out.union(s)
    return out


def screw_heads():
    tops = [(x, y, DZ1) for x, y in STANDOFFS if not (x == 38.0 and y > 0)]
    tops += [(-8.0, 3.5, PZ1 + 2.6), (-8.0, -3.5, PZ1 + 2.6)]
    return heads(tops)


def heads(tops):
    out = None
    for x, y, z in tops:
        h = cyl_z(2.3, z, z + 0.7, x, y).edges(">Z").fillet(0.3)
        h = h.cut(cq.Workplane("XY").polygon(6, 0.9).extrude(0.5).translate((x, y, z + 0.3)))
        out = h if out is None else out.union(h)
    return out


# ------------------------------------------------------- controller + FPV
XIAO = dict(x0=18.8, x1=39.8, w=17.8)


def controller():
    """XIAO ESP32S3 Sense envelope: camera expansion board under the XIAO."""
    z = DZ1 + 0.4
    x0, x1, hw = XIAO["x0"], XIAO["x1"], XIAO["w"] / 2
    sense = box(x0, x1, -hw, hw, z, z + 1.2)
    xiao = box(x0, x1, -hw, hw, z + 3.0, z + 4.2)
    pins = union_all(box(x0 + 1.0 + i * 2.54, x0 + 1.8 + i * 2.54, *sorted((s * (hw - 1.4), s * (hw - 0.6))),
                         z + 1.2, z + 3.0) for i in range(7) for s in (1, -1))
    pcb = sense.union(xiao).union(pins)
    shield = box(x0 + 2.0, x0 + 14.0, -6.0, 6.0, z + 4.2, z + 6.4)
    usb = box(x1 - 6.8, x1 + 0.4, -4.5, 4.5, z + 4.2, z + 7.4)
    return pcb, shield, usb


CAM = dict(x0=13.4, x1=17.6, hw=4.6, z0=17.6, z1=24.4)
CAM_MARK = dict(origin=(15.5, 0.0, CAM["z1"]), x_dir=(0, -1, 0), normal=(0, 0, 1), h=3.0, depth=0.25)


def camera_mast():
    plate = box(17.6, 18.6, -4.0, 4.0, DZ1, 25.0)
    for z in (17.0, 19.0, 21.0, 23.0):                          # height-adjust holes
        plate = plate.cut(cyl_x(1.1, 17, 19, 2.6, z)).cut(cyl_x(1.1, 17, 19, -2.6, z))
    foot = box(15.6, 18.6, -4.0, 4.0, DZ1, DZ1 + 0.8)
    for y in (2.6, -2.6):
        foot = foot.cut(cyl_z(1.2, DZ1 - 1, DZ1 + 2, 16.9, y))
    return plate.union(foot)


def camera_housing():
    c = box(CAM["x0"], CAM["x1"], -CAM["hw"], CAM["hw"], CAM["z0"], CAM["z1"])
    c = c.edges("|Y").fillet(1.2)
    c = c.cut(box(CAM["x0"] + 0.8, CAM["x1"] + 1, -CAM["hw"] + 0.8, CAM["hw"] - 0.8,
                  CAM["z0"] + 0.8, CAM["z1"] - 0.8))
    zc = (CAM["z0"] + CAM["z1"]) / 2
    c = c.cut(cyl_x(5.2, CAM["x0"] - 1, CAM["x0"] + 1, 0.0, zc))
    return c.cut(mark_solid(**CAM_MARK))


def camera_lens():
    zc = (CAM["z0"] + CAM["z1"]) / 2
    barrel = cyl_x(5.0, CAM["x0"] - 1.6, CAM["x0"] + 0.8, 0.0, zc)
    glass = cyl_x(3.0, CAM["x0"] - 1.7, CAM["x0"] - 1.5, 0.0, zc)
    return barrel.cut(cyl_x(3.0, CAM["x0"] - 2, CAM["x0"] - 1.5, 0.0, zc)), glass


ANT = dict(x=38.0, y=10.3)


def antenna_mast():
    m = box(ANT["x"] - 1.2, ANT["x"] + 1.2, ANT["y"] - 1.2, ANT["y"] + 1.2, DZ1, 27.0)
    m = m.edges("|Z").fillet(0.5)
    return m.cut(cyl_z(1.0, DZ1 - 1, DZ1 + 3, ANT["x"], ANT["y"]))


def antenna_fpc():
    return box(ANT["x"] - 2.2, ANT["x"] + 2.2, ANT["y"] + 1.2, ANT["y"] + 1.45, 15.0, 26.6)


def elec_box(e):
    return box(e["x"], e["x"] + e["l"], -e["w"] / 2, e["w"] / 2, e["z"], e["z"] + e["h"])


def battery_tray():
    t = box(21.4, 40.2, -9.0, 9.0, PZ1, PZ1 + 1.2).edges("|Z").fillet(0.8)
    return t.cut(cq.Workplane("XY").center(31.0, 0).slot2D(14.0, 5.0, 0).extrude(3).translate((0, 0, PZ1 - 1)))


# ---------------------------------------------------------------- build
GUNMETAL, BLUE, BLACK, TITAN, CARBON = "#4a5058", "#2f6fb8", "#17191c", "#b9b4aa", "#22262b"
ENGRAVE_CF, ENGRAVE_AL, ENGRAVE_TI = "#d6d2c8", "#dfe3e8", "#1d2024"

# parts that move with the rear pod when the wheelbase changes
POD_PARTS = {"pod_plate", "wb_clamp", "clamp_engraving", "gear_case", "side_plates", "side_engraving",
             "rear_bridge", "build_plaque", "plaque_engraving", "driver_board", "mounts_rear", "magnets_rear",
             "led_rear_pcb", "led_rear", "rear_axle", "bearings", "gears", "pinion_8T", "motor_8520",
             "rear_hubs", "rim_rear_L", "rim_rear_R", "tyre_rear_L", "tyre_rear_R", "pod_screws"}


def pod_screw_heads():
    """Clamp screws, flush in counterbores: 4 into the pod plate, 2 into the tongue
    holes this wheelbase uses."""
    z = PZ1 + P["clamp_t"] - 0.6
    tops = [(WB + x, y) for x, y in CLAMP_SCREWS_POD]
    tops += [(WB + x, y) for x, y in CLAMP_SCREWS_TONGUE if (round(WB + x), y) in TONGUE_HOLES]
    out = None
    for x, y in tops:
        h = cyl_z(2.3, z, z + 0.6, x, y)
        h = h.cut(cq.Workplane("XY").polygon(6, 0.9).extrude(0.5).translate((x, y, z + 0.2)))
        out = h if out is None else out.union(h)
    return out


def build():
    shock_bodies, springs = shocks()
    pcb, shield, usb = controller()
    led_f_pcb, led_f = led_front()
    led_r_pcb, led_r = led_rear()
    lens, glass = camera_lens()
    parts = [
        ("main_plate", main_plate(), GUNMETAL, "CNC 7075-T6 1.5 mm, gunmetal hard anodise, engraved WB scale"),
        ("pod_plate", pod_plate(), GUNMETAL, "CNC 7075-T6 1.5 mm, gunmetal hard anodise"),
        ("wb_clamp", wb_clamp(), CARBON, "CNC 3K carbon 1.0 mm wheelbase lock"),
        ("clamp_engraving", clamp_mark(), ENGRAVE_CF, "laser engraving"),
        ("battery_tray", battery_tray(), CARBON, "CNC 3K carbon 1.2 mm"),
        ("upper_deck", upper_deck(), CARBON, "CNC 3K carbon 1.2 mm, laser-engraved"),
        ("deck_engraving", deck_text(), ENGRAVE_CF, "laser engraving VEXAR / RACING"),
        ("standoffs", standoffs(), BLUE, "CNC 7075 hex 2.6, blue anodise"),
        ("front_bulkhead", front_bulkhead(), BLUE, "CNC 7075-T6, blue anodise"),
        ("shock_tower", shock_tower(), CARBON, "CNC 3K carbon 1.2 mm, engraved VEXAR mark"),
        ("tower_mark", mark_solid(**TOWER_MARK), ENGRAVE_CF, "laser engraving, VEXAR mark"),
        ("lower_arm_L", lower_arm(1), GUNMETAL, "CNC 7075-T6"),
        ("lower_arm_R", lower_arm(-1), GUNMETAL, "CNC 7075-T6"),
        ("upper_arm_L", upper_arm(1), GUNMETAL, "CNC 7075-T6"),
        ("upper_arm_R", upper_arm(-1), GUNMETAL, "CNC 7075-T6"),
        ("knuckle_L", knuckle(1), BLUE, "CNC 7075-T6, blue anodise"),
        ("knuckle_R", knuckle(-1), BLUE, "CNC 7075-T6, blue anodise"),
        ("kingpins", kingpins(), TITAN, "Ø1.0 titanium pin"),
        ("hinge_pins", hinge_pins(), TITAN, "Ø1.0 titanium pin"),
        ("shock_bodies", shock_bodies, BLUE, "CNC 7075 coilover bodies + caps"),
        ("shock_springs", springs, "#d9dde2", "0.3 mm spring steel, Ø2.4"),
        ("steering_rack", steering_rack(), BLACK, "CNC 7075, black"),
        ("tie_rods", tie_rods(), TITAN, "Ø0.9 titanium + ball ends"),
        ("front_bumper", front_bumper(), BLACK, "POM / CNC delrin"),
        ("mounts_front", mounts_front(), BLUE, "CNC 7075 magnetic body-mount towers, blue anodise"),
        ("magnets_front", magnets_front(), "#cfd3d6", "2x N52 neodymium Ø3x1.5, nickel"),
        ("led_front_pcb", led_f_pcb, "#0d0f12", "LED PCB 0.6 mm"),
        ("led_front", led_f, "#f4f7ff", "2x 0603 white LED"),
        ("gear_case", gear_case(), BLACK, "CNC 7075, black anodise"),
        ("side_plates", side_plates(), GUNMETAL, "CNC 7075-T6 1.2 mm, engraved VEXAR / S-43"),
        ("side_engraving", side_text(1).union(side_text(-1)), ENGRAVE_AL, "laser engraving"),
        ("rear_bridge", rear_bridge(), CARBON, "CNC 3K carbon 1.2 mm"),
        ("build_plaque", plaque().cut(plaque_text()), TITAN, "Grade 5 titanium 0.4 mm build plaque"),
        ("plaque_engraving", plaque_text(), ENGRAVE_TI, "laser engraving VEXAR S-43 / No. 001"),
        ("driver_board", driver_board(), "#101215", "VEXAR PD-1 motor driver (envelope)"),
        ("mounts_rear", mounts_rear(), BLUE, "CNC 7075 magnetic body-mount towers, blue anodise"),
        ("magnets_rear", magnets_rear(), "#cfd3d6", "2x N52 neodymium Ø3x1.5, nickel"),
        ("led_rear_pcb", led_r_pcb, "#0d0f12", "LED PCB 0.6 mm"),
        ("led_rear", led_r, "#e0242b", "2x 0603 red LED"),
        ("rear_axle", rear_axle(), TITAN, "Ø2 hardened steel, locked spool"),
        ("bearings", bearings(), "#e6e6e6", "2x MR52ZZ + 1x MR41X"),
        ("gears", gears(), "#f1efe8", "m0.3 26T/10T compound + 28T, POM"),
        ("pinion_8T", pinion(), "#c9a24a", "m0.3 8T brass"),
        ("motor_8520", motor(), "#8d939b", "8520 coreless 3.7 V"),
        ("rear_hubs", rear_hubs(), BLUE, "CNC 7075 4 mm hex, blue anodise"),
        ("screw_heads", screw_heads(), TITAN, "M1.4 titanium button head"),
        ("pod_screws", pod_screw_heads(), TITAN, "M1.4 titanium button head, wheelbase lock"),
        ("controller_pcb", pcb, "#141618", "XIAO ESP32S3 Sense stack (envelope, verify)"),
        ("controller_shield", shield, "#a9aeb5", "ESP32-S3 module shield"),
        ("usb_c", usb, "#c8ccd2", "USB-C receptacle"),
        ("camera_mast", camera_mast(), CARBON, "CNC 3K carbon 1.0 mm, 4 height positions"),
        ("camera_housing", camera_housing(), BLUE, "CNC 7075, blue anodise, engraved VEXAR mark"),
        ("camera_mark", mark_solid(**CAM_MARK), ENGRAVE_AL, "laser engraving, VEXAR mark"),
        ("camera_lens", lens, "#0b0c0e", "OV2640-class wide FPV lens"),
        ("camera_glass", glass, "#3a5f8f", "lens glass"),
        ("antenna_mast", antenna_mast(), "#e9e6df", "POM antenna mast (RF-transparent)"),
        ("antenna_fpc", antenna_fpc(), "#c08a2d", "2.4 GHz FPC antenna, U.FL"),
    ]
    for name, solid in all_wheels():
        if name.startswith("rim"):
            parts.append((name, solid, "#c9ced4", "CNC 6061 6-spoke rim, polished"))
        else:
            parts.append((name, solid, "#1b1c1e", "Rubber grip tyre, 3 grooves"))
    for key in ("servo", "battery"):
        e = ELEC[key]
        parts.append((key, elec_box(e), e["colour"], e["label"]))
    return parts


def main(out_dir, wb=WB_NOMINAL):
    set_wheelbase(wb)
    step_dir, stl_dir = os.path.join(out_dir, "step"), os.path.join(out_dir, "stl")
    os.makedirs(step_dir, exist_ok=True)
    os.makedirs(stl_dir, exist_ok=True)
    parts = build()
    assy = cq.Assembly(name="VEXAR_S43")
    report = []
    for name, wp, colour, note in parts:
        shape = wp.val() if len(wp.vals()) == 1 else cq.Compound.makeCompound(wp.vals())
        cq.exporters.export(wp, os.path.join(step_dir, f"{name}.step"))
        cq.exporters.export(wp, os.path.join(stl_dir, f"{name}.stl"), tolerance=0.01, angularTolerance=0.1)
        c = colour.lstrip("#")
        assy.add(wp, name=name, color=cq.Color(*(int(c[i:i + 2], 16) / 255 for i in (0, 2, 4))))
        bb = shape.BoundingBox()
        report.append(dict(part=name, note=note, pod=name in POD_PARTS, volume_mm3=round(shape.Volume(), 1),
                           bbox=[round(v, 2) for v in (bb.xmin, bb.xmax, bb.ymin, bb.ymax, bb.zmin, bb.zmax)]))
    assy.export(os.path.join(out_dir, "VEXAR_S43_assembly.step"))
    assy.export(os.path.join(out_dir, "VEXAR_S43_assembly.glb"), tolerance=0.05, angularTolerance=0.35)
    bb = assy.toCompound().BoundingBox()
    summary = dict(scale=f"1:{SCALE}", wheelbase=wb, wheelbase_range=WB_RANGE, wheelbase_step=WB_STEP,
                   overall_mm=dict(length=round(bb.xlen, 1), width=round(bb.ylen, 1), height=round(bb.zlen, 1)),
                   gear_ratio=round(RATIO, 2), params=P, pod_parts=sorted(POD_PARTS), parts=report)
    with open(os.path.join(out_dir, "report.json"), "w") as f:
        json.dump(summary, f, indent=2)
    print(summary["overall_mm"], "wb", wb, "ratio", summary["gear_ratio"])


if __name__ == "__main__":
    out = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(__file__), "..", "out")
    main(out, float(sys.argv[2]) if len(sys.argv) > 2 else WB_NOMINAL)
