# VEXAR S-43: Manufacturing by 3D printing (plastic, rubber, metal), v2.9

Done with the skills additive-manufacturing, prepare-print-model, 3d-printing, elastomer-design,
rubber-engineering, investment-casting, dfm-review, plus our own check script `cad/dfam_check.py`.
The script builds every printed part from `s43v2.py`, exports an STL, and measures wall thickness by
casting rays inward from 6,000 points per part, sampled in proportion to face area, so the result is
a **share of surface area** (v2.9b; a plain triangle count over-weighted the finely meshed engraving).

## Process per part

| Material | Process | Parts | Min wall / min hole (rule) | Finish |
|---|---|---|---|---|
| Plastic | **MJF PA12**, dyed black, vapour smoothed | pod_housing, cockpit_module, crash_box, servo_clamp, harness_lid, rack_bar, skid_buttons | 0.8 / 1.5 mm | satin, bead blast before smoothing |
| Plastic, fine | **SLA tough resin** (teal) | wheel caps (eagle engraved 0.3, paint-filled) | 0.3 / 0.5 mm | paint, clear coat |
| Not printed | turned brass / stock silicone / pad print | bump collars (brass, Ø3.2 rod), pod isolators (silicone 40A washers), tyre sidewall wordmark (pad-printed) | n/a | n/a |
| Rubber | **TPU 85A** (SLS/MJF, e.g. Ultrasint 88A) or **cast urethane/silicone** in an SLA mould | tyres, pod isolators | 1.0 / 1.5 mm (printed TPU) | matte |
| Metal | **SLM/LPBF Ti-6Al-4V** | 4 rims | 0.4 / 0.5 mm | bead blast, polished lip |
| Metal from stock | cut / filed / lathe | axles, kingpins, plates (6061), brass bushes | n/a | brushed |

## What was found and fixed in v2.9

| Part | Finding | Fix | Check |
|---|---|---|---|
| **pod_housing** | The "one-piece" gearbox came out as **two loose bodies**: the motor tube ended 1.1 mm before the gear well | Tube extended into the well | 1 solid (was 2), no overlap with any part |
| **pod_housing** | The **wall behind the worm thrust ball was 0.3 mm**. The worm is self-locking, so a rear hit pushes straight onto that wall | Wall 1.2 mm, below the tail badge | no overlap with tail_badge/worm_cover |
| pod_housing | Gear-well wall on the cell side 0.4 mm | 0.8 mm | as above |
| **front_bulkhead** | Legs 2.0×1.8 with a Ø1.5 hole: **walls 0.15–0.25 mm** | Legs 3.2×3.2, walls 0.85 | 2nd-percentile wall 0.87; no overlap at 0° / ±25° steer |
| cockpit_module, rack_bar | Zero-volume debris solids left by the booleans: a non-manifold STL that a print service would reject | `drop_slivers()` | cockpit now 1 body |

Mass: +0.2 g (pod +0.12 cm³, legs +0.075 cm³ of PA12). The car is still about 55 g.

## v2.9b: the open items, closed

| Part | Finding | Fix | After |
|---|---|---|---|
| bump_collars | walls 0.4–0.6 | **turned brass top-hat collars** from Ø3.2 rod, 4° top filed in a jig (pocket depth unchanged, spring preload unchanged) | not printed |
| pod_grommets | 0.6 TPU | **stock silicone washers 40A, 0.6**, punched from sheet | not printed |
| knuckles | 0.70–0.75 at the arm | body 3.4×3.4, walls 0.9 | 0% below 0.8 |
| pod_housing | side window was a planar slice through the bore: 0.6 rail + knife edges | 4.3 mm tall radial window over the whole can, lands ≥0.85 | |
| pod_housing | floor 0.5, tube bottom over the shim pocket 0.53, gear-well front 0.6, back wall over the tail plate 0.3, 0.3 fin past the flat face, MR52 shoulder 0.45 | floor 0.8, tube Ø10.8 (0.83), well front 0.8, back wall 0.9, tube ends at the flat face, shoulder 0.85 | 10.8% → **2.4%** of area, still 1 solid |
| crash_box | 0.15 lip in front of the lamp-board slot, 0.6 floor | open rabbet (board bonded), floor 0.8; lamp board 0.2 shorter, LEDs unchanged | 11% → 0.6% |
| cockpit_module | legs Ø2.2 round Ø1.1 pilot (0.55), XIAO cradle 0.75, antenna spine 0.58 beside the coax groove | legs Ø2.8 (0.85), rear pair and PCB holes moved 56.2 → 56.5 to keep 0.1 off the cell; cradle 0.9; spine 3.0 wide (0.88) | 0.6% |
| rack_bar | 1.4 wide round Ø0.8 rod holes (0.3) | 2.4 wide, ends +1.2 (0.8) | 0.5% |
| wheel caps | eagle relief 0.12 | engraved 0.3, paint-filled | see below |

