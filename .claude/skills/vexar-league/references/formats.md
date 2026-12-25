# Formats and points (RULES_VERSION 0.3)

Each tier (Amateur, Pro, Elite) runs its own championship with its own standings (`tiers.md`). The monthly league uses heats of 4 cars and 5 minutes. The regional championship and finals use the event day below. Cars are drawn by lot before every heat.

## Event day
1. **Tech inspection** (`tech.md`): a car that fails does not race until it is fixed.
2. **Latency check** (`race-control.md`): each phone-and-car pair is measured and logged.
3. **Practice**: 2 × 3 min.
4. **Qualifying**: 5 min open session, best single lap. Ties go to whoever set the time first.
5. **Heats**: up to 6 cars, 4 min plus 1 lap, grid from qualifying, split snake-wise (1,4,7… / 2,5,8…).
6. **Final(s)**: top 6 from heats (A-final), next 6 (B-final). 6 min plus 1 lap.

Grids and heats stay ≤ 6 cars: the 5.8 GHz video channels and the track width are the limit.

## Points (A-final)
| Pos | 1 | 2 | 3 | 4 | 5 | 6 |
|---|---|---|---|---|---|---|
| Pts | 25 | 18 | 15 | 12 | 10 | 8 |

- B-final: 6, 5, 4, 3, 2, 1.
- Pole position: +1. Fastest lap in the A-final: +1, but only if the driver finishes.
- DNF scores 0. DSQ scores 0 and removes that event's bonus points.
- Season: a driver's worst round is dropped once there are 6 or more rounds.

## Tie-break
More wins, then more 2nd places, and so on. Then best finish in the last round. Then the earlier registration date.

## Change log
- 0.1: initial draft (not yet reviewed by drivers).
- 0.3 (2026-12-23, owner's infographic): three tiers with their own championships (Amateur $19, Pro $34, Elite $219 a month). Pathway: simulator → qualifying (best 5 average) → tier choice (up, never down) → monthly league in heats of 4 → regional championship (top 16) → World Final. Prizes are designed, not live (`tiers.md`). Replaces the Rookie/Pro classes.
- 0.2: tech inspection: one camera sensor model per event, and sensor fps within 2 fps of the field. A different sensor or camera speed means a different video delay, so it would break AEQUITAS.
