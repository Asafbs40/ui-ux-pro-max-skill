"""
VEXAR D-43 - 1:43 RWD drift chassis, parametric CAD (CadQuery).

Coordinate system (mm):
  X = longitudinal, 0 at the front axle, positive toward the rear
  Y = lateral, 0 on the centreline, positive = left side of the car
  Z = vertical, 0 on the ground

Run:  python vexar_d43.py [output_dir]
Writes a STEP + STL per part, a full assembly STEP, a coloured GLB and
report.json. Every dimension lives in P or in the constants beside a part.
"""
import json
import math
import os
import sys

import cadquery as cq
from cadquery import Vector

SCALE = 43
P = dict(
    wheelbase=60.0,            # 2.58 m full size
    front_track=35.0, rear_track=36.0,
    tyre_d=15.0, front_tyre_w=6.5, rear_tyre_w=7.0,
    rim_d=11.0, rim_wall=0.7,
    axle_z=7.5,
    plate_z=2.5, plate_t=1.5,       # 7075-T6 lower plate
    deck_z=11.2, deck_t=1.2,        # carbon upper deck
    kingpin_y=15.5, lower_ball_z=4.9, upper_ball_z=10.7,
    steer_max=32.0,
    motor_d=8.5, motor_l=20.0,      # 8520 coreless
    module=0.3,
    z_pinion=8, z_idler_big=26, z_idler_small=10, z_spur=28,
)
WB = P["wheelbase"]
AZ = P["axle_z"]
PZ0, PZ1 = P["plate_z"], P["plate_z"] + P["plate_t"]
DZ0, DZ1 = P["deck_z"], P["deck_z"] + P["deck_t"]
KP = P["kingpin_y"]
M = P["module"]

# gear train: axle -> idler (stage 2) -> motor (stage 1), both at 45 deg
CD2 = M * (P["z_idler_small"] + P["z_spur"]) / 2           # 5.7
CD1 = M * (P["z_pinion"] + P["z_idler_big"]) / 2           # 5.1
IDLER = (WB - CD2 / math.sqrt(2), AZ + CD2 / math.sqrt(2))
MOTOR = (IDLER[0] - CD1 / math.sqrt(2), IDLER[1] + CD1 / math.sqrt(2))
RATIO = (P["z_idler_big"] / P["z_pinion"]) * (P["z_spur"] / P["z_idler_small"])
PLANE_B = (7.0, 8.2)      # stage 2 gear face (y)
PLANE_A = (8.3, 9.5)      # stage 1 gear face (y)
MOTOR_Y = (-13.6, 6.4)    # motor can, face bolted to the gear case

