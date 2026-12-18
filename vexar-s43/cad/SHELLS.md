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

## Status: SB02 / SB02R are NOT acceptable yet (surface quality)

The owner reviewed it: "the Subaru looks very bad". A solid render (`out_v2/renders/sb02_surface_problem.png`) confirms it.
- **Cause:** the shell method inherited from SB01. It voxelises at 0.25 mm, applies a gaussian blur, runs marching cubes and smooths with Taubin. That melts every crisp detail of the source: lamps, grille, scoop and panel edges.
- **Valid:** the proportions and the fit numbers above.
- **Not valid:** the surface.
- **SB02R (race hood):** this also changes the look of the front, which is exactly what the owner wants to avoid. It is withdrawn.

**Next method (to do):** keep the source's own outer triangles unchanged.
1. Scale them by the proportion correction.
2. Use a voxel solid only for the hidden inner cavity, subtracted with a mesh boolean (manifold3d), so nothing visible is resampled.
3. The source is not watertight, so it needs a repair pass first.

If the source detail is too coarse even then, a better Impreza GD model is needed.

**Camera:** this conflict is still open. The true-proportion hood reaches z 25.1, above the fixed lens at 24.8. Options for the next chassis revision are a higher lens, or a hood made as clear lexan with the paint masked.
