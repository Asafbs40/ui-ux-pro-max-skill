# VEXAR S-43: Manufacturing by 3D printing (plastic, rubber, metal), v2.9

Done with the skills additive-manufacturing, prepare-print-model, 3d-printing, elastomer-design,
rubber-engineering, investment-casting, dfm-review, plus our own check script `cad/dfam_check.py`.
The script builds every printed part from `s43v2.py`, exports an STL, and measures wall thickness by
casting rays inward from 4,000 points on the surface of each part.

## Process per part

| Material | Process | Parts | Min wall / min hole (rule) | Finish |
|---|---|---|---|---|
| Plastic | **MJF PA12**, dyed black, vapour smoothed | pod_housing, cockpit_module, crash_box, front_bulkhead, knuckles, rack_bar, skid_buttons | 0.8 / 1.5 mm | satin, bead blast before smoothing |
| Plastic, fine | **SLA tough resin** (teal) | wheel caps + letters, bump collars (recommended, see below) | 0.3 / 0.5 mm | paint, clear coat |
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

## Still open (not fixed in this round)

- **bump_collars:** walls 0.4–0.6 mm, below MJF. Print in SLA tough resin (min 0.3), or turn in brass.
- **pod_isolators (pod_grommets):** 0.6 mm thick in TPU, below the printed-TPU minimum. Use stock silicone washers, Shore 40–50A, 0.5–0.8 mm, punched from sheet. Do not print them.
- **knuckles:** 0.70–0.75 mm at the Ackermann arm. Borderline on MJF (HP accepts 0.5–0.7 locally). Order a test print, or thicken to 0.9.
- **pod_housing:** 0.5 mm at the cheek-to-well join and in the shim pocket (x 58–63). That makes 24% of the sampled points below 0.8. It needs a focused DfAM redesign of the pod, or a move to SLA tough resin.
- **Caps and letters:** relief 0.04–0.12 mm, below even SLA (0.3). Print raised at least 0.3, or pad-print / laser-mark them. PA12 laser marking is already in the plan.
- cockpit_module: a sharp edge near the antenna spine (1.5 mm² below 0.05 mm). Negligible, but worth a fillet.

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
