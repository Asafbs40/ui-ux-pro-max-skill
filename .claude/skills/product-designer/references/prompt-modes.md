# Prompt Modes for Product Design Image Generation

Concrete recipes for feeding nano-banana (or any modern image model) at each fidelity tier. The ordering is load-bearing: each tier throws away visual information the previous tier contained, so that the designer is forced to judge only the thing that matters at that stage. Do not skip tiers — and especially do not jump to hero renders early.

Each recipe below gives: **purpose**, **what the image should show**, **what it must NOT show**, **prompt template**, and **flags** to pass to the nano-banana generation script.

---

## Tier 1 — Quick sketch mode

**Purpose**: Divergent shape exploration. Rapidly generate many loose concept sketches to explore stance, proportion, volume, and major feature placement — like a designer filling pages of a sketchbook with marker thumbnails before committing to anything.

**Should show**: A loose, fast concept sketch of a 3D object — the kind of thing an industrial designer draws with a grey marker and a fine-tip pen in 30 seconds. Shows volume, major sub-volume breaks (body vs lid vs base), hints of where openings/seams/controls might live, and the object's overall gesture/personality. Grayscale only. The sketch should feel disposable — quick, not precious.

**Must NOT show**: Color, specific materials, textures, photorealism, rendering, environmental context, logos, labels. Also must NOT look like a flat graphic symbol, logo, or clip-art icon — the output should read as a **3D object with volume and mass**, not a 2D pictogram.

**Why sketches instead of silhouettes**: Pure black-fill silhouettes hide interior structure — you can't tell where the opening is, how sub-volumes relate, or where a seam might fall. Loose sketches give you 80% of the silhouette's "judge the outline" benefit while also showing volume breaks and feature hints that matter for the cavity/ergonomics phase downstream. They also feel more like real ID practice, which helps the user think in the right mode.

**Prompt template**:

```
Quick loose industrial design concept sketch of a {{object type}}, drawn with gray
marker and black pen on white paper, 3/4 perspective view, showing the object's
volume and major feature breaks. The sketch is fast and gestural — not a finished
rendering. Grayscale only, no color, no material textures, no photorealism.
The object is {{stance descriptor — tall and narrow / wide and low / compact and
cubic / spherical / stacked tiers}}, with {{geometry cue — soft organic curves /
sharp geometric facets / cylindrical body / asymmetric lean / hybrid forms}}.
{{Feature hints — e.g., opening on top, handle on right, seam at midline, base plinth}}.
Industrial design sketchbook page, concept exploration, product design thumbnail.
```

**How to diverge**: Run the template many times, varying stance, geometry, and feature placement systematically. Good dimensions to diverge across:
- Proportion: tall-narrow, wide-short, cubic, spherical, flat-disc
- Geometry family: organic/blobby, geometric/faceted, cylindrical, hybrid
- Stance: grounded flat-bottom, legged/elevated, floating/cantilevered, stacked tiers, asymmetric lean
- Unity: monolithic single form, split body with gap/seam, nested shells, separable top and base
- Mass distribution: top-heavy, bottom-heavy, uniform, tapered
- Feature placement: top-opening vs side-opening, handle vs no handle, visible seam vs seamless

Generate **20-50** of these. They're cheap. The point is to escape the attractor basin — nano-banana and all current image models have a strong pull toward generic rounded-rectangle consumer-product shapes. You defeat this by forcing stance/geometry variety in the prompt.

**Flags**:
```
--aspect 1:1
```

No reference images at this stage — references pollute divergence.

### Optional sub-tool: Pure silhouette comparison

When you want to compare the **outlines** of 3-5 shortlisted sketches head-to-head (e.g., "which silhouette is most ownable at thumbnail size?"), generate a silhouette version:

```
Solid black silhouette of the same object from the reference image, pure black fill
on white background, same 3/4 angle, no interior detail, no shading — just the
outer contour filled solid black. Product design silhouette study.
```

Pass the sketch as `--input`. This is a comparison tool, not the default exploration mode.

---

## Tier 2 — Orthographic line-art mode

**Purpose**: Promote 3-5 chosen sketches into judgeable forms. Lock proportion and major feature placement. Validate that the form works in pure side view (not just 3/4).

**Should show**: A clean flat line drawing, front and side (and optionally top) views of the object, as in a technical drawing. Uniform line weight. No perspective.

**Must NOT show**: Shading, fill, color, materials, highlights, environment, shadow, perspective foreshortening.

**Prompt template**:

```
Orthographic technical line drawing of a {{object type}}, front view and side view
side-by-side on a plain white background, flat 2D drafting style, uniform thin black
line weight, no shading, no fill, no color, no perspective, clean industrial design
spec sheet style. Proportions: {{approximate dimensions or ratios}}. Major features:
{{list of visible features — e.g., opening on top, handle on right side, base plinth}}.
```

**How to use**: Generate one per sketch direction the user picked in tier 1. Review the **side view first** — if it doesn't work in pure side view, it doesn't work. Pros call this the "tape drawing" test.

**Flags**:
```
--aspect 16:9   # wide enough for side-by-side views
```

Optionally `--input <sketch>.png` to condition on the chosen sketch.

---

## Tier 3 — Cavity / ergonomic overlay mode

**Purpose**: Answer the question *where does the functional payload physically live, and can a human interact with it?*

**Should show**: Cutaway, cross-section, or overlay diagram showing the interior volume, the functional payload in place (phone, bulb, water, hand, etc.), and labeled dimensions at key points.

