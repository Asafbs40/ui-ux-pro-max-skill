# VEXAR S-43 Atelier: the chassis as a luxury object (v3.3, metal plate v3.4)

> **Brand v2 (owner, 2026-12-22) supersedes the brand colour and mark below.** Wherever this page says eagle, read the Apex V emblem. Wherever it says teal (`#268E93`), read: the cover fills are silver V, volt swoosh and coachline, and blue swoosh; the wheel nuts are signal-blue anodised; the tyre letters are volt. The underside checker streaks are now the lockup swooshes. The materials, finishes and the "one hero mark per view" rule stand. See `../brand/BRAND.md`.

**v3.4 (owner: "I prefer the lower chassis to be metal, not PCB"):** the structure is now a 0.9 mm 6061-T6 plate, hard black anodised, with a 0.1 polyimide film and a 0.6 mm 4-layer board on top that still carries the wiring. The underside lockup moves from immersion silver on the PCB to engraving through the anodise (bright aluminium). The stack, the RF and shorts reasoning and what is not verified are in `README_v2.md` (v3.4).

Owner, 2026-12-19: "improve the chassis and how it looks, with more serious branding; think luxury product meets sport."

The idea: **a watch movement on wheels**. A fine watch shows its mechanism but never its wiring. It uses few materials, gives each finish a meaning, and carries one signature.
- Applies `../PRESENTATION.md`: the juice stays (latency, fairness, grip, camera); this is the glass.
- Every number below is measured in the CAD (`s43v2.py`), not estimated.

## 0. What was already decided (constraints first)

| Constraint | Source | What it forced |
|---|---|---|
| The camera is fixed (x 26.3, z 24.8, tilt 6°) | owner rule | the cover starts behind the camera cradle (x 32.8); nothing in the FPV view changed |
| Antenna keep-out: no metal over the U.FL, the coax or the element | `esp32-emc-and-enclosure` | the cover is **PA12, not aluminium**, although aluminium would read more "luxury" |
| Heat: the ESP32-S3 plus camera dissipate about 0.5 W under the shell | `esp32-emc-and-enclosure` | the cover is a tunnel: open front and rear, louvres over the shield, 0.9 mm air over the USB-C and 1.9 mm over the shield |
| USB-C charging and BOOT/RESET must stay reachable | firmware flashing | the rear is open for the plug; two Ø1.0 pin holes over BOOT and RESET |
| The RX-1 shell must still fit | `shell_check.py` | 0.62 mm minimum gap from the cover to the shell (the gate asks ≥ 0.3) |
| MJF limits: wall ≥ 0.8, engraved strokes ≥ 0.5 | DfAM | 0.8 wall, eagle 8 mm wide, coachline 0.6 wide, debossed 0.25 |

## 1. What changed in v3.3

**Before:** the chassis read as a development kit. The bare XIAO board with gold castellations, the blue XIAO PCB, a silver battery pouch, yellow kapton, a white connector, bright nuts on black studs, and a second eagle on the deck badge next to nothing else.

**After:**
1. **Cockpit cover** (`cockpit_cover`): MJF PA12, dyed black, vapour-smoothed satin, 0.8 wall, **0.52 g**.
   - Soft R1.5 crown, like a bonnet.
   - The chassis' **one hero mark**: the eagle, 8 mm, debossed 0.25 and filled with teal enamel.
   - A 0.6 mm teal **coachline** around the top, the classic luxury car line.
   - 5 louvres over the hot end of the board.
2. **Antenna coax re-routed** to start at the real U.FL (the old drawn path started 15 mm away). It is dressed along the board edge above BOOT, under the cover, and still reaches the spine.
3. **No stray colours.**
   - The battery is re-wrapped in matte black PVC shrink, with a silver foil label.
   - The PCM is under black kapton; the cell connector is black.
   - The magnet nuts are black zinc.
   - The rear hex hubs are nickel-plated brass.
4. **Deck badge:** the VEXAR wordmark instead of a second eagle. Rule: one eagle per view.

**Unchanged:** latency path, mass balance (+0.53 g in total, 0.52 cover + 0.01 paint), camera, steering, suspension, gearbox and the fairness rules. All tiers carry the same cover.

## 2. CMF: three metals, one black, one accent

Each finish has a meaning, so the eye reads the car as a system.

| Finish | Meaning | Parts | Render hex |
|---|---|---|---|
| **Polished** metal | the parts you touch and turn | Ti rims, Ti centre-lock nuts (teal anodised), A2 socket screws | `#d9dce0`, nuts `#268E93` |
| **Bead-blast titanium**, warm satin | structure | SLM Ti-6Al-4V knuckles and front bulkhead | `#8e8b85` |
| **Brushed 6061**, cool | information: plates that carry words | bridge plate (No. 001), deck badge (VEXAR), worm cover (S-43), tail badge (AEQUITAS) | `#6f747b` brushed |
| **Satin black** | everything else, so it disappears | PCB mask, all PA12, the cover, wires, kapton, connectors, shrink wrap, black-zinc nuts, black-oxide studs | `#141517`–`#1d1e22` |
| **Teal**, the only colour | the brand, in at most three places per view | cover eagle + coachline, wheel nuts, tyre wordmark | `#268E93` |

