# Access, free drive and subscription (RULES_VERSION 0.4)

## Plans
v0.3 (owner, 2026-12-23): the single Racer plan becomes three tiers. Pathway, placement, championships and prizes: `tiers.md`.

| | Free (registered) | Amateur, $19 / month | Pro, $34 / month | Elite, $219 / month |
|---|---|---|---|---|
| Simulator | yes (gate to qualifying) | 10 h / month | unlimited | unlimited |
| Qualifying sessions | n/a | 1 / month | 2 / month | 4 / month |
| Free drive on an open slot | standby only, 2 a day | book up to 24 h ahead, 4 a day | same | same |
| Included track hours | n/a | n/a | 1 / month | 8 / month |
| Session length | 5 min + 3 min turnaround (battery swap, car reset) | same | same | same |
| League race entry | no | the Amateur league | the Pro league | the Elite league |
| Cash-prize races | no | **18+ only**, and only after legal review | same | same |

- **Why 5 minutes.** A 1S pouch in the S-43 gives about 8–10 min of hard driving. 5 min leaves margin, so the battery never sags in the middle of a session. Sag would raise latency, and latency rules everything.
- **Slot = one car (or one station) × one time window.** Booked slots go to paid plans first. Open slots are filled from the standby queue in arrival order. A no-show releases the slot after 60 s.
- **Entry pace.** The qualifying pace sets the lowest tier allowed: ≤ 103% R Elite, 103–110% R Pro or higher, above 110% R any tier (`tiers.md`). Choosing up is allowed, choosing down is not.
- **Fair use.** The daily cap counts started sessions only. A session cut by a technical fault (car or link) is refunded to the daily count.

## Planned: training hour, $9.90 (owner, 2026-12-23; not built, not live)
- 60 minutes of driving on the real track, no subscription needed, used in any split (9 min, then 21 min leaves 30), **no expiry date**.
- Rules, build tasks and the open cost check: `vexar-s43/WORKPLAN.md`, item 1.

## Hard guardrails
- `paymentsLive=false` until an attorney and an accountant sign off. Until then the subscription button explains the pilot and charges nothing.
- **Cash prizes = open legal question. Do not switch on without written advice.** Paid entry plus a prize can count as a prohibited game, lottery or betting under the Israeli Penal Law (sections 224–235). The attorney decides the structure: skill-only format, a separate prize sponsor, or no cash prizes and trophies or credit instead.
- **Subscription law.** Israeli consumer-protection rules apply to recurring charges: clear cancel-anytime, notice before renewal, VAT. Prices are shown in USD and ILS. All of this goes to the attorney and accountant before launch.
- **Minors.** Free drive needs guardian consent. A minor may hold a subscription only with a guardian as the payer. Minors take part in no cash-prize races.
- No emails or SMS are sent automatically, and nothing is published without approval.
