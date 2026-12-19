# S-43 shell designer's kit: the chassis you design a shell around

Owner, 2026-12-19: "I don't like the shell at all. Give me the chassis parameters and I'll build a shell myself."
Everything here is generated from the CAD by `../shell_kit_export.py`, so it matches the car that is built.
The one test that counts: `python ../shell_check.py <your.stl>` must say `verdict PASS`.

![envelope](S43_shell_envelope.png)

## Files (all in the shell STL frame, mm)

| File | What it is |
|---|---|
| `S43_keepout.stl` | Every chassis part, at steer 0 and ±25°, wheel parts also at bump +0.75. The inside of your shell stays ≥ 0.3 mm off it. |
| `S43_tyres_swept.stl` | Only the four tyres in the same states: what the wheel arches must clear. |
| `S43_camera_cone.stl` | The fixed FPV view out to 60 mm. Keep it as open as you can. |
| `S43_markers.stl` | Strike-disc seats (at the RX-1 heights), the four lamp windows, the lens. |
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
| Tyres | Ø15 × 5.5, axle height z 7.5 |
| Track (tyre centres) | front 33, rear 37 |
| Tyre outer faces | front ±19.25, rear ±21.25. Rear hub nuts reach ±22.35. |
| Front steering | 25° each way at the firmware limit; the tyre sweeps 7.5·cos25 + 2.75·sin25 about a kingpin at y ±13.4 |
| Suspension | bump +0.75 (check every arch with the tyre 0.75 higher) |
| **Camera lens** | x 26.0, y 0, z 24.8, tilted 6° nose-down, view 55° × 42°. **Fixed (owner rule): the shell lives with it.** |
| Camera module top | z 29.6 at x 27–33 (the highest chassis point) |
| Cockpit cover top | z 23.8 over x 33–55, y −4.3…15.5 |
| Antenna | vertical element at x 56.7, y 12, z 15.3→24.6, then to (69.6, 12, 21.4) |
| Front LEDs | 2 white, pointing forward, at x −13.2, y ±11.0, z 10.7 |
| Rear LEDs | 2 red, pointing rearward, at x 77.6, y ±11.6, z 16.7 |
| Chassis length | x −12.8 to 77.4 (front lamp board to tail plate) |

## Mounting: 4 magnets, no screws

| | Front pair | Rear pair |
|---|---|---|
| Position | x −9.1, y ±6.6 | x 72.0, y ±9.6 |
| Magnet top, adjustable range | z 13.6–19.6 | z 17.6–25.6 |
| RX-1 setting (example) | z 18.0 | z 23.1 |

- Magnet: N52 Ø3 × 1.5 on an M2 stud you set once per shell model (1.5 hex key).
- In the shell: a flat seat with a **Ø4.4 × 0.5 steel disc** bonded in, its underside 0.15 above the magnet top. Make a flat pad about Ø6 inside the shell at each of the four points, at a height inside the range above.
- The four seats are what locate the shell. Without them the shell does not stay on.

## What your shell must do (the gate checks all of it)

1. **Clearance ≥ 0.3 mm** to every chassis part at steer 0 / ±25 and to the wheels at bump +0.75. RX-1's tightest points: front tyre at full lock + bump (0.49), the cockpit (0.60).
2. **Walls:** p5 ≥ 0.8 mm (MJF PA12; design 1.2–1.3 nominal so it stays ≥ 1.0 after printing).
3. **One closed, watertight solid** (no open surfaces). Open underneath.
4. **Magnet seats** within the ranges above (the gate computes the height each seat needs).
5. **Camera:** the gate reports the share of the FPV view the shell covers (information only). RX-1 covers 48.4 %, the GT-R reference about 42 %. Lower is better for the driver: the windscreen opening in front of the lens is what matters most. Nothing of the shell may sit in front of the lens closer than the hood line.
6. **Lamp windows:** an opening or clear window at each of the four LEDs, about Ø3 to Ø4, on the LED axis.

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
