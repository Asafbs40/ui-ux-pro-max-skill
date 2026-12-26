"""One offline HTML file: the app, the track, the pictures, the fonts.
    TRACK=<built view3d track page> NODE_DIR=<node_modules with three, esbuild> python build_app.py out.html      (needs fonttools, brotli, pillow)
The result holds the WR-1 body: send it by hand, never commit or publish it."""
import base64, io, os, re, subprocess, sys, tempfile
from PIL import Image
H = os.path.dirname(os.path.abspath(__file__)); V = os.path.join(H, "..", ".."); NODE = os.environ["NODE_DIR"]; b64 = lambda b: base64.b64encode(b).decode()
page = open(os.environ["TRACK"]).read(); m = re.search(r'<script id="meta" type="application/json">(.*?)</script><script id="geo" type="text/plain">(.*?)</script>', page, re.S)
def font(f):
    o = tempfile.mktemp(".woff2"); subprocess.run([sys.executable, "-m", "fontTools.subset", os.path.join(H, "..", "fonts", f), "--unicodes=U+20-7E,U+A0-FF,U+5B0-5F4,U+2010-2026,U+2212,U+2713,U+200E,U+200F,U+20AA", "--flavor=woff2", "--output-file=" + o, "--layout-features=*"], check=True); return b64(open(o, "rb").read())
def pic(p, box, q=80):
    im = Image.open(os.path.join(V, p)); im.thumbnail(box, Image.LANCZOS); b = io.BytesIO(); png = im.mode == "RGBA"; (im.save(b, "WEBP", quality=88) if png else im.convert("RGB").save(b, "JPEG", quality=q, progressive=True)); return "data:image/%s;base64,%s" % ("webp" if png else "jpeg", b64(b.getvalue()))
def crop(p, w, h, q=80):
    im = Image.open(os.path.join(V, p)).convert("RGB"); k = im.width / im.height; W = min(im.width, int(im.height * w)); x = (im.width - W) // 2; im = im.crop((x, 0, x + W, im.height)); im.thumbnail((9999, h), Image.LANCZOS); b = io.BytesIO(); im.save(b, "JPEG", quality=q, progressive=True); return "data:image/jpeg;base64," + b64(b.getvalue())
I = "deck_kit/images/app/"; IMG = dict(low=crop(I + "low.jpg", 1.05, 1080), live=pic(I + "live.jpg", (1280, 1280)), win=crop(I + "win.jpg", 1.25, 1080), logo=pic("brand/src/v2/lockup_on_dark.png", (900, 900)))
js = subprocess.run([os.path.join(NODE, ".bin", "esbuild"), os.path.join(H, "app.js"), "--bundle", "--minify", "--format=iife", "--target=es2022", "--legal-comments=eof"], env=dict(os.environ, NODE_PATH=NODE), capture_output=True, text=True); assert js.returncode == 0, js.stderr
vis = os.path.join(H, "cam_vis.json"); vis = open(vis).read() if os.path.exists(vis) else "null"; icon = b64(open(os.path.join(V, "brand/web/v2_app_icon_180.png"), "rb").read()); import json
css = "@font-face{font-family:R;src:url(data:font/woff2;base64,%s);font-weight:300 900}@font-face{font-family:R;src:url(data:font/woff2;base64,%s);font-weight:300 900;font-style:italic}" % (font("Rubik.ttf"), font("Rubik-Italic.ttf")) + open(os.path.join(H, "style.css")).read()
doc = f"""<!DOCTYPE html><html lang="he"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1,maximum-scale=1,viewport-fit=cover"><meta name="theme-color" content="#0C0E11"><meta name="apple-mobile-web-app-capable" content="yes"><meta name="mobile-web-app-capable" content="yes"><meta name="apple-mobile-web-app-status-bar-style" content="black-translucent"><title>VEXAR</title><link rel="icon" href="data:image/png;base64,{icon}"><link rel="apple-touch-icon" href="data:image/png;base64,{icon}"><style>{css}</style></head>
<body><div class="ph"></div><div id="stage"><div id="app"></div><div class="isl"></div><div class="st"><span></span></div><div class="splash"><img src="{IMG['logo']}" alt="VEXAR"></div></div><script>window.IMG={json.dumps(IMG)};window.VIS={vis}</script><script id="meta" type="application/json">{m[1]}</script><script id="geo" type="text/plain">{m[2]}</script><script>{js.stdout.replace('</script', '<' + chr(92) + '/script')}</script></body></html>"""
open(sys.argv[1], "w").write(doc); print("@", sys.argv[1], "%.1f MB" % (len(doc.encode()) / 1e6))
