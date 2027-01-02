# Formats and points (RULES_VERSION 0.8)

Each tier (Amateur, Pro, Elite) runs its own championship with its own standings (`tiers.md`). The monthly league uses heats of 6 cars and 5 minutes. The regional championship and finals use the event day below. Cars are drawn by lot before every heat.

## Event day
1. **Tech inspection** (`tech.md`): a car that fails does not race until it is fixed.
2. **Latency check** (`race-control.md`): each phone-and-car pair is measured and logged.
3. **Practice**: 2 × 3 min.
4. **Qualifying**: 5 min open session, best single lap. Ties go to whoever set the time first.
5. **Heats**: up to 6 cars, 4 min plus 1 lap, grid from qualifying, split snake-wise (1,4,7… / 2,5,8…).
6. **Final(s)**: top 6 from heats (A-final), next 6 (B-final). 6 min plus 1 lap.

## Race weekend (the regular league round)
The timetable of the whole week is in `vexar-s43/hangar/WEEK.md` (made by `week_plan.py`).
1. **Thursday**: latency check with 5 measurements, 2 × 3 min practice, tech inspection; entry closes at 19:30.
2. **Friday**: qualifying, then 2 heats for every driver; heat 1 groups come from qualifying, heat 2 groups from the heat 1 results, both snake-wise, with a new car draw each time.
3. **Advancing**: the sum of the two heat places decides the final; a missed or unclassified heat counts as one place more than the heat size; ties go to the faster lap.
4. **Saturday night**: finals start one hour after Shabbat ends and never before 20:00, 15 min apart, lowest final first and the A-final last; every driver has a final.
5. **Pilot**: 1 event a month, 12 drivers in one group, 4 cars a heat, finals C (9 to 12), B (5 to 8), A (1 to 4), free of charge.

Grids and heats stay ≤ 6 cars: the car's Wi-Fi is 2.4 GHz only, that band has 3 channels that do not overlap (1, 6, 11), and 2 cars share each one, so every driver gets the same share of the air.
The 6 cars start side by side from the 6 places of the VEXAR Summit start row (500 mm wide, 76 mm from place to place).
Ramp-up: the first real sessions run 4 cars, and 6 cars start only after a 6-car load test passes the 20 ms fairness band (`race-control.md`); if it fails, race 3 cars, one per channel.
8 cars are for show events only, without league points; the start row has 6 places, so 2 of them start from a second row.

## Points (A-final)
| Pos | 1 | 2 | 3 | 4 | 5 | 6 |
|---|---|---|---|---|---|---|
| Pts | 25 | 18 | 15 | 12 | 10 | 8 |

- B-final: 6, 5, 4, 3, 2, 1. Later finals: 0. Only the A-final counts as a win or a podium.
- Pole position: +1. Fastest lap in the A-final: +1, but only if the driver finishes.
- DNF scores 0. DSQ scores 0 and removes that event's bonus points.
- Season: a driver's worst round is dropped once there are 6 or more rounds.

## Tie-break
More wins, then more 2nd places, and so on. Then best finish in the last round. Then the earlier registration date.

## Change log
- 0.8 (2027-01-02, from the corrected race week the owner asked to put in the app): the regular round is a weekend, two heats on Friday with the sum of places, finals on Saturday night; a final for every driver; C-final pays 0.
- 0.7 (2027-01-01, from the sports-media advice the owner asked to adopt): the seat race decides promotion and relegation between tiers, from 12 drivers a tier (`tiers.md`).
- 0.6 (2026-12-30, owner approved the new VEXAR Summit): the start row has 6 places instead of 8, all used in a heat; lap 34.2 m.
- 0.5 (2026-12-28, owner): car number 1 is reserved for the season champion; everyone else is numbered from 2 up (`drivers.md`).
- 0.4 (2026-12-25, owner): monthly league heats go from 4 to 6 cars; start places 2 to 7; ramp-up from 4 cars; 8 cars only as a show event. Corrected the reason for the limit: 2.4 GHz Wi-Fi channels, not 5.8 GHz.
- 0.1: initial draft (not yet reviewed by drivers).
- 0.3 (2026-12-23, owner's infographic): three tiers with their own championships (Amateur $19, Pro $34, Elite $219 a month). Pathway: simulator → qualifying (best 5 average) → tier choice (up, never down) → monthly league in heats of 4 → regional championship (top 16) → World Final. Prizes are designed, not live (`tiers.md`). Replaces the Rookie/Pro classes.
- 0.2: tech inspection: one camera sensor model per event, and sensor fps within 2 fps of the field. A different sensor or camera speed means a different video delay, so it would break AEQUITAS.
