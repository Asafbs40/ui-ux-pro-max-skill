# Driver pathway and tiers (RULES_VERSION 0.8)

Owner decision (2026-12-23), from the owner's infographic "RC championships in three tiers": like weight classes in boxing, each tier has its own races, standings and champion. Drivers start in the simulator, pass qualifying and race drivers at their own level. Every tier races the same sealed S-43 (AEQUITAS). A tier separates drivers by pace, never by equipment.

## 1. Pathway: simulator to title
1. **Simulator.** Practice on a digital twin of the hangar track (VEXAR Summit, three floors, lap 34.2 m on the 6.0 x 2.5 m table, `vexar-s43/track/summit2/README.md`). **10 clean laps in a row** unlock qualifying registration. A simulator time never places a driver in a tier: its physics and video delay are not the real car's.
2. **Qualifying.** Three attempts on the real table, in the same car for everyone. Pace = the average of the driver's **best 5 laps**, as a percentage of the reference time R. Only valid laps count (PING ≤ 60 ms for the whole lap).
3. **Tier choice.** The result sets the lowest tier the driver may enter. Any higher tier is allowed; a lower one is not.
4. **Monthly league.** Heats of up to 6 cars, 5 minutes each (`formats.md`). Points count only against drivers of the same tier.
5. **Regional championship.** The top 16 of each tier in each region. The Regional Champion wins the regional prize and a place in the World Final.
6. **World championship.** The regional champions, in three separate finals, give three World Champions. The Amateur and Pro World Champions move up one tier the next season.

## 2. Which tier
| Pace (avg of best 5, % of R) | May enter |
|---|---|
| ≤ 103% | Elite |
| 103–110% | Pro or Elite |
| > 110% | Amateur, Pro or Elite |

- Example from the infographic: R 22.1 s and a driver average of 23.9 s give 108.1%, so Pro or Elite. **22.1 s is a demo value:** replace it with a measured reference time before publishing.
- **Weigh-in every round.** If a driver's qualifying pace in 2 rounds of one season is under their tier's line (Amateur ≤ 110%, Pro ≤ 103%), they move up at the next season. Nobody is pushed into a higher price mid-season, and points scored stay with the driver.
- **The seat race (0.7).** Once both tiers have 12 drivers, the season ends with one heat of 4 cars: the last 2 of Elite (or Pro) against the first 2 of the tier below. The first 2 across the line drive in the higher tier next season, the other 2 in the lower one.
  - A seat can be lost only on the track: never for missed days, never for payment, and the licence (`incentives.md`) never goes down.
  - A driver who wins a higher seat may decline it, and then the next finisher gets it. Nobody is pushed into a higher price.
  - A driver whose pace is over their tier's line does not race down for an easier championship: the weigh-in above still applies.
  - `seat_race()` and `seats_after()` in `scripts/tiers.py`.
- **No sandbagging.** Qualifying pace is compared with the driver's simulator and league times. A qualifying lap more than 3% slower than the same driver's race laps in that round goes to the stewards (`race-control.md`). Proven sandbagging means disqualification from the round.
- `python3 scripts/tiers.py place 108.1`

## 3. Tiers, prices and what they include
| | Amateur (חובבן) | Pro (מקצוען) | Elite (עלית) |
|---|---|---|---|
| Price | $19 / month | $34 / month | $219 / month |
| Simulator | 10 h / month | unlimited | unlimited |
| Qualifying sessions | 1 / month | 2 / month | 4 / month |
| League place | Amateur league | Pro league | Elite league |
| Extra | standings and personal times | lap and video analysis, 1 track hour / month | 8 track hours / month, personal coach and telemetry, broadcast priority |

- Free drive (standby slots, `access.md`) stays open to everyone.
- **Broadcast priority** means more camera time. It is never grid priority: grids come from qualifying only.
- **No pay-to-win.** What a higher tier buys is practice, coaching and data. All tiers use the same car, firmware and latency budget. **Cars are drawn by lot before every heat**: car, battery and tyres come from the organiser. Tech inspection (`tech.md`) is identical.

## 4. Prizes (designed, not live)
| Tier | World Champion | Regional Champion |
|---|---|---|
| Elite | $1,000,000 | $100,000 |
| Pro | $150,000 | $15,000 |
| Amateur | $75,000 | $7,500 |

**How many subscribers fund it** (`python3 scripts/tiers.py prizes --regions 8 --pool-share 0.5`). The infographic's case: 8 regions, 50% of subscription income to prizes, one championship a year, 12 months a subscriber. The figures are before taxes and payment fees.

| Tier | Prizes a year | Drivers needed |
|---|---|---|
| Amateur | $135,000 | 1,185 |
| Pro | $270,000 | 1,324 |
| Elite | $1,800,000 | 1,370 |
| Total | $2,205,000 | |

With the infographic's example of 500 / 200 / 50 subscribers, subscriptions fund $163,500 and **$2,041,500 is missing**.

## 5. Close these before publishing any prize
- **Funding secured.** A prize is shown in the app or in marketing only when it is held in escrow, covered by a sponsor contract or insured (`tiers.py funded`). Until then it is a "target", or it is not shown. Owner, 2027-01-01: the plan is shown on the prizes page as a future plan that opens at 150 (Amateur), 170 (Pro) and 175 (Elite) drivers in a region, world finals when all 8 regions reach that; never as an offer, and never said to be paid from subscriptions. A million dollars that depends on future subscribers is the biggest risk in the plan. This applies the owner's rule that every garnish must be true.
- **Legal check in every country.** A paid entry plus a cash prize can count as gambling:
  - Israel: Penal Law sections 224–235.
  - USA: some states restrict paid-entry contests even when skill decides, and prizes of $600 or more need tax reporting.
  - Also needed: legal advice on paid-entry contests, prize tax, participant age, and the terms and rules.
  - `paymentsLive=false` and cash prizes stay off until written advice.
- **Identical cars.** Car, battery and tyres from the organiser, drawn by lot before every heat. Without this, money buys equipment and not skill.
- **No tier dropping.** Qualifying is checked against the simulator and league times. A driver who beats the top of their tier twice moves up.
- **18+ for cash.** Minors race for trophies. A guardian pays a minor's subscription.
- **Subscription law.** Cancel anytime, notice before renewal, prices in USD and ILS with VAT.
