# VEXAR Remote Racing (Lovable): audit against the F1 Sporting Regulations

Project: VEXAR Remote Racing (`0f81d2a2-...`). The original project 885e3d73 was not touched.

## Gaps found (before)
1. DNF/DSQ drivers were ranked and scored points.
2. There was no 90% classification rule.
3. The season tie-break was alphabetical (F1 uses countback).
4. There was no qualifying, no grid order and no session type.
5. A lap could not be deleted for track limits.
6. A penalty was seconds only: no DSQ, drive-through, grid drop, warning or reprimand, and no public reason.
7. Results were published or not, with no provisional/final step.
8. No flags, no red flag that stops all cars, and no interval column.
9. The scale said 1:32 and the description said 1:64, but the car is 1:43.

## What was done
- **Project knowledge updated:** the 1:43 S-43 car, a Sporting Standard section, and red flag = neutral control. This cost no credits.
- **Task D1, partial:**
  - The migration was applied: session_type, results_status (provisional/final) + finalised_at, a trigger that locks final results to admin only, dns/dsq, grid_position, lap deleted + reason, penalty type/lap/grid_places.
  - The classification logic was written, and the copy now says 1:43.
  - The workspace then **ran out of credits**: no screens, no tests, no commit from the agent's side.
- **Local check of the new logic (`d1_classification.test.ts`), 12/13 pass:**
  - Pass: the 90% rule (including 7/13/19/23/30/70 laps), DSQ, drive-through +20 s, warning/reprimand without time, deleted lap, DNS, qualifying (tie by time of setting + grid drop), countback, no alphabetical tie-break, heats without points.
  - **Fail (a mistake in my own spec):** in F1, a car that retired after covering ≥90% is classified and scores. The code marks it DNF. The project knowledge has been corrected.

## When credits are back: send to Lovable (one message)
"Finish Task D1 per the project knowledge:
(1) classifyRace: a DNF entry with at least 90% of the winner's laps is classified and scores (F1); below 90% show DNF.
(2) Add the unit tests from vexar-s43/app/d1_classification.test.ts.
(3) PROVISIONAL/FINAL badge, Stewards decisions list, marshal controls (session type, delete lap, typed penalty, provisional to final with confirm).
(4) RLS tests for the new columns. Then build, type-check, tests, EN/HE at 390px."

Next, Task D2: Race Control flags (RED stops all cars), an interval column in the timing tower, and a public Race Control log.
