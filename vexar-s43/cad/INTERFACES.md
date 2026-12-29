# VEXAR S-43: swap-safe interfaces and spare-parts catalogue

Everything a customer can swap at home is designed so that:
- it goes on only one way;
- it needs at most one tool (the VEXAR 2-pin spanner or a 1.5 hex key);
- it cannot touch electronics.

Coordinates are chassis mm: x back from the front axle, y left, z up from the ground.

## 1. Wheel

Full spec in `WHEELS_TYRES.md`.

- **Swap:** remove the M2 thin hexagon nut (4 mm socket), pull the wheel off, fit the new one, tighten the nut finger-tight plus 1/8 turn, with threadlocker 222.
  - Front: bearings live in the rim. A new rim comes with new bearings.
  - Rear: hex 4.05 AF drive, so the rim cannot slip.
- **Safety:** the M2 thread end shows 0.15 mm past the nut (owner 2026-12-24: plain thin hexagon nut in place of the big cap nut). Left and right wheels are the same part; the nut is the same on all 4.
- **Open (not verified):** whether the rear nut can back off under drive torque. Right-hand thread on both sides: the left rear tightens under forward drive, the right rear could loosen. A thin plain nut does not lock by itself: use threadlocker 222 on all four until it is tested.

## 2. Tyre

- OD 16.0 ±0.1 (WR-1, since 2026-12-28; 15.0 on the older shells), width ≤ 5.5, ID moulded 12.9 for the 13.2 rim of WR-1 (10.7 for 11.0).
- **Swap:** roll off and roll on. Race: a drop of CA on the bead.

## 3. Shell (body)

**Designing your own shell:** the full kit (keep-out STL, swept tyres, camera cone, magnet seats, drawing, rules) is in `shell_kit/README.md`.

| Interface | Value |
|---|---|
| Mounting | 4 N52 magnets Ø3×1.5 bonded in fixed printed posts (v4.5) → 4 steel strike discs Ø4.4×0.5 bonded in the shell, gap 0.15 |
| Front magnets | x −9.1, y ±6.6, top fixed at z 17.0 (v4.5) |
| Rear magnets | x WB+10.5, y ±14.0, top fixed at z 17.9 (v4.5): a shell brings its own seats to this height |
| Wheel base | 61.5–66 (the rear pod slides; set before fitting the shell) |
| Width | ≥ 44.5 over the rear arches; arches r ≥ 9.5 about the axle (z 7.1) |
| Ride height | `BODY_DZ` 0.5 above the shell's ground plane |
| Camera | lens x 26.3, z 24.8, 55° h / 43° v, tilt 6° down: the hood must stay under a plane ~9° below the lens; check with the camera script |
| Antenna | no conductive paint, chrome or metal parts within 15 mm of the antenna spine (x 56–72, z 14–24) |
| Lamps | WR-1 shell (v4.6): three LEDs a side at each end. Front y 10.4 / 13.5 / 16.6, z 14.45 mm; rear y 11.1 / 13.9 / 16.7, z 17.0 mm (17.8 until 2026-12-29). The shell has a plain round hole on the axis of each (2.1 mm front, 1.9 mm rear) |
| Wall | ≥ 1.0 (MJF PA12) or polycarbonate 0.5–0.75 (vacuum formed) |
| Mass | proposal: ≤ 12 g for the race class (not measured on a printed shell). Display shells may be heavier (SB03: 19.1 g) |

- **Swap:** lift it off (magnets) and put it on. Nothing to set.
- **Fit check before a shell is sold:** `python shell_check.py <shell.stl> --wb <wb>`. It checks clearance at steer 0 / ±25 with bump +0.75 (≥ 0.3 everywhere), walls (p5 ≥ 0.8), that the mesh is watertight, magnet reach and camera occlusion, then writes `<shell>_check.json` (exit 1 on any FAIL). Real proportions are a separate review (see `SHELLS.md`).
- **Gate status today:** RX-1 "Negev" (VX-SHL-RX1, the original VEXAR shell) **passes**: watertight, wall p5 1.02, tightest clearance 0.65, 10.1 g. The GT-R V2 and SB03 are reference studies only, not for sale. See `SHELLS.md`.

## 4. Spare-parts catalogue (draft SKUs)

Prices and payments are not set (paymentsLive=false). Nothing is published.

| SKU | Part | Variants | Customer swappable |
|---|---|---|---|
| VX-WHL-F / VX-WHL-R | wheel complete (rim + tyre + bearings for front) | by rim design × finish (Ti natural, gold, blue, bronze anodise; PA12 budget) | yes |
| VX-RIM-* | rim only | designs from the design-zone template | yes |
| VX-TYR-SPEC | spec tyre, TPU 88A | black | yes |
| VX-TYR-GRIP | cast PU 35A tyre (home / open class) | colours | yes |
| VX-TYR-SLK / RALLY / RAIN | tread patterns | | yes |
| VX-NUT-4 | 4 centre-lock nuts | teal, black, gold | yes |
| VX-TOOL-SP | 2-pin spanner + 1.5 hex key | | tool |
| VX-BRG-682 / VX-BRG-52 | bearing sets | | workshop |
| VX-SHL-RX1 | RX-1 "Negev" rally shell (original VEXAR design, the default) | Garage raw / Race livery / Signature numbered (`../PRESENTATION.md`) | yes |
| ~~VX-SHL-GTR~~ | GT-R reference shell: a copy of a real car's design, **not for sale** | | — |
| ~~VX-SHL-SB~~ | Impreza SB03: a copy of a real car's design, display study only, **not for sale** | | — |
| VX-KNK-TI | Ti knuckle pair | | workshop |
| VX-SKID | skid buttons | | yes |
| VX-CRASH | crash box | | workshop |
| VX-POD | gearbox pod with motor | | workshop |
| VX-BAT-1S | battery | | yes, with charger notes |

- **"Yes":** a customer does it at home with the supplied tool.
- **"Workshop":** service guide, or send to VEXAR.
- Every SKU passes its interface check (above) before it is listed.
