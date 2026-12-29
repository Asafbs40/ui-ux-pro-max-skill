"""Step 3 of the app photographs: develop the .exr files like camera raw: lens glow, film tone curve, a little fall-off to the corners, fine grain.
    python photo_grade.py <dir with exr> <out dir> [name[:exposure[:warmth]] ...]        (bpy, numpy, scipy, pillow)"""
import glob, os, sys
import bpy, numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter as gf, map_coordinates
src, out = map(os.path.abspath, sys.argv[1:3]); os.makedirs(out, exist_ok=True); names = sys.argv[3:] or [os.path.basename(f)[:-4] for f in sorted(glob.glob(src + "/*.exr"))]
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; vs = sc.view_settings; vs.view_transform = "AgX"; vs.look = os.environ.get("LOOK", "AgX - Medium High Contrast"); sc.render.image_settings.file_format = "PNG"; sc.render.image_settings.color_mode = "RGB"
for k, n in enumerate(names):
    n, *g = n.split(":"); ex = float(g[0]) if g else 0.; wa = float(g[1]) if len(g) > 1 else 0.
    im = bpy.data.images.load(os.path.join(src, n + ".exr")); w, h = im.size; a = np.empty(w * h * 4, "f"); im.pixels.foreach_get(a); a = a.reshape(h, w, 4)[..., :3].copy(); a = np.nan_to_num(np.clip(a, 0, 400)); u = w / 1600
    hot = np.clip(a - 1.2, 0, 14); glow = sum(c * np.stack([gf(hot[..., i], s * u) for i in range(3)], -1) for c, s in ((.10, 3), (.05, 12), (.035, 45))); a = a + glow
    y, x = np.mgrid[0:h, 0:w]; rr = np.hypot((x - w / 2) / (w / 2), (y - h / 2) / (w / 2)); a *= (1 / (1 + .16 * rr ** 2) ** 2)[..., None]
    for i, z in ((0, 1.0004), (2, .9996)): a[..., i] = map_coordinates(a[..., i], [(y - h / 2) * z + h / 2, (x - w / 2) * z + w / 2], order=1, mode="nearest")      # what a good lens still leaves at the edges
    a *= np.array([1 + wa, 1, 1 - wa]) * 2 ** ex
    o = bpy.data.images.new("o", w, h, float_buffer=True); o.colorspace_settings.name = "Linear Rec.709"; o.pixels.foreach_set(np.concatenate([a, np.ones((h, w, 1), "f")], -1).astype("f").ravel()); p = os.path.join(out, n + ".png"); o.save_render(p, scene=sc)
    q = np.asarray(Image.open(p).convert("RGB")).astype("f"); r = np.random.default_rng(k); gr = gf(r.normal(0, 1, (h, w)), .55 * max(u, .6)); gr = gr / gr.std(); lum = q.mean(-1) / 255; q += (gr * (1.3 + 2.4 * lum * (1 - lum) * 2))[..., None] + r.normal(0, .5, q.shape); Image.fromarray(np.clip(q, 0, 255).astype("uint8")).save(p); print("@", n, w, h, flush=True)
