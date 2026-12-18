---
name: rubber-engineering
description: Rubber engineering — hyperelastic material models (Mooney-Rivlin, Neo-Hookean, Ogden, Yeoh), vulcanization and crosslink density, rubber-to-metal bonding (Chemlok), shore hardness (Shore A/D), durometer to modulus conversion, creep and stress relaxation, compression set, fatigue crack growth (de Decker-Ahagon), ozone resistance, rubber compounds (NR, SBR, NBR, EPDM, silicone, Viton), seals and O-rings (squeeze, gland fill %, Parker O-ring handbook), bush bearings, and rubber spring design (static and dynamic stiffness).
metadata:
  priority: 7
  promptSignals:
    phrases:
      - "rubber engineering"
      - "elastomer design"
      - "rubber material"
      - "hyperelastic"
      - "O-ring design"
      - "rubber spring"
    minScore: 3
---

# Rubber Engineering — Complete Skill

## Rubber Compounds and Selection

### Elastomer Types

| Compound | Abbreviation | Service T [°C] | Oil resistance | Notes |
|---------|-------------|---------------|----------------|-------|
| Natural rubber | NR | -60 to +90 | Poor | High strength; low damping; tires |
| Styrene-butadiene | SBR | -40 to +110 | Poor | Cheap; moderate; tire compound |
| Nitrile rubber | NBR | -40 to +120 | Excellent | Seals; oil resistance; standard O-ring |
| EPDM | EPDM | -50 to +150 | Poor (oil) | Water, steam, ozone; excellent weathering |
| Silicone | VMQ/PVMQ | -60 to +200 | Moderate | High T; biomedical; food; low tear strength |
| Fluorocarbon (Viton) | FKM | -20 to +200 | Excellent | Fuel, oils, HT; high cost |
| Neoprene | CR | -40 to +120 | Moderate | Weather; ozone; moderate oil |
| Polyurethane | PUR | -30 to +90 | Good | High abrasion; tear strength excellent |
| Chloroprene | CR | -40 to +100 | Good | Similar to neoprene |
| Hydrogenated NBR | HNBR | -40 to +150 | Excellent | Better heat resistance than NBR |

**Hardness (Shore A) to application:**
30–40 A: soft seals; vibration mounts with very low stiffness
50–60 A: standard seals, O-rings, vibration mounts
70–80 A: engine mounts, bumpers, moderate stiffness
85–95 A: semi-rigid; conveyor belts; solid mounts

## Material Models (Hyperelastic)

### Strain Energy Functions

**Incompressible rubber: J = det(F) = 1 → ν → 0.5**
Cauchy-Green deformation invariants: I₁ = λ₁² + λ₂² + λ₃², I₂ = λ₁²λ₂² + λ₂²λ₃² + λ₃²λ₁², I₃ = λ₁²λ₂²λ₃² = 1
[λ₁, λ₂, λ₃ = principal stretches]

