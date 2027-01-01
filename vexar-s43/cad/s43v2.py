"""
VEXAR S-43 v2 - buildable 1:43 FPV rally chassis (CadQuery).

Engineering brief (v1 review): v1 was a styling model. v2 is drawn from purchasable
parts with verified dimensions, a drivetrain that physically fits a 15 mm tyre, a
real linear-servo steering linkage, room for every component inside a scale
WRC-class shell, and the wiring drawn.

v2.2 ATELIER: built in our own workshop. Metal from stock (6061 sheet plates, silver-steel rod, brass
tube), 3D prints, a fab PCB and off-the-shelf DIN hardware only. See WORKSHOP.md.

Architecture (decisions and why):
  * v3.4: METAL CHASSIS. 0.9 mm 6061-T6 plate (black anodise) + 0.1 polyimide + 0.6 mm wiring PCB = the
    same 1.6 stack and z as the v3.3 1.6 mm FR4 board. (v3.3 text:) PCB IS THE CHASSIS. It is the
    structure, the wiring harness (DRV8833 driver, power switch, servo/battery/LED
    pads all routed in copper) and the brand plate underneath: the VEXAR Micro Motorsport
    lockup and chassis number are exposed silver copper on black (brand v2, 2026-12-22). Made by any PCB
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
    the wheels. It floats on 3 rubber-isolated M2 mounts: compliance and NVH
    isolation without the length a hinged pod needs (the reference shell's rear
    wall is at X~78-81, a hinge and a rear-mounted 8520 do not fit).
  * SLIDING-PILLAR FRONT (Mini-Z principle). Ø1 steel kingpin inside the wheel,
    knuckle slides on it against a coil spring: steering pivot and suspension in
    one part, scrub radius 3.1 mm.
  * LINEAR SERVO STEERING. v4.5: AGFRC C1.5CLS PRO (21.4 x 15.2 x 6.0, 9 mm stroke; was Spektrum SPMSA2005,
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
import glob
import json
import math
import os
import sys

import lattice
from shapely.geometry import Point, Polygon, box as sbox
from shapely.ops import unary_union
import cadquery as cq

import gears
import vexar_s43 as v1
from vexar_s43 import box, cyl_x, cyl_y, cyl_z, rod, poly_plate, mirror_y, union_all, text_solid, mark_solid, face_plane

# Official brand v2 outlines (Apex V emblem, VEXAR wordmark, Micro Motorsport lockup), vectorised from ../brand/src/v2 by brand_vec.py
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
WB_RANGE = (61.5, 66.0)         # v4.5 (was 59): the pod's front screw stands ahead of the can. 4.5 mm: the rear pod slides in PCB slots -> fits 1:43 shells from ~59 to 66
# v3.9 (2026-12-24): the shell is scaled to the chassis, not the other way round (owner: "widen the shell, do not narrow the chassis").
# WR1 needs one change: front track 33 -> 35 (stub axles 1.0 longer per side), so the front tyre fills the wide rally arch.
_SHELL = os.path.basename(os.environ.get("VEXAR_BODY_STL", "WR1.stl")).split("_")[0].split(".")[0]
# WR1, owner 2026-12-29: the wheels stand a little proud of the arches: 0.5 mm further out a side than the zero line (36.56 / 37.88).
SHELL_SET = {"WR1": dict(WB=WB_NOM, TRACK_F=37.56, TRACK_R=38.88)}.get(_SHELL, dict(WB=WB_NOM, TRACK_F=33.0, TRACK_R=37.0))
v1.SPOKES = 15 if _SHELL == "WR1" else 5
WB = float(os.environ.get("VEXAR_WB", SHELL_SET["WB"]))
assert WB_RANGE[0] - 1e-6 <= WB <= WB_RANGE[1] + 1e-6, f"wheelbase {WB} outside {WB_RANGE}"
REAR_OH = float(os.environ.get("VEXAR_REAR_OH", 14.5))   # axle -> rear lamp board (per shell)
YF_STL = 26.25                  # front axle position in the shell STL (its Y)
AZ = v1.AZ                      # 7.5, tyre Ø15
TRACK_F, TRACK_R = SHELL_SET["TRACK_F"], SHELL_SET["TRACK_R"]        # front 33: tyre tucks 1 mm inside the arch lip -> full lock + bump clear
TYRE_W = 5.5
# WR-1, owner 2026-12-28 ("something is off in the proportions, fix it even if the chassis changes a little"): the body is 1:41, where the real tyre is 650-670 mm,
# so it needs 16 mm, not 15. The rim grows with it, 11 -> 12. The axles, the plate and the camera stay where they are; the ground is 0.5 mm further down.
if _SHELL == "WR1": v1.P.update(tyre_d=16.0, rim_d=13.2, sipe=0.4, groove=0.4)      # rim 10 % larger in the same tyre (owner, 2026-12-29): the outside of the wheel did not move
TYRE_R = v1.P["tyre_d"] / 2
GROUND_Z = AZ - TYRE_R          # the road, in chassis coordinates (was 0 for every car with 15 mm tyres)

# ---------------------------------------------------------------- PCB chassis
PCB_Z0, PCB_T = 3.6, 1.6          # v3.8: one 6061-T6 1.6 plate (was a 0.9 plate + film + 0.6 wiring PCB); every interface z is unchanged
PCB_Z1 = PCB_Z0 + PCB_T
# v3.4 owner: "the lower chassis should be metal, not PCB".
# v3.8 owner (2026-12-23): "why a board from JLC? cancel it, find suitable parts online". The custom wiring PCB
# is gone. The stack is now ONE stock sheet: 6061-T6 1.6 (0.063", a standard laser-cut stock), hard black anodise,
# laser-engraved underside art. 1.6 = the old 0.9 + 0.1 + 0.6, so no interface z moves (camera, ride height,
# kingpins, pod slots). The electronics are off-the-shelf modules on a hand-made harness: DRV8833 driver
# carrier, the XIAO's own buck for 3V3, pre-wired 0603 LEDs, Molex PicoBlade in-line plugs.
# Plate bonded to GND under one cockpit-leg screw (anodise masked there, tinned GND loop): it never floats (RF).
AL_T, ISO_T = 1.6, 0.0
AL_Z1 = PCB_Z0 + AL_T              # 4.5
WB_Z0 = AL_Z1 + ISO_T              # 4.6: wiring board bottom
WB_T = PCB_Z1 - WB_Z0              # 0.6
KP_Y = 13.4                     # fixed since v3.9 (was TRACK_F / 2 - 3.1 at 33.0): steering and PCB stay the same part for every shell
#        # 13.4: kingpin inside the wheel, scrub radius 3.1
_KP_TAB_ARC = [(-1.7 * math.cos(math.radians(a)), 13.4 + 1.7 * math.sin(math.radians(a))) for a in range(0, 181, 15)]   # R1.7 round the Ø1.12 kingpin hole: 1.1 of metal (was R0.85: 0.28, under any shop's least wall). Rim 1.5 away at 28 deg and full bump
# v4.5 (owner 2026-12-26: "no lathe, metal print or off the shelf, fewer screw types", "every printed part must pass JLC"):
# ONE screw for the whole car, M2 x 5 countersunk (DIN 965 A2), and ONE nut, M2 thin hexagon (DIN 439 / GB 6172).
SCR = dict(d=2.0, L=5.0, head=3.8, k=1.2, clear=2.2, pilot=1.6, boss=3.8)      # pilot 1.6: thread-forming in PA12, and above JLC's 1.5 minimum hole
WALL = 1.0                                        # JLC3DP MJF PA12: least wall
PCB_HALF = [                    # outline, left half, front to rear
    (-12.4, 0.0), (-12.4, 8.0), (-11.0, 10.6), (-8.4, 10.6), (-6.0, 10.6),
    (-2.2, 10.6), (-2.0, 12.4), *_KP_TAB_ARC, (2.0, 12.4), (2.2, 10.6),     # v2.5: round tab end (rim lip clears it at lock + bump)
    (8.6, 10.6), (9.6, 13.0), (21.6, 13.0), (22.6, 16.0), (49.6, 16.0), (50.4, 12.8),
    (71.0, 12.8), (71.0, 0.0),
]
# Rear pod: 3 rubber-isolated M2 mounts, positions relative to the rear axle. Each runs in a
# 7 mm slot in the PCB; the screws go in from underneath (wafer heads), so the wheelbase is
# set with the car upside down: loosen 3 screws, slide, read the silver scale, tighten.
LEGS = [(20.5, 15.6), (25.5, -6.9), (57.3, 10.0), (57.3, -2.6)]      # v4.5: Ø3.8 legs clear of the wider servo and the cell
POD_REL = [(-26.8, -9.6), (3.0, -2.9), (3.0, 10.0)]          # (x - WB, y)
POD_MOUNTS = [(WB + dx, y) for dx, y in POD_REL]
POD_SLOTS = [(WB_RANGE[0] + dx, WB_RANGE[1] + dx, y) for dx, y in POD_REL]
BRIDGE_XY = [(-4.1, 7.9), (-4.1, -7.9)]          # v4.5: screwed from below into a thin nut on the bridge foot
PCB_HOLES = [(-10.0, 3.2), (-10.0, -3.2), *BRIDGE_XY,          # crash box / bulkhead
             *LEGS]          # cockpit legs
SCLAMP_XY = [(13.4, 15.7), (11.9, -10.2)]        # v4.0 servo clamp feet, screwed from below
PCB_HOLES += SCLAMP_XY
CSK_XY = list(PCB_HOLES)                          # every fixed screw goes in from below and sits flush
CSK_D, CSK_H = 3.9, 0.85                          # 90 deg, head 3.8 + 0.1; the three pod slots are countersunk along their length
HOLE_R = SCR["clear"] / 2
LEFT_EAR = [(9.9, 12.0), (11.2, 18.4), (22.6, 18.4), (24.0, 15.0), (20.0, 12.0)]      # plate ear under the left clamp foot and leg 1
KP_HOLES = [(0.0, KP_Y), (0.0, -KP_Y)]
KP_PTH_D = 1.15                 # Ø1.0 pin at 4 deg through 1.6 FR4 needs 1.0/cos + 1.6 tan = 1.11
CASTER = 4.0                    # v2.7: kingpin top leans rearward (+X). Trail = (AZ) tan = 0.52 mm at the contact patch:
                                # self-centring, fewer driver corrections (each one costs a video+command round trip)
KP_PIVOT_Z = 4.4                # the lean is about the PCB mid-plane, so the board's hole does not move


def caster(shape, s):
    """Lean a front-corner solid (built about a vertical kingpin) back by CASTER about the PCB mid-plane."""
    return shape.rotate((0, s * KP_Y, KP_PIVOT_Z), (0, s * KP_Y + 1, KP_PIVOT_Z), CASTER)


def caster_pt(p, s):
    c, sn = math.cos(math.radians(CASTER)), math.sin(math.radians(CASTER))
    x, y, z = p; dz = z - KP_PIVOT_Z
    return (x * c + dz * sn, y, -x * sn + dz * c + KP_PIVOT_Z)


def sym(half):
    """Left-half outline (first and last points on y=0) -> closed symmetric outline."""
    return half + [(x, -y) for x, y in reversed(half)][1:-1]


RELIEF_STEER = 25.0             # relief swept over the 25 deg firmware limit; TYRE_RELIEF covers servo overtravel (28 deg: 0.42 mm measured)
TYRE_RELIEF = 0.8               # board edge kept this far from the swept tyre (plan view)


def board_poly():
    """PCB outline (shapely) with steering reliefs: the plan-view sweep of each front tyre about its
    kingpin over +-RELIEF_STEER (tyre section at the board's top face, worst case at full droop),
    grown by TYRE_RELIEF, is cut out of PCB_HALF. v2.5: at 25 deg the tyre heel/toe passed
    0.07-0.10 mm from the board edge at x = +-6.6."""
    from shapely.geometry import Polygon, box as sbox
    from shapely import affinity
    from shapely.ops import unary_union
    o = Polygon(sym(PCB_HALF)).union(Polygon(LEFT_EAR)).buffer(-0.5, join_style=1).buffer(0.5, join_style=1)
    hx = math.sqrt(TYRE_R ** 2 - (AZ - 0.3 - PCB_Z1) ** 2)                   # tyre half-length at z = PCB top, droop 0.3
    yin = TRACK_F / 2 - TYRE_W / 2
    sweep = []
    for sgn in (1, -1):
        t = sbox(-hx, min(sgn * yin, sgn * (yin + TYRE_W)), hx, max(sgn * yin, sgn * (yin + TYRE_W)))
        for k in range(0, 57):
            a = -RELIEF_STEER + k * RELIEF_STEER / 28
            sweep.append(affinity.rotate(t, a, origin=(0.0, sgn * KP_Y)))
    cut = unary_union(sweep).buffer(TYRE_RELIEF).difference(sbox(-2.3, -30, 2.3, 30))   # keep the kingpin tabs: they sit in the rim dish, under no tyre
    b = o.difference(cut)
    if b.geom_type != "Polygon":
        b = max(b.geoms, key=lambda g: g.area)
    return b.simplify(0.01)


def _board_layer(z0, z1, kp_d=None):
    """One layer of the chassis stack: the board outline with every slot and hole."""
    p = poly_plate(list(board_poly().exterior.coords)[:-1], z0, z1)
    p = p.cut(box(WB_RANGE[0] - 4.8, 80, MOTOR_Y - 3.9, MOTOR_Y + 3.9, z0 - 1, z1 + 1))
    for x0, x1, y in POD_SLOTS:
        w = SCR["clear"]
        p = p.cut(cq.Workplane("XY").center((x0 + x1) / 2, y).slot2D(x1 - x0 + w, w, 0)
                  .extrude(z1 - z0 + 2).translate((0, 0, z0 - 1)))
    for x, y in PCB_HOLES:
        p = p.cut(cyl_z(2 * HOLE_R, z0 - 1, z1 + 1, x, y))
    for x, y in KP_HOLES:
        p = p.cut(cyl_z(kp_d or KP_PTH_D, z0 - 1, z1 + 1, x, y))
    return p


def chassis_plate():
    """v3.8: 6061-T6 1.6 plate, the structural chassis. The 4 deg caster pins press into it
    (drilled at 4 deg, reamed Ø0.98 for the Ø1.0 pin: 1.6 of steel in aluminium, more grip than the 0.9 plate;
    modelled as the vertical envelope 1.0/cos4 + 1.6 tan4 = 1.12)."""
    p = _board_layer(PCB_Z0, AL_Z1, kp_d=1.12)
    for x, y in CSK_XY:
        p = p.cut(cq.Workplane("XY").add(cq.Solid.makeCone(CSK_D / 2, CSK_D / 2 - CSK_H, CSK_H, cq.Vector(x, y, PCB_Z0), cq.Vector(0, 0, 1))))
    for x0, x1, y in POD_SLOTS:                                       # v4.5: countersunk slots, the pod screws slide and stay flush
        v = cq.Workplane("YZ").polyline([(y - CSK_D / 2, PCB_Z0), (y + CSK_D / 2, PCB_Z0), (y + CSK_D / 2 - CSK_H, PCB_Z0 + CSK_H), (y - CSK_D / 2 + CSK_H, PCB_Z0 + CSK_H)]).close().extrude(x1 - x0).translate((x0, 0, 0))
        for x in (x0, x1):
            v = v.union(cq.Workplane("XY").add(cq.Solid.makeCone(CSK_D / 2, CSK_D / 2 - CSK_H, CSK_H, cq.Vector(x, y, PCB_Z0), cq.Vector(0, 0, 1))))
        p = p.cut(v)
    return lattice.cut(p, plate_windows(), "XY", PCB_Z0 - 1, PCB_Z1 + 1)


PLATE_RAIL, PLATE_RIB = 2.6, 2.0        # v4.1 ladder frame: metal left along every edge and hole, and rib width


def _board_voids():
    from shapely.geometry import Point, LineString, box as sbox
    v = [sbox(WB_RANGE[0] - 4.8, MOTOR_Y - 3.9, 80, MOTOR_Y + 3.9)]
    v += [LineString([(x0, y), (x1, y)]).buffer(CSK_D / 2) for x0, x1, y in POD_SLOTS]
    v += [Point(x, y).buffer(CSK_D / 2) for x, y in PCB_HOLES]
    v += [Point(x, y).buffer(KP_PTH_D / 2) for x, y in KP_HOLES]
    return v


def plate_windows_v41():
    """v4.1, kept to compare with (topo_plate.py): the plate is a ladder frame like a real car's: rails along the edges, a cross beam between the kingpins,
    an X under the servo, a solid nameplate that carries the lockup, an X under the cell. The cell is covered by cell_guard()."""
    from shapely.geometry import Point, box as sbox
    from shapely.ops import unary_union
    g = board_poly().difference(unary_union(_board_voids())).buffer(-PLATE_RAIL)
    keep = [Point(x, y).buffer(2.0) for x, y in SKIDS]
    keep += [sbox(-6.4, min(s * 6.4, s * 11), -2.4, max(s * 6.4, s * 11)) for s in (1, -1)]      # bridge feet
    keep += [sbox(-1.3, -20, 1.3, 20), sbox(24.6, -20, 35.2, 20), sbox(50.6, -20, 80, 20)]       # kingpin beam, nameplate, tail (slots, scale)
    ribs = [[(0, 9.5), (24.6, -9.5)], [(0, -9.5), (24.6, 9.5)],                                  # X: kingpins -> cockpit
            [(-9, 0), (0, 0)],
            [(35.2, 14.0), (50.6, -5.5)], [(35.2, -5.5), (50.6, 14.0)],                          # X under the cell
            [(36.4, -14.5), (43.5, -11.5)], [(43.5, -11.5), (50.6, -14.5)]]
    return lattice.windows(g, ribs, PLATE_RIB, keep, r=0.8, amin=4.0)


PLATE_MIN = 1.6                         # v4.2: narrowest metal anywhere on the plate = its thickness (laser or waterjet)


def plate_windows():
    """v4.2: the layout topology optimization asked for (topo_plate.py, CHASSIS_V42.md), drawn as clean ribs: one spine from the nose
    that opens into two wide side rails ahead of the cockpit, and a beam with a zigzag of ribs under the cell. Metal sits at the outside,
    where bending and twist need it; v4.1 had it crossing in the middle. The tail stays solid (serial number, wheelbase scale, pod slots)."""
    from shapely.geometry import Point, Polygon, LineString, box as sbox
    from shapely.ops import unary_union
    g = board_poly().difference(unary_union(_board_voids()))
    keep = [Point(x, y).buffer((CSK_D / 2) + 1.5) for x, y in PCB_HOLES] + [Point(x, y).buffer(2.0) for x, y in SKIDS]
    keep += [LineString([(a, y), (b, y)]).buffer(CSK_D / 2 + 1.2) for a, b, y in POD_SLOTS]
    keep += [sbox(-6.4, min(s * 6.4, s * 11), -2.4, max(s * 6.4, s * 11)) for s in (1, -1)]                              # bridge feet
    keep += [sbox(-2.6, min(s * 9.4, s * 20), 2.6, max(s * 9.4, s * 20)) for s in (1, -1)]                               # kingpin tabs
    keep += [sbox(24.6, -20, 35.2, 20), sbox(55.2, -20, 80, 20), g.difference(g.buffer(-PLATE_MIN))]                     # nameplate, tail, rim
    rib = lambda *p, w=PLATE_MIN: LineString(p).buffer(w / 2)
    a = [Polygon([(7.4, 0), (14.4, 5.6), (24.6, 5.6), (24.6, -5.6), (14.4, -5.6)])]                                      # under the servo
    for s in (1, -1):
        a += [Polygon([(-7.4, s * 1.4), (3.6, s * 1.4), (2.6, s * 5.2), (1.6, s * 7.3), (-1.8, s * 7.3), (-7.4, s * 5.6)]),
              Polygon([(4.0, s * 7.4), (5.6, s * 2.2), (9.6, s * 5.6), (9.8, s * 7.4)])]
    cell = Polygon([(35.2, 13.2), (44.6, 13.2), (53.6, 10.0), (53.6, -1.0), (52.4, -14.3), (43.4, -14.3), (47, -6.8), (35.2, -6.8)])
    ribs = [rib((34, 4.6), (56, 4.6), w=2.6), rib((40.9, 4.6), (42.0, 16)), rib((47.0, 4.6), (48.1, 16)),
            rib((36.0, -7.5), (40.0, 4.6), (44.2, -7.4), (47.8, 4.6), (51.6, -4.6)), rib((55.5, -2.6), (51.6, -4.6), (43.4, -10.4))]
    q = unary_union(a + [cell.difference(unary_union(ribs))]).intersection(g).difference(unary_union(keep))
    q = q.buffer(-1.0, join_style=1).buffer(1.0, quad_segs=6).simplify(0.01)
    return [Polygon(p.exterior) for p in (q.geoms if hasattr(q, "geoms") else [q]) if p.area >= 3.0]


def cell_guard():
    """v4.1: 0.25 mm black FR4 (G10) sheet bonded on the ladder, in the 0.4 air gap under the cell: nothing from the track can
    reach the pouch through the windows, and the cell never rests on a metal edge."""
    return box(24.0, 54.4, -4.8, 13.9, PCB_Z1, PCB_Z1 + 0.25).edges("|Z").fillet(1.0)


def csk_screw(x, y, z, up=True):
    """DIN 965 M2 x 5 A2: head face at z, pointing up (from below) or down (from above). Shank drawn at the pilot size."""
    r, k, L = SCR["head"] / 2 - 0.05, 0.9, SCR["L"]
    h = cq.Workplane("XY").add(cq.Solid.makeCone(r, 0.95, k, cq.Vector(0, 0, 0), cq.Vector(0, 0, 1))).union(cyl_z(SCR["pilot"] - 0.02, 0.3, L, 0, 0))
    for w, l in ((0.35, 2.1), (2.1, 0.35)):
        h = h.cut(box(-l / 2, l / 2, -w / 2, w / 2, -1, 0.55))
    return (h if up else h.rotate((0, 0, 0), (1, 0, 0), 180)).translate((x, y, z))


def flush_screws():
    """v4.5: 10x M2 x 5 countersunk from below, flush: crash box 2, bridge 2, servo clamp 2, cockpit legs 4."""
    return union_all(csk_screw(x, y, PCB_Z0 + 0.06) for x, y in CSK_XY)


def bridge_nuts():
    return union_all(thin_nut_z(x, y, PCB_Z1 + 1.5) for x, y in BRIDGE_XY)


def thin_nut_z(x, y, z):
    n = cq.Workplane("XY").polygon(6, WNUT_S / math.cos(math.pi / 6)).extrude(WNUT_M).cut(cyl_z(1.62, -1, 3, 0, 0))
    return n.translate((x, y, z))


def pcb_mask_edges():
    """Thin plated edge ring around the outline (visual: silver edge, castellated feel)."""
    return None


# underside branding. Board finish: immersion silver (whole board) so the exposed copper reads as the chrome
# brand; the lockup swooshes + stripes are exposed silver too (fab review: JLCPCB/PCBWay silkscreen is
# white/black/yellow only). Optional volt/blue = post-fab pad print, not part of the board order.
GOLD_T = 0.05
LASER_D = 0.05                   # MJF PA12 markings: fibre-laser marked after print (MJF needs >=0.5 mm strokes)
TEAL_T = 0.03
LOCKUP_W, LOCKUP_X0 = 20.0, 27.7         # v4.5: 20 wide (was 25), clear of the leg screw at (25.5, -6.9)


def _lockup_origin():
    h = LOCKUP_W * BRAND["_lockup_aspect"]
    return (LOCKUP_X0 + h / 2, 0.0, PCB_Z0)          # image up = +x (rear) on the underside plane


def underside_gold():
    """Exposed silver: the VEXAR Micro Motorsport lockup (letters), model/serial text, the wheelbase scale."""
    z = PCB_Z0
    o = (0, 0, -1)
    items = [
        brand_solid("lockup_word", _lockup_origin(), (0, 1, 0), o, LOCKUP_W, -GOLD_T),
        brand_solid("lockup_tag", _lockup_origin(), (0, 1, 0), o, LOCKUP_W, -GOLD_T),
        text_solid("S-43", (60.2, 1.6, z), (0, 1, 0), o, 2.4, -GOLD_T),
        text_solid("No. 001", (56.4, 4.4, z), (0, 1, 0), o, 1.7, -GOLD_T),
        text_solid("WHEELBASE", (65.0 - 0.5, 1.4, z), (0, 1, 0), o, 0.9, -GOLD_T, bold=False),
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


def _underside_lines_2d():
    """Atelier underside (v2.4), after the machined-alloy look of premium 1:43 chassis: a bright
    'diamond-cut' line inset along every edge of the board (outline, gear-well channel, pod slots,
    holes), four lengthwise pockets ahead of the cockpit and two trapezoid side pockets.
    All of it is exposed immersion-silver copper on B.Cu with a B.Mask opening, isolated (no net),
    so it costs nothing: no part, no mass, no height. Returns a shapely geometry (x, y)."""
    from shapely.geometry import Polygon, Point, box as sbox, LineString
    from shapely.ops import unary_union
    o = board_poly()
    voids = [sbox(WB_RANGE[0] - 4.8, MOTOR_Y - 3.9, 80, MOTOR_Y + 3.9)]
    voids += [LineString([(x0 - 0.0, y), (x1 + 0.0, y)]).buffer(CSK_D / 2) for x0, x1, y in POD_SLOTS]
    voids += [Point(x, y).buffer(CSK_D / 2) for x, y in PCB_HOLES]
    voids += [Point(x, y).buffer(KP_PTH_D / 2) for x, y in KP_HOLES]
    board = o.difference(unary_union(voids))
    edge = board.buffer(-0.40, join_style=2).difference(board.buffer(-0.65, join_style=2))
    pockets = []                                         # v4.0: pocket outlines removed (clean underside)
    keep_out = unary_union([Point(x, y).buffer(1.6) for x, y in SKIDS])      # PA12 buttons sit on the mask
    return unary_union([edge] + pockets).difference(keep_out)


def underside_lines():
    """Laser-engraved lines: the lockup's two swooshes plus the Atelier edge line and pocket outlines
    (_underside_lines_2d). Volt / signal blue in the swooshes is an optional post-process pad print."""
    z = PCB_Z0
    items = [brand_solid(k, _lockup_origin(), (0, 1, 0), (0, 0, -1), LOCKUP_W, -TEAL_T) for k in ("lockup_volt", "lockup_blue")]
    g = _underside_lines_2d()
    polys = list(g.geoms) if hasattr(g, "geoms") else [g]
    for p in polys:
        if p.area < 1e-3:
            continue
        w = cq.Workplane("XY").polyline(list(p.exterior.coords)[:-1]).close()
        for h in p.interiors:
            w = w.polyline(list(h.coords)[:-1]).close()
        items.append(w.extrude(TEAL_T).translate((0, 0, z - TEAL_T)))
    return union_all(items)


SKIDS = [(-10.8, 0.0), (17.0, 9.0), (17.0, -9.0), (52.8, 4.4), (52.8, -4.4), (69.6, 3.4)]
SKID_H = 1.0                     # proud of the PCB: the pod screws are countersunk since v4.5


def skid_buttons():
    """v4.5: Ø3 dots punched from stock 1.0 UHMW-PE slide tape (a printed Ø2.6 button is under JLC's 5 x 5 x 5 minimum part)."""
    return union_all(cyl_z(3.0, PCB_Z0 - SKID_H, PCB_Z0, x, y).faces("<Z").edges().fillet(0.2) for x, y in SKIDS)


def button_screws():
    """v4.5: the same M2 x 5 countersunk, from above: one through the harness lid into the front left cockpit leg."""
    return union_all(csk_screw(x, y, DECK_Z + DECK_T + LID_EAR, up=False) for x, y in LEGS[:1])


# ---------------------------------------------------------------- v3.8 off-the-shelf electronics (no custom PCB)
# (x 18.0-33.2: the pod's front wall comes to x 33.6 at WB 59)
# v4.5: DRV8833 mini module (AliExpress), 18.5 x 16, VM 2.7-10.8 V, 1.5 A a bridge, both bridges in parallel. It stands on its long edge in the free cabin
# space right of the cockpit (shell 19-24 mm above the plate there), bonded with 0.6 VHB to the cockpit's
# right wall, components facing out. The 220 uF polymer cap is soldered across its VIN/GND holes.
DRV = dict(x0=14.1, x1=32.6, yb=-10.2, t=1.0, z0=PCB_Z1 + 1.0, h=16.0)        # 0.6 VHB between board and wall (-9.0..-8.4)


def drv_pad(k, rear):
    """Pad k (0 at the top) of the module's rows, seen on the component side. The rows of six run along its 16 mm edges:
    rear row IN4 IN3 GND VCC IN2 IN1, front row EEP OUT1 OUT2 OUT3 OUT4 ULT (read off the board's own print, 2026-12-27)."""
    d = DRV
    return (d["x1"] - 1.6 if rear else d["x0"] + 1.6, d["yb"], d["z0"] + 14.35 - 2.54 * k)


def motor_driver():
    """The bare black board with its twelve plated holes open."""
    d = DRV
    b = box(d["x0"], d["x1"], d["yb"], d["yb"] + d["t"], d["z0"], d["z0"] + d["h"])
    return b.cut(union_all(cyl_y(1.0, d["yb"] - 1, d["yb"] + 2, x, z) for r in (0, 1) for k in range(6) for x, _, z in [drv_pad(k, r)]))


def driver_pads():
    d = DRV
    return union_all(cyl_y(1.9, d["yb"] - 0.06, d["yb"] + d["t"] + 0.06, x, z).cut(cyl_y(1.0, d["yb"] - 1, d["yb"] + 2, x, z))
                     for r in (0, 1) for k in range(6) for x, _, z in [drv_pad(k, r)])


def driver_parts():
    """TSSOP-16 DRV8833 and its legs, the small parts round it."""
    d = DRV; xc, zc, y = (d["x0"] + d["x1"]) / 2, d["z0"] + 8.0, d["yb"]
    return box(xc - 2.2, xc + 2.2, y - 1.1, y - 0.05, zc - 2.5, zc + 2.5).union(box(xc - 4.6, xc - 3.6, y - 0.5, y, zc + 2.8, zc + 4.6))


def driver_legs():
    d = DRV; xc, zc, y = (d["x0"] + d["x1"]) / 2, d["z0"] + 8.0, d["yb"]
    legs = union_all(box(xc - 3.2, xc + 3.2, y - 0.25, y - 0.02, zc - 2.275 + 0.65 * k - 0.12, zc - 2.275 + 0.65 * k + 0.12) for k in range(8))
    return legs.cut(box(xc - 2.2, xc + 2.2, y - 3, y + 1, zc - 3, zc + 3)).union(box(xc - 0.8, xc + 1.2, y - 0.6, y, zc + 3.6, zc + 4.6))


def driver_cap():
    d = DRV
    # 220 uF polymer, case B, lying in the free corner under the chip, two short wires to the VCC and GND holes (rear row, 4th and 3rd)
    return box(d["x1"] - 7.6, d["x1"] - 4.1, d["yb"] - 1.98, d["yb"] - 0.08, d["z0"] + 0.5, d["z0"] + 3.3)


# Molex PicoBlade 1.25 in-line pairs (51021 receptacle + 51047 plug), different pin counts so nothing mis-plugs:
# 2p battery (unchanged), 3p front lamps (one pin blank), 4p rear pod (motor + rear lamps).
# The servo keeps its own JST-SHR plug, mated to a Spektrum SPMA2000 ultra-micro extension cut to length.
PLUGS = dict(servo=(18.2, 22.4, 0.6, 8.8, PCB_Z1 + 6.9, PCB_Z1 + 9.5),
             front=(-2.2, 3.4, -5.0, 5.0, PCB_Z1 + 0.05, PCB_Z1 + 3.25),
             pod=(22.4, 32.4, -15.2, -12.0, PCB_Z1 + 5.4, PCB_Z1 + 12.6))     # pod front wall is at x 33.6 at WB 59


def inline_plugs():
    return {k: box(*v) for k, v in PLUGS.items()}


# ---------------------------------------------------------------- front: crash box, lights, bulkhead
LED_X = -12.2
# v4.6 (owner, 2026-12-28): the shell cannot be printed clear, so its lamps are round holes, two a side, and one LED stands on the axis of each hole.
# (y, z) of the hole centres, chassis frame; shell_wr1.py cuts the same numbers (LAMP_F, LAMP_R there) and shell_check.py looks along each axis.
# Other shells keep one LED a side at the old low place.
LAMP_F = [(10.4, 14.45), (13.5, 14.45), (16.6, 14.45)] if _SHELL == "WR1" else [(11.0, 10.7)]


def crash_box():
    """MJF PA12 front crash structure: carries the lamp board and the two front magnets."""
    z0 = PCB_Z1
    half = [(-12.4, 0), (-12.4, 8.0), (-11.0, 10.6), (-8.6, 10.6), (-8.6, 0)]
    base = poly_plate(sym(half), z0, z0 + 1.4)
    cb = base.union(union_all(mag_post(MAG_F_X, y, z0, MAG_F_Z1, CUP_D) for y in MAG_F_Y)).union(box(-11.3, -8.6, -4.6, 4.6, z0, z0 + 2.2))
    for x, y in [(-10.0, 3.2), (-10.0, -3.2)]:                     # v4.0: blind M1.4 pilots (were clearance holes with no thread), 0.8 wall to the lamp slot
        cb = cb.union(cyl_z(SCR["boss"], z0, z0 + 4.8, x, y)).cut(cyl_z(SCR["pilot"], z0 - 1, z0 + 3.7, x, y))      # v4.5
    cb = cb.cut(box(LED_X - 0.6, LED_X + 1.0, -12.05, 12.05, z0 + 1.0, z0 + 2))           # lamp-board rabbet, board bonded on it
    # v2.9 DfAM: was a closed slot with a 0.15 front lip (unprintable) on a 0.6 floor; now an open rabbet, floor 0.8
    return cb


def poly_yz(pts, x0, x1):
    return cq.Workplane("YZ").polyline(pts).close().extrude(x1 - x0).translate((x0, 0, 0))


def lamp_board_front():
    """0.8 mm FR4 lamp board standing on the crash box, 2x side-view white LEDs per side,
    behind the body's headlamp openings. v4.6: with an arm a side up to the round lamps of WR-1."""
    b = box(LED_X, LED_X + 1.0, -12.0, 12.0, PCB_Z1 + 1.0, 11.8)   # v2.9: sits on the 0.8 rabbet floor
    if len(LAMP_F) > 1:
        arm = [(9.3, 11.0), (9.3, 14.9), (9.8, 15.4), (17.2, 15.4), (17.7, 14.9), (17.7, 13.8), (12.0, 9.2), (11.4, 9.2)]      # top 15.4: the shell's socket round the magnet post comes down to 15.8
        b = b.union(union_all(poly_yz([(s * y, z) for y, z in arm], LED_X, LED_X + 1.0) for s in (1, -1)))
        b = b.cut(union_all(cyl_x(0.6, LED_X - 1, LED_X + 2, s * y, z) for s in (1, -1) for y, z in LAMP_F))      # the two litz leads go through behind each LED
    return b


def leds_front():
    return union_all(box(LED_X - 0.6, LED_X, s * y - 0.8, s * y + 0.8, z - 0.5, z + 0.5) for s in (1, -1) for y, z in LAMP_F)


MAG_D, MAG_T = 3.0, 1.5
# Height-adjustable magnet studs, so one chassis fits shells of different heights.
# v2.2 ATELIER (all stock): the stud is a DIN 913 M2 set screw (steel 45H, black oxide, 0.9 hex socket
# in its lower end); a DIN 934 M2 nut (A2, s 4.0 x 1.6) is run onto its top end with threadlocker and the
# N52 magnet is bonded on the nut face + screw end (the steel also holds it). No custom cup.
# The stud runs in an M2 thread formed in a PA12 boss (friction + low-strength threadlocker). 0.4 mm per turn.
# Set it with the body ON, from underneath: a 0.9 hex key through the PCB hole (front) or
# straight up under the tail plate (rear), turn until the magnet just touches the strike plate.
TAIL_Z_V35 = 6.0                        # tail plate datum (TAIL_Z below must match)
CUP_D = 5.1                             # magnet cup: Ø3.1 pocket + 1.0 walls
MAG_F_X, MAG_F_Y = -9.1, (6.6, -6.6)               # cup clears the lamp board at the lowest setting
MAG_R_X, MAG_R_Y = WB + 8.5, (14.0, -14.0)                   # v3.7 2 mm forward (was WB + 10.5): the GT-R shell has an inner tail-lamp wall at x 72; v3.5: rides on the pod, OUTSIDE the board (half width 12.8)
                                                             # so the stud can run down past it at any wheelbase
# v4.5: fixed printed posts, magnet bonded in a pocket on top. No stud, no nut, and no steel under the antenna any more.
# The height is made for the WR-1 shell; another shell brings its strike plates to these heights (INTERFACES.md).
MAG_SEAT = {"F": 17.6, "R": 17.9}
MAG_F_RANGE, MAG_R_RANGE = ((MAG_SEAT[k] - 0.1, MAG_SEAT[k] + 0.25) for k in "FR")      # the glue line and the 0.15 gap take this much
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
    if os.path.basename(BODY_STL).startswith("WR1"):
        for key, x, y in (("F", MAG_F_X, MAG_F_Y[0]), ("R", MAG_R_X, MAG_R_Y[0])):
            out[key] = MAG_SEAT[key]
            out[key + "_raw"] = round(_shell_low(x, y)[0] - STRIKE_T - MAG_GAP, 2)
        return out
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



def mag_post(x, y, z0, z1, d):
    """v4.6: shaft as thick as the cup (was 4.0): the shell's crash sockets push on the top of the post, and the foot carried it with half the strength.
    Printed post with a magnet cup on top: shaft d, 45 deg cone, cup CUP_D, pocket Ø3.1 x 1.5 (magnet flush)."""
    zc = z1 - MAG_T - 1.2
    p = cyl_z(d, z0, z1, x, y).union(cyl_z(CUP_D, zc, z1, x, y))
    if CUP_D > d:
        p = p.union(cq.Workplane("XY").add(cq.Solid.makeCone(d / 2, CUP_D / 2, (CUP_D - d) / 2, cq.Vector(x, y, zc - (CUP_D - d) / 2), cq.Vector(0, 0, 1))))
    return p.cut(cyl_z(MAG_D + 0.1, z1 - MAG_T, z1 + 5, x, y))


def magnets_front():
    return union_all(cyl_z(MAG_D, MAG_F_Z1 - MAG_T, MAG_F_Z1, MAG_F_X, y) for y in MAG_F_Y)





def _brk(b, c):
    """Edge break on the top face of a sheet part (skipped where OCC refuses)."""
    try:
        r = b.edges(">Z").chamfer(c)
        return r if all(v.isValid() for v in r.vals()) else b
    except Exception:
        return b


BRIDGE_RIB = 1.0                 # v4.0 rib height on the bridge (z 11.9..12.9)


def front_bridge():
    """v4.5: one metal-printed part (JLC3DP SLM TC4), 1.5 everywhere, holes >= Ø1.5: a plate over the kingpins on two legs with feet.
    M2 screws from below into thin nuts on the feet. A 1.5/1.0 brass tube piece in each eye guides the kingpin; its lower end is the spring seat."""
    from shapely.geometry import Point, box as sbox
    from shapely.ops import unary_union
    zt, z0 = KP_TOP, PCB_Z1
    zp = zt - KP_ARM_T
    g = [sbox(-6.6, -7.4, -1.5, 7.4)]
    for s in (1, -1):
        g.append(unary_union([Point(0.47, s * KP_Y).buffer(2.3, 24), sbox(-6.0, min(s * 5.6, s * 7.4), -1.5, max(s * 5.6, s * 7.4))]).convex_hull)
    g = unary_union(g).buffer(-0.8, join_style=1).buffer(0.8, join_style=1).buffer(0.8).buffer(-0.8).simplify(0.01)
    g = g.difference(sbox(-4.9, -3.4, -3.2, 3.4).buffer(0.0))                                                        # window: lighter, and air for the plug
    w = cq.Workplane("XY").polyline(list(g.exterior.coords)[:-1]).close()
    for h in g.interiors:
        w = w.polyline(list(h.coords)[:-1]).close()
    b = w.extrude(zt - zp).translate((0, 0, zp))
    for s in (1, -1):
        b = b.union(box(-5.7, -2.6, *sorted((s * 3.9, s * 5.4)), z0, zp + 0.1))
        b = b.union(box(-6.7, -1.5, *sorted((s * 5.2, s * 10.5)), z0, z0 + 1.5).edges("|Z").fillet(0.7)).union(box(-5.7, -2.6, *sorted((s * 3.9, s * 5.4)), z0, z0 + 1.5))
    for (x, y) in BRIDGE_XY:
        b = b.cut(cyl_z(SCR["clear"], z0 - 1, z0 + 2, x, y))
    for s in (1, -1):
        b = b.cut(caster(cyl_z(TUBE[0], zt - 3, zt + 2, 0.0, s * KP_Y), s))
    return b


def _bridge_text(d, dz=0.0):
    zt = KP_TOP + dz
    return text_solid("No. 001", (-2.35, 0.0, zt), (0, 1, 0), (0, 0, 1), 1.1, d)


def servo_clamp():
    """v4.5 MJF PA12, one piece: a strap on the servo's screw housing and motor cage, an arch over its gear, a cheek at each end that
    stops the board's ears, two feet screwed from below."""
    z0 = PCB_Z1 + SERVO["dz"]; zs = z0 + SERVO["h"] + 0.05
    ya, yg = SERVO["y0"], SERVO["y0"] + 18.4                     # the board's two ends; the gear stands outside yg
    t, xa, xb = 1.1, 14.7, 17.7
    zg = z0 + 7.5 + 0.35                                         # over the gear
    c = box(xa, xb, ya - 0.1 - t, yg - 0.35, zs, zs + t)
    c = c.union(box(xa, xb, yg - 1.35, yg - 0.35, zs, zg + t)).union(box(xa, xb, yg - 1.35, yg + 3.15, zg, zg + t))
    c = c.union(box(9.4, xb, ya - 0.1 - t, ya + 1.0, zs, zs + t))                                           # over the right foot
    # right cheek: bears on the front ear
    c = c.union(box(8.6, 13.7, ya - 0.1 - t, ya - 0.1, PCB_Z1, zs + t))
    # left cheek: outside the gear, with a finger that reaches in front of it to the other front ear
    ch = box(9.8, 16.3, yg + 1.9, yg + 3.15, PCB_Z1, zg + t)
    ch = ch.cut(cq.Workplane("XZ").polyline([(0, 8.6), (0, 40), (xa, 40), (xa, zg + t)]).close().extrude(60, both=True))
    fin = cq.Workplane("XY").polyline([(8.4, yg + 0.1), (9.8, yg + 0.1), (9.8, yg + 1.9), (11.4, yg + 1.9), (11.4, yg + 3.15), (9.8, yg + 3.15), (8.4, yg + 1.6)]).close().extrude(3.0).translate((0, 0, PCB_Z1))
    c = c.union(ch).union(fin).union(box(xa, 16.3, yg + 1.9, yg + 3.15, zg - 1.2, zg + t))
    for s, (x, y), ye in ((1, SCLAMP_XY[0], yg + 3.15), (-1, SCLAMP_XY[1], ya - 0.1 - t)):
        foot = cyl_z(SCR["boss"] + 0.2, PCB_Z1, PCB_Z1 + 4.7, x, y).union(box(x - 1.7, x + 1.7, *sorted((y, ye)), PCB_Z1, PCB_Z1 + 4.7))
        c = c.union(foot).cut(cyl_z(SCR["pilot"], PCB_Z1 - 1, PCB_Z1 + 3.7, x, y))
    return c


# ---------------------------------------------------------------- sliding-pillar front suspension
KP_TOP = 11.9                    # kingpin top (in the bulkhead arm); inside rim cavity (AZ + 4.8 = 12.3)
TUBE = (1.5, 1.0)                # v4.5: one stock brass tube, OD 1.5 / ID 1.0, cut by hand: knuckle bushes, bridge eyes, worm sleeve
KP_ARM_T = 1.5                   # aluminium bridge plate thickness over the kingpin (stock 1.0 sheet)
KN_Z = (5.5, 9.5)                # knuckle slides on the kingpin; bottom = droop stop (0.3 above the PCB)
SEAT_Z, SEAT_R = 8.8, 0.85       # spring pocket in the knuckle top (bush top = spring seat)
# v2.2 spring: STOCK Lee Spring CID010ZL03S (stainless, OD 1.30 / wire 0.10, free 5.79 as listed),
# trimmed by the workshop to 6 coils (4 active): free ~2.3. k = G d^4/(8 D^3 Na) = 69e3*1e-4/(8*1.2^3*4)
# = 0.125 N/mm; installed 1.8 (seat 8.8 -> collar 10.6) = 0.063 N preload = the corner load (drawn ride
# height). Bump: the knuckle top hits the printed collar after BUMP mm (spring 1.05 long, 0.157 N,
# tau 537 MPa, Kw 1.12; stainless 302 wire 0.1 UTS ~2.2 GPa -> safety ~1.8 static). Rate NOT verified
# against Lee's datasheet (site not reachable here): confirm before ordering.
SPRING = dict(d=0.10, D=1.20, Na=4, L0=2.30)
BUMP = 0.60                      # v3.7 was 0.75: front tyre shoulder to the GT-R inner arch >= 0.3 over 0-25 deg steer
EYE_Z = 10.6                      # lower end of the bridge tube = upper spring seat
COLLAR_Z = (KN_Z[1] + BUMP, KP_TOP - KP_ARM_T)       # v4.5: no collar, the bridge arm itself (z 10.4) with the O-ring under it
COLLAR_D = 3.0                   # Ø3.6 would hit the front bearing at full bump
ORING = dict(cs=0.5, OD=2.5, proud=0.2)  # stock NBR 1.5 x 0.5 bonded under the collar: met at 0.40 bump, 40 % squeeze at 0.60 (v3.7)
SPRING_Z = (SEAT_Z, EYE_Z)
ARM_X, ARM_Z = 6.2, 6.3          # steering arm ball, behind the axle (rear-steer)
ARM_Y = KP_Y * (1 - ARM_X / WB_NOM)  # Ackermann aimed at the nominal axle (±3.5 mm WB: <0.4 deg error)
STEER_MAX = 25.0


def kingpins():
    """Stock dowel pins Ø1 x 8 (GB 119)."""
    return union_all(caster(cyl_z(1.0, PCB_Z0 - 0.3, KP_TOP + 0.3, 0.0, s * KP_Y), s)
                     .intersect(box(-3, 3, s * KP_Y - 3, s * KP_Y + 3, KP_TOP - 8.0, KP_TOP)) for s in (1, -1))


def kingpin_bushes(eyes=False):
    """Stock brass tube 1.5 x 1.0, cut to length: one in each knuckle, one in each bridge eye."""
    ring = lambda s, a, b: caster(cyl_z(TUBE[0], a, b, 0.0, s * KP_Y).cut(cyl_z(1.02, 0, 20, 0.0, s * KP_Y)), s)
    return union_all(ring(s, *(((EYE_Z, KP_TOP - 0.05)) if eyes else (KN_Z[0], SEAT_Z))) for s in (1, -1))


AXLE_IN = 0.9                    # front axle starts this far outboard of the kingpin
# v4.8 (owner 2027-01-01): "no bearings in the wheels, front and rear fixed the same way". Every wheel sits on a turning Ø2 axle between two M2 thin nuts;
# the inner nut is also the hex that drives it. The ball bearing stands in the car, BRG_OUT inside the wheel plane, front and rear alike.
BRG_OUT, CUP_D_BRG = 1.18, 7.2   # wheel plane -> outer face of the bearing and its housing; housing Ø (1.1 wall round Ø5)
FBRG_W = 1.5                     # front: one 682 in the knuckle; the axle's inner end runs in the knuckle's own Ø2.02 bore (the kingpin leaves no room for a second bearing)


def knuckle(side, steer=0.0):
    """MJF PA12 knuckle, walls >= 1.0: bore for the stock brass tube, a cup that holds one 682, an Ø2.02 bore behind it that guides the turning axle, Ackermann arm."""
    s = side; yb = s * (TRACK_F / 2 - BRG_OUT); ys = yb - s * FBRG_W; Y = lambda a, b: sorted((a, b))
    k = box(-2.2, 2.05, s * KP_Y - 1.9, s * KP_Y + 1.9, KN_Z[0], KN_Z[1])
    k = k.union(box(-2.2, 2.2, *Y(s * (KP_Y + 1.0), ys), KN_Z[0], KN_Z[1]))
    cup = cyl_y(CUP_D_BRG, *Y(s * (KP_Y + 1.95), yb), 0.0, AZ)
    cup = cup.cut(box(-9, 9, *Y(s * KP_Y, ys), KN_Z[1], 20))                         # under the bridge eye at full bump
    k = k.union(cup)
    az = ARM_Z + ARM_X * math.tan(math.radians(CASTER))
    arm = rod((0.0, s * KP_Y, az), (ARM_X, s * ARM_Y, az), 2.2)
    arm = arm.union(cyl_z(3.4, az - 0.8, az + 0.6, ARM_X, s * ARM_Y))
    k = k.union(arm.intersect(box(-2, ARM_X + 2, -30, 30, KN_Z[0], az + 0.6)))
    flat = box(-4, ARM_X + 4, s * KP_Y - 12, s * KP_Y + 12, KN_Z[0], 30).rotate(
        (0, s * KP_Y, KP_PIVOT_Z), (0, s * KP_Y + 1, KP_PIVOT_Z), -CASTER)
    flat = flat.union(box(-9, 9, *Y(s * (KP_Y + 1.95), s * 30), 0, 30))                          # the flat underside is for the plate's kingpin tab only
    k = k.intersect(flat)
    k = k.cut(cyl_z(TUBE[0], 0, 20, 0.0, s * KP_Y)).cut(cyl_z(2 * SEAT_R, SEAT_Z, 20, 0.0, s * KP_Y))
    k = k.cut(cyl_y(2.02, *Y(s * KP_Y, yb + s * 2), 0.0, AZ)).cut(cyl_y(5.0, *Y(ys, yb + s * 2), 0.0, AZ))
    k = k.cut(cyl_y(3.8, *Y(ys - s * 0.2, yb), 0.0, AZ))                                         # only the outer race touches the floor
    k = k.cut(cyl_z(1.0, 0, 20, ARM_X, s * ARM_Y))                                   # tie-rod hole, drilled by hand (the print file has a solid eye)
    return caster(k.rotate((0, s * KP_Y, 0), (0, s * KP_Y, 1), steer), s)


def stub_axles(steer=0.0, sides=(1, -1)):
    out = []
    for s in sides:
        th, ys = axle_end(s, TRACK_F, 0.0); a = cyl_y(2.0, *sorted((s * (KP_Y + AXLE_IN), ys)), 0.0, AZ).union(th)
        out.append(caster(a.rotate((0, s * KP_Y, 0), (0, s * KP_Y, 1), steer), s))
    return union_all(out)


def coil(x, y, z0, z1, d_mean, wire, turns):
    """Real helical spring: a wire swept along a helix, ground-flat ends implied."""
    pitch = (z1 - z0 - wire) / turns
    path = cq.Wire.makeHelix(pitch, z1 - z0 - wire, d_mean / 2)
    prof = cq.Workplane(cq.Plane((d_mean / 2, 0, 0), (1, 0, 0), (0, 1, 0))).circle(wire / 2)
    sp = prof.sweep(cq.Workplane().add(path), isFrenet=True)
    return sp.translate((x, y, z0 + wire / 2))





def bump_orings():
    """v2.7: stock NBR O-ring 1.5 x 0.5 (OD 2.5) bonded (CA) under each collar, round the spring:
    the knuckle meets it at BUMP - proud = 0.40 and has squeezed it 0.2 (40 %) at BUMP; past that it stiffens
    fast (solid ~0.35). Replaces the hard PA12-on-PA12 hit."""
    z0 = COLLAR_Z[0]; r = (1.5 + ORING["cs"]) / 2; zc = COLLAR_Z[1] - ORING["cs"] / 2
    return union_all(caster(cq.Workplane("XY").add(cq.Solid.makeTorus(r, ORING["cs"] / 2, cq.Vector(0, s * KP_Y, zc), cq.Vector(0, 0, 1))), s)
                     for s in (1, -1))


def springs_front():
    """Stock stainless springs over the kingpins (SPRING), drawn at the installed length (droop)."""
    z0, z1 = SPRING_Z
    return union_all(caster(coil(0.0, s * KP_Y, z0, z1, SPRING["D"], SPRING["d"], SPRING["Na"] + 2), s) for s in (1, -1))


# ---------------------------------------------------------------- linear-servo steering
# v4.5 AGFRC C1.5CLS PRO (AliExpress), drawn from the maker's own dimension drawing (2026-12-27). It is an open frame, not a case: a 18.4 x 15.2 board,
# component side down, with the screw housing (front), the motor (behind it), a Ø7 gear at the left end that stands 1.6 above the body, and an arm 6.0
# tall on the slider. u = along the stroke from the board's right end (car Y), v = across (car X), w = height over the lowest component.
SERVO = dict(x0=8.2, y0=-7.9, l=15.2, w=21.4, h=6.0, dz=0.35, u_arm=9.9, v_scr=5.4, v_mot=9.65)     # dz: the ears stand on two layers of 0.6 VHB (1.2), the components clear the plate by 0.35


def servo_y():
    return SERVO["y0"], SERVO["y0"] + SERVO["w"]


def _sb(u0, u1, v0, v1_, w0, w1):
    """box in the servo frame."""
    X, Y, Z = SERVO["x0"], SERVO["y0"], PCB_Z1 + SERVO["dz"]
    return box(X + v0, X + v1_, Y + u0, Y + u1, Z + w0, Z + w1)


def _sc(d, u0, u1, v, w):
    """cylinder along the stroke in the servo frame."""
    return cyl_y(d, SERVO["y0"] + u0, SERVO["y0"] + u1, SERVO["x0"] + v, PCB_Z1 + SERVO["dz"] + w)


# v4.4 and before:       # SPMSA2005: 16 (stroke axis, Y) x 15 x 8.2
RACK_X = ARM_X
TR_DZ = 1.0                                         # v3.1: tie rods run 1.0 over the arm/bar eyes (Z-bend down through them)
RACK_Y = 6.6                                        # rack-bar ball, each side


def servo_board():
    """Blue-purple circuit board with its four eared corners and Ø1.2 holes, 0.75 thick."""
    X, Y, Z = SERVO["x0"], SERVO["y0"], PCB_Z1 + SERVO["dz"]
    q = [(0.45, 0), (2.5, 0), (3.0, 0.5), (3.0, 1.3), (3.7, 2.0)]                                  # one ear, then mirrored round
    q0 = [(0.6, 2.6), (0, 2.0), (0, 0.45)]
    c = q0 + q
    pts = c + [(18.4 - u, v) for u, v in reversed(c)] + [(18.4 - u, 15.2 - v) for u, v in c] + [(u, 15.2 - v) for u, v in reversed(c)]
    b = poly_plate([(X + v, Y + u) for u, v in pts], Z + 0.85, Z + 1.6)
    for u in (1.5, 16.9):
        for v in (1.55, 13.65):
            b = b.cut(cyl_z(1.2, Z, Z + 3, X + v, Y + u))
    return b


def servo():
    """White nylon: end blocks of the screw housing, the two-window motor cage."""
    e = _sb(2.0, 3.2, 3.0, 7.8, 1.6, 6.0).union(_sb(16.6, 17.6, 3.0, 7.8, 1.6, 6.0))
    vm = SERVO["v_mot"]
    cage = _sb(9.7, 17.6, 7.8, 12.2, 1.6, 3.8).union(_sc(4.9, 9.7, 17.6, vm, 3.55)).intersect(_sb(9, 18, 7.4, 12.3, 1.6, 6.0))
    cage = cage.cut(_sc(4.0, 0, 17.1, vm, 3.55))
    for u in (10.4, 13.8):
        cage = cage.cut(_sb(u, u + 2.4, 7.9, 9.2, 4.0, 7)).cut(_sb(u, u + 2.4, 10.1, 11.7, 4.0, 7))
    return e.union(cage).cut(_sc(1.6, 0, 19, SERVO["v_scr"], 4.0))


def servo_metal():
    """Bright metal: the folded aluminium screw housing with its slot, the lead screw, the Ø4 coreless motor, the shafts."""
    vs, vm = SERVO["v_scr"], SERVO["v_mot"]
    h = _sb(3.2, 16.6, 3.05, 7.75, 1.7, 5.98).edges("|Y").fillet(0.5).cut(_sb(2, 18, 3.55, 7.25, 1.0, 5.55)).cut(_sb(2.9, 16.9, 4.65, 6.2, 5, 7))
    scr = _sc(1.3, 1.6, 18.2, vs, 4.0)
    for k in range(40):
        u = 3.6 + k * 0.32
        scr = scr.union(_sc(1.55, u, u + 0.13, vs, 4.0))
    ends = _sc(2.3, 1.15, 2.0, vs, 4.0).union(_sc(0.6, 18.2, 20.2, vs, 4.0))
    mot = _sc(4.0, 4.6, 17.1, vm, 3.55).union(_sc(0.6, 17.0, 21.4, vm, 3.55)).union(_sc(1.8, 17.1, 18.0, vm, 3.55))
    return h.union(scr).union(ends).union(mot)


def servo_gears():
    """White gear pair at the left end: 7.0 on the screw, 2.3 pinion on the motor."""
    vs, vm = SERVO["v_scr"], SERVO["v_mot"]
    X, Y, Z = SERVO["x0"], SERVO["y0"], PCB_Z1 + SERVO["dz"]
    n = 38; pts = []
    for k in range(n):
        for a, r in ((-0.30, 3.12), (-0.16, 3.5), (0.16, 3.5), (0.30, 3.12)):
            t = 2 * math.pi * (k + a) / n
            pts.append((X + vs + r * math.cos(t), Z + 4.0 + r * math.sin(t)))
    g = cq.Workplane("XZ").polyline(pts).close().extrude(-1.1).translate((0, Y + 18.4, 0)).union(_sc(2.4, 17.7, 19.9, vs, 4.0))
    pn = _sc(1.7, 18.05, 20.2, vm, 3.55)
    for k in range(8):
        t = 45 * k + 10
        pn = pn.union(_sb(18.3, 20.2, vm - 0.18, vm + 0.18, 3.55, 3.55 + 1.12).rotate((X + vm, 0, Z + 3.55), (X + vm, 1, Z + 3.55), t))
    return g.cut(_sc(0.6, 17, 21, vs, 4.0)).union(pn.cut(_sc(0.6, 17, 22, vm, 3.55)))


def servo_chips():
    """Underside of the board: the SO-8 controller and the small parts (seen from below through the plate windows)."""
    b = _sb(5.6, 10.5, 5.6, 9.5, 0.0, 0.85)
    for u, v in ((2.6, 3.5), (3.6, 11.2), (12.6, 4.0), (13.4, 9.0), (15.2, 11.0), (12.0, 11.4)):
        b = b.union(_sb(u, u + 0.8, v, v + 1.4, 0.35, 0.85))
    return b


def servo_lead():
    """The servo's own three wires, cut short, from the hole in its board to the plug that lies on its motor."""
    z = PCB_Z1
    return union_all(_path([(18.0 + 0.7 * k, -5.7, z + 2.0), (18.6 + 0.8 * k, -6.4, z + 4.0), (19.0 + 1.25 * k, -4.6, z + 7.6), (19.05 + 1.25 * k, -2.0, z + 8.2), (19.05 + 1.25 * k, 0.6, z + 8.2)], 0.75) for k in range(3))


def servo_pads():
    """Two layers of 0.6 VHB under each ear."""
    return union_all(_sb(u, u + 2.6, v, v + 1.7, -SERVO["dz"], 0.85) for u in (0.2, 15.6) for v in (0.2, 13.3))


def servo_slider(shift=0.0):
    """The slider's own arm, as delivered: 1.3 thick, 2.9 wide at the foot, three Ø1.0 holes, top 12.0 above the lowest component."""
    X, Y, Z, u, v = SERVO["x0"], SERVO["y0"] + shift, PCB_Z1 + SERVO["dz"], SERVO["u_arm"], SERVO["v_scr"]
    a = cq.Workplane("YZ").polyline([(Y + u - 1.45, Z + 5.3), (Y + u + 1.45, Z + 5.3), (Y + u + 1.2, Z + 11.2), (Y + u + 0.6, Z + 12.0), (Y + u - 0.6, Z + 12.0),
                                    (Y + u - 1.2, Z + 11.2)]).close().extrude(1.3).translate((X + v - 0.65, 0, 0))
    a = a.union(box(X + v - 0.75, X + v + 0.75, Y + u - 1.7, Y + u + 1.7, Z + 4.8, Z + 6.0))
    for w in ARM_HOLES:
        a = a.cut(cyl_x(1.0, 0, 30, Y + u, Z + w))
    return a


ARM_HOLES = (7.6, 9.2, 10.8)


def servo_pins(shift=0.0):
    """Two bits of the 0.8 music wire, 3 long, through the rack bar and the arm's top and bottom holes, a drop of CA on each."""
    X, Z, y = SERVO["x0"] + SERVO["v_scr"] - 0.7, PCB_Z1 + SERVO["dz"], SERVO["y0"] + shift + SERVO["u_arm"]
    return union_all(cyl_x(0.8, X - 1.5, X + 1.5, y, Z + w) for w in (ARM_HOLES[0], ARM_HOLES[1]))


def rack_bar(shift=0.0):
    """MJF PA12: a channel that takes the servo's arm from the front, two Ø0.8 wire pins through the arm's own holes, then over the
    screw housing and down in front of the board to the tie-rod line."""
    X, Z, yc = SERVO["x0"], PCB_Z1 + SERVO["dz"], SERVO["y0"] + SERVO["u_arm"]
    xa = X + SERVO["v_scr"] - 0.65 - 0.05                                                      # arm's front face
    zt, w = Z + 6.4, 2.75
    b = box(X - 1.4, xa, yc - w, yc + w, zt, zt + 1.2)
    b = b.union(box(xa - 1.3, xa + 1.3, yc - w, yc + w, zt, Z + 10.4)).cut(
        cq.Workplane("YZ").polyline([(yc - 1.55, zt - 1), (yc + 1.55, zt - 1), (yc + 1.3, Z + 11), (yc - 1.3, Z + 11)]).close().extrude(5).translate((xa, 0, 0)))
    b = b.union(cq.Workplane("XZ").polyline([(xa - 1.2, zt + 1.1), (xa - 1.2, Z + 9.6), (xa - 4.2, zt + 1.1)]).close().extrude(1.2).translate((0, yc + 0.6, 0)))   # rib
    b = b.union(box(X - 1.4, X - 0.2, yc - 2.4, yc + 2.4, ARM_Z - 0.6, zt + 1.2))
    b = b.union(box(RACK_X - 1.5, RACK_X + 1.5, -RACK_Y - 1.5, RACK_Y + 1.5, ARM_Z - 0.6, ARM_Z + 0.6))
    for s in (1, -1):
        b = b.cut(cyl_z(0.9, 0, 30, RACK_X, s * RACK_Y))                              # drilled by hand, solid in the print file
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
        a, b = (RACK_X, s * RACK_Y + shift, ARM_Z + TR_DZ), caster_pt((bx, by, ARM_Z + TR_DZ + ARM_X * math.tan(math.radians(CASTER))), s)
        legs = [rod((p[0], p[1], p[2] - 1.8), p, 0.8) for p in (a, b)]   # Z-bends down through the eye and the bar
        out.append(rod(a, b, 0.8).union(sphere(a, 0.8)).union(sphere(b, 0.8)).union(union_all(legs)))
    return union_all(out)


def servo_stroke_for(steer):
    return steering_state(steer)[0]


# ---------------------------------------------------------------- cockpit: battery, XIAO, camera, antenna
BATT = dict(x0=23.5, l=31.7, y0=-4.8, w=19.9, h=7.6)   # 1S 702030 RC cell, 31.7 x 19.9 x 6.9, lengthwise, left
DECK_Z = PCB_Z1 + 0.4 + BATT["h"] + 0.4                # 12.9: deck over the cell
DECK_T = 1.0
XIAO = dict(x0=33.4, l=21.0, yc=5.6, w=17.8, h=7.6)    # XIAO S3 on the Sense board, camera relocated (stack 1+2.4+1+3.2, est.)
CAM = dict(x0=27.0, d=5.2, s=8.5, zc=24.8)             # OV2640/OV3660 24-pin module on 75 mm flex, lens over the cowl (v2.6: 0.6 lower for the tilt)
CAM_TILT = 6.0      # deg, nose down (v2.6). The app shows the frame object-fit:cover, so a landscape phone sees only the
                    # middle ~62 % of the rows: at 0 deg half of that was ceiling. 6 deg centres the 100-1000 mm track band
                    # (ground at -1.5..-12.6 deg from the lens) and keeps the hood edge in view. No effect on latency.
LENS = (CAM["x0"] - 0.7, 0.0, CAM["zc"])


def cam_tilt(shape):
    """Pitch a camera-frame solid nose-down by CAM_TILT about the lens centre."""
    return shape.rotate(LENS, (LENS[0], 1.0, LENS[2]), -CAM_TILT)
DASH = False        # v3.5 owner: "remove the tray under the camera". The dash (v2.6, made for the GT-R shell, which had
                    # no cowl) is gone; the shell's own hood/cowl now closes the view down into the front suspension.
DASH_Z = 20.85      # dash top: >=0.35 under the hood lip it tucks under (21.1-21.5), 1.5 under the sight line to the hood edge
SPINE = dict(x0=56.2, x1=58.35, y0=10.3, y1=13.7, z1=22.4)   # v3.5: raked fin, top 25.0 -> 22.4   # v2.9: 2.4 -> 3.0 wide, walls beside the Ø1.25 coax groove 0.58 -> 0.88
# LEGS is set with the plate holes.  # rear legs clear the axle at WB 59; v2.9: x 56.2 -> 56.5 so the Ø2.8 legs keep 0.1 off the battery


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


SIDE = dict(x0=17.8, x1=51.4, y0=17.1, y1=18.1, z0=4.7)     # v4.0 side box: 0.9 inside the shell's sill


def side_box():
    """v4.0: slotted wall hung from the cockpit deck along the left sill, part of the cockpit print. Between it and
    the cell is the harness channel (1.3-2 mm wide, open at the bottom end over the plate edge): all the wires that
    drop from the XIAO run inside it. It also guards the cell's long side in a side hit."""
    s, zd = SIDE, DECK_Z
    zt = zd + DECK_T
    # side view: raked ends, like a side pod
    w = (cq.Workplane("XZ").polyline([(s["x0"] + 3.4, 5.9), (24.4, s["z0"]), (s["x1"] - 1.6, s["z0"]), (s["x1"], s["z0"] + 2.6), (s["x1"], zt), (s["x0"], zt),
                                      (s["x0"], zt - 2.4)]).close().extrude(-(s["y1"] - s["y0"])).translate((0, s["y0"], 0)))
    for k in range(8):
        x = 24.0 + k * 2.95
        zs = 12.1
        k1 = 1.99 * (zs - 5.9) / 6.2
        w = w.cut(cq.Workplane("XZ").polyline([(x, 5.9), (x + 1.8, 5.9), (x + 1.8 + k1, zs), (x + k1, zs)]).close().extrude(-30))
    rail = box(20.8, s["x1"], 15.5, s["y1"], zd, zt).cut(box(32.4, 50.2, 15.3, 17.0, zd - 1, zt + 1)).cut(box(39.5, 50.2, 16.6, 17.0, zd - 1, zt + 1).cut(box(0, 99, 0, 16.65, 0, 99)))
    # v4.5: the shell's intake rib leans in behind x 38: from there the wall steps 0.45 inwards
    cut = box(38.5, 60, 0, 30, 0, 30)
    w = w.union(rail)
    return w.cut(cut).union(w.intersect(cut).translate((0, -0.45, 0))).union(side_box_right())


def side_box_right():
    """v4.0: the same slotted wall on the right, standing on the driver's ledge: it covers the driver board and the
    pod plug. Open at the top and slotted, so the driver keeps its air; ends ahead of the pod at WB 59."""
    z0 = PCB_Z1
    floor = box(23.5, 32.6, -17.05, DRV["yb"] - 0.3, z0, z0 + 1.0)
    w = (cq.Workplane("XZ").polyline([(20.6, 4.7), (32.6, 4.7), (32.6, 17.4), (29.0, 17.4), (18.0, 13.8), (18.0, 11.4)]).close()
         .extrude(1.0).translate((0, -16.05, 0)))
    for k in range(3):
        x = 21.2 + k * 2.95
        w = w.cut(cq.Workplane("XZ").polyline([(x, 6.6), (x + 1.8, 6.6), (x + 3.4, 11.6), (x + 1.6, 11.6)]).close().extrude(30))
    return floor.union(w)


def cockpit_module():
    """MJF PA12, one part: four legs screwed to the PCB, a deck that traps the cell (no
    straps), the XIAO cradle, the camera cradle and the antenna spine."""
    z0, zd = PCB_Z1, DECK_Z
    legs = [cyl_z(SCR["boss"], z0, zd + DECK_T, x, y) for x, y in LEGS]
    deck_pts = [(23.6, -8.6), (23.6, 8.6), (18.6, 13.0), (18.6, 17.5), (22.4, 17.5), (23.4, 16.0), (53.6, 16.0), (54.6, 15.0),
                (57.5, 15.0), (57.5, 12.4), (59.2, 12.4), (59.2, -4.5), (56.0, -4.5), (55.0, -3.8), (33.0, -3.8), (32.0, -8.6)]       # clears the motor lip at WB 59
    deck = poly_plate(deck_pts, zd, zd + DECK_T)
    deck = deck.cut(box(32.4, 50.2, 15.3, 17, zd - 1, zd + 2)).union(box(41.5, 50.4, 16.65, 17.4, zd, zd + DECK_T))                     # v3.3 harness notch: 8 wires to the sill pads
    xi = XIAO
    y0, y1 = xi["yc"] - xi["w"] / 2, xi["yc"] + xi["w"] / 2
    cradle = box(xi["x0"] - 1.05, xi["x0"] + xi["l"] + 0.4, y0 - 1.05, y1 + 1.05, zd, zd + DECK_T + 1.6)   # v2.9: walls 0.75 -> 0.9
    cradle = cradle.cut(box(xi["x0"] - 0.05, xi["x0"] + xi["l"] + 0.5, y0 - 0.05, y1 + 0.05, zd + DECK_T, zd + 5))
    c = CAM
    cz0 = c["zc"] - c["s"] / 2
    cheeks = union_all(box(c["x0"] + 0.6, c["x0"] + c["d"] + 0.4, *sorted((sg * (c["s"] / 2 + 0.05), sg * (c["s"] / 2 + 1.1))),
                           zd, cz0 + c["s"] - 1.2) for sg in (1, -1))
    shelf = box(c["x0"] + 0.6, c["x0"] + c["d"] + 0.4, -c["s"] / 2 - 1.1, c["s"] / 2 + 1.1, zd, cz0)
    # v4.1: truss tower. Until v4.0 the "window" here was a sealed cavity (no opening at all): MJF powder would have stayed inside
    shelf = shelf.cut(box(c["x0"] + 1.6, c["x0"] + c["d"] - 0.6, -4.15, 4.15, zd + DECK_T + 0.8, cz0 - 2.0))
    # v2.6: the cradle's top (seat + cheeks) is pitched with the camera; the pedestal below stays square to the deck
    seat = cam_tilt(cheeks.union(box(c["x0"] + 0.6, c["x0"] + c["d"] + 0.4, -c["s"] / 2 - 1.1, c["s"] / 2 + 1.1, cz0 - 1.4, cz0)))
    seat = seat.intersect(box(c["x0"] - 2, c["x0"] + c["d"] + 0.4, -10, 10, cz0 - 2.2, 40))
    cheeks = seat.union(box(c["x0"] + 0.6, c["x0"] + c["d"] + 0.4, -c["s"] / 2 - 1.1, c["s"] / 2 + 1.1, zd, cz0 - 1.0))
    shelf = shelf.intersect(box(0, 99, -20, 20, zd - 1, cz0 - 1.0))
    # v2.6 dash: the shell has no glazing and no cowl, so below the hood edge the lens looked down into the
    # front suspension. A 0.9 mm matte-black dash closes the windshield opening under the sight line to the
    # hood's rear edge (x 12.5, z 22.4): the driver sees track, hood, dash, like a real in-car camera.
    half = [(11.0, 5.5), (12.0, 6.0), (12.0, 10.3), (14.6, 10.8), (15.4, 12.2), (25.0, 12.2), (26.0, 5.4), (c["x0"] + 0.8, 5.4)]
    dpts = [(x, -y) for x, y in half] + [(x, y) for x, y in reversed(half)]     # front edge tucked 1.5 under the hood lip
    dash = poly_plate(dpts, DASH_Z - 0.9, DASH_Z).edges("|Z").fillet(0.4)
    dash = dash.union(box(11.6, c["x0"] + 1.0, -0.5, 0.5, DASH_Z - 2.2, DASH_Z - 0.5))            # spine rib under it
    dash = dash.union(box(23.4, 24.6, -0.6, 0.6, zd, DASH_Z - 0.5))                               # post to the deck
    if DASH:
        cheeks = cheeks.union(dash)
    sp = SPINE
    # v3.5: the spine is a fin raked with the mast (8 deg), top 22.4
    zb, t = ANT_PTS[0][2], math.tan(math.radians(ANT_RAKE))
    fin = [(sp["x0"], zd), (sp["x1"], zd), (sp["x1"], zb), (sp["x1"] + (sp["z1"] - zb) * t, sp["z1"]),
           (sp["x0"] + (sp["z1"] - zb) * t, sp["z1"]), (sp["x0"], zb)]
    spine = (cq.Workplane("XZ").polyline(fin).close().extrude(20, both=True)
             .intersect(box(50, 70, sp["y0"], sp["y1"], zd - 1, 30)))
    spine = spine.cut(_path([(55.0, 12.0, ANT_PTS[0][2])] + ANT_PTS[:2], 1.25))
    (xa, _, za), (xb, _, zb2) = ANT_PTS[:2]                                              # v4.5: open to the front: no thin lips beside the wire
    spine = spine.cut(cq.Workplane("XZ").polyline([(xa - 3, za), (xa, za), (xb, zb2), (xb - 3, zb2)]).close().extrude(0.6, both=True).translate((0, 12.0, 0)))
    # v3.8 driver cradle: a 0.8 backing wall off the front-right leg + a 0.8 ledge; the driver module sits
    # on the ledge and is bonded to the wall with 0.6 VHB (3M 4910 class). Wall stops at x 23.4: the servo is ahead.
    dz0 = DRV["z0"]
    zt = zd + DECK_T
    dcr = union_all([box(23.6, DRV["x1"], -8.6, -7.6, z0, zt),                             # v4.5: 1.0 walls (JLC PA12)
                     box(23.6, DRV["x1"], DRV["yb"] - 0.4, -7.8, z0, dz0),
                     box(23.6, 27.2, -8.6, -7.6, zd, zt + 2.4), box(23.6, 27.2, -8.6, -5.8, zt + 1.3, zt + 2.4)])   # hook: the lid's right foot slides under it
    cm = union_all(legs + [deck, cradle, cheeks, shelf, spine, dcr, side_box()])
    for i, (x, y) in enumerate(LEGS):                       # v4.4: leg 4 has no top screw (it held nothing, 13 mm from the antenna)
        cm = cm.cut(cyl_z(SCR["pilot"], z0 - 1, z0 + 3.8, x, y))                    # v4.5: M2 from below, blind
    cm = cm.cut(cyl_z(SCR["pilot"], zt - 3.9, zt + 1, *LEGS[0]))                    # the lid's one screw, from above
    return cm


LID_Z = (DECK_Z + DECK_T, 18.7)              # v4.0 harness lid: seat on the deck, top
LID_T, LID_EAR = 1.0, 1.4
# v4.7 timing sensor (hangar/TIMING.md): TSSP77038 SMD receiver, body 6.8 x 3.0 x 2.5 (distributor data, not Vishay's drawing: measure the part first).
# It lies in a pocket in the lid's nose and looks straight up through the windscreen opening. 3.0 is drawn for both small sides, so it fits either way round.
TIM = dict(x0=19.95, x1=23.15, y0=0.1, y1=7.2, z0=17.3, h=3.0, wall=1.0, rim=2.0)
TIM_SLOT = (22.2, 23.15, 1.2, 6.1)            # wire slot in the pocket floor: x0, x1, y0, y1


def timing_sensor():
    t = TIM
    return box(t["x0"] + 0.1, t["x0"] + 3.1, t["y0"] + 0.15, t["y0"] + 6.95, t["z0"], t["z0"] + t["h"])


def _timing_pocket(b):
    t, w = TIM, TIM["wall"]
    b = b.union(box(t["x0"] - w, t["x1"] + w, t["y0"] - w, t["y1"] + w, t["z0"] - w, t["z0"] + t["rim"]))
    b = b.cut(box(t["x0"], t["x1"], t["y0"], t["y1"], t["z0"], 40))
    return b.cut(box(*TIM_SLOT, t["z0"] - w - 0.1, t["z0"] + 0.1))


def harness_lid():
    """v4.5 MJF PA12, 1.0 walls: one lid over the wires that cross the deck. Its right foot slides under a hook on the cockpit, one screw
    (the car's M2 x 5) holds the left ear. Open to the right (driver wires), at the rear and at the front left (servo and lamp wires)."""
    z0, z1 = LID_Z
    zt = z1 - LID_T
    top = [(21.0, -4.9), (27.0, -4.9), (27.0, 5.4), (31.9, 5.4), (31.9, 16.2), (23.4, 16.2), (23.4, 12.2), (21.0, 12.2)]
    b = poly_plate(top, zt, z1)
    nose = [(18.3, z0 + 0.2), (18.3, z1 - 2.4), (20.7, z1), (22.0, z1), (22.0, zt - 0.05), (21.05, zt - 0.05), (19.4, z1 - 2.8), (19.4, z0 + 0.2)]
    b = b.union(cq.Workplane("XZ").polyline(nose).close().extrude(-14.6).translate((0, -4.9, 0)))      # y -4.9 .. 9.7, open beyond: servo + lamp wires
    b = b.union(box(23.9, 31.9, 15.2, 16.2, z0, z1))                                   # left wall; the XIAO drops pass behind it
    b = b.union(box(23.4, 24.4, 13.0, 16.2, z0, z1))                                   # corner
    x, y = LEGS[0]
    b = b.union(cyl_z(5.9, z0, z0 + LID_EAR, x, y)).union(box(x, 24.4, 13.0, 18.0, z0, z0 + LID_EAR))
    b = b.intersect(box(0, 99, -20, 18.6, 0, 99))
    b = b.union(box(23.8, 27.0, -4.9, -3.9, z0, z1)).union(box(23.8, 27.0, -7.3, -3.9, z0, z0 + 1.0))
    b = _timing_pocket(b)
    b = b.cut(cyl_z(SCR["clear"], z0 - 1, z0 + 3, x, y))
    return b.cut(cq.Workplane("XY").add(cq.Solid.makeCone(CSK_D / 2 - CSK_H, CSK_D / 2, CSK_H, cq.Vector(x, y, z0 + LID_EAR - CSK_H), cq.Vector(0, 0, 1))))


def deck_badge_mark():
    return brand_solid("wordmark", (27.9, 10.8, LID_Z[1] + DECAL_T + 0.02), (0, -1, 0), (0, 0, 1), 6.4, 0.02)


DECAL_T = 0.1                    # v4.5: every mark on the car is one printed vinyl decal sheet (matt black, silver / volt / blue ink)


def deck_badge():
    z0 = LID_Z[1]
    return box(24.3, 31.4, 6.4, 15.2, z0, z0 + DECAL_T).edges("|Z").fillet(1.2)


# ---------------------------------------------------------------- v3.3 Atelier: cockpit cover (luxury meets sport)
COVER = dict(x0=33.4, x1=55.0, y0=-4.4, y1=15.6, z0=16.2, z1=23.8, t=1.0, r=1.5)   # on the cradle walls (top 16.1); 0.65 air over the USB-C
COVER_EMBLEM = (39.8, 5.6, 9.0)         # x, y, width: the chassis' one hero mark, the Apex V (brand v2)
COVER_FILL = 0.05                       # enamel paint fill, leaves 0.1 recess (emblem 0.25 deep, coachline 0.25 deep)


def _coachline(z, depth):
    c = COVER
    x0, x1, y0, y1, w = c["x0"] + 1.8, c["x1"] - 1.8, c["y0"] + 1.8, c["y1"] - 1.8, 0.6
    outer = box(x0, x1, y0, y1, z - depth, z).edges("|Z").fillet(1.4)
    inner = box(x0 + w, x1 - w, y0 + w, y1 - w, z - depth - 1, z + 1).edges("|Z").fillet(0.8)
    return outer.cut(inner)


COVER_LEAN = _SHELL == "WR1"             # v3.9: the left shoulder leans in under the rally shell's side window: from (y 15.45, z 20.8) to (y 13.95, z 23.8)


def _lean(d=0.0):
    """Everything outside the leaning shoulder plane, moved d inward."""
    n = math.hypot(3.0, 1.5); oy, oz = -d * 3.0 / n, -d * 1.5 / n
    pts = [(15.45 + 1.5 * k + oy, 20.8 - 3.0 * k + oz) for k in (1.0, -2.0)]
    return cq.Workplane("YZ").polyline([pts[0], pts[1], (pts[1][0] + 30, pts[1][1]), (pts[0][0] + 30, pts[0][1])]).close().extrude(100)


def cockpit_cover():
    """MJF PA12 (dyed black, vapour-smoothed satin), 0.8 walls and a 1.05 top: a tunnel over the XIAO, open front and rear
    (airflow front to rear, USB-C reachable, camera flex and coax pass), clipped on the cradle walls.
    PA12, not aluminium: the U.FL and the coax run under it (antenna keep-out). One hero mark: the Apex V emblem,
    debossed 0.25 and paint-filled (V silver, swooshes volt + signal blue), inside a 0.6 volt coachline. Pin holes over BOOT and RESET."""
    c = COVER
    out = box(c["x0"], c["x1"], c["y0"], c["y1"], c["z0"], c["z1"]).edges(">Z").fillet(c["r"])
    out = out.intersect(box(c["x0"] + 0.9, c["x1"] - 0.9, -40, 40, 0, 40))      # v4.1: the R1.5 thinned the open rims to 0.4; the thin 0.6 is gone
    tt = c["t"] + 0.15                                      # top 1.05: keeps 0.8 under the 0.25 deboss (DfAM rule)
    inn = box(c["x0"] - 1, c["x1"] + 1, c["y0"] + c["t"], c["y1"] - c["t"], c["z0"] - 1, c["z1"] - tt).edges("|X and >Z").fillet(0.5)   # 0.4: keeps 0.8 through the R1.5 crown corner
    if COVER_LEAN:
        out, inn = out.cut(_lean(0.07)), inn.cut(_lean(1.10))      # 0.07 further in: 0.3 mm air to the shell's side-window wall; wall 0.81
    cv = out.cut(inn)
    cv = cv.cut(box(c["x0"] - 2, 52.6, c["y1"] - 2, c["y1"] + 1, c["z0"] - 1, 19.6).edges("|Y").fillet(0.5))   # wiring window, left wall; v4.1 open to the front (a 0.4 post stood there, under the print minimum)
    # v3.8: the driver's VCC lead leaves the XIAO 3V3 pin (right row, pin 12, x 46.45) under the right wall
    cv = cv.cut(box(45.4, 50.1, c["y0"] - 1, c["y0"] + c["t"] + 0.3, c["z0"] - 1, 19.4).edges("|Y").fillet(0.4))       # v4.7: + GND, timing sensor
    cv = cv.cut(box(37.8, 39.9, c["y0"] - 1, c["y0"] + c["t"] + 0.3, c["z0"] - 1, 19.4).edges("|Y").fillet(0.4))       # v4.7: D8, timing sensor
    # v4.1: the louvres became chevron ribs, light_cover()
    for y in (12.4, -1.2):                                                            # BOOT / RESET pin holes
        cv = cv.cut(cyl_z(1.6, c["z1"] - 2, c["z1"] + 1, 50.2, y))
    ex, ey, ew = COVER_EMBLEM
    fz = c["z1"] + COVER_FILL                                                          # v4.5: decal on a smooth roof (was a 0.25 deboss)
    fills = {"volt": brand_solid("emblem_volt", (ex, ey, fz), (0, -1, 0), (0, 0, 1), ew, COVER_FILL).union(_coachline(fz, COVER_FILL)),
             "blue": brand_solid("emblem_blue", (ex, ey, fz), (0, -1, 0), (0, 0, 1), ew, COVER_FILL),
             "v": brand_solid("emblem_v", (ex, ey, fz), (0, -1, 0), (0, 0, 1), ew, COVER_FILL)}
    return cv, fills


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
    return cam_tilt(mod.union(holder).union(barrel)), cam_tilt(lens)


# v3.5 owner: "make the antenna at a slight angle backward". Same element length (22.6 mm, trim on test).
# Feed 0.8 lower (0.7 over the deck), mast raked 8 deg back, top 24.6 -> 23.0 (now under the cockpit cover top 23.8),
# arm turned 3 mm inboard so it passes inside the rear magnet seat. Vertical current moment unchanged (7.31 vs 7.32).
ANT_RAKE = 8.0
ANT_PTS = [(56.7, 12.0, 14.5), (57.89, 12.0, 23.0), (70.5, 9.0, 17.2)]   # v3.6: arm follows the 30 % lower rear deck (was end z 21.4); arm 14.2 (was 14.0)   # was (56.7,12,15.3) (56.7,12,24.6) (69.6,12,21.4)


def antenna():
    """RC-receiver style antenna: U.FL pigtail whose last ~26 mm is the bare radiating
    element (lambda/4 at 2.45 GHz is 30.6 mm in air; trim on test). It stands in the
    spine's groove, then follows the rear glass line. Plastic shell = RF transparent."""
    return _path(ANT_PTS, 0.6)


# ---------------------------------------------------------------- wiring (drawn, 30 AWG silicone / flex)
def sphere(p, d):
    return cq.Workplane("XY").add(cq.Solid.makeSphere(d / 2, cq.Vector(*p), angleDegrees1=-90, angleDegrees2=90))


def _path(pts, d):
    """Wire/tube along a polyline: one smooth swept solid (valid, no boolean seams).
    A sweep around a turn tighter than its own radius gives an invalid solid, and booleans on that return
    garbage (a 2.6 mm3 wire "intersecting" a screw by 11 mm3). So: drop interior points closer than d to the
    last kept one, try fillet radii from large to none, keep the first valid sweep; last resort is a chain of
    cylinders and balls (valid by construction)."""
    q = [pts[0]]
    for p_ in pts[1:-1]:
        if math.dist(p_, q[-1]) >= d:
            q.append(p_)
    if math.dist(pts[-1], q[-1]) < d and len(q) > 1:
        q.pop()
    q.append(pts[-1])
    p0, p1 = cq.Vector(*q[0]), cq.Vector(*q[1])
    circ = cq.Wire.makeCircle(d / 2, p0, (p1 - p0).normalized())
    for fr in (min(1.2, d * 1.5), d * 0.8, None):
        path = cq.Wire.makePolygon([cq.Vector(*p_) for p_ in q])
        if fr:
            try:
                path = path.fillet(fr)
            except Exception:
                continue
        try:
            s = cq.Solid.sweep(circ, [], path, transitionMode="round")
        except Exception:
            continue
        if s.isValid() and s.Volume() > 0:
            return cq.Workplane("XY").add(s)
    parts = []
    for a_, b_ in zip(q[:-1], q[1:]):
        v = cq.Vector(*b_) - cq.Vector(*a_)
        if v.Length > 1e-6:
            parts.append(cq.Solid.makeCylinder(d / 2, v.Length, cq.Vector(*a_), v.normalized()))
    parts += [cq.Solid.makeSphere(d / 2, cq.Vector(*p_), angleDegrees1=-90) for p_ in q[1:-1]]
    return cq.Workplane("XY").add(parts[0].fuse(*parts[1:]).clean() if len(parts) > 1 else parts[0])


_HARNESS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "harness_routes.json")


def wiring():
    """v3.8: hand-made harness of stock wire (no wiring PCB). The bundle paths come from harness_route.py
    (a 3D search through the free space of this model, shell included), stored in harness_routes.json."""
    w = {}
    zd = DECK_Z
    xi = XIAO
    zx = zd + DECK_T                                   # XIAO underside
    # camera flex: 75 mm FPC from the module back over to the Sense connector
    c = CAM
    zf = zx + 2.4                                      # between the Sense board's SD slot and the XIAO board
    w["camera_flex"] = union_all([
        box(c["x0"] + c["d"] + 0.85, c["x0"] + c["d"] + 1.0, -3.0, 3.0, zf, c["zc"] - 2.0),     # behind the camera shelf
        box(c["x0"] + c["d"] + 0.85, xi["x0"] + xi["l"] - 2.0, -3.0, 3.0, zf, zf + 0.15)])
    # antenna coax Ø1.13 from the XIAO U.FL to the spine
    zc = zx + 1.0 + 2.4 + 1.0 + 1.3
    w["antenna_coax"] = _path([(xi["x0"] + 1.6, 12.5, zc), (xi["x0"] + 2.6, 13.9, zc), (55.6, 13.9, zc), (55.6, 12.0, zc - 0.6),
                               (55.6, 12.0, ANT_PTS[0][2]), (ANT_PTS[0][0] - 0.6, 12.0, ANT_PTS[0][2])], 1.13)
    if os.path.exists(_HARNESS) and os.environ.get("VEXAR_NO_HARNESS") is None:
        dwb = WB - WB_NOM                              # routed at WB_NOM; the pod side rides with the pod
        _POD_ROUTES = {WB_NOM: {}}
        for fn in glob.glob(os.path.join(os.path.dirname(_HARNESS), "harness_routes_wb*.json")):
            d = json.load(open(fn))
            _POD_ROUTES[float(d["wb"])] = {q["name"]: q["pts"] for q in d["routes"]}
        for r in json.load(open(_HARNESS))["routes"]:
            pts = [tuple(q) for q in r["pts"]]
            if r["name"].startswith(("motor_", "rear_led_")) and dwb:
                # the pod moves with the wheelbase and these wires cross chassis parts on the way to it, so no
                # single shift law fits: harness_route.py routes them again at WB 59 and 66
                # (harness_routes_wb*.json). Use the stored route at the nearest WB; between stored ones the
                # residual is tapered along the wire (pod end moves, plug end stays).
                near = min(_POD_ROUTES, key=lambda k: abs(k - WB))
                pts = [tuple(q) for q in _POD_ROUTES[near].get(r["name"], r["pts"])]
                res = WB - near
                if res:
                    seg = [math.dist(pts[i], pts[i + 1]) for i in range(len(pts) - 1)]
                    tot, s, out = sum(seg) or 1.0, 0.0, []
                    for i, (x, y, z) in enumerate(pts):
                        out.append((x + res * (1 - s / tot), y, z))
                        if i < len(seg): s += seg[i]
                    pts = out
            if r["name"].startswith("front_led") and len(LAMP_F) > 1:            # v4.6: down the back of the carrier from both lamps to the old start
                s = 1 if pts[0][1] > 0 else -1; pts = [(LED_X + 1.35, s * LAMP_F[-1][0], LAMP_F[-1][1]), (LED_X + 1.35, s * LAMP_F[0][0], LAMP_F[0][1] - 1.0)] + pts
            if r["name"].startswith("rear_led") and len(LAMP_R) > 1:
                s = 1 if pts[0][1] > 0 else -1; pts = [(REAR_LED_X - 3.65, s * LAMP_R[-1][0], LAMP_R[-1][1]), (REAR_LED_X - 3.65, s * 17.0, LAMP_R[0][1] - 2.1), (REAR_LED_X - 2.6, s * 12.8, LAMP_R[0][1] - 2.1), (REAR_LED_X - 0.4, s * 11.8, 15.0)] + pts
            w[r["name"]] = _path(pts, r["d"])
    return w


# ---------------------------------------------------------------- rear pod: worm drive, motor ahead of the axle
WORM_M = 0.3
WORM_STARTS = 1                  # v2.2: stock single-start m0.3 worm -> 20:1 (lead 5.7 deg, drag-brakes on lift-off)
WHEEL_Z = 20                     # 20T helical worm wheel -> 20:1
WORM_OD, WORM_L = 4.0, 4.0      # v4.4: the stock part that exists (Pojezdy.EU brass m0.3 single, 4 x 4, bore 1.5 + a 1.5/1.0 brass sleeve). It was a drawn Ø3.6
WORM_PD = WORM_OD - 2 * WORM_M   # 3.4
WORM_LEAD_DEG = math.degrees(math.atan(WORM_STARTS * WORM_M / WORM_PD))   # 5.0
RATIO = WHEEL_Z / WORM_STARTS
WHEEL_PHASE = float(os.environ.get('VEXAR_WHEEL_PHASE', '6'))   # tooth phasing vs the worm thread (display)
MOTOR_Z = AZ + WORM_M * WHEEL_Z / 2 + WORM_PD / 2      # 12.2: motor shaft over the axle
TAIL_Z = TAIL_Z_V35               # v3.5: 11.1 -> 6.0, tail plate 9.3..10.5 (was 14.4..15.6), behind the worm well
SHIM = 0.3                       # brass shim pocket under the can: sets the worm mesh at assembly
MOTOR_Y = -9.6                   # offset right; the cell lies left of it
MOTOR_X1 = WB - 4.2              # can + boss end ahead of the 20T wheel
MOTOR_X0 = MOTOR_X1 - 20.0       # 8520
BRG_Y = (TRACK_R / 2 - BRG_OUT - 2.5, TRACK_R / 2 - BRG_OUT)      # MR52 seats, inside the wheels; v4.8: as far out as the front ones, so all four wheels are one part
REAR_LED_X = WB + REAR_OH
REAR_LED_Z = TAIL_Z + 5.6        # v3.5: 11.6 (was 16.7), near the front LEDs' 10.7
LAMP_R = [(11.1, 17.0, 1.0), (13.9, 17.0, -1.2), (16.7, 17.0, -2.2)] if _SHELL == "WR1" else [(11.6, REAR_LED_Z, 1.0)]      # v4.6: y, z, back of the LED behind REAR_LED_X (the shell curves forward at the corner)


def motor_endbell():
    """Black plastic end bell of the 8520 (brush holder side): two terminal bosses, a centre bushing boss
    and the moulded + mark, as on the real part."""
    e = cyl_x(8.5, MOTOR_X0, MOTOR_X0 + 1.6, MOTOR_Y, MOTOR_Z).faces("<X").edges().fillet(0.4)
    e = e.union(cyl_x(2.4, MOTOR_X0 - 0.25, MOTOR_X0 + 0.2, MOTOR_Y, MOTOR_Z))                      # rear bushing boss
    for s in (1, -1):
        e = e.union(box(MOTOR_X0 - 0.25, MOTOR_X0 + 0.2, MOTOR_Y + s * 2.0 - 0.9, MOTOR_Y + s * 2.0 + 0.9, MOTOR_Z + 0.6, MOTOR_Z + 3.05))
    return e.cut(box(MOTOR_X0 - 1, MOTOR_X0 + 0.05, MOTOR_Y + 2.0 - 0.15, MOTOR_Y + 2.0 + 0.15, MOTOR_Z - 2.6, MOTOR_Z - 1.4)).cut(
        box(MOTOR_X0 - 1, MOTOR_X0 + 0.05, MOTOR_Y + 2.0 - 0.6, MOTOR_Y + 2.0 + 0.6, MOTOR_Z - 2.15, MOTOR_Z - 1.85))   # "+" mark


def motor():
    """8520 coreless (Ø8.5 x 20 steel can, nickel): two crimp rings that hold the end bell, front bushing boss,
    two kidney vents in the front face, Ø1.0 shaft."""
    can = cyl_x(8.5, MOTOR_X0 + 1.6, MOTOR_X1, MOTOR_Y, MOTOR_Z).faces(">X").edges().fillet(0.5)
    for xc in (MOTOR_X0 + 2.3, MOTOR_X0 + 2.9):                                      # crimp rings
        can = can.cut(cyl_x(9.0, xc - 0.1, xc + 0.1, MOTOR_Y, MOTOR_Z).cut(cyl_x(8.3, xc - 1, xc + 1, MOTOR_Y, MOTOR_Z)))
    for a in (45, 225):                                                              # front vents
        vy, vz = 2.4 * math.cos(math.radians(a)), 2.4 * math.sin(math.radians(a))
        can = can.cut(cyl_x(1.1, MOTOR_X1 - 0.2, MOTOR_X1 + 1, MOTOR_Y + vy, MOTOR_Z + vz))
    can = can.union(cyl_x(3.2, MOTOR_X1, MOTOR_X1 + 0.5, MOTOR_Y, MOTOR_Z))          # bearing boss
    shaft = cyl_x(1.0, MOTOR_X1, WB + 2.05, MOTOR_Y, MOTOR_Z)
    tabs = union_all(box(MOTOR_X0 - 0.8, MOTOR_X0, MOTOR_Y + s * 2.0 - 0.6, MOTOR_Y + s * 2.0 + 0.6,
                         MOTOR_Z + 1.0, MOTOR_Z + 3.0) for s in (1, -1))
    return can.union(shaft), tabs


def worm():
    """Stock single-start m0.3 brass worm, Ø4.0 OD, 1.5 bore, sleeved to the 1.0 motor shaft
    over the axle. Its rear end bears on a Ø1 steel thrust ball in the beam."""
    x0, x1 = WB - WORM_L / 2, WB + WORM_L / 2
    lead = math.pi * WORM_M * WORM_STARTS
    ro, rr = WORM_OD / 2, WORM_OD / 2 - 2.2 * WORM_M
    core = cyl_x(2 * rr, x0, x1, MOTOR_Y, MOTOR_Z)
    h = x1 - x0 - 0.6
    prof = cq.Wire.makePolygon([cq.Vector(rr - 0.04, 0, -0.32), cq.Vector(ro, 0, -0.12), cq.Vector(ro, 0, 0.12),
                                cq.Vector(rr - 0.04, 0, 0.32)], close=True)
    ths = []
    for k in range(WORM_STARTS):
        helix = cq.Wire.makeHelix(lead, h, rr, center=cq.Vector(0, 0, 0), dir=cq.Vector(0, 0, 1))
        th = cq.Workplane("XY").add(cq.Solid.sweep(prof, [], helix, isFrenet=True))
        th = th.rotate((0, 0, 0), (0, 0, 1), 360.0 * k / WORM_STARTS)
        ths.append(th.rotate((0, 0, 0), (0, 1, 0), 90).translate((x0 + 0.3, MOTOR_Y, MOTOR_Z)))
    w = core.union(union_all(ths))
    return w if all(v.isValid() for v in w.vals()) else core.union(union_all(
        cyl_x(WORM_OD, x0 + 0.3 + i * lead, x0 + 0.3 + i * lead + 0.3, MOTOR_Y, MOTOR_Z) for i in range(int(h / lead))))


def worm_wheel():
    """20T helical POM (PTFE-filled) worm wheel, helix = worm lead angle, D-flat bore on the axle."""
    g = gears.helical(WORM_M, WHEEL_Z, 2.0, 2.0, WORM_LEAD_DEG, dflat=0.3).rotate((0, 0, 0), (0, 1, 0), WHEEL_PHASE)
    return g.translate((WB, MOTOR_Y - 1.0, AZ))


def thrust_ball():
    """Ø1.5 steel ball (v4.5, was Ø1: its pocket is now over JLC's 1.5 least hole) behind the worm end: takes the worm thrust off the motor's bushings."""
    return sphere((WB + 2.85, MOTOR_Y, MOTOR_Z), 1.5)


def rear_axle():
    (tl, yl), (tr, yr) = axle_end(1, TRACK_R, WB), axle_end(-1, TRACK_R, WB); a = cyl_y(2.0, yr, yl, WB, AZ).union(tl).union(tr)      # M2 thread both ends
    flat = box(WB - 2, WB + 2, MOTOR_Y - 2.5, MOTOR_Y + 1.5, AZ + 0.7, AZ + 2).rotate((WB, 0, AZ), (WB, 1, AZ), WHEEL_PHASE)
    return a.cut(flat)                                                                  # D-flat under the wheel


def bearings_rear():
    return union_all(cyl_y(5.0, *sorted((s * BRG_Y[0], s * (BRG_Y[0] + 2.5))), WB, AZ).cut(cyl_y(2.0, -30, 30, WB, AZ))
                     for s in (1, -1))


def hub_nuts(front, steer=0.0, sides=(1, -1)):
    """v4.8: the car's own M2 thin nut (s 4.0) on each axle, bonded with Loctite 638 0.1 off the bearing: it drives the rim's hex bore and is the
    face the rim is clamped on. Front and rear alike. Was a brass standoff filed to length, rear only."""
    out = []
    for s in sides:
        yc = s * (TRACK_F if front else TRACK_R) / 2
        n = wheel_nut(0.0 if front else WB, yc, s, y0=yc + s * (HUB_END - WNUT_M))
        out.append(caster(n.rotate((0, s * KP_Y, 0), (0, s * KP_Y, 1), steer), s) if front else n)
    return union_all(out)


def pod_housing():
    """MJF PA12 gearbox, one piece + bolt-on worm cover. Motor tube (clamped), worm well,
    bearing cheeks that reach into the wheels (seats inside the rims), a cross beam
    behind the axle, the tail plate (rear lamps, rear magnets) and 3 isolated mounts."""
    # cradle open at the top: motor + pressed-on worm drop in from above (no axial load on the
    # armature), shims under the can set the mesh, the worm cover + a front lip hold it.
    # v2.9 DfAM: the tube now runs into the worm well (was MOTOR_X1 - 1.0, which left a 1.1 mm gap:
    # the "one-piece" gearbox printed as two loose bodies).
    # v2.9: Ø10.8 (bottom wall over the shim pocket 0.53 -> 0.83); ends where the flat face ends (no 0.3 fin)
    # and still runs 0.1 into the well, which now starts at WB - 4.3.
    tube = cyl_x(11.2, MOTOR_X0 - 0.4, MOTOR_X1, MOTOR_Y, MOTOR_Z).cut(
        cyl_x(8.55, MOTOR_X0 - 1, MOTOR_X1 + 1, MOTOR_Y, MOTOR_Z))
    tube = tube.cut(box(MOTOR_X0 + 1.0, WB - 3.8, MOTOR_Y - 3.0, MOTOR_Y + 3.0, MOTOR_Z + 2.0, MOTOR_Z + 6))
    # side window to the cell. v2.9 DfAM: a planar slice at dy 3.6 crossed the bore and left a 0.6 rail and knife
    # edges; now a 4.3 tall radial window over the whole can, with >= 0.85 lands above and below it.
    tube = tube.cut(box(MOTOR_X0 - 0.4, MOTOR_X1 + 0.1, MOTOR_Y + 3.0, MOTOR_Y + 6, MOTOR_Z - 2.3, MOTOR_Z + 2.0))
    lip = cyl_x(11.2, MOTOR_X0 - 1.5, MOTOR_X0 - 0.4, MOTOR_Y, MOTOR_Z).cut(cyl_x(4.6, MOTOR_X0 - 2, MOTOR_X0, MOTOR_Y, MOTOR_Z))
    lip = lip.cut(box(MOTOR_X0 - 2, MOTOR_X0, MOTOR_Y - 3.0, MOTOR_Y + 3.0, MOTOR_Z + 0.6, MOTOR_Z + 6))   # lead exit
    tube = tube.union(lip.cut(box(MOTOR_X0 - 2, MOTOR_X0, -30, 0, MOTOR_Z + 2.8, 30)))
    # v2.9 DfAM: back wall 0.3 -> 1.2 (it carries the worm thrust ball; the worm is self-locking, so a
    # rear hit loads it), cell-side wall 0.4 -> 0.8 (MJF minimum).
    well = box(WB - 4.5, WB + 3.9, MOTOR_Y - 3.6, MOTOR_Y + 3.6, AZ - 4.5, MOTOR_Z + 4.3)   # v2.9: floor 0.5 -> 0.8
    well = well.union(box(WB + 3.9, WB + 4.8, MOTOR_Y - 3.6, MOTOR_Y + 3.6, AZ - 4.1, TAIL_Z + 3.3))  # thick back wall, under the tail badge
    well = well.union(box(WB + 3.9, WB + 4.8, MOTOR_Y - 3.6, MOTOR_Y + 3.6, TAIL_Z + 4.5, 15.6))   # v4.4: v3.5 lowered the tail and left 0.3 behind the thrust ball: 1.2 again, over the badge
    zb0 = PCB_Z1 + WASH_T                                                     # rubber grommet under each boss
    beam = box(WB + 1.9, WB + 3.9, -13.4, 13.4, zb0, MOTOR_Z + 1.4)
    cheeks = []
    for s in (1, -1):
        ys = sorted((s * 12.9, s * 16.5))
        disc = cyl_y(7.2, *sorted((s * 12.9, s * BRG_Y[1])), WB, AZ)                                      # 0.9 wall round the MR52, inside the rim
        web = box(WB, WB + 3.9, *ys, zb0, AZ + 2.2)
        cheeks.append(disc.union(web))
        ys2 = sorted((s * 8.0, s * 13.7))
        cheeks.append(box(WB + 1.9, WB + 3.9, *ys2, zb0, AZ + 2.2))
    tail = box(WB + 1.9, REAR_LED_X + 0.2, -13.0, 13.0, TAIL_Z + 3.3, TAIL_Z + 4.5)
    tail = tail.cut(box(WB + 6.0, REAR_LED_X - 2.0, -9.2, 9.2, TAIL_Z + 3.0, TAIL_Z + 5.0).edges("|Z").fillet(1.0))
    pillar = box(WB + 1.9, WB + 3.9, -6.0, 6.0, min(MOTOR_Z + 1.4, TAIL_Z + 3.3), max(MOTOR_Z + 1.4, TAIL_Z + 3.4))
    posts = union_all([mag_post(MAG_R_X, y, TAIL_Z + 3.3, MAG_R_Z1, CUP_D) for y in MAG_R_Y] +
                      [box(MAG_R_X - 2.4, MAG_R_X + 2.4, *sorted((s * 12.0, s * 14.0)), TAIL_Z + 3.3, TAIL_Z + 4.5) for s in (1, -1)])
    xf, yf = POD_MOUNTS[0]
    mounts = [cyl_z(SCR["boss"], zb0, 10.2, xf, yf).union(box(xf, xf + 3.4, yf - 1.9, yf + 1.9, zb0, 10.2))]       # v4.5: boss ahead of the can
    mounts += [cyl_z(SCR["boss"], zb0, zb0 + 4.6, x, y) for x, y in POD_MOUNTS[1:]]  # under the beam
    h = union_all([tube, well, beam, tail, pillar, posts] + cheeks + mounts)
    h = h.cut(cyl_x(8.55, MOTOR_X0 - 0.4, MOTOR_X1 + 0.1, MOTOR_Y, MOTOR_Z))               # can bore
    h = h.cut(cyl_x(8.55, MOTOR_X0 - 0.4, MOTOR_X1 + 0.1, MOTOR_Y, MOTOR_Z - SHIM))        # shim pocket
    h = h.cut(box(WB - 3.5, WB + 3.6, MOTOR_Y - 2.6, MOTOR_Y + 2.6, AZ - 3.5, AZ + 3.4))      # gear well (wheel: 0.21 clear)
    h = h.cut(box(WB - 3.1, WB + 3.6, MOTOR_Y - 2.6, MOTOR_Y + 2.6, AZ + 3.4, MOTOR_Z + 4.4))  # worm well; v4.4 6.7 long (was 6.5: the Ø6.6 wheel did not pass); front wall 1.0
    h = h.cut(cyl_x(3.6, MOTOR_X1 - 0.5, WB + 2.4, MOTOR_Y, MOTOR_Z))                      # shaft / worm tunnel
    h = h.cut(box(MOTOR_X1 - 0.5, WB - 2.9, MOTOR_Y - 1.8, MOTOR_Y + 1.8, MOTOR_Z, MOTOR_Z + 5))  # open from above (to the worm well)
    h = h.cut(box(MOTOR_X1 - 0.2, WB - 3.0, MOTOR_Y - 2.6, MOTOR_Y + 2.6, 7.5, MOTOR_Z + 1))      # v4.5: no 0.6 skin between can and wheel; the well's side walls stop the can
    h = h.cut(cyl_x(1.55, WB + 2.0, WB + 3.6, MOTOR_Y, MOTOR_Z))                           # thrust-ball pocket
    h = h.cut(cyl_y(2.4, -30, 30, WB, AZ))                                                 # axle bore
    for s in (1, -1):                                                                      # MR52 seats
        h = h.cut(cyl_y(5.02, *sorted((s * (BRG_Y[0] - 0.05), s * (BRG_Y[0] + 2.55))), WB, AZ))
    for x, y in POD_MOUNTS:
        h = h.cut(cyl_z(SCR["pilot"], 0, zb0 + 3.4, x, y))
    h = h.cut(box(MOTOR_X0 - 2, MOTOR_X1, -4.95, 0, MOTOR_Z - 6, MOTOR_Z + 6))             # flat face toward the cell
    h = h.cut(box(MOTOR_X1 - 6.0, WB + 2.0, MOTOR_Y - 3.5, MOTOR_Y + 3.0, MOTOR_Z + 4.3, MOTOR_Z + 7))  # v2.9: seat for the worm cover over the Ø10.8 tube
    h = h.union(box(WB + 3.6, WB + 4.8, MOTOR_Y - 3.6, MOTOR_Y + 3.6, 15.5, MOTOR_Z + 4.3))  # back wall over the worm, 1.2; v4.4: outside the well (it reached in to WB + 3.0 and the worm wheel could not pass)
    h = h.cut(box(MOTOR_X0 + 0.6, MOTOR_X1, MOTOR_Y - 3.5, MOTOR_Y + 3.5, CAGE_Z, CAGE_Z + 3))        # v4.0 flat seat for the motor cage
    for (x, y), zb in zip(CAGE_XY, (10.0, 11.4)):                                       # v4.0 cage screw bosses
        bs = cyl_z(SCR["boss"], zb, CAGE_Z, x, y)
        inner = box(x - 1.9, x + 1.9, y, MOTOR_Y - 4.4, zb, CAGE_Z) if y < MOTOR_Y - 4 else box(WB + 3.8, x, y - 1.9, y + 1.9, zb, CAGE_Z)
        h = h.union(bs.union(inner)).cut(cyl_z(SCR["pilot"], CAGE_Z - 3.8, CAGE_Z + 1, x, y))
    return h


def tail_badge():
    """v4.5: decal (was laser-cut zirconia), not metal: the antenna element runs 5 mm above it."""
    z0 = TAIL_Z + 4.5
    b = box(WB + 4.9, REAR_LED_X - 0.1, -12.6, 12.6, z0, z0 + DECAL_T).edges("|Z").fillet(0.6)
    b = b.cut(box(WB + 6.0, REAR_LED_X - 2.0, -9.2, 9.2, z0 - 1, z0 + 1).edges("|Z").fillet(1.0))
    for y in MAG_R_Y:
        b = b.cut(cyl_z(4.4, z0 - 1, z0 + 1, MAG_R_X, y))
    return b.cut(cyl_z(4.4, z0 - 1, z0 + 1, *CAGE_XY[1]))


def tail_badge_mark():
    """v3.3: the laser mark on black zirconia reads light grey; drawn as a 0.02 film on the engraving floor."""
    z0 = TAIL_Z + 4.5
    return text_solid("AEQUITAS", (REAR_LED_X - 1.0, 0.0, z0 + DECAL_T + 0.02), (0, 1, 0), (0, 0, 1), 0.95, 0.02)


CAGE_Z = MOTOR_Z + 4.3                           # 16.3: seat on the pod
CAGE_XY = [(WB - 19.9, MOTOR_Y - 6.1), (WB + 5.4, MOTOR_Y)]            # 2x the car's M2 x 5 into the pod
PAD_R = 4.65                                     # bore over the can (r 4.25): 0.4 gap, filled by a 0.5 thermal pad


def motor_cage():
    """v4.5: ONE metal print (JLC3DP SLM TC4, signal blue): worm cover + motor hold-down, 1.5 everywhere.
    Owner 2026-12-29: no cooling fins on the motor. The top is one plain plate with a round edge, 2.1 high (JLC's least size is 2.0) and 1.9 lower than the fins were.
    The part floats electrically (painted, on PA12). It keeps >= 15 mm from the antenna element."""
    z, t = CAGE_Z, 1.5
    xa, xb = MOTOR_X0 + 2.1, MOTOR_X1 - 0.1
    b = box(xa, xb, MOTOR_Y - 3.3, MOTOR_Y + 3.3, z, z + 2.1).edges("|Z and <X").fillet(1.0).faces(">Z").edges().fillet(.4)
    b = b.cut(cyl_x(2 * PAD_R, xa - 1, xb + 1, MOTOR_Y, MOTOR_Z))
    b = b.union(box(xb - 0.1, WB + 1.9, MOTOR_Y - 3.5, MOTOR_Y + 3.3, z, z + t))                   # worm cover
    b = b.union(box(WB + 1.8, CAGE_XY[1][0], MOTOR_Y - 2.6, MOTOR_Y + 2.6, z, z + t))
    for (x, y) in CAGE_XY:
        b = b.union(cyl_z(5.2, z, z + t, x, y))
    x, y = CAGE_XY[0]
    b = b.union(poly_plate([(x - 2.6, y), (x + 2.6, y), (x + 4.0, MOTOR_Y - 3.0), (x - 2.2, MOTOR_Y - 3.0)], z, z + t))    # ear web
    for (x, y) in CAGE_XY:                                                                       # 90 deg seat; the head stands 0.4 proud, the rim round it keeps 1.1
        b = b.cut(cyl_z(SCR["clear"], z - 1, z + 3, x, y)).cut(cq.Workplane("XY").add(cq.Solid.makeCone(1.1, 1.5, 0.4, cq.Vector(x, y, z + t - 0.4), cq.Vector(0, 0, 1))))
    return b


def _cage_text(d, dz=0.0):
    return text_solid("S-43", (WB - 1.1, MOTOR_Y - 0.2, CAGE_Z + 1.5 + dz), (0, 1, 0), (0, 0, 1), 1.5, d)


def thermal_pad():
    return (cyl_x(2 * PAD_R - 0.02, MOTOR_X0 + 3.4, MOTOR_X1 - 0.9, MOTOR_Y, MOTOR_Z).cut(cyl_x(8.52, MOTOR_X0, MOTOR_X1 + 1, MOTOR_Y, MOTOR_Z))
            .intersect(box(0, 99, MOTOR_Y - 1.7, MOTOR_Y + 1.7, MOTOR_Z, MOTOR_Z + 9)))


def cage_screws():
    """The car's M2 x 5 countersunk, 2x: the head seats on its cone, 0.4 proud."""
    return union_all(csk_screw(x, y, CAGE_Z + 1.9, up=False) for x, y in CAGE_XY)


WASH_T = 0.5


def pod_grommets():
    """Ø4 washers punched from the same 0.5 silicone sheet as the motor's thermal pad: the pod floats on these."""
    return union_all(cyl_z(4.0, PCB_Z1, PCB_Z1 + WASH_T, x, y).cut(cyl_z(SCR["clear"], 0, 10, x, y)) for x, y in POD_MOUNTS)


def pod_screws():
    return union_all(csk_screw(x, y, PCB_Z0 + 0.06) for x, y in POD_MOUNTS)


def lamp_board_rear():
    b = box(REAR_LED_X, REAR_LED_X + 1.0, -12.4, 12.4, TAIL_Z + 4.5, TAIL_Z + 6.9)   # v3.5: 2.4 tall on the lower plate
    if len(LAMP_R) > 1:                                                                # v4.6: a post a side up to the inner lamp, a step forward to the outer one
        x = REAR_LED_X; lo, hi = LAMP_R[0][1] - 1.6, LAMP_R[0][1] + 1.7      # the carrier goes with the lamps
        for s in (1, -1):
            b = b.union(poly_yz([(s * q, z) for q, z in ((9.4, TAIL_Z + 4.5), (9.7, lo), (9.7, hi - .5), (10.2, hi), (13.2, hi), (13.2, lo), (12.4, TAIL_Z + 4.5))], x, x + 1.0))
            b = b.union(box(x - 2.2, x + 1.0, *sorted((s * 12.2, s * 13.2)), lo, hi)).union(box(x - 2.2, x - 1.2, *sorted((s * 12.2, s * 16.0)), lo, hi))      # three steps that follow the corner of the shell
            b = b.union(box(x - 3.2, x - 1.2, *sorted((s * 15.0, s * 16.0)), lo, hi)).union(poly_yz([(s * q, z) for q, z in ((15.0, lo), (15.0, hi), (16.4, hi), (17.8, hi - 1.0), (17.8, lo + .8), (17.2, lo))], x - 3.2, x - 2.2))
            b = b.union(box(x - 4.0, x - 2.2, *sorted((s * 15.0, s * 16.0)), lo, 17.5))      # tied to the magnet post, no slit left between them
            for y, z, dx in LAMP_R: b = b.cut(cyl_x(0.6, x + dx - 2, x + dx + 0.5, s * y, z))
    return b


def leds_rear():
    return union_all(box(REAR_LED_X + dx, REAR_LED_X + dx + 0.6, s * y - 0.8, s * y + 0.8, z - 0.5, z + 0.5)
                     for s in (1, -1) for y, z, dx in LAMP_R)


def magnets_rear():
    return union_all(cyl_z(MAG_D, MAG_R_Z1 - MAG_T, MAG_R_Z1, MAG_R_X, y) for y in MAG_R_Y)





# ---------------------------------------------------------------- wheels
# ---------------------------------------------------------------- v3: centre-lock wheel interface (retail swap)
# Owner 2026-12-24: a plain thin hexagon nut in place of the big two-pin cap nut. v4.4: M1.6 thin nut, ISO 4035 / DIN 439-B (3.2 across flats, 1.0 thick,
# chamfered both sides), the same part on all four wheels. The Ø2 axle is turned down to M1.6x0.35 at the end; the step stops 0.1 short of the clamping face, so the
# nut clamps the bearing's inner race (front) or the rim web (rear), not the step. The chamfered nut face (Ø~2.9) clears the bearing's outer race.
WNUT_S, WNUT_M, WNUT_CH, WNUT_THREAD = 4.0, 1.2, 0.2, 2.0      # v4.5: M2 thin hexagon (DIN 439 / GB 6172), was M1.6: no turned step on the axle, the M2 thread is cut by hand with a die
NUT_TIP = 0.15                   # the axle end shows this much past the nut: full thread engagement, 1.0 mm = 2.9 turns
NUT_POCKET = 5.0                 # clear of the nut's corners (4.62)
HUB_END = 0.12                   # v4.8: outer face of the inner nut: bearing (-1.18), 0.1 air, nut 1.2; then the rim's 1.5 clamp web, then the outer nut


def nut_seat(yc, side):
    """Wheel-centre plane offset of the outer nut's clamping face: on the rim's 1.5 web. The same on all four wheels."""
    return yc + side * (HUB_END + 1.5)


def wheel_nut(x, yc, side, y0=None):
    y0 = nut_seat(yc, side) if y0 is None else y0; r, c = WNUT_S / 2 / math.cos(math.pi / 6), WNUT_CH
    n = cq.Workplane("XZ").polygon(6, 2 * r).extrude(-WNUT_M)                                  # along +y from 0
    cone = cq.Workplane("XY").polyline([(0, 0), (WNUT_S / 2 - .1, 0), (r + .05, c + .05), (r + .05, WNUT_M - c - .05), (WNUT_S / 2 - .1, WNUT_M), (0, WNUT_M)]).close().revolve(360, (0, 0, 0), (0, 1, 0))
    n = n.intersect(cone).cut(cq.Workplane("XZ").circle(WNUT_THREAD / 2 - .02).extrude(-WNUT_M))
    return n.translate((x, y0 if side > 0 else y0 - WNUT_M, AZ))


def axle_end(s, track, x):
    """The Ø2 axle's outer end: M2 thread from just outside the bearing to past the outer nut."""
    yc = s * track / 2
    return cyl_y(WNUT_THREAD - .06, *sorted((yc - s * (BRG_OUT + .1), nut_seat(yc, s) + s * (WNUT_M + NUT_TIP))), x, AZ), yc - s * (BRG_OUT - .05)


# v4.8 (owner 2027-01-01, from a picture of a white rally wheel): a five-arm star inside a ring of twenty small windows, white, with the nut in brand blue.
# Our own drawing: no maker's name, badge or lettering, a centre nut in place of wheel bolts. One rim for all four corners, no bearing in it.
# SLM aluminium 6061 at JLC3DP asks 1.5 walls, so the windows are pockets painted black on a solid 1.5 disc; star, ribs and outer lip are raised detail on it.
RIM_FACE, RIM_LIP, RIM_POCKET = 2.15, 2.75, 1.5      # from the wheel centre plane: star face, lip edge (flush with the tyre), window depth
RIM_BACK, RIM_BACK_IN, RIM_WALL = -2.30, -0.85, 1.5  # outer ring / centre disc (the bearing housing stands in the hollow, 0.33 off it) / ring wall
STAR_N, RING_N = 5, 20


def rim_windows(R, inset=0.0):
    """The windows as shapely polygons for a rim of radius R: five between the arms, twenty in the ring."""
    from shapely.geometry import Point, Polygon
    k = (R - 2.95) / 3.65                                                                           # 1 on the 13.2 rim, less on the rim for a bought tyre
    a0, a1, b0, b1, wa0, wa1, rib = 2.95, 2.95 + 1.80 * k, 2.95 + 2.25 * k, 2.95 + 2.98 * k, 2.15, 1.45, 0.34 + .26 * k
    ann = lambda p, q: Point(0, 0).buffer(q, 64).difference(Point(0, 0).buffer(p, 64))
    rot = lambda pts, a: [(x * math.cos(a) - y * math.sin(a), x * math.sin(a) + y * math.cos(a)) for x, y in pts]
    star, ring = ann(a0, a1), ann(b0, b1)
    for i in range(STAR_N): star = star.difference(Polygon(rot([(0, -wa0 / 2 - .2), (a1 + 1, -wa1 / 2), (a1 + 1, wa1 / 2), (0, wa0 / 2 + .2)], math.radians(90 + i * 360 / STAR_N))))
    for i in range(RING_N): ring = ring.difference(Polygon(rot([(0, -rib / 2), (b1 + 1, -rib / 2), (b1 + 1, rib / 2), (0, rib / 2)], math.radians(90 + (i + .5) * 360 / RING_N))))
    soft = lambda g, q: [u.buffer(-q - inset, 8).buffer(q, 8).simplify(.008) for u in g.geoms]
    return soft(star, .22) + soft(ring, .14)


def rim_pockets(x, yc, side, a, b, inset=0.0, R=None):
    ya, yb = sorted((yc + side * a, yc + side * b)); out = []
    for g in rim_windows(R or v1.P["rim_d"] / 2, inset):
        out.append(cq.Workplane("XZ").polyline([(float(p), float(q)) for p, q in list(g.exterior.coords)[:-1]]).close().extrude(-(yb - ya)).translate((x, ya, AZ)))
    return union_all(out)


def rim(x, yc, side, face=True, rd=None, back=None, lip=None):
    """One rim, the same on all four corners. face=False leaves the raised face detail out: the solid that dfam_check.py measures against the 1.5 wall rule."""
    Y = lambda a, b: sorted((yc + side * a, yc + side * b)); rd = rd or v1.P["rim_d"]; back = RIM_BACK if back is None else back; lip = RIM_LIP if lip is None else lip
    r = cyl_y(rd, *Y(back, lip if face else RIM_FACE - RIM_POCKET), x, AZ).cut(cyl_y(rd - 2 * RIM_WALL, *Y(-5, RIM_BACK_IN), x, AZ))
    if face:
        r = r.cut(cyl_y(rd - 0.9, *Y(RIM_FACE, 5), x, AZ)).cut(rim_pockets(x, yc, side, RIM_FACE - RIM_POCKET, RIM_FACE + 0.9, R=rd / 2))
        r = r.cut(cyl_y(NUT_POCKET, *Y(nut_seat(0, 1), 5), x, AZ))
    else:
        r = r.union(cyl_y(6.3, *Y(0.0, nut_seat(0, 1)), x, AZ))                     # the solid centre the nut clamps on
    hx = cq.Workplane("XZ").polygon(6, 4.05 / math.cos(math.pi / 6)).extrude(-(HUB_END + 4.0))      # hex bore on the inner nut (s 4.0 + 0.05)
    hx = hx.translate((x, yc - 4.0 if side > 0 else yc - HUB_END, AZ))
    return r.cut(hx).cut(cyl_y(2.1, *Y(-5, 5), x, AZ))


# Owner 2026-12-29: "the tyres are too square" and no VEXAR on them. Round shoulders (a quarter ellipse from the tread into the sidewall), a plain sidewall, and a V tread
# in place of the square blocks: the rib in the middle is unbroken, so the tyre is a true circle seen from the side. Outer size, seat on the rim and tread depth as before.
SHOULDER_Y, SHOULDER_R, TREAD_N, TREAD_A, TREAD_RIB, TREAD_G = 1.30, 0.85, 20, 32, 0.45, 0.50      # shoulder along the axle, shoulder in radius, V grooves a side, their angle, half rib, groove width


def tyre(x, yc):
    R, ri, h = v1.P["tyre_d"] / 2, v1.P["rim_d"] / 2, TYRE_W / 2
    n = 8; arc = [(h - SHOULDER_Y * (1 - math.cos(a)), R - SHOULDER_R * (1 - math.sin(a))) for a in (math.pi / 2 * i / n for i in range(n + 1))]      # sidewall -> tread
    p = cq.Workplane("XY").moveTo(ri, -h).lineTo(ri, h).lineTo(arc[0][1], arc[0][0]).spline([(b, a) for a, b in arc[1:]], includeCurrent=True)
    p = p.lineTo(R, -arc[-1][0]).spline([(b, -a) for a, b in arc[-2::-1]], includeCurrent=True).close()
    t = p.revolve(360, (0, 0, 0), (0, 1, 0))
    cut = []
    for s in (1, -1):
        g = box(-TREAD_G / 2, TREAD_G / 2, 0, 4.5, R - v1.P["sipe"], R + 1).rotate((0, 0, 0), (0, 0, 1), TREAD_A).intersect(box(-6, 6, TREAD_RIB, h + .2, 0, 20))
        g = g if s > 0 else g.mirror("XZ")
        cut += [g.rotate((0, 0, 0), (0, 1, 0), (k + (0 if s > 0 else .5)) * 360 / TREAD_N) for k in range(TREAD_N)]
    return t.cut(union_all(cut)).translate((x, yc, AZ))


def wheels(steer=0.0):
    """Four times the same wheel; the front pair turns with the knuckle."""
    out = []
    for side, s in ((1, "L"), (-1, "R")):
        for pos, x, tr in (("front", 0.0, TRACK_F), ("rear", WB, TRACK_R)):
            yc = side * tr / 2
            t = tyre(x, yc)
            c = wheel_nut(x, yc, side)
            r = rim(x, yc, side)
            k = rim_pockets(x, yc, side, RIM_FACE - RIM_POCKET, RIM_FACE - RIM_POCKET + 0.02, 0.03)
            if pos == "front":
                if steer:
                    piv = ((0, side * KP_Y, 0), (0, side * KP_Y, 1))
                    r, t, c, k = (q.rotate(*piv, steer) for q in (r, t, c, k))
                r, t, c, k = (caster(q, side) for q in (r, t, c, k))
            out += [(f"rim_{pos}_{s}", r), (f"tyre_{pos}_{s}", t), (f"cap_{pos}_{s}", c), (f"spokepaint_{pos}_{s}", k)]
    return out


def bearings_front(steer=0.0, sides=(1, -1)):
    """One 682 (2x5x1.5) a side, in the knuckle's cup."""
    out = []
    for s in sides:
        yy = s * (TRACK_F / 2 - BRG_OUT - FBRG_W / 2)
        b = cyl_y(5.0, yy - FBRG_W / 2, yy + FBRG_W / 2, 0.0, AZ).cut(cyl_y(2.0, -30, 30, 0.0, AZ))
        b = b.cut(cyl_y(4.3, yy - 1, yy + 1, 0.0, AZ).cut(cyl_y(4.0, yy - 2, yy + 2, 0.0, AZ)).cut(cyl_y(4.3, yy - 0.7, yy + 0.7, 0.0, AZ)))      # shield seam
        out.append(caster(b.rotate((0, s * KP_Y, 0), (0, s * KP_Y, 1), steer), s))
    return union_all(out)


BODY_STL = os.environ.get("VEXAR_BODY_STL", os.path.join(os.path.dirname(__file__), "ref", "WR1.stl"))   # default WR-1 since 2026-12-24. v3.8 (2026-12-22): GX-1 = the GT-R V2 made printable (shell_gx1.py) and moved away from the GT-R design cues; the original V2.stl stays as the reference


BODY_DZ = float(os.environ.get("VEXAR_BODY_DZ", "0.5"))     # ride height: 0.5 mm (21 mm full scale) above the STL ground plane; v2.3 was 1.0. Tightest shell clearance 0.33 (front LEDs), tyre at 25 deg + full bump 0.42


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
    view = BODY_STL[:-4] + "_view.stl"          # lighter display mesh (RALLY01: 30k faces) keeps the GLB small
    StlAPI_Reader().Read(sh, view if os.path.exists(view) else BODY_STL)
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
    return [("body_ref", body_shape(), "#e6e3dc", f"Shell {os.path.basename(BODY_STL)} ({'WR-1, 1999 WRC coupe type, MJF PA12' if 'WR1' in os.path.basename(BODY_STL) else 'RX-1 Negev, original VEXAR rally shell, MJF PA12' if 'RX1' in os.path.basename(BODY_STL) else 'GT-R reference shell' if 'V2' in os.path.basename(BODY_STL) else 'shell'})"),
            ("body_strike_pads", strike_pads(), "#cfd3d6", "4x Ø4.4 x 0.5 steel strike discs bonded in the shell")]


# ---------------------------------------------------------------- build
BLACK, GOLD, PA12, TITAN, GUNMETAL = "#141517", "#c9ccd1", "#2b2d31", "#d6d8db", "#4a5058"   # PA12: MJF dyed black, vapour-smoothed (satin)
ALU, BRASS, OXIDE = "#c4c8cd", "#c9a24a", "#2a2b2e"           # brushed 6061, brass, black-oxide steel
SILVER, VOLT, SIGNAL_BLUE, BRAND_SILVER = "#c9ccd1", "#E4FF00", "#0088FF", "#D1D5DB"   # brand v2 (../brand/BRAND.md)
GOLD_PLATE = "#c9a24a"                                       # plain ENIG on bought-in boards (XIAO pads, motor tabs)


def soften(wp, r, sels=("|Z", ">Z")):
    """Round the convex outer edges (|Z first, then top faces) where OCC accepts it."""
    out = wp
    for sel in sels:
        try:
            cand = out.edges(sel).fillet(r)
            if all(v.isValid() for v in cand.vals()):
                out = cand
        except Exception:
            pass
    return out


def drop_slivers(wp, min_vol=0.01):
    """v2.9 DfAM: drop zero-volume debris solids left by booleans (they make the STL non-manifold)."""
    keep = [so for so in wp.val().Solids() if so.Volume() > min_vol]
    return cq.Workplane("XY").add(cq.Compound.makeCompound(keep) if len(keep) > 1 else keep[0])


# ---------------------------------------------------------------- v4.1 ribs instead of full walls (removes material only)
def light_crash_box(p):
    """Front lamp carrier printed in one with the crash box, as a raked grille.
    v4.3 (topo_parts.py): solid V in the middle, stronger ribs beside the lamp seats, paid for with a groove under the screw pad."""
    lb = lamp_board_front()
    z0, z1 = PCB_Z1 + 2.2, 10.6
    keep = [sbox(s * 11.0 - 1.4, 0, s * 11.0 + 1.4, 30) for s in (1, -1)]                        # LED seats
    lean = lambda y: [(y - 0.95, z0 - 0.5), (y + 0.95, z1 + 0.5)]                                # one rake for the V, the ribs and the lamp blocks; y at mid height
    vm, slot, block, n = 2.4, 1.1, 8.95, 3; w = (block - vm - n * slot) / (n - 1)                # three 1.1 slots a side, 1.6 ribs between them
    keep += [Polygon([(s * a, b) for a, b in lean(block) + [(12.0, z1 + 0.5), (12.0, z0 - 0.5)]]) for s in (1, -1)]
    keep += [Polygon([(-a, b) for a, b in lean(vm)] + lean(vm)[::-1])]
    ribs = [[(s * a, b) for a, b in lean(vm + slot * (k + 1) + w * (k + 0.5))] for s in (1, -1) for k in range(n - 1)]
    lb = lattice.cut(lb, lattice.windows(sbox(-11.2, z0, 11.2, z1), ribs, w, keep), "YZ", LED_X - 1, LED_X + 2)
    return p.union(lb).cut(box(-10.9, -7.0, -1.3, 1.3, PCB_Z1 - 1, PCB_Z1 + 1.2))            # 0.9 roof, 0.8 to the screw pilots


def light_pod(p):
    """Rear lamp carrier in one with the tail; the cross beam behind the axle becomes a truss; motor tube with raked ribs."""
    foot = box(REAR_LED_X - 1.0, REAR_LED_X + 1.0, -12.4, 12.4, TAIL_Z + 3.3, TAIL_Z + 4.5)
    p = p.union(lamp_board_rear().union(foot))
    # v4.3 (topo_parts.py): the beam is a gusset, tall at the worm well and down to the tail plate at the left cheek. The v4.1 truss put
    # its metal where the load is not: this is as heavy and 13 % stiffer when one rear wheel is pushed up
    p = lattice.cut(p, [Polygon([(3.0, MOTOR_Z + 3), (3.0, MOTOR_Z + 1.5), (8.0, TAIL_Z + 4.6), (13.5, TAIL_Z + 4.6), (13.5, MOTOR_Z + 3)])], "YZ", WB + 1.8, WB + 4.0)
    # tail plate: open to 1.8 round the edge, two raked ribs; the badge above has the same middle window
    # motor tube, outer (right) side: rings stay round the can
    reg = sbox(MOTOR_X0 + 0.7, MOTOR_Z - 2.2, MOTOR_X1 - 1.6, MOTOR_Z + 0.7)
    bx = CAGE_XY[0][0]
    keep = [sbox(bx - 2.2, MOTOR_Z - 2.6, bx + 2.2, 30)]
    ribs = lattice.raked(MOTOR_X0 + 0.7, MOTOR_X1 - 1.6, MOTOR_Z - 3.4, MOTOR_Z + 0.7, 3.1)
    p = lattice.cut(p, lattice.windows(reg, ribs, 1.1, keep), "XZ", MOTOR_Y - 7.5, MOTOR_Y - 2.0)
    # v4.4: a real U-cradle, open to the full can width. Until v4.3 the opening was 6.0 for a Ø8.5 can and the front lip closed the
    # axial way in: the motor could not be fitted at all. The motor cage and its pad hold it down; the lip still stops it going forward.
    p = p.cut(box(MOTOR_X0 - 0.4, MOTOR_X1 + 0.1, MOTOR_Y - 4.3, MOTOR_Y + 5.6, MOTOR_Z, CAGE_Z + 4))
    for u, v in ((MOTOR_X0 - 0.4, bx - 1.9), (bx + 1.9, MOTOR_X1 + 0.1)):                    # no thin edge on the outer wall
        p = p.cut(box(u, v, MOTOR_Y - 5.6, MOTOR_Y - 4.2, MOTOR_Z + 1.8, CAGE_Z + 4))
    return p


def light_cockpit(p):
    """Camera tower: A-truss front and rear, raked window in each side."""
    x0 = CAM["x0"] + 0.6
    zb, zt = DECK_Z + DECK_T + 0.8, CAM["zc"] - CAM["s"] / 2 - 2.0
    reg = sbox(-4.15, zb, 4.15, zt)
    ws = lattice.windows(reg, [[(-4.4, zb - 0.3), (0, zt + 0.3)], [(4.4, zb - 0.3), (0, zt + 0.3)]], 1.15, r=0.35)
    p = lattice.cut(p, ws, "YZ", x0 - 0.2, x0 + 4.75)                                            # up to the XIAO cradle's front wall ...
    p = lattice.cut(p, [q for q in (w.intersection(sbox(-9, zb + 1.0, 9, 40)) for w in ws) if q.area > 0.3], "YZ", x0 + 4, x0 + 5.2)      # ... and through above it
    reg = sbox(x0 + 1.0, zb, x0 + 4.0, zt)
    return lattice.cut(p, lattice.windows(reg, [], 0.9), "XZ", -5.4, 5.4)


def light_cover(p):
    """Rib cage over the XIAO: roof frame with the coachline, the emblem on its own plaque, chevron ribs behind it, raked ribs on the sides."""
    c = COVER
    ex, ey, ew = COVER_EMBLEM
    z0, z1 = c["z1"] - 2.0, c["z1"] + 1
    roof = sbox(c["x0"] + 3.0, c["y0"] + 3.0, c["x1"] - 3.0, c["y1"] - 3.0)
    plaque = sbox(c["x0"], ey - ew / 2 - 0.5, 44.2, ey + ew / 2 + 0.5)
    pins = [Point(50.2, y).buffer(1.9) for y in (12.4, -1.2)]
    chev = [[(x + 1.9, ey - 9), (x, ey), (x + 1.9, ey + 9)] for x in (44.9, 47.6, 50.3)]
    p = lattice.cut(p, lattice.windows(roof, chev, 1.1, [plaque] + pins, r=0.3, amin=1.0), "XY", z0, z1)
    # right wall
    reg = sbox(c["x0"] + 1.95, c["z0"] + 1.05, c["x1"] - 1.95, c["z1"] - 1.9)
    keep = [sbox(44.3, 0, 51.2, 20.45), sbox(36.7, 0, 41.0, 20.45)]                                                           # VCC lead opening
    ribs = lattice.raked(c["x0"] + 1.5, c["x1"] - 1.5, c["z0"] + 0.9, c["z1"] - 1.9, 3.1)
    p = lattice.cut(p, lattice.windows(reg, ribs, 1.05, keep, r=0.3), "XZ", c["y0"] - 1, c["y0"] + 1.05)
    # left wall: over the wiring window up to the shoulder, and the panel behind it
    reg = sbox(53.65, c["z0"] + 1.05, c["x1"] - 1.95, 19.6)                                      # v4.5: the leaning shoulder stays closed, windows left knife edges in it
    return lattice.cut(p, lattice.windows(reg, lattice.raked(c["x0"] + 1.5, c["x1"] - 1.5, 17.0, 22.3, 3.1), 1.05, r=0.3, amin=1.0), "XZ", c["y1"] - 2.6, c["y1"] + 1)


def light_lid(p):
    """Raked ribs on the arm that crosses to the driver and on the nose; the badge keeps its solid seat."""
    z0, z1 = LID_Z
    reg = sbox(22.1, -3.8, 25.9, 5.6)
    p = lattice.cut(p, lattice.windows(reg, [[(21, y), (27, y + 1.9)] for y in (-5.0, -2.0, 1.0, 4.0)], 1.05, [sbox(18.0, -1.9, 25.2, 9.2)], r=0.3), "XY", z1 - 1.5, z1 + 1)
    reg = sbox(-3.8, z0 + 1.25, 8.6, z1 - 2.6)
    return lattice.cut(p, lattice.windows(reg, [[(y, z0), (y + 1.4, z1 - 1.5)] for y in (-4.6, -1.8, 1.0, 3.8, 6.6)], 1.1, r=0.3, amin=1.0), "YZ", 17.8, 19.45)


LIGHT = {"crash_box": light_crash_box, "pod_housing": light_pod, "cockpit_module": light_cockpit, "cockpit_cover": light_cover, "harness_lid": light_lid}


def build(with_body=True, steer=0.0):
    sh, _ = steering_state(steer)
    mot, mtabs = motor()
    xpcb, xshield, xusb, xpads, xmisc = xiao_stack()
    cam, lens = camera()
    cover, cover_fills = cockpit_cover()
    parts = [
        ("chassis_plate_al", chassis_plate(), "#1d1f22", "v3.8 6061-T6 1.6 mm (0.063\" stock) chassis plate, laser cut, hard black anodise, bonded to GND under one cockpit-leg screw; no wiring PCB"),
        ("plate_engrave_lockup", underside_gold(), SILVER, "decal sheet: VEXAR Micro Motorsport lockup, S-43, No. 001, wheelbase scale (modelled 0.05 proud for the render)"),
        ("plate_engrave_lines", underside_lines(), SILVER, "decal sheet: lockup swooshes, edge line, pocket outlines"),
        ("skid_buttons", skid_buttons(), "#1a1b1d", "6x dots punched from stock 1.0 UHMW-PE slide tape"),
        ("motor_driver", motor_driver(), "#141517", "DRV8833 mini module 18.5x16 (AliExpress), on edge right of the cockpit, both bridges in parallel, taped to the cockpit wall"),
        ("driver_pads", driver_pads(), "#d8dadd", "the module's twelve tinned holes"),
        ("driver_parts", driver_parts(), "#26282c", "DRV8833 chip and small parts"),
        ("driver_legs", driver_legs(), "#c9ccd1", "chip legs"),
        ("driver_cap", driver_cap(), "#8a6d3b", "220 uF 6.3 V 3528 polymer/tantalum cap (AliExpress) across the module's VM/GND"),
        ("screws_ti", button_screws(), TITAN, "1x M2x5 countersunk A2 (the car's one screw) through the harness lid"),
        ("connectors", union_all(list(inline_plugs().values())), "#1b1c1e",
         "v4.0: each mated plug wrapped in black PET tape (it also locks the pair against vibration). v3.8 in-line plugs (stock): MX1.25 family: servo plug, 3p front lamps, 4p rear pod (motor + rear lamps); keyed by pin count"),
        ("crash_box", crash_box(), PA12, "MJF PA12 front crash box: lamp board + 2 magnets"),
        ("leds_front", leds_front(), "#f5f6f8", f"{2 * len(LAMP_F)}x pre-wired 0603 white LEDs on micro litz wire (stock), bonded to the carrier"),
        ("magnets_front", magnets_front(), "#9aa0a8", "2x Ø3x1.5 N52 magnets"),
        ("front_bridge", front_bridge(), SIGNAL_BLUE, "SLM TC4 (JLC3DP), one piece, 1.5 walls, painted signal blue"),
        ("front_bridge_mark", _bridge_text(0.02, -LASER_D + 0.02), SILVER, "decal"),
        ("servo_clamp", drop_slivers(servo_clamp()), PA12, "MJF PA12 servo clamp, 2x M2x5 from below"),
        ("flush_screws", flush_screws(), TITAN, "10x M2x5 countersunk A2 (the car's one screw), flush under the plate"),
        ("kingpins", kingpins(), TITAN, "2x stock dowel pin 1x8 (GB 119), bonded in the plate"),
        ("kingpin_bushes", kingpin_bushes(), BRASS, "stock brass tube 1.5x1.0, 4 pieces cut by hand: knuckles + bridge eyes"),
        ("bridge_bushes", kingpin_bushes(True), BRASS, "stock brass tube 1.5x1.0, 2 pieces in the bridge eyes"),
        ("springs_front", springs_front(), "#d0d3d6", "2x stock Lee CID010ZL03S stainless springs (OD 1.30, wire 0.10), trimmed to 6 coils"),
        ("bump_orings", bump_orings(), "#0b0b0c", "2x stock NBR O-ring 1.5 x 0.5 bonded under the bridge arms: progressive bump stop, last 0.2 mm"),
        ("knuckle_L", knuckle(1, steer), PA12, "MJF PA12 knuckle (JLC3DP), walls 1.0, brass tube bush, cup for one 682"),
        ("knuckle_R", knuckle(-1, steer), PA12, "MJF PA12 knuckle (JLC3DP), walls 1.0, brass tube bush, cup for one 682"),
        ("stub_axle_L", stub_axles(steer, (1,)), TITAN, "stock ground steel shaft 2 mm, cut, M2 thread cut by hand with a die; turns with the wheel, bonded in the 682"),
        ("stub_axle_R", stub_axles(steer, (-1,)), TITAN, "stock ground steel shaft 2 mm, cut, M2 thread cut by hand with a die; turns with the wheel, bonded in the 682"),
        ("bearings_front_L", bearings_front(steer, (1,)), "#e6e6e6", "682 (2x5x1.5) in the knuckle"),
        ("bearings_front_R", bearings_front(steer, (-1,)), "#e6e6e6", "682 (2x5x1.5) in the knuckle"),
        ("servo", servo(), "#e9eae8", "AGFRC C1.5CLS PRO linear servo 21.4x15.2x6.0, 9 mm stroke (AliExpress): white nylon frame"),
        ("servo_board", servo_board(), "#2d2c5e", "the servo's own circuit board"),
        ("servo_metal", servo_metal(), "#c9ccd1", "the servo's screw housing, lead screw and coreless motor"),
        ("servo_gears", servo_gears(), "#f1f2f0", "the servo's gear pair"),
        ("servo_chips", servo_chips(), "#17181a", "the servo's controller (underside)"),
        ("servo_lead", servo_lead(), "#141517", "the servo's own lead in black sleeve, cut to 30 mm"),
        ("servo_pads", servo_pads(), "#3a3c40", "VHB 0.6, two layers under each ear"),
        ("servo_slider", servo_slider(sh), "#f1f2f0", "the servo's own arm (9 mm stroke, the car uses 5.3)"),
        ("servo_pins", servo_pins(sh), TITAN, "2x Ø0.8 music wire, 3 long: rack bar to servo arm"),
        ("rack_bar", drop_slivers(rack_bar(sh)), PA12, "MJF PA12 rack bar, pinned to the servo's arm with two 0.8 wire pins"),
        ("tie_rods", tie_rods(steer), TITAN, "2x Ø0.8 music wire (stock), Z-bend ends"),
        ("cell_guard", cell_guard(), "#101214", "v4.1 0.25 black FR4 (G10) sheet, laser/knife cut, bonded on the ladder plate under the cell: puncture and edge guard"),
        ("battery_pcm", battery_pcm(), "#151618", "Cell protection board + tabs under black kapton (v3.3)"),
        ("battery", battery(), "#1b1c1f", "Re-wrapped in matte black PVC heat-shrink (v3.3). 1S LiPo ~300 mAh, >=15C RC-rated, 702030 class (31.7x19.9x7.6 incl. swell)"),
        ("battery_connector", box(55.3, 57.3, 2.1, 6.3, 9.8, 12.4), "#151618", "2-pin 1.25 mm in-line connector: cell swaps without soldering"),
        ("battery_label", battery_label(), "#a9adb3", "silver foil cell label: VEXAR 1S, capacity, date code (v3.3)"),
        ("cockpit_module", drop_slivers(cockpit_module()), PA12, "MJF PA12 cockpit: cell cage, XIAO cradle, camera, antenna spine"),
        ("cockpit_cover", cover, PA12, "MJF PA12 cockpit cover, dyed black, 1.0 walls: rib cage, BOOT/RESET pin holes; RF-transparent over the U.FL"),
        ("cockpit_cover_fill", cover_fills["volt"], VOLT, "decal, volt: swoosh and coachline"),
        ("cockpit_cover_fill_blue", cover_fills["blue"], SIGNAL_BLUE, "decal, signal blue swoosh"),
        ("cockpit_cover_fill_v", cover_fills["v"], BRAND_SILVER, "decal, silver V"),
        ("harness_lid", drop_slivers(harness_lid()), PA12, "MJF PA12 harness lid, hooked on the right, one M2x5 on the left"),
        ("timing_sensor", timing_sensor(), "#2a2018", "TSSP77038 38 kHz IR receiver, looks up at the light line over the start (hangar/TIMING.md)"),
        ("deck_badge", deck_badge(), "#1d1f22", "decal sheet"),
        ("deck_badge_mark", deck_badge_mark(), SILVER, "decal sheet"),
        ("xiao_stack", xpcb, "#1c2333", "Seeed XIAO ESP32S3 + Sense boards (21x17.8, stack h ~7.6 est.)"),
        ("xiao_pads", xpads, GOLD_PLATE, "XIAO castellated pads (ENIG)"),
        ("xiao_parts", xmisc, "#101113", "B2B connector, BOOT/RESET, U.FL, microSD slot, camera FPC connector"),
        ("xiao_shield", xshield, "#a9aeb5", "ESP32-S3 module shield"),
        ("xiao_usb", xusb, "#c8ccd2", "USB-C (charging + flashing, faces rear)"),
        ("camera", cam, "#16181b", "OV5640 24-pin module for the XIAO Sense"),
        ("camera_lens", lens, "#3a5f8f", "lens"),
        ("antenna", antenna(), "#c08a2d", "2.4 GHz FPC antenna, vertical on the spine"),
        ("pod_grommets", pod_grommets(), "#3a3c40", "3x washers punched from the 0.5 silicone sheet"),
        ("pod_screws", pod_screws(), TITAN, "3x M2x5 countersunk A2 (the car's one screw), flush in countersunk slots: loosen, slide the pod, tighten"),
        ("bridge_nuts", bridge_nuts(), TITAN, "2x M2 thin hexagon nut (the car's one nut)"),
        ("pod_housing", pod_housing(), PA12, "MJF PA12 rear pod gearbox, isolated"),
        ("motor_cage", motor_cage(), SIGNAL_BLUE, "SLM TC4 (JLC3DP), one piece, 1.5 walls, painted signal blue: worm cover + motor clamp, plain top (no fins)"),
        ("motor_cage_mark", _cage_text(0.02, -LASER_D + 0.02), SILVER, "decal"),
        ("thermal_pad", thermal_pad(), "#8d9196", "0.5 silicone thermal pad (stock sheet), 20 % squeeze between can and cage"),
        ("cage_screws", cage_screws(), TITAN, "2x M2x5 countersunk A2 (the car's one screw)"),
        ("motor_8520", mot, "#8d939b", "8520 coreless 3.7 V ~53k rpm"),
        ("motor_tabs", mtabs, "#c9a24a", "motor terminals"),
        ("motor_endbell", motor_endbell(), "#121315", "8520 end bell (brush side)"),
        ("worm", worm(), BRASS, "stock m0.3 single-start brass worm 4x4, bore 1.5, sleeved with the same 1.5x1.0 tube"),
        ("worm_wheel", worm_wheel(), "#f1efe8", "stock m0.3 20T POM worm wheel -> 20:1, flat filed on the axle"),
        ("thrust_ball", thrust_ball(), TITAN, "Ø1.5 G10 bearing ball (stock) behind the worm"),
        ("rear_axle", rear_axle(), TITAN, "stock ground steel shaft 2 mm, cut, flat filed, M2 thread cut by hand on both ends"),
        ("bearings_rear", bearings_rear(), "#e6e6e6", "2x MR52ZZ"),
        ("hub_nuts_rear", hub_nuts(False), TITAN, "2x M2 thin hexagon nut (the car's one nut), bonded on the axle: drives the rim"),
        ("hub_nuts_front_L", hub_nuts(True, steer, (1,)), TITAN, "M2 thin hexagon nut (the car's one nut), bonded on the axle: holds the rim"),
        ("hub_nuts_front_R", hub_nuts(True, steer, (-1,)), TITAN, "M2 thin hexagon nut (the car's one nut), bonded on the axle: holds the rim"),
        ("leds_rear", leds_rear(), "#e0242b", f"{2 * len(LAMP_R)}x pre-wired 0603 red LEDs on micro litz wire (stock): tail + brake"),
        ("magnets_rear", magnets_rear(), "#9aa0a8", "2x Ø3x1.5 N52 magnets"),
        ("tail_badge", tail_badge(), "#111214", "decal sheet"),
        ("tail_badge_mark", tail_badge_mark(), "#a3a7ad", "decal sheet"),
    ]
    # soft edges on the printed / moulded parts: MJF holds 0.3-0.4 mm radii; drawn where it
    # does not change a fit (outer edges only; a failed fillet keeps the sharp part)
    SOFT = {"cockpit_module": 0.35, "pod_housing": 0.3, "crash_box": 0.4, "servo_clamp": 0.25,
            "rack_bar": 0.2, "knuckle_L": 0.2, "knuckle_R": 0.2}
    parts = [(n, drop_slivers(soften(wp, SOFT[n], (">Z",) if n == "pod_housing" else ("|Z", ">Z"))) if n in SOFT and os.environ.get("VEXAR_SHARP") is None else wp, c, d)
             for n, wp, c, d in parts]
    parts = [(n, drop_slivers(LIGHT[n](wp)) if n in LIGHT else wp, c, d) for n, wp, c, d in parts]      # v4.1 ribs, after the soft edges
    for name, solid in wiring().items():
        # v4.0: every wire is black; the net is told by a printed sleeve at each end (WORKSHOP.md), not by the jacket colour
        col = "#c08a2d" if name == "camera_flex" else "#141517"
        parts.append((f"wire_{name}", solid, col, "wiring"))
    for name, solid in wheels(steer):
        col = {"rim": "#f1f2f2", "tyre": "#1b1c1e", "cap": SIGNAL_BLUE, "spokepaint": "#101113"}[name.split("_")[0]]
        parts.append((name, solid, col, {"rim": "SLM aluminium 6061 rim (JLC3DP), white five-arm rally face, the same part on all four corners, no bearing in it, walls 1.5 and up", "tyre": "TPU 85A tyre (SLS/MJF TPU) or cast urethane 30-40A",
                                  "cap": "M2 thin hexagon nut DIN 439 / GB 6172, A2 (the car's one nut), 4.0 across flats, 1.2 thick",
                                  "spokepaint": "black paint in the spoke windows (not a printed part)"}[name.split("_")[0]]))
    if with_body:
        parts += body_parts()
    return parts


def glb_add_mesh_part(path, name, colour, stl=None):
    """Adds the shell to the GLB as ONE indexed, smooth-normal mesh in the CAD frame (the root node
    already turns Z-up into glTF Y-up). An OCC shape made from an STL exports one face per triangle,
    which made the GLB heavy and the shell look faceted."""
    import numpy as np
    import pygltflib, trimesh
    m = trimesh.load(stl or BODY_STL)
    v = m.vertices
    V = np.c_[v[:, 1] - YF_STL, -v[:, 0], v[:, 2] + BODY_DZ].astype(np.float32)
    F = m.faces.astype(np.uint32)
    if np.linalg.det(np.array([[0, 1, 0], [-1, 0, 0], [0, 0, 1]])) < 0:
        F = F[:, ::-1]
    N = trimesh.Trimesh(V, F, process=False).vertex_normals.astype(np.float32)
    g = pygltflib.GLTF2().load(path)
    blob = bytearray(g.binary_blob() or b"")
    def add(arr, target, comp, typ, mm=False):
        while len(blob) % 4:
            blob.append(0)
        off = len(blob); data = arr.tobytes(); blob.extend(data)
        g.bufferViews.append(pygltflib.BufferView(buffer=0, byteOffset=off, byteLength=len(data), target=target))
        acc = pygltflib.Accessor(bufferView=len(g.bufferViews) - 1, componentType=comp,
                                 count=int(arr.shape[0] if typ != "SCALAR" else arr.size), type=typ)
        if mm:
            acc.min = arr.min(0).tolist(); acc.max = arr.max(0).tolist()
        g.accessors.append(acc)
        return len(g.accessors) - 1
    ip = add(V, pygltflib.ARRAY_BUFFER, pygltflib.FLOAT, "VEC3", True)
    inn = add(N, pygltflib.ARRAY_BUFFER, pygltflib.FLOAT, "VEC3")
    ii = add(F.reshape(-1), pygltflib.ELEMENT_ARRAY_BUFFER, pygltflib.UNSIGNED_INT, "SCALAR")
    c = colour.lstrip("#")
    g.materials.append(pygltflib.Material(name="mat_" + name, doubleSided=True, pbrMetallicRoughness=pygltflib.PbrMetallicRoughness(
        baseColorFactor=[int(c[i:i + 2], 16) / 255 for i in (0, 2, 4)] + [1.0], metallicFactor=0.0, roughnessFactor=0.5)))
    g.meshes.append(pygltflib.Mesh(name=name, primitives=[pygltflib.Primitive(
        attributes=pygltflib.Attributes(POSITION=ip, NORMAL=inn), indices=ii, material=len(g.materials) - 1)]))
    g.nodes.append(pygltflib.Node(name=name, mesh=len(g.meshes) - 1))
    g.nodes[g.scenes[0].nodes[0]].children.append(len(g.nodes) - 1)
    g.buffers[0].byteLength = len(blob)
    g.set_binary_blob(bytes(blob))
    g.save_binary(path)


def main(out_dir):
    os.makedirs(out_dir, exist_ok=True)
    parts = build(steer=float(os.environ.get("VEXAR_STEER", "0")))   # display pose only
    assy = cq.Assembly(name="VEXAR_S43_v2")
    report = []
    for name, wp, colour, note in parts:
        shape = wp.val() if len(wp.vals()) == 1 else cq.Compound.makeCompound(wp.vals())
        c = colour.lstrip("#")
        if name != "body_ref":                  # the shell mesh is added to the GLB below
            assy.add(wp, name=name, color=cq.Color(*(int(c[i:i + 2], 16) / 255 for i in (0, 2, 4))))
        bb = shape.BoundingBox()
        report.append(dict(part=name, note=note, volume_mm3=round(shape.Volume(), 2),
                           bbox=[round(v, 2) for v in (bb.xmin, bb.xmax, bb.ymin, bb.ymax, bb.zmin, bb.zmax)]))
    assy.export(os.path.join(out_dir, "VEXAR_S43_v2.glb"), tolerance=0.04, angularTolerance=0.3)
    body = [p for p in parts if p[0] == "body_ref"]
    if body:
        glb_add_mesh_part(os.path.join(out_dir, "VEXAR_S43_v2.glb"), "body_ref", body[0][2])
    chassis = cq.Assembly(name="VEXAR_S43_v2_chassis")          # STEP without the reference shell (mesh)
    for name, wp, colour, note in parts:
        if not name.startswith("body_"):
            chassis.add(wp, name=name)
    chassis.export(os.path.join(out_dir, "VEXAR_S43_v2_chassis.step"))
    import gzip, shutil                      # the raw STEP is ~48 MB: git keeps the .gz (repo limit 45 MB)
    with open(os.path.join(out_dir, "VEXAR_S43_v2_chassis.step"), "rb") as fi, \
            gzip.open(os.path.join(out_dir, "VEXAR_S43_v2_chassis.step.gz"), "wb", 9) as fo:
        shutil.copyfileobj(fi, fo)
    bb = assy.toCompound().BoundingBox()
    if body:
        bb = bb.add(body[0][1].val().BoundingBox())
    summary = dict(overall_mm=dict(length=round(bb.xlen, 1), width=round(bb.ylen, 1), height=round(bb.zlen, 1)),
                   wheelbase=WB, wheelbase_range=WB_RANGE, track=(TRACK_F, TRACK_R), ratio=RATIO, motor_z=MOTOR_Z, ackermann_arm=(ARM_X, round(ARM_Y, 2)),
                   servo_stroke_at_25deg=round(servo_stroke_for(STEER_MAX), 2), parts=report)
    with open(os.path.join(out_dir, "report.json"), "w") as f:
        json.dump(summary, f, indent=2)
    print(summary["overall_mm"], "stroke@25", summary["servo_stroke_at_25deg"])


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(__file__), "..", "out_v2"))
