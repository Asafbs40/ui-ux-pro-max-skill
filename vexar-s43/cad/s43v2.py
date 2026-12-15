"""
VEXAR S-43 v2 - buildable 1:43 FPV rally chassis (CadQuery).

Engineering brief (v1 review): v1 was a styling model. v2 is drawn from purchasable
parts with verified dimensions, a drivetrain that physically fits a 15 mm tyre, a
real linear-servo steering linkage, room for every component inside a scale
WRC-class shell, and the wiring drawn.

Architecture (decisions and why):
  * PCB IS THE CHASSIS. 1.6 mm FR4, matte-black mask, immersion silver. It is the
    structure, the wiring harness (DRV8833 driver, power switch, servo/battery/LED
    pads all routed in copper) and the brand plate underneath: the VEXAR eagle
    lockup and chassis number are exposed silver copper on black, teal UV print. Made by any PCB
    fab, assembled by machine. FR4, not carbon: carbon detunes 2.4 GHz.
  * WORM FINAL DRIVE 14:1. A two-stage spur train cannot fit: with a Ø15 tyre the
    rear axle passes through the plane of the intermediate big gear (r 6.3 > centre
    distance 5.1). One m0.3 worm over a 14T POM wheel gives 14:1, leaves 5.1 mm under
    the gear, and self-locks (drag brake on lift-off), as Turbo Racing 1:76 does.
    Motor 8520 lies lengthwise behind the axle, in the rear overhang.
  * ADJUSTABLE WHEELBASE 59-66 (7 mm). The rear pod (motor, worm, axle, tail plate,
    rear lamps, rear magnets) slides along the PCB: its worm well runs in an open channel
    in the PCB, its 3 mounts run in 7 mm slots, screws from underneath, a silver scale on the
    underside. One chassis for 1:43 shells from Impreza/Celica (~59) to long GTs (66).
    VEXAR_WB / VEXAR_REAR_OH / VEXAR_BODY_STL select the build.
  * ISOLATED REAR POD (Mini-Z layout). MJF PA12 gearbox carrying the motor ahead of
    the axle (offset right), the worm, the axle and MR52 bearings that sit inside
    the wheels. It floats on 3 rubber-isolated M1.4 mounts: compliance and NVH
    isolation without the length a hinged pod needs (the reference shell's rear
    wall is at X~78-81, a hinge and a rear-mounted 8520 do not fit).
  * SLIDING-PILLAR FRONT (Mini-Z principle). Ø1 steel kingpin inside the wheel,
    knuckle slides on it against a coil spring: steering pivot and suspension in
    one part, scrub radius 3.1 mm.
  * LINEAR SERVO STEERING. Spektrum SPMSA2005 (16 x 15 x 8.2, 9.1 mm stroke,
    1S) lies across the car; its slider drives a rack bar, two tie rods, Ackermann
    arms. Firmware limits travel to ±2.6 mm = ±25 deg.
  * COCKPIT MODULE (MJF PA12): traps the 1S cell lengthwise on the left, beside the
    motor, carries the XIAO ESP32S3 Sense flat above it, holds the camera at
    driver-eye height on a 75 mm flex (lens over the cowl line), and ends in a
    vertical antenna spine (vertical polarisation, RF-transparent).
  * FITTED TO THE REFERENCE SHELL V2.stl: wheel arches measured at Y 26.25 and
    ~87.8 (wheelbase 61.5), arch centres z 7.3-8.4 (axle 7.5), roof inner 29.2-29.7,
    side inner 16.9-17.6, front inner wall X -13.2 (at y 12) .. -17.9 (centre).

Coordinates (mm): X 0 at the front axle, + rearward; Y + = left; Z 0 = ground.
Run:  python s43v2.py [out_dir]
"""
import json
import math
import os
import sys

import cadquery as cq

import gears
import vexar_s43 as v1
from vexar_s43 import box, cyl_x, cyl_y, cyl_z, rod, poly_plate, mirror_y, union_all, text_solid, mark_solid, face_plane

# Official brand outlines (eagle, VEXAR wordmark, lockup with checker streaks), vectorised from ../brand/src by brand_vec.py
with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "brand_vec.json")) as _f:
    BRAND = json.load(_f)


def brand_solid(key, origin, x_dir, normal, width, depth, scale_ref=None):
    """Brand outline `key` as a solid `depth` thick on the plane (origin, x_dir, normal); `width` is the
    width of the whole artwork (or of the group named by scale_ref, for the lockup layers)."""
    out = []
    for ext, holes in BRAND[key]:
        pts = [(u * width, v * width) for u, v in ext]
        sol = face_plane(origin, x_dir, normal).polyline(pts).close().extrude(-depth)
        for h in holes:
            if len(h) > 2:
                sol = sol.cut(face_plane(origin, x_dir, normal).polyline([(u * width, v * width) for u, v in h]).close()
                              .extrude(-depth * 3, both=True))
        out.append(sol)
    return union_all(out)


WB_NOM = 61.5                   # measured from the reference shell's arches (V2.stl)
WB_RANGE = (59.0, 66.0)         # 7 mm: the rear pod slides in PCB slots -> fits 1:43 shells from ~59 to 66
WB = float(os.environ.get("VEXAR_WB", WB_NOM))
assert WB_RANGE[0] - 1e-6 <= WB <= WB_RANGE[1] + 1e-6, f"wheelbase {WB} outside {WB_RANGE}"
REAR_OH = float(os.environ.get("VEXAR_REAR_OH", 14.5))   # axle -> rear lamp board (per shell)
YF_STL = 26.25                  # front axle position in the shell STL (its Y)
AZ = v1.AZ                      # 7.5, tyre Ø15
TRACK_F, TRACK_R = 33.0, 37.0        # front 33: tyre tucks 1 mm inside the arch lip -> full lock + bump clear
TYRE_W = 5.5

# ---------------------------------------------------------------- PCB chassis
PCB_Z0, PCB_T = 3.6, 1.6
PCB_Z1 = PCB_Z0 + PCB_T
KP_Y = TRACK_F / 2 - 3.1        # 13.4: kingpin inside the wheel, scrub radius 3.1
PCB_HALF = [                    # outline, left half, front to rear
    (-12.4, 0.0), (-12.4, 8.0), (-11.0, 10.6), (-8.4, 10.6), (-6.0, 10.6),
    (-2.2, 10.6), (-2.0, 12.6), (-1.5, 14.1), (1.5, 14.1), (2.0, 12.6), (2.2, 10.6),
    (8.6, 10.6), (9.6, 12.2), (21.6, 12.2), (22.6, 16.0), (49.6, 16.0), (50.4, 12.8),
    (71.0, 12.8), (71.0, 0.0),
]
# Rear pod: 3 rubber-isolated M1.4 mounts, positions relative to the rear axle. Each runs in a
# 7 mm slot in the PCB; the screws go in from underneath (wafer heads), so the wheelbase is
# set with the car upside down: loosen 3 screws, slide, read the silver scale, tighten.
POD_REL = [(-22.2, -9.6), (3.0, -3.6), (3.0, 10.6)]          # (x - WB, y)
POD_MOUNTS = [(WB + dx, y) for dx, y in POD_REL]
POD_SLOTS = [(WB_RANGE[0] + dx, WB_RANGE[1] + dx, y) for dx, y in POD_REL]
PCB_HOLES = [(-11.0, 3.2), (-11.0, -3.2), (-4.4, 8.6), (-4.4, -8.6),          # crash box / bulkhead
             (22.0, 15.2), (24.6, -6.4), (56.2, 11.6), (56.2, -2.6)]          # cockpit legs
KP_HOLES = [(0.0, KP_Y), (0.0, -KP_Y)]


def sym(half):
    """Left-half outline (first and last points on y=0) -> closed symmetric outline."""
    return half + [(x, -y) for x, y in reversed(half)][1:-1]


def pcb():
    p = poly_plate(sym(PCB_HALF), PCB_Z0, PCB_Z1)
    # gear-well channel, open at the rear: the pod's worm well runs in it (lateral guide)
    p = p.cut(box(WB_RANGE[0] - 4.7, 80, MOTOR_Y - 3.8, MOTOR_Y + 3.4, PCB_Z0 - 1, PCB_Z1 + 1))
    for x0, x1, y in POD_SLOTS:
        p = p.cut(cq.Workplane("XY").center((x0 + x1) / 2, y).slot2D(x1 - x0 + 1.5, 1.5, 0)
                  .extrude(PCB_T + 2).translate((0, 0, PCB_Z0 - 1)))
    for x, y in PCB_HOLES:
        p = p.cut(cyl_z(1.5, PCB_Z0 - 1, PCB_Z1 + 1, x, y))
    for x, y in KP_HOLES:
        p = p.cut(cyl_z(1.0, PCB_Z0 - 1, PCB_Z1 + 1, x, y))
    for y in (6.6, -6.6):                                                         # front magnet studs: hex-key access
        p = p.cut(cyl_z(2.3, PCB_Z0 - 1, PCB_Z1 + 1, MAG_F_X, y))
    return p


def pcb_mask_edges():
    """Thin plated edge ring around the outline (visual: silver edge, castellated feel)."""
    return None


# underside branding. Board finish: immersion silver (whole board) so the exposed copper reads as the chrome
# eagle; the checker streaks + stripes are exposed silver too (fab review: JLCPCB/PCBWay silkscreen is
# white/black/yellow only, no teal). Optional teal = post-fab pad print, not part of the board order.
GOLD_T = 0.05
LASER_D = 0.05                   # MJF PA12 markings: fibre-laser marked after print (MJF needs >=0.5 mm strokes)
TEAL_T = 0.03
LOCKUP_W, LOCKUP_X0 = 25.0, 25.8         # lockup 25 wide across the car, its VEXAR edge at x 25.8 (rear of hole 24.6)


def _lockup_origin():
    h = LOCKUP_W * BRAND["_lockup_aspect"]
    return (LOCKUP_X0 + h / 2, 0.0, PCB_Z0)          # image up = +x (rear) on the underside plane


