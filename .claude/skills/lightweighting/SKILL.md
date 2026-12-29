---
name: lightweighting
description: Lightweight design strategies — topology optimization (SIMP method), material efficiency index, density-strength-stiffness trade-offs, multi-material design, AHSS/aluminum/CFRP/magnesium selection, tailored blanks, hollow sections, lattice structures, automotive/aerospace mass targets, CAFE/CO₂ regulations driving lightweighting.
metadata:
  priority: 7
  promptSignals:
    phrases:
      - "lightweighting"
      - "lightweight design"
      - "weight reduction"
      - "topology optimization"
      - "lightweight structure"
      - "mass reduction"
    minScore: 3
---

# Lightweight Design — Complete Skill

## Material Performance Indices (Ashby Method)

### Specific Stiffness and Strength

**Specific stiffness (stiffness per unit weight):**
E/ρ  [GPa / (g/cm³) = GPa·cm³/g = MN·m/kg]

**Specific strength:**
σ_y/ρ  [MPa / (g/cm³) = kN·m/kg]

**Material comparison:**
| Material | E [GPa] | ρ [g/cm³] | σ_y [MPa] | E/ρ | σ_y/ρ |
|----------|---------|-----------|-----------|-----|-------|
| Steel (4340) | 200 | 7.85 | 1,480 | 25.5 | 188 |
| Al 7075-T6 | 72 | 2.81 | 503 | 25.6 | 179 |
| Ti-6Al-4V | 114 | 4.43 | 910 | 25.7 | 205 |
| CFRP (UD, 60%Vf) | 150 | 1.55 | 1,200 | 97 | 774 |
| GFRP (UD, 60%Vf) | 45 | 2.0 | 600 | 22.5 | 300 |
| Mg AZ31 | 45 | 1.77 | 200 | 25.4 | 113 |

**Key insight:** steel, aluminum, titanium, and magnesium have nearly identical E/ρ → same stiffness per unit mass for identical geometry
→ Geometric efficiency (not material specific stiffness) differentiates metals for most structural applications
→ CFRP has 4× better E/ρ → genuine structural advantage

### Ashby Performance Indices for Structural Problems

**Beam in bending (stiffness-limited):**
Performance index: M = E^(1/2) / ρ  [minimize mass for given stiffness and length]
Ranking: CFRP (M=7.9) >> GFRP (3.4) >> Al (3.0) >> Ti (2.4) >> Steel (1.8) >> Mg (3.8)

**Beam in bending (strength-limited):**
M = σ_y^(2/3) / ρ  [minimize mass for given strength and length; bending — different geometry exponent]

**Thin-walled column (buckling-limited):**
M = E^(1/2) / ρ  [same as stiffness; Euler buckling scales with √E]

**Pressure vessel (hoop stress-limited):**
M = σ_y / ρ  [specific strength directly; CFRP 4× better than steel]

**Plate in bending (stiffness-limited):**
M = E^(1/3) / ρ  [note: E^(1/3) vs. E^(1/2) for beam; panel geometry]

**Using indices:**
Plot log(E) vs. log(ρ) or log(σ) vs. log(ρ) on Ashby chart → draw selection line with slope matching M exponent → materials above line best for that application

## Topology Optimization

### SIMP Method (Solid Isotropic Material with Penalization)

**SIMP problem formulation:**
Minimize: compliance C = F^T × U  [F = load vector; U = displacement vector; C = strain energy]
Subject to: K(ρ_e) × U = F; V(ρ) = Σ ρ_e × v_e ≤ V_f × V_total  [volume fraction constraint; ρ_e = element density 0–1]

**Penalized stiffness:**
E_e = ρ_e^p × E₀  [E₀ = solid material modulus; p = penalization exponent; typical p = 3]
p = 3: intermediate densities penalized (driven to 0 or 1); achieves binary (solid/void) topology

**Sensitivity analysis:**
∂C/∂ρ_e = -p × ρ_e^(p-1) × E₀ × u_e^T × k₀ × u_e  [u_e = element displacement; k₀ = unit stiffness matrix]
Elements with high strain energy density → kept (high sensitivity → high density)
Elements with low strain energy density → removed (low sensitivity → driven to void)

