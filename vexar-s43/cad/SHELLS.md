# VEXAR S-43 shells

## WR-1: current default (2026-12-24)

![WR-1](../out_v2/renders/wr1_white_hero.jpg)

Owner: "I want the shell to look exactly like this, only without Subaru's symbols" (photos of the 1999 WRC car). `ref/WR1.stl`, generator `shell_wr1.py`.

| | Value |
|---|---|
| Size (2026-12-28) | 105.2 x 43.5 x 29.3 mm (44.0 over the rear wheel nuts), top at z 32.7 |
| Scale | 1:41 (24.4 mm per metre), so the body meets the chassis' wheelbase (61.5) undistorted |
| Rear lamp holes (owner, 2026-12-29) | 0.8 mm lower, in the middle of the panel between the tail line and the bumper edge; the lamp carrier and its LEDs went with them |
| Mass | 10.2 g PA12 (calculated) |
| Wall | p5 1.00, median 1.34 mm (v4.5, JLC MJF rule 1.0) |
| Colour | plain white; no grooves or painted lines on the curves. Multi-colour prints in ASA: `PRINT_COLOUR.md` |
| Curves (owner, 2026-12-29) | bonnet step, shoulder over the wheels, tuck and wing crease 0.2 to 0.4 mm sharper, as shape only, so a one-colour shell reads well (`FORM` in `shell_wr1.py`, `FORM=0` = before). Arch lips and width did not move |
| Name on the tail | VEXAR alone, no emblem (owner, 2026-12-29): 16.5 mm wide, letters 3.8 mm high, strokes 0.7 to 0.8, gaps 0.7, 0.55 mm proud, on the line of the lamps |

