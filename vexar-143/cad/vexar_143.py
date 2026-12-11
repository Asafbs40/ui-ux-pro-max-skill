"""
VEXAR 1:43 open-wheel micro racer - parametric CAD (CadQuery).

Coordinate system (mm):
  X = longitudinal, 0 at front axle, positive toward the rear
  Y = lateral, 0 on centreline, positive = left side of the car
  Z = vertical, 0 on the ground

Run:  python vexar_143.py  [output_dir]
Writes STEP + STL per part, a full assembly STEP and a coloured GLB.
"""
import json
import math
import os
import sys

import cadquery as cq

# ---------------------------------------------------------------- parameters
SCALE = 43
P = dict(
    wheelbase=84.0,          # 3.6 m full size
    front_track=38.0,        # wheel centre to wheel centre
    rear_track=37.5,
    front_tyre_d=17.0, front_tyre_w=7.0,
    rear_tyre_d=18.0, rear_tyre_w=9.0,
    rim_d=12.0,
    ground_clear=2.0,        # underside of chassis plate
    plate_t=1.6,             # 7075-T6 plate
    axle_d=2.0,              # rear axle, silver steel
    stub_d=2.0,              # front stub axles
    bearing_od=5.0, bearing_w=2.5,   # MR52ZZ 2x5x2.5
    kingpin_y=13.5,
    motor_d=8.5, motor_l=20.0,       # 8520 coreless
    gear_module=0.3, pinion_t=8, spur_t=40,
    body_wall=0.8,
)
P["front_axle_z"] = P["front_tyre_d"] / 2
P["rear_axle_z"] = P["rear_tyre_d"] / 2
P["plate_top"] = P["ground_clear"] + P["plate_t"]
P["gear_cd"] = P["gear_module"] * (P["pinion_t"] + P["spur_t"]) / 2  # 8.4 mm
P["motor_x"] = P["wheelbase"] - P["gear_cd"]

WB = P["wheelbase"]
Z0 = P["ground_clear"]
ZT = P["plate_top"]

# Electronics envelopes (L along X, W along Y, H along Z) - verify against the
# actual parts you buy; they are fit-check volumes, not supplier models.
ELEC = {
    "servo":   dict(x=7.5,  l=14.0, w=20.0, h=7.0,  z=ZT, colour="#2b2b2b",
                    label="Micro linear servo 1.5-2 g (20x14x7 envelope)"),
    "battery": dict(x=22.0, l=30.0, w=20.0, h=5.0,  z=ZT, colour="#c9a227",
                    label="LiPo 1S 502030 ~250 mAh (30x20x5)"),
    "esc":     dict(x=38.0, l=12.7, w=10.2, h=2.0,  z=ZT + 5.0, colour="#1b5e20",
                    label="DRV8838 single H-bridge (12.7x10.2)"),
    "mcu":     dict(x=53.3, l=17.8, w=21.0, h=3.5,  z=ZT + 0.6, colour="#0d47a1",
                    label="Seeed XIAO ESP32-S3 (21x17.8)"),
}


def box(x0, x1, y0, y1, z0, z1):
    return (cq.Workplane("XY")
            .box(x1 - x0, y1 - y0, z1 - z0, centered=False)
            .translate((x0, y0, z0)))


def cyl_y(d, y0, y1, x, z):
    """Cylinder whose axis runs along Y."""
    return (cq.Workplane("XZ").circle(d / 2).extrude(-(y1 - y0))
            .translate((x, y0, z)))


def cyl_z(d, z0, z1, x, y):
    return cq.Workplane("XY").circle(d / 2).extrude(z1 - z0).translate((x, y, z0))


# ------------------------------------------------------------ chassis plate
PLATE_HOLES = [  # M1.4 clearance holes (x, y)
    (-1.0, 8.5), (-1.0, -8.5),            # front bulkhead
    (3.5, 0.0),                           # front body post
    (14.5, 11.6), (14.5, -11.6),          # servo strap
    (52.0, 11.6), (52.0, -11.6),          # rear body posts
    (72.4, 6.0), (72.4, -6.0), (80.6, 6.0), (80.6, -6.0),   # motor cradle
    (76.0, 12.5), (76.0, -12.5), (88.0, 12.5), (88.0, -12.5),  # towers
]


