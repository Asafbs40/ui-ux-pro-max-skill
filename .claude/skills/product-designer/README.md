# Product Designer Skill

An AI-native industrial / product design skill for Claude Code. It guides the design of physical objects — homeware, furniture, consumer electronics, tools, wearables, packaging — through the canonical industrial design sequence with strict phase gates.

## Why this exists

AI image models will happily render anything, which is the problem. A glossy hero shot of a weak silhouette looks finished, triggers commitment bias, and burns iterations on the wrong thing. Professional industrial designers spend the first 60% of a project in low-fidelity mode (thumbnails, orthographic line drawings, grayscale clay models) precisely because keeping things ugly keeps the option space open.

This skill ports that discipline onto an AI-native workflow.

## The phase gates

```
0. Brief          → problem, user, constraints, success criteria
1. References     → inspiration images + links captured to workspace
2. Quick sketches → 20-50 loose concept sketches, grayscale, no materials
3. Form studies   → orthographic line drawings of chosen directions
4. Cavity & ergo  → where does the functional payload physically sit?
5. Mechanism      → text feasibility check before rendering anything that moves
6. Grayscale clay → matte gray renders, neutral lighting, no color
7. CMF            → color/material/finish swaps on the frozen form
8. Hero render    → final contextual renders, only after form is approved
```

The core rule: **you cannot ask about style, color, or material until a grayscale form is locked.** Form follows function, always.

## Installation

Copy the `product-designer` directory into your Claude Code skills folder:

```bash
# Clone the repo
git clone https://github.com/shawnlix/claude-product-designer-skill.git

# Copy to your skills directory
cp -r claude-product-designer-skill ~/.claude/skills/product-designer
```

## Dependencies

- [Nano Banana skill](https://github.com/shawnlix/claude-nano-banana-skill) for image generation (uses Gemini API)

## Structure

```
product-designer/
├── SKILL.md                  # Phase-gated workflow (~200 lines)
├── references/
│   ├── prompt-modes.md       # Nano-banana prompt recipes per fidelity tier
│   └── heuristics.md         # Rams, ergonomics, DFM, anti-patterns
└── assets/
    └── brief-template.md     # Canonical project doc that survives context resets
```

## Usage

Just tell Claude you want to design something physical:

- "I want to design a desk lamp for a small studio apartment"
- "Help me think through a phone dock that doubles as home decor"
- "Let's design a tea canister"

The skill will guide you through each phase, refusing to skip ahead to style before form is locked.

## License

MIT
