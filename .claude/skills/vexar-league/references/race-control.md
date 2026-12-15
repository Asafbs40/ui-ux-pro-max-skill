# Race control

## Latency fairness
- Before racing, each driver's phone-and-car pair is measured glass-to-wheel: tap → wheel moves, by 240 fps camera, 5 samples, median.
- **Eligibility:** median ≤ 60 ms, and jitter (p95 − p50) ≤ 15 ms.
- **Fairness band:** in one heat, the spread between the slowest and fastest median is ≤ 20 ms. Race control may reassign channels or phones-to-heats to meet it.
- During the race, the app's PING and FPS telemetry is logged. If a driver's link drops below 15 FPS or goes above 120 ms ping for more than 2 s, it is a **technical yellow**. That driver may rejoin without penalty, and the incident is not counted against them.
- No driver may use a phone, router or band that is not in the approved list for that event.

## Flags (shown in the HUD in both languages, plus a track light)
- Green: racing. Yellow (sector): no overtaking in that sector. Red: all cars stop and the session is suspended.
- Blue: a faster car is lapping you, so give way within 1 lap. Black: disqualified, leave the track. Chequered: finish.

## Penalties
| Offence | Penalty |
|---|---|
| Jumping the start | +3 s |
| Overtaking under yellow | +5 s |
| Causing a collision (stewards decide) | +5 s, then a drive-through on a second offence |
| Cutting the track to gain time | lap deleted (qualifying) / +3 s (race) |
| Illegal part or firmware | DSQ for the event |
| Abuse toward a person | black flag |

Stewards: 2 people who are not racing in that heat. Appeals go to the event director within 15 min, and their decision is final.