- **Proportion fix (owner, 2026-12-28: "something is not proportional, something in the bonnet", plus a violet line on the side view).** Our side, front and plan pictures were laid over the owner's six-view picture, wheel centres on wheel centres. What was wrong, and the fix:
  - tyres too small for 1:41 (15.0 where about 16 is right) and arches 0.43 mm above the axle. Now 16 mm tyres, arches centred on the axle. Road at z -0.5; plate, axles and camera did not move;
  - bonnet fell away to the sides like a mound, so the vents drooped. Now flat across and rolling down only at the edge (`HOOD_FLAT`); vents level;
  - scoop sat 3 mm too far back against the screen, with a thin slit. Now further forward and taller;
  - shoulder line (violet line): it was up to 0.7 mm low over the front wheel and only level 0.5 m (12 mm) further back. `SHOULDER` now reaches its height at the front axle and stays level to the tail;
  - nose 1.1 mm short with corners too round, lamps too low and thin, lower body ending 1 mm too high, side glass too low under the roof, mirrors bulky: all corrected.
  - second pass the same day (owner's blue lines on the front and side views): the bonnet was still a dome across, falling to the wings. `DROP` cut from 0.050-0.062 m to 0.012-0.026 m over the front axle, vents now level, lamps rise towards the outside as in the picture. The front arch flare fades out over 0.46 m (was 0.27): it used to draw a line that dived from the door into the arch. The nose is 0.4 to 0.6 mm fuller than the picture on purpose, for a softer fall;
  - side intakes (owner's blue line): moved back 5 to 7 mm along the rear arch, leaning further back, running out to a point at the bottom; shorter blade.
  - First pass: side outline against the picture from the lamp to the front of the scoop: within 0.15 mm at the 8 points checked. The roof stays lower than the picture by the owner's earlier request, and the bonnet's rear edge and screen follow it down.
- **Measured:** side and front three-quarter, from two photos whose cameras were solved together (1.5 px error). **Not measured:** rear face and plan view, which are not in the photos and are drawn from the car type.
- **Roof:** 1.4 mm lower than the photo, at the owner's request. The limit is the camera (top z 29.6).
- **Form (owner's pictures, 2026-12-24).** Curves are shape, not drawn lines. Bonnet, cabin width, rear screen and wing were set by laying our plan, front and rear views next to the owner's six-view picture:
  - bonnet: one calm bulge whose edges run straight from the inner lamp corner to the foot of the screen (`bonnet_form()`), near-rectangular vents with a raised rim and one blade, a wide short scoop;
  - rear screen: wider towards the boot, with five louvres. Each is a real 0.9 mm step (`lou_zone()`). It is closed, not an opening;
  - wider cabin and wing; wider, shorter roof vent.
  - bonnet slope and nose (owner, 2026-12-24, second pass): the top line was measured from the side picture with both wheel centres laid on ours. The bonnet now climbs about 10 degrees (was about 5.5) and the nose is 3.8 mm shorter, as in the picture. Our whole line sat 1 mm lower than the picture's, evenly, so that it meets the lamps and the belt line;
  - shoulder line (owner's red line): `SHOULDER` runs from the lamp over the front arch and along the door in one calm rise. No hump at the mirror;
  - Not copied: headlamps, bumper blades and exhaust are not modelled.
- **Side intakes, both sides:** the door skin rolls inwards to a tall leaning slot, a frame flush with the body behind it, one blade. Open right through: air to the motor on the right, to the electronics on the left. The cooling effect is not measured (`side_intake()`, `si_solids()`).
- **Wheels a little proud of the arches (owner, 2026-12-29):** each wheel stands 0.5 mm further out than the zero line below: `TRACK_F` 37.56, `TRACK_R` 38.88, tyre faces at 21.53 and 22.19 mm, 44.4 mm over the tyres. The body did not get wider. Steering scrub 4.9 -> 5.4 mm: the servo works about 10 % harder than before (calculated, **not tested**).
- **Front arch closer to the tyre (owner, 2026-12-29):** opening radius 9.83 -> 9.50 mm (rear 9.13). The round tyre shoulders allow it; at full lock and full bump 0.33 mm are left (rule 0.3). With the wheels on the zero line it could have been the rear's 9.13; standing 0.5 proud costs the rest.
- Until 2026-12-29: **Wheels on the zero line (owner, 2026-12-24):** the tyre's outer face is level with the arch lip at the top of the arch, front (21.03 mm from the centre line) and rear (21.69). `TRACK_F` 36.56, `TRACK_R` 37.88. The lip keeps its natural curve, so the tyre is up to 0.15 mm proud of it, or behind it, elsewhere. A hidden bevel behind the front lip gives the steered tyre room at full bump.
- **Chassis changes for it:** front track 33 -> 36.56 mm, rear 37 -> 37.88, left shoulder of the cockpit cover leans in, 15-spoke rims, thin M1.6 hexagon wheel nuts. The camera did not move. The wider front track raises the steering scrub from 3.1 to 4.9 mm: the servo works about 57 % harder than at 33 mm and 19 % harder than at 35 (calculated in proportion to scrub, **not tested**). If the steering feels slow on the first car, bring the front track in first.
- **Colours are pictures only:** metallic blue body, white rims, dark bonnet panel, scoops, wing, mirrors and splitter (`render/studio_wr1.py`, `LOOK=blue|white`). The printed part is one plain colour; the dark parts need paint or film. The earlier team and signature pictures (`wr1_team_hero.jpg`, `wr1_signature_hero.jpg`) show the shell before this redesign.
- **Legal hold:** this is a real car's design. Removing the badges does not clear it. Not to be sold or published until the attorney clears it or a licence exists.
- **2026-12-29, front and rear emblem after the owner's picture** (`render/wr1_front_2026-12-29.jpg`). Only the front bumper, grille, headlamps, bonnet openings and rear emblem changed; old and new skin fields were compared on a 0.3 mm grid: no cell differs anywhere else. The picture's camera is the one of our own `s_front` view, so its outlines were read back to shell coordinates.
  - Bonnet openings measured against the bonnet (picture / before / now, share of its length): outer vents 34 / 36 / 34 %, inner 20 / 20 / 19 %, intakes 24 / 11 / 24 %. The inner pair and the intakes sit 5 mm further back than in the picture: the front magnets are where the picture has the inner vents.
  - The dark lamp panels, honeycomb and slats are dark in pictures only; in one-colour print they read by their depth.
- **2026-12-28, front, side openings and tail after the owner's pictures:** see `CHASSIS_V46.md`, "Shell outside". What the notes above say about bonnet vents, the wide scoop, the roof vent and the wing is history.
- **Gate:** `python shell_check.py ref/WR1.stl`. Result: PASS on 2026-12-28 with the new front and tail: wall p5 1.01, smallest gap 0.30 mm (rear pod), every other part 0.39 or more, camera view 44.4 % covered. Earlier the same day: wall p5 1.02, smallest gap 0.37 mm (plate edge), front tyre 0.67 at full lock and full bump, rear tyres 0.53, camera view 45.5 % covered. Earlier: PASS on 2026-12-27, smallest gap 0.40 mm (crash box), front tyre 0.70 after the front arch opening was widened 0.45 mm all round (`R_FRONT`) — before that, on 2026-12-24: 0.33 mm (camera module), tyres 0.37 in steering and full bump, camera view 43.2% covered (37.3% before the steeper bonnet) (GT-R reference about 42%)
- Nothing has been printed or driven yet.


## RX-1 "Negev": the original VEXAR rally shell (parked, v3.4)

v3.4 (owner notes, 2026-12-19): a muscle-car-spirited face, a supercar-spirited rear (v3.4e: dark falcon-eye lamp sockets, a wide black diffuser), no wing (ducktail), never wider than the wheels, crisp flares, scoops on the roof, hood and rear flares, a profile cut at 4.3–5.0, tight elliptical arches, and the white/teal VEXAR livery. Each note was taken as inspiration, never as a copy of a car; the list with the reasons is in the `shell_rx1.py` docstring and `README_v2.md`.

Owner, 2026-12-19: "if you change the shell, make it a shape that does not infringe copyright: invent something that fits us, drawing on real rally cars."
- The GT-R V2 and the Subaru SB01–SB03 reproduce real cars' protected designs, and V2 is a third-party model.
- None of them can be sold or built into the brand (`../PRESENTATION.md`, rule 5).
- RX-1 is drawn from scratch by `shell_rx1.py` around the S-43 chassis.

### Ideas taken from rally (practice, not any car's look)

| Idea | Where it comes from | RX-1 version |
|---|---|---|
| Short overhangs, raised nose and tail | Group B and Rally1 approach/departure angles | underside rises to z 6.5 at the nose, 7.0 at the tail |
| Pumped arches over wide tracks | Group A homologation flares | fenders follow the arch, ±22.4 front / ±23.0 rear (46 mm) |
| Steep screen, short fastback hatch | compact rally hatchbacks | screen 38°, fastback to a wing deck |
| Roof scoop | classic rally cabin cooling | raked scoop on the roof, roof-edge lip |
| Hood louvres | Rally1 / WRC heat extraction | 2 × 4 slots where the hood stands clear of the chassis |
| Big wing on endplates, diffuser fins | Rally1 aero | cambered blade at 6°, raked endplates, 5 fins |
| Mud flaps | every gravel car | behind all four wheels |

**VEXAR's own:**
- a chevron "V" intake recess (the eagle's V);
- the brand in the surface: a debossed chrome eagle on the hood and on the tail, and the VEXAR wordmark on the wing (reads from behind);
- slot headlamps exactly where the chassis LEDs sit, with a second lamp beside each;
- a full-width rear light bar around the tail-lamp slots;
- door, handle and fuel-cap details sized for MJF (≥ 0.4 mm).

**No real car's grille, lamp graphic or glasshouse shape is used.**

### Method
1. The outer skin is the marching-cubes surface (0.15 mm) of a designed signed-distance field.
   - Every blend radius is chosen on purpose (0.1–1.5 mm).
   - Nothing is traced or resampled from a real car, which is what made SB01/SB02 and V2_print look bad.
   - The mesh is closed by MeshFix and then simplified with manifold3d (0.012 mm).
2. The inside is `shell_sb3.cavity()`.
   - The hidden volume deeper than WALL 1.35 is removed.
   - Clearance pockets (0.8) are cut around every chassis part at steer 0 / ±25, with the wheels also at bump +0.75.
3. Then the bottom is opened (z < 3.0) and the windscreen is opened in front of the fixed lens. **The camera is not moved.**
4. The cowl sits low and forward, at x 14.2 / z 23.4, so the road shows from about 7° below the horizon.
5. Output files:
   - `ref/RX1.stl`, the print file;
   - `ref/RX1_view.stl`, the display file;
   - `ref/RX1_check.json`, the gate report.
6. Lamp tunnels are cut **after** the cavity, as solid boxes from each LED to the outside.
   - Lesson: a lamp recess cut into the outer skin is closed again by the cavity's protected skin band, and blocks the LED. Cut it after the cavity.

### Results (v7, 2026-12-19): gate PASS

| Check | RX-1 | GT-R V2 (reference) |
|---|---|---|
| L / W / top | 102.4 / 46.0 / 33.9 | — |
| Watertight | yes | no |
| Mass (PA12) | 10.2 g (≤ 12 g race limit) | — |
| Wall p5 / p50 / p95 | 1.02 / 1.20 / 2.16 | thin spots |
| Magnets F / R | 16.7 / 23.8 (in stud range) | 16.8 / 22.4 |
| Tightest part clearance | 0.65 (cockpit module) | 0.33 |
| Road in the camera | 43.5 % (hood line at −7°) | ~42 % (same −7°) |
| Lamp light paths | all clear | — |

### Ground clearance ("does not get stuck")
- Every shell edge is ≥ 3.0 mm above the ground (lowest 3.1). The splitter sits at 4.4, diffuser fins at 3.4; the nose underside rises to 6.5 and the tail to 7.0.
- The lowest point of the whole car is now the chassis crash box (2.30 at x −11.5), not the shell.
- Ramp crest (`out_v2/ramp_check.json`), minimum gap in mm:

| Crest radius | Droop −0.3 | Static | Bump +0.75 |
|---|---|---|---|
| sharp (R 0) | 1.19 | 1.03 | 0.29 |
| R 400 | 1.62 | 1.44 | 0.59 |
| R 1200 | 1.99 | 1.95 | 1.06 |

  With the GT-R the sharp crest at bump touched (−0.63); at R 1200 it was 1.68 / 0.68.
- Not verified: kerbs and loose objects on track, and the printed car.

### Renders
`out_v2/renders/rx1_hero.png` (hero, front 3/4), `rx1_rear.png`, `rx1_hood.png`, `rx1_tail.png`. The livery is vertex paint from `render/paint_rx1.py`: teal body, black roof, wing and aero, chrome marks. The colour edges are still slightly ragged at the roof/deck line; a real livery is a decal or a 2-shot print.

## Licensed-car studies: real proportions (reference only, not for sale)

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

## SB-04W: the 2007 WRC look, at the photo's wheel-to-body ratio (PARKED: owner 2026-12-19, "continue with RX-1 only")

Owner request (2026-12-19): the Impreza as in the owner's photo of the 2007 WRC car, sitting on the chassis with **the car's own proportions, including the body-to-wheel ratio**. Nothing else was touched. The camera may be adjusted only after the shell is approved.

**Reference/display study only, never for sale** (CLAUDE.md): this is a real car's protected design. The livery keeps colours and shapes only. It has no Subaru stars and no sponsor names or logos.

**What changed from SB03**
- **Scale.** SB03 was 1:38.9, a scale set by the chassis width, so our Ø15 tyres looked about 10 % small in the arches. SB-04W is scaled by the wheel instead:
  - the car's 205/65 R15 gravel tyre is 647 mm, against our 15.0, which gives 1:43.1 and WB 58.8;
  - the shortest pod slot is 59.0, so WB is 59.0, which is **1:42.6**;
  - the wheel-to-body ratio is within 0.3 % of the real car.
  - Uniform scale, so every proportion is kept.
  - Size: L 103.6, W 46.4, top 35.2, 14.5 g PA12.
- **WRC arch flares** of 0.8 mm at 1:38.9, which is 31 mm full size. That matches the WRC car's 1800 mm width against the road car's 1740 mm.
- **Roof vent** added.
- Built by `shell_sb4w.py` (output `ref/SB04W.stl`). Livery painted by `render/paint_sb4w.py`.
- Renders: `out_v2/renders/sb04w_front34.png` and `out_v2/renders/sb04w_side.png`.

**Fit gate** (`python shell_check.py ref/SB04W.stl --wb 59`): **FAIL**. This is expected, and it is the next step after approval, not before.

| Check | Result |
|---|---|
| watertight | PASS |
| wall | PASS: p5 0.86 |
| front magnets | PASS |
| rear magnets | FAIL: the boot-lid strike plates sit at the old scale |
| clearance | **FAIL, 0.00**: the inner pockets were cut at 1:38.9, and the rear tyres at bump touch the arches |
| camera | 53 % of the view covered |

**The physical conflict the owner has to decide on.** At the real ratio, the body over the rear arches is 21.11 mm half-width. The rear tyre's outer face is at 21.25 (TRACK_R 37 + tyre 5.5). So the rear wheels stand 0.14 mm proud of the body, exactly like a WRC car whose tyres fill the arches, but with no room for bump travel. The options, after approval of the look:
- **(a)** Rear track 37 → 35. This is a chassis change; nothing has been changed yet.
- **(b)** Shell scale 1:41.5. The wheels then look about 3 % small.
- **(c)** Add bump stops at 0.4.

Then the shell's inner pockets and strike plates are rebuilt at the new scale with the SB03 method (`shell_sb3.py` pipeline) and gated.

**Not the same as the photo:**
- The front is the source model's 2004 front (round headlamps). The 2007 car has the later lamp shape.
- The wing is the source's road-car wing, not the WRC wing.
- The windscreen is open (the camera window).
- The rims are our Ti rims, not gold.
- No sponsor graphics.
