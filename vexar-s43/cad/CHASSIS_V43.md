# S-43 chassis v4.3: topology optimization of the other parts (2026-12-25)

![S-43 v4.3](../out_v2/renders/s43_v43_hero.jpg)

Owner: "perform a topological optimization on all relevant parts". The plate was done first (`CHASSIS_V42.md`). This page covers the rest: eight parts tested, two changed, six left as they are because the test showed that a change would only make them worse.

![Tested, asked, drawn](../out_v2/renders/s43_v43_topology.jpg)

## Result

| Part | Weight now | What the optimizer said | Decision |
|---|---|---|---|
| **Crash box with the lamp grille** | 0.33 g | The evenly spaced ribs leave the middle weak | **Changed.** Same weight. Wall straight ahead +31 %, corner hit +10 % |
| **Rear pod** | 1.48 g | The truss behind the axle has metal where the load is not | **Changed.** Same weight. One rear wheel pushed up +13 %, motor side load +12 %, drive and kerb +4 % |
| Titanium rims | 0.85 / 0.69 g | 7 % less metal costs a quarter to three quarters of the stiffness | Left alone |
| Front bridge, aluminium | 0.69 g | 15 % less metal costs 11 to 20 % in kerbs and corners | Left alone |
| Servo clamp | 0.17 g | 15 % less costs up to 34 % | Left alone |
| Motor cage, aluminium | 0.76 g | It would only cut the cooling fins; the structure under them is fully used | Left alone: the fins are there for heat |
| Cockpit module | 1.62 g | 12 % less is possible, nearly all of it by deleting the side guards | Left alone: they cover the cell and the wires |

Not run: cockpit cover and harness lid (they carry nothing and are already ribs), knuckles and rack bar (0.1 to 0.2 g, all bores and seats), tyres, bought parts, and the cell guard, which is a safety part.

The car does not get lighter from this step. The gain is a stiffer nose and rear axle for the same grams.

## What changed in the CAD
- **Grille:** a solid V in the middle, three thin raked slots on each side and closed blocks beside the lamps. A version with two uneven slots was stiffer (+43 % against a wall) and was refused: it looked closed and lopsided. The plastic for it comes from a groove under the screw pad. Peak stress with 20 N on the nose: 22 -> 18 MPa (PA12 breaks near 48).
- **Rear beam:** a gusset, tall at the worm gear and sloping down to the tail plate on the left, instead of a truss with windows.
- **Motor cradle:** its two top rails are posts now, so air reaches the motor under the blue cage. How much cooler it runs is not measured.

## How it was done (`topo_parts.py`)
- BESO in 3D bricks of 0.15 to 0.3 mm. It starts from the part with every window closed and removes what carries least.
- 3 to 14 loads per part, together, each measured against the part as it was.
- Bores, seats, screw bosses, lamp seats and the gear well could not be touched. Walls are kept or opened through their full thickness, so nothing gets thinner than the print rule.
- The raw result was redrawn as clean ribs, and the drawn part was calculated again. The numbers above are for the drawn part.

## Checks
- Both parts: one solid, valid, no overlap with any other part (straight-ahead steering).
- Print rule (0.8 wall): crash box passes with 0.5 % of the surface below. The pod has 4.0 % below, better than v4.1 (4.7 %); the thin places are the known ones round the motor seat.
- Outer shape, mounts, magnets, axle, camera and wheelbase did not move, so the shell and ramp checks of v4.1 still apply.

## Limits
- Nothing is printed or driven. Loads are estimates; the numbers compare shapes and are not a crash test.
- A stiffer nose passes a harder knock on to the plate. The plate got 57 % stiffer against a front hit in v4.2, but try it on the first car: press the nose by hand, then drive into a wall at race speed.
