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
WB_RANGE = (59.0, 66.0)         # 7 mm: the rear pod slides in PCB slots -> fits 1:43 shells from ~59 to 66
# v3.9 (2026-12-24): the shell is scaled to the chassis, not the other way round (owner: "widen the shell, do not narrow the chassis").
# WR1 needs one change: front track 33 -> 35 (stub axles 1.0 longer per side), so the front tyre fills the wide rally arch.
_SHELL = os.path.basename(os.environ.get("VEXAR_BODY_STL", "WR1.stl")).split("_")[0].split(".")[0]
SHELL_SET = {"WR1": dict(WB=WB_NOM, TRACK_F=36.56, TRACK_R=37.88)}.get(_SHELL, dict(WB=WB_NOM, TRACK_F=33.0, TRACK_R=37.0))
v1.SPOKES = 15 if _SHELL == "WR1" else 5
WB = float(os.environ.get("VEXAR_WB", SHELL_SET["WB"]))
assert WB_RANGE[0] - 1e-6 <= WB <= WB_RANGE[1] + 1e-6, f"wheelbase {WB} outside {WB_RANGE}"
REAR_OH = float(os.environ.get("VEXAR_REAR_OH", 14.5))   # axle -> rear lamp board (per shell)
YF_STL = 26.25                  # front axle position in the shell STL (its Y)
AZ = v1.AZ                      # 7.5, tyre Ø15
TRACK_F, TRACK_R = SHELL_SET["TRACK_F"], SHELL_SET["TRACK_R"]        # front 33: tyre tucks 1 mm inside the arch lip -> full lock + bump clear
TYRE_W = 5.5

# ---------------------------------------------------------------- PCB chassis
PCB_Z0, PCB_T = 3.6, 1.6          # v3.8: one 6061-T6 1.6 plate (was a 0.9 plate + film + 0.6 wiring PCB); every interface z is unchanged
PCB_Z1 = PCB_Z0 + PCB_T
# v3.4 owner: "the lower chassis should be metal, not PCB".
# v3.8 owner (2026-12-23): "why a board from JLC? cancel it, find suitable parts online". The custom wiring PCB
# is gone. The stack is now ONE stock sheet: 6061-T6 1.6 (0.063", a standard laser-cut stock), hard black anodise,
# laser-engraved underside art. 1.6 = the old 0.9 + 0.1 + 0.6, so no interface z moves (camera, ride height,
# kingpins, pod slots). The electronics are off-the-shelf modules on a hand-made harness: Pololu MP6550 driver
# carrier, the XIAO's own buck for 3V3, pre-wired 0603 LEDs, Molex PicoBlade in-line plugs.
# Plate bonded to GND under one cockpit-leg screw (anodise masked there, tinned GND loop): it never floats (RF).
AL_T, ISO_T = 1.6, 0.0
AL_Z1 = PCB_Z0 + AL_T              # 4.5
WB_Z0 = AL_Z1 + ISO_T              # 4.6: wiring board bottom
WB_T = PCB_Z1 - WB_Z0              # 0.6
KP_Y = 13.4                     # fixed since v3.9 (was TRACK_F / 2 - 3.1 at 33.0): steering and PCB stay the same part for every shell
#        # 13.4: kingpin inside the wheel, scrub radius 3.1
_KP_TAB_ARC = [(-0.85 * math.cos(math.radians(a)), 13.4 + 0.85 * math.sin(math.radians(a))) for a in range(0, 181, 15)]   # v2.7: R0.85 (Ø1.15 hole for the 4 deg caster pin)
PCB_HALF = [                    # outline, left half, front to rear
    (-12.4, 0.0), (-12.4, 8.0), (-11.0, 10.6), (-8.4, 10.6), (-6.0, 10.6),
    (-2.2, 10.6), (-2.0, 12.4), *_KP_TAB_ARC, (2.0, 12.4), (2.2, 10.6),     # v2.5: round tab end (rim lip clears it at lock + bump)
    (8.6, 10.6), (9.6, 12.2), (21.6, 12.2), (22.6, 16.0), (49.6, 16.0), (50.4, 12.8),
    (71.0, 12.8), (71.0, 0.0),
]
# Rear pod: 3 rubber-isolated M1.4 mounts, positions relative to the rear axle. Each runs in a
# 7 mm slot in the PCB; the screws go in from underneath (wafer heads), so the wheelbase is
# set with the car upside down: loosen 3 screws, slide, read the silver scale, tighten.
POD_REL = [(-22.2, -9.6), (3.0, -3.6), (3.0, 10.6)]          # (x - WB, y)
POD_MOUNTS = [(WB + dx, y) for dx, y in POD_REL]
POD_SLOTS = [(WB_RANGE[0] + dx, WB_RANGE[1] + dx, y) for dx, y in POD_REL]
PCB_HOLES = [(-10.0, 3.2), (-10.0, -3.2), (-4.4, 8.6), (-4.4, -8.6),          # crash box / bulkhead
             (22.0, 15.2), (24.6, -6.4), (56.5, 11.6), (56.5, -2.6)]          # cockpit legs (v2.9: rear pair 56.2 -> 56.5)
SCLAMP_XY = [(13.4, 10.5), (13.4, -10.5)]        # v4.0 servo clamp feet, screwed from below
PCB_HOLES += SCLAMP_XY
CSK_XY = [(-10.0, 3.2), (-10.0, -3.2), (56.5, 11.6)] + SCLAMP_XY     # v4.0: every fixed screw from below is flush
CSK_XY += [(22.0, 15.2), (24.6, -6.4), (56.5, -2.6)]     # v4.4: the other three cockpit legs. Their top screws only went into the leg itself: nothing held them to the plate
BRIDGE_TAP = [(-4.4, 8.6), (-4.4, -8.6)]         # v4.4: tapped M1.4 x 0.3 in the plate (was a clearance hole with no nut)
CSK_D, CSK_H = 2.7, 0.65                          # DIN 965 M1.4 (head 2.6, 90 deg) + 0.1; the 3 pod screws must slide: pan heads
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
    o = Polygon(sym(PCB_HALF))
    hx = math.sqrt(AZ ** 2 - (AZ - 0.3 - PCB_Z1) ** 2)                   # tyre half-length at z = PCB top, droop 0.3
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
    p = p.cut(box(WB_RANGE[0] - 4.7, 80, MOTOR_Y - 3.8, MOTOR_Y + 3.4, z0 - 1, z1 + 1))
    for x0, x1, y in POD_SLOTS:
        p = p.cut(cq.Workplane("XY").center((x0 + x1) / 2, y).slot2D(x1 - x0 + 1.5, 1.5, 0)
                  .extrude(z1 - z0 + 2).translate((0, 0, z0 - 1)))
    for x, y in PCB_HOLES:
        p = p.cut(cyl_z(1.15 if (x, y) in BRIDGE_TAP else 1.5, z0 - 1, z1 + 1, x, y))
    for x, y in KP_HOLES:
        p = p.cut(cyl_z(kp_d or KP_PTH_D, z0 - 1, z1 + 1, x, y))
    for y in (6.6, -6.6):
        p = p.cut(cyl_z(2.3, z0 - 1, z1 + 1, MAG_F_X, y))
    return p


def chassis_plate():
    """v3.8: 6061-T6 1.6 plate, the structural chassis. The 4 deg caster pins press into it
    (drilled at 4 deg, reamed Ø0.98 for the Ø1.0 pin: 1.6 of steel in aluminium, more grip than the 0.9 plate;
    modelled as the vertical envelope 1.0/cos4 + 1.6 tan4 = 1.12)."""
    p = _board_layer(PCB_Z0, AL_Z1, kp_d=1.12)
    for x, y in CSK_XY:
        p = p.cut(cq.Workplane("XY").add(cq.Solid.makeCone(CSK_D / 2, CSK_D / 2 - CSK_H, CSK_H, cq.Vector(x, y, PCB_Z0), cq.Vector(0, 0, 1))))
    return lattice.cut(p, plate_windows(), "XY", PCB_Z0 - 1, PCB_Z1 + 1)


PLATE_RAIL, PLATE_RIB = 2.6, 2.0        # v4.1 ladder frame: metal left along every edge and hole, and rib width


def _board_voids():
    from shapely.geometry import Point, LineString, box as sbox
    v = [sbox(WB_RANGE[0] - 4.7, MOTOR_Y - 3.8, 80, MOTOR_Y + 3.4)]
    v += [LineString([(x0, y), (x1, y)]).buffer(0.75) for x0, x1, y in POD_SLOTS]
    v += [Point(x, y).buffer(CSK_D / 2 if (x, y) in CSK_XY else 0.75) for x, y in PCB_HOLES]
    v += [Point(x, y).buffer(KP_PTH_D / 2) for x, y in KP_HOLES]
    return v + [Point(MAG_F_X, y).buffer(1.15) for y in (6.6, -6.6)]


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
    keep = [Point(x, y).buffer((CSK_D / 2 if (x, y) in CSK_XY else 0.75) + 1.5) for x, y in PCB_HOLES] + [Point(x, y).buffer(2.0) for x, y in SKIDS]
    keep += [Point(MAG_F_X, y).buffer(2.5) for y in (6.6, -6.6)] + [LineString([(a, y), (b, y)]).buffer(0.75 + 1.7) for a, b, y in POD_SLOTS]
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


def flush_screws():
    """v4.0: 8x DIN 965 M1.4 A2 countersunk from below, flush with the plate (0.03 under): crash box 2, servo clamp 2, cockpit legs 4."""
    out = []
    for x, y in CSK_XY:
        h = cq.Workplane("XY").add(cq.Solid.makeCone(1.25, 0.72, 0.53, cq.Vector(x, y, PCB_Z0 + 0.06), cq.Vector(0, 0, 1)))
        h = h.union(cyl_z(1.05, PCB_Z0 + 0.3, PCB_Z1 + (1.3 if x < 0 else 2.2), x, y))              # shank, drawn at the pilot size
        for w, l in ((0.25, 1.4), (1.4, 0.25)):
            h = h.cut(box(x - l / 2, x + l / 2, y - w / 2, y + w / 2, PCB_Z0, PCB_Z0 + 0.36))
        out.append(h)
    return union_all(out)


def pcb_mask_edges():
    """Thin plated edge ring around the outline (visual: silver edge, castellated feel)."""
    return None


# underside branding. Board finish: immersion silver (whole board) so the exposed copper reads as the chrome
# brand; the lockup swooshes + stripes are exposed silver too (fab review: JLCPCB/PCBWay silkscreen is
# white/black/yellow only). Optional volt/blue = post-fab pad print, not part of the board order.
GOLD_T = 0.05
LASER_D = 0.05                   # MJF PA12 markings: fibre-laser marked after print (MJF needs >=0.5 mm strokes)
TEAL_T = 0.03
LOCKUP_W, LOCKUP_X0 = 25.0, 26.2         # lockup 25 wide across the car, its VEXAR edge at x 26.2 (clear of the countersink at 24.6)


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
    voids = [sbox(WB_RANGE[0] - 4.7, MOTOR_Y - 3.8, 80, MOTOR_Y + 3.4)]
    voids += [LineString([(x0 - 0.0, y), (x1 + 0.0, y)]).buffer(0.75) for x0, x1, y in POD_SLOTS]
    voids += [Point(x, y).buffer(CSK_D / 2 if (x, y) in CSK_XY else 0.75) for x, y in PCB_HOLES]
    voids += [Point(x, y).buffer(KP_PTH_D / 2) for x, y in KP_HOLES]
    voids += [Point(MAG_F_X, y).buffer(1.15) for y in (6.6, -6.6)]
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
SKID_H = 1.3                     # proud of the PCB: clears the DIN 7985 M1.4 pod screw heads (1.1)


def skid_buttons():
    """Printed PA12 wear buttons (replaceable), 1.3 proud: the track touches these, never the silver or the screw heads."""
    return union_all(cyl_z(2.6, PCB_Z0 - SKID_H, PCB_Z0, x, y).faces("<Z").edges().fillet(0.3) for x, y in SKIDS)


