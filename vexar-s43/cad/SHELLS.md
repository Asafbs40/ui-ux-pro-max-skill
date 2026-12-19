# VEXAR S-43 shells: real proportions

Rule from v3.1 on: a shell is scaled **uniformly** to the real car's proportions. Per-axis squashing to fit the chassis is not allowed; the chassis adapts instead.
- The rear pod slides, which gives WB 59–66.
- The scale for each shell comes from the width the chassis needs (≥ 44.5 over the rear arches).

## Real dimensions (sources)

| Car | L | W | H | WB | Track F / R | Notes |
|---|---|---|---|---|---|---|
| Subaru Impreza WRX STI GD (2004 sedan) | 4415 | 1740 | 1440 | 2525 | 1485 / ~1480 | carexpert.com.au, carsales.com.au, Edmunds |
| Toyota Supra A80 (JZA80, 1993–2002) | 4520 | 1810 | 1275 | 2550 | 1520 / 1525 | vehiclesizes.com, tc-v.com, carsales.com.au |
| Toyota GR Supra A90 | 4379 | 1854 | 1292 | 2470 | 1594 / 1589 | Toyota UK tech spec sheet, carsized.com |

### Scale each shell lands on (width 44.5 over the rear arches)

| Car | Scale | WB | L | In WB range 59–66? |
|---|---|---|---|---|
| Impreza GD | 1:38.9 | 64.6 | 113.5 | yes |
| Supra A80 | ≈1:40.7 | ≈62.7 | ≈111 | yes |
| Supra A90 | ≈1:41.7 | ≈59.3 | ≈105 | yes, near the short end |

## Subaru: SB01 → SB02

The source model `ref/sarubaru_Gen2.stl` is measured against the real car. Relative to its length it is:
- **10 % too wide** (L/W 2.29 against 2.54);
- **11 % too tall**. Its ground line was found twice, from the 150 mm sill clearance and from the 317 mm tyre radius, and both give z 1.06.

SB01 kept the excess width and squashed the height instead. `shell_sb.py` now corrects both (KW 0.903, KH 0.898), with no squash and no hood drop.

| | L/W | H/L | WB/L |
|---|---|---|---|
| Real car | 2.54 | 0.326 | 0.572 |
| SB01 (before) | 2.30 | 0.325 | 0.568 |
| **SB02 (now)** | **2.53** | 0.334 (incl. roof vent) | **0.569** |

Comparison: `out_v2/renders/sb02_proportions.png`.

### Fit (WB 64.6)

No contact at steer 0 / ±25 with bump +0.75.

| Part | Smallest gap |
|---|---|
| rear magnets | 0.68 (designed close) |
| front magnets | 0.79 |
| rear tyres at bump | 1.20 |

### Camera conflict and the race hood

At true proportions the Impreza hood and scoop reach z 25.1, above the fixed lens (24.8). In the 55° view, 52 % of the frame is shell (V2 GT-R: 42 %), and the scoop covers the road straight ahead.

- **SB02:** exact shape. For display, the home kit and sale.
- **SB02R (withdrawn):** race variant with only the hood and scoop lowered (`VEXAR_SB_HOOD=4`). It changes the front too much.

**The real fix belongs to the next chassis revision:** a higher lens. The rule "do not move the camera" stands, so it is not done here.

## Supra