def underside_gold():
    """Exposed silver: the eagle + VEXAR lockup, model/serial text, the wheelbase scale."""
    z = PCB_Z0
    o = (0, 0, -1)
    items = [
        brand_solid("lockup_eagle", _lockup_origin(), (0, 1, 0), o, LOCKUP_W, -GOLD_T),
        brand_solid("lockup_word", _lockup_origin(), (0, 1, 0), o, LOCKUP_W, -GOLD_T),
        text_solid("S-43", (42.0, 7.5, z), (0, 1, 0), o, 2.4, -GOLD_T),
        text_solid("No. 001", (46.5, -7.0, z), (0, 1, 0), o, 2.0, -GOLD_T),
        text_solid("ENGINEERED IN ISRAEL", (50.2, 0.0, z), (0, 1, 0), o, 1.25, -GOLD_T, bold=False),
        text_solid("WHEELBASE", (65.0 - 0.5, 4.2, z), (0, 1, 0), o, 0.9, -GOLD_T, bold=False),
        text_solid("VEXAR RACING", (-8.3, 0.0, z), (0, 1, 0), o, 1.4, -GOLD_T, bold=False),
    ]
    # wheelbase scale beside the left rear slot: the screw head is the pointer
    dx, ys = POD_REL[2]
    for k in range(int((WB_RANGE[1] - WB_RANGE[0]) * 2) + 1):
        wb = WB_RANGE[0] + k * 0.5
        x = wb + dx
        long_ = abs(wb - round(wb)) < 1e-6
        items.append(box(x - 0.08, x + 0.08, ys - 3.0 + (0 if long_ else 0.6), ys - 1.7, z - GOLD_T, z))
        if long_ and int(round(wb)) % 2 == 0:
            items.append(text_solid(str(int(round(wb))), (x, ys - 4.4, z), (0, 1, 0), o, 0.9, -GOLD_T, bold=False))
    xn = WB_NOM + dx                                      # reference-shell mark
    items.append(box(xn - 0.25, xn + 0.25, ys - 2.0, ys - 1.7, z - GOLD_T, z))
    return union_all(items)


def underside_teal():
    """Exposed immersion silver (fab baseline): the lockup's checker streaks and two racing stripes.
    Teal is an optional post-fab pad print over the same shapes; the board house cannot print teal."""
    z = PCB_Z0
    items = [brand_solid("lockup_checks", _lockup_origin(), (0, 1, 0), (0, 0, -1), LOCKUP_W, -TEAL_T)]
    for y in (12.2, -12.2):
        items.append(box(37.0, 52.4, y - 0.3, y + 0.3, z - TEAL_T, z))
    for y in (6.4, -6.4):
        items.append(box(-7.6, 1.0, y - 0.2, y + 0.2, z - TEAL_T, z))
    return union_all(items)


SKIDS = [(-10.8, 0.0), (17.0, 9.0), (17.0, -9.0), (52.8, 4.4), (52.8, -4.4), (69.6, 3.4)]
SKID_H = 0.8                     # proud of the PCB: clears the pod screw heads (0.6)


def skid_buttons():
    """POM wear buttons, 0.8 proud: the track touches these, never the silver or the screw heads."""
    return union_all(cyl_z(2.6, PCB_Z0 - SKID_H, PCB_Z0, x, y).faces("<Z").edges().fillet(0.3) for x, y in SKIDS)


# ---------------------------------------------------------------- PCB components (top side)
def pcb_components():
    """DRV8833 (WQFN-16 4x4, both bridges paralleled = 3 A), power switch, battery
    JST-PH, servo/LED pads, bulk caps. Drawn as their real envelopes."""
    z = PCB_Z1
    parts = {
        "drv8833": box(29.8, 33.8, -9.0, -5.0, z, z + 0.8),           # 0.8 high: the motor can passes over it
        "cap_bulk": box(26.0, 29.5, -8.0, -5.2, z, z + 1.9),          # 220 uF polymer tantalum, case B, motor rail
        "buckboost": box(24.8, 27.8, -12.6, -10.6, z, z + 0.9).union(box(28.0, 30.0, -12.6, -10.6, z, z + 1.0)),  # TPS63802 + 2x2 inductor
        "cap_esp": box(25.6, 28.8, -10.0, -8.4, z, z + 1.6),
        "switch": box(28.0, 34.7, -16.0, -13.4, z, z + 1.5),           # SS-12D07-class slide switch at the sill
        "batt_pads": box(55.8, 56.8, 2.2, 6.2, z, z + 0.05),          # PCB side of the cell connector
    }
    return parts


def button_screws():
    """Grade-5 titanium M1.4 button-head screws (Ø2.5 head, 0.9 hex) on the visible faces:
    front bulkhead, cockpit legs (the crash box and the spine leg are screwed from below)."""
    spots = [(-4.4, 8.6, KP_TOP), (-4.4, -8.6, KP_TOP)] + [(x, y, DECK_Z + DECK_T) for x, y in (LEGS[0], LEGS[1], LEGS[3])]   # crash box + spine leg: from below
    out = []
    for x, y, z in spots:
        h = cyl_z(2.5, z, z + 0.7, x, y).faces(">Z").edges().fillet(0.3)
        h = h.cut(cq.Workplane("XY").polygon(6, 0.9 / math.cos(math.pi / 6)).extrude(0.5).translate((x, y, z + 0.35)))
        out.append(h)
    return union_all(out)


def pcb_passives():
    """0402/0603 resistors and MLCCs around the driver and the regulator (real envelopes)."""
    z = PCB_Z1
    spots = [(34.6, -5.6, 0), (34.6, -6.8, 0), (36.4, -5.6, 0), (36.4, -6.8, 0),
             (31.0, -10.4, 0), (32.6, -10.4, 0), (31.0, -11.6, 0), (32.6, -11.6, 0), (24.6, -9.0, 1)]
    out = []
    for x, y, rot in spots:
        dx, dy = (0.8, 0.4) if rot == 0 else (0.4, 0.8)
        out.append(box(x - dx, x + dx, y - dy, y + dy, z, z + 0.45))
    return union_all(out)


def switch_knob():
    return box(30.6, 32.0, -16.6, -16.0, PCB_Z1 + 0.4, PCB_Z1 + 1.1)


# ---------------------------------------------------------------- front: crash box, lights, bulkhead
LED_X = -12.2


def crash_box():
    """MJF PA12 front crash structure: carries the lamp board and the two front magnets."""
    z0 = PCB_Z1
    half = [(-12.4, 0), (-12.4, 8.0), (-11.0, 10.6), (-8.6, 10.6), (-8.6, 0)]
    base = poly_plate(sym(half), z0, z0 + 1.4)
    posts = union_all(cyl_z(CUP_D, z0, MAG_F_BOSS, MAG_F_X, y) for y in MAG_F_Y)       # M2 thread-formed bosses
    cb = base.union(posts)
    for y in MAG_F_Y:
        cb = cb.cut(cyl_z(2.0, z0 - 1, MAG_F_BOSS + 1, MAG_F_X, y))                   # M2 (thread drawn at major Ø)
    for x, y in [(-11.0, 3.2), (-11.0, -3.2)]:
        cb = cb.cut(cyl_z(1.5, z0 - 1, z0 + 5, x, y))
    cb = cb.cut(box(LED_X - 0.05, LED_X + 0.85, -12.05, 12.05, z0 + 0.6, z0 + 2))          # lamp-board slot
    cb = cb.cut(brand_solid("wordmark", (-10.4, 0.0, z0 + 1.4), (0, 1, 0), (0, 0, 1), 8.2, LASER_D))        # laser-marked wordmark
    return cb


def lamp_board_front():
    """0.8 mm FR4 lamp board standing on the crash box, 2x side-view white LEDs per side,
    behind the body's headlamp lenses (y 9-15.2, z 10-12.2)."""
    return box(LED_X, LED_X + 0.8, -12.0, 12.0, PCB_Z1 + 0.6, 11.8)


def leds_front():
    return union_all(box(LED_X - 0.6, LED_X, s * 11.0 - 0.8, s * 11.0 + 0.8, 10.2, 11.2) for s in (1, -1))


MAG_D, MAG_T = 3.0, 1.5
# Height-adjustable magnet studs, so one chassis fits shells of different heights.
# Each N52 magnet sits in a knurled aluminium cup (teal anodised, Ø4.4 x 2.0) pressed on an M2 x 0.4
# stainless stud with a 0.9 hex socket in its lower end. The stud runs in an M2 thread formed in a
# PA12 boss (friction holds it; a drop of low-strength threadlocker once set). 0.4 mm per turn.
# Set it with the body ON, from underneath: a 0.9 hex key through the PCB hole (front) or
# straight up under the tail plate (rear), turn until the magnet just touches the strike plate.
CUP_D, CUP_H = 4.4, 2.0
MAG_F_X, MAG_F_Y = -9.1, (6.6, -6.6)               # cup clears the lamp board at the lowest setting
MAG_R_X, MAG_R_Y = WB + 10.5, (9.6, -9.6)                    # rides on the pod
MAG_F_BOSS = 11.6                    # boss top = cup seat at the lowest setting
MAG_F_STUD = MAG_F_BOSS - PCB_Z0     # 8.0: at the lowest setting its end is flush with the PCB underside
MAG_R_BOSS = (12.0, 15.6)                                    # tail plate is 14.4..15.6; boss, hangs under the tail plate
MAG_R_STUD = 10.0
MAG_ENGAGE = 2.0                     # minimum thread engagement (5 turns)
MAG_F_RANGE = (MAG_F_BOSS + CUP_H, MAG_F_BOSS - MAG_ENGAGE + MAG_F_STUD + CUP_H)        # 13.6 .. 19.6
MAG_R_RANGE = (MAG_R_BOSS[1] + CUP_H, MAG_R_BOSS[1] - MAG_ENGAGE + MAG_R_STUD + CUP_H)          # 17.6 .. 25.6
MAG_GAP = 0.15                       # magnet top to strike plate, so the shell lifts off cleanly
STRIKE_T = 0.5                       # 0.5 mm steel disc bonded in the shell


