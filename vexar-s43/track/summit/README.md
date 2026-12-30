# The first VEXAR Summit (archive), three floors, 6.0 x 2.5 m

> **Replaced on 2026-12-30** by the new VEXAR Summit in [`../summit2/`](../summit2/README.md) (owner: "מאשר אותו"). The files stay locked and frozen: the new track reads its geometry code.

**Locked by the owner on 2026-12-25** ("תנעל את העיצוב הזה"): line, floors, scenery, cameras and board positions. No change without the owner's explicit request; `python ../lock.py check` must pass. It replaces VEXAR Circuit v3 in `../`.

![scene](summit_hero.jpg)

| | Summit | Circuit v3 (before) |
|---|---|---|
| Table | 6.0 x 2.5 m | the same |
| Lap | 38.2 m | 30.1 m |
| Floors | 0 / 130 / 260 mm | 0 / 250 mm |
| Turning | 51 degrees per metre | 50 |
| Tightest corner (centreline) | R 520 mm | R 598 mm |
| Ramps | 8.7 % and 8.7 % up, 7.5 % down; inside line up to 11.3 % | 9 %; inside line up to 11.4 % |
| Tunnels / bridges | 2 / none | none / none |

**The mountain.** 650 mm high, in the middle. The road goes through it on the ground floor and then 1.7 turns round it, climbing from 130 to 260 mm. Light foam, hollow, in two halves, no metal.
**Rock tunnel.** 0.74 m, straight, 100 mm clear, lit. **Light tunnel.** 0.70 m of light hoops, blue to volt, in a clear shell, at the end of the long down ramp; 112 mm clear.
**Light line** round the mountain: meant to show the flag colour to every driver (idea, no control is built). On the picture it is blue.
**Start.** Eight cars in one row; the road narrows from 640 to 320 mm; corner 1 is 3.8 m after the line. No pit lane: cars are placed at the start row.

![points](summit_points.jpg)

13 advertising positions (`ADS` in `track_plan.py`) and 10 fixed cameras (`CAMS`). Boards are plain panels in the hangar; logos are added in the video only. The numbers on the boards are only there to find them.

## Checks (calculation and simulation, nothing built)
Same drivers, seeds and assumed grip (tarmac 0.9, rally 0.8). Offs per lap, 3 runs of 2 laps each, so small differences mean little:

| Class, driver | Summit | v3 | Lap time Summit / v3 |
|---|---|---|---|
| ROOKIE, beginner | 4.3 | 1.5 | 59.0 / 46.3 s |
| ROOKIE, average | 0.0 | 0.0 | 56.8 / 45.1 s |
| PRO, average | 0.0 | 0.0 | 34.0 / 26.8 s |
| PRO, expert | 0.0 | 0.2 | 33.4 / 26.1 s |
| RACE, expert | 6.5, with spins | 3.2 | 30.5 / 23.0 s |

- Lane advantage, one car alone, 5 m after the line: lanes 4 and 5 are quickest, lane 1 is slowest, 0.23 s apart. Rotate the lanes between heats, or let the previous result choose. Contact between eight cars is not simulated.
- Ramps with the chassis: smallest gap 1.07 mm, limit 0.15 mm.
- Decks: 43 supports, longest span 597 mm, hand calculation 2.7 mm sag under 100 N.
- Lowest crossing: 79 mm from road to road, 70 mm needed. Smallest gap between neighbouring roads: 62 mm.
- A third of the lap lies under another deck.
- Not checked: radio and camera exposure in the tunnels and under the decks, reach of a marshal to a car inside the mountain, eight cars squeezing through the funnel, strength of a built deck.

![plan](summit_plan.jpg)
![cameras](summit_cameras.jpg)

## Files
`track_plan.py` geometry, cameras, boards, checks, drawing | `centreline_summit.json` the line, sketch D of `search_summit.py` (`SM=0.6 python search_summit.py out 24 1 17 D`, candidate c02, ramp 2 moved 45 mm earlier and ramp 3 110 mm later) |
`deck.py` posts and beams | `check_summit.py sim / lanes / ramps` (`LEAGUE=1`: the old v3) | `scene.py` pictures (bpy); it stops if anything stands in the space a car needs | `sheets.py` labels
