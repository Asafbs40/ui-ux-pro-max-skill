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
| vehicle-dynamics, tire-mechanics, suspension-design, steering-system, worm-gears, gear-design, snap-fits, polymer-engineering, impact-analysis, lightweighting, multibody-dynamics, threaded-fasteners, press-fit | github.com/MP-AI-20/mechanical-engineering-skills @50434c7 (SKILL.md only; the `vault_notes.json` indexes point to notes that are not in that repo) | MIT |
| linkage-synthesis, quick-fea, mechanical-teardown, engineering-calc-report | github.com/BaratiLab/mechanical-engineering-skills @119b1a9 (quick-fea needs `gmsh scikit-fem`; scripts not run here) | MIT |
| vehicle-design | github.com/omer-metin/skills-for-antigravity @e8dcf4e (frontmatter description shortened to 1024 chars; full text kept at the top of the body) | Apache-2.0 |
| vibe-industrial-design | github.com/luckiday/vibe-hardware @d2b5031 (same description change; Blender finals need Blender, not installed) | MIT |
| form-derivation, reduction-methodology, material-intention | github.com/Everyone-Needs-A-Copilot/knowledge-copilot @5f0687c (non-standard frontmatter keys moved under `metadata`, `allowed-tools` removed) | MIT |

Own: `vexar-league` (VEXAR league rules, standings, ratings).
