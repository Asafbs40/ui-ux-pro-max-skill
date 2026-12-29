# Design Heuristics, Ergonomics, DFM & Anti-Patterns

A working cheatsheet for critiquing your own generated images and making judgment calls during a product-design session. Read this when stuck, when something feels off about a render, or when the user asks "why is this direction worse than the other one?"

## Dieter Rams' 10 principles of good design

The industry north star since the 1970s. When critiquing a direction, ask which of these it's strong on and which it's weak on — it's a fast, concrete framework.

1. **Innovative** — advances the state of the art, doesn't just restyle existing solutions
2. **Useful** — solves the user's actual problem, not a marketing-manufactured one
3. **Aesthetic** — beauty as a functional property, not decoration
4. **Understandable** — the object explains itself; no manual required
5. **Unobtrusive** — tool-like, gets out of the user's way; not demanding attention
6. **Honest** — doesn't pretend to be something it isn't (no fake wood grain on plastic, no fake craftsmanship cues)
7. **Long-lasting** — not tied to a trend that will date it in 18 months
8. **Thorough** — every detail considered, down to the fasteners and parting lines
9. **Environmentally friendly** — material choices and lifecycle matter
10. **As little design as possible** — "Less, but better." When in doubt, remove.

The tenth one is the most useful in practice. If a direction feels busy, the fix is almost always subtraction.

## Form follows function (Sullivan)

Not a style, a *sequence*. Function determines what volumes are needed → volumes determine silhouette → silhouette determines stance → stance determines surface → surface determines finish. If you reverse any of these, you're designing backwards. The skill's phase gates exist to enforce this sequence.

## Norman's affordances & signifiers

The shape should telegraph its use without a label. A door handle that's a vertical bar affords pulling; a flat plate affords pushing. If you find yourself wanting to add a label or an instruction sticker to a render, the form is wrong — fix the form.

Ask during form critique: *"If I handed this to someone who'd never seen it, would they know which end is up, where it opens, and how to hold it?"*

## Ergonomic targets (Dreyfuss, *The Measure of Man*)

AI image models are notoriously bad at scale. You must sanity-check dimensions yourself. These are 50th-percentile adult targets — widen the range for inclusive design.

**Grip & hand**
- Power grip (handle for whole hand, e.g., hammer): **32-38mm diameter**, 100-120mm length
- Precision grip (pen, stylus): **8-12mm diameter**
- Hand width at knuckles: **84-89mm**
- Thumb reach from index grip: **~55mm**

**Reach & placement**
- Comfortable desk reach (seated): **~450mm forward**
- Eye-line to desk (seated): **~400-500mm**
- Natural viewing angle (desktop object): **15-30° below horizontal**

**Seated human**
- Seat height: **420-460mm**
- Desk height: **720-740mm**
- Knee clearance under desk: **~620mm height**

**Doorways & clearances**
- Door width: 760-910mm
- Corridor width: ≥910mm

**Rule of thumb**: If the object is handheld, the first thing to check in a render is whether a hand at true scale would actually fit the grip. Drop a hand silhouette into the render at correct proportions and see.

## DFM (Design for Manufacturing) — the constraints AI image models violate constantly

Image models produce visually beautiful but non-manufacturable geometry all the time. A render that looks great but can't be molded is a trap. Check:

- **Draft angles**: any injection-molded surface needs 1-2° of draft so the part releases from the mold. Perfectly vertical walls on a molded part are a red flag.
- **Wall thickness**: most plastic parts want uniform wall thickness (typically 1.5-3mm for consumer goods). Thick-then-thin transitions cause sink marks.
- **Undercuts**: features that prevent the part from releasing from a two-piece mold. Overhangs and internal hooks usually mean extra tooling complexity or impossible-to-mold.
- **Radii at parting lines**: sharp edges at the seam between two mold halves fail. Radii everywhere there's a transition.
- **Fastener access**: screws have to be reachable by a driver. A screw at the bottom of a 20mm-deep blind pocket won't work.
- **Assembly order**: parts have to go together in *some* sequence. If every part requires every other part to already be in place, it can't be assembled.