Not allowed: gold, blue, yellow, white plastics, a second accent colour. Hidden functional brass (kingpin bushes, worm) is fine: it is never seen.

## 3. Brand hierarchy: each mark has one job

| Level | Mark | Where | Process |
|---|---|---|---|
| Hero | eagle | cockpit cover (chassis); hood and tail (RX-1 shell) | deboss 0.25 + teal enamel fill |
| Name | VEXAR wordmark | deck badge, antenna spine, tyre sidewalls, RX-1 wing | laser engrave / deboss / pad print |
| Model | S-43 | worm cover, underside | laser engrave / exposed silver |
| Identity | No. 001 | bridge plate (front, visible), underside | laser engrave / exposed silver; this is the Car Passport number |
| Value | AEQUITAS | tail badge | laser engrave |
| Lockup | eagle + VEXAR + checker streaks | underside, 25 mm | exposed immersion silver (PCB) |

Rules:
- One hero per view.
- Never the lockup and the eagle in the same view.
- A mark appears only where a real process can make it.

## 4. Three glasses, one juice (`../PRESENTATION.md`)

| Tier | Cover finish | Plates | Extra |
|---|---|---|---|
| Garage | satin black, eagle debossed without fill | laser engraved | — |
| Race | satin black, teal enamel eagle and coachline | laser engraved | — |
| Signature | hand-polished piano-black lacquer, teal enamel | No. plate hand-finished | Car Passport, display plinth |

- The mass difference between tiers is paint only, under 0.05 g.
- Race performance is identical (AEQUITAS).

## 5. Checks done (v3.3)

| Check | Result |
|---|---|
| Cover vs every chassis part (steer 0) | no overlap |
| Re-routed coax vs every part | only the plug seated in the U.FL (intended) |
| Cover to the RX-1 shell | 0.62 mm minimum (gate ≥ 0.3) |
| Cover mass | 0.517 g PA12, fill 8.0 mm³ |

## 6. Risks and open items

- **R1: AEQUITAS tail badge (aluminium) near the antenna element.** This predates v3.3; the EMC skill flagged it. The measured distance is in `README_v2.md` v3.3.
  - Test at the first print: RSSI and range with the badge on and off.
  - Fallback: a PA12 badge with a silver-foil print.
- **Cover retention:** two snap clips on the cradle walls are not drawn yet (next: the `snap-fits` skill).
- **Legibility:** whether the 0.25 deboss survives vapour smoothing, which rounds about 0.05–0.1 mm. A print is needed.
- **Temperature under the cover:** measure the shield temperature with the shell on, after a 5-minute race.
- **The owner's approval** of the cover form.

## Wiring in the model (v3.3, owner: "I don't see wiring between the ESP, the battery, the LEDs, the motor, the servo")

The PCB chassis **is** the wiring loom. `pcb_route.py` holds the net list and a grid router. It writes `pcb_routes.json`, and `s43v2.py` turns it into copper parts.

**Copper parts**
- `cu_top_*`: F.Cu traces and pads on the core, under the black mask, one part per net.
- `cu_in1_gnd_plane`: the GND plane.
- `cu_in2_bat` / `cu_in2_vsys`: the power layer.
- `cu_vias_*`: the vias.

**Board**
- 4 layers, 1.6 mm. Signals 0.2 mm, motor 0.6 mm. Clearance 0.2 Cu and 0.3 to the edge and holes.
- Router result: all nets routed, `issues: none`.

**XIAO harness**
- 8 separate 30 AWG silicone wires (Ø0.5): `wire_h_GND/BAT/D0..D5`.
- D0–D5 come from their castellated pins; BAT and GND come from the back pads.
- They leave through the cockpit cover's wiring window (left wall), pass the widened deck notch (x 32.4–50.2), and land on the pad strip on the left sill (x 33.0 + 1.27 k).
- D1 rides the outer row because it crosses D0.
- Colours follow the net: GND black, BAT red, D0 white (front lamp), D1 yellow (servo), D2/D3 blue/violet (DRV8833 AIN1/2), D4 orange (rear lamp), D5 green (battery sense).

**Leads now end on their pads**
- servo → (20.2, 9.6);
- motor → M1/M2 (35.9, −12.0), re-routed in front of the pod wall;
- rear lamp → LR (35.9, −13.0).
- The LED 220 Ω resistors moved onto the lamp boards.

**Render**
- `{"wiring":1,"xray":"pcb_chassis|cockpit|pod_housing|crash_box|battery"}` shows the nets glowing in their colours.

**Check (all wires against all parts)**
- The harness wires touch only their pads.
- Remaining contacts are intended: the coax on the XIAO's U.FL, the battery leads leaving the cell, the motor leads on their tabs.

**Not verified**
- This is a concept route, not a KiCad layout: no DRC by a fab tool, no impedance or current-density check beyond the widths above.
- The TPS63802 still has no defined load (see the power finding in README_v2).
