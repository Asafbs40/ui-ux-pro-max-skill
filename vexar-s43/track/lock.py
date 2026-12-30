"""The league track is VEXAR Summit in its second design, summit2/, locked (owner, 2026-12-30: "מאשר אותו"). The first design (summit/, locked 2026-12-25) and Circuit v3 stay frozen as archive: summit2 reads the geometry code of the first one.
   python lock.py check   -> exit 1 if anything that defines it changed.
python lock.py write "<owner's words>"   -> a new lock; only on the owner's explicit request."""
import hashlib, json, os, sys
H = os.path.dirname(os.path.abspath(__file__)); L = os.path.join(H, "LOCK.json")
FILES = ["centreline_v3.json", "track_plan.py", "scene.py", "mature.py", "street.py", "rally.py", "dressing.py", "deck.py", "../broadcast/ads.json", "../broadcast/ads_summit1.json"] + ["summit/" + f for f in ("centreline_summit.json", "track_plan.py", "deck.py", "deck_report.json", "scene.py", "sheets.py")] + ["summit2/" + f for f in ("centreline.json", "track_plan.py", "scene2.py", "dress2.py")]
now = {f: hashlib.sha256(open(os.path.join(H, f), "rb").read()).hexdigest() for f in FILES}
if sys.argv[1:2] == ["write"]:
    json.dump({"locked": sys.argv[2], "files": now}, open(L, "w"), indent=1, ensure_ascii=False); print("locked", len(now), "files")
else:
    old = json.load(open(L)); bad = [f for f in FILES if old["files"].get(f) != now[f]]; print("track lock:", "CHANGED " + ", ".join(bad) if bad else "OK, %d files unchanged" % len(FILES)); sys.exit(bool(bad))
