# VEXAR Summit 2: proposal, 2026-12-29

![the track](summit2_hero.jpg)

**Proposal, renders only, nothing built.** The locked league track is still `../summit/`; nothing there was changed. Asked for by the owner: richer, in the direction of a reference picture; no tunnels; more rally; no double turn round the mountain; fewer places where one road runs above another.

| | Summit 2 | Summit (locked) |
|---|---|---|
| Table | 6.0 x 2.5 m | the same |
| Lap | 25.8 m | 38.2 m |
| Floors | 0 / 130 mm | 0 / 130 / 260 mm |
| Lap under another road | 3 % | 33 % |
| Rally surface | 45 % of the lap, two stages | 17 %, one stage |
| Bends of 20 degrees or more | 11 | 9 |
| Tightest corner (centreline) | R 485 mm | R 520 mm |
| Steepest ramp, inside line | 7.8 % | 11.3 % |
| Tunnels | none | 2 |
| Bridges | 2 (red arch, suspension) | none |
| Start | six cars in a row | eight in a row |

**The lap.** Start, 4 m front straight, round the town, off the tarmac into the red gorge and under both bridges, over a 36 mm crest past the waterfall, round the desert loop, up over the gorge on the red arch, round the upper town, back over the gorge on the suspension bridge, along the cliff-top rally road and down to the line.
**For the driver.** Red posts on the left and blue on the right show where a sand road ends. Landmarks stand ahead at every change of surface: gorge, arch, towers, waterfall, start gate.
**For viewers.** Places that also work in a tall 9:16 picture: gorge with the arch above, waterfall with the grandstand on top, the whole table from the start corner.


## Checks (calculation and simulation)
Drivers, assumed grip (tarmac 0.9, rally 0.8) and method as in `../summit/README.md`; few runs, so small differences mean little.

| Class, driver | Offs per lap | Lap time |
|---|---|---|
| ROOKIE, beginner | 3.5 | 40.3 s |
| ROOKIE, average | 0.0 | 38.2 s |
| PRO, average | 0.5 | 23.1 s |
| PRO, expert | 0.25 | 22.5 s |
| RACE, expert | 5.75, with spins | 21.0 s |

- Smallest gap between neighbouring roads 67 mm; road to road at a crossing 96 mm, 70 needed; edge of road to edge of table 48 mm.
- Ramps with the chassis: smallest gap 1.79 mm, limit 0.15.
- Decks: 18 supports, longest span 597 mm, hand calculation 2.7 mm sag under 100 N. The bridges in the picture are scenery; the deck is carried by the supports.
- `scene2.py` stops if anything stands in the space a car needs: nothing does.
- Not checked: lane advantage of the six-car row, radio, camera exposure in the gorge, wear and dust of a rally surface, water (the waterfall is meant as resin, no real water near electronics), cost, a marshal's reach. A shorter lap means six cars are closer together.

## Files
`line2.py` searches the line, writes `centreline.json` | `track_plan.py` geometry | `check2.py` plan, sim, ramps, deck | `scene2.py` + `dress2.py` the world (bpy) | pictures: `../../app_ui/web/photo_build.py`, `photo.py`, `photo_shots.py`, `photo_grade.py`