def chassis_plate():
    """Single CNC part: 1.6 mm 7075-T6, pocketed."""
    half = [  # (x, half-width) outline, mirrored about the centreline
        (-7.0, 7.0), (-7.0, 10.0), (-3.0, 12.0), (20.0, 12.8),
        (22.0, 13.2), (66.0, 13.2), (69.0, 13.5), (92.0, 13.5),
        (94.0, 11.0), (94.0, 6.0),
    ]
    pts = [(x, y) for x, y in half] + [(x, -y) for x, y in reversed(half)]
    plate = (cq.Workplane("XY").polyline(pts).close()
             .extrude(P["plate_t"]).translate((0, 0, Z0)))
    plate = plate.edges("|Z").fillet(0.8)

    # weight-saving pockets under the battery (it sits on the lands between)
    for (x0, x1) in [(25.0, 35.0), (39.0, 49.0)]:
        pocket = (cq.Workplane("XY").center((x0 + x1) / 2, 0)
                  .slot2D(x1 - x0, 9.0, 0).extrude(P["plate_t"] + 1)
                  .translate((0, 0, Z0 - 0.5)))
        plate = plate.cut(pocket)
    for hx, hy in PLATE_HOLES:
        plate = plate.cut(cyl_z(1.5, Z0 - 1, ZT + 1, hx, hy))
    # spur-gear window (gear dips below the plate top)
    plate = plate.cut(box(WB - 7.2, WB + 7.2, 8.9, 11.3, Z0 - 1, ZT + 1))
    return plate


# ---------------------------------------------------- rear bearing towers
def rear_towers():
    """Two CNC aluminium uprights carrying the MR52 bearings + motor cradle."""
    parts = None
    ax, az = WB, P["rear_axle_z"]
    for side in (1, -1):
        y0, y1 = (11.5, 13.5) if side > 0 else (-13.5, -11.5)
        t = box(73.0, 91.0, y0, y1, ZT, az + 3.2)
        t = t.edges("|Y").fillet(0.9)
        t = t.cut(cyl_y(P["bearing_od"], y0 - 1, y1 + 1, ax, az))
        parts = t if parts is None else parts.union(t)
    # motor cradle saddle (stops the 8520 can rotating); open on gear side
    mx = P["motor_x"]
    cradle = box(mx - 5.5, mx + 5.5, -11.2, 8.6, ZT, az - 1.5)
    cradle = cradle.cut(cyl_y(P["motor_d"] + 0.2, -12, 12, mx, az))
    cradle = cradle.cut(box(mx - 2.5, mx + 2.5, -9.0, 9.0, ZT - 0.1, ZT + 1.2))
    return parts.union(cradle)


# ---------------------------------------------- front bulkhead + steering
KP = P["kingpin_y"]
KP_ZLO, KP_ZHI = ZT + 1.3, ZT + 6.2      # knuckle sits between the lugs


def front_bulkhead():
    bh = box(-4.0, 0.8, -11.2, 11.2, ZT, ZT + 5.5)
    bh = bh.edges("|X").fillet(0.8)
    for side in (1, -1):
        y = side * KP
        yin = side * 11.2
        for z0 in (ZT, KP_ZHI + 0.1):          # lower + upper kingpin lugs
            lug = box(-1.5, 1.5, min(yin, y), max(yin, y), z0, z0 + 1.2)
            lug = lug.union(cyl_z(3.0, z0, z0 + 1.2, 0.0, y))
            lug = lug.union(box(-4.0, -1.5, min(yin, side * 12.2),
                                max(yin, side * 12.2), z0, z0 + 1.2))
            bh = bh.union(lug)
        web = box(-4.0, -2.1, min(yin, side * 12.2), max(yin, side * 12.2),
                  ZT, KP_ZHI + 1.3)
        bh = bh.union(web)
        bh = bh.cut(cyl_z(1.0, ZT - 1, ZT + 9, 0.0, y))  # 1 mm steel kingpin
    bh = bh.cut(box(-2.0, 0.9, -9.0, 9.0, ZT + 1.5, ZT + 4.0))  # lightening
    return bh


