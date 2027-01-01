# VEXAR brand: the only official assets

## Brand v2: VEXAR Micro Motorsport (owner, 2026-12-22): in force

Source: Asaf sent the "VEXAR Racing · Official logo system & variations" sheet and said: "this is the new branding, apply it everywhere". It replaces brand v1 completely (falcon head, teal `#268E93`, checker streaks, "VEXAR RACING" lockups, VRC mark).

Original: `src/v2/logo_system_sheet.jpg` (1179x949). Do not edit it.

### Palette (as named and given on the sheet)
| Name | Hex | Role |
|---|---|---|
| Obsidian Carbon | `#0C0E11` | backgrounds, car body (team colourway) |
| Racing Volt Yellow | `#E4FF00` | primary accent, primary buttons (black text on it), the lower swoosh |
| Signal Blue | `#0088FF` | second accent, the upper swoosh, race number 43 |
| Brushed Silver | `#D1D5DB` | wordmark and V on dark, metal marks |

**Safety rule (driving HUD):** on the live driving screen (`app_ui/drive.html`, `firmware/vexar_car/web.h`), yellow is reserved for flags and sector colours. The UI accent there is Signal Blue. Volt appears only in the logo and, since 2027-01-01 (owner's picture), on the throttle half of the joystick; in the app that half turns silver while a yellow flag is out, so the flag is then the only yellow. Brand pages (league, shop, store) use volt freely.

### Elements (sheet numbering)
1. **Primary lockup:** the volt + blue swooshes sweep into the V of VEXAR, with MICRO MOTORSPORT under it. Minimum clearance is 0.5x the cap height.
2. **Apex V mark:** the split V chevron with the two swooshes. This is the emblem (car hood, cockpit cover, wheel nuts, app icon).
3. **Horizontal wordmark:** VEXAR / MICRO MOTORSPORT over a volt and blue dashed rule.
4. **Colourways:** Team (volt + blue), Signal Blue mono, Solid monochrome. On the car: `VEXAR_LIVERY=team|blue|mono` in `cad/render/paint_rx1.py`.
5. **Race numerals and team badge:** italic outlined numerals (01 volt, 43 blue). The badge is a round seal with the V.

### Working files (made by `make_brand_v2.py` from the sheet)
- `src/v2/*.png`: transparent, keyed from the sheet and upscaled 4x. Files: `lockup_on_light/dark`, `vmark_on_light/dark`, `wordmark_on_light/dark`, `badge_on_light/dark`, `numerals_on_light/dark`. The two `_on_dark` lockup and wordmark files are made from the light versions with the letters turned silver, because the dark-panel crops carry the sheet's clearance guides.
- `web/v2_*.png`: small (≤480 px, 64 colours) copies for the app (embedded as base64).
- `../cad/brand_vec.py` → `../cad/brand_vec.json`: vector outlines for the CAD. Keys:
  - `emblem` (`emblem_v`, `emblem_volt`, `emblem_blue`)
  - `lockup_word`, `lockup_tag`, `lockup_volt`, `lockup_blue`
  - `wordmark`, `tagline`

### Where it is applied
- **Car shell RX-1:**
  - Apex V debossed on the hood (10 mm) and the tail panel (4.4 mm).
  - VEXAR on the ducktail.
  - Livery v4 in `paint_rx1.py`:
    - Obsidian body, volt lower sweep, blue swoosh above it.
    - Volt arches and roof stripe; volt/blue twin hood stripes.
    - Door number 43 (volt with a blue shadow).
    - Silver VEXAR and MICRO MOTORSPORT on the doors.
- **Chassis:**
  - Cockpit cover: Apex V debossed 0.25, with three enamel fills (silver V, volt swoosh plus coachline, blue swoosh).
  - Underside plate: laser-engraved lockup, with MICRO MOTORSPORT at the nose.
  - Deck badge: VEXAR.
  - Wheel nuts: Ti anodised signal blue (titanium anodises blue with no dye), with the V laser-marked.
  - Tyre sidewall letters: volt ink.
- **App** (`app_ui/`):
  - Lockup in every header; team badge on the start screen; V on the rotate screen.
  - Volt accents on league and shop; blue accents on drive.
- **Firmware HUD:** blue accent, `#9AA1AC` muted text. The binaries in `firmware/bin` are not rebuilt yet.
- **Renders:** `cad/render/index.html`, `cad/render/blender_photo.py`, `cad/render/illus.js`, the GT-R study livery `cad/render/livery.js`.

### Open items
- **No vector master.** Everything is traced or keyed from a 1179 px JPEG. That is good enough for the screen and for small car marks (a few mm). Print, signage, merchandise and the waterslide set need the designer's SVG/AI file. When it arrives, put it in `src/v2/` and re-run `make_brand_v2.py` and `brand_vec.py`.
- **No typeface file** for the wordmark or tagline. They are images and outlines only, and UI text stays on system fonts.
- **Legal (for the attorney):** trademark search and registration for "VEXAR" and "VEXAR Micro Motorsport" with the mark, in Israel first. The sheet's header says "VEXAR RACING", while the lockup says "Micro Motorsport". Decide which is the legal and trading name.
- **Volt on the road:** on the driving HUD it competes with yellow flags (see the safety rule above, with the joystick as the one exception). The physical track's kerbs or flags must not use `#E4FF00` either.

---

## Brand v1 (2026-12-15 to 2026-12-22): superseded, kept for history only
Falcon head emblem, teal `#268E93`, grey `#918c8e`, chrome; files in `src/*.png` and `web/{lockup_hud,crest_shield,vrc_mark,eagle_teal}.png`. Do not use them in anything new.

### App / home-screen icon (2026-12-22)
- `web/v2_app_icon_180.png` (iOS apple-touch-icon) and `web/v2_app_icon_512.png` (Android, store): the Apex V centred on solid Obsidian Carbon `#0C0E11` with 18 % padding. It is opaque because iOS fills transparency with black or white.
- It is embedded (64-colour PNG, 2.7 kB) in `app_ui/drive.html`, `league.html` and `shop.html`, along with theme-color `#0C0E11` and the iOS web-app meta tags. The car's own page `firmware/vexar_car/web.h` carries one copy (the bin is not rebuilt).
- The Lovable app (VEXAR Remote Racing) uses the same V-mark icons in `public/icons/`.
