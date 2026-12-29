# S-43 chassis v4.0 (2026-12-24)

**Superseded by v4.1, see `CHASSIS_V41.md`.** This page is the base it builds on.

![S-43 v4.0](../out_v2/renders/s43_v40_hero.jpg)

Owner: "תמשיך בשיפור השאסי בדיוק כמו המלצתך". Six changes, inspired by the look of small aluminium race chassis; our own shapes, nothing copied.
Interfaces do not move: camera, magnets, wheels, steering, wheelbase range, ride height.

| # | What | Part | How it is made |
|---|---|---|---|
| 1 | One-piece front bridge with ribs. Replaces a sheet plate on two titanium legs | `front_bridge` | CNC 6061-T6, signal-blue hard anodise |
| 2 | Motor cage: worm cover, motor clamp and finned heat sink in one. 2x M1.4 into the pod, 0.5 thermal pad on the can. Before v4.0 no screw was drawn for the cover | `motor_cage`, `thermal_pad`, `cage_screws` | CNC 6061-T6, same blue |
| 3 | One accent colour: only 1 and 2 are blue. Volt stays with the emblem, the cover line and the tyres | | |
| 4 | Slotted side boxes, left (cell, servo plug) and right (driver, pod plug), part of the cockpit print. Servo clamp: until now nothing but tape was drawn to hold the servo | `cockpit_module`, `servo_clamp` | MJF PA12 |
| 5 | Harness channel: wires drop inside the left box and cross the deck under one lid, held by two existing screws. All wires black, a printed sleeve with the net name at each end | `harness_lid` | MJF PA12 |
| 6 | Clean underside: pocket outlines and two small texts removed, five fixed screws countersunk flush. The three pod screws stay proud: they slide to set the wheelbase | `chassis_plate_al`, `flush_screws` | laser cut + countersink |

## Numbers (calculated, `v4_numbers.py`)
| | v3.9 | v4.0 |
|---|---|---|
| Front bridge arm, bending stiffness (section I at y 11) | not compared: the reference is the v4.0 arm without its rib | **3.6x** that reference |
| Metal area that carries motor heat to the air | 74 mm2 (bare can in the slot) | **423 mm2** (cage top side) |
| Cage to antenna element | motor can 17.2 mm | cage 16.6 mm (rule: >= 15) |
| Mass | | **about +1.7 g** (new and replaced parts, CAD volumes) |
| Parts per car, cost at 100 | $214 | **$235**; $239 after the 2026-12-24 price check (mostly estimates, see `BOM.md`) |

Checks on the final CAD: shell gate PASS (smallest gap 0.34 mm, same as v3.9; camera view 36.8 % covered, unchanged); no new overlap between solid parts at 0 and +-25 deg or at wheelbase 59 and 66 (some insulated wires touch each other);
ramps PASS with the same clearance (2.00 mm, 1.11 at full bump). All 22 wires have a routed path.
Print rule (0.8 wall): the new printed parts, the crash box and the cockpit pass. Two older flags stay (the pod got new screw bosses in v4.0): cockpit cover 2.8 % and pod 3.6 % of the surface under 0.8 (v3.x: 2.2 % and 4.4 %).

## Limits and open points
- Nothing is printed, machined, assembled or driven. The cooling gain is an area, not a temperature: measure the can with and without the cage.
- Metal stays >= 15 mm from the antenna element.
- The cage and bridge prices are estimates until a CNC shop quotes.
- The crash box screws have only 1.4 mm of thread in PA12: bond them (CA) as well.
- The thermal pad presses on the can: check on the first car that it does not close the 0-0.3 shim adjustment of the worm mesh.
- All cars get the same parts (AEQUITAS). Colour may change per team, material and mass may not.
