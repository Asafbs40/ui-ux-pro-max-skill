# VEXAR Summit: the league track, three floors, 6.0 x 2.5 m

![the track](summit2_hero.jpg)

**Locked by the owner on 2026-12-30** ("מאשר אותו"): line, floors, scenery, 10 cameras, 13 board positions. No change without the owner's explicit request; `python ../lock.py check` must pass. In public its name is simply VEXAR Summit. It replaces the first Summit, 38.2 m, in `../summit/`. Design and simulation only: nothing is built.

![plan](summit_plan.jpg)

| | This track | The first Summit |
|---|---|---|
| Table | 6.0 x 2.5 m | the same |
| Lap | 34.2 m | 38.2 m |
| Floors | 0 / 130 / 260 mm | the same |
| Lap under another road | 15 % | 33 % |
| Rally surface | 44 % of the lap, three stages | 17 %, one stage |
| Bends of 20 degrees or more | 10 | 9 |
| Tightest corner (centreline) | R 474 mm | R 520 mm |
| Steepest ramp, inside line | 10.0 % | 11.3 % |
| Tunnels | none | 2 |
| Start | six cars in a row, 500 mm wide | eight in a row, 640 mm |

**The lap.** Ground: start, 4 m front straight, round the town, off the tarmac into the red gorge, over a 36 mm crest, past the waterfall and round the desert mountain. Middle floor: up the ramp through the gorge, round the town, onto the cliff rally loop. Top floor: up over the gorge on the red arch, along the sky road above the town, back on the suspension bridge, then the long rally descent along the cliff to the line.
**For the driver.** Every floor has its own surroundings: gorge, town, sky. Red posts on the left and blue on the right show where a sand road ends.
**For viewers.** Places that also work in a tall 9:16 picture: the waterfall with the grandstand on top, the red arch.

![driver](summit2_driver.jpg)
![tall pictures](summit2_social.jpg)

## Cameras and boards
Ten fixed cameras and 13 board positions, in `track_plan.py` (`CAMS`, `ADS`). The boards are plain in the hangar; logos exist only in the video (`../../broadcast/`). Share of the picture for each board and camera: `../../broadcast/visibility.json`, calculated in the model.

![points](summit_points.jpg)
![cameras](summit_cameras.jpg)

## Checks (calculation and simulation)
Drivers, assumed grip (tarmac 0.9, rally 0.8) and method as in `../summit/README.md`; four runs each, so small differences mean little.

| Class, driver | Offs per lap | Lap time |
|---|---|---|
| ROOKIE, beginner | 3.75 | 53.5 s |
| ROOKIE, average | 0.0 | 51.0 s |
| PRO, average | 0.5 | 30.8 s |
| PRO, expert | 0.5 | 30.2 s |
| RACE, expert | 7.75, with spins | 28.0 s |

- Smallest gap between neighbouring roads 60 mm; road to road at a crossing 81 mm, 70 needed; edge of road to edge of table 42 mm at the start line.
- Ramps with the chassis: smallest gap 1.79 mm, limit 0.15.
- Decks: 35 supports, spans up to 597 mm, hand calculation 2.7 mm sag under 100 N. One span is longer, 803 mm under the red arch, because two roads pass there; two steel tubes 20 x 20 x 1.5 mm carry it, 0.5 mm sag. The arches themselves are scenery.
- `scene2.py` stops if anything stands in the space a car needs: nothing does.
- Not checked: lane advantage of the six-car row, radio on three floors, camera exposure in the gorge, wear and dust of a rally surface, cost, a marshal's reach under the top floor. The waterfall is meant as resin: no real water near electronics. RACE at full pace leaves the road too often in the simulation.
- An earlier version with two floors and 25.8 m is in the git history of this folder.

## Files
`sheets2.py` plan, points and camera sheets | `export2.py` 3D export and board visibility | `line2.py` searches the line, writes `centreline.json` | `track_plan.py` geometry | `check2.py` plan, sim, ramps, deck | `scene2.py` + `dress2.py` the world (bpy) | pictures: `../../app_ui/web/photo_build.py`, `photo.py`, `photo_shots.py`, `photo_grade.py`
