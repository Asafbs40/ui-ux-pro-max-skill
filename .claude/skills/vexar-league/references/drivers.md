# Drivers, ratings and data

## Registration (minimum data)
- display_name (first name or nickname), car_number (unique per season), birth_year, guardian_consent (bool; required if under 18), contact (stored privately and never shown publicly), car_serial, phone_model.
- Car number 1 belongs only to that year's season champion; all other drivers are numbered from 2 up. Still open: which of the three tier champions carries it.
- Public listing: display_name + car_number + rating band. Nothing else.

## Teams
- A team has 2–3 registered drivers and a name (no sponsor logos without approval).
- Team standings: the best 2 drivers of the team in each round (`team_standings` in `standings.py`).
- Team-mates are split across heats where possible (`heats.py`). A driver may change team only between seasons.

## Tiers (v0.3; replaces the Rookie/Pro classes)
- **Amateur / Pro / Elite**, placed by real-car qualifying pace and chosen by the driver within the allowed zone (`tiers.md`).
- **Junior**: under 16, an extra standings table inside each tier (trophies only).

## Rating (Elo-style, multiplayer)
- Start at 1200. After each final, the result is treated as head-to-head pairs, each pair scored 1 / 0.5 / 0. K = 24 / (n − 1).
- Rating is for seeding and classes only. It is never shown as a "score" next to a minor's full identity.

## Data model (sketch)
- `team(id, name, season)`
- `driver(id, display_name, car_number, team_id, birth_year, guardian_consent, contact_private, rating, tier, plan, created_at)`
- `qualifying(driver_id, event_id, pace_pct_r, clean_laps, sim_gate_passed)`
- `prize_fund(season, tier, kind{world,regional}, region, amount_usd, source{escrow,sponsor}, verified_at)`: a prize is shown only when a row covers it
- `car(serial, driver_id, wb_mm, fw_version, last_tech_at, status)`
- `event(id, name, date, venue, rules_version)`
- `session(id, event_id, kind{practice,qual,heat,final_a,final_b}, started_at)`
- `result(session_id, driver_id, pos, laps, best_lap_ms, status{fin,dnf,dsq}, penalties_s)`
- `latency_check(event_id, driver_id, median_ms, p95_ms, phone_model)`
- `heat_entry(session_id, driver_id, grid, channel)`
- `precheck(session_id, driver_id, passed, battery_v, fw_hash, ping_ms, notes)`
- `decision(id, session_id, time, lap, type, car_numbers[], decision, evidence, steward_ids[], appeal)`
