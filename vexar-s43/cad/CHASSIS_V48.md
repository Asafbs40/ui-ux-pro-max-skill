# S-43 chassis v4.8 (2027-01-01): one wheel, one fixing

Owner: "I want the wheels to look like this" (a white rally wheel), "no wheels with bearings inside", "the rear and front wheels must be fixed to the car in the same way".

| | before | v4.8 |
|---|---|---|
| Front wheel | two 682 in the rim, turning on a fixed stub | fixed on an axle that turns with it |
| Rear wheel | brass hex standoff filed to length, nut | the same as the front |
| Fixing | two different ones | inner M2 thin nut (bonded, drives the hex), rim, outer M2 thin nut: four times the same |
| Rims | front and rear differ | one part, x4 |
| Bearings | 4x 682 + 2x MR52 | 2x 682 (one in each knuckle) + 2x MR52 |
| Bearing face to wheel plane | rear 2.94 | 1.18 front and rear; the pod's bearing seats moved 1.76 out |
| M2 thin nuts | 6 | 10 |

Changed prints: `knuckle_L`, `knuckle_R`, `pod_housing`, all rims. Do not print the older files. Plate, bridge, cockpit, camera, track width, wheelbase, tyre and shell did not change.

Rim face since v4.10 (the same day): ten spokes, nylon, see `WHEELS_TYRES.md`. Fixing and sizes as in this table.

## Checks
- No part meets another at 0 and +-25 degrees of steering, at ride height and at full bump (solid intersection of the moving parts with everything).
- `assembly_check.py`: every step ok; the pod still goes on before the cockpit. `dfam_check.py`: all parts ok, knuckle 1.1 % of its surface under 1.0 (0.75 at the cup's floor). `shell_check.py`: PASS, least gap 0.33, as before.
- Pod against the version before, same loads (`topo_parts.py cmp`): 89 to 105 % of the stiffness, highest stress 4.5 MPa.

## The price of it, to be measured on car no. 1
- The kingpin stands where a second front bearing would go. The front axle therefore runs on one ball bearing and, at its inner end, in the knuckle's plastic bore. That adds some friction in corners and can wear. Check the play after the first hour of driving. If it grows: a new knuckle is a cheap print.
- The 682 is bonded in the cup and on the axle (Loctite 638 on the axle, epoxy in the cup). Nothing else holds the axle from walking out. Pull each front wheel by hand with about 20 N before the first run.
- Ream the knuckle's inner bore with the axle itself: it must turn freely and not rattle.