def _shell_low(x, y, r=1.9):
    """Lowest point of the shell's inner surface over a disc of radius r (ray cast up)."""
    import numpy as np
    m = body_mesh()
    pts = [(x, y)] + [(x + r * math.cos(a), y + r * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 8, endpoint=False)]
    zs = []
    for px, py in pts:
        loc, _, _ = m.ray.intersects_location(np.array([[px, py, 5.0]]), np.array([[0, 0, 1.0]]))
        if len(loc):
            zs.append(float(np.min(loc[:, 2])))
    return min(zs), max(zs)


def fit_magnet_heights():
    """Magnet tops for the current shell: just under its strike plates, clipped to the stud range.
    VEXAR_MAG_F_Z / VEXAR_MAG_R_Z override (what you set by hand on the car)."""
    out = {}
    for key, x, y, rng in (("F", MAG_F_X, MAG_F_Y[0], MAG_F_RANGE), ("R", MAG_R_X, MAG_R_Y[0], MAG_R_RANGE)):
        env = os.environ.get(f"VEXAR_MAG_{key}_Z")
        if env:
            z = float(env)
        else:
            try:
                lo, _ = _shell_low(x, y)
                z = math.floor((lo - STRIKE_T - MAG_GAP) * 10) / 10
            except Exception:
                z = (rng[0] + rng[1]) / 2
        out[key] = min(max(z, rng[0]), rng[1])
        out[key + "_raw"] = z
    return out



def magnet_studs(x, ys, z1, stud_len):
    """M2 stud (thread drawn as 0.4 mm grooves, hex socket below) + knurled teal cup."""
    studs, cups = [], []
    for y in ys:
        cb = z1 - CUP_H
        st = cyl_z(2.0, cb - stud_len, cb, x, y)
        for i in range(int(stud_len / 0.4)):
            zc = cb - stud_len + 0.2 + i * 0.4
            st = st.cut(cyl_z(2.4, zc - 0.07, zc + 0.07, x, y).cut(cyl_z(1.7, zc - 1, zc + 1, x, y)))
        hexs = cq.Workplane("XY").polygon(6, 0.9 / math.cos(math.pi / 6)).extrude(0.9).translate((x, y, cb - stud_len - 0.01))
        studs.append(st.cut(hexs))
        cup = cyl_z(CUP_D, cb, z1, x, y).cut(cyl_z(MAG_D + 0.05, z1 - MAG_T, z1 + 1, x, y))
        for k in range(16):
            a = k * 2 * math.pi / 16
            cup = cup.cut(cyl_z(0.35, cb + 0.3, z1 + 1, x + CUP_D / 2 * math.cos(a), y + CUP_D / 2 * math.sin(a)))
        cups.append(cup.faces(">Z").edges().fillet(0.15) if True else cup)
    return union_all(studs), union_all(cups)


def magnets_front():
    return union_all(cyl_z(MAG_D, MAG_F_Z1 - MAG_T, MAG_F_Z1, MAG_F_X, y) for y in MAG_F_Y)


def mag_studs_front():
    return magnet_studs(MAG_F_X, MAG_F_Y, MAG_F_Z1, MAG_F_STUD)


def front_bulkhead():
    """MJF PA12 bridge: carries the top of both kingpins (the upper 'arm' of the
    sliding pillar) and the servo's front stop. Two M1.4 screws into the PCB."""
    z0, zt = PCB_Z1, KP_TOP
    legs = union_all(box(-5.4, -3.4, s * 7.8, s * 9.6, z0, zt) if s > 0 else box(-5.4, -3.4, -9.6, -7.8, z0, zt)
                     for s in (1, -1))
    # arm reaching into each wheel to the kingpin top, at z KP_TOP-KP_ARM_T .. KP_TOP
    arms = []
    for s in (1, -1):
        pts = [(-5.4, s * 7.8), (-5.4, s * 9.6), (-1.0, s * (KP_Y - 1.0)), (-1.0, s * (KP_Y + 0.9)),
               (1.0, s * (KP_Y + 0.9)), (1.0, s * (KP_Y - 1.2)), (-3.4, s * 7.8)]
        arms.append(poly_plate(pts, zt - KP_ARM_T, zt))
    bridge = box(-5.4, -3.4, -9.6, 9.6, zt - 1.2, zt)
    b = legs.union(bridge).union(union_all(arms))
    for s in (1, -1):
        b = b.cut(cyl_z(1.0, zt - 2, zt + 1, 0.0, s * KP_Y))
        b = b.cut(cyl_z(1.5, z0 - 1, zt + 1, -4.4, s * 8.6))
    b = b.cut(mark_solid((-4.4, 0.0, zt), (0, 1, 0), (0, 0, 1), 2.4, LASER_D))   # laser mark
    return b


# ---------------------------------------------------------------- sliding-pillar front suspension
KP_TOP = 12.1                    # kingpin top (in the bulkhead arm); inside rim cavity (AZ + 4.8 = 12.3)
KP_ARM_T = 1.0                   # bulkhead arm thickness over the kingpin (MJF min wall 0.8)
KN_Z = (5.5, 9.3)                # knuckle slides on the kingpin; bottom = droop stop (0.3 above the PCB)
SEAT_Z, SEAT_R = 8.8, 0.85       # spring pocket in the knuckle top (bush top = spring seat)
# v2.1 spring (machine-element-sizing): music wire 0.12, D 1.42 (OD 1.54), 5 active, closed ends.
# k 0.148 N/mm; free 2.73, installed 2.3 at the droop stop = 0.063 N preload = the corner load, so the car
# rides at the drawn height. Bump is limited by the rim cavity reaching the kingpin PCB tab at ~0.8 mm,
# so a brass sleeve stops it at BUMP mm (v2.0: ~0.4, coil-bound). Spring at the stop: 1.55 long, 0.175 N.
# tau 147 MPa at load, safety 9.2, index 11.8 (all PASS).
SPRING = dict(d=0.12, D=1.42, Na=5, L0=2.73)
BUMP = 0.75
SPRING_Z = (SEAT_Z, KP_TOP - KP_ARM_T)
ARM_X, ARM_Z = 6.2, 6.3          # steering arm ball, behind the axle (rear-steer)
ARM_Y = KP_Y * (1 - ARM_X / WB_NOM)  # Ackermann aimed at the nominal axle (±3.5 mm WB: <0.4 deg error)
STEER_MAX = 25.0


def kingpins():
    return union_all(cyl_z(1.0, PCB_Z0, KP_TOP, 0.0, s * KP_Y) for s in (1, -1))


def kingpin_bushes():
    return union_all(cyl_z(1.6, KN_Z[0], SEAT_Z, 0.0, s * KP_Y).cut(cyl_z(1.02, 0, 20, 0.0, s * KP_Y)) for s in (1, -1))


def knuckle(side, steer=0.0):
    """MJF PA12 knuckle: kingpin bore, Ø2 steel stub axle seat, Ackermann arm.
    Rotates about the kingpin with `steer` (deg, + = left)."""
    s = side
    k = box(-1.6, 1.6, s * KP_Y - 1.5, s * KP_Y + 1.5, KN_Z[0], KN_Z[1])          # around a 1.0/1.6 brass bush
    k = k.union(cyl_y(3.0, *sorted((s * (KP_Y + 0.8), s * (KP_Y + 1.6))), 0.0, AZ))  # stub-axle boss
    arm = rod((0.0, s * KP_Y, ARM_Z), (ARM_X, s * ARM_Y, ARM_Z), 2.0)
    arm = arm.union(cyl_z(2.6, ARM_Z - 0.8, ARM_Z + 0.8, ARM_X, s * ARM_Y))
    k = k.union(arm.intersect(box(-2, ARM_X + 2, -30, 30, KN_Z[0], ARM_Z + 0.8)))
    k = k.cut(cyl_z(1.6, 0, 20, 0.0, s * KP_Y))                                      # bush bore
    k = k.cut(cyl_z(2 * SEAT_R, SEAT_Z, 20, 0.0, s * KP_Y))                            # spring pocket
    k = k.cut(cyl_z(0.8, 0, 20, ARM_X, s * ARM_Y))
    return k.rotate((0, s * KP_Y, 0), (0, s * KP_Y, 1), steer)


def stub_axles(steer=0.0, sides=(1, -1)):
    out = []
    for s in sides:
        a = cyl_y(2.0, *sorted((s * (KP_Y + 0.8), s * (TRACK_F / 2 + 1.8))), 0.0, AZ)
        out.append(a.rotate((0, s * KP_Y, 0), (0, s * KP_Y, 1), steer))
    return union_all(out)


def coil(x, y, z0, z1, d_mean, wire, turns):
    """Real helical spring: a wire swept along a helix, ground-flat ends implied."""
    pitch = (z1 - z0 - wire) / turns
    path = cq.Wire.makeHelix(pitch, z1 - z0 - wire, d_mean / 2)
    prof = cq.Workplane(cq.Plane((d_mean / 2, 0, 0), (1, 0, 0), (0, 1, 0))).circle(wire / 2)
    sp = prof.sweep(cq.Workplane().add(path), isFrenet=True)
    return sp.translate((x, y, z0 + wire / 2))


def bump_stops():
    """Brass sleeves (Ø1.2/1.02) on the kingpins under the bulkhead arm, inside the spring:
    the knuckle seat hits them after BUMP mm."""
    z1 = KP_TOP - KP_ARM_T
    z0 = SEAT_Z + BUMP
    return union_all(cyl_z(1.2, z0, z1, 0.0, s * KP_Y).cut(cyl_z(1.02, 0, 20, 0.0, s * KP_Y)) for s in (1, -1))


