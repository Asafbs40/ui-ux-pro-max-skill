# S-43 chassis v4.2: topology-optimized plate (2026-12-25)

![S-43 v4.2](../out_v2/renders/s43_v42_belly.jpg)

Owner: "perform a topological optimization on the chassis". Only the aluminium plate changed. Everything that bolts to it stays where it was. Builds on `CHASSIS_V41.md`.

## Result

v4.2 weighs the same as v4.1 (6.62 g against 6.64 g, CAD volume) and is stiffer in every load that was calculated.

| Load on the plate alone | v4.2 against v4.1 (100) | Full plate, 8.85 g |
|---|---|---|
| One front wheel on a kerb (twist at the kingpins) | **116** | 197 |
| Bump on the nose | **114** | 189 |
| Landing, wheels down | **113** | 175 |
| Wall at the front | **157** | 343 |
| Wall on a front wheel | **142** | 257 |
| Drive and kerb loads of the rear pod | **102** | 119 |
| Bottoming out on the skids | **120** | 223 |
| Something pushing up under the cell | **115** | 229 |

A second, independent solver (`rib_fem.py`, 3D bricks) gives smaller gains for the two loads it covers: **109** for the twist and **110** for the nose. Take about +10 % as the safe figure there. Peak stress: 4.1 -> 3.4 MPa in twist, unchanged at 64 MPa on the nose (6061-T6 yields at 276).

## What the optimizer said
- **The X under the servo was in the wrong place.** Metal crossing in the middle does little for bending or twist. The optimizer moved it to the outside: one spine from the nose that opens into two wide side rails ahead of the cockpit.
- **Under the cell it wants one lengthwise beam** to the rear skid, with ribs from it to the edges. They are drawn as a zigzag.
- Left to itself it also opened the tail. That was refused: it made the seat of the pod about 20 % softer (gear mesh), and the serial number and wheelbase scale are engraved there.
- A lighter version exists: 6.02 g, as stiff as v4.1 in the driving loads, but 24 % softer under the cell with 7.5 mm openings there. Refused: half a gram is not worth less cover for the battery.

## How it was done (`topo_plate.py`)
- SIMP, 0.5 mm plate elements, eight loads at once, each measured against v4.1.
- Metal that had to stay: every hole, slot and foot, the kingpin tabs, the skids, the nameplate with the logo, the tail and a 1.6 mm rim.
- Left and right are equal ahead of the cockpit, so the car steers the same both ways.
- The raw result has wavy edges. The CAD draws the same layout with clean ribs (`plate_windows()` in `s43v2.py`), and the numbers above are for the CAD version.
- Narrowest metal 1.6 mm, equal to the sheet thickness (v4.1 had one spot of 1.1 mm). Same sheet, same cut, same finish, so the cost estimate does not change.
- The largest opening under the cell is 5.4 mm (v4.1: 5.7). The cell guard still covers it and is still a safety part.

## Why only the plate
The printed parts were already cut down to ribs of 0.9 to 1.1 mm in v4.1, and PA12 should not go under 0.8 mm, so little is left to remove there. Rims, bridge and motor cage were settled in v4.0 and v4.1.

## Checks
- Shape: one solid, valid, 6.62 g. The plate touches none of the other parts in the CAD (all of them checked at straight-ahead steering). Every other part is unchanged, so the v4.1 checks for steering angle, ramps and shell clearance still apply.
- Under the cell, all windows end inside the edge of the cell guard on the outer side, so the sheet is glued on metal there (v4.1 also did).

## Limits
- Nothing is cut or driven. The numbers compare two shapes under chosen loads; they are not a crash test.
- The plate was calculated alone. In the car, the cockpit and the pod bolted to it add stiffness that is not counted.
