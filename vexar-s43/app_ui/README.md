# VEXAR drive / race screen (concept)

`drive.html` is the landscape HUD served by the car at 192.168.4.1. It opens straight from the file, needs no network and loads nothing external.

- `?lang=en|he` sets the language. `?state=start` shows the start lights.
- Brand: only the official assets in `../brand/`: the lockup in the top-left, the VRC mark on the start screen and the shield crest on the rotate screen. They are embedded as base64 (about 25 KB). Palette: black, teal #00959e / #28a0a8, chrome, grey #918c8e. Loss is shown in white with ▲, gain in teal with ▼.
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