def knuckle(side):
    y = side * KP
    k = box(-1.5, 1.5, y - 1.3, y + 1.3, KP_ZLO, KP_ZHI)
    k = k.edges("|Z").fillet(0.5)
    k = k.cut(cyl_z(1.0, ZT, ZT + 9, 0.0, y))
    # steering arm toward the servo (rearward, inboard of the kingpin)
    arm = box(0.5, 6.4, y - side * 1.25 - 0.5, y - side * 1.25 + 0.5,
              ZT + 2.0, ZT + 3.0)
    yw = side * P["front_track"] / 2
    stub = cyl_y(P["stub_d"], min(y, yw + side * 3.0), max(y, yw + side * 3.0),
                 0.0, P["front_axle_z"])
    return k.union(arm).union(stub)


def tie_rod():
    return box(5.4, 6.6, -(KP - 1.25), KP - 1.25, ZT + 3.0, ZT + 3.8)


# ---------------------------------------------------------- drivetrain
def rear_axle():
    half = P["rear_track"] / 2 + 2.0
    return cyl_y(P["axle_d"], -half, half, WB, P["rear_axle_z"])


def spur_gear():
    """Simplified 40T m0.3 spur (pitch dia 12); reference only - buy a
    moulded POM gear."""
    pd = P["gear_module"] * P["spur_t"]
    g = cyl_y(pd + 2 * P["gear_module"], 9.3, 10.8, WB, P["rear_axle_z"])
    return g.cut(cyl_y(P["axle_d"], 9, 11, WB, P["rear_axle_z"]))


def pinion():
    pd = P["gear_module"] * P["pinion_t"]
    g = cyl_y(pd + 2 * P["gear_module"], 9.3, 10.8, P["motor_x"], P["rear_axle_z"])
    return g.cut(cyl_y(0.8, 9, 11, P["motor_x"], P["rear_axle_z"]))


def motor():
    m = cyl_y(P["motor_d"], -11.0, 9.0, P["motor_x"], P["rear_axle_z"])
    shaft = cyl_y(0.8, 9.0, 11.0, P["motor_x"], P["rear_axle_z"])
    return m.union(shaft)


def bearings():
    out = None
    for y in (12.5, -12.5):
        b = cyl_y(P["bearing_od"], y - 1.25, y + 1.25, WB, P["rear_axle_z"])
        b = b.cut(cyl_y(P["axle_d"], y - 2, y + 2, WB, P["rear_axle_z"]))
        out = b if out is None else out.union(b)
    return out


# --------------------------------------------------------------- wheels
def wheel(d, w, rim_d, x, yc, z, side):
    """Returns (rim, tyre). Rim: CNC aluminium; tyre: moulded rubber/silicone."""
    y0, y1 = yc - w / 2, yc + w / 2
    tyre = cyl_y(d, y0, y1, x, z).cut(cyl_y(rim_d, y0 - 1, y1 + 1, x, z))
    rim = cyl_y(rim_d, y0 + 0.3, y1 - 0.3, x, z)
    if side > 0:
        d0, d1 = y1 - 1.5, y1 + 0.1
    else:
        d0, d1 = y0 - 0.1, y0 + 1.5
    rim = rim.cut(cyl_y(rim_d - 1.6, d0, d1, x, z))       # dished face
    for i in range(5):                                    # 5 spoke windows
        a = math.radians(i * 72 + 36)
        cx, cz = x + 3.4 * math.cos(a), z + 3.4 * math.sin(a)
        rim = rim.cut(cyl_y(2.4, d0 - 2.0, d1 + 2.0, cx, cz))
    rim = rim.cut(cyl_y(P["axle_d"], y0 - 1, y1 + 1, x, z))
    return rim, tyre


def all_wheels():
    rims, tyres = [], []
    for side in (1, -1):
        s = "L" if side > 0 else "R"
        r, t = wheel(P["front_tyre_d"], P["front_tyre_w"], P["rim_d"], 0.0,
                     side * P["front_track"] / 2, P["front_axle_z"], side)
        rims.append(("rim_front_" + s, r))
        tyres.append(("tyre_front_" + s, t))
        r, t = wheel(P["rear_tyre_d"], P["rear_tyre_w"], P["rim_d"], WB,
                     side * P["rear_track"] / 2, P["rear_axle_z"], side)
        rims.append(("rim_rear_" + s, r))
        tyres.append(("tyre_rear_" + s, t))
    return rims, tyres