**Filtering:**
Density filtering: ρ̃_e = Σ w(x_i - x_e) × ρ_i / Σ w(x_i - x_e)  [prevent checkerboard instability; minimum length scale control]
Filter radius r_min: sets minimum feature size (typically 1.5–3× element size)

**Optimization algorithm:** OC (Optimality Criteria) or MMA (Method of Moving Asymptotes); 50–300 iterations typical

### Manufacturability Constraints

**Minimum length scale:** r_min → prevents thin features unachievable by casting/machining
**Maximum length scale:** upper bound filter → avoids fully solid regions (not present in standard SIMP)
**Draw direction (casting):** constraint that ∂ρ/∂z ≥ 0 (monotonic in draw direction); no undercuts
**Symmetry:** apply symmetric boundary conditions or post-process mirroring → manufacturable, symmetric parts
**Additive manufacturing:** few geometric constraints; but thermal deformation + supports matter

### Commercial Software

**Altair OptiStruct:** mature; industry standard for automotive; integrated with HyperMesh
**ANSYS Topology Optimization:** built into Workbench; easy setup; compatible with ANSYS FEA
**SolidWorks Simulation Premium:** limited but accessible; good for conceptual design
**OpenTOPO / MATLAB 88-line code:** open source educational implementations

## Multi-Material Design

### Hybrid Cross-Sections

**Steel-aluminum hybrid beam:**
Cover (flange): CFRP or high-strength steel (high modulus × large distance from neutral axis → stiffness)
Web: aluminum or thin steel (shear load; lower stress)
Result: matches stiffness of all-steel at 40–50% weight savings

**Bonded multi-material joints:**
Adhesive bonding (structural epoxy): EA 9361 (Hysol), Araldite 2015
Lap joint shear strength: 20–35 MPa; peel critical → minimize peel loading
Mechanical fastening: rivets (aerospace Al structures), clinching (automotive), self-pierce rivets (SPR)

**Galvanic corrosion at dissimilar metal joints:**
Al + Carbon fiber (CFRP): CFRP cathodic → Al anodic → galvanic corrosion → must isolate
Isolation: glass fiber ply between CFRP and Al; sealant; coatings; avoid direct contact with conductive fluid
ASTM G71: galvanic corrosion testing protocol

### Tailored Blanks

**Tailor-welded blanks (TWB):**
Laser weld different thickness/grade steel sheets → one blank → stamped to single part
Example: 1.2 mm AHSS (door beam load path) + 0.8 mm mild steel (lower load zone) → one door inner
Weight savings: 5–15% vs. single-gauge part; cost savings from reduced reinforcements

**Tailor-rolled blanks (TRB):**
Continuously variable thickness by rolling → smooth thickness transition
Better formability than TWB; no weld line; gradient stiffness

**Hot-formed press-hardened steel (PHS):**
22MnB5; austenized + formed in die + quenched → HRC 50 → σ_UTS = 1,500 MPa → ultra-thin sections
0.8 mm PHS replaces 1.5 mm mild steel (same energy absorption) → significant mass savings

## Hollow Sections and Lattices

### Thin-Walled Hollow Sections

**I-beam vs. hollow section (same mass):**
Square hollow section: I = b⁴/12 - (b-2t)⁴/12; better torsion resistance (closed section) vs. I-beam
Round hollow section: I = π(R_o⁴ - R_i⁴)/64; optimal for pure bending per unit weight

**Critical wall thickness (local buckling):**
b/t < 60 (steel) for compact section (AISC E3); beyond → local buckling before yield

**Hydroformed tubular structures:** form tube into complex 3D shapes under internal hydraulic pressure; uniform wall; minimum waste; automotive A-pillar, roof rail

### Lattice Structures (AM-enabled)

