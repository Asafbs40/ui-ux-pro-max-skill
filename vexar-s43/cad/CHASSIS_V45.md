# S-43 chassis v4.5: no lathe, one screw, every print inside JLC's rules (2026-12-27)

![S-43 v4.5](../out_v2/renders/s43_v45_hero.jpg)

Owner's request: no turned parts (metal 3D print or stock), all electronics from AliExpress (best fit, not cheapest), fewer kinds of screw, and every printed part must meet JLC's requirements.

| | v4.4 | v4.5 |
|---|---|---|
| Turned parts | 8 kinds | **none**. Stock shaft, pin, tube and hex standoff, cut to length; M2 thread by hand with a die |
| Fasteners | 9 kinds | **1 screw** (M2x5 countersunk DIN 965, 16 pcs) and **1 nut** (M2 thin DIN 439, 6 pcs) |
| Front bridge, motor cage | CNC 6061 | SLM titanium TC4, walls 1.5, painted signal blue |
| Knuckles / rims | SLM titanium | MJF PA12 / SLA tough resin |
| Servo | Spektrum SPMSA2005 | AGFRC C1.5CLS PRO |
| Motor driver | Pololu MP6550 | DRV8833 module, both bridges in parallel |
| Magnets | on height-set studs | bonded in printed posts, tops 17.0 front, 17.9 rear |
| Badges, engraving | metal, zirconia, laser | one vinyl decal sheet |
| Skids | 6 printed buttons | dots punched from 1.0 UHMW-PE tape |
| Wheelbase range | 59 to 66 | 61.5 to 66 (WR-1 uses 61.5) |
| BOM at 100 cars | $237 | about $123, two thirds of it estimates |

## JLC rules used by `dfam_check.py`
| Process | Wall | Hole | Least part |
|---|---|---|---|
| MJF PA12-HP | 1.0 | 1.5 | 5x5x5, or 10x2x2 |
| SLA resin | 0.8 | 1.0 | same |
| SLM TC4 | 1.5 | 1.5 | 5x5x5, or 10x2x2 (assumed) |
| MJF TPU | 1.0 | 1.5 | same |

The numbers are from search extracts of JLC's pages; the pages could not be opened from here. JLC's own check at upload is the final word.

## Shell WR-1
Same outside (pictures compared). Walls 1.20 -> 1.34, slats and blades to 1.0 and up, sealed cavities (trapped powder) removed. 9.1 -> 10.0 g.

## Checked
- `dfam_check.py`: all 19 printed chassis parts pass.
- `shell_check.py ref/WR1.stl`: pass at steer 0 / 20 / full lock and full bump. Smallest gap 0.36 mm (front tyre). Wall p5 1.00; 3.7 % of the surface is under 0.95 (edges, grille). The clearance test now samples whole faces: corners alone had missed a 0.04 mm gap at the cockpit, now fixed.
- `assembly_check.py`: every step fits when the pod goes in before the cockpit.
- `ramp_check.py`: 2.27 mm left on the worst ramp, 1.36 with a 0.75 bump.
- `topo_plate.py compare`: 6.52 g, 101 to 149 % of v4.1's stiffness.
- `topo_parts.py cmp`: highest stress 25 MPa in the bridge, 15 in PA12, 3 in the rims, under the estimated loads of that script.
- `export_car1.py`: all files are one closed body.

## Open
- Nothing has been built. No shop page was opened: stock, shipping to Israel and exact sizes are unchecked.
- Measure first: servo slider position (print `rack_bar` last), driver board size and pad order, standoff 4.0 across flats, battery with its protection board, UHMW tape thickness.
- Knuckles in PA12 were not load-tested by calculation. Print spares.
- Bridge and cage print as titanium: worse heat conductor than aluminium. Measure motor temperature on car no. 1.
- The worm and wheel come from Pojezdy.EU: no match was found on AliExpress.
- The antenna is still 3 to 4 mm from a rear magnet, under the 15 mm rule. Measure range.
