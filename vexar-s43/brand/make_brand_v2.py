"""VEXAR Micro Motorsport brand v2 (owner, 2026-12-22): cut the working assets out of the official sheet.

    python brand/make_brand_v2.py

Source: src/v2/logo_system_sheet.jpg (the owner's "Official logo system & variations", 1179x949 JPEG).
Writes transparent PNGs to src/v2/ (full size crops, upscaled 4x) and small web copies to web/.
The sheet is the only source today, so these are working assets, not print masters: a vector master
from the designer replaces them when it exists (see BRAND.md, open items).
"""
import os
import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
SHEET = os.path.join(HERE, "src", "v2", "logo_system_sheet.jpg")

# crop boxes on the sheet (x0, y0, x1, y1) and the panel they sit on
CROPS = {
    "lockup_on_light": ((700, 330, 1062, 426), "light"),
    "vmark_on_light": ((822, 462, 950, 548), "light"),
    "vmark_on_dark": ((236, 462, 360, 548), "dark"),
    "wordmark_on_light": ((765, 572, 1000, 632), "light"),
    "badge_on_light": ((914, 767, 984, 833), "light"),
    "badge_on_dark": ((326, 767, 396, 833), "dark"),
    "numerals_on_light": ((680, 775, 860, 830), "light"),
    "numerals_on_dark": ((92, 775, 270, 830), "dark"),
}
PALETTE = {"obsidian": "#0C0E11", "volt": "#E4FF00", "signal_blue": "#0088FF", "silver": "#D1D5DB"}


def key(crop, panel):
    """Colour-distance key against the panel colour (estimated from the crop border): alpha + un-premultiplied RGB."""
    a = np.asarray(crop).astype(float)
    border = np.concatenate([a[0], a[-1], a[:, 0], a[:, -1]])
    bg = np.median(border, axis=0)
    d = np.linalg.norm(a - bg, axis=2)
    lo, hi = (30.0, 90.0) if panel == "light" else (28.0, 80.0)     # grid lines on the sheet stay below lo
    alpha = np.clip((d - lo) / (hi - lo), 0, 1)
    rgb = np.where(alpha[..., None] > 0.02, (a - (1 - alpha[..., None]) * bg) / np.maximum(alpha[..., None], 0.02), 0)
    out = np.dstack([np.clip(rgb, 0, 255), alpha * 255]).astype(np.uint8)
    return Image.fromarray(out, "RGBA")


def silver_from_light(im):
    """On-dark version of a light-panel asset: the charcoal letters become brushed silver (#D1D5DB family).
    Used for the lockup and wordmark, whose dark-panel crops carry the sheet's clearance guides."""
    a = np.asarray(im).astype(float)
    rgb, al = a[..., :3], a[..., 3]
    sat = rgb.max(2) - rgb.min(2)
    lum = rgb.mean(2)
    grey = sat < 40
    v = np.clip(255 - lum * 0.9, 150, 236)                      # dark charcoal -> bright silver, keeps the bevel
    sil = np.stack([v * 0.96, v * 0.975, v], -1)
    rgb = np.where(grey[..., None], sil, rgb)
    al = np.where(grey & (al < 70), 0, al)                      # drop the sheet's faint grid dots
    return Image.fromarray(np.dstack([rgb, al]).astype(np.uint8), "RGBA")


def trim(im, pad=6):
    bb = im.getchannel("A").point(lambda v: 255 if v > 20 else 0).getbbox()
    x0, y0, x1, y1 = bb
    return im.crop((max(x0 - pad, 0), max(y0 - pad, 0), min(x1 + pad, im.width), min(y1 + pad, im.height)))


def main():
    sheet = Image.open(SHEET).convert("RGB")
    os.makedirs(os.path.join(HERE, "web"), exist_ok=True)
    for name, (box, panel) in CROPS.items():
        c = sheet.crop(box)
        c = c.resize((c.width * 4, c.height * 4), Image.LANCZOS)
        im = trim(key(c, panel), 12)
        im.save(os.path.join(HERE, "src", "v2", name + ".png"), optimize=True)
        w = min(480, im.width)
        small = im.resize((w, round(im.height * w / im.width)), Image.LANCZOS)
        small.quantize(64, method=Image.FASTOCTREE).save(os.path.join(HERE, "web", "v2_" + name + ".png"), optimize=True)
        print(name, im.size)
        if name in ("lockup_on_light", "wordmark_on_light"):
            dk = silver_from_light(im)
            n2 = name.replace("_on_light", "_on_dark")
            dk.save(os.path.join(HERE, "src", "v2", n2 + ".png"), optimize=True)
            dk.resize(small.size, Image.LANCZOS).quantize(64, method=Image.FASTOCTREE).save(
                os.path.join(HERE, "web", "v2_" + n2 + ".png"), optimize=True)


if __name__ == "__main__":
    main()
