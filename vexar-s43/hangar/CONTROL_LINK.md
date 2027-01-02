# VEXAR Control and the public app: the link

The owner runs the public app (VEXAR Remote Racing) from VEXAR Control. This file is the contract both sides build to.

## Principles
1. **Two systems, one direction.** VEXAR Control calls the app. The app never calls Control and never waits for it. If Control is off, the app goes on with the last published values; if the table is empty, with the defaults in its code.
2. **Every thing has one home.** What drivers see (prices, shop, rounds, hangars, results) lives in the app. Work (tasks, money, contacts, agents, drafts) lives in Control. Control shows the app's values live and keeps no second truth.
3. **Draft, look, publish, undo.** A change is a draft in Control, shown as old beside new and as it will look on the phone. Only the owner publishes. Every publish is a version and can be undone.
4. **Agents draft, never publish.**
5. **The app checks again.** Types, limits and rules are enforced in the app too.

## Security
- Requests are signed with Ed25519. Control holds the private key on its server only; the app holds the public key. There is no shared secret and the owner pastes nothing.
- Signed text: method, path, time in ms, nonce, SHA-256 of the body, joined by new lines. Headers `x-vexar-time`, `x-vexar-nonce`, `x-vexar-signature`. Older than 60 s or a used nonce is refused. No key set: every call is refused.
- Limits on size and rate. One answer for every refusal. Everything is logged, without personal values.

## Calls (`/api/control/v1`)
| Call | What |
|---|---|
| `GET /state` | settings with version, shop, hangars, rounds, counts of drivers |
| `POST /settings` | `{base_version, changes: {key: value}, note}`; a wrong `base_version` is a conflict, nothing is saved |
| `POST /settings/undo` | back to an earlier version, as a new version |
| `POST /catalog` | price, stock state, shown in shop |
| `POST /hangars`, `POST /rounds` | create, change, open and close registration |
| `GET /drivers` | callsign, number, country, joined, entries. Never e-mail, birth year or guardian |

## What the owner controls
| Area | Keys |
|---|---|
| Prices | `price.amateur`, `price.pro`, `price.elite`, `price.training_hour` (USD, two decimals, 0 to 10,000), prices of shop items |
| Plans | names, one line, benefits (Hebrew and English together), shown or hidden |
| Shop | item shown, price, stock state |
| Races | hangars, rounds, places, registration, latency limit |
| Home | notice line (HE + EN, from, to), order and visibility of the optional parts |
| Pages | shop, prizes, simulator trial, AI driver picture: on or off |
| Prize plan | amounts and driver counts; always marked as a plan |
| Sponsors | presenter with contract reference, dates and category; barred categories refused |

## Not from here, on purpose
- **Taking money.** `paymentsLive` is not a setting. A price is a planned price until the lawyer and the accountant have approved and the payment system is built.
- **Driving.** Feel of the joysticks, car limits, video, safety stop, track.
- **Results.** Confirmed in race control, not as a setting.
- **Legal text, operator details, points.** Need a version and a repeat consent, so they go through a reviewed release.
- **Past prices.** A change is for the future; the log keeps what was shown and when.
