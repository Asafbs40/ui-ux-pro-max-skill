# VEXAR drive / race screen (concept)

`drive.html` is the landscape HUD served by the car at 192.168.4.1. It opens straight from the file, needs no network and loads nothing external.

- `?lang=en|he` sets the language. `?state=start` shows the start lights.
- Brand: only the official logo (`vexar_logo.png`, about 10 KB, embedded as base64) on black, silver and grey. No other accent colours. Loss is shown in bright white with ▲, gain in steel grey with ▼.
- Latency rules:
  - The video is the only moving layer.
  - The HUD updates at most 10 times a second.
  - No blur or backdrop-filter over the video.
- Layout is not mirrored in Hebrew: the throttle stays under the right thumb, and only the text changes.
- Only real data is shown. Speed, gear, tyre grip, KERS/DRS and a rear mirror are left out because the car has no sensors for them.
- Not verified:
  - The camera feed is an SVG placeholder.
  - The HUD is not wired to firmware v0.3.
  - Lap, position and standings assume league timing gates that do not exist yet.