def springs_front():
    """Music-wire coil springs over the kingpins (SPRING), drawn at the installed length (droop)."""
    z0, z1 = SPRING_Z
    return union_all(coil(0.0, s * KP_Y, z0, z1, SPRING["D"], SPRING["d"], SPRING["Na"] + 2) for s in (1, -1))


# ---------------------------------------------------------------- linear-servo steering
SERVO = dict(x0=8.2, l=15.0, w=16.0, h=8.2)       # SPMSA2005: 16 (stroke axis, Y) x 15 x 8.2
RACK_X = ARM_X
RACK_Y = 6.6                                        # rack-bar ball, each side


def servo():
    x0, l, w, h = SERVO["x0"], SERVO["l"], SERVO["w"], SERVO["h"]
    body = box(x0, x0 + l, -w / 2, w / 2, PCB_Z1, PCB_Z1 + h).edges("|X").fillet(0.6)
    slot = box(x0 + 1.5, x0 + 5.5, -w / 2 + 1.0, w / 2 - 1.0, PCB_Z1 + h - 0.4, PCB_Z1 + h + 0.1)
    return body.cut(slot)


def servo_slider(shift=0.0):
    x0, h = SERVO["x0"], SERVO["h"]
    return box(x0 + 1.8, x0 + 5.2, -1.6 + shift, 1.6 + shift, PCB_Z1 + h - 0.4, PCB_Z1 + h + 0.8)


def rack_bar(shift=0.0):
    """MJF PA12: clips on the servo slider, drops in front of the servo to the tie-rod line."""
    x0, h = SERVO["x0"], SERVO["h"]
    zt = PCB_Z1 + h + 0.8
    top = box(x0 + 1.4, x0 + 5.6, -2.0, 2.0, zt, zt + 0.8)
    top = top.union(box(x0 - 0.4, x0 + 1.4, -2.0, 2.0, zt, zt + 0.8))
    drop = box(RACK_X - 0.6, x0 - 0.2, -2.0, 2.0, ARM_Z - 0.6, zt + 0.8)               # in front of the servo face
    bar = box(RACK_X - 0.7, RACK_X + 0.7, -RACK_Y - 0.9, RACK_Y + 0.9, ARM_Z - 0.6, ARM_Z + 0.6)
    b = top.union(drop).union(bar)
    for s in (1, -1):
        b = b.cut(cyl_z(0.8, 0, 30, RACK_X, s * RACK_Y))
    return b.translate((0, shift, 0))


def steering_state(steer):
    """Return (rack shift, left arm ball, right arm ball) for a steer angle (deg, + = left)."""
    a = math.radians(steer)
    balls = {}
    for s in (1, -1):
        dx, dy = ARM_X, s * ARM_Y - s * KP_Y
        bx = dx * math.cos(a) - dy * math.sin(a)
        by = dx * math.sin(a) + dy * math.cos(a) + s * KP_Y
        balls[s] = (bx, by)
    # rack follows the mean lateral motion of the two balls (equal-length tie rods)
    shift = (balls[1][1] - ARM_Y + balls[-1][1] + ARM_Y) / 2
    return shift, balls


def tie_rods(steer=0.0):
    shift, balls = steering_state(steer)
    out = []
    for s in (1, -1):
        bx, by = balls[s]
        a, b = (RACK_X, s * RACK_Y + shift, ARM_Z), (bx, by, ARM_Z)
        out.append(rod(a, b, 0.8).union(sphere(a, 1.3)).union(sphere(b, 1.3)))   # ball links
    return union_all(out)


def servo_stroke_for(steer):
    return steering_state(steer)[0]


# ---------------------------------------------------------------- cockpit: battery, XIAO, camera, antenna
BATT = dict(x0=23.3, l=31.7, y0=-4.8, w=19.9, h=7.6)   # 1S 702030 RC cell, 31.7 x 19.9 x 6.9, lengthwise, left
DECK_Z = PCB_Z1 + 0.4 + BATT["h"] + 0.4                # 12.9: deck over the cell
DECK_T = 0.9
XIAO = dict(x0=33.4, l=21.0, yc=5.6, w=17.8, h=7.6)    # XIAO S3 on the Sense board, camera relocated (stack 1+2.4+1+3.2, est.)
CAM = dict(x0=27.0, d=5.2, s=8.5, zc=25.4)             # OV2640 24-pin module on 75 mm flex, lens over the cowl
SPINE = dict(x0=56.2, x1=57.2, y0=10.8, y1=13.2, z1=25.0)
LEGS = [(22.0, 15.2), (24.6, -6.4), (56.2, 11.6), (56.2, -2.6)]   # rear legs clear the axle at WB 59


def battery():
    """702030 pouch: pillowed cell body, flat sealed seam round the edge, the tab end folded
    over and wrapped in the protection-board kapton (drawn as the 2.4 mm end block)."""
    b = BATT
    z0, z1 = PCB_Z1 + 0.4, PCB_Z1 + 0.4 + b["h"]
    body = box(b["x0"] + 2.4, b["x0"] + b["l"], b["y0"] + 0.5, b["y0"] + b["w"] - 0.5, z0, z1).edges("|X").fillet(1.6)
    seam = box(b["x0"] + 2.4, b["x0"] + b["l"], b["y0"], b["y0"] + b["w"], (z0 + z1) / 2 - 0.15, (z0 + z1) / 2 + 0.15)
    return body.union(seam)


def battery_pcm():
    """Protection board + tabs at the cell's front end, under yellow kapton."""
    b = BATT
    z0, z1 = PCB_Z1 + 0.4, PCB_Z1 + 0.4 + b["h"]
    return box(b["x0"], b["x0"] + 2.4, b["y0"] + 1.0, b["y0"] + b["w"] - 1.0, z0 + 0.6, z1 - 0.6).edges("|Y").fillet(0.5)


def battery_label():
    b = BATT
    zt = PCB_Z1 + 0.4 + b["h"]
    return box(b["x0"] + 2, b["x0"] + b["l"] - 2, b["y0"] + 2, b["y0"] + b["w"] - 2, zt, zt + 0.05)


def cockpit_module():
    """MJF PA12, one part: four legs screwed to the PCB, a deck that traps the cell (no
    straps), the XIAO cradle, the camera cradle and the antenna spine."""
    z0, zd = PCB_Z1, DECK_Z
    legs = [cyl_z(2.2, z0, zd + DECK_T, x, y) for x, y in LEGS]
    deck_pts = [(23.4, -7.6), (23.4, 8.6), (20.8, 8.6), (20.8, 16.0), (53.6, 16.0), (54.6, 15.0),
                (57.6, 15.0), (57.6, -3.8), (33.0, -3.8), (32.0, -7.6)]       # clears the motor lip at WB 59
    deck = poly_plate(deck_pts, zd, zd + DECK_T)
    deck = deck.cut(box(36.2, 37.8, 15.2, 17, zd - 1, zd + 2))                     # harness notch
    deck = deck.cut(brand_solid("eagle", (28.3, 12.4, zd + DECK_T), (1, 0, 0), (0, 0, 1), 6.4, LASER_D))   # laser-marked eagle
    xi = XIAO
    y0, y1 = xi["yc"] - xi["w"] / 2, xi["yc"] + xi["w"] / 2
    cradle = box(xi["x0"] - 0.8, xi["x0"] + xi["l"] + 0.4, y0 - 0.8, y1 + 0.8, zd, zd + DECK_T + 1.6)
    cradle = cradle.cut(box(xi["x0"] - 0.05, xi["x0"] + xi["l"] + 0.5, y0 - 0.05, y1 + 0.05, zd + DECK_T, zd + 5))
    c = CAM
    cz0 = c["zc"] - c["s"] / 2
    cheeks = union_all(box(c["x0"] + 0.6, c["x0"] + c["d"] + 0.4, *sorted((sg * (c["s"] / 2 + 0.05), sg * (c["s"] / 2 + 0.9))),
                           zd, cz0 + c["s"] - 1.2) for sg in (1, -1))
    shelf = box(c["x0"] + 0.6, c["x0"] + c["d"] + 0.4, -c["s"] / 2 - 0.9, c["s"] / 2 + 0.9, zd, cz0)
    shelf = shelf.cut(box(c["x0"] + 1.6, c["x0"] + c["d"] - 0.6, -2.6, 2.6, zd + DECK_T + 0.8, cz0 - 0.8)
                      .edges("|X").fillet(0.6))                                   # window, saves 40 %
    sp = SPINE
    spine = box(sp["x0"], sp["x1"], sp["y0"], sp["y1"], zd, sp["z1"]).edges("|X").fillet(0.8)
    spine = spine.cut(_path([(55.0, 12.0, ANT_PTS[0][2])] + ANT_PTS[:2], 1.25))   # coax + element groove
    cm = union_all(legs + [deck, cradle, cheeks, shelf, spine])
    for x, y in LEGS:
        cm = cm.cut(cyl_z(1.1, z0 - 1, zd + 3, x, y))
    cm = cm.cut(brand_solid("wordmark", (sp["x1"], (sp["y0"] + sp["y1"]) / 2, 21.4), (0, 0, 1), (1, 0, 0), 9.0, 0.2))
    return cm


