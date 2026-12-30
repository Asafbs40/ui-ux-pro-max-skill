"""Checks of the virtual ads on VEXAR Summit. python test_vads.py [<dir with plain camera renders> <dir with the same frames and real logo panels>]
Renders: ../app_ui/web/photo.py with ADART=plain and ADART=ads, shots C2..C10, same size."""
import json, os, sys
import numpy as np
from PIL import Image
import vads as V
cfg = V.load(); bad = []
def ok(name, c, extra=""): print(("PASS " if c else "FAIL ") + name, extra); c or bad.append(name)
rep = V.validate(cfg); ok("every board repeats the locked plan", len(rep) == 13 and all(r["ok"] for r in rep), [r["id"] for r in rep if not r["ok"]])
q = json.loads(json.dumps(cfg)); next(s for s in q["slots"] if s["id"] == "AD8")["c"][0] += 60; ok("a board moved by 60 mm is caught", [r["id"] for r in V.validate(q) if not r["ok"]] == ["AD8"])
ok("the driver's live view gets only the hood", [s["id"] for s in cfg["slots"] if "driver_live" in s["feeds"]] == ["hood"]); ok("every slot has a sponsor", all(s["sponsor"] in cfg["sponsors"] for s in cfg["slots"]))
ok("no ground logos left on sale", not [s for s in cfg["slots"] if s["kind"] == "ground"])
ok("a board the bridge hides from C8 is left alone", not V.readable(V.Cam.fixed("C8"), "AD5") and V.readable(V.Cam.fixed("C5"), "AD3"))
# a flat grey room: the logo must fall on the board, a car in front must stay
c = V.Cam.fixed("C5", 960, 540); f = np.full((540, 960, 3), 20, np.uint8); from PIL import ImageDraw
im = Image.fromarray(f); d = ImageDraw.Draw(im); sl = next(s for s in cfg["slots"] if s["id"] == "AD3"); K = c.px(V.faces(sl)[0][1])[:, :2]; d.polygon([tuple(p) for p in K], fill=(58, 61, 66)); clean = np.asarray(im).copy(); m = K.mean(0); d.rectangle((*(m - 9), *(m + 9)), fill=(190, 30, 30)); one = dict(cfg, slots=[sl]); out, dn = V.boards(np.asarray(im), c, one, clean)
box = np.abs(out[int(m[1]) - 6:int(m[1]) + 6, int(m[0]) - 6:int(m[0]) + 6].astype(int) - [190, 30, 30]).max(); ok("a car in front of the board stays in front", box <= 2, box); far = np.ones((540, 960), bool); a, b = K.min(0).astype(int) - 3, K.max(0).astype(int) + 4; far[a[1]:b[1], a[0]:b[0]] = False; ok("nothing outside the board changes", (out[far] == np.asarray(im)[far]).all()); ok("the logo is there", out[~far].max() > 215 and dn.get("AD3", 0) > 0, dn)
if len(sys.argv) > 2:      # against renders where the panels really carry the logos
    P, G = sys.argv[1:3]; res = {}
    for n in ["C%d" % i for i in range(2, 10)]:
        a, b = (os.path.join(q, n + ".png") for q in (P, G))
        if not (os.path.exists(a) and os.path.exists(b)): continue
        A, B = (np.asarray(Image.open(x).convert("RGB")) for x in (a, b)); H, W = A.shape[:2]; c = V.Cam.fixed(n, W, H); o, dn = V.boards(A, c, cfg)
        ar = np.zeros((H, W), bool)      # only round the boards the engine paints: the unreadable ones are left grey on purpose
        for sl in cfg["slots"]:
            if sl["id"] in dn:
                for n_, K in V.faces(sl):
                    k = c.px(K)[:, :2]
                    if (c.p - K.mean(0)) @ n_ > 0 and np.isfinite(k).all(): ar[max(0, int(k[:, 1].min()) - 3):int(k[:, 1].max()) + 4, max(0, int(k[:, 0].min()) - 3):int(k[:, 0].max()) + 4] = True
        ch = (np.abs(B.astype(int) - A).max(-1) > 40) & ar; hit = np.abs(o.astype(int) - A).max(-1) > 40; yy, xx = np.where(ch); lb = lambda x: x.astype(float).mean(-1); best = None
        if ch.sum() > 60:
            x0, x1, y0, y1 = xx.min(), xx.max() + 1, yy.min(), yy.max() + 1; t = ((lb(B) - lb(A)) * ar)[y0:y1, x0:x1]; L = lb(o) - lb(A); L = np.pad(L, 6); s = {}
            for dy in range(-5, 6):
                for dx in range(-5, 6): s[dx, dy] = float(np.corrcoef(L[y0 + 6 + dy:y1 + 6 + dy, x0 + 6 + dx:x1 + 6 + dx].ravel(), t.ravel())[0, 1])
            best = max(s, key=s.get); res[n] = dict(shift=best, match=round(s[best], 3), overlap=round(float((ch & hit).sum() / (ch | hit).sum()), 2), boards=dn); print(n, res[n])
        Image.fromarray(np.vstack([A, o, B])).save(os.path.join(P, "cmp_%s.jpg" % n), quality=88)
    ok("logos land within 1 pixel of the real panels", res and all(max(map(abs, r["shift"])) <= 1 for r in res.values())); ok("and look like them (correlation over 0.8)", res and min(r["match"] for r in res.values()) > .8)
print("ALL PASS" if not bad else "FAILED: " + ", ".join(bad)); sys.exit(bool(bad))