def button_screws():
    """DIN 912 M1.4 A2 socket cap screws, polished (Ø2.5 x 1.4 head, 1.3 hex) on the visible faces:
    bridge plate, cockpit legs (the crash box and the spine leg are screwed from below)."""
    spots = [(-4.4, 8.6, KP_TOP), (-4.4, -8.6, KP_TOP)] + [(x, y, DECK_Z + DECK_T + dz) for (x, y), dz in ((LEGS[0], 0.8), (LEGS[1], 0.8))]   # v4.0: the front two also hold the harness lid
    out = []
    for x, y, z in spots:
        h = cyl_z(2.5, z, z + 1.4, x, y).faces(">Z").edges().fillet(0.2)
        h = h.cut(cq.Workplane("XY").polygon(6, 1.3 / math.cos(math.pi / 6)).extrude(0.8).translate((x, y, z + 0.61)))
        out.append(h)
    return union_all(out)


# ---------------------------------------------------------------- v3.8 off-the-shelf electronics (no custom PCB)
# (x 18.0-33.2: the pod's front wall comes to x 33.6 at WB 59)
# Pololu #4733 MP6550 single brushed DC motor driver carrier: 0.5" x 0.6" (12.7 x 15.2), 0.5 g, VIN 1.8-22 V,
# 2.5 A current limit (2 k ISET on the carrier), ~2 A continuous. It stands on its long edge in the free cabin
# space right of the cockpit (shell 19-24 mm above the plate there), bonded with 0.6 VHB to the cockpit's
# right wall, components facing out. The 220 uF polymer cap is soldered across its VIN/GND holes.
DRV = dict(x0=18.0, x1=33.2, yb=-9.8, t=0.8, z0=PCB_Z1 + 0.8, h=12.7)        # 0.6 VHB between board and wall (-9.0..-8.4)


def motor_driver():
    d = DRV
    board = box(d["x0"], d["x1"], d["yb"], d["yb"] + d["t"], d["z0"], d["z0"] + d["h"])
    chip = box(23.8, 28.8, d["yb"] - 0.9, d["yb"], d["z0"] + 4.2, d["z0"] + 9.2)            # MP6550 QFN + passives zone
    return board.union(chip)


def driver_cap():
    d = DRV
    return box(18.6, 22.1, d["yb"] - 1.9, d["yb"] - 0.05, d["z0"] + 0.6, d["z0"] + 3.4)     # 220 uF polymer, case B, on VIN/GND


# Molex PicoBlade 1.25 in-line pairs (51021 receptacle + 51047 plug), different pin counts so nothing mis-plugs:
# 2p battery (unchanged), 3p front lamps (one pin blank), 4p rear pod (motor + rear lamps).
# The servo keeps its own JST-SHR plug, mated to a Spektrum SPMA2000 ultra-micro extension cut to length.
PLUGS = dict(servo=(18.4, 22.8, 9.4, 13.4, PCB_Z1 + 0.05, PCB_Z1 + 4.3),
             front=(-2.2, 3.4, -5.0, 5.0, PCB_Z1 + 0.05, PCB_Z1 + 3.25),
             pod=(22.4, 32.4, -15.2, -12.0, PCB_Z1 + 5.4, PCB_Z1 + 12.6))     # pod front wall is at x 33.6 at WB 59


def inline_plugs():
    return {k: box(*v) for k, v in PLUGS.items()}


# ---------------------------------------------------------------- front: crash box, lights, bulkhead
LED_X = -12.2


def crash_box():
    """MJF PA12 front crash structure: carries the lamp board and the two front magnets."""
    z0 = PCB_Z1
    half = [(-12.4, 0), (-12.4, 8.0), (-11.0, 10.6), (-8.6, 10.6), (-8.6, 0)]
    base = poly_plate(sym(half), z0, z0 + 1.4)
    posts = union_all(cyl_z(CUP_D, z0, MAG_F_BOSS, MAG_F_X, y) for y in MAG_F_Y)       # M2 thread-formed bosses
    cb = base.union(posts).union(box(-11.3, -8.6, -4.6, 4.6, z0, z0 + 2.2))              # v4.0 pad: 0.8 over the blind screw pilots
    for y in MAG_F_Y:
        cb = cb.cut(cyl_z(2.0, z0 - 1, MAG_F_BOSS + 1, MAG_F_X, y))                   # M2 (thread drawn at major Ø)
    for x, y in [(-10.0, 3.2), (-10.0, -3.2)]:                     # v4.0: blind M1.4 pilots (were clearance holes with no thread), 0.8 wall to the lamp slot
        cb = cb.cut(cyl_z(1.1, z0 - 1, z0 + 1.4, x, y))
    cb = cb.cut(box(LED_X - 0.6, LED_X + 0.85, -12.05, 12.05, z0 + 0.8, z0 + 2))           # lamp-board rabbet, board bonded on it
    # v2.9 DfAM: was a closed slot with a 0.15 front lip (unprintable) on a 0.6 floor; now an open rabbet, floor 0.8
    cb = cb.cut(brand_solid("wordmark", (-9.95, 0.0, z0 + 2.2), (0, 1, 0), (0, 0, 1), 8.2, LASER_D))        # laser-marked wordmark
    return cb


def lamp_board_front():
    """0.8 mm FR4 lamp board standing on the crash box, 2x side-view white LEDs per side,
    behind the body's headlamp lenses (y 9-15.2, z 10-12.2)."""
    return box(LED_X, LED_X + 0.8, -12.0, 12.0, PCB_Z1 + 0.8, 11.8)   # v2.9: sits on the 0.8 rabbet floor


def leds_front():
    return union_all(box(LED_X - 0.6, LED_X, s * 11.0 - 0.8, s * 11.0 + 0.8, 10.2, 11.2) for s in (1, -1))


MAG_D, MAG_T = 3.0, 1.5
# Height-adjustable magnet studs, so one chassis fits shells of different heights.
# v2.2 ATELIER (all stock): the stud is a DIN 913 M2 set screw (steel 45H, black oxide, 0.9 hex socket
# in its lower end); a DIN 934 M2 nut (A2, s 4.0 x 1.6) is run onto its top end with threadlocker and the
# N52 magnet is bonded on the nut face + screw end (the steel also holds it). No custom cup.
# The stud runs in an M2 thread formed in a PA12 boss (friction + low-strength threadlocker). 0.4 mm per turn.
# Set it with the body ON, from underneath: a 0.9 hex key through the PCB hole (front) or
# straight up under the tail plate (rear), turn until the magnet just touches the strike plate.
TAIL_Z_V35 = 6.0                        # tail plate datum (TAIL_Z below must match)
CUP_D, NUT_S, NUT_M = 4.4, 4.0, 1.6     # CUP_D: boss Ø; DIN 934 M2 nut
CUP_H = NUT_M + MAG_T                   # stud top -> magnet top
MAG_F_X, MAG_F_Y = -9.1, (6.6, -6.6)               # cup clears the lamp board at the lowest setting
MAG_R_X, MAG_R_Y = WB + 8.5, (14.0, -14.0)                   # v3.7 2 mm forward (was WB + 10.5): the GT-R shell has an inner tail-lamp wall at x 72; v3.5: rides on the pod, OUTSIDE the board (half width 12.8)
                                                             # so the stud can run down past it at any wheelbase
MAG_F_BOSS = 11.6                    # boss top = cup seat at the lowest setting
MAG_F_STUD = MAG_F_BOSS - PCB_Z0     # 8.0: at the lowest setting its end is flush with the PCB underside
# v3.5 owner: "the rear magnet mount is too high and forces the shell up". The tail plate came down 5.1
# (TAIL_Z 11.1 -> 6.0) and the studs moved outboard of the board, so a short stud runs down to z 2.5:
# magnet top 13.6-19.6 (was 18.7-26.7), now 1.1 below the front pair's 14.7-20.7.
MAG_R_BOSS = (TAIL_Z_V35 + 0.5, TAIL_Z_V35 + 4.5)            # 6.5..10.5: hangs under the tail plate (top 10.5)
MAG_R_STUD = 8.0                                             # DIN 913 M2x8: at the lowest setting its end is at z 2.5
MAG_ENGAGE = 2.0                     # minimum thread engagement (5 turns)
MAG_F_RANGE = (MAG_F_BOSS + CUP_H, MAG_F_BOSS - MAG_ENGAGE + MAG_F_STUD + CUP_H)        # 14.7 .. 20.7
MAG_R_RANGE = (MAG_R_BOSS[1] + CUP_H, MAG_R_BOSS[1] - MAG_ENGAGE + MAG_R_STUD + CUP_H)          # v3.5: 13.6 .. 19.6 (was 18.7 .. 26.7)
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
    """DIN 913 M2 set screw (thread drawn as 0.4 mm grooves, 0.9 hex socket below) + DIN 934 M2 nut on top."""
    studs, nuts = [], []
    for y in ys:
        cb = z1 - CUP_H
        st = cyl_z(2.0, cb - stud_len, cb, x, y)
        for i in range(int(stud_len / 0.4)):
            zc = cb - stud_len + 0.2 + i * 0.4
            st = st.cut(cyl_z(2.4, zc - 0.07, zc + 0.07, x, y).cut(cyl_z(1.7, zc - 1, zc + 1, x, y)))
        hexs = cq.Workplane("XY").polygon(6, 0.9 / math.cos(math.pi / 6)).extrude(0.9).translate((x, y, cb - stud_len - 0.01))
        studs.append(st.cut(hexs))
        nut = (cq.Workplane("XY").polygon(6, NUT_S / math.cos(math.pi / 6)).extrude(NUT_M)
               .translate((x, y, cb)).edges("not |Z").chamfer(0.2))
        nut = nut.cut(cyl_z(2.0, cb - 1, cb + NUT_M + 1, x, y))
        nuts.append(nut.union(cyl_z(2.0, cb, cb + NUT_M, x, y)))      # stud end inside the nut (one part for display)
    return union_all(studs), union_all(nuts)


def magnets_front():
    return union_all(cyl_z(MAG_D, MAG_F_Z1 - MAG_T, MAG_F_Z1, MAG_F_X, y) for y in MAG_F_Y)


def mag_studs_front():
    return magnet_studs(MAG_F_X, MAG_F_Y, MAG_F_Z1, MAG_F_STUD)


def _brk(b, c):
    """Edge break on the top face of a sheet part (skipped where OCC refuses)."""
    try:
        r = b.edges(">Z").chamfer(c)
        return r if all(v.isValid() for v in r.vals()) else b
    except Exception:
        return b


BRIDGE_RIB = 1.0                 # v4.0 rib height on the bridge (z 11.9..12.9)


def front_bridge():
    """v4.0: ONE CNC part (6061-T6, signal-blue hard anodise): the old 1.0 bridge plate and its two titanium
    legs in one piece. Same kingpin tops, same two screws, same feet on the plate, so nothing around it moves.
    Added: a rib along each arm to the kingpin, a cross rib, and an arch between the legs."""
    zt, z0 = KP_TOP, PCB_Z1
    zp = zt - KP_ARM_T
    b = box(-6.6, -1.1, -7.9, 7.9, zp, zt).edges("|Z").fillet(0.8)
    b = b.union(box(-5.4, -3.4, -9.6, 9.6, zp, zt))
    for s in (1, -1):
        arc = [(-0.9 * math.cos(math.radians(a)), s * (KP_Y + 0.8 * math.sin(math.radians(a)))) for a in range(0, 181, 15)]
        b = b.union(poly_plate([(-6.0, s * 7.0), (-6.0, s * 10.2), (-4.2, s * 10.2), (-1.0, s * (KP_Y - 1.0))] + arc
                               + [(1.0, s * (KP_Y - 1.3)), (-1.1, s * 7.0)], zp, zt))
        b = b.union(box(-6.0, -2.8, *sorted((s * 7.0, s * 10.2)), z0, zp + 0.1))              # leg
        rib = [(-1.9, s * 6.6), (-1.1, s * 6.6), (-1.1, s * 7.0), (0.75, s * 11.7), (0.0, s * 12.0), (-1.9, s * 7.2)]
        b = b.union(poly_plate(rib, zt - 0.1, zt + BRIDGE_RIB))
    b = b.union(box(-1.9, -1.1, -6.8, 6.8, zt - 0.1, zt + BRIDGE_RIB))                        # cross rib
    # arch between the legs: 1.1 deep at the legs, 0.3 at the centre, over the front plug and lamp wires
    arch = (cq.Workplane("YZ").moveTo(-7.1, zp - 1.1).threePointArc((0, zp - 0.25), (7.1, zp - 1.1))
            .lineTo(7.1, zp + 0.1).lineTo(-7.1, zp + 0.1).close().extrude(1.6).translate((-5.6, 0, 0)))
    b = b.union(arch)
    for s in (1, -1):
        b = b.cut(cyl_z(1.5, z0 - 1, zt + 3, -4.4, s * 8.6))
        b = b.cut(caster(cyl_z(1.0, zt - 3, zt + 2, 0.0, s * KP_Y), s))
        b = b.cut(cyl_z(2.7, zt, zt + 3, -4.4, s * 8.6))                                       # screw head seat
    return b.cut(_bridge_text(LASER_D))