Interference check at 0° / ±25° steer after all changes: no new contact. The known ones remain: antenna flex on the
deck 0.003 mm³, XIAO harness 0.04, rear lamp leads 0.013, axle pressed into the knuckle, and the tie-rod wire
modelled at the rack's mid-height (a modelling simplification: the real Z-bend sits on top of the bar).

## Still open

- **pod_housing 2.4%:** (a) the edges of the top slot are 56° wedge corners on the tube, not walls; (b) a **0.6 partition between the motor can end and the gear well**, set by the can length and the 0.21 wheel clearance. Below the 0.8 guide, so check it in the first test print.
- **Wheel caps:** the islands between the eagle strokes are 0.06–0.09 wide, so the detail will soften in SLA. That is cosmetic, not structural. Simplify the eagle for the cap, or laser-mark it.
- front_bulkhead and rack_bar export with a few non-manifold edges from the fillet mesh (the CAD solids are valid). Export the STL from the STEP at the print service.

## Rubber: printed TPU vs cast tyres

- Printed TPU 85A is quick and good for tests. Measured μ ≤ 0.9 on our track, which is what the firmware assumes (`MU_EST 0.9`).
- **Cast urethane or silicone tyres, Shore 30–40A, in a two-part SLA mould with vents**, grip more (μ ~1.1–1.3). The bead then needs a groove on the rim.
- **This changes the car's dynamics:**
  - The rollover limit (~1.25 g) gets closer to the tyre's grip limit.
  - The deceleration limit in the firmware has to be retuned: `MU_EST`.
  - Do not switch to soft tyres before measuring μ on track and rerunning `drive_sim.py`.

## Metal

- **Ti rims:** pass. Minimum wall 0.5 mm against a 0.4 mm rule.
- Machine the bearing seats after printing; LPBF gives ±0.05–0.15 mm. Bead blast and polish the lip.
- **Not worth printing in metal:** knuckles, gearbox. PA12 is stiff enough at 55 g, metal would add rotating and unsprung mass, and it costs 10–20× more.
- **For a series of 100+:** investment casting with SLA patterns (castable resin), in 6061 or bronze, for badges and plates. Below 100 units, SLM or machining from sheet stays cheaper.

## Ferrari / Porsche level: what is still missing (no fabricated data)

- A first article with measurements: a test print of the pod and the knuckles, measured with a caliper against the CAD, plus a tolerance stack for the worm centre distance (tolerance-stackup).
- Bench tests: worm thrust on the new wall (push-out load), and the creep of PA12 screws after 2 weeks.
- A visible-surface check: equal gaps between panels (0.3 ±0.1) and no visible knife edges. These need renders under a striped light ("zebra") on the actual shell, which has not been done.

## v4.7: seat for the timing sensor (2027-01-01)
- `harness_lid`: a pocket with a 1.0 wall in front of the camera for the TSSP77038, face up through the windscreen opening. `cockpit_cover`: wider wiring windows for D8, 3V3 and GND. **Do not print the earlier files of these two parts.** No other print changed, the camera did not move.
- `harness_route.py`: the left row of the XIAO (D0 to D5) was drawn the wrong way round. D0 sits next to the USB socket, which faces the rear. All routes were searched again. The pads are labelled on the board, so wiring by label was always right.
- Checked: assembly order (as before, the pod goes on before the cockpit), walls, shell gate, and the sensor stays 8 degrees below the camera picture.
- Not checked: the real sensor in the real pocket. Measure it first.