def xiao_stack():
    """Seeed XIAO ESP32S3 (21 x 17.8, 1.0 board) on its Sense expansion board, joined by the
    board-to-board connector; camera FPC unplugged and run out on a 75 mm flex.
    Real details: castellated pads (7 per side, 2.54 pitch), shield can over the ESP32-S3R8,
    top-mount USB-C facing the rear, U.FL, BOOT/RESET buttons, microSD slot on the Sense board."""
    xi = XIAO
    x0, x1 = xi["x0"], xi["x0"] + xi["l"]
    yc, w = xi["yc"], xi["w"]
    y0, y1 = yc - w / 2, yc + w / 2
    z0 = DECK_Z + DECK_T
    sense = box(x0, x1, y0, y1, z0, z0 + 1.0).edges("|Z").fillet(0.8)
    zm = z0 + 1.0 + 2.4
    main = box(x0, x1, y0, y1, zm, zm + 1.0).edges("|Z").fillet(0.8)
    for k in range(7):                                                            # castellations
        x = x0 + 2.89 + k * 2.54
        for y in (y0, y1):
            main = main.cut(cyl_z(1.0, zm - 0.1, zm + 1.1, x, y))
    boards = sense.union(main)
    pads = union_all(cyl_z(1.0, zm, zm + 1.0, x0 + 2.89 + k * 2.54, y).cut(cyl_z(0.7, zm - 1, zm + 2, x0 + 2.89 + k * 2.54, y))
                     .intersect(box(x0, x1, y0, y1, zm - 1, zm + 2)) for k in range(7) for y in (y0, y1))   # plated half-holes
    shield = box(x0 + 2.4, x0 + 13.4, yc - 6.3, yc + 6.3, zm + 1.0, zm + 1.0 + 2.2).edges("|Z").fillet(0.3)
    usb = box(x1 - 7.3, x1 + 0.6, yc - 4.47, yc + 4.47, zm + 1.0, zm + 1.0 + 3.2).edges("|X").fillet(1.2)
    usb = usb.cut(box(x1 - 6.0, x1 + 1.0, yc - 4.0, yc + 4.0, zm + 1.4, zm + 3.8).edges("|X").fillet(0.9))
    misc = union_all([
        box(x0 + 9.0, x0 + 13.0, yc - 2.5, yc + 2.5, z0 + 1.0, zm),                       # B2B connector
        box(x0 + 15.8, x0 + 17.8, y1 - 3.2, y1 - 1.0, zm + 1.0, zm + 1.6),               # BOOT
        box(x0 + 15.8, x0 + 17.8, y0 + 1.0, y0 + 3.2, zm + 1.0, zm + 1.6),               # RESET
        cyl_z(2.0, zm + 1.0, zm + 2.25, x0 + 1.6, y1 - 2.0),                              # U.FL
        box(x0 + 1.0, x0 + 12.5, yc - 5.5, yc + 5.5, z0 + 1.0, z0 + 2.4),                 # microSD slot
        box(x1 - 4.0, x1 - 0.4, yc - 3.0, yc + 3.0, z0 + 1.0, z0 + 1.9),                  # camera FPC connector
    ])
    return boards, shield, usb, pads, misc


def camera():
    c = CAM
    z0 = c["zc"] - c["s"] / 2
    mod = box(c["x0"] + 1.6, c["x0"] + c["d"], -c["s"] / 2, c["s"] / 2, z0, z0 + c["s"])
    holder = box(c["x0"] + 0.4, c["x0"] + 1.6, -3.2, 3.2, c["zc"] - 3.2, c["zc"] + 3.2)
    barrel = cyl_x(5.4, c["x0"] - 0.6, c["x0"] + 0.4, 0.0, c["zc"])
    lens = cyl_x(3.6, c["x0"] - 0.7, c["x0"] - 0.55, 0.0, c["zc"])
    return mod.union(holder).union(barrel), lens


ANT_PTS = [(56.7, 12.0, 15.3), (56.7, 12.0, 24.6), (69.6, 12.0, 21.4)]


def antenna():
    """RC-receiver style antenna: U.FL pigtail whose last ~26 mm is the bare radiating
    element (lambda/4 at 2.45 GHz is 30.6 mm in air; trim on test). It stands in the
    spine's groove, then follows the rear glass line. Plastic shell = RF transparent."""
    return _path(ANT_PTS, 0.6)


# ---------------------------------------------------------------- wiring (drawn, 30 AWG silicone / flex)
def sphere(p, d):
    return cq.Workplane("XY").add(cq.Solid.makeSphere(d / 2, cq.Vector(*p), angleDegrees1=-90, angleDegrees2=90))


def _path(pts, d):
    """Wire/tube along a polyline: one smooth swept solid (valid, no boolean seams)."""
    path = cq.Wire.makePolygon([cq.Vector(*p) for p in pts])
    try:
        path = path.fillet(min(1.2, d * 1.5))
    except Exception:
        pass
    p0, p1 = cq.Vector(*pts[0]), cq.Vector(*pts[1])
    circ = cq.Wire.makeCircle(d / 2, p0, (p1 - p0).normalized())
    return cq.Workplane("XY").add(cq.Solid.sweep(circ, [], path, transitionMode="round"))


def wiring():
    w = {}
    zd = DECK_Z
    xi = XIAO
    zx = zd + DECK_T                                   # XIAO underside
    # XIAO -> PCB harness: 8 wires (BAT+, GND, D0..D5) down the left side to PCB pads
    w["harness_xiao"] = _path([(37.0, xi["yc"] + xi["w"] / 2 + 0.2, zx + 3.0), (37.0, 15.9, zx + 3.0),
                               (37.0, 15.9, PCB_Z1 + 0.6)], 1.0)
    # camera flex: 75 mm FPC from the module back over to the Sense connector
    c = CAM
    zf = zx + 2.4                                      # between the Sense board's SD slot and the XIAO board
    w["camera_flex"] = union_all([
        box(c["x0"] + c["d"] + 0.45, c["x0"] + c["d"] + 0.6, -3.0, 3.0, zf, c["zc"] - 2.0),     # behind the camera shelf
        box(c["x0"] + c["d"] + 0.45, xi["x0"] + xi["l"] - 2.0, -3.0, 3.0, zf, zf + 0.15)])
    # antenna coax Ø1.13 from the XIAO U.FL to the spine
    sp = SPINE
    w["antenna_coax"] = _path([(xi["x0"] + 17.0, 10.0, zx + xi["h"] + 0.8), (55.6, 12.0, zx + xi["h"] + 0.8),
                               (55.6, 12.0, ANT_PTS[0][2]), (ANT_PTS[0][0] - 0.6, 12.0, ANT_PTS[0][2])], 1.13)
    # servo lead: 3 wires from the servo's left flank down to PCB pads
    w["servo_lead"] = _path([(20.0, SERVO["w"] / 2 + 0.4, PCB_Z1 + 5.0), (20.0, 10.8, PCB_Z1 + 3.0),
                             (20.0, 10.8, PCB_Z1 + 0.6)], 1.0)
    # motor leads: front terminals straight down to the driver pads
    w["motor_leads"] = _path([(MOTOR_X0 - 0.4, MOTOR_Y - 2.0, MOTOR_Z + 2.0), (MOTOR_X0 - 1.8, -12.0, MOTOR_Z + 2.0),
                              (32.6, -11.2, PCB_Z1 + 0.6)], 0.9)
    # rear lamp leads: PCB -> over the worm housing -> tail plate
    # rear lamp leads ride on the pod (over the tail plate and the motor can) and join the
    # motor leads at the front: one slack loop to the PCB, so the pod can slide 7 mm
    w["rear_lamp_leads"] = _path([(REAR_LED_X - 1.0, -6.0, 16.3), (MOTOR_X0 + 1.0, -6.0, 16.5),
                                  (MOTOR_X0 - 2.0, -6.0, 16.5), (MOTOR_X0 - 2.6, -12.8, 15.0),
                                  (MOTOR_X0 - 2.6, -12.8, 8.0), (30.6, -12.8, PCB_Z1 + 0.6)], 0.8)
    # battery leads into the JST-PH
    b = BATT
    w["battery_leads"] = _path([(b["x0"] + b["l"] - 0.2, 4.2, 10.6), (55.4, 4.2, 10.6)], 1.0).union(
        _path([(56.3, 4.2, 9.9), (56.3, 4.2, PCB_Z1 + 0.6)], 1.0))
    # front lamp board leads: behind the board, down to PCB pads behind the crash box
    w["front_lamp_leads"] = _path([(LED_X + 1.2, 0.0, 9.4), (-8.0, 0.0, 9.4), (-8.0, 0.0, PCB_Z1 + 0.6)], 0.8)
    return w


# ---------------------------------------------------------------- rear pod: worm drive, motor ahead of the axle
WORM_M = 0.3
WORM_STARTS = 2                  # two-start: not self-locking (the car coasts), efficiency ~0.45-0.55
WHEEL_Z = 20                     # 20T helical worm wheel -> 10:1
WORM_PD = 3.0
WORM_LEAD_DEG = math.degrees(math.atan(WORM_STARTS * WORM_M / WORM_PD))   # 11.3
RATIO = WHEEL_Z / WORM_STARTS
WHEEL_PHASE = float(os.environ.get('VEXAR_WHEEL_PHASE', '6'))   # tooth phasing vs the worm thread (display)
MOTOR_Z = AZ + WORM_M * WHEEL_Z / 2 + WORM_PD / 2      # 12.0: motor shaft over the axle
TAIL_Z = 11.1                    # tail plate datum (independent of the motor height)
SHIM = 0.3                       # brass shim pocket under the can: sets the worm mesh at assembly
MOTOR_Y = -9.6                   # offset right; the cell lies left of it
MOTOR_X1 = WB - 4.2              # can + boss end ahead of the 20T wheel
MOTOR_X0 = MOTOR_X1 - 20.0       # 8520
BRG_Y = (14.0, 16.5)             # MR52 seats, inside the wheels (track 37)
REAR_LED_X = WB + REAR_OH


def motor_endbell():
    """Black plastic end bell of the 8520 (brush holder side), with the two terminal bosses."""
    return cyl_x(8.5, MOTOR_X0, MOTOR_X0 + 1.6, MOTOR_Y, MOTOR_Z).faces("<X").edges().fillet(0.4)