# ----------------------------------------------------------------- body
# Central fuselage (nose, monocoque, engine cover) - top line and plan.
FUSE_PROFILE = [
    (-26.0, 3.6), (-26.0, 5.0), (-12.0, 8.0), (2.0, 11.0), (14.0, 13.0),
    (20.0, 14.0), (30.0, 14.0), (36.0, 20.5), (44.0, 21.0),
    (60.0, 18.0), (76.0, 17.0), (92.0, 15.5), (96.0, 13.0), (96.0, 3.6),
]
FUSE_PLAN = [
    (-26.0, 3.0), (-12.0, 5.0), (0.0, 8.5), (8.0, 11.5), (22.0, 12.2),
    (34.0, 9.5), (60.0, 9.5), (68.0, 12.2), (92.0, 12.2), (96.0, 8.0),
]
# Sidepods - low and wide.
POD_PROFILE = [
    (24.0, 3.6), (24.0, 9.0), (28.0, 11.5), (50.0, 12.5), (66.0, 10.5),
    (72.0, 8.0), (72.0, 3.6),
]
POD_PLAN = [(24.0, 12.0), (28.0, 16.5), (54.0, 17.0), (66.0, 13.0), (72.0, 11.2)]


def _interp(pts, x):
    for (x0, v0), (x1, v1) in zip(pts, pts[1:]):
        if x0 <= x <= x1 and x1 > x0:
            return v0 + (v1 - v0) * (x - x0) / (x1 - x0)
    raise ValueError(x)


def ceiling_z(x, y=0.0):
    """Inside height of the shell at (x, y)."""
    zs = []
    if abs(y) <= _interp(FUSE_PLAN, x) - P["body_wall"]:
        zs.append(_interp(FUSE_PROFILE[1:-1], x))
    if POD_PLAN[0][0] <= x <= POD_PLAN[-1][0] and abs(y) <= _interp(POD_PLAN, x) - P["body_wall"]:
        zs.append(_interp(POD_PROFILE[1:-1], x))
    return max(zs) - P["body_wall"]


def _plan_solid(half, z0, z1, inset=0.0):
    pts = [(x, max(y - inset, 0.5)) for x, y in half]
    if half[0][1] > 1.0:   # closed-front plan (sidepods)
        pts[0] = (pts[0][0] + inset, pts[0][1])
    pts[-1] = (pts[-1][0] - inset, pts[-1][1])
    poly = pts + [(x, -y) for x, y in reversed(pts)]
    return (cq.Workplane("XY").polyline(poly).close()
            .extrude(z1 - z0).translate((0, 0, z0)))


def _side_solid(profile, width, inset=0.0):
    pts = [(x, z - inset) for x, z in profile]
    pts[0] = (profile[0][0] + inset, profile[0][1] - 1.0)
    pts[-1] = (profile[-1][0] - inset, profile[-1][1] - 1.0)
    pts[1] = (profile[1][0] + inset, profile[1][1] - inset)
    pts[-2] = (profile[-2][0] - inset, profile[-2][1] - inset)
    return (cq.Workplane("XZ").polyline(pts).close()
            .extrude(width / 2, both=True))


def _volume(inset):
    f = _plan_solid(FUSE_PLAN, ZT, 30, inset).intersect(_side_solid(FUSE_PROFILE, 60, inset))
    p = _plan_solid(POD_PLAN, ZT, 30, inset).intersect(_side_solid(POD_PROFILE, 60, inset))
    return f.union(p)


