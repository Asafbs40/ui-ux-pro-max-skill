# S-43 chassis v4.4: the car can now be put together (2026-12-26)

![S-43](../out_v2/renders/s43_v43_hero.jpg)

*The picture is v4.3. From outside, v4.4 looks the same.*

Work on the order list for car no. 1 started with a check nobody had run: does every part go in, in the order of `ASSEMBLY.md`? It did not. New gate: `assembly_check.py` (overlaps of all 76 parts and the way in of every assembly step).

| Found | Fixed |
|---|---|
| The motor could not enter the rear pod: 6.0 mm opening for a Ø8.5 can | Open U cradle: motor and worm drop in from above |
| The worm wheel did not pass its well | Well widened, wall over the worm moved back |
| 0.3 mm wall behind the thrust ball | 1.2 mm |
| Three of four cockpit legs were not held to the plate | 4 countersunk M1.4x4 from below |
| The bridge screws had no thread to go into | Plate holes 1.15, tapped M1.4x0.3 |
| The fourth leg had a top screw that held nothing, 13 mm from the antenna | Removed |
| The worm in the CAD (Ø3.6) is not sold | Ø4.0 x 4, bore 1.5, single start: centre distance 4.7, motor z 12.2 |
| `ASSEMBLY.md` wired the driver to a VCC pin it does not have | 3V3 to SLEEP |

## Checked
- `assembly_check.py`, `ramp_check.py` (2.0 mm left on the worst ramp, 1.11 mm with a 0.75 bump) and `shell_check.py ref/WR1.stl`: pass. Shell: 0.33 mm clearance, 9.1 g.
- `topo_plate.py compare`: the plate is unchanged by the new holes (6.52 g, 102 to 157 % of v4.1).
- `topo_parts.py cmp pod_housing`: 0.04 g lighter; twice as stiff against the motor's push (1.8x), 8 % softer under one wheel and under drive. Highest stress 5 MPa.
- `export_car1.py`: every print file is one closed body.

## Open
- Pod and cockpit cover still have a few walls at 0.6 mm (2 to 3 % of the surface; the rule is 0.8).
- No part has been built. The antenna is 3 to 4 mm from a rear magnet and its stud, under the 15 mm rule; that was so before v4.4. Measure range on car no. 1.
- Order list: `first_car.py`. Production files: `export_car1.py <dir>`.