def _bridge_text(d, dz=0.0):
    zt = KP_TOP + dz
    return text_solid("No. 001", (-5.55, 0.0, zt), (0, 1, 0), (0, 0, 1), 1.1, d).union(
        mark_solid((-3.2, 0.0, zt), (0, 1, 0), (0, 0, 1), 2.2, d))


def servo_clamp():
    """v4.0 MJF PA12, one piece: a strap over the servo and two slotted cheeks down to the plate, screwed from
    below. It replaces tape as the only thing holding the servo. Behind the slider's travel."""
    zs = PCB_Z1 + SERVO["h"]
    c = box(14.8, 17.6, -9.1, 9.1, zs + 0.05, zs + 0.95)
    for s in (1, -1):
        cheek = box(9.2, 17.6, *sorted((s * 8.2, s * 9.1)), PCB_Z1, zs + 0.95)
        # front edge raked: high at the strap, low at the front, like a side pod
        cheek = cheek.cut(cq.Workplane("XZ").polyline([(9.0, 9.4), (9.0, zs + 2), (14.8, zs + 2), (14.8, zs + 0.95)]).close()
                          .extrude(12, both=True))
        side = Polygon([(9.2, PCB_Z1), (17.6, PCB_Z1), (17.6, zs + 0.05), (14.2, zs + 0.05), (9.2, 9.55)]).buffer(-0.95, join_style=2)
        cheek = lattice.cut(cheek, lattice.windows(side, lattice.raked(9.6, 17.0, 6.0, 13.0, 2.75), 0.9, r=0.3), "XZ", -12, 12)      # v4.1 ribs
        x, y = SCLAMP_XY[0][0], s * SCLAMP_XY[0][1]
        foot = cyl_z(3.0, PCB_Z1, PCB_Z1 + 3.0, x, y).union(box(x - 1.5, x + 1.5, *sorted((s * 8.6, y)), PCB_Z1, PCB_Z1 + 3.0))
        c = c.union(cheek).union(foot).cut(cyl_z(1.1, PCB_Z1 - 1, PCB_Z1 + 4, x, y))      # v4.4: through, an M1.4 x 4 bottomed out
    return c


# ---------------------------------------------------------------- sliding-pillar front suspension
KP_TOP = 11.9                    # kingpin top (in the bulkhead arm); inside rim cavity (AZ + 4.8 = 12.3)
KP_ARM_T = 1.0                   # aluminium bridge plate thickness over the kingpin (stock 1.0 sheet)
KN_Z = (5.5, 9.3)                # knuckle slides on the kingpin; bottom = droop stop (0.3 above the PCB)
SEAT_Z, SEAT_R = 8.8, 0.85       # spring pocket in the knuckle top (bush top = spring seat)
# v2.2 spring: STOCK Lee Spring CID010ZL03S (stainless, OD 1.30 / wire 0.10, free 5.79 as listed),
# trimmed by the workshop to 6 coils (4 active): free ~2.3. k = G d^4/(8 D^3 Na) = 69e3*1e-4/(8*1.2^3*4)
# = 0.125 N/mm; installed 1.8 (seat 8.8 -> collar 10.6) = 0.063 N preload = the corner load (drawn ride
# height). Bump: the knuckle top hits the printed collar after BUMP mm (spring 1.05 long, 0.157 N,
# tau 537 MPa, Kw 1.12; stainless 302 wire 0.1 UTS ~2.2 GPa -> safety ~1.8 static). Rate NOT verified
# against Lee's datasheet (site not reachable here): confirm before ordering.
SPRING = dict(d=0.10, D=1.20, Na=4, L0=2.30)
BUMP = 0.60                      # v3.7 was 0.75: front tyre shoulder to the GT-R inner arch >= 0.3 over 0-25 deg steer
COLLAR_Z = (KN_Z[1] + BUMP, KP_TOP - KP_ARM_T)       # printed collar under the plate: bump stop
COLLAR_D = 3.0                   # Ø3.6 would hit the front bearing at full bump
ORING = dict(cs=0.5, OD=2.5, proud=0.2)  # stock NBR 1.5 x 0.5 bonded under the collar: met at 0.40 bump, 40 % squeeze at 0.60 (v3.7)
SPRING_Z = (SEAT_Z, COLLAR_Z[1] - 0.3)
ARM_X, ARM_Z = 6.2, 6.3          # steering arm ball, behind the axle (rear-steer)
ARM_Y = KP_Y * (1 - ARM_X / WB_NOM)  # Ackermann aimed at the nominal axle (±3.5 mm WB: <0.4 deg error)
STEER_MAX = 25.0


def kingpins():
    return union_all(caster(cyl_z(1.0, PCB_Z0 - 0.3, KP_TOP + 0.3, 0.0, s * KP_Y), s)
                     .intersect(box(-3, 3, s * KP_Y - 3, s * KP_Y + 3, PCB_Z0, KP_TOP)) for s in (1, -1))


def kingpin_bushes():
    """Stock metric brass tube OD 1.6 x 0.3 wall, cut to length, pressed in the knuckle."""
    return union_all(caster(cyl_z(1.6, KN_Z[0], SEAT_Z, 0.0, s * KP_Y).cut(cyl_z(1.02, 0, 20, 0.0, s * KP_Y)), s) for s in (1, -1))


def knuckle(side, steer=0.0):
    """MJF PA12 knuckle: kingpin bore, Ø2 steel stub axle seat, Ackermann arm.
    Rotates about the kingpin with `steer` (deg, + = left)."""
    s = side
    k = box(-1.7, 1.7, s * KP_Y - 1.7, s * KP_Y + 1.7, KN_Z[0], KN_Z[1])          # around a 1.0/1.6 brass bush; v2.9 walls 0.7 -> 0.9 (MJF)
    k = k.union(cyl_y(3.0, *sorted((s * (KP_Y + 0.8), s * (KP_Y + 1.6))), 0.0, AZ))  # stub-axle boss
    az = ARM_Z + ARM_X * math.tan(math.radians(CASTER))      # v2.7: ball set up 0.43 so the lean brings it back to ARM_Z
    arm = rod((0.0, s * KP_Y, az), (ARM_X, s * ARM_Y, az), 2.0)
    arm = arm.union(cyl_z(2.6, az - 0.8, az + 0.6, ARM_X, s * ARM_Y))
    # v3.1: eye top at az + 0.6 and the tie rod raised to az + TR_DZ, so the rod runs OVER the eye and
    # its Z-bend drops through the hole (it ran inside the eye before); hole 0.9 for the 0.8 wire
    k = k.union(arm.intersect(box(-2, ARM_X + 2, -30, 30, KN_Z[0], az + 0.6)))
    flat = box(-4, ARM_X + 4, s * KP_Y - 12, s * KP_Y + 12, KN_Z[0], 30).rotate(
        (0, s * KP_Y, KP_PIVOT_Z), (0, s * KP_Y + 1, KP_PIVOT_Z), -CASTER)          # bottom stays parallel to the PCB (droop stop)
    k = k.intersect(flat)
    k = k.cut(cyl_z(1.6, 0, 20, 0.0, s * KP_Y))                                      # bush bore
    k = k.cut(cyl_z(2 * SEAT_R, SEAT_Z, 20, 0.0, s * KP_Y))                            # spring pocket
    k = k.cut(cyl_z(1.0, 0, 20, ARM_X, s * ARM_Y))                                   # tie-rod Z-bend hole (1.0: the 4 deg caster tilts it against the wire)
    return caster(k.rotate((0, s * KP_Y, 0), (0, s * KP_Y, 1), steer), s)


def stub_axles(steer=0.0, sides=(1, -1)):
    out = []
    for s in sides:
        th, ys = axle_end(s, TRACK_F, True, 0.0); a = cyl_y(2.0, *sorted((s * (KP_Y + 0.8), ys)), 0.0, AZ).union(th)      # M1.6 end for the hexagon wheel nut
        out.append(caster(a.rotate((0, s * KP_Y, 0), (0, s * KP_Y, 1), steer), s))
    return union_all(out)


def coil(x, y, z0, z1, d_mean, wire, turns):
    """Real helical spring: a wire swept along a helix, ground-flat ends implied."""
    pitch = (z1 - z0 - wire) / turns
    path = cq.Wire.makeHelix(pitch, z1 - z0 - wire, d_mean / 2)
    prof = cq.Workplane(cq.Plane((d_mean / 2, 0, 0), (1, 0, 0), (0, 1, 0))).circle(wire / 2)
    sp = prof.sweep(cq.Workplane().add(path), isFrenet=True)
    return sp.translate((x, y, z0 + wire / 2))


def bump_collars():
    """MJF PA12 top-hat collars on the kingpins, under the bridge plate: the spring seats in
    them and the knuckle top hits their skirt after BUMP mm (replaces v2.1's brass sleeves)."""
    z0, z1 = COLLAR_Z
    out = []
    for s in (1, -1):
        zb = z0 + ORING["cs"] - ORING["proud"]                                   # v2.7: collar 0.3 shorter, O-ring under it
        c = cyl_z(COLLAR_D + 0.2, zb, z1 + 0.4, 0.0, s * KP_Y)                  # v2.9: Ø3.2 turned brass (walls 0.85)
        c = c.cut(cyl_z(1.5, zb - 1, z1 - 0.3, 0.0, s * KP_Y)).cut(cyl_z(1.05, 0, 20, 0.0, s * KP_Y))
        c = caster(c, s).intersect(box(-4, 4, s * KP_Y - 4, s * KP_Y + 4, 0, z1))             # 4 deg wedge top, flat on the plate
        out.append(c)
    return union_all(out)


def bump_orings():
    """v2.7: stock NBR O-ring 1.5 x 0.5 (OD 2.5) bonded (CA) under each collar, round the spring:
    the knuckle meets it at BUMP - proud = 0.40 and has squeezed it 0.2 (40 %) at BUMP; past that it stiffens
    fast (solid ~0.35). Replaces the hard PA12-on-PA12 hit."""
    z0 = COLLAR_Z[0]; r = (1.5 + ORING["cs"]) / 2; zc = z0 - ORING["proud"] + ORING["cs"] / 2
    return union_all(caster(cq.Workplane("XY").add(cq.Solid.makeTorus(r, ORING["cs"] / 2, cq.Vector(0, s * KP_Y, zc), cq.Vector(0, 0, 1))), s)
                     for s in (1, -1))


def springs_front():
    """Stock stainless springs over the kingpins (SPRING), drawn at the installed length (droop)."""
    z0, z1 = SPRING_Z
    return union_all(caster(coil(0.0, s * KP_Y, z0, z1, SPRING["D"], SPRING["d"], SPRING["Na"] + 2), s) for s in (1, -1))


# ---------------------------------------------------------------- linear-servo steering
SERVO = dict(x0=8.2, l=15.0, w=16.0, h=8.2)       # SPMSA2005: 16 (stroke axis, Y) x 15 x 8.2
RACK_X = ARM_X
TR_DZ = 1.0                                         # v3.1: tie rods run 1.0 over the arm/bar eyes (Z-bend down through them)
RACK_Y = 6.6                                        # rack-bar ball, each side