ELEC = {  # fit-check envelopes: verify against the parts you buy
    "servo": dict(x=7.4, l=14.0, w=18.0, h=7.0, z=PZ1, colour="#1f2328",
                  label="Micro linear servo 1.7-2 g, 1S (18x14x7 envelope)"),
    "battery": dict(x=22.0, l=26.0, w=17.0, h=6.0, z=PZ1, colour="#b9bec6",
                    label="LiPo 1S ~200 mAh (26x17x6 envelope)"),
    "mainboard": dict(x=17.0, l=28.0, w=18.0, h=3.2, z=DZ1 + 0.6, colour="#101215",
                      label="VEXAR MB-1: ESP32-S3-MINI-1 + DRV8838 + LSM6DSO + charger"),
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


# -------------------------------------------------------------- lower plate
PLATE_HALF = [
    (-9.5, 4.5), (-9.5, 6.0), (-6.5, 8.6), (-3.5, 8.6), (-1.0, 6.0), (4.0, 6.0),
    (7.5, 9.2), (16.0, 9.2), (18.0, 11.5), (46.0, 11.5), (48.0, 11.6),
    (66.0, 11.6), (67.5, 9.0), (67.5, 4.0),
]
SCREWS_PLATE = [  # (x, y): M1.4 countersunk from below, titanium
    (-8.0, 3.5), (-8.0, -3.5), (-2.5, 3.0), (-2.5, -3.0), (2.5, 3.0), (2.5, -3.0),
    (18.0, 10.3), (18.0, -10.3), (46.0, 10.3), (46.0, -10.3),
    (49.0, 10.8), (49.0, -10.8), (64.5, 10.8), (64.5, -10.8),
]


def lower_plate():
    plate = poly_plate(mirror_y(PLATE_HALF), PZ0, PZ1)
    plate = plate.edges("|Z").fillet(0.8)
    try:
        plate = plate.faces(">Z").edges().chamfer(0.3)
    except Exception:
        pass
    for (x0, x1) in [(25.0, 33.5), (36.5, 45.0)]:          # battery bay pockets
        plate = plate.cut(cq.Workplane("XY").center((x0 + x1) / 2, 0)
                          .slot2D(x1 - x0, 7.0, 0).extrude(5).translate((0, 0, PZ0 - 1)))
    for y in (7.4, -7.4):                                     # side slots
        plate = plate.cut(cq.Workplane("XY").center(31.0, y).slot2D(14.0, 2.2, 0)
                          .extrude(5).translate((0, 0, PZ0 - 1)))
    for (x, y) in [(10.0, 0.0), (14.0, 4.5), (14.0, -4.5)]:   # front lightening
        plate = plate.cut(cyl_z(3.0, PZ0 - 1, PZ1 + 1, x, y))
    plate = plate.cut(box(54.6, 65.4, 6.2, 10.4, PZ0 - 1, PZ1 + 1))  # spur window
    for x, y in SCREWS_PLATE:
        plate = plate.cut(cyl_z(1.5, PZ0 - 1, PZ1 + 1, x, y))
    return plate


# ------------------------------------------------------------- front end
TOWER_X = (-6.2, -5.0)
PIN_Y = 5.9


def front_bulkhead():
    bh = box(-5.0, 4.0, -5.0, 5.0, PZ1, 12.5)
    bh = bh.edges("|X").fillet(1.0)
    bh = bh.cut(box(-3.5, 2.5, -3.5, 3.5, PZ1 + 1.5, 11.0))      # hollowed
    bh = bh.union(box(-5.0, 4.0, -3.5, 3.5, PZ1, PZ1 + 1.5))
    for side in (1, -1):                                          # rear hinge lugs
        y0, y1 = sorted((side * 4.6, side * 7.2))
        bh = bh.union(box(4.2, 5.4, y0, y1, PZ1, PZ1 + 1.8))
        bh = bh.union(box(4.2, 5.4, y0, y1, 10.0, 11.6))
        bh = bh.union(box(4.0, 4.2, sorted((side * 4.6, side * 5.0))[0],
                          sorted((side * 4.6, side * 5.0))[1], PZ1, 11.6))
    for side in (1, -1):
        for z in (P["lower_ball_z"], P["upper_ball_z"]):
            bh = bh.cut(cyl_x(1.0, -8, 7, side * PIN_Y, z))
    return bh


def shock_tower():
    pts = [(-8.6, PZ1), (8.6, PZ1), (8.6, 12.0), (7.6, 16.6), (-7.6, 16.6), (-8.6, 12.0)]
    t = (cq.Workplane("YZ").polyline(pts).close().extrude(TOWER_X[1] - TOWER_X[0])
         .translate((TOWER_X[0], 0, 0)))
    t = t.cut(cq.Workplane("YZ").center(0, 13.4).slot2D(8.0, 3.0, 0)
              .extrude(5).translate((TOWER_X[0] - 1, 0, 0)))
    for side in (1, -1):
        for z in (P["lower_ball_z"], P["upper_ball_z"]):
            t = t.cut(cyl_x(1.0, -8, 0, side * PIN_Y, z))
        t = t.cut(cyl_x(1.2, -8, 0, side * 6.6, 15.0))
    return t


def lower_arm(side):
    pts = [(-4.0, 5.2), (4.0, 5.2), (3.6, 9.0), (0.7, 15.6), (-0.7, 15.6), (-3.6, 11.5)]
    z0 = P["lower_ball_z"] - 0.5
    a = poly_plate(fy(pts, side), z0, z0 + 1.0)
    a = a.cut(poly_plate(fy([(-2.2, 7.0), (2.2, 7.0), (0.3, 11.5), (-1.4, 10.6)], side),
                         z0 - 1, z0 + 2))                          # lightening window
    a = a.union(cyl_z(2.2, z0, z0 + 1.8, -3.2, side * 10.5))      # shock boss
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


ARM_END = (6.4, 12.4)   # steering arm ball stud (x, |y|)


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
    k = k.cut(cyl_z(1.0, 4, 12, 0.0, y))
    return k


def kingpins():
    out = None
    for side in (1, -1):
        p = cyl_z(1.0, P["lower_ball_z"] - 0.5, P["upper_ball_z"] + 0.5, 0.0, side * KP)
        out = p if out is None else out.union(p)
    return out


def hinge_pins():
    out = None
    for side in (1, -1):
        for z in (P["lower_ball_z"], P["upper_ball_z"]):
            p = cyl_x(1.0, TOWER_X[0], 5.4, side * PIN_Y, z)
            out = p if out is None else out.union(p)
    return out


def shocks():
    """Threaded-body coilovers: body, spring, cap. Lower eye on the arm boss,
    upper eye on a stud from the tower."""
    bodies, springs = None, None
    for side in (1, -1):
        lo = (-3.2, side * 10.5, P["lower_ball_z"] + 1.4)
        hi = (-3.2, side * 6.6, 15.0)
        d = Vector(*hi) - Vector(*lo)
        L = d.Length
        u = d.normalized()
        pt = lambda t: (lo[0] + u.x * t, lo[1] + u.y * t, lo[2] + u.z * t)  # noqa: E731
        body = rod(pt(0), pt(L * 0.55), 1.0).union(rod(pt(L * 0.45), pt(L), 1.6))
        body = body.union(rod(pt(L - 0.9), pt(L), 2.2))                  # cap
        spring = rod(pt(L * 0.12), pt(L * 0.78), 2.4).cut(rod(pt(L * 0.1), pt(L * 0.8), 1.7))
        stud = rod(hi, (TOWER_X[1], hi[1], hi[2]), 1.0)
        bodies = body.union(stud) if bodies is None else bodies.union(body).union(stud)
        springs = spring if springs is None else springs.union(spring)
    return bodies, springs


def steering_rack():
    return box(5.9, 6.9, -8.6, 8.6, 6.3, 7.1).union(box(6.9, 7.4, -1.0, 1.0, 6.3, 7.1))


TIE_Z = 7.9   # tie-rod ball centres sit on studs above the arm / rack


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
    lip = box(-11.5, -9.6, -7.5, 7.5, PZ0 + 0.5, PZ1)
    b = b.union(lip)
    for y in (3.5, -3.5):
        b = b.cut(cyl_z(1.5, PZ0, PZ1 + 3, -8.0, y))
    return b


def led_front():
    pcb = box(-12.1, -11.5, -6.0, 6.0, PZ1 + 0.2, PZ1 + 2.4)
    leds = None
    for y in (4.2, -4.2):
        led = box(-12.4, -12.1, y - 0.8, y + 0.8, PZ1 + 0.8, PZ1 + 1.8)
        leds = led if leds is None else leds.union(led)
    return pcb, leds


# ------------------------------------------------------------- rear end
def gear_case():
    """Sealed two-stage gearbox casing (CNC 7075, black). Open toward +Y,
    closed by the right-hand side plate."""
    y0, y1 = MOTOR_Y[1], 10.2
    outer = box(50.0, 66.0, y0, y1, PZ1, 18.4).edges("|Y").fillet(1.2)
    outer = outer.union(box(55.0, 65.0, y0 + 0.2, y1 - 0.2, PZ0 + 0.1, PZ1 + 0.1))
    inner = box(50.5, 65.5, y0 + 0.5, y1 + 1, PZ1 + 0.4, 17.9).union(
        box(55.4, 64.6, y0 + 0.6, y1 + 1, PZ0 + 0.5, PZ1 + 1))
    case = outer.cut(inner)
    case = case.cut(cyl_y(2.4, y0 - 1, y1, WB, AZ))
    case = case.cut(cyl_y(1.6, y0 - 1, y1, *IDLER))
    case = case.cut(cyl_y(2.0, y0 - 1, y1, *MOTOR))
    return case


def side_plates():
    out = None
    for side in (1, -1):
        y0, y1 = (10.2, 11.4) if side > 0 else (-11.4, -10.2)
        pts = [(47.5, PZ1), (66.0, PZ1), (66.0, 19.8), (58.0, 19.8), (55.5, 21.0),
               (48.5, 21.0), (47.5, 19.0)]
        pl = (cq.Workplane("XZ").polyline(pts).close().extrude(-(y1 - y0))
              .translate((0, y0, 0)))
        pl = pl.cut(cyl_y(5.0, y0 - 1, y1 + 1, WB, AZ))                    # MR52
        if side < 0:
            pl = pl.cut(cyl_y(P["motor_d"], y0 - 1, y1 + 1, *MOTOR))       # motor clamp
            pl = pl.cut(box(MOTOR[0] - 0.3, MOTOR[0] + 0.3, y0 - 1, y1 + 1, 19.0, 22))
        else:
            pl = pl.cut(cyl_y(4.0, y0 - 1, y1 + 1, *IDLER))                # MR41X
        pl = pl.cut(cyl_y(3.2, y0 - 1, y1 + 1, 62.5, 14.5))                # lightening
        out = pl if out is None else out.union(pl)
    return out


def rear_bridge():
    br = box(58.0, 66.0, -10.2, 10.2, 18.6, 19.8)
    br = br.edges("|Z").fillet(0.6)
    br = br.cut(cq.Workplane("XY").center(62.0, 0).slot2D(12.0, 3.0, 0).extrude(3)
                .translate((0, 0, 18)))
    return br


def led_rear():
    pcb = box(66.0, 66.6, -8.0, 8.0, 15.4, 18.4)
    leds = None
    for y in (5.8, -5.8):
        led = box(66.6, 66.9, y - 1.6, y + 1.6, 16.4, 17.4)
        leds = led if leds is None else leds.union(led)
    return pcb, leds


def rear_axle():
    half = P["rear_track"] / 2 + P["rear_tyre_w"] / 2 - 0.7
    return cyl_y(2.0, -half, half, WB, AZ)


def bearings():
    out = None
    for y in (10.8, -10.8):
        b = cyl_y(5.0, y - 1.25, y + 1.25, WB, AZ).cut(cyl_y(2.0, y - 2, y + 2, WB, AZ))
        out = b if out is None else out.union(b)
    b = cyl_y(4.0, 10.2, 11.4, *IDLER).cut(cyl_y(1.55, 10, 12, *IDLER))
    return out.union(b)


def gear(z, plane, centre, bore):
    od = M * (z + 2)
    g = cyl_y(od, plane[0], plane[1], *centre)
    return g.cut(cyl_y(bore, plane[0] - 1, plane[1] + 1, *centre))


def gears():
    g = gear(P["z_spur"], PLANE_B, (WB, AZ), 2.0)
    g = g.union(gear(P["z_idler_small"], PLANE_B, IDLER, 1.5))
    g = g.union(gear(P["z_idler_big"], PLANE_A, IDLER, 1.5))
    idler_shaft = cyl_y(1.5, MOTOR_Y[1] + 0.5, 11.4, *IDLER)
    return g.union(idler_shaft)


def pinion():
    return gear(P["z_pinion"], PLANE_A, MOTOR, 0.8)


def motor():
    m = cyl_y(P["motor_d"], MOTOR_Y[0], MOTOR_Y[1], *MOTOR)
    m = m.union(cyl_y(0.8, MOTOR_Y[1], PLANE_A[1] + 0.2, *MOTOR))
    m = m.union(cyl_y(3.0, MOTOR_Y[0] - 0.6, MOTOR_Y[0], *MOTOR))       # end bell
    return m


def rear_hubs():
    out = None
    for side in (1, -1):
        y0, y1 = sorted((side * 12.15, side * 14.9))
        h = (cq.Workplane("XZ").polygon(6, 4.0).extrude(-(y1 - y0)).translate((WB, y0, AZ)))
        h = h.cut(cyl_y(2.0, y0 - 1, y1 + 1, WB, AZ))
        out = h if out is None else out.union(h)
    return out


# --------------------------------------------------------------- wheels
def wheel(w, x, yc, side, spokes=6):
    """Hollow-back CNC rim (the knuckle / hub lives inside) + POM drift tyre."""
    d, rd, wall = P["tyre_d"], P["rim_d"], P["rim_wall"]
    y0, y1 = yc - w / 2, yc + w / 2
    tyre = cyl_y(d, y0, y1, x, AZ).cut(cyl_y(rd, y0 - 1, y1 + 1, x, AZ))
    rim = cyl_y(rd, y0 + 0.2, y1 - 0.2, x, AZ)
    face = 1.6                                    # spoke face thickness
    if side > 0:
        back = (y0, y1 - face - 0.6)
        front = (y1 - 0.6, y1 + 0.1)
    else:
        back = (y0 + face + 0.6, y1)
        front = (y0 - 0.1, y0 + 0.6)
    rim = rim.cut(cyl_y(rd - 2 * wall, back[0] - 0.1, back[1] + 0.1, x, AZ))
    rim = rim.cut(cyl_y(rd - 1.0, front[0], front[1], x, AZ))           # lip step
    ys = (y1 - face - 0.7, y1 + 0.2) if side > 0 else (y0 - 0.2, y0 + face + 0.7)
    for i in range(spokes):                                              # windows
        a = math.radians(i * 360 / spokes + 30)
        cx, cz = x + 3.15 * math.cos(a), AZ + 3.15 * math.sin(a)
        rim = rim.cut(cyl_y(1.9, ys[0], ys[1], cx, cz))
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
STANDOFFS = [(18.0, 10.3), (18.0, -10.3), (46.0, 10.3), (46.0, -10.3)]


def upper_deck():
    half = [(16.4, 8.0), (17.0, 11.4), (47.0, 11.4), (47.0, 7.0)]
    d = poly_plate(mirror_y(half), DZ0, DZ1).edges("|Z").fillet(1.0)
    for x, y in STANDOFFS:
        d = d.cut(cyl_z(1.5, DZ0 - 1, DZ1 + 1, x, y))
    txt = (cq.Workplane("XY").text("VEXAR", 3.2, 0.25, kind="bold")
           .rotate((0, 0, 0), (0, 0, 1), -90).translate((44.0, 0.0, DZ1 - 0.2)))
    return d.cut(txt)


def standoffs():
    out = None
    for x, y in STANDOFFS:
        s = (cq.Workplane("XY").polygon(6, 2.6).extrude(DZ0 - PZ1).translate((x, y, PZ1)))
        s = s.cut(cyl_z(1.0, PZ1 - 1, DZ0 + 1, x, y))
        out = s if out is None else out.union(s)
    return out


def screw_heads():
    """Titanium M1.4 button heads visible on top."""
    out = None
    tops = [(x, y, DZ1) for x, y in STANDOFFS]
    tops += [(-8.0, 3.5, PZ1 + 2.6), (-8.0, -3.5, PZ1 + 2.6)]
    for x, y, z in tops:
        h = cyl_z(2.3, z, z + 0.7, x, y).edges(">Z").fillet(0.3)
        h = h.cut(cq.Workplane("XY").polygon(6, 0.9).extrude(0.5).translate((x, y, z + 0.3)))
        out = h if out is None else out.union(h)
    return out


def mainboard_parts():
    e = ELEC["mainboard"]
    x0, z0 = e["x"], e["z"]
    pcb = box(x0, x0 + e["l"], -e["w"] / 2, e["w"] / 2, z0, z0 + 1.0)
    module = box(x0 + 2.0, x0 + 17.5, -7.5, 7.5, z0 + 1.0, z0 + 3.2)    # ESP32-S3-MINI-1
    usb = box(x0 + 19.0, x0 + 28.0, e["w"] / 2 - 7.3, e["w"] / 2, z0 + 1.0, z0 + 4.2)
    chips = box(x0 + 19.0, x0 + 26.0, -8.5, -2.5, z0 + 1.0, z0 + 1.9)
    return pcb, module.union(chips), usb


def elec_box(e):
    return box(e["x"], e["x"] + e["l"], -e["w"] / 2, e["w"] / 2, e["z"], e["z"] + e["h"])


# ---------------------------------------------------------------- build
GUNMETAL, BLUE, BLACK, TITAN, CARBON = "#4a5058", "#2f6fb8", "#17191c", "#b9b4aa", "#22262b"


def build():
    shock_bodies, springs = shocks()
    pcb, chips, usb = mainboard_parts()
    led_f_pcb, led_f = led_front()
    led_r_pcb, led_r = led_rear()
    parts = [
        ("lower_plate", lower_plate(), GUNMETAL, "CNC 7075-T6 1.5 mm, gunmetal hard anodise"),
        ("upper_deck", upper_deck(), CARBON, "CNC 3K carbon 1.2 mm, laser-engraved"),
        ("standoffs", standoffs(), BLUE, "CNC 7075 hex 2.6, blue anodise"),
        ("front_bulkhead", front_bulkhead(), BLUE, "CNC 7075-T6, blue anodise"),
        ("shock_tower", shock_tower(), CARBON, "CNC 3K carbon 1.2 mm"),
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
        ("led_front_pcb", led_f_pcb, "#0d0f12", "LED PCB 0.6 mm"),
        ("led_front", led_f, "#f4f7ff", "2x 0603 white LED"),
        ("gear_case", gear_case(), BLACK, "CNC 7075, black anodise"),
        ("side_plates", side_plates(), GUNMETAL, "CNC 7075-T6 1.2 mm"),
        ("rear_bridge", rear_bridge(), CARBON, "CNC 3K carbon 1.2 mm"),
        ("led_rear_pcb", led_r_pcb, "#0d0f12", "LED PCB 0.6 mm"),
        ("led_rear", led_r, "#e0242b", "2x 0603 red LED"),
        ("rear_axle", rear_axle(), TITAN, "Ø2 hardened steel, locked spool"),
        ("bearings", bearings(), "#e6e6e6", "2x MR52ZZ + 1x MR41X"),
        ("gears", gears(), "#f1efe8", "m0.3 26T/10T compound + 28T, POM"),
        ("pinion_8T", pinion(), "#c9a24a", "m0.3 8T brass"),
        ("motor_8520", motor(), "#8d939b", "8520 coreless 3.7 V"),
        ("rear_hubs", rear_hubs(), BLUE, "CNC 7075 4 mm hex, blue anodise"),
        ("screw_heads", screw_heads(), TITAN, "M1.4 titanium button head"),
        ("mainboard_pcb", pcb, "#101215", ELEC["mainboard"]["label"]),
        ("mainboard_chips", chips, "#9aa0a6", "ESP32-S3-MINI-1 shield + chips"),
        ("usb_c", usb, "#c8ccd2", "USB-C receptacle"),
    ]
    for name, solid in all_wheels():
        if name.startswith("rim"):
            parts.append((name, solid, "#c9ced4", "CNC 6061 6-spoke rim, polished"))
        else:
            parts.append((name, solid, "#1b1c1e", "POM drift tyre"))
    for key in ("servo", "battery"):
        e = ELEC[key]
        parts.append((key, elec_box(e), e["colour"], e["label"]))
    return parts


def main(out_dir):
    step_dir, stl_dir = os.path.join(out_dir, "step"), os.path.join(out_dir, "stl")
    os.makedirs(step_dir, exist_ok=True)
    os.makedirs(stl_dir, exist_ok=True)
    parts = build()
    assy = cq.Assembly(name="VEXAR_D43")
    report = []
    for name, wp, colour, note in parts:
        shape = wp.val() if len(wp.vals()) == 1 else cq.Compound.makeCompound(wp.vals())
        cq.exporters.export(wp, os.path.join(step_dir, f"{name}.step"))
        cq.exporters.export(wp, os.path.join(stl_dir, f"{name}.stl"),
                            tolerance=0.01, angularTolerance=0.1)
        c = colour.lstrip("#")
        assy.add(wp, name=name, color=cq.Color(*(int(c[i:i + 2], 16) / 255 for i in (0, 2, 4))))
        bb = shape.BoundingBox()
        report.append(dict(part=name, note=note, volume_mm3=round(shape.Volume(), 1),
                           bbox=[round(v, 2) for v in (bb.xmin, bb.xmax, bb.ymin, bb.ymax, bb.zmin, bb.zmax)]))
    assy.save(os.path.join(out_dir, "VEXAR_D43_assembly.step"))
    assy.save(os.path.join(out_dir, "VEXAR_D43_assembly.glb"))
    bb = assy.toCompound().BoundingBox()
    summary = dict(scale=f"1:{SCALE}",
                   overall_mm=dict(length=round(bb.xlen, 1), width=round(bb.ylen, 1), height=round(bb.zlen, 1)),
                   gear_ratio=round(RATIO, 2), idler=IDLER, motor=MOTOR, params=P, parts=report)
    with open(os.path.join(out_dir, "report.json"), "w") as f:
        json.dump(summary, f, indent=2)
    print(summary["overall_mm"], "ratio", summary["gear_ratio"])


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(__file__), "..", "out"))