**Must NOT show**: Pretty materials, final finishes, photorealistic lighting. This is an engineering sketch, not a hero shot.

**Prompt template**:

```
Cross-section technical illustration of a {{object type}}, side view, showing the
interior volume with {{payload — e.g., a smartphone, a 60W bulb, 500ml water}} in place,
labeled dimensions, callouts pointing to {{key functional features}}, engineering
sketch style, flat line art with minimal gray fill for the interior cavity,
plain white background, no color, no photorealism.
```

**How to use**: Generate one per locked form direction. Sanity-check scale against anthropometric targets (see `heuristics.md`). Image models are notoriously bad at scale — if the prompt says "500ml" the output will not actually depict 500ml worth of volume. State explicit dimensions in the prompt AND eyeball them yourself.

**Flags**:
```
--aspect 1:1
--input <orthographic-line-art>.png
```

---

## Tier 4 — Grayscale clay mode

**Purpose**: Judge surface flow, highlight break lines, and stance in 3D — without color distraction. This is the AI equivalent of a physical clay study model.

**Should show**: A 3D render of the object in uniform matte gray, neutral studio lighting from the upper front, soft shadow on a plain light-gray ground, no color, no text, no branding, no context.

**Must NOT show**: Color, reflective finishes, wood grain, brushed metal, fabric, scene elements, dramatic lighting, bokeh, props.

**Prompt template**:

```
3D product render of a {{object type}}, matte gray clay model, uniform neutral color,
soft studio lighting from upper front, soft shadow on plain light-gray infinite
background, no color variation, no reflective materials, no text, no branding,
no environment, 3/4 front view showing {{key features}}, industrial design clay study,
product photography of an unfinished concept model.
```

**How to use**: This is the gate between form and CMF. Get explicit user approval *"this is the form we're committing to"* before moving on. Generate 2-3 angles of the same form (3/4 front, pure side, top-down).

**Flags**:
```
--aspect 1:1
--input <orthographic>.png   # condition on the line drawing to keep proportions
```

---

## Tier 5 — CMF swap mode

**Purpose**: Explore color / material / finish options on a **locked** form without drifting the geometry.

**Should show**: The same object as the grayscale clay render, now with a specific material treatment applied (e.g., walnut wood, matte ceramic, anodized aluminum). Same pose, same lighting, same framing. Only the surface changes.

**Must NOT show**: Changed proportions, new features, different stance, environmental props. The geometry is frozen.

**Prompt template**:

```
Same object, same pose, same framing, same studio lighting as the reference image.
Replace the matte gray surface with {{material description — e.g., warm walnut wood
with visible grain along the vertical axis, satin finish}}. Keep all proportions,
silhouette, and feature placement exactly identical to the reference. Product
photography, soft studio light, plain light-gray background.
```

**How to use**: Critical — **always pass the grayscale clay render as `--input`**. This is nano-banana's subject-consistency superpower. Without it, you get geometry drift and the form un-locks. Generate 3-6 material directions in parallel. Name each one (e.g., "warm wood", "cold metal", "frosted glass") and present as a grid.

**Flags**:
```
--aspect 1:1
--input <grayscale-clay-front>.png
```

---

## Tier 6 — Hero render mode

**Purpose**: Sell the final object. Show it in context, at scale, with lighting that flatters the chosen CMF.

**Should show**: The object in its intended environment (desk, kitchen counter, nightstand, hand), with scene-appropriate lighting, supporting props that clarify scale, and a composition that reads at thumbnail size.

**Must NOT show**: Unrelated scene clutter, competing subjects, signage, text overlays (unless the brand actually includes them).

**Prompt template**:

```
Editorial product photograph of a {{object}} made of {{chosen CMF}}, placed on
{{scene — e.g., a walnut desk next to a laptop}}, {{lighting — e.g., warm afternoon
window light from the left}}, shallow depth of field, {{scale cue — e.g., a hand
about to pick it up, or a coffee cup beside it for size reference}}, magazine-
quality product photography, crisp detail on the subject, softly blurred background.
```

**How to use**: This is where photorealism is finally appropriate, because every upstream decision has already been validated. Feed the chosen CMF render as img2img. Generate 2-4 variations (different angles, different scenes, different lighting moods).

**Flags**:
```
--aspect 16:9 or 3:4
--input <cmf-chosen>.png
```

---

## Cross-tier rules

1. **Reference images are gold at tier 2+.** The user's cited inspirations from `references/inspiration/` should be fed as `--input` alongside the form reference whenever the style/mood is meant to echo them.

2. **Edit, don't regenerate, once form is locked.** From tier 4 (clay) onward, every change should be an img2img edit of the previous tier's output, not a fresh text-to-image call. Fresh generations drift proportions.

3. **Batch at divergent tiers, serialize at convergent tiers.** Quick sketches and CMF options are batched (run many in parallel, present grid). Clay lock and hero renders are serial (one at a time, explicit approval between).

4. **Aspect ratio matters.** Orthographic needs 16:9 for side-by-side. Sketches and clay want 1:1 for comparability. Heroes want 16:9 or 3:4 depending on the object's proportions.

5. **Name every output file descriptively.** `phase-2-sketches/tall-asymmetric-legged-03.png` beats `phase-2-sketches/img04.png` when the user asks "which one was the asymmetric one?" three hours later.

6. **If a generation violates the tier's "must NOT show" list, regenerate with a stronger negative prompt.** Don't let a colored or material-textured sketch leak into the divergence phase.