def servo():
    """Spektrum SPMSA2005 linear long-throw servo, drawn to its real envelope: two-shell moulded case
    (split line), slider track on top, 4 case screws, label recess, lead exit on the rear face."""
    x0, l, w, h = SERVO["x0"], SERVO["l"], SERVO["w"], SERVO["h"]
    z0 = PCB_Z1
    body = box(x0, x0 + l, -w / 2, w / 2, z0, z0 + h).edges("|X").fillet(0.6)
    slot = box(x0 + 1.5, x0 + 5.5, -w / 2 + 1.0, w / 2 - 1.0, z0 + h - 0.4, z0 + h + 0.1)
    body = body.cut(slot)
    zs = z0 + h * 0.45                                                              # case split line
    ring = box(x0 - 1, x0 + l + 1, -w / 2 - 1, w / 2 + 1, zs - 0.08, zs + 0.08).cut(
        box(x0 + 0.15, x0 + l - 0.15, -w / 2 + 0.15, w / 2 - 0.15, zs - 1, zs + 1))
    body = body.cut(ring)
    for xx in (x0 + 7.0, x0 + l - 1.2):                                             # case screws (top)
        for yy in (-w / 2 + 1.1, w / 2 - 1.1):
            body = body.cut(cyl_z(0.9, z0 + h - 0.15, z0 + h + 1, xx, yy)).cut(cyl_z(0.4, z0 + h - 0.6, z0 + h + 1, xx, yy))
    body = body.cut(box(x0 + 7.8, x0 + l - 2.2, -w / 2 + 2.2, w / 2 - 2.2, z0 + h - 0.12, z0 + h + 1))   # label recess
    body = body.cut(box(x0 + l - 0.6, x0 + l + 1, -1.6, 1.6, z0 + 1.0, z0 + 2.4))    # lead exit grommet pocket
    return body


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
    bar = box(RACK_X - 1.2, RACK_X + 1.2, -RACK_Y - 1.2, RACK_Y + 1.2, ARM_Z - 0.6, ARM_Z + 0.6)   # v2.9: 1.4 -> 2.4 wide, wall round the Ø0.8 rod holes 0.3 -> 0.8
    b = top.union(drop).union(bar)
    for s in (1, -1):
        b = b.cut(cyl_z(0.9, 0, 30, RACK_X, s * RACK_Y))                              # v3.1: 0.9 for the 0.8 wire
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
BATT = dict(x0=23.3, l=31.7, y0=-4.8, w=19.9, h=7.6)   # 1S 702030 RC cell, 31.7 x 19.9 x 6.9, lengthwise, left
DECK_Z = PCB_Z1 + 0.4 + BATT["h"] + 0.4                # 12.9: deck over the cell
DECK_T = 0.9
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
SPINE = dict(x0=56.2, x1=57.2, y0=10.5, y1=13.5, z1=22.4)   # v3.5: raked fin, top 25.0 -> 22.4   # v2.9: 2.4 -> 3.0 wide, walls beside the Ø1.25 coax groove 0.58 -> 0.88
LEGS = [(22.0, 15.2), (24.6, -6.4), (56.5, 11.6), (56.5, -2.6)]   # rear legs clear the axle at WB 59; v2.9: x 56.2 -> 56.5 so the Ø2.8 legs keep 0.1 off the battery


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


SIDE = dict(x0=17.8, x1=51.4, y0=17.2, y1=18.0, z0=4.7)     # v4.0 side box: 0.9 inside the shell's sill


def side_box():
    """v4.0: slotted wall hung from the cockpit deck along the left sill, part of the cockpit print. Between it and
    the cell is the harness channel (1.3-2 mm wide, open at the bottom end over the plate edge): all the wires that
    drop from the XIAO run inside it. It also guards the cell's long side in a side hit."""
    s, zd = SIDE, DECK_Z
    zt = zd + DECK_T
    # side view: raked ends, like a side pod
    w = (cq.Workplane("XZ").polyline([(s["x0"] + 3.4, s["z0"]), (s["x1"] - 1.6, s["z0"]), (s["x1"], s["z0"] + 2.6), (s["x1"], zt), (s["x0"], zt),
                                      (s["x0"], zt - 2.4)]).close().extrude(-(s["y1"] - s["y0"])).translate((0, s["y0"], 0)))
    for k in range(9):
        x = 22.8 + k * 2.9
        w = w.cut(cq.Workplane("XZ").polyline([(x, 5.6), (x + 2.0, 5.6), (x + 4.08, 12.1), (x + 2.08, 12.1)]).close().extrude(-30))      # v4.1: 0.9 ribs
    rail = box(20.8, s["x1"], 15.5, s["y1"], zd, zt).cut(box(32.4, 50.2, 15.3, 17.0, zd - 1, zt + 1))
    return w.union(rail).union(side_box_right())


def side_box_right():
    """v4.0: the same slotted wall on the right, standing on the driver's ledge: it covers the driver board and the
    pod plug. Open at the top and slotted, so the driver keeps its air; ends ahead of the pod at WB 59."""
    z0 = PCB_Z1
    floor = box(23.4, 33.0, -17.0, DRV["yb"] - 0.3, z0, z0 + 0.8)
    w = (cq.Workplane("XZ").polyline([(20.6, 4.7), (33.0, 4.7), (33.0, 17.4), (29.0, 17.4), (18.0, 13.8), (18.0, 11.4)]).close()
         .extrude(0.8).translate((0, -16.5, 0)))
    for k in range(4):
        x = 20.7 + k * 2.7
        w = w.cut(cq.Workplane("XZ").polyline([(x, 6.6), (x + 1.8, 6.6), (x + 3.4, 11.6), (x + 1.6, 11.6)]).close().extrude(30))
    return floor.union(w)


def cockpit_module():
    """MJF PA12, one part: four legs screwed to the PCB, a deck that traps the cell (no
    straps), the XIAO cradle, the camera cradle and the antenna spine."""
    z0, zd = PCB_Z1, DECK_Z
    legs = [cyl_z(2.8, z0, zd + DECK_T, x, y) for x, y in LEGS]          # v2.9: Ø2.2 -> 2.8, wall round the Ø1.1 pilot 0.55 -> 0.85
    deck_pts = [(23.4, -7.6), (23.4, 8.6), (20.8, 8.6), (20.8, 16.0), (53.6, 16.0), (54.6, 15.0),
                (57.6, 15.0), (57.6, -3.8), (33.0, -3.8), (32.0, -7.6)]       # clears the motor lip at WB 59
    deck = poly_plate(deck_pts, zd, zd + DECK_T)
    deck = deck.cut(box(32.4, 50.2, 15.3, 17, zd - 1, zd + 2))                     # v3.3 harness notch: 8 wires to the sill pads
    xi = XIAO
    y0, y1 = xi["yc"] - xi["w"] / 2, xi["yc"] + xi["w"] / 2
    cradle = box(xi["x0"] - 0.95, xi["x0"] + xi["l"] + 0.4, y0 - 0.95, y1 + 0.95, zd, zd + DECK_T + 1.6)   # v2.9: walls 0.75 -> 0.9
    cradle = cradle.cut(box(xi["x0"] - 0.05, xi["x0"] + xi["l"] + 0.5, y0 - 0.05, y1 + 0.05, zd + DECK_T, zd + 5))
    c = CAM
    cz0 = c["zc"] - c["s"] / 2
    cheeks = union_all(box(c["x0"] + 0.6, c["x0"] + c["d"] + 0.4, *sorted((sg * (c["s"] / 2 + 0.05), sg * (c["s"] / 2 + 0.9))),
                           zd, cz0 + c["s"] - 1.2) for sg in (1, -1))
    shelf = box(c["x0"] + 0.6, c["x0"] + c["d"] + 0.4, -c["s"] / 2 - 0.9, c["s"] / 2 + 0.9, zd, cz0)
    # v4.1: truss tower. Until v4.0 the "window" here was a sealed cavity (no opening at all): MJF powder would have stayed inside
    shelf = shelf.cut(box(c["x0"] + 1.6, c["x0"] + c["d"] - 0.6, -4.15, 4.15, zd + DECK_T + 0.8, cz0 - 1.6))
    # v2.6: the cradle's top (seat + cheeks) is pitched with the camera; the pedestal below stays square to the deck
    seat = cam_tilt(cheeks.union(box(c["x0"] + 0.6, c["x0"] + c["d"] + 0.4, -c["s"] / 2 - 0.9, c["s"] / 2 + 0.9, cz0 - 1.4, cz0)))
    seat = seat.intersect(box(c["x0"] - 2, c["x0"] + c["d"] + 0.4, -10, 10, cz0 - 2.2, 40))
    cheeks = seat.union(box(c["x0"] + 0.6, c["x0"] + c["d"] + 0.4, -c["s"] / 2 - 0.9, c["s"] / 2 + 0.9, zd, cz0 - 1.0))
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
    spine = spine.cut(_path([(55.0, 12.0, ANT_PTS[0][2])] + ANT_PTS[:2], 1.25))   # coax + element groove
    # v3.8 driver cradle: a 0.8 backing wall off the front-right leg + a 0.8 ledge; the Pololu carrier sits
    # on the ledge and is bonded to the wall with 0.6 VHB (3M 4910 class). Wall stops at x 23.4: the servo is ahead.
    dz0 = DRV["z0"]
    dcr = union_all([box(23.4, DRV["x1"], -8.4, -7.6, z0, dz0 + DRV["h"] - 0.5),          # 0.8 = the MJF minimum wall
                     box(23.4, DRV["x1"], DRV["yb"] - 0.4, -7.8, z0, dz0)])
    cm = union_all(legs + [deck, cradle, cheeks, shelf, spine, dcr, side_box()])
    for i, (x, y) in enumerate(LEGS):                       # v4.4: leg 4 has no top screw (it held nothing, 13 mm from the antenna)
        cm = cm.cut(cyl_z(1.1, z0 - 1, zd + (0 if i == 3 else 3), x, y))
    cm = cm.cut(brand_solid("wordmark", (sp["x1"], (sp["y0"] + sp["y1"]) / 2, 21.4), (0, 0, 1), (1, 0, 0), 9.0, 0.2))
    return cm


LID_Z = (DECK_Z + DECK_T, 18.7)              # v4.0 harness lid: seat on the deck, top
LID_T = 0.8


def harness_lid():
    """v4.0 MJF PA12: one lid over the wires that cross the deck from the XIAO to the driver and the front.
    Held by the two front cockpit screws (no new fastener): undo them and the whole harness is open. Open to the right (driver
    wires), at the rear (into the cockpit cover) and at the front left (servo and lamp wires go down to the plate)."""
    z0, z1 = LID_Z
    zt = z1 - LID_T
    top = [(21.0, -4.9), (27.0, -4.9), (27.0, 5.4), (33.2, 5.4), (33.2, 16.2), (23.4, 16.2), (23.4, 13.7), (21.0, 13.7)]
    b = poly_plate(top, zt, z1)
    nose = [(18.3, z0 + 0.2), (18.3, z1 - 2.4), (20.7, z1), (21.8, z1), (21.8, zt), (21.03, zt), (19.1, z1 - 2.73), (19.1, z0 + 0.2)]    # raked front, 0.8
    n = cq.Workplane("XZ").polyline(nose).close().extrude(-18.6).translate((0, -4.9, 0))
    b = b.union(n.cut(box(18, 19.6, 10.4, 14, z0 - 1, z1 - 2.0)))                        # opening: servo + lamp wires
    b = b.union(box(23.9, 31.9, 15.4, 16.2, z0, z1))                                   # left wall; the XIAO drops pass behind it
    b = b.union(box(23.4, 24.2, 13.7, 16.2, z0, z1))                                   # corner
    b = b.union(box(20.6, 23.9, 13.7, 16.7, z0, z0 + LID_T))                           # ear, left leg screw
    b = b.union(box(24.6, 27.0, -4.9, -4.1, z0, z1)).union(box(23.1, 27.0, -7.5, -4.1, z0, z0 + LID_T))      # post + ear, right leg screw
    for x, y in LEGS[:2]:
        b = b.cut(cyl_z(1.5, z0 - 1, z0 + 2, x, y)).cut(cyl_z(2.7, z0 + LID_T, z1 + 1, x, y))
    return b


def deck_badge_mark():
    return brand_solid("wordmark", (28.3, 10.8, LID_Z[1] + 0.5 - LASER_D + 0.02), (0, -1, 0), (0, 0, 1), 6.4, 0.02)


def deck_badge():
    """6061 aluminium 0.5 mm from stock sheet, brushed, bonded on the cell deck: the VEXAR wordmark,
    engraved by hand at assembly (the drawn cut is the engraving guide)."""
    z0 = LID_Z[1]                                 # v4.0: on the harness lid (was on the deck, where the lid now hides it)
    b = _brk(box(24.3, 32.3, 6.4, 15.2, z0, z0 + 0.5).edges("|Z").fillet(1.2), 0.1)
    return b.cut(brand_solid("wordmark", (28.3, 10.8, z0 + 0.5), (0, -1, 0), (0, 0, 1), 6.4, LASER_D))   # v3.3: the emblem is on the cover