def body_shell():
    w = P["body_wall"]
    outer = _volume(0.0)
    try:
        outer = outer.edges("not |Z").fillet(0.5)
    except Exception:
        pass
    shell = outer.cut(_volume(w)).cut(box(-40, 120, -40, 40, ZT - 2, ZT))

    # cockpit opening
    shell = shell.cut(cq.Workplane("XY").center(25.0, 0).slot2D(12.0, 7.0, 0)
                      .extrude(20).translate((0, 0, ZT + 8)))
    # sidepod intakes
    for side in (1, -1):
        shell = shell.cut(box(23.0, 26.5, side * 12.8 - 2.2, side * 12.8 + 2.2,
                              ZT + 4.0, ZT + 7.4))
    # airbox intake
    shell = shell.cut(box(33.0, 36.5, -2.2, 2.2, 17.0, 19.2))
    # USB-C charge port in the left sidepod (XIAO connector faces +Y)
    shell = shell.cut(box(58.0, 66.0, 12.0, 18.0, ZT + 0.3, ZT + 4.6))

    # clearance: front suspension zone, bulkhead, rear towers, axle
    shell = shell.cut(box(-5.0, 7.0, -16.0, 16.0, ZT - 1, ZT + 6.6))
    shell = shell.cut(box(-4.4, 2.4, -14.5, 14.5, ZT - 1, KP_ZHI + 1.6))
    for side in (1, -1):
        y0, y1 = (11.2, 14.0) if side > 0 else (-14.0, -11.2)
        shell = shell.cut(box(72.6, 91.4, y0, y1, ZT - 1, P["rear_axle_z"] + 3.6))
    shell = shell.cut(cyl_y(4.0, -20, 20, WB, P["rear_axle_z"]))

    # front wing: main plane, flap, endplates, pylons into the nose
    fw = box(-28.0, -20.0, -22.0, 22.0, 2.4, 3.4)
    fw = fw.union(box(-23.0, -19.0, -22.0, 22.0, 4.0, 4.9))
    for side in (1, -1):
        fw = fw.union(box(-28.0, -18.0, side * 22.0 - 0.4, side * 22.0 + 0.4, 2.4, 7.0))
    fw = fw.union(box(-24.0, -20.0, -2.0, 2.0, 3.4, 6.2))
    shell = shell.union(fw)

    # rear wing: main plane, flap, endplates, centre pylon
    rw = box(94.0, 102.0, -17.0, 17.0, 18.5, 19.7)
    rw = rw.union(box(97.0, 102.0, -17.0, 17.0, 20.6, 21.6))
    for side in (1, -1):
        rw = rw.union(box(93.5, 102.0, side * 17.0 - 0.4, side * 17.0 + 0.4, 12.5, 22.0))
    rw = rw.union(box(93.5, 96.0, -0.8, 0.8, 11.0, 18.6))
    shell = shell.union(rw)

    # magnet bosses hanging from the ceiling above each body post
    for (x, y) in BODY_POSTS:
        top = ceiling_z(x, y) + w
        shell = shell.union(cyl_z(2.6, post_top(x, y) + 0.1, top, x, y)
                            .cut(cyl_z(1.6, post_top(x, y), post_top(x, y) + 1.1, x, y)))
    return shell


def helmet():
    return cq.Workplane("XY").sphere(3.1).translate((26.0, 0, 15.0))


def halo():
    hoop = box(19.6, 20.8, -0.6, 0.6, 14.05, 17.6)
    ring = (cq.Workplane("XY").ellipse(6.0, 4.8).extrude(1.0)
            .cut(cq.Workplane("XY").ellipse(5.0, 3.8).extrude(1.0))
            .translate((26.5, 0, 17.0)))
    ring = ring.cut(box(26.5, 40, -6, 6, 16.5, 18.5))
    for side in (1, -1):
        ring = ring.union(box(26.5, 29.8, side * 4.4 - 0.4, side * 4.4 + 0.4, 14.05, 18.0))
    return hoop.union(ring)


BODY_POSTS = [(3.5, 0.0), (52.0, 11.6), (52.0, -11.6)]


def post_top(x, y):
    return ceiling_z(x, y) - 1.2   # 2x 1.5x1 mm magnets meet in the gap


def body_posts():
    """Printed posts; the shell is held by 1.5x1 mm N52 magnet pairs."""
    out = None
    for (x, y) in BODY_POSTS:
        top = post_top(x, y)
        p = cyl_z(2.4, ZT, top, x, y)
        p = p.cut(cyl_z(1.6, top - 1.0, top + 0.1, x, y))   # 1.5x1 magnet
        p = p.cut(cyl_z(1.2, ZT - 0.1, ZT + 3.0, x, y))     # M1.4 screw
        out = p if out is None else out.union(p)
    return out


# ------------------------------------------------------- electronics boxes
def elec_box(e):
    return box(e["x"], e["x"] + e["l"], -e["w"] / 2, e["w"] / 2, e["z"], e["z"] + e["h"])


