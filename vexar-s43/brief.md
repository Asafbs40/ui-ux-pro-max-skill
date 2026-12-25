# VEXAR S-43 — Design Brief

*Canonical project document, kept in the format of the `product-designer` skill (`.claude/skills/product-designer`). Update it after every decision. Details live in `cad/README_v2.md`, `firmware/SPEED.md` and `track/README.md`; this file is the index of what is decided.*

**Last updated**: 2026-12-19
**Current phase**: 8 Hero (form, layout, mechanism and CMF locked); next is a physical prototype

---

## Problem

Racing a real car on a real track from a phone, with FPV video, at a price and size that fits a league table in a room. Existing 1:43–1:28 FPV cars lag, are not fair between cars, and are not built for a league.

## Target user

League drivers in Israel first. They drive from a landscape phone, remotely or trackside, in timed heats of 6 cars. A race control runs each event.

## Primary function

A 1:43 car drives VEXAR Summit (three floors: 38.2 m lap on the 6.0 x 2.5 m table, 320 mm wide, 640 mm at the start: 8 places in one row, 6 used per heat, floors at 0/130/260 mm, ramps up to 8.7%, clear guard rails) while streaming the driver-camera view to the phone. **Latency is the only criterion for every technical choice.**

## Non-negotiable constraints

- **Size envelope**: 1:43, wheelbase 59–66 mm (nominal 61.5), the original RX-1 "Negev" rally shell `cad/ref/RX1.stl` (v3.2; GT-R V2 is reference only)
- **Latency**: control on the car (5 ms); video p50 ~113 ms, p95 ≤ ~160 ms (`LATENCY_LOG.md`)
- **Fairness**: speed classes with a battery-compensated cap, set by race control only (AEQUITAS)
- **Manufacturing context**: chassis is a 1.6 mm FR4 PCB; printed parts in MJF PA12 (walls 0.5–1.5, text 0.5, holes 1.5); off-the-shelf fasteners, servo SPMSA2005, XIAO ESP32S3 Sense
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

- Brand v2 (2026-12-22): VEXAR Micro Motorsport. Obsidian `#0C0E11`, volt `#E4FF00`, signal blue `#0088FF`, silver `#D1D5DB`, Apex V emblem (`brand/BRAND.md`); RX-1 livery in `cad/render/paint_rx1.py`
- MJF parts left natural sand-blasted grey; signal-blue anodised wheel nuts with the V

---

## References

- `cad/ref/RX1.stl` — RX-1 "Negev", the original VEXAR rally shell (the chosen body, v3.2)
- `cad/ref/V2.stl` — the GT-R reference shell (a copy of a real car: reference only, not for sale)
- `cad/ref/RALLY_PROTO_01.png` — rally illustration, kept as a reference only
- `out_v2/renders/gtr_hero.png` — the image the owner approved ("stay with this car")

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

---

## Currently locked

- **Form**: RX-1 "Negev" original rally shell on S-43 v2 (clay approval by the owner pending)
- **Cavity / functional layout**: resolved in CAD (cockpit module: cell, XIAO, camera, antenna; min shell clearance 0.49 mm)
- **Mechanism**: feasibility-checked on paper and in CAD (steering ±25°, suspension +0.75/−0.3, worm drive, ramps); not yet on a bench
- **Grayscale clay approved**: yes (owner approved the form)
- **CMF direction**: VEXAR livery on the GT-R shell, natural grey MJF, turquoise caps

---

## Open questions

- [ ] Image orientation (`set_vflip` / `set_hmirror`) on the first real car
- [ ] Make the D5 battery divider mandatory on the PCB (fairness)
- [x] Hood share: the app crop now gives 30% of the screen, used for a digital hood ad (v0.6)
- [ ] Calibrate the broadcast cameras (C1–C10) on the real track so virtual ads land in place
- [ ] Build the C1 overhead tracker (car pose for ground ads in onboard video)
- [ ] Calibrate the body edge (`EDGE`/`HOOD` in `web.h`) on the first real car
- [ ] Weigh the built car (CG 11.6 mm is from CAD)
- [ ] Measure tyre μ, acceleration, braking and servo speed (the simulation assumes them)
- [ ] OV2640 is discontinued: check the OV3660 FOV against the 55° used here
- [ ] Bench test: thread-forming screws in PA12, laser marking contrast on grey PA12

---

## Dropped directions

- RALLY01 shell — withdrawn by the owner (git `85aea2a`)
- SB01 Subaru shell — withdrawn by the owner (git `bb590be`)