# ---------------------------------------------------------------- v3.3 Atelier: cockpit cover (luxury meets sport)
COVER = dict(x0=33.4, x1=55.0, y0=-4.25, y1=15.45, z0=16.1, z1=23.8, t=0.8, r=1.5)   # on the cradle walls (top 16.1); 0.65 air over the USB-C
COVER_EMBLEM = (39.8, 5.6, 9.0)         # x, y, width: the chassis' one hero mark, the Apex V (brand v2)
COVER_FILL = 0.15                       # enamel paint fill, leaves 0.1 recess (emblem 0.25 deep, coachline 0.25 deep)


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
    out = out.intersect(box(c["x0"] + 0.6, c["x1"] - 0.6, -40, 40, 0, 40))      # v4.1: the R1.5 thinned the open rims to 0.4; the thin 0.6 is gone
    tt = c["t"] + 0.25                                      # top 1.05: keeps 0.8 under the 0.25 deboss (DfAM rule)
    inn = box(c["x0"] - 1, c["x1"] + 1, c["y0"] + c["t"], c["y1"] - c["t"], c["z0"] - 1, c["z1"] - tt).edges("|X and >Z").fillet(0.4)   # 0.4: keeps 0.8 through the R1.5 crown corner
    if COVER_LEAN:
        out, inn = out.cut(_lean(0.07)), inn.cut(_lean(0.88))      # 0.07 further in: 0.3 mm air to the shell's side-window wall; wall 0.81
    cv = out.cut(inn)
    cv = cv.cut(box(c["x0"] - 2, 50.2, c["y1"] - 2, c["y1"] + 1, c["z0"] - 1, 19.6).edges("|Y").fillet(0.5))   # wiring window, left wall; v4.1 open to the front (a 0.4 post stood there, under the print minimum)
    # v3.8: the driver's VCC lead leaves the XIAO 3V3 pin (right row, pin 12, x 46.45) under the right wall
    cv = cv.cut(box(45.4, 47.5, c["y0"] - 1, c["y0"] + c["t"] + 0.3, c["z0"] - 1, 19.4).edges("|Y").fillet(0.4))
    # v4.1: the louvres became chevron ribs, light_cover()
    for y in (12.4, -1.2):                                                            # BOOT / RESET pin holes
        cv = cv.cut(cyl_z(1.0, c["z1"] - 2, c["z1"] + 1, 50.2, y))
    ex, ey, ew = COVER_EMBLEM
    cv = cv.cut(brand_solid("emblem", (ex, ey, c["z1"]), (0, -1, 0), (0, 0, 1), ew, 0.25))
    cv = cv.cut(_coachline(c["z1"], 0.25))
    fz = c["z1"] - 0.1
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
BRG_Y = (14.0, 16.5)             # MR52 seats, inside the wheels (track 37)
REAR_LED_X = WB + REAR_OH
REAR_LED_Z = TAIL_Z + 5.6        # v3.5: 11.6 (was 16.7), near the front LEDs' 10.7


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
    shaft = cyl_x(1.0, MOTOR_X1, WB + 2.6, MOTOR_Y, MOTOR_Z)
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
    """Ø1 steel ball behind the worm end: takes the worm thrust off the motor's bushings."""
    return sphere((WB + 3.1, MOTOR_Y, MOTOR_Z), 1.0)


def rear_axle():
    (tl, yl), (tr, yr) = axle_end(1, TRACK_R, False, WB), axle_end(-1, TRACK_R, False, WB); a = cyl_y(2.0, yr, yl, WB, AZ).union(tl).union(tr)      # M1.6 both ends
    flat = box(WB - 2, WB + 2, MOTOR_Y - 2.5, MOTOR_Y + 1.5, AZ + 0.7, AZ + 2).rotate((WB, 0, AZ), (WB, 1, AZ), WHEEL_PHASE)
    return a.cut(flat)                                                                  # D-flat under the wheel


def bearings_rear():
    return union_all(cyl_y(5.0, *sorted((s * BRG_Y[0], s * (BRG_Y[0] + 2.5))), WB, AZ).cut(cyl_y(2.0, -30, 30, WB, AZ))
                     for s in (1, -1))


def rear_hubs():
    """Stock brass M2 hex standoffs (s 4.0), drilled Ø2.0 on the drill press, bonded on the axle
    (retaining compound) over the D-flat: they drive the rims' hex bores."""
    out = []
    for s in (1, -1):
        y0, y1 = sorted((s * (BRG_Y[1] + 0.1), s * (TRACK_R / 2 + HUB_END)))   # v3: into the rim's hex bore (was +0.6: never reached the rim)
        hx = (cq.Workplane("XZ").polygon(6, 4.0 / math.cos(math.pi / 6)).extrude(-(y1 - y0))
              .translate((WB, y0, AZ)))
        out.append(hx.cut(cyl_y(2.0, -30, 30, WB, AZ)))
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
    tube = cyl_x(10.8, MOTOR_X0 - 0.4, MOTOR_X1, MOTOR_Y, MOTOR_Z).cut(
        cyl_x(8.55, MOTOR_X0 - 1, MOTOR_X1 + 1, MOTOR_Y, MOTOR_Z))
    tube = tube.cut(box(MOTOR_X0 + 1.0, WB - 3.8, MOTOR_Y - 3.0, MOTOR_Y + 3.0, MOTOR_Z + 2.0, MOTOR_Z + 6))
    # side window to the cell. v2.9 DfAM: a planar slice at dy 3.6 crossed the bore and left a 0.6 rail and knife
    # edges; now a 4.3 tall radial window over the whole can, with >= 0.85 lands above and below it.
    tube = tube.cut(box(MOTOR_X0 - 0.4, MOTOR_X1 + 0.1, MOTOR_Y + 3.0, MOTOR_Y + 6, MOTOR_Z - 2.3, MOTOR_Z + 2.0))
    lip = cyl_x(10.2, MOTOR_X0 - 1.2, MOTOR_X0 - 0.4, MOTOR_Y, MOTOR_Z).cut(cyl_x(4.6, MOTOR_X0 - 2, MOTOR_X0, MOTOR_Y, MOTOR_Z))
    lip = lip.cut(box(MOTOR_X0 - 2, MOTOR_X0, MOTOR_Y - 3.0, MOTOR_Y + 3.0, MOTOR_Z + 0.6, MOTOR_Z + 6))   # lead exit
    tube = tube.union(lip)
    # v2.9 DfAM: back wall 0.3 -> 1.2 (it carries the worm thrust ball; the worm is self-locking, so a
    # rear hit loads it), cell-side wall 0.4 -> 0.8 (MJF minimum).
    well = box(WB - 4.3, WB + 3.9, MOTOR_Y - 3.4, MOTOR_Y + 3.4, AZ - 4.4, MOTOR_Z + 4.3)   # v2.9: floor 0.5 -> 0.8
    well = well.union(box(WB + 3.9, WB + 4.8, MOTOR_Y - 3.4, MOTOR_Y + 3.4, AZ - 4.1, TAIL_Z + 3.3))  # thick back wall, under the tail badge
    well = well.union(box(WB + 3.9, WB + 4.8, MOTOR_Y - 3.4, MOTOR_Y + 3.4, TAIL_Z + 5.05, 15.6))   # v4.4: v3.5 lowered the tail and left 0.3 behind the thrust ball: 1.2 again, over the badge
    zb0 = PCB_Z1 + 0.6                                                     # rubber grommet under each boss
    beam = box(WB + 1.9, WB + 3.9, -13.4, 13.4, zb0, MOTOR_Z + 1.4)
    cheeks = []
    for s in (1, -1):
        ys = sorted((s * 13.1, s * BRG_Y[1]))                               # v2.9: bearing shoulder 0.45 -> 0.85
        disc = cyl_y(6.8, *ys, WB, AZ)                                      # 0.9 wall round the MR52, inside the rim
        web = box(WB, WB + 3.9, *ys, zb0, AZ + 2.2)
        cheeks.append(disc.union(web))
        ys2 = sorted((s * 8.0, s * 13.7))
        cheeks.append(box(WB + 1.9, WB + 3.9, *ys2, zb0, AZ + 2.2))
    tail = box(WB + 1.9, REAR_LED_X + 0.2, -13.0, 13.0, TAIL_Z + 3.3, TAIL_Z + 4.5)
    tail = tail.cut(box(WB + 6.0, REAR_LED_X - 2.0, -9.2, 9.2, TAIL_Z + 3.0, TAIL_Z + 5.0).edges("|Z").fillet(1.0))
    pillar = box(WB + 1.9, WB + 3.9, -6.0, 6.0, min(MOTOR_Z + 1.4, TAIL_Z + 3.3), max(MOTOR_Z + 1.4, TAIL_Z + 3.4))
    posts = union_all(cyl_z(CUP_D, MAG_R_BOSS[0], MAG_R_BOSS[1], MAG_R_X, y) for y in MAG_R_Y)
    posts = posts.union(union_all(box(MAG_R_X - CUP_D / 2, MAG_R_X + CUP_D / 2, *sorted((s * 12.0, s * 14.0)),
                                      TAIL_Z + 3.3, TAIL_Z + 4.5) for s in (1, -1)))   # v3.5 ears: plate -> outboard bosses
    xf, yf = POD_MOUNTS[0]
    mounts = [box(xf - 1.4, xf + 1.4, yf - 1.4, yf + 1.4, zb0, MOTOR_Z - 4.0)]       # boss under the can
    mounts += [box(x - 1.2, x + 1.2, y - 1.2, y + 1.2, zb0, zb0 + 1.0) for x, y in POD_MOUNTS[1:]]  # under the beam
    h = union_all([tube, well, beam, tail, pillar, posts] + cheeks + mounts)
    h = h.cut(cyl_x(8.55, MOTOR_X0 - 0.4, MOTOR_X1 + 0.1, MOTOR_Y, MOTOR_Z))               # can bore
    h = h.cut(cyl_x(8.55, MOTOR_X0 - 0.4, MOTOR_X1 + 0.1, MOTOR_Y, MOTOR_Z - SHIM))        # shim pocket
    h = h.cut(box(WB - 3.5, WB + 3.6, MOTOR_Y - 2.6, MOTOR_Y + 2.6, AZ - 3.6, AZ + 3.4))      # gear well (wheel: 0.21 clear)
    h = h.cut(box(WB - 3.1, WB + 3.6, MOTOR_Y - 2.6, MOTOR_Y + 2.6, AZ + 3.4, MOTOR_Z + 4.4))  # worm well; v4.4 6.7 long (was 6.5: the Ø6.6 wheel did not pass); front wall 1.0
    h = h.cut(cyl_x(3.6, MOTOR_X1 - 0.5, WB + 2.4, MOTOR_Y, MOTOR_Z))                      # shaft / worm tunnel
    h = h.cut(box(MOTOR_X1 - 0.5, WB - 2.9, MOTOR_Y - 1.8, MOTOR_Y + 1.8, MOTOR_Z, MOTOR_Z + 5))  # open from above (to the worm well)
    h = h.cut(cyl_x(1.05, WB + 2.4, WB + 3.6, MOTOR_Y, MOTOR_Z))                           # thrust-ball pocket
    h = h.cut(cyl_y(2.4, -30, 30, WB, AZ))                                                 # axle bore
    for s in (1, -1):                                                                      # MR52 seats
        h = h.cut(cyl_y(5.02, *sorted((s * (BRG_Y[0] - 0.05), s * (BRG_Y[0] + 2.55))), WB, AZ))
    for x, y in POD_MOUNTS:
        h = h.cut(cyl_z(1.1, 0, zb0 + 2.6, x, y))  # M1.4 thread-forming, from below; drill Ø1.15 after print (MJF min hole 1.5)
    h = h.cut(box(MOTOR_X0 - 2, MOTOR_X1, -4.95, 0, MOTOR_Z - 6, MOTOR_Z + 6))             # flat face toward the cell
    h = h.cut(box(MOTOR_X1 - 6.0, WB + 2.0, MOTOR_Y - 3.5, MOTOR_Y + 3.0, MOTOR_Z + 4.3, MOTOR_Z + 7))  # v2.9: seat for the worm cover over the Ø10.8 tube
    h = h.union(box(WB + 3.6, WB + 4.8, MOTOR_Y - 3.4, MOTOR_Y + 3.4, 15.5, MOTOR_Z + 4.3))  # back wall over the worm, 1.2; v4.4: outside the well (it reached in to WB + 3.0 and the worm wheel could not pass)
    h = h.cut(box(MOTOR_X0 + 0.6, MOTOR_X1, MOTOR_Y - 3.5, MOTOR_Y + 3.5, CAGE_Z, CAGE_Z + 3))        # v4.0 flat seat for the motor cage
    for (x, y), zb in zip(CAGE_XY, (10.0, 12.6)):                                       # v4.0 cage screw bosses
        bs = cyl_z(2.9, zb, CAGE_Z, x, y)
        inner = box(x - 1.45, x + 1.45, y, MOTOR_Y - 4.6, zb, CAGE_Z - 1.6) if y < MOTOR_Y - 4 else box(WB + 3.8, x, y - 1.45, y + 1.45, zb, CAGE_Z)
        h = h.union(bs.union(inner)).cut(cyl_z(1.1, CAGE_Z - 3.2, CAGE_Z + 1, x, y))
    for y in MAG_R_Y:
        h = h.cut(cyl_z(2.0, MAG_R_BOSS[0] - 1, MAG_R_BOSS[1] + 1, MAG_R_X, y))
    return h


