# The app inside Lovable

`src/` holds the React layer that goes on top of the Lovable project (`RaceApp`, routes, tab bar, design v3 styles, dictionary, real-data mapping and its tests). The race app itself is copied from `../app` and `../../audio` when the package is built, so there is one source.

1. `export_assets.py` packs the track, the WR-1 car and the three pictures, with VEXAR boards in place of the example sponsors. The owner reported attorney clearance for the WR-1 on 2026-12-26. Fallback without the WR-1: `neutral_car.py` (our own neutral car), `scene_web.py` (its pictures), then `export_assets.py` with `CAR` and `PICS`.
2. `bash web/pack.sh <assets> <out.zip>` builds the package with a checksum list. Bump `ASSETS_VERSION` in `race-app.tsx` when a picture or the track changes.
3. Lovable unzips it byte for byte (`send_message` with the file), adds `three@0.170.0`, runs build, types and tests. Never publish from here.
4. `node web/test_web.cjs <url> [out] [nav|flow|first]` checks tabs, Back, language, a whole heat and direct links on a running copy.

`KNOWLEDGE.md` is the project knowledge set in Lovable. The real car link is not built there: everything a driver drives is the simulator.
