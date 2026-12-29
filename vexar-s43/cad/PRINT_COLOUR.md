# Multi-colour printed shells (owner, 2026-12-29)

**Material: ASA, multi-colour FDM, four filaments at most.** Racing shells stay white MJF PA12 with film or paint until ASA has passed a crash test.

| | ASA (chosen) | JLC full-colour resin | MJF PA12 (racing) |
|---|---|---|---|
| Colours in one print | yes, solid 0.9 mm deep | yes, any picture | no |
| Softens (HDT, 0.45 MPa) | 100 °C ([maker](https://wiki.bambulab.com/filament-acc/abs-asa-pc/6eaf4c432d1d4014a1975e55a55ed00b.pdf)) | 50 to 55 °C ([JLC](https://jlc3dp.com/help/article/full-color-tough-resin)) | 175 °C ([maker](https://www.materialise.com/en/industrial/3d-printing-materials/pa12-mjf)) |
| Sun | made for outdoors | poor | fair |
| Our hollow shell | sliced, fits | JLC: hollow full-colour parts not supported ([rules](https://jlc3dp.com/help/article/wjp-products-design-guidelines)) | passes the gate |

- JLC prints ASA only in black or white and wants 1.2 mm walls ([page](https://jlc3dp.com/help/article/asa-plastic)). So this needs an own closed printer with a four-colour feeder, or a service that takes a coloured 3MF in ASA.
- Settings used for the check: 0.2 nozzle, 0.1 layers, 0.22 lines, tree supports, 100 % infill, heated chamber.
- `python print_colour.py ref/WR1.stl <PRINT=1 livery_set.py out dir> <out dir>` writes one 3MF a car, one part per filament. The parts add up to the shell to 0.001 %. PrusaSlicer reads the parts of this file as separate objects; for it use the merged file with extruder numbers that was sliced here. Bambu Studio and Orca should read one object with parts (not tried). Built files hold the WR-1 body: send by hand, never commit.
- Artwork for print (`PRINT=1`): numbers in one colour, slimmer, no outline; heavier names; nothing under 0.44 mm.
- Sliced in PrusaSlicer 2.7, one car a plate, all eight cars: 22 to 27 hours (the slicer gave a usable time for six of the eight), 63 to 83 g of filament for a shell of about 11 g. Most of it is purge at 490 to 710 colour changes. Several equal cars on one plate share that purge.

Not checked: a real print, crash strength against PA12, magnet collars in ASA, loading in other slicers.