def motor():
    can = cyl_x(8.5, MOTOR_X0 + 1.6, MOTOR_X1, MOTOR_Y, MOTOR_Z).faces(">X").edges().fillet(0.5)
    can = can.union(cyl_x(3.2, MOTOR_X1, MOTOR_X1 + 0.5, MOTOR_Y, MOTOR_Z))          # bearing boss
    shaft = cyl_x(1.0, MOTOR_X1, WB + 2.6, MOTOR_Y, MOTOR_Z)
    tabs = union_all(box(MOTOR_X0 - 0.8, MOTOR_X0, MOTOR_Y + s * 2.0 - 0.6, MOTOR_Y + s * 2.0 + 0.6,
                         MOTOR_Z + 1.0, MOTOR_Z + 3.0) for s in (1, -1))
    return can.union(shaft), tabs


def worm():
    """Two-start m0.3 worm, Ø3.6 OD, hardened steel (or brass), pressed on the motor shaft
    over the axle. Its rear end bears on a Ø1 steel thrust ball in the beam."""
    x0, x1 = WB - 2.2, WB + 2.2
    lead = math.pi * WORM_M * WORM_STARTS
    core = cyl_x(2.3, x0, x1, MOTOR_Y, MOTOR_Z)
    h = x1 - x0 - 0.6
    prof = cq.Wire.makePolygon([cq.Vector(1.1, 0, -0.32), cq.Vector(1.8, 0, -0.12), cq.Vector(1.8, 0, 0.12),
                                cq.Vector(1.1, 0, 0.32)], close=True)
    ths = []
    for k in range(WORM_STARTS):
        helix = cq.Wire.makeHelix(lead, h, 1.15, center=cq.Vector(0, 0, 0), dir=cq.Vector(0, 0, 1))
        th = cq.Workplane("XY").add(cq.Solid.sweep(prof, [], helix, isFrenet=True))
        th = th.rotate((0, 0, 0), (0, 0, 1), 360.0 * k / WORM_STARTS)
        ths.append(th.rotate((0, 0, 0), (0, 1, 0), 90).translate((x0 + 0.3, MOTOR_Y, MOTOR_Z)))
    w = core.union(union_all(ths))
    return w if all(v.isValid() for v in w.vals()) else core.union(union_all(
        cyl_x(3.6, x0 + 0.3 + i * lead, x0 + 0.3 + i * lead + 0.3, MOTOR_Y, MOTOR_Z) for i in range(int(h / lead))))


def worm_wheel():
    """20T helical POM (PTFE-filled) worm wheel, helix = worm lead angle, D-flat bore on the axle."""
    g = gears.helical(WORM_M, WHEEL_Z, 2.0, 2.0, WORM_LEAD_DEG, dflat=0.3).rotate((0, 0, 0), (0, 1, 0), WHEEL_PHASE)
    return g.translate((WB, MOTOR_Y - 1.0, AZ))


def thrust_ball():
    """Ø1 steel ball behind the worm end: takes the worm thrust off the motor's bushings."""
    return sphere((WB + 3.1, MOTOR_Y, MOTOR_Z), 1.0)


def rear_axle():
    a = cyl_y(2.0, -TRACK_R / 2 - 1.8, TRACK_R / 2 + 1.8, WB, AZ)
    flat = box(WB - 2, WB + 2, MOTOR_Y - 2.5, MOTOR_Y + 1.5, AZ + 0.7, AZ + 2).rotate((WB, 0, AZ), (WB, 1, AZ), WHEEL_PHASE)
    return a.cut(flat)                                                                  # D-flat under the wheel


def bearings_rear():
    return union_all(cyl_y(5.0, *sorted((s * BRG_Y[0], s * (BRG_Y[0] + 2.5))), WB, AZ).cut(cyl_y(2.0, -30, 30, WB, AZ))
                     for s in (1, -1))


def rear_hubs():
    out = []
    for s in (1, -1):
        y0, y1 = sorted((s * (BRG_Y[1] + 0.1), s * (TRACK_R / 2 + 0.6)))
        hx = union_all([box(WB - 2.3, WB + 2.3, y0, y1, AZ - 1.33, AZ + 1.33).rotate((WB, 0, AZ), (WB, 1, AZ), a)
                        for a in (0, 60, 120)]).intersect(cyl_y(4.6, y0, y1, WB, AZ))          # hex drive
        out.append(hx.cut(cyl_y(2.0, -30, 30, WB, AZ)))
    return union_all(out)


def pod_housing():
    """MJF PA12 gearbox, one piece + bolt-on worm cover. Motor tube (clamped), worm well,
    bearing cheeks that reach into the wheels (seats inside the rims), a cross beam
    behind the axle, the tail plate (rear lamps, rear magnets) and 3 isolated mounts."""
    # cradle open at the top: motor + pressed-on worm drop in from above (no axial load on the
    # armature), shims under the can set the mesh, the worm cover + a front lip hold it.
    tube = cyl_x(10.2, MOTOR_X0 - 0.4, MOTOR_X1 - 1.0, MOTOR_Y, MOTOR_Z).cut(
        cyl_x(8.55, MOTOR_X0 - 1, MOTOR_X1 + 1, MOTOR_Y, MOTOR_Z))
    tube = tube.cut(box(MOTOR_X0 + 1.0, MOTOR_X1, MOTOR_Y - 3.0, MOTOR_Y + 3.0, MOTOR_Z + 2.0, MOTOR_Z + 6))
    tube = tube.cut(box(MOTOR_X0 + 2.0, MOTOR_X1 - 2.0, MOTOR_Y + 3.6, MOTOR_Y + 6, MOTOR_Z - 4, MOTOR_Z + 4))  # side window to the cell
    lip = cyl_x(10.2, MOTOR_X0 - 1.2, MOTOR_X0 - 0.4, MOTOR_Y, MOTOR_Z).cut(cyl_x(4.6, MOTOR_X0 - 2, MOTOR_X0, MOTOR_Y, MOTOR_Z))
    lip = lip.cut(box(MOTOR_X0 - 2, MOTOR_X0, MOTOR_Y - 3.0, MOTOR_Y + 3.0, MOTOR_Z + 0.6, MOTOR_Z + 6))   # lead exit
    tube = tube.union(lip)
    well = box(WB - 4.1, WB + 3.9, MOTOR_Y - 3.4, MOTOR_Y + 3.0, AZ - 4.1, MOTOR_Z + 4.3)
    zb0 = PCB_Z1 + 0.6                                                     # rubber grommet under each boss
    beam = box(WB + 1.9, WB + 3.9, -13.4, 13.4, zb0, MOTOR_Z + 1.4)
    cheeks = []
    for s in (1, -1):
        ys = sorted((s * 13.5, s * BRG_Y[1]))
        disc = cyl_y(6.8, *ys, WB, AZ)                                      # 0.9 wall round the MR52, inside the rim
        web = box(WB, WB + 3.9, *ys, zb0, AZ + 2.2)
        cheeks.append(disc.union(web))
        ys2 = sorted((s * 8.0, s * 13.7))
        cheeks.append(box(WB + 1.9, WB + 3.9, *ys2, zb0, AZ + 2.2))
    tail = box(WB + 1.9, REAR_LED_X + 0.2, -13.0, 13.0, TAIL_Z + 3.3, TAIL_Z + 4.5)
    tail = tail.cut(box(WB + 6.0, REAR_LED_X - 2.0, -6.0, 6.0, TAIL_Z + 3.0, TAIL_Z + 5.0).edges("|Z").fillet(1.0))
    pillar = box(WB + 1.9, WB + 3.9, -6.0, 6.0, MOTOR_Z + 1.4, TAIL_Z + 3.4)
    posts = union_all(cyl_z(CUP_D, MAG_R_BOSS[0], MAG_R_BOSS[1], MAG_R_X, y) for y in MAG_R_Y)
    xf, yf = POD_MOUNTS[0]
    mounts = [box(xf - 1.4, xf + 1.4, yf - 1.4, yf + 1.4, zb0, MOTOR_Z - 4.0)]       # boss under the can
    mounts += [box(x - 1.2, x + 1.2, y - 1.2, y + 1.2, zb0, zb0 + 1.0) for x, y in POD_MOUNTS[1:]]  # under the beam
    h = union_all([tube, well, beam, tail, pillar, posts] + cheeks + mounts)
    h = h.cut(cyl_x(8.55, MOTOR_X0 - 0.4, MOTOR_X1 + 0.1, MOTOR_Y, MOTOR_Z))               # can bore
    h = h.cut(cyl_x(8.55, MOTOR_X0 - 0.4, MOTOR_X1 + 0.1, MOTOR_Y, MOTOR_Z - SHIM))        # shim pocket
    h = h.cut(box(WB - 3.6, WB + 3.6, MOTOR_Y - 2.6, MOTOR_Y + 2.6, AZ - 3.6, MOTOR_Z + 4.4))  # gear + worm well
    h = h.cut(cyl_x(3.6, MOTOR_X1 - 0.5, WB + 2.4, MOTOR_Y, MOTOR_Z))                      # shaft / worm tunnel
    h = h.cut(box(MOTOR_X1 - 0.5, WB - 3.5, MOTOR_Y - 1.8, MOTOR_Y + 1.8, MOTOR_Z, MOTOR_Z + 5))  # open from above
    h = h.cut(cyl_x(1.05, WB + 2.4, WB + 3.6, MOTOR_Y, MOTOR_Z))                           # thrust-ball pocket
    h = h.cut(cyl_y(2.4, -30, 30, WB, AZ))                                                 # axle bore
    for s in (1, -1):                                                                      # MR52 seats
        h = h.cut(cyl_y(5.02, *sorted((s * (BRG_Y[0] - 0.05), s * (BRG_Y[0] + 2.55))), WB, AZ))
    for x, y in POD_MOUNTS:
        h = h.cut(cyl_z(1.1, 0, zb0 + 2.6, x, y))  # M1.4 thread-forming, from below; drill Ø1.15 after print (MJF min hole 1.5)
    h = h.cut(box(MOTOR_X0 - 2, MOTOR_X1, -4.95, 0, MOTOR_Z - 6, MOTOR_Z + 6))             # flat face toward the cell
    for y in MAG_R_Y:
        h = h.cut(cyl_z(2.0, MAG_R_BOSS[0] - 1, MAG_R_BOSS[1] + 1, MAG_R_X, y))
    h = h.cut(text_solid("AEQUITAS", (REAR_LED_X - 0.95, 0.0, TAIL_Z + 4.5), (0, 1, 0), (0, 0, 1), 1.0, LASER_D))   # laser mark
    return h