**Strut-based lattice (BCC, FCC, octet truss):**
Relative density: ρ̄ = ρ_lattice / ρ_solid  [0.05–0.5 typical]
Young's modulus: E_lattice = C₁ × E_s × ρ̄^n  [C₁ ≈ 0.1–1.0; n = 1 (stretch-dominated) or 2 (bending-dominated)]
Octet truss (stretch-dominated): n = 1 → E proportional to ρ̄ → most mass-efficient for stiffness
BCC (bending-dominated): n = 2 → E ∝ ρ̄² → weaker but excellent energy absorption

**Energy absorption in crash:**
SEA_lattice = SEA_solid × C₂ × ρ̄^1.5  [SEA = specific energy absorption; typically 10–80 kJ/kg for metallic lattice]
Graded density lattice: progressively increasing ρ̄ → progressive crush → controlled deceleration pulse

**Gibson-Ashby model for cellular materials:**
E*/E_s = C₁(ρ*/ρ_s)^2; σ*/σ_y = C₂(ρ*/ρ_s)^(3/2)  [for open-cell foam; asterisk = foam property; s = solid]

## Automotive Lightweighting

### CAFE Standards Driving Weight Reduction

**US CAFE (Corporate Average Fuel Economy):**
MY2025: 51.4 mpg fleet average (passenger + light truck); CO₂ target ≈ 163 g/km
MY2026+: further increases pending regulation
1 kg weight reduction in vehicle → saves ~0.15 L/100 km fuel → 0.35 g/km CO₂

**European CO₂ regulation (WLTP):**
2025: 93.6 g CO₂/km fleet average (from 130 g/km in 2015)
2030: 59.4 g/km
→ Each 100 kg weight reduction ≈ 3–5 g/km CO₂ benefit → significant regulatory driver

**Mass decompounding:**
Remove 100 kg body structure → lighter engine/brakes/suspension/battery needed → total savings 130–160 kg

### Automotive Material Mix

**2010 typical vehicle:** 55% mild/HSLA steel; 5% AHSS; 8% Al; 1% Mg; 0.1% CFRP
**2025 target:** 35% mild steel; 25% AHSS/PHS; 12% Al; 2% Mg; 2% CFRP
**BIW (Body in White) mass target:**
Conventional: 300–400 kg for mid-size car
Optimized multi-material: 200–280 kg (25–35% reduction)
Full CFRP: 100–160 kg (but cost ~$50/kg vs. $3/kg steel → only supercars)

## Aerospace Lightweighting

**Boeing 787 Dreamliner:** 50% CFRP by weight (fuselage, wings, empennage); 20% aluminum, 15% titanium, 10% steel, 5% other
**Airbus A350:** 53% CFRP; similar mix
**Weight savings vs. aluminum equivalent:** 20–25% structure weight savings with CFRP; also maintenance reduction (no corrosion, no metal fatigue)
**Cost of CFRP structure:** $100–300/kg installed (vs. $10–30/kg for aluminum) → justified only at $10,000/kg payload premium (commercial aviation) or military performance requirement

## Standards

| Standard | Scope |
|---------|-------|
| Ashby (2011) Materials Selection in Mechanical Design | Performance index methodology |
| AISC 360 | Steel structure design (compact section limits) |
| FAR 25.301/25.303 | Aircraft structural loads and safety factors |
| FMVSS 305 | EV battery protection (lightweighting constraints) |
| ISO 3183 | Pipeline steel (HSLA grades for pipeline lightweighting) |
| ASTM G71 | Galvanic corrosion testing (multi-material joints) |

## Output
Provide: structural requirement (stiffness/strength/buckling/energy absorption), Ashby performance index M applicable, material candidates ranked by M with E/ρ and σ_y/ρ values, selected material (grade, specification), topology optimization setup (load case, volume fraction constraint V_f, p=3, filter radius r_min), optimized mass vs. baseline [kg and %], manufacturability constraints applied (draw direction, min length scale), hollow section check (b/t ratio vs. local buckling limit), lattice structure option (ρ̄, E_lattice/E_s from Gibson-Ashby, SEA [kJ/kg]), multi-material joint specification (adhesive grade, shear strength [MPa], galvanic isolation method), regulatory CO₂/mass target context, and applicable standard (Ashby method, AISC 360, ASTM G71).
