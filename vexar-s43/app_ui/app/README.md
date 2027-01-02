# The app prototype

One offline HTML file: Hebrew and English, race of 6, solo practice against your ghost, live broadcast, replay, share card. What and why: `../APP_SPEC.md`.

- `race.js` heat and car model, `logic.js` driver's record, `scene.js` 3D, `app.js` screens, `style.css` look.
- `build_app.py` builds the file (its first lines say how). **The result holds the WR-1 body: send by hand, never commit or publish.**
- `cam_vis.json`: which broadcast camera sees which part of the lap, made by `cam_vis.js`. 24 of 96 parts have no camera; the onboard picture is used there.
- Address options: `?s=home|live|quali|win|me`, `&lang=he|en`, `&ad=1` (bonnet sponsor), `&q=.4` (picture quality).

Tests (`meta.json` is the `<script id="meta">` block of the built track page):
```
node test_logic.mjs
node test_race.mjs meta.json                          # or ../../firmware/tools/summit_lap.json
node human.mjs meta.json          # model drivers, not people
node test_app.cjs page.html out/  # real touches in a browser
```
Not tested: a real phone, real people, the link to a real car.
