# VEXAR S-43 — Design Brief

*Canonical project document, kept in the format of the `product-designer` skill (`.claude/skills/product-designer`). Update it after every decision. Details live in `cad/CHASSIS_V46.md`, `cad/SHELLS.md`, `firmware/SPEED.md` and `track/summit/README.md`; this file is the index of what is decided.*

**Last updated**: 2026-12-30
**Current phase**: 8 Hero (form, layout, mechanism and CMF locked); next is ordering, building and measuring the first car

---

## Problem

Racing a real car on a real track from a phone, with FPV video, at a price and size that fits a league table in a room. Existing 1:43–1:28 FPV cars lag, are not fair between cars, and are not built for a league.

## Target user

League drivers in Israel first. They drive from a landscape phone, remotely or trackside, in timed heats of 6 cars. A race control runs each event.

## Primary function

A 1:43 car drives VEXAR Summit (three floors: 34.2 m lap on the 6.0 x 2.5 m table, 320 mm wide, 500 mm at the start: 6 places in one row, floors at 0/130/260 mm, ramps up to 7.5%, clear guard rails) while streaming the driver-camera view to the phone. **Latency is the only criterion for every technical choice.**

## Non-negotiable constraints

- **Size envelope**: 1:43, wheelbase 59–66 mm (nominal 61.5), shell WR-1 `cad/ref/WR1.stl`, 105.2 x 43.5 x 28.5 mm, 10.2 g (calculated)
- **Latency**: control on the car (5 ms); video p50 ~113 ms, p95 ≤ ~160 ms (`LATENCY_LOG.md`)
- **Fairness**: speed classes with a battery-compensated cap, set by race control only (AEQUITAS)
- **Manufacturing context**: chassis v4.6: metal plate and printed parts from JLC, no lathe work, one screw (M2x5 csk) and one nut (M2 thin); electronics from AliExpress; XIAO ESP32S3 Sense with OV5640. Parts in `cad/BOM.md`
- **Camera**: lens x 26.3, z 24.8, tilt 6° — fixed by the owner, do not move
- **Presentation**: "the glass and the juice" (`PRESENTATION.md`): keep the juice (latency, fairness), then design the glass on purpose; the visible design must be ours
- **Commercial**: paymentsLive=false, no emails, publish nothing; possible future exit (legal structure to be reviewed by an attorney)

## Success criteria

- A PRO-class driver with a good feed stays on the track: ≤ 0.5 offs/lap in simulation (now 0.23)
- No rollover in any race class, even with a panic input (PRO 0.85 g, RACE 0.95 g vs ~1.25 g)
- The driver sees the road from ~20 cm ahead to the horizon on a landscape phone, with the horizon on screen on the ramps
- Same top speed from a full or a tired battery (needs the D5 divider)
- The underside never touches the bridge ramps (needs breaks rounded to R ≥ 1200)

## Style notes

- Brand v2 (2026-12-22): VEXAR Micro Motorsport. Obsidian `#0C0E11`, volt `#E4FF00`, signal blue `#0088FF`, silver `#D1D5DB`, Apex V emblem (`brand/BRAND.md`); eight liveries for 2026, numbers 2 to 9 (1 = champion only)
- White rims, signal-blue wheel nuts; no emphasised lines on the shell; only the name VEXAR on the tail

---

## References

- `cad/ref/WR1.stl` — WR-1, the chosen body
- `cad/ref/RX1.stl`, `cad/ref/V2.stl` — earlier shells, parked
- `cad/ref/RALLY_PROTO_01.png` — rally illustration, kept as a reference only
- `out_v2/renders/gtr_hero.png` — an earlier approved image, history

---

## Decisions log

