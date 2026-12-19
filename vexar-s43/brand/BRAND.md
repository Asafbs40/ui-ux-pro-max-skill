# VEXAR brand: the only official assets

Source: Asaf, 2026-12-15. These files replace every earlier colour or logo (gold, blue, ivory, text wordmarks).

## Decision, 2026-12-19 (Asaf: "ראש בז")
- **Emblem:** the falcon head. It is the bird-head artwork in these files; filenames and code keys still say `eagle` (`eagle_teal.png`, `brand_solid("eagle", ...)`), which are the falcon head.
- **Primary teal: `#268E93`** (measured on `lockup_horizontal_teal_on_white.png`). The CAD, renders, app UI, viewer and track art used `#00959e` (the brighter crest file). They now all use `#268E93`.

## Car livery, 2026-12-19 (Asaf sent a reference image: colours and graphics only, not its car)
- White body; a teal `#268E93` lower sweep rising to the rear, ending in three claw strokes; teal arch outlines.
- Twin hood stripes and a roof-to-tail centre stripe in teal.
- Doors: a teal disc with the white falcon, then VEXAR and RACING.
- Hood falcon and ducktail wordmark in teal; tail falcon bright; lamp sockets, mouth, diffuser and scoop mouths black.
- Source of truth: `cad/render/paint_rx1.py`. To be made as a waterslide/vinyl set (not made yet).

## Palette (sampled from the files)
| Role | Hex |
|---|---|
| Teal, primary (VEXAR RACING text, checkers) | `#268E93` |
| Teal, light (falcon highlights) | `#28a0a8` |
| Teal, deep (falcon shadows) | `#186068` |
| Grey wordmark (VEXAR, shield) | `#918c8e` |
| Chrome / gunmetal | the falcon artwork itself, not a flat colour |
| Black / white | backgrounds and text |

## Files in `src/` (original, transparent PNG, 2000x2000)
- `lockup_chrome_teal_on_black.png`: chrome falcon head, teal checkers, grey VEXAR. Main lockup on dark backgrounds.
- `lockup_chrome_grey_on_black.png`: the same with grey checkers.
- `crest_shield_grey_on_black.png`: grey shield with "UNLEASH YOUR INNER RACER" and VEXAR RACING.
- `crest_teal_on_black.png`: the same without the shield, in teal.
- `lockup_horizontal_teal_on_white.png`, `lockup_horizontal_black_chrome_on_white.png`, `lockup_black_on_white.png`: for light backgrounds.
- `eagle_chrome.png`, `eagle_teal.png`, `eagle_teal_checkers_on_white.png`: the falcon head on its own.
- `wordmark_vertical_grey.png`, `tagline_black.png`.
- `vrc_teal_on_white.png`: league mark VRC, "VEXAR RACING CHAMPIONSHIP".

## Web copies in `web/` (small, quantised, for the app HUD served by the car)
`lockup_hud.png`, `crest_shield.png`, `vrc_mark.png` (the large letters only), `eagle_teal.png`.

## Open items
- The small line in `vrc_teal_on_white.png` reads "CHAMPIOSHIP", which is missing an N. For now the HUD uses only the large letters VRC.
- The chassis uses vector outlines of the falcon head, VEXAR and the checker streaks, traced from these files by `../cad/brand_vec.py` into `../cad/brand_vec.json`. If the logo changes, run it again.
- There is no tagline or wordmark font file. The tagline and wordmark are images only, so the HUD text uses system fonts.