`supra.stl` (228 MB, in the owner's Drive) has not been downloaded. The file is private: the download returns the Google sign-in page, and the Drive connector cannot carry 228 MB.
- Real dimensions for both generations are above.
- When the file is here, it goes through the same procedure:
  1. measure;
  2. correct to the real ratios;
  3. scale by width;
  4. fit and camera check.

## SB03: the Impreza shell that keeps the source surface (current)

SB02 was rejected by the owner ("the Subaru looks very bad"): its voxel / blur / smoothing method melted every lamp, the grille and the panel edges (`out_v2/renders/sb02_surface_problem.png`). SB03 (`shell_sb3.py`) never resamples a visible surface:

1. **Outer skin:** the source's own triangles. The only change is the affine real-proportion map from `shell_sb.py` (1:38.9, WB 64.6).
2. **Hidden cavity:** a voxel solid deeper than WALL 1.3 under the outer envelope, subtracted with manifold3d. Recesses that open to the outside (intake, grille, fog lamps) keep their walls, so there are no holes in the bumper.
3. **Clearance pockets:** the source has inner skins, a floor at the beltline and an engine-bay lid. The camera tower, the antenna and the cockpit went through them. Every chassis part (steer 0 / ±25, wheels also at bump +0.75), grown by 0.8, is cut out of anything that is not the outer skin. The outer skin is the first solid met from the top, front, back and both sides, 1.6 deep.
   - Two exceptions may cut into that band from inside: the crash box (it meets the bumper by design) and the rear magnet columns. The bottom of the rear bumper closed over the studs; now the strike plates land on the inside of the boot lid.
4. **Clean cuts:** everything under z 2.4, and the windscreen opening. The side windows stay closed.
5. **Ride height +0.25:** sill 3.85 above the ground, which is 150 mm at 1:38.9, the real GD figure. It also gives the rear tyres 0.5 at full bump.

Comparison with the source: `out_v2/renders/sb03_vs_source.png`. The sections in `out_v2/renders/sb03_fit_sections.png` show the inner skins with the pockets.

### SB03 fit gate (`python shell_check.py ref/SB03.stl --wb 64.6`, `ref/SB03_check.json`)

| Check | Result |
|---|---|
| watertight | PASS |
| wall (sampled) | PASS: p5 0.96 / p50 1.13 / p95 2.82 mm |
| front magnets | PASS: top z 17.0 (range 14.7–20.7) |
| rear magnets | PASS: top z 25.1 (range 18.7–26.7) |
| clearance, steer 0 / ±25, bump +0.75 | PASS: min 0.51 (rear tyres at full bump); rear magnets 0.70, harness 0.79, front tyre at lock 0.83 |
| mass | 19.1 g PA12 (heavier than the 12 g GT-R proposal; with speed capped, mass is a secondary concern) |
| size | L 113.4, W 50.8 incl. mirrors, top 38.2 |
| **camera** | **65 % of the 55° view is shell, ground visible 0.3 %** |

### The camera: SB03 is not an FPV race shell

At real proportions the Impreza's hood at the cowl is at z 25.1. That is higher than the fixed lens at 24.8, so the camera sees over the hood and the hood hides the road. This is geometry, not a modelling fault, and it cannot be fixed inside the shell without changing how the car looks. SB02R tried exactly that and was withdrawn.
- **Now:** SB03 is for display, the home kit (line-of-sight driving) and sale.
- **For FPV racing, either:**
  - a vacuum-formed clear polycarbonate version with an unpainted strip over the hood, which the camera sees through; or
  - a higher lens in the next chassis revision. "Do not move the camera" stands, so neither is done here.

### Baseline: the default GT-R V2 fails the same gate

Running the gate on `ref/V2.stl` (the reference shell everyone drives) gives:

| Check | Result |
|---|---|
| watertight | **FAIL** (a reference mesh, not a print file) |
| wall | **FAIL**: p5 0.44 (thin spots) |
| clearance | **FAIL**: front tyre 0.25 at full lock plus full bump (the gate wants 0.3); LEDs 0.33, cockpit 0.36 |
| magnets | PASS |
| camera | 42.5 % |

Before V2 is sold as a printed part it needs three things:
1. a watertight print file;
2. walls of at least 0.8;
3. a 0.1 mm arch trim at the front, or a steering limit at full bump.

These are open items; nothing has been changed on V2.

**Attempt at an automatic print file (`shell_v2print.py`, rejected on looks):** voxels at 0.1 mm, a 0.2 mm closing, inward-only thickening, thin features grown to 0.8, arch trim, and the skin snapped back onto the original surface. The output was watertight and passed the gate (min gap 0.33, walls p5 0.84, 15.1 g, 45 % camera coverage). But the 3D render showed lumpy pillars and window frames, filled-in headlight recesses and noisy sills. That is not the GT-R, so the file is not kept.

**Conclusion:** V2 is a display mesh. A print-ready GT-R needs a manual mesh repair (Blender / Meshmixer: close the open edges, join the pieces, thicken the wing, pillars and vent slats by hand) or a rebuilt surface, then the gate. Until then, V2 stays the shell for the model, the renders and the simulation. The default in `s43v2.py` is unchanged.

## History: SB02 / SB02R (rejected)

- **SB02:** the proportions and the fit numbers above were valid, but the surface was not.
- **SB02R (race hood):** changed the look of the front. Withdrawn.
