---
name: vexar-league
description: Run and design the VEXAR 1:43 FPV phone-driven racing league - race schedule, heat allocation, formats, points, teams, race control, latency fairness, tech inspection of S-43 cars, driver registration and ratings, standings. Use for anything about VEXAR events, rules, scoring, scrutineering, driver/player management or the league data model.
---

# VEXAR League

The league races 1:43 FPV cars (VEXAR S-43), each driven from the driver's own phone. It starts in Israel. Its name for equal machinery is **AEQUITAS**: every car is built to the same spec, and the driver makes the difference.

## Principles (in priority order)
1. **Latency decides.** A technical or rules decision is judged by its effect on control latency (glass-to-wheel) and on how equal that latency is across drivers. If two options are equal on latency, pick the simpler one.
2. **Equal machinery (AEQUITAS).** Only sealed spec parts may be used. Setup freedom is limited to the items in `references/tech.md`.
3. **The glass after the juice.** Once latency and equality are safe, present everything on purpose: cars, events, results and the app. Follow `vexar-s43/PRESENTATION.md` ("the glass and the juice", owner rule). Presentation never changes a car's race performance.
4. **Safe and kind.** Many drivers will be minors. Collect the least data you can, get guardian consent, and publish no personal data.

## Hard guardrails
- All user-facing text in **Hebrew and English**. Code and identifiers stay in English.
- `paymentsLive=false`: the Amateur / Pro / Elite plans ($19 / $34 / $219 a month) are designed but charge nothing until an attorney and an accountant sign off. Cash prizes stay off (paid entry + prize can be a prohibited game or lottery under Israeli law). Cash-prize races are 18+ only. A prize is shown only once it is funded (escrow or signed sponsor).
- Send no emails, publish nothing and post nothing without explicit approval.
- Minors: show first name plus car number only, never contact details. A guardian consent flag is required before a minor races.
- Legal structure (association, company or non-profit, and a possible future exit) is flagged for an attorney. Do not decide it.

## How to use
- Plans (Free, Amateur $19, Pro $34, Elite $219 a month), slot rules, cash-prize legal gate: `references/access.md`; day slot allocation: `python3 scripts/slots.py day.json`
- Driver pathway (simulator → qualifying → tier), the three tier championships, prize ladder and its funding: `references/tiers.md`; `python3 scripts/tiers.py place 104.2` / `prizes --regions 5` / `funded escrow.json`
- Free-drive incentives (licence ladder, weekly challenge, sector owners, Wildcard, Hall of Fame plate): `references/incentives.md`; `python3 scripts/progress.py laps.json`
- Formats, points and tie-breaks: `references/formats.md`
- Race control, flags, penalties and the latency fairness rule: `references/race-control.md`
- Tech inspection checklist for the S-43: `references/tech.md`
- Registration, ratings and the data model: `references/drivers.md`
- Event day plan + heat allocation (≤6 per heat, snake from qualifying, latency band ≤20 ms, team-mates apart, channels): `python3 scripts/heats.py event.json`
- Driver and team standings: `python3 scripts/standings.py results.json` (formats in the script docstrings)
- Pre-heat check before every heat: `references/tech.md`. Decisions log: `references/race-control.md`
- Tests: `for f in tests/test_*.py; do python3 $f; done`

When you write rules, keep each rule one sentence with a number. When a rule changes, bump `RULES_VERSION` in `scripts/standings.py` and note it in the change log in `references/formats.md`.
