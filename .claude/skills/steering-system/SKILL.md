---
name: steering-system
description: Automotive steering system design — Ackermann geometry, steering ratio, rack-and-pinion sizing, power steering (hydraulic EPS vs. EHPS), column and intermediate shaft design, toe, caster, camber, kingpin inclination, scrub radius, steering effort (road feel), bump steer, returnability, SAE J670 terminology, FMVSS 203/204, steering column energy absorption, and steer-by-wire.
metadata:
  priority: 7
  promptSignals:
    phrases:
      - "steering system"
      - "Ackermann geometry"
      - "rack and pinion"
      - "power steering"
      - "steering ratio"
      - "EPS steering"
    minScore: 3
---

# Automotive Steering System Design — Complete Skill

## Steering Geometry — Ackermann Principle

### Ideal Ackermann Condition

**Problem:** during turning, inner and outer wheels must trace concentric circles → different turn radii → different steer angles

**Ideal Ackermann geometry:**
cot(δ_o) - cot(δ_i) = t/L  [relationship between outer steer angle δ_o and inner δ_i; t = track width; L = wheelbase]
For small angles: δ_i - δ_o ≈ δ_avg × t/L  [outer wheel steers less than inner]

**Exact Ackermann (100%):**
Steering linkage geometry forces all wheels to steer toward common center point
Inner tie rod pivot must lie on line from rear axle centerline through inner front wheel

**Practical systems:**
Passenger car: 65–80% Ackermann (slight compromise for handling; parallel steer at limit)
Race car: 0–20% Ackermann or anti-Ackermann (outer tire more loaded at limit → optimize outer angle)

**Average steer angle:**
δ_avg = (δ_i + δ_o)/2 ≈ L/R  [R = turn radius; L = wheelbase]
For L = 2.8 m, R = 6 m: δ_avg = 2.8/6 = 0.467 rad = 26.8°

### Turning Radius

**Minimum turning radius:**
R_min = L / tan(δ_max)  [δ_max = maximum steer angle; typically δ_max = 30–40°]
For L = 2.8 m, δ_max = 35°: R_min = 2.8/0.700 = 4.0 m (inner front wheel)
Curb-to-curb turning diameter: 2 × (R_min + track_outer + tire_width) ≈ 10–12 m (typical car)

## Steering Ratio and Feel

### Overall Steering Ratio

**Definition:**
i_s = δ_SW / δ_wheel  [δ_SW = steering wheel angle; δ_wheel = road wheel angle]
Typical: i_s = 14–20:1 for passenger cars; 12–16:1 for sports cars; > 20:1 for trucks

**Lock-to-lock turns:**
n = δ_SW_max / 180°  [turns lock-to-lock = steering wheel max angle (one direction) / 180°]
For δ_SW_max = ±540° (3 turns lock-to-lock) and i_s = 18: δ_wheel_max = 540/18 = 30°

**Rack displacement:**
r_rack = δ_wheel × R_pinion  [mm of rack travel per degree of wheel steer]
For pinion radius R_p = 20 mm: r_rack = 35° × (π/180°) × 20 = 12.2 mm/degree

### Road Feel and Self-Centering

**Mechanical trail and caster angle contribute to returnability:**
Pneumatic trail: distance behind contact patch center where lateral force acts; produces aligning torque
Self-aligning torque (SAT): τ_align = F_y × (caster trail + pneumatic trail)

**Feedback torque to steering wheel:**
M_SW = SAT / i_s  [N·m at steering wheel; driver feels road surface conditions]
Heavy EPS: M_SW = 2–5 N·m (comfortable); sports: M_SW = 5–10 N·m (feedback-rich)

## Rack-and-Pinion Design

### Geometry and Loads

**Pinion:**
Z_pinion = rack teeth per 100 mm × module  [typically m = 2–3 mm module; Z = 6–14 teeth for pinion]
Module m = d_p / Z_p  [d_p = pitch diameter; match rack pitch]

**Rack:**
Rack tooth pitch: p = π × m [mm]; rack travel per revolution of pinion = π × d_p
Effective length: rack must travel ± δ_wheel_max × R_pinion = ±(30° × π/180°) × 25 mm = ±13.1 mm each side

**Steering force (rack):**
F_rack = τ_pinion / R_pinion  [F_rack = rack axial force; τ = pinion torque]
At lock: F_rack up to 5,000–15,000 N (required to overcome tire friction against ground)
EPS or HPS: provides assist to reduce driver effort to < 50 N at rim (< 3 N·m at wheel)

**Rack load — static (parking maneuver):**
F_rack_max = μ × F_z_front_axle  [μ = 0.7–1.0 for parking (rubber compound friction); F_z = front axle load]
For F_z = 8,000 N front axle, μ = 0.8: F_rack = 0.8 × 8,000/2 = 3,200 N per wheel → rack F = 6,400 N

**Rack material and treatment:**
Rack: 41Cr4 or 20MnCr5 case-hardened; tooth hardness HRC 55–62; body: 35–45 HRC
Pinion: same or higher hardness than rack

### AGMA Gear Tooth Stress

**Rack-pinion bending stress:**
σ_F = W_t × K_o × K_v / (b × m × Y_J)  [similar to standard gear; b = face width; Y_J = geometry factor]
σ_F ≤ S_t / (S_F × Y_N × K_T × K_R)  [S_t = allowable bending stress; from AGMA 2001]
Typical: σ_F ≤ 400 MPa for carburized steel (life-factor corrected)

## Wheel Alignment

### Critical Alignment Parameters