# ---------------------------------------------------------------- build
def build():
    rims, tyres = all_wheels()
    parts = [
        ("chassis_plate", chassis_plate(), "#b0b7bf", "CNC 7075-T6, 1.6 mm"),
        ("rear_towers", rear_towers(), "#8f98a3", "CNC 6061-T6"),
        ("front_bulkhead", front_bulkhead(), "#8f98a3", "CNC 6061-T6"),
        ("knuckle_L", knuckle(1), "#5f6b78", "CNC 6061 / SLA tough resin"),
        ("knuckle_R", knuckle(-1), "#5f6b78", "CNC 6061 / SLA tough resin"),
        ("tie_rod", tie_rod(), "#5f6b78", "0.8 mm steel wire / printed link"),
        ("rear_axle", rear_axle(), "#d0d0d0", "2 mm silver steel"),
        ("bearings", bearings(), "#e0e0e0", "2x MR52ZZ"),
        ("spur_40T", spur_gear(), "#f5f5f5", "m0.3 40T POM"),
        ("pinion_8T", pinion(), "#c49a3a", "m0.3 8T brass"),
        ("motor_8520", motor(), "#9e9e9e", "8520 coreless, 3.7 V"),
        ("body_posts", body_posts(), "#e8e8e8", "SLA resin"),
        ("body_shell", body_shell(), "#eef1f4", "SLA resin, 0.8 mm wall"),
        ("halo", halo(), "#1a1a1a", "SLA resin"),
        ("helmet", helmet(), "#1e5aa8", "SLA resin"),
    ]
    for name, solid in rims:
        parts.append((name, solid, "#c0c6cc", "CNC 6061 rim"))
    for name, solid in tyres:
        parts.append((name, solid, "#151515", "Shore 30A silicone / rubber"))
    for key, e in ELEC.items():
        parts.append((key, elec_box(e), e["colour"], e["label"]))
    return parts


def main(out_dir):
    os.makedirs(out_dir, exist_ok=True)
    step_dir = os.path.join(out_dir, "step")
    stl_dir = os.path.join(out_dir, "stl")
    os.makedirs(step_dir, exist_ok=True)
    os.makedirs(stl_dir, exist_ok=True)

    parts = build()
    assy = cq.Assembly(name="VEXAR_143")
    report = []
    for name, wp, colour, note in parts:
        shape = wp.val() if len(wp.vals()) == 1 else cq.Compound.makeCompound(wp.vals())
        cq.exporters.export(wp, os.path.join(step_dir, f"{name}.step"))
        cq.exporters.export(wp, os.path.join(stl_dir, f"{name}.stl"),
                            tolerance=0.02, angularTolerance=0.15)
        c = colour.lstrip("#")
        rgb = tuple(int(c[i:i + 2], 16) / 255 for i in (0, 2, 4))
        assy.add(wp, name=name, color=cq.Color(*rgb))
        bb = shape.BoundingBox()
        report.append(dict(part=name, note=note, volume_mm3=round(shape.Volume(), 1),
                           bbox=[round(v, 2) for v in (bb.xmin, bb.xmax, bb.ymin,
                                                       bb.ymax, bb.zmin, bb.zmax)]))
    assy.save(os.path.join(out_dir, "VEXAR_143_assembly.step"))
    assy.save(os.path.join(out_dir, "VEXAR_143_assembly.glb"))

    allbb = assy.toCompound().BoundingBox()
    summary = dict(
        scale=f"1:{SCALE}",
        overall_mm=dict(length=round(allbb.xlen, 1), width=round(allbb.ylen, 1),
                        height=round(allbb.zlen, 1)),
        full_size_equivalent_m=dict(length=round(allbb.xlen * SCALE / 1000, 2),
                                    width=round(allbb.ylen * SCALE / 1000, 2),
                                    height=round(allbb.zlen * SCALE / 1000, 2)),
        params=P, parts=report)
    with open(os.path.join(out_dir, "report.json"), "w") as f:
        json.dump(summary, f, indent=2)
    print(json.dumps(summary["overall_mm"]), json.dumps(summary["full_size_equivalent_m"]))
    return summary


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(__file__), "..", "out"))