**Neo-Hookean (simplest):**
W = C₁₀ × (I₁ - 3)  [C₁₀ = material constant; E = 6C₁₀ for small strains; ν → 0.5]
C₁₀ ≈ G/2 ≈ E/6  [G = shear modulus; E = Young's modulus; rubber: C₁₀ = 0.2–2.0 MPa]
Valid for strains up to 100%; simple to implement; adequate for many applications

**Mooney-Rivlin (two-parameter):**
W = C₁₀(I₁-3) + C₀₁(I₂-3)  [adds I₂ term; better large strain prediction]
E = 6(C₁₀ + C₀₁); typical: C₁₀/C₀₁ ≈ 0.7 to 0.95 (C₁₀ dominates)
Negative C₀₁ possible (for some rubber formulations with stress softening)

**Yeoh (third-order I₁-only):**
W = C₁₀(I₁-3) + C₂₀(I₁-3)² + C₃₀(I₁-3)³  [better for large deformations; accounts for upturn at high strain]
Good for highly filled rubbers; avoids numerical issues of I₂

**Ogden (principal stretch-based):**
W = Σ μₙ/αₙ × (λ₁^αₙ + λ₂^αₙ + λ₃^αₙ - 3)  [typically N = 1,2,3 terms; best for large deformation data fitting]
Flexible; requires uniaxial + biaxial + shear test data for good fit
For N=1, α=2: equivalent to Neo-Hookean (μ₁ = 2C₁₀)

**Identifying model parameters:**
Test: uniaxial tension (dominant); add equi-biaxial and pure shear if needed
Curve fit: least squares minimize ||σ_measured - σ_model||²; use ABAQUS, ANSYS, or MATLAB
Test range: fit to strain range ≥ 1.5× maximum design strain (extrapolation risk)

### Shore A Hardness to Young's Modulus

**Empirical conversion:**
E ≈ 0.0981 × (56 + 7.66 × S) / (0.137505 × (254 - 2.54S))  [MPa; S = Shore A; valid for S = 20–80]
Simplified table:
S_A = 40: E ≈ 1.0 MPa; S_A = 50: E ≈ 1.6 MPa; S_A = 60: E ≈ 2.5 MPa; S_A = 70: E ≈ 4.0 MPa; S_A = 80: E ≈ 7.0 MPa

**Shear modulus:**
G = E/3 (for incompressible, ν = 0.5); G = 0.3–2.5 MPa typical for 40–80 Shore A rubber

## O-Ring Design

### Parker O-Ring Handbook

**Gland design:**
Squeeze (compression %): (d_wire - groove_depth) / d_wire × 100%
Static seal: squeeze = 15–25% (standard); dynamic: 10–20%
Groove fill: (volume of O-ring / volume of groove) × 100% = 75–85% (allows thermal expansion; prevents extrusion)

**O-ring dimensions:**
Wire diameter d_w: standard series (dash numbers); 070 (d_w = 1.78 mm) to 475 (d_w = 6.35 mm)
ID = nominal pipe OD or bore ID - 2 × (wall) [for standard fits]

**Pressure vs. backup ring:**
P < 1,500 psi (10 MPa): O-ring alone; dynamic: < 3,500 psi (24 MPa) with backup ring
Higher pressure: use backup ring (PTFE or nylon) to prevent extrusion through gap

**Temperature and fluid compatibility:**
NBR: mineral oil OK; not EPDM (oil destroys EPDM); Viton for high-temperature fuel service
Cross-reference: Parker O-Ring Handbook Table 2; fluid × compound compatibility rating

**Extrusion gap:**
Diametral clearance c = bore - shaft (dynamic seal); maximum c:
c_max = f(P, d_w, Shore A) from Parker handbook; typically c ≤ 0.05–0.15 mm for NBR at 10 MPa

## Rubber-to-Metal Bonds (Chemlok)

**Chemlok 205/220 system:**
Primer 205 applied to metal (degreased and grit-blasted); vulcanizing adhesive 220 on primer; rubber bonded during vulcanization
Bond strength: shear > 10 MPa (typically rubber tears before bond fails; "rubber tear" failure preferred)
Peel strength: ≥ 5 N/mm (minimum; ISO 813 peel test)

**Failure modes:**
Cohesive (rubber tear): acceptable; design is adequate
Adhesive (interfacial separation): defect; insufficient preparation; contamination

**Grit blast specification:** Sa 2.5 minimum (ISO 8501-1); Ra = 3–6 μm for Chemlok primer adhesion

## Creep and Stress Relaxation

### Viscoelastic Behavior

**Stress relaxation:**
σ(t) = σ₀ × e^(-t/τ)  [Maxwell model; τ = relaxation time]
For rubber: multi-mode relaxation; better represented by Prony series:
σ(t) = σ₀ × [g_∞ + Σᵢ gᵢ × e^(-t/τᵢ)]  [g_∞ = equilibrium modulus ratio; ABAQUS format]

**Compression set:**
CS = (t₀ - t_r) / (t₀ - t_s) × 100%  [t₀ = original thickness; t_r = recovered thickness; t_s = compressed thickness]
CS = 0%: perfect recovery; CS = 100%: no recovery
ASTM D395: standard test; 22 h at 70°C (Method B)
NBR 70A: CS = 25–35% typical; silicone: 10–20%; EPDM: 20–30%

**Design implication:**
Seals: CS > 50% → inadequate sealing (loss of squeeze); select material with CS < 25–35%

## Rubber Spring Design

### Static Stiffness

**Bonded rubber block in compression:**
k_c = E_e × A / t  [N/m; E_e = effective Young's modulus; A = area; t = thickness]
E_e = E × (1 + 2 × κ × S²)  [E = Young's modulus; S = shape factor = loaded area / bulge area; κ ≈ 0.64–0.93 depending on hardness]
S = A / (perimeter × t)  [dimensionless; for circular pad: S = D/(4t)]

**Shear stiffness:**
k_s = G × A / t  [no shape factor; shear stiffness independent of shape factor]
k_c >> k_s for high S → rubber mounts much stiffer in compression than shear
Design mounts to work in shear for low stiffness; in compression only for hard stops

### Dynamic Stiffness (Frequency-Dependent)

**Dynamic stiffness ratio:**
k_dynamic / k_static = √(1 + η²) ≈ 1.1–1.5  [η = loss factor; depends on material and frequency]
Loss factor η = tan(δ): NR: 0.05–0.10; NR/SBR blend: 0.10–0.15; butyl: 0.15–0.25; filled NR: 0.05–0.25 (frequency dependent)

**Transmissibility (vibration isolation):**
TR = √((1 + η²(r²-1)² + η²)) / ((1-r²)² + η²)  [r = ω/ωₙ; η = loss factor; ωₙ = √(k_s/m)]
Isolation: r > √2; TR < 1 when r > √2 (isolation region); η reduces peak at resonance but increases TR above resonance slightly

## Fatigue of Rubber

### Crack Growth (de Decker-Ahagon)

**Paris-type law for rubber:**
da/dn = A × T^m  [T = tearing energy = energy release rate [J/m²]; A, m = material constants]
Typical: m = 2–4 for NR; m = 4–6 for SBR

**Critical tearing energy T_c:**
NR unfilled: T_c = 13,000 J/m²; NR carbon-black filled: T_c = 25,000 J/m²
Ozone reduces T_c significantly for unsaturated rubbers

**Fatigue life prediction:**
N_f = (a_f^(1-m/2) - a_i^(1-m/2)) / ((1-m/2) × A × T₀^m)  [integrate crack growth; T₀ = tearing energy at crack initiation]

**Ozone cracking:**
EPDM, CR, fluorosilicone: excellent ozone resistance
NR, SBR, NBR: require anti-ozone wax or EPDM blend; test per ASTM D1149

## Standards and References

| Standard | Scope |
|---------|-------|
| ASTM D412 | Tensile properties of rubber (stress-strain test) |
| ASTM D2240 | Shore durometer hardness |
| ASTM D395 | Compression set of rubber |
| ASTM D1149 | Ozone cracking resistance |
| ISO 813 | Adhesion of rubber to metal (peel test) |
| Parker O-Ring Handbook | Complete O-ring design guide |
| BS 903 | Physical testing of rubber |

## Output
Provide: application (seal/vibration isolator/rubber spring/O-ring; operating T [°C]; fluid compatibility; load type), rubber compound selection (NR/NBR/EPDM/silicone/FKM; Shore A; service T vs. limit; fluid compatibility table), hyperelastic model (Neo-Hookean/Mooney-Rivlin/Yeoh; C₁₀, C₀₁ or equivalent [MPa]; test data quality), O-ring design (wire diameter d_w [mm]; dash number; squeeze [%]; groove fill [%]; max pressure with/without backup ring; compatible compound), rubber spring (k_static [N/mm] in compression and shear; S factor; E_e [MPa]; isolation frequency f_n [Hz]; TR at operating frequency), stress relaxation (τ relaxation [s or hr]; compression set CS [%] at design temperature; implication for seal design), fatigue (if cyclic: T [J/m²]; crack growth rate da/dN; expected life N_f cycles), rubber-to-metal bond (Chemlok system; peel strength ≥ 5 N/mm; failure mode expected), creep allowance (design deflection + creep × SF; CS impact on long-term performance), and applicable standard (ASTM D412/D2240/D395, ISO 813, Parker Handbook).