When looking at a render, ask: *"If I asked a factory in Shenzhen to quote this, what would they refuse to make?"*

## Material selection logic (Ashby-style)

Don't pick materials by vibe. Pick them by function:
- **Structural requirement** → stiffness-per-density, cost-per-function
- **Tactile requirement** → thermal effusivity (wood feels warm, metal feels cold), hardness, surface texture
- **Durability requirement** → UV resistance, scratch hardness, fatigue life
- **Perception requirement** → what the material *signals* (honesty, craft, preciousness, disposability)
- **Lifecycle requirement** → recyclability, mono-material vs composite, repairability

Then check if the combination is compatible with manufacturing at the target volume and price.

## Common anti-patterns (things to actively resist)

These are specific failure modes from professional ID practice and from observed AI-assisted product-design sessions. Watch for them in yourself.

1. **Falling in love with the first idea.** The first concept is almost never the best. Force yourself to generate 20-50 quick sketches before picking favorites. Quota-driven divergence.

2. **Premature photorealism.** The moment something looks rendered, commitment bias kicks in and the form gets locked before it should. Stay in grayscale until the user explicitly approves the geometry.

3. **CMF before form.** Picking "walnut and brass" before the shape is decided. Guarantees a generic me-too product because you're starting from trend cues, not function.

4. **Designing in 3/4 view only.** 3/4 hides sins. Always validate the pure side view.

5. **Skipping the cavity question.** Rendering hero shots before answering "where does the functional payload physically sit?" — one of the single most expensive mistakes in AI-assisted product design, because pretty renders hide the missing answer.

6. **Rendering mechanisms before feasibility-checking them.** If you can't write one sentence explaining how the mechanism works mechanically, you shouldn't be rendering it. Pretty renders of impossible physics lead the user astray.

7. **Losing references.** Every time the user cites an object, brand, or URL, save it immediately. Don't let inspirations live only in the chat history where they'll be lost at context reset.

8. **Regenerating instead of editing.** Once form is locked, use img2img with the locked image as input. Text-only regeneration drifts geometry silently.

9. **Attractor-basin collapse.** Image models pull toward "Apple-ish rounded rectangle with soft shadows on plain gray background." Defeat with explicit stance/geometry prompts and reference-image conditioning.

10. **Hero-shot disease.** Designing the marketing render instead of the product. The hero shot is a *consequence* of a good product, not its goal.

11. **False lock-in.** Declaring something "locked" before it's been feasibility-tested on cavity, ergonomics, and manufacturing. A premature lock wastes the phases that follow.

12. **Context-loss amnesia.** When the context window fills and the session reboots, the summary loses fidelity. Counter by persisting every decision to `brief.md` as it's made, not at the end.

13. **Ignoring cited references as img2img conditioning.** The user says "like birdie.design" and the assistant describes it in prose in the next prompt instead of fetching the image and using it as `--input`. Reference images carry more information than prose ever can.

14. **Serial interrogation instead of multi-select.** Asking 8 yes/no questions instead of one AskUserQuestion with 8 options. Burns user patience and context tokens.

15. **Un-asked scope creep.** The user adds "oh, and it should also charge wirelessly" mid-flow. Write it to `brief.md` and explicitly acknowledge the scope change — don't silently absorb it, because it may invalidate earlier phase decisions.

## When a render looks wrong but you can't say why

Run through this checklist:
- Does the side view work, or only the 3/4?
- Does the functional payload actually fit?
- Would a hand at true scale work with the grip / controls?
- Is there any feature that can't be manufactured (undercut, zero-draft wall, impossible fastener access)?
- Does the proportion echo any cited reference?
- Does the outline read at thumbnail size (squint at it)?
- Is there any element that only exists because the image model hallucinated it? (Stray fins, decorative lines, mystery buttons)
- Does it pass Rams' "as little design as possible" test — what can you remove?

Usually at least one of these will identify the problem.