**Toe:**
Total toe-in = difference in track width at front vs. rear of tires
Typical front toe: ±0–3 mm total; slightly toe-in for stability
Rear toe: fixed (solid axle) or adjustable (independent); slight toe-in → oversteer prevention

**Caster angle:**
Positive caster: top of king pin inclined rearward; creates self-centering torque
Typical: +3° to +7° (passenger car); higher for trucks; higher caster = better return but heavier feel

**Camber:**
Positive: top of tire tilts outward; negative: tilts inward
Operating camber (cornering): negative camber on loaded wheel increases grip
Static setting: 0° to -1° typical; adjusted for expected vehicle roll

**Kingpin inclination (KPI) and scrub radius:**
KPI = angle of steering axis from vertical (in front view)
Scrub radius = horizontal distance from steering axis to tire contact center (at ground)
Positive scrub → increased steering effort; negative scrub → forces tend to straighten wheel
Typical KPI = 8–15°; scrub radius = ±20 mm (small positive to negative)

**Bump steer:**
Change in toe angle as suspension travels through bump
Cause: tie rod not parallel to front control arm (different pivot geometry)
Limit: < 0.5°/100 mm bump travel (very sensitive on high-performance cars)
Measure: steering held stationary while suspension articulates

## Power Steering

### Hydraulic Power Steering (HPS)

**Pump output:**
Q_pump = V_pump × n_engine  [flow rate at idle; typically 8–12 L/min at idle; variable flow pump]
P_pump = 6–12 MPa (maximum pressure; regulated by relief valve)
Assist force: F_assist = P_cylinder × A_piston  [piston area A typically 20–40 cm²]
For P = 8 MPa, A = 30 cm²: F_assist = 8×10⁶ × 30×10⁻⁴ = 24,000 N → very effective at parking

**Parasitic loss:**
P_parasitic = P_pump × Q_pump / η = 8×10⁶ × 10×10⁻³/60 / 0.85 = 1.57 kW (continuous parasitic — EPS advantage)

### Electric Power Steering (EPS)

**EPS types:**
Column-assist (C-EPS): motor on column; simplest; max assist 30–40 Nm
Rack-assist (R-EPS or DP-EPS): motor on rack/pinion; higher assist capacity 80–150 Nm; preferred premium
Pinion-assist: motor directly on pinion; compact intermediate

**Torque sensor:**
Torsion bar between input and output shaft; angular twist proportional to driver torque
δθ = T × L / (G × J)  [torsion bar deflection; G×J = torsional stiffness; L = torsion bar length]
For T = 10 N·m, G×J = 100 N·m/deg: δθ = 0.1° → measured by Hall sensor (±0.05° resolution)

**EPS motor sizing:**
Motor torque: T_motor × gear_ratio_assist = F_rack × R_pinion
For F_rack = 5,000 N, R_pinion = 20 mm, assist ratio = 10: T_motor = 5,000 × 0.020 / 10 = 10 N·m
BLDC motor: 10–20 N·m peak; speed = rack speed × gear ratio; typical P_motor = 0.5–1.5 kW

**Steering feel calibration:**
Speed-dependent boost: high assist at low speed (parking); low assist at high speed (stability)
Boost curve: T_assist = f(T_driver, v_vehicle)  [lookup table; ECU-controlled; tunable]

## FMVSS 203/204 — Safety Requirements

**FMVSS 203:** steering control rearward displacement; column must not displace > 127 mm (5") rearward on impact
**FMVSS 204:** steering wheel energy absorption; 30 mph barrier impact; force on manikin ≤ 2,670 N
**Collapsible column:** ball-cage mechanism or corrugated energy absorber collapses under frontal impact
Column force-displacement requirement: absorbs minimum energy specified

## Steer-by-Wire (SbW)

**Concept:** no mechanical linkage; sensors measure steering wheel angle → ECU → actuators on wheels
Road feel: force feedback motor on steering column simulates tire forces (haptic feedback)
Advantages: variable ratio, 4WS capability, weight reduction (no column shaft through firewall)
Safety: redundant actuators and sensors; failsafe to last known steering angle or straight-ahead

**Current status:** Infiniti QX50, Lexus RZ; growing adoption for EVs and autonomous

## Standards and References

| Standard | Scope |
|---------|-------|
| SAE J670 | Vehicle dynamics terminology |
| FMVSS 203 | Steering column rearward displacement |
| FMVSS 204 | Steering column energy absorption |
| ISO 7401 | Road vehicles — lateral transient response test methods |
| ISO 4138 | Road vehicles — steady-state circular driving behavior |
| AGMA 2001 | Gear tooth strength |

## Output
Provide: vehicle parameters (wheelbase L [m]; track width t [m]; front axle load F_z [kN]; max steer angle δ_max [°]), Ackermann geometry (Ackermann percentage [%]; geometric solution: does tie rod pivot on required line?; inner/outer angle difference at max steer [°]), turning radius (R_min [m]; R_curb-to-curb [m]; lock-to-lock turns), steering ratio (i_s; rack travel ±[mm]; pinion radius R_p [mm]), rack-pinion design (module m [mm]; Z_pinion; face width b [mm]; rack force F_rack [N] at parking), power steering (type: HPS/EPS; assist force F_assist [N]; motor torque T_motor [N·m] for EPS; boost curve concept), alignment (toe [mm]; caster [°]; camber [°]; KPI [°]; scrub radius [mm]; bump steer limit [°/100mm]), safety (FMVSS 203: column displacement limit [mm]; FMVSS 204: energy absorber present: yes/no), and applicable standard (SAE J670 terminology; FMVSS 203/204; AGMA 2001 for rack-pinion tooth stress).
