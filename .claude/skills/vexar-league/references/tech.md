# Tech inspection: VEXAR S-43

| Item | Spec | How to check |
|---|---|---|
| Chassis | S-43 v2 PCB, serial on the underside | read the serial; match the registration |
| Wheelbase | 59–66 mm, scale on the underside | read the scale |
| Body | an approved 1:43 shell, the magnets hold it | shake test: 3 × 15 cm drop flat, the shell stays on |
| Magnet height | within the stud range (front 13.6–19.6, rear 17.6–25.6) | visual check, 0.9 hex |
| Weight | ≥ 36 g with the shell | scale, 0.1 g |
| Ground clearance | ≥ 3.0 mm | gauge block under the POM buttons |
| Battery | 1S spec pouch with PCM, sealed label, no swelling | visual check + voltage ≤ 4.20 V |
| Motor / gearing | spec 8520 + spec worm, sealed | seal intact |
| Firmware | the event's released version (e.g. v0.3), hash shown in the app | the app shows the hash; compare with the release list |
| Camera | one sensor model for every car in the event (spec: OV5640; earlier XIAO Sense units carry OV2640 or OV3660), camera speed level and sensor fps within 2 fps of the field | the HUD's CAM tooltip shows sensor, level and sensor fps (firmware v0.9+) |
| Radio | the assigned 2.4 GHz Wi-Fi channel (1, 6 or 11), at most 2 cars on each | app + meter |
| Tyres | spec compound, no additives | smell/touch test; a spare set is issued at random events |

Free setup: wheelbase, magnet height, toe/camber shims supplied in the kit. Anything else is not allowed.

## Pre-heat check (before **every** heat, 60 s per car, in the dummy grid)
Done by the grid marshal, recorded in `precheck`. A car that fails does not start that heat. Fix it, then join the next one.
1. Seal intact: motor/worm, battery label.
2. Battery ≥ 3.9 V at rest (the app shows it), no swelling.
3. Wheelbase scale and magnet height are the same as at tech inspection (only the free setup items may change, and each change is written down).
4. The firmware hash in the app equals the event release.
5. The video channel matches the heat sheet, and the picture is clean on the race-control monitor.
6. Camera: the CAM tooltip shows the spec sensor, and its sensor fps is within 2 fps of the field.
7. Control check: full lock left/right and throttle/brake respond. Live PING ≤ 60 ms in the HUD.
