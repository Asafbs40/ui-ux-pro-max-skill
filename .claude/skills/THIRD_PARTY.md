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
| esp32-camera-pipeline, esp32-dma-cache-psram, esp32-freertos, esp32-multicore-and-ipc, esp32-wifi-reliability, esp32-http-server, esp32-power-integrity, esp32-pwm-and-timing, esp32-memory-and-heap, esp32-field-gotchas, esp32-battery-and-charging, esp32-emc-and-enclosure | github.com/Esmail-sarhadi/esp32-agent-skills @37c9e6b (only the hand-written skills; the ~150 template-generated ones were left out) | MIT |
| mediamtx-server, ffmpeg-whip, ffmpeg-streaming, obs-websocket | github.com/damionrashford/media-os @5014c1e | MIT |
| webrtc-realtime-media-streaming | github.com/hamzabellouch/agent-skills @e905af2 | MIT |
| ad-creative, paid-ads | github.com/alirezarezvani/claude-skills @40b19f3 | MIT |
| sponsorship-context, price-sponsorship-packages, write-a-sponsorship-prospectus | github.com/rdoyle99/event-sponsorship-skills @ab7be58 (built for B2B conferences and the ConferenceDB connector, which is not connected; its price medians are US conference prices, not motorsport) | MIT |
| unslop-anything | github.com/erkamyaman/unslop-anything @b132a03 | MIT |
| ga-input-controls | github.com/HKUDS/Game-Anything @f128196 | MIT |

Own: `vexar-league` (VEXAR league rules, standings, ratings).

### Added: CTO, tournaments, Lovable (instruction-only, no scripts; licence not verified from this session because the GitHub API is limited to the project repo)
| Skill | Source | Licence |
|---|---|---|
| startup-cto | github.com/LeoYeAI/agent-master-skills skills/startup-cto | not verified |
| staff-review | github.com/c-kick/hnl-agent-skills staff-review | not verified |
| game-theory-and-matchmaking | github.com/nickgallick/perlantir-fleet (Elo/Glicko-2, brackets) | not verified |
| riot-esports-manager | github.com/theneoai/awesome-skills (league ops, formats, player welfare) | not verified |
| motorsport-fundamentals | github.com/Munna93s/opencode-server (SkillDB automotive pack) | not verified |
| motorsport-design-craft | github.com/rishabharidas/whats-happening-at-f1 (F1 timing-screen UI) | not verified |
| lovable-mcp | github.com/Flo-Wei/Hacktoberfest2026 (Lovable MCP usage) | not verified |
| lovable-integration | github.com/bg-szy/TOP-SKILLS skills/marketplace/lovable | not verified |

### Added: chassis appearance and 3D printing (plastic, rubber, metal). SKILL.md only, no scripts
| Skill | Source | Licence |
|---|---|---|
| additive-manufacturing, elastomer-design, rubber-engineering, investment-casting | github.com/MP-AI-20/mechanical-engineering-skills | MIT (same repo as above) |
| prepare-print-model | github.com/pjt222/agent-almanac | MIT (per its frontmatter) |
| 3d-printing | github.com/TimCodes/claude-skills (its scripts/ were not copied) | not verified |
| 3d-printing-filaments | github.com/johntrandall/claude-plugin-3d-printing | not verified |
| automotive-design-engineer | github.com/theneoai/awesome-skills | not verified |
| mesh-processing | github.com/Abhinavbwj/Claude-skills-for-Computational-Designers | not verified |
