# Third-party skills

Installed in this repo after reading their code (no network calls except where noted). Each folder keeps its own LICENSE.

| Skill | Source | License |
|---|---|---|
| frontend-design, webapp-testing | github.com/anthropics/skills | Apache-2.0 |
| hallmark | github.com/Nutlope/hallmark (scripts/imagegen.mjs removed: it calls a paid external API) | MIT |
| jlcpcb, pcbway, emc | github.com/aklofas/kicad-happy | MIT |
| esp32s3-cam | github.com/alexex1993/mcu-skills (esp32s3-cam-40pin) | MIT |
| dfm-review, tolerance-stackup, material-selection, machine-element-sizing, design-review-package | github.com/BaratiLab | MIT |
| product-designer | github.com/shawnlix/claude-product-designer-skill @76c2b29 (text only, no scripts; image generation expects the separate nano-banana skill and a Gemini key, not installed: VEXAR uses its CAD render pipeline instead) | MIT |
| express | uploaded by the owner (SKILL.md v1.0.1, DAE "engineer" plugin). Inactive here: every step calls `dae-core` scripts (`dae_resolve.py`, `dae_ship.py`, ...) and expects `feature.md`/`CHARTER.md`, none of which is in this repo | unknown (owner-supplied) |

Own: `vexar-league` (VEXAR league rules, standings, ratings).
