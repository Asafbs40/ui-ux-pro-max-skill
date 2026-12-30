# S-43 chassis v4.5: no lathe, one screw, every print inside JLC's rules (2026-12-27)

![S-43 v4.5](../out_v2/renders/s43_v45_hero.jpg)

**Second pass the same day (owner):** the 3D model did not match the parts list. The servo was a plain block at its outline size. It is now drawn from the maker's drawing (open frame, board, motor, screw, gear, arm), the DRV8833 module from its real pad layout, and the rims are 3D-printed aluminium again with the original 15-spoke face. The real shapes showed errors, fixed here:
- `servo_clamp` would have hit the gear and the board's ears. Redrawn: strap, arch over the gear, stops at both ends.
- `rack_bar` clipped on a flat slider that does not exist. It now takes the servo's own arm, pinned by two 0.8 wire pins (3 long).
- The servo plug moved on top of the servo's motor. All wires were routed again.
- The driver's holes run along its 16 mm edges, not the 18.5 ones. VCC and GND sit in the input row.
- The harness lid comes off forward 2, then straight up (the servo arm is in the way further forward).

**2026-12-28, wheels (owner).** 16 mm tyres on 12 mm rims (13.2 since 2026-12-29, same tyre outside), new white 12-blade rally face, wheel nuts signal blue, front magnet post 0.6 higher (17.6, for the fuller bonnet). See `WHEELS_TYRES.md`. The paragraph below describes the rims before that.

**Rims.** JLC asks 1.5 walls in aluminium, and the old spokes were 0.5 to 0.7. So the body is solid and the 15-spoke face stands on it as 1.0 high relief; the "windows" are pockets painted black, not holes. `dfam_check.py` judges the solid body. The relief spokes are 0.6 to 0.8 wide: JLC may flag them at upload.

Owner's request: no turned parts (metal 3D print or stock), all electronics from AliExpress (best fit, not cheapest), fewer kinds of screw, and every printed part must meet JLC's requirements.

| | v4.4 | v4.5 |
|---|---|---|
| Turned parts | 8 kinds | **none**. Stock shaft, pin, tube and hex standoff, cut to length; M2 thread by hand with a die |
| Fasteners | 9 kinds | **1 screw** (M2x5 countersunk DIN 965, 16 pcs) and **1 nut** (M2 thin DIN 439, 6 pcs) |
| Front bridge, motor cage | CNC 6061 | SLM titanium TC4, walls 1.5, painted signal blue |
| Knuckles | SLM titanium | MJF PA12 |
| Rims | SLM titanium | SLM aluminium 6061, original face, 0.83 g front, 0.92 g rear |
| Servo | Spektrum SPMSA2005 | AGFRC C1.5CLS PRO |
| Motor driver | Pololu MP6550 | DRV8833 module, both bridges in parallel |
| Magnets | on height-set studs | bonded in printed posts, tops 17.0 front, 17.9 rear |
| Badges, engraving | metal, zirconia, laser | one vinyl decal sheet |
| Skids | 6 printed buttons | dots punched from 1.0 UHMW-PE tape |
| Wheelbase range | 59 to 66 | 61.5 to 66 (WR-1 uses 61.5) |
| BOM at 100 cars | $237 | about $137, 70 % of it estimates |

## JLC rules used by `dfam_check.py`
| Process | Wall | Hole | Least part |
|---|---|---|---|
| MJF PA12-HP | 1.0 | 1.5 | 5x5x5, or 10x2x2 |
| SLM Al 6061 | 1.5 (2.0 recommended) | 1.5 | 5x5x5 |
| SLM TC4 | 1.5 | 1.5 | 5x5x5, or 10x2x2 (assumed) |
| MJF TPU | 1.0 | 1.5 | not offered by JLC (FDM only, from 30 mm); tyres are bought, see WHEELS_TYRES.md |

The numbers are from search extracts of JLC's pages; the pages could not be opened from here. JLC's own check at upload is the final word.

## Shell WR-1
Same outside (pictures compared). Walls 1.20 -> 1.34, slats and blades to 1.0 and up, sealed cavities (trapped powder) removed. 9.1 -> 9.9 g.

## Checked
- `dfam_check.py`: all 19 printed chassis parts pass.
- `shell_check.py ref/WR1.stl`: pass at steer 0 / 20 / full lock and full bump. Smallest gap 0.40 mm (crash box). Front tyre at least 0.70 at every steering angle since the front arch was widened 0.45 all round (owner, 2026-12-27); it was 0.31 at 10 degrees of steer, an angle the check did not use to test and now does. Wall p5 1.00; 3.9 % of the surface is under 0.95 (edges, grille). The clearance test now samples whole faces: corners alone had missed a 0.04 mm gap at the cockpit, now fixed.
- `assembly_check.py`: every step fits when the pod goes in before the cockpit.
- `ramp_check.py`: 2.27 mm left on the worst ramp, 1.36 with a 0.75 bump.
- `topo_plate.py compare`: 6.55 g, 101 to 149 % of v4.1's stiffness.
- Kingpin tabs R1.7 (2026-12-30, were R0.85): 1.1 of metal round the Ø1.12 hole instead of 0.28. Rim 1.5 away at 28 deg and full bump.
- The plate may be printed in PA12 for a fit check only: the modulus is about 40 times lower than 6061. Racing plate: CNC 6061-T6.
- `topo_parts.py cmp`: highest stress 25 MPa in the bridge, 15 in PA12, under 1 in the rims, under the estimated loads of that script.
- `export_car1.py`: all files are one closed body.

## Open
- Nothing has been built. The AliExpress pages could not be opened: stock, shipping to Israel and exact sizes are unchecked. The servo is drawn from the maker's drawing, the driver from a shop's photos.
- **Driver chip package.** TI rates the DRV8833 with a metal pad under it (PWP) at 3 A RMS with both bridges in parallel, and the one without (PW) at 1 A. One 8520 listing gives 5.1 A at stall. Buy the PWP version and measure its temperature on car no. 1. Hobby ESCs that take a servo signal are not used: a 50 Hz signal can add up to 20 ms, our direct 20 kHz PWM adds almost nothing.
- Measure first: servo arm and board against the drawing, driver board size and pad order, standoff 4.0 across flats, battery with its protection board, UHMW tape thickness.
- Knuckles in PA12 were not load-tested by calculation. Print spares.
- Bridge and cage print as titanium: worse heat conductor than aluminium. Measure motor temperature on car no. 1.
- **No cooling fins on the motor (owner, 2026-12-29).** The cage stays, because it clamps the motor and covers the worm; its top is one plain plate, 2.1 high (JLC's least size is 2.0). 1.61 g (was 1.84), as stiff or stiffer in all three loads (`topo_parts.py cmp`: 102 to 116 %). The area it shows to the air falls from 537 to 365 mm2 (-32 %, calculated), so the motor will run warmer; how much is not known until car no. 1 is measured.
- The worm and wheel come from Pojezdy.EU: no match was found on AliExpress.
- The antenna is still 3 to 4 mm from a rear magnet, under the 15 mm rule. Measure range.
