# VEXAR growth: the product is the advertising machine

Owner decision, 2027-01-01. One question is asked of every screen before it ships: **if someone records this screen and posts it, does it stop the scroll?** Clean, sharp, premium, dark, no toy feeling. Every number on a shared picture or clip is measured in that session.

## Built in the app
| Piece | What it does | Where |
|---|---|---|
| Race card | 1080 x 1920 picture right after the flag: place, best lap, top VEXAR Speed, address | `src/lib/social-art.ts` |
| Clip | 12 seconds, 9:16, filmed on the device from the best moment of the session, with timer, delta, positions, logo, address and sound | `moments.ts`, `clip.ts` |
| One-button share | the phone's own share sheet; on a computer it saves the file | `share.ts`, `share-studio.tsx` |
| Beat my lap | a link that holds the lap, the ghost and the settings. Nothing is stored with us | `challenge.ts`, `/beat` |
| Personal target | after a solo session the next ghost is the driver's own best lap, 0.4 s faster, never faster than the car can go (27.6 s) | `sim-record.ts` |
| Measured gain | "You found 1.4 seconds in this session", only from flying laps and only over 0.3 s | `sim-record.ts` |
| Driver record | public page by permanent car number: seasons, races, rivals from 3 meetings | `/drivers/N`, `career.ts` |
| Presenting slot | one partner line per kind of moment. The list is empty until a contract is signed | `presenting.ts` |
| Prize plan | on `/prizes`, marked as a future plan with the driver counts that open it | `prize-plan.ts` |

Limits: the clip comes from the simulator. A clip of a real race needs the hangar recording. Sharing, the file format and the frame rate are not checked on a real phone.

## Advice 1: sports media (athletes and advertisers)
| Advice | Decision |
|---|---|
| Permanent number, career page, rivalries | Adopted, built |
| Promotion and relegation | Adopted as the seat race, rules 0.7: from 12 drivers in a tier, 2 places. A licence is never lost, and nobody drops for absence or payment |
| "Presented by" moments, clips with a partner line | Adopted, slot built, empty |
| Public decisions and appeals | Race Control already publishes every decision with its reason |
| Boards on the track | Adapted: in the video only. Owner's rule: no advertising on the physical track |
| Naming rights to parts of the car | Adapted: livery and video only. The cars stay equal |
| Revenue share, seat contracts, salary cap | Held until there is revenue and a lawyer's structure |
| Cash bounty heats | Held: legal opinion, 18+. An 18.42 s lap is impossible on Summit; the limit is about 27.4 s |
| Finals in named cities | Held: nothing is announced before it is booked |
| Tyre and surface wear graphs | Held: not measured |
| Energy drinks, unskippable ads | No: many drivers will be minors |

## Advice 2: from free simulator to paying driver (poker-style funnel)
The direction is right: sell the step from the sofa to the real grid, at the moment the driver feels it. We take the sport in it and leave the casino.

| Advice | Decision |
|---|---|
| A target that is always close | Adopted, built: the driver's own ghost, 0.4 s ahead. Not "the last driver who got in": that driver does not exist yet, so the number would be invented |
| An offer based on the driver's own data | Adopted, built: shown with the measured gain. Today it leads to a free account, because no seat can be sold yet |
| Ladder instead of a hard sell | Already our ladder: simulator, 3 qualifying attempts, tier, league |
| Free heat with a ticket to a real one | Adopted as the **Grid Ticket**, phase 2. Won by driving, free to enter, one seat in a real practice heat, no cash value, cannot be sold |
| Ticket valid for 48 hours | Adapted: valid for the named heat, or 30 days. The real date of a real seat is urgency enough |
| Bring a friend, get a ticket | Adapted: both get a place in the same practice heat once the friend finishes a clean lap. Adults only, with a monthly limit |
| Deeper data for paying drivers | Adopted: sectors, racing line, comparison with the tier leader. Safety, latency and the car stay equal for everyone |
| Clips only for paying drivers | No: the free driver's clip is our advertising. Paid drivers get the clip of the real race |
| A watermark on a free driver's portrait | No: every picture already carries the VEXAR name, and the AI label stays for all |
| "Re-buy, try again now" after a near miss | No payment on that screen. "Chase your target" is free |
| A simulator time that opens the league | No: a simulator time never places a driver in a tier. It can open the door to a free qualifying attempt on the real car |
| Lap targets 18.80 and 18.95, track of 6 x 2.5 m | Wrong for us: a lap of Summit takes about 31 s, 27.4 s at the limit |
| A 7-day trial, then $19 | Held: nothing is charged (`paymentsLive=false`). A trial that renews needs a clear notice before the charge and an easy cancel |

Why not the casino part: paid entry, a chance to win and a prize together can count as gambling, and some drivers will be minors. Countdown pressure and pay-to-retry would also damage a sport brand.

## Phase 2: needs the owner
1. **Hangar with a real car on the gateway.** Without it a ticket has nothing behind it.
2. **Database change** (the owner's OK): `grid_tickets` (driver, heat, reason, valid until, used) and a weekly free heat with server-checked laps. A simulator lap is made on the driver's device and can be faked, so a ticket needs the server to replay the inputs.
3. **Lawyer:** tickets, invitations, the prize page, the trial and its renewal.
4. **Real-race clips:** gateway recording, broadcast overlay, the same moment finder. Other drivers by number only, minors without a face, and the driver chooses to share.

## What we measure
| Question | Number | Today |
|---|---|---|
| Does the product advertise itself? | visits to `/beat` for each finished session | page visits only |
| Does a guest become a driver? | accounts for each finished session | needs the database OK |
| Does a ticket become a plan? | plans within 30 days of a ticket heat | phase 2 |
| What does a partner get? | measured seconds on screen | `broadcast/vads.py`. Media value is reported only as an estimate |

No target is set before there are real visitors to compare with.
