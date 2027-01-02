"""Builds the studio page.
    SIM=<dir with summit.json, summit.bin, car-N.webp> SCENE=<scene.js of the app> NODE_DIR=<node_modules: three, esbuild> python build.py demo out.html
    NODE_DIR=... python build.py live out.html          (needs fonttools, brotli, pillow)
The demo page holds the WR-1 body: send it by hand, never commit or publish it. The live page holds no car and no track model."""
import base64, io, json, os, subprocess, sys, tempfile
from PIL import Image
H = os.path.dirname(os.path.abspath(__file__)); V = os.path.join(H, "..", ".."); NODE = os.environ["NODE_DIR"]; b64 = lambda b: base64.b64encode(b).decode(); kind, out = sys.argv[1:3]
def font(f):
    o = tempfile.mktemp(".woff2"); subprocess.run([sys.executable, "-m", "fontTools.subset", os.path.join(V, "app_ui", "fonts", f), "--unicodes=U+20-7E,U+A0-FF,U+5B0-5F4,U+2010-2026,U+2212,U+200E,U+200F", "--flavor=woff2", "--output-file=" + o, "--layout-features=*"], check=True); return b64(open(o, "rb").read())
im = Image.open(os.path.join(V, "brand/src/v2/lockup_on_dark.png")); im = im.crop(im.getbbox()); im.thumbnail((900, 900), Image.LANCZOS); b = io.BytesIO(); im.save(b, "WEBP", quality=90); logo = "data:image/webp;base64," + b64(b.getvalue())
js = subprocess.run([os.path.join(NODE, ".bin", "esbuild"), os.path.join(H, kind + ".js"), "--bundle", "--minify", "--format=iife", "--target=es2022", "--legal-comments=eof"] + (["--alias:SCENE=" + os.path.abspath(os.environ["SCENE"])] if kind == "demo" else []), env=dict(os.environ, NODE_PATH=NODE), capture_output=True, text=True); assert js.returncode == 0, js.stderr
css = "@font-face{font-family:R;src:url(data:font/woff2;base64,%s);font-weight:300 900}@font-face{font-family:R;src:url(data:font/woff2;base64,%s);font-weight:300 900;font-style:italic}" % (font("Rubik.ttf"), font("Rubik-Italic.ttf")) + open(os.path.join(H, "studio.css")).read(); data = ""
if kind == "demo":
    D = os.environ["SIM"]; M = json.load(open(os.path.join(D, "summit.json"))); mime = lambda p: "image/" + ("jpeg" if p.endswith("jpg") else p.rsplit(".", 1)[1])
    def inl(v):
        p = os.path.join(D, v.rsplit("/", 1)[-1]) if isinstance(v, str) and v.startswith("/") else None; return "data:%s;base64,%s" % (mime(p), b64(open(p, "rb").read())) if p and os.path.exists(p) else v
    for l in M["liv"]: l["img"] = inl(l["img"])
    for a in M["ads"]: a["img"] = inl(a["img"])
    M["bd"] = {k: inl(v) for k, v in M["bd"].items()}; lap = json.load(open(os.path.join(V, "firmware/tools/summit_lap.json"))); data = '<script id="meta" type="application/json">%s</script><script id="lap" type="application/json">%s</script><script id="geo" type="text/plain">%s</script>' % (json.dumps(M).replace("</", "<\\/"), json.dumps(lap), b64(open(os.path.join(D, "summit.bin"), "rb").read()))
doc = f"""<!DOCTYPE html><html lang="he" dir="rtl"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="theme-color" content="#0C0E11"><title>VEXAR Director</title><style>{css}</style></head><body><script>window.LOGO="{logo}"</script>{data}<script>{js.stdout.replace('</script', '<' + chr(92) + '/script')}</script></body></html>"""
open(out, "w").write(doc); print("@", out, "%.1f MB" % (len(doc.encode()) / 1e6))
