# VEXAR drive / race screen (concept)

> The live app is the league system at [vexar-racing.com](https://vexar-racing.com); see `web/README.md` and `LEGAL.md`. The pages below are the earlier design concepts.

`drive.html` is the landscape HUD served by the car at 192.168.4.1. It opens straight from the file, needs no network and loads nothing external.

- `?lang=en|he` sets the language. `?state=start` shows red start lights, `?state=go` shows green lights and GO. `?demo=1` gives the joysticks a sample position for screenshots.
- Controls: two joysticks that spring back to centre.
  - Left: steering, left and right only, mapped to ±25°.
  - Right: up for throttle, down for brake/reverse.
  - Every touch move calls `window.vexarSend({steer,thr})` straight away, with no batching. This is the hook for the firmware WebSocket.
  - Multi-touch: each stick has its own pointer.
  - The power gauge shows throttle × CAP (70%), along with a 10-segment LED bar.
- See-through HUD: no panel fills. Legibility comes from a dark text halo and a drop-shadow on graphics; neither is a backdrop-filter.
- Racing colours on top of the brand:
  - Throttle green, brake/loss red.
  - F1 timing: purple = overall best, green = personal best, yellow = slower.
  - Yellow and blue flags, red then green start lights, red LIVE indicator.
  - Team colours in the standings tower and on the map.
- Brand: brand v2, VEXAR Micro Motorsport (`../brand/BRAND.md`). The lockup is in every header, the team badge on the start screen and the Apex V on the rotate screen, embedded as base64 from `../brand/web/v2_*.png`. League and shop use volt `#E4FF00` (black text on it). The driving screen uses signal blue `#0088FF` as its accent, because yellow is reserved for flags.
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

## league.html: league screens (concept)
Event (schedule + my heat + lights; race entry locked without the Racer plan), Drive (free-drive slot board per car: 5 min + 3 turnaround, Free 2/day standby only, Racer 4/day + book ahead, live session timer, lap summary vs ghost; licence ladder Rookie→Pro with real perks, weekly challenge, purple sector owners, weekly board + Wildcard, Hall of Fame plate), Heats (starting grids, latency band, channels), Standings (timing tower, drivers/teams), Control (LED flags, start sequence, pre-heat check, decisions log), Account (registration, Free vs Racer $19/month plan cards; Join charges nothing: paymentsLive=false; cash prizes shown as pending legal review, 18+ only). Hebrew/English, mirrored in Hebrew.
Logic mirrors `.claude/skills/vexar-league/scripts` (heat allocation checked identical on the demo event). Data: this device's localStorage, fictional demo seed. No network, no payments, nothing sent or published. Not yet: accounts/roles (anyone can open Control), shared backend, real timing gates.

## shop.html: VEXAR Store (pilot)

The main product is the **S‑43 Atelier home race kit for $199**, sold as one kit:
- assembled, tuned chassis with an engraved number
- 2×2 m home track mat (4 m²)
- branded jersey (sizes XS–XXL)
- carry case with foam insert
- USB‑C charger and cable
- spares kit (tyres, springs, screws, hex keys)
- certificate of authenticity

How the page works:
- `paymentsLive=false`: "Reserve a kit" saves the reservation in localStorage only, with `paid:false`, and shows "payments not live".
- No network requests. Images are in `img/`: the chassis render, the jersey from the owner's video, the case from the owner's image. The mat, charger, spares and certificate are drawn as SVG.
- A "Before launch" list covers: N52 magnets (age 14+), LiPo shipping (UN38.3), 14-day cancellation for distance sales, 2.4 GHz approval, shipping price and VAT. All of these are for the attorney.
- Linked from the bag icon in the `league.html` header.
- Screenshots: `shots/shop_{he,en}.png`, `shots/shop_full_{he,en}.png`.

## showcase.html: design direction v3 (2026-12-25, for the partner deck)

Five screens (drive, home, live, quali, win), Hebrew and English, demo data. `node showcase.js <out dir>` writes them as transparent PNGs.
- Type: Rubik (OFL, `fonts/`), the same family for Hebrew and Latin.
- Drive screen: four things only: positions, lap time with delta, own place with best lap and time left, track map. Blue accent; yellow stays for flags.
- **Higher picture slice.** The sensor is 4:3 and the phone is about 19.5:9, so the phone can show a higher slice of the same frame: horizon at row .54, body line at row .71 instead of .46. The road gets about 70 % of the screen. The camera does not move. Calculated from the 6 degree tilt and a 55 degree lens; not yet in the firmware page and not tested on the car.
- Not verified: it is a picture of the design, not wired to the firmware or to `league.html`.

## app/: the working prototype (2026-12-26)

The showcase design as an app you can drive: see `APP_SPEC.md` (what each screen does) and `app/README.md` (build and tests).

## Home page pictures (owner, 2027-01-01)

The owner's three pictures (eight cars, open car, hangar) stand edge to edge right under the opening film: `HomeShow` in `src/components/home-parts.tsx`, files `public/img/show-*.webp`. Lovable commit `e36990b`, on top of `7c250d9`. All three are marked "Concept picture"; the captions say that sponsor names are examples, that the real car differs in details, and that a heat has 6 cars. Replace them when photos of the real car and hangar exist.
