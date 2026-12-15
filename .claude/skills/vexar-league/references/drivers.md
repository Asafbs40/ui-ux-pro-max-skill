# Drivers, ratings and data

## Registration (minimum data)
- display_name (first name or nickname), car_number (unique per season), birth_year, guardian_consent (bool; required if under 18), contact (stored privately and never shown publicly), car_serial, phone_model.
- Public listing: display_name + car_number + rating band. Nothing else.

## Classes
- **Rookie**: the first 3 events, or rating < 1200.
- **Pro**: everyone else.
- **Junior**: under 16 (an extra standings table, same races).

## Rating (Elo-style, multiplayer)
- Start at 1200. After each final, the result is treated as head-to-head pairs, each pair scored 1 / 0.5 / 0. K = 24 / (n − 1).
- Rating is for seeding and classes only. It is never shown as a "score" next to a minor's full identity.

## Data model (sketch)
- `driver(id, display_name, car_number, birth_year, guardian_consent, contact_private, rating, created_at)`
- `car(serial, driver_id, wb_mm, fw_version, last_tech_at, status)`
- `event(id, name, date, venue, rules_version)`
- `session(id, event_id, kind{practice,qual,heat,final_a,final_b}, started_at)`
- `result(session_id, driver_id, pos, laps, best_lap_ms, status{fin,dnf,dsq}, penalties_s)`
- `latency_check(event_id, driver_id, median_ms, p95_ms, phone_model)`
- `incident(session_id, lap, drivers[], decision, steward_ids[])`
