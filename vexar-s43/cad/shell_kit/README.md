# S-43 shell designer's kit: the chassis you design a shell around

Owner, 2026-12-19: "I don't like the shell at all. Give me the chassis parameters and I'll build a shell myself."
Everything here is generated from the CAD by `../shell_kit_export.py`, so it matches the car that is built.
The one test that counts: `python ../shell_check.py <your.stl>` must say `verdict PASS`.

![envelope](S43_shell_envelope.png)

## Files (all in the shell STL frame, mm)

| File | What it is |
|---|---|
| `S43_keepout.stl` | Every chassis part, at steer 0 and ±25°, wheel parts also at bump +0.75, magnet studs at their lowest setting. The inside of your shell stays ≥ 0.3 mm off it. |
| `S43_tyres_swept.stl` | Only the four tyres in the same states: what the wheel arches must clear. |
| `S43_camera_cone.stl` | The fixed FPV view out to 60 mm. Keep it as open as you can. |
| `S43_markers.stl` | Strike-disc seats at the lowest stud setting (raise them by the setting you choose), the four lamp windows, the lens. |
| `S43_shell_envelope.png` | Side and top views with the numbers below. |
| `sections.json` | Per x (every 2 mm): the highest chassis point and its half width. |

**Shell STL frame** (import the STLs into your CAD as they are, and export your shell in the same frame):
- +Y_stl = rearward; the front axle is at **Y_stl 26.25**.
- +X_stl = the car's right side.
- Z_stl = z − 0.5: the tyres stand on Z_stl −0.5 (the 0.5 mm ride height, `BODY_DZ`). Every table below is in chassis z (ground = 0).
- In the numbers below (chassis frame): x rearward from the front axle (x = Y_stl − 26.25), y + to the left (y = −X_stl), z up from the ground (z = Z_stl + 0.5).

## Fixed points (do not move: the chassis is built around them)

| Item | Value (chassis frame) |
|---|---|
| Wheelbase | 61.5 nominal, adjustable 59–66 (the rear pod slides). Design at 61.5 and check at your setting with `--wb`. |
| Tyres | Ø16 × 5.5 (Ø15 before 2026-12-28), axle at z 7.5, road at z -0.5 |
| Track (tyre centres) | front 33, rear 37 |
| Tyre outer faces | front ±19.25, rear ±21.25. Rear hub nuts reach ±22.35. |
| Front steering | 25° each way at the firmware limit; the tyre sweeps 7.5·cos25 + 2.75·sin25 about a kingpin at y ±13.4 |
| Suspension | bump +0.75 (check every arch with the tyre 0.75 higher) |
| **Camera lens** | x 26.0, y 0, z 24.8, tilted 6° nose-down, view 55° × 42°. **Fixed (owner rule): the shell lives with it.** |
| Camera module top | z 29.6 at x 27–33 (the highest chassis point). Under it: no tray since v3.5 (the dash at z 20.85, x 11–27, is gone). |
| Cockpit cover top | z 23.8 over x 33–55, y −4.3…15.5 |
| Rear, behind the cabin (v3.5) | worm cover z 17.1 at x 57–63; rear lamp lead z 17.15 at x 65–67; tail plate + lamp board z ≤ 12.9 from x 67 to the tail; rear magnets from z 13.6 |
| Antenna | v3.5: mast raked 8° back from (56.7, 12, 14.5) to (57.9, 12, 23.0), then the arm to (71.5, 9, 21.4). Wire Ø0.6, so its top is z 23.3: lower than the cockpit cover (23.8). |
| Front LEDs | 2 white, pointing forward, at x −13.2, y ±11.0, z 10.7 |
| Rear LEDs | 2 red, pointing rearward, at x 77.6, y ±11.6, z 11.6 (v3.5, was 16.7) |
| Chassis length | x −12.8 to 77.4 (front lamp board to tail plate) |

## v3.5: the rear mount is 5 mm lower (owner, 2026-12-19)

