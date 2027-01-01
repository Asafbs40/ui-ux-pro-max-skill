# VEXAR S-43 wheels and tyres: design spec for interchangeable designs

This spec defines what a new rim or tyre design must keep so it fits any S-43 safely, and what the designer is free to change. Values are measured from `s43v2.py` (CAD v3) in mm.

Section drawing: `out_v2/renders/wheel_sections.png`. Illustrations: `out_v2/renders/illus_front_corner.png` (front wheel, bearings, nut) and `illus_drivetrain_rear.png` (rear hub, nut).

**2027-01-01, v4.10, current; this block wins over everything below.** Owner: a picture of a white rally wheel, "no bearings in the wheels", "front and rear fixed the same way".
- Face: ten straight spokes with round-ended windows, falling from a narrow lip to a sunk centre (owner's second picture; the five-arm faces of v4.8 and v4.9 are dropped). Our own drawing, no maker's name, lettering or wheel bolts. White, windows black, outer nut signal blue.
- JLC3DP warned "thin walls detected" on v4.8: ribs 0.34, lip and nut collar 0.45 on the small rim. Now spokes 1.05, lip 1.02, webs 1.5. `dfam_check.py` used to skip the rim's face; it now measures the whole rim.
- One rim for all four corners: Ø13.2 x 5.05, 0.4 g in white nylon, MJF PA12S (0.34 g on the bought tyre's seat). Hex bore 4.05, 1.5 clamp web, no bearing seat. Windows are pockets, not holes: a 1.5 disc closes them. Not for metal: JLC asks 1.5 walls there and ten spokes of 1.5 leave no windows.
- Fixing, the same four times: M2 thin nut bonded on the axle (drives the hex), rim, M2 thin nut. See `CHASSIS_V48.md`.
- Stiffness is about half of the bearing rim of v4.7 for the same material (`topo_parts.py cmp`, 0.25 grid), the highest stress 0.8 MPa under a 5 N hit: far from any limit.
- `rim_bought.py <out> [inside 11.2] [width 5.3]` draws the same rim on a bought tyre's seat, least gap 0.33.

## 1. How a wheel is built

| Part | Front wheel | Rear wheel |
|---|---|---|
| Rim | Ti-6Al-4V SLM, Ø11 × 5.1 | same rim face design; different bore |
| Centre | Ø5 bore, 2 × 682 bearings (2×5×1.5) pressed in | 4.05 AF hex bore on the brass hex hub (drives the wheel) |
| Axle | Ø2 steel stub fixed in the knuckle, end turned to M1.6×0.35 | Ø2 spool axle, both ends turned to M1.6×0.35 |
| Retention | Thin hexagon nut M1.6, ISO 4035 / DIN 439-B, A2: 3.2 across flats, 1.0 thick | same nut (one part for all 4 wheels) |
| Tyre | TPU 85–88A, Ø15 × 5.5, on the Ø11 rim | same tyre |
| Mass now | rim 0.75 g · tyre 0.49 g · nut 0.04 g | rim 0.92 g · tyre 0.49 g · nut 0.04 g |

The front wheel spins on its own bearings around a fixed stub. The rear wheel is locked to the axle by the hex. The axle turns in the two MR52ZZ bearings in the gearbox pod.

**2026-12-29, round tyre without lettering (owner: "remove the word VEXAR from the tyres", "the tyres are too square"; current).** `tyre()` in `s43v2.py`.
- Round shoulders: a quarter ellipse, 1.30 along the axle and 0.85 in radius. Plain sidewall: no name, neither raised nor printed.
- V tread in place of the square blocks: 20 grooves a side, 0.5 wide, 0.4 deep, with an unbroken rib in the middle, so the outline is a true circle.
- Outside Ø16 x 5.5 and the seat on the rim are unchanged. 0.38 g. The flat part of the tread is 2.9 wide (was 5.5): compare grip and wear with the square tyre on the first car.
- `dfam_check.py` (wall 1.01), `assembly_check.py`, `shell_check.py`: PASS.

**2026-12-29, rim 10 % larger in the same tyre (owner).** Rim Ø13.2 (was 12.0), tyre outside unchanged at Ø16 x 5.5, so road height, speed, track and shell clearance did not move. The face grew with the rim.
- The rubber is 1.4 mm thick (was 2.0), so the tread is 0.4 deep (was 0.6): 1.0 mm stays under the tread, JLC's limit for MJF TPU. Do not cut it deeper.
- Rim 1.28 g front, 1.37 g rear (+0.25); tyre 0.39 g (-0.15): about +0.1 g a wheel, 0.4 g a car. Less rubber also means a harder ride and less tread to wear: check grip and tyre life on the first car.
- `dfam_check.py`, `assembly_check.py` and `shell_check.py`: PASS.
- `topo_parts.py cmp` against the 12.0 rim: 7 to 21 % stiffer against the ground, 11 to 12 % softer sideways and in torque (larger lever), peak stress 0.48 MPa or less.

**WR-1 wheels since 2026-12-28.** Tyre Ø16 x 5.5, rim Ø12 (Ø13.2 since 2026-12-29, block above), owner: "a wheel people know from rallying, printable, white, with the locking nut in brand blue". This block wins over everything below:
- Face: our own drawing of the classic white rally wheel. A flat centre disc and 12 broad flat blades that fan out to the rim, short 1.0 deep windows between them, no holes through. Blades 0.85 wide at the disc, 1.6 at the rim (the old ones were 0.6 to 0.8), so it prints and lasts better.
- Rim white, windows black, nut painted signal blue `#0088FF`. Keep paint out of the bearing seat and the hex. JLC lists white spray paint, but its page does not say if it paints SLM aluminium: ask at the quote, otherwise paint by hand.
- Bores, hex, clamp web, width and the 1.5 wall rule are unchanged. `dfam_check.py`: PASS.
- The larger tyre: 6.7 % more speed and 6.7 % less pull for the same motor speed; 0.5 more ground clearance. Calibrate the speed on the first car with 16.0.

**v4.5 rims (2026-12-27, replaced).** SLM aluminium 6061 at JLC3DP, original 15-spoke face, nut and thread M2. Where this block and the tables below differ, this block holds:
- 11.0 x 5.05, 0.83 g front, 0.92 g rear. Solid body, walls 1.5 and up. Windows are 1.0 deep pockets painted black, with no holes through.
- Front bore 5.0 through, reamed by hand. Rear hex 4.05 AF, 1.5 web under the nut, hub filed to 2.3.
- Material rule: wall 1.5 at least, 2.0 recommended ([JLC](https://jlc3dp.com/help/article/aluminium6061)). `dfam_check.py` checks the body without the relief.

## 2. Rim: fixed interface (do not change)

| Feature | Value | Why |
|---|---|---|
| Tyre seat OD | 11.00 −0.02 | tyre fit and the Ø15 OD the firmware speed calibration assumes |
| Barrel width | 5.1 (tyre 5.5 overhangs 0.2 per side) | steering sweep and PCB clearance |
| Barrel wall | 0.7 | stiffness under the tyre |
| Front bore | Ø5.0 H7, 4.8 deep, reamed after printing | 2 × 682 press fit |
| Front back lip | inner face set 0.6 mm in, relief Ø12 | clears the PCB kingpin tab at full bump |
| Rear bore | hex 4.05 AF, from 3.0 inboard to 1.6 outboard of the centre plane | brass hub drive, no slop |
| Hub tube (v3.1) | Ø6.0 (0.5 wall), from 1.45 (front) / 1.9 (rear) inboard to 1.0 outboard of the centre plane | carries both 682s / the full hex length; without it the inboard bearing had no seat |
| Rear clamp web | 0.45 Ti, Ø2 hole, outboard of the hex | the nut clamps the rim here |
| Nut pocket | Ø4.1 from the nut seat outwards | clear of the nut's corners (3.7); 3.2 socket with Ø4 max outside, or a flat spanner |
| Outer face | must not stand proud of the barrel edge | the body arch is ~6.5 mm from the nut, but the tyre sidewall is the reference |

## 3. Rim: design zone (free)

- **Zone:** the outer face disc between r 2.05 (nut pocket) and r 4.8 (barrel inside), 1.4 deep plus the 0.6 dish behind it.
  - Spokes, windows, split spokes, mesh, engraving, logo: all free.
- **Mass:** ≤ 1.0 g per rim in Ti (current 0.75 front / 0.92 rear). Mass at the rim edge costs acceleration and battery more than mass at the centre.
- **Balance:** the pattern must be rotationally symmetric (3, 5, 6, 7 or 10 fold) or balanced in CAD to < 0.02 g·mm.
  - At 2,650 rpm this is not a vibration problem. It does affect camera shake on the rear wheels.
- **Delivery:** one STEP in the wheel frame: axis Y, origin at the wheel centre plane, outer face towards +Y.
  - The script mirrors it for the right side and cuts the front or rear bore, nut pocket and lip itself.
  - A designer draws only the face.

### 3D-print rules by material

| | Ti-6Al-4V SLM (premium, default) | 316L SLM | AlSi10Mg SLM | MJF PA12 (budget) |
|---|---|---|---|---|
| Min wall / spoke | 0.5 | 0.5 | 0.8 | 0.8 |
| Min hole / slot | 0.4 | 0.4 | 0.6 | 0.6 |
| Engraving | 0.15 deep, 0.2 line | same | 0.2 deep, 0.3 line | 0.3 deep, 0.4 line |
| Raised detail | 0.3 wide × 0.15 | same | 0.4 × 0.2 | 0.5 × 0.3 |
| Layer | 30 µm | 30 µm | 30 µm | 80 µm |
| Overhang | ≥ 45° or self-supporting; no support inside the face | same | same | none needed |
| Mass of the current rims (front / rear) | 0.75 / 0.92 g | 1.36 / 1.66 g | 0.45 / 0.56 g | 0.17 / 0.21 g |
| Bore | ream Ø5 H7; hex printed 3.95 and broached to the 4.05 gauge | same | same | bearings bonded (Loctite 638), hex printed to size |
| Finish | bead blast, polished lip, anodise colour (Ti: gold, blue, purple, bronze without dye) | bead blast, polish, PVD | bead blast, black/colour anodise | dyed black, vapour smoothed |

- **Print orientation:** axis vertical, outer face up. Support only on the back lip, which is machined afterwards.
- **Post-processing order:** stress relief → support off → ream / broach → bead blast → anodise → press the bearings in last.

## 4. Tyre: fixed interface

| Feature | Value | Why |
|---|---|---|
| OD | 15.0 ±0.1 (max 15.1) | ride height (axle 7.5), arch clearance 0.42 at lock + bump, speed calibration |
| ID | moulded 10.7 on the 11.0 rim (0.3 stretch) | holds without glue for home use; race: bead of CA |
| Width | 4.5–5.5 | 5.5 max because of the steering sweep and the PCB relief |
| Carcass under the tread | ≥ 1.2 | tread depth max 0.8 of the 2.0 radial wall |

## 5. Tyre: design zone (free)

- **Tread:** the outer 0.8 radial band.
  - Current gravel block: 2 × 18 staggered sipes 0.5 wide × 0.6 deep, centre groove 0.4.
  - Slick, rain grooves, rally blocks and drift (hard compound) are all possible.
- **Sidewall:** raised lettering up to 0.1 high (current "VEXAR / RALLY" at 0.08), or pad print in colour.
- **Colour:** black, or a colour band on the sidewall (two-shot cast or pad print).

### Bought tyre (owner, 2026-12-30: tyres to buy on AliExpress)

JLC prints TPU by FDM only, in 95A and from 30 x 30 x 15 mm up (jlc3dp.com/help/article/TPU), so our printed tyre cannot be made there. The bought tyre:

| Tyre | Size | Source of the size | Tread | Verdict |
|---|---|---|---|---|
| **Turbo Racing C90, 430008 (60A) / 430007 (40A)**, AliExpress 3256813593186329, $13.65 for 8 wheels | 16 x 5.3, opening about 11.2 (measured on the photo, +-0.4) | hobbyrc.co.uk, C90 page | rally blocks, round shoulders | first choice: same outside as ours |
| 1:43 slot tyre "17MM AGM", 3256813595683973, from $10.53 | 17 x 6, inside 12, 2 mm inner rib | drawing in the listing | slick | too big for the arch |
| "40pcs 12/14/16 mm", 3256811678586677, $4.05 | 16, width and inside not given | title | road | scenery part, rubber grade unknown |

**Update 2026-12-30:** the 16 mm variant of 3256811678586677 states 16 outside, 6.3 wide, edge 2.32 (so about 11.36 inside). It suits our own rim with 2 x 682 per front wheel, so no chassis part changes:
- 0.8 wider than ours. Centred it leaves 0.04 to the shell (25 deg, full bump) and 0.10 to the pod. With the front 0.4 further in and the rear 0.4 further out, both offsets in the RIM, the gaps are today's: 0.33 and 0.45 (the rear then stands 0.4 prouder).
- Rim lip r 5.0 comes to 0.25 of the front bridge at 25 deg: keep the inner lip shallower there when the rim is drawn.
- Rubber hardness and grip are not stated (sold for display models): measure mu first. `rim_bought.py <out> <inside> <width>` draws the rims for it (front and rear, left = right) and measures them against the chassis (least gap 0.5). The first files are for 11.36 inside: seat 11.6. Trial set in MJF PA12; run it again with the measured tyre before metal.

- The rim seat (`rim_d` 13.2) has to follow the measured tyre. Do not order rims before that.
- Start with 60A. A grippier tyre brings the rollover limit closer: measure mu, set `MU_EST`, rerun `drive_sim.py`, and only then try 40A.

### Process and material rules

| | MJF / SLS TPU 88A (e.g. Ultrasint) | Cast PU / silicone 30–40A in an SLA mould | FDM TPU 95A |
|---|---|---|---|
| Use | default retail tyre | premium "grip" tyre | prototypes only |
| Min sipe / groove | 0.5 | 0.3 | 0.8 |
| Min block | 0.6 | 0.4 | 1.0 |
| Raised text | 0.4 × 0.1 | 0.25 × 0.08 | not readable |
| Grip μ (estimate) | ~0.9 | 1.1–1.3 | ~0.8 |
| Note | dyed black, matte | needs a 0.3 bead groove on the rim: rim variant "B" | |

**Safety:** a softer, grippier tyre moves the grip limit closer to the 1.25 g rollover limit. A new compound must be tested on the track and checked with `drive_sim.py` before it is sold.

## 6. League rules (proposal)

- Race class: **one spec tyre compound** (VEXAR SPEC 88A), any approved rim design.
- Mass limit: per wheel set ±1 g of the reference, plus an overall minimum car weight.
- Home / display: everything is free, including soft cast tyres and decorative rims.
- Every design passes the same check before sale:
  - interface dimensions as above;
  - `overlap_all.py` at steer 0 / ±25 and bump;
  - DfAM (`dfam_check.py`);
  - mass;
  - one track test.
