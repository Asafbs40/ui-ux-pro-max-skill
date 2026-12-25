# VEXAR Sprint: test track, 4.0 x 3.0 m

A test design (owner, 2026-12-25). The league track in `../` is locked and unchanged.

![scene](sprint_scene.jpg)

| | Sprint | League track v3 |
|---|---|---|
| Table | 4.0 x 3.0 m | 6.0 x 2.5 m |
| Lap | 31.0 m | 30.1 m |
| Direction changes per lap | 12 | 6 |
| Turning | 66 degrees per metre | 50 |
| Tightest corner (centreline) | R 493 mm | R 598 mm |
| Floors | 0 / 130 / 260 mm | 0 / 250 mm |
| Ramps | 9 % and 9 % up, 7.5 % down; inside line up to 12.0 % | 9 %; inside line up to 11.4 % |

**Start.** Eight cars in one row, 76 mm apart, on a 640 mm wide start. The road narrows to 320 mm over 1.5 m; corner 1 is 2.1 m after the line.
Lane 1 is the inside of corner 1. Lane choice: the faster driver of the previous heat picks first (proposal, not yet a league rule).

**Tunnel.** 0.56 m of rock just before the start straight, 112 mm clear, foam, lift-off roof, windows, two LED strips. The league track has no tunnel by rule; the owner asked for one here.
**Bridges.** An arch bridge and a cable bridge on the raised road, each over a lower road. They are scenery: the posts carry the deck.
No metal. No pit lane: the start row is where cars are placed.

## Checks (calculation and simulation, nothing built)
Same drivers, seeds and assumed grip (tarmac 0.9, rally 0.8) on both tracks. Offs per lap, 3 runs of 2 laps each, so small differences mean little:

| Class, driver | Sprint | League | Lap time Sprint / League |
|---|---|---|---|
| ROOKIE, beginner | 4.5 | 1.5 | 49.4 / 46.3 s |
| ROOKIE, average | 0.0 | 0.0 | 46.5 / 45.1 s |
| PRO, average | 0.5 | 0.0 | 28.0 / 26.8 s |
| PRO, expert | 0.7 | 0.2 | 27.4 / 26.1 s |
| RACE, expert | 9.5, with spins | 3.2 | 26.0 / 23.0 s |

So: ROOKIE and PRO for drivers with some practice. RACE is too fast for this track, and beginners should start on the league track.

- Lane advantage, one car alone, 5 m after the line: lanes 4 and 5 are quickest, lane 1 is slowest, 0.24 s apart (about 0.3 m at 1.28 m/s). Contact between eight cars is not simulated.
- Ramps with the chassis: smallest gap 1.08 mm, limit 0.15 mm.
- Decks: 32 supports, longest span 605 mm, hand calculation 2.8 mm sag under 100 N.
- Lowest crossing: 79 mm from road to road, 70 mm needed. Smallest gap between neighbouring roads: 47 mm.
- Not checked: radio inside the tunnel, camera exposure in the tunnel, eight cars squeezing through the funnel, strength of a built deck.

![plan](sprint_plan.jpg)

## Files
`track_plan.py` geometry, checks, drawing | `centreline_sprint.json` the line, found by `search_sprint.py` (numpy, scipy, autograd) | `deck.py` posts and beams |
`check_sprint.py sim / lanes / ramps` (`LEAGUE=1` runs the same simulation on the league track) | `scene.py` pictures (bpy); it stops if anything stands in the space a car needs