def tail_badge():
    """v3.3: black zirconia ceramic 0.5 mm (was 6061): the antenna element runs 5.0 mm above it, inside the
    15 mm metal keep-out. Laser-cut and laser-marked, bonded on the tail plate: AEQUITAS. Clears the worm
    cover and the rear lamp board."""
    z0 = TAIL_Z + 4.5
    b = box(WB + 4.1, REAR_LED_X - 0.1, -12.6, 12.6, z0, z0 + 0.5).edges("|Z").fillet(0.6)
    b = b.cut(box(WB + 6.0, REAR_LED_X - 2.0, -9.2, 9.2, z0 - 1, z0 + 1).edges("|Z").fillet(1.0))
    for y in MAG_R_Y:
        b = b.cut(cyl_z(5.0, z0 - 1, z0 + 1, MAG_R_X, y))
    b = _brk(b, 0.1)
    return b.cut(text_solid("AEQUITAS", (REAR_LED_X - 1.0, 0.0, z0 + 0.5), (0, 1, 0), (0, 0, 1), 0.95, LASER_D))


def tail_badge_mark():
    """v3.3: the laser mark on black zirconia reads light grey; drawn as a 0.02 film on the engraving floor."""
    z0 = TAIL_Z + 4.5
    return text_solid("AEQUITAS", (REAR_LED_X - 1.0, 0.0, z0 + 0.5 - LASER_D + 0.02), (0, 1, 0), (0, 0, 1), 0.95, 0.02)


CAGE_Z = MOTOR_Z + 4.3                           # 16.3: seat on the pod
CAGE_XY = [(WB - 15.5, MOTOR_Y - 6.0), (WB + 5.0, MOTOR_Y)]            # 2x DIN 912 M1.4 into the pod
PAD_R = 4.65                                     # bore over the can (r 4.25): 0.4 gap, filled by a 0.5 thermal pad


def motor_cage():
    """v4.0: ONE CNC part (6061-T6, signal-blue hard anodise): worm cover + motor hold-down + finned heat sink.
    Until v3.9 a 0.8 sheet cover with a tongue held the motor, with no screws drawn. Now two M1.4 screws clamp it
    to the pod and a 0.5 thermal pad presses on the can, so the pad also takes the shim range (0-0.3).
    The part floats electrically (anodised, on PA12). It keeps >= 15 mm from the antenna element."""
    z = CAGE_Z
    xa, xb = MOTOR_X0 + 2.1, MOTOR_X1 - 0.1
    b = box(xa, xb, MOTOR_Y - 3.3, MOTOR_Y + 3.3, z, z + 1.1).edges("|Z and <X").fillet(1.0)
    b = b.union(box(xa + 0.2, xb, MOTOR_Y - 2.8, MOTOR_Y + 2.8, z - 1.2, z + 0.1))                # saddle into the tube slot
    b = b.cut(cyl_x(2 * PAD_R, xa - 1, xb + 1, MOTOR_Y, MOTOR_Z))
    b = b.union(box(xb - 0.1, WB + 1.9, MOTOR_Y - 3.3, MOTOR_Y + 3.0, z, z + 0.9))                 # worm cover
    b = b.union(box(WB + 1.8, WB + 5.0, MOTOR_Y - 1.5, MOTOR_Y + 1.5, z, z + 0.9))
    for (x, y) in CAGE_XY:
        b = b.union(cyl_z(3.0, z, z + 0.9, x, y))
    x, y = CAGE_XY[0]
    b = b.union(poly_plate([(x - 1.5, y), (x + 1.5, y), (x + 3.4, MOTOR_Y - 3.0), (x - 3.4, MOTOR_Y - 3.0)], z, z + 0.9))    # ear web
    for dy, h in ((-2.75, 2.3), (-0.92, 2.9), (0.92, 2.9), (2.75, 2.3)):                          # 4 fins 0.8, 1.03 gaps (1.0 end mill)
        f = box(xa + 0.6, xb - 0.5, MOTOR_Y + dy - 0.4, MOTOR_Y + dy + 0.4, z + 1.0, z + 1.1 + h)
        b = b.union(f)
    ramp = cq.Workplane("XZ").polyline([(xa - 0.1, z + 1.1), (xa - 0.1, z + 5), (xa + 3.4, z + 5), (xa + 0.9, z + 1.1)]).close().extrude(40, both=True)
    ramp2 = cq.Workplane("XZ").polyline([(xb - 0.6, z + 1.1), (xb - 2.4, z + 5), (xb + 0.1, z + 5), (xb + 0.1, z + 1.1)]).close().extrude(40, both=True)
    b = b.cut(ramp).cut(ramp2)
    for k in range(1, 4):                                                                        # cross cuts
        xc = xa + 0.6 + k * (xb - xa - 0.8) / 4
        b = b.cut(box(xc - 0.5, xc + 0.5, MOTOR_Y - 5, MOTOR_Y + 5, z + 1.1, z + 6))
    for (x, y) in CAGE_XY:
        b = b.cut(cyl_z(1.5, z - 1, z + 2, x, y))
    return b.cut(_cage_text(LASER_D))


def _cage_text(d, dz=0.0):
    return text_solid("S-43", (WB - 1.1, MOTOR_Y - 0.2, CAGE_Z + 0.9 + dz), (0, 1, 0), (0, 0, 1), 1.5, d)


def thermal_pad():
    return (cyl_x(2 * PAD_R - 0.02, MOTOR_X0 + 3.4, MOTOR_X1 - 0.9, MOTOR_Y, MOTOR_Z).cut(cyl_x(8.52, MOTOR_X0, MOTOR_X1 + 1, MOTOR_Y, MOTOR_Z))
            .intersect(box(0, 99, MOTOR_Y - 2.6, MOTOR_Y + 2.6, MOTOR_Z, MOTOR_Z + 9)))


def cage_screws():
    out = []
    for x, y in CAGE_XY:
        z = CAGE_Z + 0.9
        h = cyl_z(2.5, z, z + 1.4, x, y).faces(">Z").edges().fillet(0.2)
        h = h.cut(cq.Workplane("XY").polygon(6, 1.3 / math.cos(math.pi / 6)).extrude(0.8).translate((x, y, z + 0.61)))
        out.append(h.union(cyl_z(1.05, CAGE_Z - 2.6, z + 0.1, x, y)))
    return union_all(out)


def pod_grommets():
    """Ø2.8 x 0.6 silicone grommets + M1.4 shoulder screws: the pod floats on these."""
    out = []
    for x, y in POD_MOUNTS:
        out.append(cyl_z(2.8, PCB_Z1, PCB_Z1 + 0.6, x, y).cut(cyl_z(1.5, 0, 10, x, y)))
    return union_all(out)


def lamp_board_rear():
    return box(REAR_LED_X, REAR_LED_X + 0.8, -12.4, 12.4, TAIL_Z + 4.5, TAIL_Z + 6.9)   # v3.5: 2.4 tall on the lower plate


def leds_rear():
    return union_all(box(REAR_LED_X + 0.8, REAR_LED_X + 1.4, s * 11.6 - 0.8, s * 11.6 + 0.8, REAR_LED_Z - 0.5, REAR_LED_Z + 0.5)
                     for s in (1, -1))


def magnets_rear():
    return union_all(cyl_z(MAG_D, MAG_R_Z1 - MAG_T, MAG_R_Z1, MAG_R_X, y) for y in MAG_R_Y)


def mag_studs_rear():
    return magnet_studs(MAG_R_X, MAG_R_Y, MAG_R_Z1, MAG_R_STUD)


# ---------------------------------------------------------------- wheels
def brand_cap_letters(x, yc, side):
    """Same envelopes as v1: Ø2.8 cap (signal-blue anodised, the V cut to bare metal) and raised sidewall wordmarks."""
    w, d = TYRE_W, v1.P["tyre_d"]
    y0, y1 = yc - w / 2, yc + w / 2
    cy = sorted((y1 - 0.6, y1 + 0.4)) if side > 0 else sorted((y0 - 0.4, y0 + 0.6))
    cap = cyl_y(2.8, *cy, x, AZ).cut(cyl_y(1.0, y0 - 2, y1 + 2, x, AZ))
    yf = y1 + 0.4 if side > 0 else y0 - 0.4
    cap = cap.cut(brand_solid("emblem_v", (x, yf, AZ + 0.55), (-side, 0, 0), (0, side, 0), 2.3, 0.3))   # v2.9: 0.3 deep (SLA minimum), paint-filled
    yt = y1 if side > 0 else y0
    r_txt = d / 2 - 1.05
    letters = brand_solid("wordmark", (x, yt, AZ + r_txt), (-side, 0, 0), (0, side, 0), 5.2, -0.08).union(
        text_solid("PERFORMANCE", (x, yt, AZ - r_txt), (side, 0, 0), (0, side, 0), 0.62, -0.08))
    return cap, letters


# ---------------------------------------------------------------- v3: centre-lock wheel interface (retail swap)
# Owner 2026-12-24: a plain thin hexagon nut in place of the big two-pin cap nut. Stock M1.6 thin nut, ISO 4035 / DIN 439-B (3.2 across flats, 1.0 thick,
# chamfered both sides), the same part on all four wheels. The Ø2 axle is turned down to M1.6x0.35 at the end; the step stops 0.1 short of the clamping face, so the
# nut clamps the bearing's inner race (front) or the rim web (rear), not the step. The chamfered nut face (Ø~2.9) clears the bearing's outer race.
WNUT_S, WNUT_M, WNUT_CH, WNUT_THREAD = 3.2, 1.0, 0.18, 1.6
NUT_TIP = 0.15                   # the axle end shows this much past the nut: full thread engagement, 1.0 mm = 2.9 turns
NUT_POCKET = 4.1                 # clear of the nut's corners (3.7)
HUB_END = 1.6                    # rear hex hub end beyond the wheel centre plane (rim hex bore 0.75..1.6)


def nut_seat(yc, side, front):
    """Wheel-centre plane offset of the nut's clamping face."""
    return yc + side * (1.8 if front else HUB_END + 0.45)     # rear: on the rim's 0.45 Ti clamp web over the hex bore


def wheel_nut(x, yc, side, front):
    y0 = nut_seat(yc, side, front); r, c = WNUT_S / 2 / math.cos(math.pi / 6), WNUT_CH
    n = cq.Workplane("XZ").polygon(6, 2 * r).extrude(-WNUT_M)                                  # along +y from 0
    cone = cq.Workplane("XY").polyline([(0, 0), (WNUT_S / 2 - .1, 0), (r + .05, c + .05), (r + .05, WNUT_M - c - .05), (WNUT_S / 2 - .1, WNUT_M), (0, WNUT_M)]).close().revolve(360, (0, 0, 0), (0, 1, 0))
    n = n.intersect(cone).cut(cq.Workplane("XZ").circle(WNUT_THREAD / 2 - .02).extrude(-WNUT_M))
    return n.translate((x, y0 if side > 0 else y0 - WNUT_M, AZ))


