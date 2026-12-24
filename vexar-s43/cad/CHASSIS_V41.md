# S-43 chassis v4.1: ribs instead of full walls (2026-12-24)

![S-43 v4.1](../out_v2/renders/s43_v41_hero.jpg)

Owner: go over every chassis part, cut material and printing, prefer ribs to full prints, keep it very sexy, and do not force a change where it does not work.
Builds on `CHASSIS_V4.md`. Mounts, camera, magnets, wheels, steering, wheelbase range and ride height do not move. Rib patterns: `lattice.py`; what is cut: `light_*` and `plate_windows()` in `s43v2.py`.

## Every part (grams from CAD volume)

| Part | v4.0 | v4.1 | What changed |
|---|---|---|---|
| Chassis plate, aluminium | 8.84 | **6.64** | Ladder frame like a real car's: rails, a beam between the kingpins, an X under the servo, a solid nameplate for the logo, an X under the cell |
| Cell guard, new | 0 | 0.26 | 0.25 mm black FR4 (G10) sheet over the X under the cell. Without it, something from the track could reach the pouch |
| Cockpit cover over the ESP | 0.52 | **0.38** | Rib cage: chevron ribs in the roof, raked ribs on the sides, the emblem on its own solid plaque |
| Cockpit module | 1.83 | 1.62 | Side boxes down to 0.9 ribs; camera tower is an A-truss |
| Rear pod + rear lamp carrier | 1.64 | 1.48 | Two parts became one; beam behind the axle is a truss, open tail |
| Crash box + front lamp carrier | 0.35 | 0.33 | Two parts became one, with a raked grille |
| Servo clamp / harness lid / tail badge | 0.90 | 0.84 | Ribs and wider slots; the badge follows the open tail |
| **Total change** | | **−2.5 g** | two printed parts fewer (front and rear lamp carriers), one sheet part more |

Left as they were, on purpose: tyres (grip), titanium rims (walls already 0.45-0.5) and knuckles, rack bar, skids, the CNC bridge and motor cage (more milling costs more), and the deck between the cell and the ESP board (it keeps the solder pads off the pouch).

## Is it still strong enough? (`rib_fem.py`, own voxel FEM, same mesh and loads for both versions)

| Load | Stiffness kept | Peak stress full -> ribs | Reading |
|---|---|---|---|
| Camera tower, 1 g camera at 20 g, sideways | 91 % | 0.34 -> 0.35 MPa | no meaningful change in picture shake |
| Rear pod, 5 N back + 5 N up on the bearings | 97 % | 0.38 -> 0.40 MPa | gear mesh as before |
| Plate, twist at the kingpins, 1 N each side | 55 % | 2.1 -> 4.1 MPa | 0.04 mm per newton at the kingpin |
| Plate alone, 5 N on the nose, tail held | 48 % | 34 -> 64 MPa | about 4x below the yield of 6061-T6 (276 MPa) |
| Nose grille, 20 N straight on | 55 % | 14 -> 22 MPa | about 2x below the strength of PA12 (about 48 MPa) |

The plate and the nose are about half as stiff as before. That is the price of the ribs. The plate was checked alone: in the car, the cockpit and the pod bolted to it add stiffness that is not counted.
Thicker rails were compared: 1.8 mm rails kept 40 % at -29 % metal, 2.6 mm (chosen) 48 % at -25 %, 3.0 mm 53 % at -22 %.

## Checks on the final CAD
- Shell gate PASS: smallest gap 0.35 mm (cockpit cover), camera view 36.8 % covered, unchanged. Later the same day the shell was redesigned and the track widened to 36.56 / 37.88 mm so the wheels sit on the zero line: smallest gap 0.33 mm, view 37.3 % covered (`SHELLS.md`).
- No new overlap at 0 and +-25 deg. At wheelbase 59 two insulated motor wires touch (0.19 mm3); none new at 66.
- Ramps PASS with the same clearance: 2.00 mm, 1.11 at full bump.
- Print rule (0.8 wall): every printed part passes except the pod (4.7 % of the surface under 0.8; v4.0 3.6 %). The thin places are the ones v4.0 already had, round the motor seat and the cage screw. The cover, flagged in v4.0, now passes.
- Fixed on the way: the camera tower had a sealed cavity that would have kept loose print powder inside. It is open now.

## Limits
- Nothing is printed, machined, assembled or driven. FEM ratios are comparisons, not a crash test.
- Cost: $239.45 -> $239.00 a car at 100. The gain is weight, airflow, fewer parts and looks, not money.
- First car: press the nose by hand and drive it into a wall at race speed before ordering 100.
