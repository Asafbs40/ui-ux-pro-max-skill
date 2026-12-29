# 3D documents

Two offline HTML files, each one file with everything inside, for a phone or a computer, Hebrew and English:

| File | What it shows | Build |
|---|---|---|
| Car | Chassis v4.6 and the WR-1 shell in the eight liveries of 2026: shell on, clear or off, take it apart, cut it open, tap a part | `WR1=<dir> LIVERIES=<dir> NODE_DIR=<node_modules> python build_car.py car.html` |
| Track | The locked VEXAR Summit scene: open it by height, stand at each of the 10 cameras, fly to the 13 boards, ride a lap | `python ../deck_kit/scene_black_summit.py -- <dir> dump 1`, then `SCENE=<dir>/scene.pkl ART=<dir with backdrop_*.jpg> WR1=<dir> NODE_DIR=... python build_track.py track.html` |

- `WR1` holds `shell.npz` and `chassis.pkl` (written by `cad/render/studio_wr1.py`). `NODE_DIR` needs `three` 0.170 and `esbuild`.
- `NODE_PATH=... node shoot.js page.html outdir [actions]` opens the page at 1280x800 and 390x844 and checks errors, overflow and touch targets.
- The built files are not in the repo: they contain the WR-1 body; see the legal note in CLAUDE.md. Send them by hand only.
- Simplified: rock, sand and asphalt have one colour with a procedural grain, and the light is simpler than in the renders. The ride keeps one average pace (34.0 s a lap, simulated) and shows no contact between cars.