def worm_cover():
    """Bolt-on cover over the worm well, with a tongue that holds the motor down in its cradle."""
    c = box(WB - 4.1, WB + 1.9, MOTOR_Y - 3.4, MOTOR_Y + 3.0, MOTOR_Z + 4.3, MOTOR_Z + 5.1)
    tongue = box(MOTOR_X1 - 6.0, WB - 4.1, MOTOR_Y - 1.6, MOTOR_Y + 1.6, MOTOR_Z + 4.3, MOTOR_Z + 5.1)
    c = c.union(tongue)
    return c.cut(text_solid("S-43", (WB - 1.1, MOTOR_Y - 0.2, MOTOR_Z + 5.1), (0, 1, 0), (0, 0, 1), 1.5, LASER_D))   # laser mark


def pod_grommets():
    """Ø2.8 x 0.6 silicone grommets + M1.4 shoulder screws: the pod floats on these."""
    out = []
    for x, y in POD_MOUNTS:
        out.append(cyl_z(2.8, PCB_Z1, PCB_Z1 + 0.6, x, y).cut(cyl_z(1.5, 0, 10, x, y)))
    return union_all(out)


def lamp_board_rear():
    return box(REAR_LED_X, REAR_LED_X + 0.8, -12.4, 12.4, TAIL_Z + 4.5, 18.0)


def leds_rear():
    return union_all(box(REAR_LED_X + 0.8, REAR_LED_X + 1.4, s * 11.6 - 0.8, s * 11.6 + 0.8, 16.2, 17.2)
                     for s in (1, -1))


def magnets_rear():
    return union_all(cyl_z(MAG_D, MAG_R_Z1 - MAG_T, MAG_R_Z1, MAG_R_X, y) for y in MAG_R_Y)


def mag_studs_rear():
    return magnet_studs(MAG_R_X, MAG_R_Y, MAG_R_Z1, MAG_R_STUD)


# ---------------------------------------------------------------- wheels
def brand_cap_letters(x, yc, side):
    """Same envelopes as v1: Ø2.8 cap (teal anodised, eagle cut to bare metal) and raised sidewall wordmarks."""
    w, d = TYRE_W, v1.P["tyre_d"]
    y0, y1 = yc - w / 2, yc + w / 2
    cy = sorted((y1 - 0.6, y1 + 0.4)) if side > 0 else sorted((y0 - 0.4, y0 + 0.6))
    cap = cyl_y(2.8, *cy, x, AZ).cut(cyl_y(1.0, y0 - 2, y1 + 2, x, AZ))
    yf = y1 + 0.4 if side > 0 else y0 - 0.4
    cap = cap.cut(brand_solid("eagle", (x, yf, AZ + 0.55), (-side, 0, 0), (0, side, 0), 2.3, 0.12))
    yt = y1 if side > 0 else y0
    r_txt = d / 2 - 1.05
    letters = brand_solid("wordmark", (x, yt, AZ + r_txt), (-side, 0, 0), (0, side, 0), 5.2, -0.08).union(
        text_solid("PERFORMANCE", (x, yt, AZ - r_txt), (side, 0, 0), (0, side, 0), 0.62, -0.08))
    return cap, letters


def wheels(steer=0.0):
    """Reuse the v1 rally wheel; front rims get Ø5 MR52 seats (bearing in the wheel)."""
    out = []
    for side, s in ((1, "L"), (-1, "R")):
        for pos, x, tr in (("front", 0.0, TRACK_F), ("rear", WB, TRACK_R)):
            r, t, c, l = v1.wheel(TYRE_W, x, side * tr / 2, side)
            c, l = brand_cap_letters(x, side * tr / 2, side)
            if pos == "front":
                yc = side * tr / 2
                r = r.cut(cyl_y(5.0, yc - 2.4, yc + 2.4, x, AZ))
                if steer:
                    piv = ((0, side * KP_Y, 0), (0, side * KP_Y, 1))
                    r, t, c, l = (q.rotate(*piv, steer) for q in (r, t, c, l))
            out += [(f"rim_{pos}_{s}", r), (f"tyre_{pos}_{s}", t), (f"cap_{pos}_{s}", c), (f"letters_{pos}_{s}", l)]
    return out


def bearings_front(steer=0.0, sides=(1, -1)):
    out = []
    for s in sides:
        yc = s * TRACK_F / 2
        for yy in (yc - s * 0.65, yc + s * 1.05):
            b = cyl_y(5.0, yy - 0.75, yy + 0.75, 0.0, AZ).cut(cyl_y(2.0, -30, 30, 0.0, AZ))
            b = b.cut(cyl_y(4.3, yy - 1, yy + 1, 0.0, AZ).cut(cyl_y(4.0, yy - 2, yy + 2, 0.0, AZ)).cut(
                cyl_y(4.3, yy - 0.7, yy + 0.7, 0.0, AZ)))                         # shield seam
            out.append(b.rotate((0, s * KP_Y, 0), (0, s * KP_Y, 1), steer))
    return union_all(out)


# ---------------------------------------------------------------- reference body (V2.stl from Asaf)
BODY_STL = os.environ.get("VEXAR_BODY_STL", os.path.join(os.path.dirname(__file__), "ref", "V2.stl"))


BODY_DZ = 1.0     # gravel ride height: shell sits 1.0 mm (43 mm full scale) above its STL ground plane


def body_mesh():
    """trimesh of the reference shell in chassis coordinates: X = Y_stl - 26.25, Y = -X_stl."""
    import trimesh
    m = trimesh.load(BODY_STL)
    v = m.vertices.copy()
    m.vertices = list(zip(v[:, 1] - YF_STL, -v[:, 0], v[:, 2] + BODY_DZ))
    import numpy as np
    m.vertices = np.asarray(m.vertices)
    return m


def body_shape():
    """The same shell as an OCC shape (triangulated faces) for the assembly/GLB."""
    from OCP.StlAPI import StlAPI_Reader
    from OCP.TopoDS import TopoDS_Shape
    sh = TopoDS_Shape()
    StlAPI_Reader().Read(sh, BODY_STL)
    s = cq.Shape.cast(sh)
    s = s.rotate(cq.Vector(0, 0, 0), cq.Vector(0, 0, 1), -90).translate(cq.Vector(-YF_STL, 0, BODY_DZ))
    return cq.Workplane("XY").add(s)


MAGZ = fit_magnet_heights()                 # needs body_mesh(): defined above
MAG_F_Z1, MAG_R_Z1 = MAGZ["F"], MAGZ["R"]


def strike_pads():
    """0.5 mm steel discs (Ø4.4) bonded inside the shell over each magnet; the stud is then
    screwed up to them (MAG_GAP). Drawn following the shell's lowest point over the disc."""
    pads = []
    for x, ys in ((MAG_F_X, MAG_F_Y), (MAG_R_X, MAG_R_Y)):
        for y in ys:
            lo, hi = _shell_low(x, y, 2.2)
            pads.append(cyl_z(CUP_D, lo - STRIKE_T, hi, x, y))
    return union_all(pads)


def body_parts():
    return [("body_ref", body_shape(), "#e6e3dc", "Reference shell V2.stl (fitted, not modified)"),
            ("body_strike_pads", strike_pads(), "#cfd3d6", "4x Ø4.4 x 0.5 steel strike discs bonded in the shell")]


# ---------------------------------------------------------------- build
BLACK, GOLD, PA12, TITAN, GUNMETAL = "#141517", "#c9ccd1", "#5d6269", "#b9b4aa", "#4a5058"   # PA12: MJF natural grey, bead-blasted
SILVER, TEAL, BRAND_GREY = "#c9ccd1", "#00959e", "#918c8e"
GOLD_PLATE = "#c9a24a"                                       # plain ENIG on bought-in boards (XIAO pads, motor tabs)   # brand: chrome/silver, teal, grey (../brand/BRAND.md)


def soften(wp, r):
    """Round the convex outer edges (|Z first, then top faces) where OCC accepts it."""
    out = wp
    for sel in ("|Z", ">Z"):
        try:
            cand = out.edges(sel).fillet(r)
            if all(v.isValid() for v in cand.vals()):
                out = cand
        except Exception:
            pass
    return out