"The rear magnet mount is too high and forces the shell up." The tail plate came down 5.1 mm (z 14.4–15.6 → 9.3–10.5). The rear studs moved outboard of the board (y ±9.6 → ±14), so a short M2×8 stud can run down to z 2.5 at any wheelbase. The rear LEDs came down with the plate. The lowest rear magnet top is now z 13.6 (was 18.7).

## Mounting: 4 magnets, no screws

| | Front pair | Rear pair |
|---|---|---|
| Position | x −9.1, y ±6.6 | x 72.0, y ±14.0 (v3.5, was ±9.6) |
| Magnet top, adjustable range | z 14.7–20.7 | z 13.6–19.6 (v3.5, was 18.7–26.7) |
| RX-1 setting (example) | z 18.0 | z 17.1 |

- Magnet: N52 Ø3 × 1.5 on an M2 stud you set once per shell model (1.5 hex key).
- In the shell: a flat seat with a **Ø4.4 × 0.5 steel disc** bonded in, its underside 0.15 above the magnet top. Make a flat pad (Ø6 at the front, Ø4.8 at the rear; since v3.5 the antenna tip is 5.0 mm from the rear seat axis, so up to Ø6 fits there too) inside the shell at each of the four points, at a height inside the range above.
- The rear seats are at y ±14, so the shell's inner wall must be at |y| ≥ 16.7 around x 70–74.
- The four seats are what locate the shell. Without them the shell does not stay on.

## What your shell must do (the gate checks all of it)

1. **Clearance ≥ 0.3 mm** to every chassis part at steer 0 / ±25 and to the wheels at bump +0.75. RX-1's tightest points: front tyre at full lock + bump (0.49), the cockpit (0.60).
2. **Walls:** p5 ≥ 0.8 mm (MJF PA12; design 1.2–1.3 nominal so it stays ≥ 1.0 after printing).
3. **One closed, watertight solid** (no open surfaces). Open underneath.
4. **Magnet seats** within the ranges above (the gate computes the height each seat needs).
5. **Camera:** the gate reports the share of the FPV view the shell covers (information only). RX-1 covers 48.4 %, the GT-R reference about 42 %. Lower is better for the driver: the windscreen opening in front of the lens is what matters most. Nothing of the shell may sit in front of the lens closer than the hood line.
6. **Cowl under the camera (since v3.5 the chassis has no dash tray):** below the hood's rear edge the lens looks straight down into the front magnets, the steering and the bridge plate (about the bottom quarter of the phone image). Close it with your shell: a cowl or dash panel from the hood's rear edge back under the lens, kept below the sight line to the hood edge so it does not hide the track. RX-1 does not have one.
7. **Lamp windows:** an opening or clear window at each of the four LEDs, about Ø3 to Ø4, on the LED axis.

## Rules that are not geometry

- **Antenna:** no metal, metal inserts or metallic paint within 15 mm of the antenna (x 50–80, upper rear). Plain plastic and normal paint are fine.
- **Ground:** the lowest chassis parts (skids) are at z 2.3; RX-1's lowest edge is at z 4.3. Keep the shell's lower edge at z ≥ 3.0 so it does not hit the track ramps.
- **Width:** owner preference, not a gate rule: nothing wider than the tyres (±19.25 front, ±21.25 rear).
- **Mass:** ≤ 12 g in PA12 for the race class (RX-1: 9.5 g). Display shells may be heavier.
- **Your own design:** no copy of a real car's body (brand rule). Ideas from real cars are fine.

## How to hand it over

1. Export your shell as an STL in the shell STL frame (load `S43_keepout.stl` next to it to check).
2. Put it in `cad/ref/<NAME>.stl` and run, from `cad/`:
   ```bash
   python shell_check.py ref/<NAME>.stl
   ```
3. If it passes, the car build can use it: `VEXAR_BODY_STL=ref/<NAME>.stl python s43v2.py ../out_v2`.
