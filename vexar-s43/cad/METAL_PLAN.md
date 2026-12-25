# VEXAR S-43: metal parts plan (v3.1)

## The question: "speed is capped, so mass doesn't matter, so make everything metal"

**Half right.** The firmware caps top speed, so mass does not change the top speed. Mass still changes these things:

| What | Why it matters at 55 g |
|---|---|
| Impact energy | KE = ½mv². At 1.5 m/s the car carries 62 mJ. All 7 printed parts in 316L add ~27 g (+49 %), so +49 % energy into the other car and the track. A rigid metal crash box also raises the peak force: plastic absorbs, metal passes it on. |
| Acceleration and battery | Same motor, more mass: slower out of corners, more current, fewer minutes per charge. |
| Worm wheel | On lift-off the self-locking worm stops the car. Tooth load scales with mass, and the POM wheel is the weakest gear. |
| CG and rollover | Heavy parts high up (cockpit, pod top) raise the CG. The rollover limit is ~1.25 g today. |
| League fairness | Mass is performance. The race class needs a minimum weight with ballast, or one spec. |
| RF | Metal within ~15 mm of the antenna detunes it. Pod (5.5 mm) and cockpit (on the antenna spine) are inside that zone. |
| Shorts | Metal around the XIAO pads, the driver module or the motor can (pod) can short pads or terminals. Since v3.8 the plate is bare 6061 under the modules: every module sits on VHB or PA12, never directly on the plate. |
| Cost | SLM is 10–20× the price of MJF, and every bore needs post-machining. |

**Conclusion:** metal where it shows and where it does not hurt. Plastic where it absorbs impact, sits near the antenna or touches electronics.

## Plan by part

| Part | Material | Volume cm³ | Δ mass vs PA12 | Why |
|---|---|---|---|---|
| Rims ×4 | **Ti-6Al-4V SLM** (existing) | 0.17 / 0.21 | — | the most visible part, see `WHEELS_TYRES.md` |
| Wheel nuts ×4 | **Ti, turned**, teal anodised | 0.016 | — | the signature detail |
| Knuckles ×2 | **Ti-6Al-4V SLM** (v3.1) | 0.054 each | +0.37 g total | visible through the wheels; stiffer steering |
| Front bulkhead (bridge legs) | **Ti-6Al-4V SLM** (v3.1) | 0.095 | +0.32 g | visible at the front; on NPTH pads, no copper under the legs |
| Bump collars | brass, turned (existing) | | | |
| Badges | 6061 aluminium (existing) | | | |
| Bridge plate | 6061 aluminium (existing) | | | |
| Rack bar | **stays PA12** | 0.142 | | it clips onto the servo slider; a Ti clip does not flex. Ti only with a screw mount: rack bar v2 |
| Gearbox pod | **stays PA12** | 1.584 | (would be +5.4 g Ti) | antenna 5.5 mm away; metal would short the motor can; carries the isolators |
| Cockpit module | **stays PA12** | 1.676 | (would be +5.7 g Ti) | carries the antenna, XIAO and camera |
| Crash box | **stays PA12** | 0.217 | | absorbs impacts: the safety of the car and of the other cars |
| Skid buttons | **stay PA12** | 0.04 | | wear parts against the track |

**Total added mass in v3.1:** +0.69 g (knuckles + bulkhead), on top of the existing Ti rims.

### "Premium look" without metal near the antenna

- **Pod and cockpit:** MJF PA12 vapour-smoothed in satin black, with laser-marked text. A non-conductive metal-look finish is possible: PVD-look paint, tested for RF before use.
- **Shells:** no chrome and no metallic paint near the antenna zone (rear glass / roof behind the cockpit).

## v4.0 (2026-12-24)

The Ti front bulkhead and the sheet bridge plate became one CNC 6061 part, and the worm cover became the CNC 6061 motor cage. Aluminium, not titanium, for the cage: it conducts heat about 20 times better (6061 ~167 W/mK, Ti-6Al-4V ~7). Everything else in this plan stands. See `CHASSIS_V4.md`.

## League (proposal)

- **Spec class:** the same materials for everyone, a minimum car weight with ballast in a fixed pocket, and the spec tyre.
- **Open / home:** anything goes.

## Retail safety (flag for an attorney / regulatory review)

- **N52 magnets:** a serious swallowing hazard, and in the EU and US a toy regulatory issue. They must be fully encapsulated and not removable without a tool.
- **1S LiPo:** charger, protection, transport (UN38.3).
- **Small parts:** age 14+.
- **Standards:** EN 62115 / EN 71 / RED / CE (and FCC in the US). Not verified by me; this needs a professional review.