def axle_end(s, track, front, x):
    """The Ø2 axle's outer end: M1.6 from 0.1 under the nut's clamping face."""
    y = nut_seat(s * track / 2, s, front)
    return cyl_y(WNUT_THREAD - .06, *sorted((y - s * 0.3, y + s * (WNUT_M + NUT_TIP))), x, AZ), y - s * 0.1


def wheels(steer=0.0):
    """Reuse the v1 rally wheel; front rims get Ø5 MR52 seats (bearing in the wheel)."""
    out = []
    for side, s in ((1, "L"), (-1, "R")):
        for pos, x, tr in (("front", 0.0, TRACK_F), ("rear", WB, TRACK_R)):
            r, t, c, l = v1.wheel(TYRE_W, x, side * tr / 2, side)
            _, l = brand_cap_letters(x, side * tr / 2, side)
            yc = side * tr / 2
            c = wheel_nut(x, yc, side, pos == "front")
            # v3.1 hub tube: the v1 face held the bore only over its 1.4 face depth, so the inboard 682
            # had no seat and the hex engaged ~1.5 mm. The tube carries both bearings / the full hex.
            ti = 1.45 if pos == "front" else 1.9
            r = r.union(cyl_y(6.0, *sorted((yc - side * ti, yc + side * 1.0)), x, AZ))
            r = r.cut(cyl_y(NUT_POCKET, *sorted((nut_seat(yc, side, pos == "front"), yc + side * 4)), x, AZ))  # nut pocket
            if pos == "rear":                                                              # hex bore on the brass hub (s 4.0 + 0.05)
                hx = (cq.Workplane("XZ").polygon(6, 4.05 / math.cos(math.pi / 6)).extrude(-(HUB_END + 3.0)).translate((x, yc - 3.0, AZ))
                      if side > 0 else cq.Workplane("XZ").polygon(6, 4.05 / math.cos(math.pi / 6)).extrude(HUB_END + 3.0).translate((x, yc + 3.0, AZ)))
                r = r.cut(hx)
            if pos == "front":
                r = r.cut(cyl_y(5.0, yc - 2.4, yc + 2.4, x, AZ))
                yi = yc - side * TYRE_W / 2                       # inner face; v2.5: rim back lip set 0.6 in (was 0.2),
                rd = v1.P["rim_d"]                                # so at full bump it passes outside the PCB kingpin tab (y 14.1)
                lip = cyl_y(rd + 1.0, *sorted((yi - side * 1.0, yi + side * 0.6)), x, AZ).cut(cyl_y(5.2, yi - 3, yi + 3, x, AZ))
                r = r.cut(lip)
                if steer:
                    piv = ((0, side * KP_Y, 0), (0, side * KP_Y, 1))
                    r, t, c, l = (q.rotate(*piv, steer) for q in (r, t, c, l))
                r, t, c, l = (caster(q, side) for q in (r, t, c, l))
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
            out.append(caster(b.rotate((0, s * KP_Y, 0), (0, s * KP_Y, 1), steer), s))
    return union_all(out)


# ---------------------------------------------------------------- reference body (V2.stl from Asaf)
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
    return p.union(lb).cut(box(-10.9, -7.0, -1.85, 1.85, PCB_Z1 - 1, PCB_Z1 + 1.3))            # 0.9 roof, 0.8 to the screw pilots


def light_pod(p):
    """Rear lamp carrier in one with the tail; the cross beam behind the axle becomes a truss; motor tube with raked ribs."""
    foot = box(REAR_LED_X - 1.0, REAR_LED_X + 0.8, -12.4, 12.4, TAIL_Z + 3.3, TAIL_Z + 4.5)
    p = p.union(lamp_board_rear().union(foot))
    # v4.3 (topo_parts.py): the beam is a gusset, tall at the worm well and down to the tail plate at the left cheek. The v4.1 truss put
    # its metal where the load is not: this is as heavy and 13 % stiffer when one rear wheel is pushed up
    p = lattice.cut(p, [Polygon([(3.0, MOTOR_Z + 3), (3.0, MOTOR_Z + 1.5), (8.0, TAIL_Z + 4.6), (13.5, TAIL_Z + 4.6), (13.5, MOTOR_Z + 3)])], "YZ", WB + 1.8, WB + 4.0)
    # tail plate: open to 1.8 round the edge, two raked ribs; the badge above has the same middle window
    # motor tube, outer (right) side: rings stay round the can
    reg = sbox(MOTOR_X0 + 0.7, MOTOR_Z - 3.4, MOTOR_X1 - 1.6, MOTOR_Z + 0.7)
    bx = CAGE_XY[0][0]
    keep = [sbox(bx - 2.0, MOTOR_Z - 2.6, bx + 2.0, 30)]
    ribs = lattice.raked(MOTOR_X0 + 0.7, MOTOR_X1 - 1.6, MOTOR_Z - 3.4, MOTOR_Z + 0.7, 3.1)
    p = lattice.cut(p, lattice.windows(reg, ribs, 1.1, keep), "XZ", MOTOR_Y - 7.5, MOTOR_Y - 2.0)
    # v4.4: a real U-cradle, open to the full can width. Until v4.3 the opening was 6.0 for a Ø8.5 can and the front lip closed the
    # axial way in: the motor could not be fitted at all. The motor cage and its pad hold it down; the lip still stops it going forward.
    p = p.cut(box(MOTOR_X0 - 0.4, MOTOR_X1 + 0.1, MOTOR_Y - 4.3, MOTOR_Y + 5.6, MOTOR_Z, CAGE_Z + 4))
    p = p.cut(box(bx - 1.45, bx + 1.45, MOTOR_Y - 4.6, MOTOR_Y - 4.2, MOTOR_Z + 1.8, CAGE_Z + 4))
    for u, v in ((MOTOR_X0 - 0.4, bx - 1.45), (bx + 1.45, MOTOR_X1 + 0.1)):                    # no thin edge on the outer wall
        p = p.cut(box(u, v, MOTOR_Y - 5.6, MOTOR_Y - 4.2, MOTOR_Z + 1.8, CAGE_Z + 4))
    return p


def light_cockpit(p):
    """Camera tower: A-truss front and rear, raked window in each side."""
    x0 = CAM["x0"] + 0.6
    zb, zt = DECK_Z + DECK_T + 0.8, CAM["zc"] - CAM["s"] / 2 - 1.6
    reg = sbox(-4.15, zb, 4.15, zt)
    p = lattice.cut(p, lattice.windows(reg, [[(-4.4, zb - 0.3), (0, zt + 0.3)], [(4.4, zb - 0.3), (0, zt + 0.3)]], 1.0, r=0.35), "YZ", x0 - 0.2, x0 + 5.2)
    reg = sbox(x0 + 1.0, zb, x0 + 4.0, zt)
    return lattice.cut(p, lattice.windows(reg, [], 0.9), "XZ", -5.4, 5.4)


def light_cover(p):
    """Rib cage over the XIAO: roof frame with the coachline, the emblem on its own plaque, chevron ribs behind it, raked ribs on the sides."""
    c = COVER
    ex, ey, ew = COVER_EMBLEM
    z0, z1 = c["z1"] - 2.0, c["z1"] + 1
    roof = sbox(c["x0"] + 3.0, c["y0"] + 3.0, c["x1"] - 3.0, c["y1"] - 3.0)
    plaque = sbox(c["x0"], ey - ew / 2 - 0.5, 44.2, ey + ew / 2 + 0.5)
    pins = [Point(50.2, y).buffer(1.3) for y in (12.4, -1.2)]
    chev = [[(x + 1.9, ey - 9), (x, ey), (x + 1.9, ey + 9)] for x in (44.9, 47.3, 49.7)]
    p = lattice.cut(p, lattice.windows(roof, chev, 0.95, [plaque] + pins, r=0.3, amin=1.0), "XY", z0, z1)
    # right wall
    reg = sbox(c["x0"] + 1.5, c["z0"] + 0.9, c["x1"] - 1.5, c["z1"] - 1.9)
    keep = [sbox(44.5, 0, 48.4, 20.3)]                                                           # VCC lead opening
    ribs = lattice.raked(c["x0"] + 1.5, c["x1"] - 1.5, c["z0"] + 0.9, c["z1"] - 1.9, 2.9)
    p = lattice.cut(p, lattice.windows(reg, ribs, 0.9, keep, r=0.3), "XZ", c["y0"] - 1, c["y0"] + 1.0)
    # left wall: over the wiring window up to the shoulder, and the panel behind it
    reg = unary_union([sbox(c["x0"] + 1.5, 20.5, c["x1"] - 1.5, 21.8), sbox(51.1, c["z0"] + 0.9, c["x1"] - 1.5, 21.8)])
    return lattice.cut(p, lattice.windows(reg, lattice.raked(c["x0"] + 1.5, c["x1"] - 1.5, 17.0, 22.3, 2.9), 0.9, r=0.3, amin=1.0), "XZ", c["y1"] - 2.6, c["y1"] + 1)


def light_lid(p):
    """Raked ribs on the arm that crosses to the driver and on the nose; the badge keeps its solid seat."""
    z0, z1 = LID_Z
    reg = sbox(22.0, -4.0, 26.1, 5.6)
    p = lattice.cut(p, lattice.windows(reg, [[(21, y), (27, y + 1.9)] for y in (-5.0, -2.2, 0.6, 3.4)], 0.9, r=0.3), "XY", z1 - 1.5, z1 + 1)
    reg = sbox(-4.0, z0 + 1.0, 9.5, z1 - 2.6)
    return lattice.cut(p, lattice.windows(reg, [[(y, z0), (y + 1.4, z1 - 1.5)] for y in (-4.6, -1.8, 1.0, 3.8, 6.6)], 0.9, r=0.3, amin=1.0), "YZ", 17.8, 19.6)


LIGHT = {"crash_box": light_crash_box, "pod_housing": light_pod, "cockpit_module": light_cockpit, "cockpit_cover": light_cover, "harness_lid": light_lid}


