# VEXAR S-43 — Engineering review (v0.7 pass)

Done with the installed skills: worm-gears, vehicle-dynamics, tire-mechanics, steering-system,
impact-analysis, polymer-engineering, threaded-fasteners, esp32-emc-and-enclosure,
esp32-camera-pipeline, esp32-power-integrity. Inputs: mass 54.9 g, wheelbase 61.5 mm,
CG height 11.6 mm, weight split 40/60, tyre μ ≤ 0.9, top speed about 1.5 m/s.

## 1. Worm drive: self-locking, and what follows from that

| Worm | Lead angle λ | μ | Friction angle φ' | Forward efficiency | Backdrive |
|---|---|---|---|---|---|
| stock 1-start, m0.3, PD 3.0, 20:1 | 5.71° | 0.10 | 6.07° | 48% | **locked** |
| stock 1-start | 5.71° | 0.15 | 9.07° | 38% | **locked** |
| 2-start option, 10:1 | 11.31° | 0.15 | 9.07° | 54% | 20% |

Formulas: η = tan λ / tan(λ+φ'), φ' = atan(μ / cos 20°).

**What follows:** with λ < φ' the rear axle cannot spin the motor. A sudden throttle-off works
like pulling the handbrake: the rear wheels lock, and with any steering angle the car spins.
**Firmware fix (v0.7):** when slowing down, deceleration is limited to what the rear tyres can
take inside the friction circle:

    a_max = 0.44 · sqrt((μg)² − a_lat²),   with μ = 0.9 and 0.44 = 0.6 rear share × 0.85 margin / (1 + μh/L)

| a_lat | a_x max |
|---|---|
| 0 | 3.9 m/s² |
| 0.5 g | 3.2 m/s² |
| 0.75 g | 2.2 m/s² |
| 0.85 g | 1.3 m/s² |

Drive sim, 5 laps × 6 seeds:

| | Rear-lock spins per lap, RACE rookie | RACE average | Lap time, rookie | Lap time, average |
|---|---|---|---|---|
| v0.6 | 0.07 | 0.10 | 13.83 s | 11.84 s |
| v0.7 | **0** | **0** | 13.78 s | 11.81 s |

The limit applies only while slowing on throttle-off. Failsafe and full braking keep their
original path, so a stop on loss of link is not slowed down.

## 2. Handling (bicycle model)

Cornering stiffness is load-sensitive, C ∝ Fz^0.8–0.9, at about 6–12 per rad per unit load.

| C/Fz | exponent | K_us | v_crit |
|---|---|---|---|
| 6 | 0.8 | −0.77°/g | 6.7 m/s |
| 8 | 0.8 | −0.58°/g | 7.7 m/s |
| 12 | 0.9 | −0.19°/g | 13.4 m/s |

- The car is slightly oversteering, because 60% of the weight sits on the rear.
- The critical speed is 4.5 to 9 times the top speed (1.5 m/s), so the car is stable.
- Rollover threshold ≈ 1.25 g, which is above μ = 0.9, so the car slides before it tips.
- Optional: a 6.5 mm rear tyre instead of 5.5 mm, if testing shows a nervous rear.
- Steering: Ackermann 100% and caster 4° stay as they are. At these speeds the slip angles are
  small, so Ackermann is correct.

## 3. Crashes into the barrier

Kinetic energy at 1.5 m/s: 62 mJ.

| Barrier | Crush distance | Average force | Average deceleration | Load on the 7.5 g battery |
|---|---|---|---|---|
| hard | 1 mm | 62 N | 115 g | 8.4 N |
| 5 mm foam | 5 mm | 12 N | 23 g | 1.7 N |

**Recommendation:** at least 5 mm of EVA/PE foam on every barrier. Mount the battery with a
hook-and-loop strap and a pad, not only double-sided tape. The camera's FPC is the weak point
in a head-on hit, so it should not be under tension.

## 4. Plastics and screws (PA12)

- Thread-forming screws in PA12 lose preload through creep: 20–40% in the first weeks.
- Use a light threadlocker (222). If a screw loosens a second time, switch to M2 brass heat-set
  inserts.
- Do not tighten repeatedly into the same hole. After the third reassembly, step up a screw size
  or fit an insert.

## 5. EMC and power

- **Add a 100 nF X7R capacitor across the 8520 motor terminals**, and optionally 2 × 47 nF from
  each terminal to the can.
- Twist the motor leads.
- Why: commutation noise reaches the camera (green/torn frames) and the ESP's EN line (resets).
- Antenna: keep the battery and copper ≥ 10 mm away from the XIAO's antenna. The shell is
  plastic, which is fine.
- Already in the design: 220 µF on the motor rail, 100 µF on the ESP rail, and the TPS63802.
  This is enough for the camera's burst current plus Wi-Fi transmit.

## 6. Thermal

- The ESP32-S3 at full Wi-Fi transmit plus camera streaming dissipates about 0.6–0.8 W inside a
  closed shell.
- Nothing in the design took this into account before.
- **v0.7:** the internal chip temperature is sampled every 2 s and sent in telemetry (`tc`). The
  HUD shows **HOT** at ≥ 75°C.
- To do on the bench: drive 10 minutes with the shell on and record `tc`. If it is above 80°C,
  add vent slots behind the front wheels and a small copper pad under the XIAO.

## Not verified

- No measurement on a real car: the worm's real μ, chip temperature in the shell, actual tyre μ,
  and the deceleration limit on track.
- The handling numbers are a linear model with assumed cornering stiffness.
- The impact numbers are averages; real force peaks are higher.
- quick-fea was not run (running the third-party script was blocked).