def build(with_body=True, steer=0.0):
    sh, _ = steering_state(steer)
    mot, mtabs = motor()
    xpcb, xshield, xusb, xpads, xmisc = xiao_stack()
    cam, lens = camera()
    comps = pcb_components()
    mf_s, mf_c = mag_studs_front()
    mr_s, mr_c = mag_studs_rear()
    parts = [
        ("pcb_chassis", pcb(), BLACK, "1.6 mm FR4 chassis PCB, matte black mask, ENIG"),
        ("pcb_gold_underside", underside_gold(), SILVER, "Exposed immersion-silver copper: eagle + VEXAR lockup, wordmark, S-43, No. 001, wheelbase scale"),
        ("pcb_brand_stripes", underside_teal(), SILVER, "Exposed immersion silver: lockup checker streaks, racing stripes (teal = optional post-fab pad print)"),
        ("skid_buttons", skid_buttons(), "#1a1b1d", "5x black POM skid buttons, 0.4 proud, protect the silver"),
        ("drv8833", comps["drv8833"], "#0b0c0d", "TI DRV8833 WQFN-16 4x4, bridges paralleled (3 A)"),
        ("pcb_passives", pcb_passives(), "#8a6d3b", "0603 resistors / MLCCs"),
        ("screws_ti", button_screws(), TITAN, "5x M1.4 titanium button-head screws, 0.9 hex"),
        ("pcb_caps", comps["cap_bulk"].union(comps["cap_esp"]), "#8a6d3b", "220 uF polymer (motor rail) + 100 uF (ESP rail)"),
        ("buckboost", comps["buckboost"], "#0b0c0d", "TPS63802 buck-boost 3.3 V for ESP32 + camera, isolated from the motor rail"),
        ("power_switch", comps["switch"].union(switch_knob()), "#c8ccd2", "Slide switch at the sill"),
        ("battery_pads", comps["batt_pads"], GOLD, "Cell lead pads (soldered, no connector: -0.6 g, -4.4 mm)"),
        ("crash_box", crash_box(), PA12, "MJF PA12 front crash box: lamp board + 2 magnets"),
        ("lamp_board_front", lamp_board_front(), BLACK, "0.8 mm FR4 lamp board"),
        ("leds_front", leds_front(), "#f5f6f8", "2x side-view white LED (0603 class)"),
        ("magnets_front", magnets_front(), "#9aa0a8", "2x Ø3x1.5 N52 magnets"),
        ("mag_studs_front", mf_s, TITAN, "2x M2x8 stainless magnet studs, 0.9 hex socket below (height adjust)"),
        ("mag_cups_front", mf_c, TEAL, "2x knurled aluminium magnet cups Ø4.4, teal anodised"),
        ("front_bulkhead", front_bulkhead(), PA12, "MJF PA12 kingpin bridge (upper pillar mount)"),
        ("kingpins", kingpins(), TITAN, "2x Ø1.0 hardened steel kingpins, soldered in PTH fingers"),
        ("kingpin_bushes", kingpin_bushes(), GOLD, "2x brass tube 1.0/1.6 in the knuckles"),
        ("springs_front", springs_front(), "#d0d3d6", "2x music-wire springs 0.12/OD 1.54, 5 active, k 0.15 N/mm"),
        ("bump_stops", bump_stops(), "#c9a24a", "2x brass bump-stop sleeves: front travel 0.75 mm"),
        ("knuckle_L", knuckle(1, steer), PA12, "MJF PA12 knuckle, Ackermann arm"),
        ("knuckle_R", knuckle(-1, steer), PA12, "MJF PA12 knuckle, Ackermann arm"),
        ("stub_axle_L", stub_axles(steer, (1,)), TITAN, "Ø2 steel stub axle, pressed in the knuckle"),
        ("stub_axle_R", stub_axles(steer, (-1,)), TITAN, "Ø2 steel stub axle, pressed in the knuckle"),
        ("bearings_front_L", bearings_front(steer, (1,)), "#e6e6e6", "2x 682 (2x5x1.5) in the wheel"),
        ("bearings_front_R", bearings_front(steer, (-1,)), "#e6e6e6", "2x 682 (2x5x1.5) in the wheel"),
        ("servo", servo(), "#1f2328", "Spektrum SPMSA2005 linear servo 16x15x8.2, 9.1 mm stroke"),
        ("servo_slider", servo_slider(sh), "#3a3f45", "servo slider"),
        ("rack_bar", rack_bar(sh), PA12, "MJF PA12 rack bar on the servo slider"),
        ("tie_rods", tie_rods(steer), TITAN, "2x Ø0.8 steel tie rods, ball links"),
        ("battery_pcm", battery_pcm(), "#d9a21b", "Cell protection board + tabs under kapton"),
        ("battery", battery(), "#b9bec6", "1S LiPo ~300 mAh, >=15C RC-rated, 702030 class (31.7x19.9x7.6 incl. swell)"),
        ("battery_connector", box(55.3, 57.3, 2.1, 6.3, 9.8, 12.4), "#f2efe6", "2-pin 1.25 mm in-line connector: cell swaps without soldering"),
        ("battery_label", battery_label(), "#2f6fb8", "cell label"),
        ("cockpit_module", cockpit_module(), PA12, "MJF PA12 cockpit: cell cage, XIAO cradle, camera, antenna spine"),
        ("xiao_stack", xpcb, "#1c2333", "Seeed XIAO ESP32S3 + Sense boards (21x17.8, stack h ~7.6 est.)"),
        ("xiao_pads", xpads, GOLD_PLATE, "XIAO castellated pads (ENIG)"),
        ("xiao_parts", xmisc, "#101113", "B2B connector, BOOT/RESET, U.FL, microSD slot, camera FPC connector"),
        ("xiao_shield", xshield, "#a9aeb5", "ESP32-S3 module shield"),
        ("xiao_usb", xusb, "#c8ccd2", "USB-C (charging + flashing, faces rear)"),
        ("camera", cam, "#16181b", "OV2640 24-pin module, 75 mm flex"),
        ("camera_lens", lens, "#3a5f8f", "lens"),
        ("antenna", antenna(), "#c08a2d", "2.4 GHz FPC antenna, vertical on the spine"),
        ("pod_grommets", pod_grommets(), "#c23b22", "3x silicone grommets under the pod bosses"),
        ("pod_screws", union_all(cyl_z(2.6, PCB_Z0 - 0.6, PCB_Z0, x, y) for x, y in POD_MOUNTS), TITAN,
         "3x M1.4 wafer-head screws from below: loosen, slide the pod, tighten (WB adjust)"),
        ("pod_housing", pod_housing(), PA12, "MJF PA12 rear pod gearbox, isolated"),
        ("worm_cover", worm_cover(), GUNMETAL, "Worm cover, bolt-on"),
        ("motor_8520", mot, "#8d939b", "8520 coreless 3.7 V ~53k rpm"),
        ("motor_tabs", mtabs, "#c9a24a", "motor terminals"),
        ("motor_endbell", motor_endbell(), "#121315", "8520 end bell (brush side)"),
        ("worm", worm(), GOLD, "m0.3 two-start worm, Swiss-turned"),
        ("worm_wheel", worm_wheel(), "#f1efe8", "m0.3 20T helical POM worm wheel -> 10:1"),
        ("thrust_ball", thrust_ball(), TITAN, "Ø1 steel thrust ball behind the worm"),
        ("rear_axle", rear_axle(), TITAN, "Ø2 steel axle, spool"),
        ("bearings_rear", bearings_rear(), "#e6e6e6", "2x MR52ZZ"),
        ("rear_hubs", rear_hubs(), "#2f6fb8", "Hex hubs, blue anodised"),
        ("lamp_board_rear", lamp_board_rear(), BLACK, "0.8 mm FR4 rear lamp board"),
        ("leds_rear", leds_rear(), "#e0242b", "2x red LED (tail + brake)"),
        ("magnets_rear", magnets_rear(), "#9aa0a8", "2x Ø3x1.5 N52 magnets"),
        ("mag_studs_rear", mr_s, TITAN, "2x M2x10 stainless magnet studs (height adjust)"),
        ("mag_cups_rear", mr_c, TEAL, "2x knurled aluminium magnet cups Ø4.4, teal anodised"),
    ]
    # soft edges on the printed / moulded parts: MJF holds 0.3-0.4 mm radii; drawn where it
    # does not change a fit (outer edges only; a failed fillet keeps the sharp part)
    SOFT = {"cockpit_module": 0.35, "pod_housing": 0.3, "crash_box": 0.4, "front_bulkhead": 0.3,
            "worm_cover": 0.3, "rack_bar": 0.2, "knuckle_L": 0.2, "knuckle_R": 0.2}
    parts = [(n, soften(wp, SOFT[n]) if n in SOFT and os.environ.get("VEXAR_SHARP") is None else wp, c, d)
             for n, wp, c, d in parts]
    for name, solid in wiring().items():
        col = "#c08a2d" if name == "camera_flex" else ("#e6e3dc" if name == "antenna_coax" else "#2a6fd6")
        parts.append((f"wire_{name}", solid, col, "wiring"))
    for name, solid in wheels(steer):
        col = {"rim": GUNMETAL, "tyre": "#1b1c1e", "cap": TEAL, "letters": TEAL}[name.split("_")[0]]
        parts.append((name, solid, col, "rally wheel"))
    if with_body:
        parts += body_parts()
    return parts


def main(out_dir):
    os.makedirs(out_dir, exist_ok=True)
    parts = build()
    assy = cq.Assembly(name="VEXAR_S43_v2")
    report = []
    for name, wp, colour, note in parts:
        shape = wp.val() if len(wp.vals()) == 1 else cq.Compound.makeCompound(wp.vals())
        c = colour.lstrip("#")
        assy.add(wp, name=name, color=cq.Color(*(int(c[i:i + 2], 16) / 255 for i in (0, 2, 4))))
        bb = shape.BoundingBox()
        report.append(dict(part=name, note=note, volume_mm3=round(shape.Volume(), 2),
                           bbox=[round(v, 2) for v in (bb.xmin, bb.xmax, bb.ymin, bb.ymax, bb.zmin, bb.zmax)]))
    assy.export(os.path.join(out_dir, "VEXAR_S43_v2.glb"), tolerance=0.04, angularTolerance=0.3)
    chassis = cq.Assembly(name="VEXAR_S43_v2_chassis")          # STEP without the reference shell (mesh)
    for name, wp, colour, note in parts:
        if not name.startswith("body_"):
            chassis.add(wp, name=name)
    chassis.export(os.path.join(out_dir, "VEXAR_S43_v2_chassis.step"))
    bb = assy.toCompound().BoundingBox()
    summary = dict(overall_mm=dict(length=round(bb.xlen, 1), width=round(bb.ylen, 1), height=round(bb.zlen, 1)),
                   wheelbase=WB, wheelbase_range=WB_RANGE, track=(TRACK_F, TRACK_R), ratio=RATIO, motor_z=MOTOR_Z, ackermann_arm=(ARM_X, round(ARM_Y, 2)),
                   servo_stroke_at_25deg=round(servo_stroke_for(STEER_MAX), 2), parts=report)
    with open(os.path.join(out_dir, "report.json"), "w") as f:
        json.dump(summary, f, indent=2)
    print(summary["overall_mm"], "stroke@25", summary["servo_stroke_at_25deg"])


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(__file__), "..", "out_v2"))