| Date | Phase | Decision | Rationale |
|---|---|---|---|
| 2026-12 | 3 | Body: GT-R reference shell V2 | Owner's choice after RALLY01 and SB01 |
| 2026-12 | 5 | Servo SPMSA2005 | Owner: "נשארים עם SPMSA2005" |
| 2026-12 | 4 | Camera fixed at x 26.3 / z 24.8 / 6° | Owner: "אל תעביר את המיקום מצלמה"; aim verified by `cad/fpv_check.py` |
| 2026-12-18 | 6 | Form locked: GT-R only | Owner: "בוא נשאר רק עם הרכב הזה"; clay renders `out_v2/renders/clay_*.png` |
| 2026-12-18 | 5 | Firmware v0.5: assist caps the angle, steering expo, ROOKIE 0.75 m/s | Drive sim: PRO/pro offs 4.23 → 0.23 per lap |
| 2026-12-18 | 7 | Hood 30% of the screen, digital hood ad (sponsor slot) | Owner: use the hood for advertising, without disturbing driving; a sticker 14 mm from the lens is out of focus |
| 2026-12-18 | 7 | No physical ads on the track; ads are added to the video (`broadcast/`) | Owner: "לא יהיה פרסום על המסלול עצמו במציאות"; driver view keeps the hood ad only |
| 2026-12-18 | 5 | Bridge ramp breaks R ≥ 1200 mm | `cad/ramp_check.py`: a sharp break scrapes the nose |
| 2026-12-19 | 3 | Body: original RX-1 "Negev" rally shell replaces the GT-R | Owner: no copyright infringement, invent our own from real rally ideas; brand marks on the shell; every shell edge ≥ 3.0 mm off the ground |
| 2026-12-19 | 0 | Presentation principle "the glass and the juice" (`PRESENTATION.md`) for every decision | Owner rule; latency, fairness and safety are never traded for looks |
| 2026-12-22 | 7 | Brand v2: VEXAR Micro Motorsport | Owner's choice; falcon and teal retired |
| 2026-12-24 | 3 | Body: WR-1 replaces RX-1 | Owner's choice |
| 2026-12-25 | 5 | Track VEXAR Summit locked, 38.2 m on three floors | Owner; replaced on 2026-12-30 |
| 2026-12-30 | 5 | New VEXAR Summit approved and locked: 34.2 m, three floors, 44 % rally, no tunnels (`track/summit2/`) | Owner: "מאשר אותו" |
| 2026-12-27 | 5 | Chassis v4.5: no lathe, one screw, one nut, AliExpress electronics | Owner |
| 2026-12-29 | 7 | Eight liveries, round tyres without lettering, wheels 0.5 mm proud, VEXAR alone on the tail | Owner |
| 2026-12-29 | 8 | League app live at vexar-racing.com with the legal pages | Owner |

---

## Currently locked

- **Form**: WR-1 on chassis v4.6 (`cad/SHELLS.md`, `cad/CHASSIS_V46.md`)
- **Cavity / functional layout**: resolved in CAD; smallest shell clearance 0.30 mm
- **Mechanism**: checked in CAD and on paper; not yet on a bench
- **Track**: VEXAR Summit (`track/LOCK.json`)
- **CMF**: plain white PA12 for racing, ASA for colour prints; white rims, signal-blue nuts

---

## Open questions

- [ ] Image orientation (`set_vflip` / `set_hmirror`) on the first real car
- [x] Hood share: the app crop now gives 30% of the screen, used for a digital hood ad (v0.6)
- [ ] Calibrate the broadcast cameras (C1–C10) on the real track so virtual ads land in place
- [ ] Build the C1 overhead tracker (car pose for ground ads in onboard video)
- [ ] Calibrate the body edge (`EDGE`/`HOOD` in `web.h`) on the first real car
- [ ] Weigh the built car (CG 11.6 mm is from CAD)
- [ ] Measure tyre μ, acceleration, braking and servo speed (the simulation assumes them)
- [ ] Check the OV5640's real field of view against the 55° used here
- [ ] Bench test: thread-forming screws in PA12, laser marking contrast on grey PA12

---

## Dropped directions

- RALLY01 shell — withdrawn by the owner (git `85aea2a`)
- SB01 shell — withdrawn by the owner (git `bb590be`)