def build(with_body=True, steer=0.0):
    sh, _ = steering_state(steer)
    mot, mtabs = motor()
    xpcb, xshield, xusb, xpads, xmisc = xiao_stack()
    cam, lens = camera()
    cover, cover_fills = cockpit_cover()
    mf_s, mf_c = mag_studs_front()
    mr_s, mr_c = mag_studs_rear()
    parts = [
        ("chassis_plate_al", chassis_plate(), "#1d1f22", "v3.8 6061-T6 1.6 mm (0.063\" stock) chassis plate, laser cut, hard black anodise, bonded to GND under one cockpit-leg screw; no wiring PCB"),
        ("plate_engrave_lockup", underside_gold(), SILVER, "Laser-engraved through the black anodise (bright aluminium): VEXAR Micro Motorsport lockup, S-43, No. 001, wheelbase scale (modelled 0.05 proud for the render)"),
        ("plate_engrave_lines", underside_lines(), SILVER, "Laser-engraved: lockup swooshes, diamond-cut edge line, pocket outlines"),
        ("skid_buttons", skid_buttons(), "#1a1b1d", "6x printed PA12 skid buttons, 1.3 proud, replaceable: protect the silver"),
        ("motor_driver", motor_driver(), "#1f4fa0", "v3.8 Pololu #4733 MP6550 motor driver carrier 12.7x15.2 (stock), on edge right of the cockpit, VHB-bonded; 2.5 A limit"),
        ("driver_cap", driver_cap(), "#8a6d3b", "v3.8 220 uF 6.3 V polymer cap (stock) soldered across the carrier's VIN/GND"),
        ("screws_ti", button_screws(), TITAN, "4x DIN 912 M1.4 A2 socket cap screws, polished (stock)"),
        ("connectors", union_all(list(inline_plugs().values())), "#1b1c1e",
         "v4.0: each mated plug wrapped in black PET tape (it also locks the pair against vibration). v3.8 in-line plugs (stock): Spektrum SPMA2000 lead on the servo's JST-SHR, Molex PicoBlade 3p front lamps, 4p rear pod (motor + rear lamps); keyed by pin count"),
        ("crash_box", crash_box(), PA12, "MJF PA12 front crash box: lamp board + 2 magnets"),
        ("leds_front", leds_front(), "#f5f6f8", "2x pre-wired 0603 white LEDs on micro litz wire (stock), bonded to the carrier"),
        ("magnets_front", magnets_front(), "#9aa0a8", "2x Ø3x1.5 N52 magnets"),
        ("mag_studs_front", mf_s, OXIDE, "2x DIN 913 M2x8 set screws, 45H black oxide, 0.9 hex below (height adjust, stock)"),
        ("mag_nuts_front", mf_c, OXIDE, "2x DIN 934 M2 steel nuts, black zinc: magnet seat (stock; v3.3 was bright A2)"),
        ("front_bridge", front_bridge(), SIGNAL_BLUE, "v4.0 CNC 6061-T6, one piece, signal-blue hard anodise: bridge plate + legs + ribs (was a 1.0 sheet plate on two titanium legs)"),
        ("front_bridge_mark", _bridge_text(0.02, -LASER_D + 0.02), SILVER, "laser mark through the blue anodise"),
        ("servo_clamp", drop_slivers(servo_clamp()), PA12, "v4.0 MJF PA12 servo clamp: strap + two slotted cheeks, 2x M1.4 from below"),
        ("flush_screws", flush_screws(), TITAN, "v4.4 8x DIN 965 M1.4 A2 countersunk (stock), flush under the plate"),
        ("kingpins", kingpins(), TITAN, "2x Ø1.0 silver-steel rod (stock), cut, soldered in PTH fingers, pressed in the plate"),
        ("kingpin_bushes", kingpin_bushes(), BRASS, "2x stock brass tube 1.6 x 0.3 wall, cut, in the knuckles"),
        ("springs_front", springs_front(), "#d0d3d6", "2x stock Lee CID010ZL03S stainless springs (OD 1.30, wire 0.10), trimmed to 6 coils"),
        ("bump_collars", bump_collars(), BRASS, "2x turned brass top-hat collars from Ø3.2 rod, 4 deg top filed in a jig (v2.9, was MJF PA12: roof 0.2-0.3 and walls below any print minimum; deepening the pocket would change the spring preload): spring seat + O-ring seat + hard stop"),
        ("bump_orings", bump_orings(), "#0b0b0c", "2x stock NBR O-ring 1.5 x 0.5: progressive bump stop, last 0.2 mm"),
        ("knuckle_L", knuckle(1, steer), TITAN, "SLM Ti-6Al-4V knuckle, Ackermann arm (v3.1, was MJF PA12): kingpin bore reamed for the brass bushes, stub seat reamed for the Ø2 press fit"),
        ("knuckle_R", knuckle(-1, steer), TITAN, "SLM Ti-6Al-4V knuckle, Ackermann arm (v3.1, was MJF PA12): kingpin bore reamed for the brass bushes, stub seat reamed for the Ø2 press fit"),
        ("stub_axle_L", stub_axles(steer, (1,)), TITAN, "Ø2 silver-steel rod (stock), cut, pressed in the knuckle, end turned to M1.6x0.35 (wheel nut)"),
        ("stub_axle_R", stub_axles(steer, (-1,)), TITAN, "Ø2 silver-steel rod (stock), cut, pressed in the knuckle, end turned to M1.6x0.35 (wheel nut)"),
        ("bearings_front_L", bearings_front(steer, (1,)), "#e6e6e6", "2x 682 (2x5x1.5) in the wheel"),
        ("bearings_front_R", bearings_front(steer, (-1,)), "#e6e6e6", "2x 682 (2x5x1.5) in the wheel"),
        ("servo", servo(), "#1f2328", "Spektrum SPMSA2005 linear servo 16x15x8.2, 9.1 mm stroke"),
        ("servo_slider", servo_slider(sh), "#3a3f45", "servo slider"),
        ("rack_bar", drop_slivers(rack_bar(sh)), PA12, "MJF PA12 rack bar on the servo slider"),
        ("tie_rods", tie_rods(steer), TITAN, "2x Ø0.8 music wire (stock), Z-bend ends"),
        ("cell_guard", cell_guard(), "#101214", "v4.1 0.25 black FR4 (G10) sheet, laser/knife cut, bonded on the ladder plate under the cell: puncture and edge guard"),
        ("battery_pcm", battery_pcm(), "#151618", "Cell protection board + tabs under black kapton (v3.3)"),
        ("battery", battery(), "#1b1c1f", "Re-wrapped in matte black PVC heat-shrink (v3.3). 1S LiPo ~300 mAh, >=15C RC-rated, 702030 class (31.7x19.9x7.6 incl. swell)"),
        ("battery_connector", box(55.3, 57.3, 2.1, 6.3, 9.8, 12.4), "#151618", "2-pin 1.25 mm in-line connector: cell swaps without soldering"),
        ("battery_label", battery_label(), "#a9adb3", "silver foil cell label: VEXAR 1S, capacity, date code (v3.3)"),
        ("cockpit_module", drop_slivers(cockpit_module()), PA12, "MJF PA12 cockpit: cell cage, XIAO cradle, camera, antenna spine"),
        ("cockpit_cover", cover, PA12, "v3.3 MJF PA12 cockpit cover, dyed black, vapour-smoothed satin, 0.8 walls / 1.05 top: Apex V emblem + coachline debossed 0.25, louvres, BOOT/RESET pin holes; RF-transparent over the U.FL"),
        ("cockpit_cover_fill", cover_fills["volt"], VOLT, "volt-yellow enamel fill: the emblem's volt swoosh and the coachline (0.15, hand-filled and wiped)"),
        ("cockpit_cover_fill_blue", cover_fills["blue"], SIGNAL_BLUE, "signal-blue enamel fill: the emblem's blue swoosh"),
        ("cockpit_cover_fill_v", cover_fills["v"], BRAND_SILVER, "brushed-silver enamel fill: the emblem's V"),
        ("harness_lid", drop_slivers(harness_lid()), PA12, "v4.0 MJF PA12 harness lid over the deck wires, held by the two front cockpit screws"),
        ("deck_badge", deck_badge(), "#1d1f22", "6061 0.5 aluminium badge from stock sheet, black anodise: VEXAR wordmark laser-engraved"),
        ("deck_badge_mark", deck_badge_mark(), SILVER, "laser mark on the badge"),
        ("xiao_stack", xpcb, "#1c2333", "Seeed XIAO ESP32S3 + Sense boards (21x17.8, stack h ~7.6 est.)"),
        ("xiao_pads", xpads, GOLD_PLATE, "XIAO castellated pads (ENIG)"),
        ("xiao_parts", xmisc, "#101113", "B2B connector, BOOT/RESET, U.FL, microSD slot, camera FPC connector"),
        ("xiao_shield", xshield, "#a9aeb5", "ESP32-S3 module shield"),
        ("xiao_usb", xusb, "#c8ccd2", "USB-C (charging + flashing, faces rear)"),
        ("camera", cam, "#16181b", "OV2640 24-pin module, 75 mm flex"),
        ("camera_lens", lens, "#3a5f8f", "lens"),
        ("antenna", antenna(), "#c08a2d", "2.4 GHz FPC antenna, vertical on the spine"),
        ("pod_grommets", pod_grommets(), "#3a3c40", "3x stock silicone washers 40A, 0.6 thick, punched from sheet (v2.9: not printed, below the printed-TPU minimum)"),
        ("pod_screws", union_all(cyl_z(2.8, PCB_Z0 - 1.1, PCB_Z0, x, y).faces("<Z").edges().fillet(0.3) for x, y in POD_MOUNTS), TITAN,
         "3x DIN 7985 M1.4 A2 pan-head screws from below (stock): loosen, slide the pod, tighten (WB adjust)"),
        ("pod_housing", pod_housing(), PA12, "MJF PA12 rear pod gearbox, isolated"),
        ("motor_cage", motor_cage(), SIGNAL_BLUE, "v4.0 CNC 6061-T6, one piece, signal-blue hard anodise: worm cover + motor clamp + finned heat sink"),
        ("motor_cage_mark", _cage_text(0.02, -LASER_D + 0.02), SILVER, "laser mark through the blue anodise"),
        ("thermal_pad", thermal_pad(), "#8d9196", "0.5 silicone thermal pad (stock sheet), 20 % squeeze between can and cage"),
        ("cage_screws", cage_screws(), TITAN, "2x DIN 912 M1.4 A2 (stock) into the pod"),
        ("motor_8520", mot, "#8d939b", "8520 coreless 3.7 V ~53k rpm"),
        ("motor_tabs", mtabs, "#c9a24a", "motor terminals"),
        ("motor_endbell", motor_endbell(), "#121315", "8520 end bell (brush side)"),
        ("worm", worm(), BRASS, "stock m0.3 single-start brass worm, 1.0 bore (micro-gearmotor spare)"),
        ("worm_wheel", worm_wheel(), "#f1efe8", "stock m0.3 20T POM worm wheel -> 20:1, flat filed on the axle"),
        ("thrust_ball", thrust_ball(), TITAN, "Ø1 G10 bearing ball (stock) behind the worm"),
        ("rear_axle", rear_axle(), TITAN, "Ø2 silver-steel rod (stock), cut, flat filed, spool, both ends turned to M1.6x0.35 (wheel nuts)"),
        ("bearings_rear", bearings_rear(), "#e6e6e6", "2x MR52ZZ"),
        ("rear_hubs", rear_hubs(), SILVER, "2x stock nickel-plated brass M2 hex standoffs s4, drilled Ø2, bonded: drive the rims' hex bores (v3: reach 1.6 past the wheel plane into the rim)"),
        ("leds_rear", leds_rear(), "#e0242b", "2x pre-wired 0603 red LEDs on micro litz wire (stock): tail + brake"),
        ("magnets_rear", magnets_rear(), "#9aa0a8", "2x Ø3x1.5 N52 magnets"),
        ("mag_studs_rear", mr_s, OXIDE, "2x DIN 913 M2x10 set screws, 45H black oxide (height adjust, stock)"),
        ("mag_nuts_rear", mr_c, OXIDE, "2x DIN 934 M2 steel nuts, black zinc: magnet seat (stock; v3.3 was bright A2)"),
        ("tail_badge", tail_badge(), "#111214", "v3.3 black zirconia (3Y-TZP) 0.5 badge, polished, laser-cut: AEQUITAS laser mark. Not metal: the antenna element is 5.0 mm above (keep-out 15)"),
        ("tail_badge_mark", tail_badge_mark(), "#a3a7ad", "laser mark on the zirconia (light grey)"),
    ]
    # soft edges on the printed / moulded parts: MJF holds 0.3-0.4 mm radii; drawn where it
    # does not change a fit (outer edges only; a failed fillet keeps the sharp part)
    SOFT = {"cockpit_module": 0.35, "pod_housing": 0.3, "crash_box": 0.4, "servo_clamp": 0.25,
            "rack_bar": 0.2, "knuckle_L": 0.2, "knuckle_R": 0.2, "bump_collars": 0.1}
    parts = [(n, drop_slivers(soften(wp, SOFT[n])) if n in SOFT and os.environ.get("VEXAR_SHARP") is None else wp, c, d)
             for n, wp, c, d in parts]
    parts = [(n, drop_slivers(LIGHT[n](wp)) if n in LIGHT else wp, c, d) for n, wp, c, d in parts]      # v4.1 ribs, after the soft edges
    for name, solid in wiring().items():
        # v4.0: every wire is black; the net is told by a printed sleeve at each end (WORKSHOP.md), not by the jacket colour
        col = "#c08a2d" if name == "camera_flex" else "#141517"
        parts.append((f"wire_{name}", solid, col, "wiring"))
    for name, solid in wheels(steer):
        col = {"rim": "#d9dce0", "tyre": "#1b1c1e", "cap": "#a4a8ad", "letters": VOLT}[name.split("_")[0]]
        parts.append((name, solid, col, {"rim": "metal-printed Ti-6Al-4V rim (SLM), polished silver", "tyre": "TPU 85A tyre (SLS/MJF TPU) or cast urethane 30-40A",
                                  "cap": "wheel nut: thin hexagon nut M1.6 ISO 4035 (DIN 439-B), A2 stainless, stock, 3.2 across flats, 1.0 thick, same on all 4 wheels",
                                  "letters": "pad-printed sidewall wordmark, volt-yellow ink (v2.9: not a printed part)"}[name.split("_")[0]]))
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
