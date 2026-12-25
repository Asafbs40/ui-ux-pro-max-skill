"""The league track is VEXAR Summit, locked (owner, 2026-12-25: "תנעל את העיצוב הזה"). Circuit v3 (locked 2026-12-24) stays frozen too: Summit reads its scenery code.
   python lock.py check   -> exit 1 if anything that defines it changed.
python lock.py write "<owner's words>"   -> a new lock; only on the owner's explicit request."""
import hashlib, json, os, sys
H = os.path.dirname(os.path.abspath(__file__)); L = os.path.join(H, "LOCK.json")
FILES = ["centreline_v3.json", "track_plan.py", "scene.py", "mature.py", "street.py", "rally.py", "dressing.py", "deck.py", "../broadcast/ads.json"] + ["summit/" + f for f in ("centreline_summit.json", "track_plan.py", "deck.py", "deck_report.json", "scene.py", "sheets.py")]
now = {f: hashlib.sha256(open(os.path.join(H, f), "rb").read()).hexdigest() for f in FILES}
if sys.argv[1:2] == ["write"]:
    json.dump({"locked": sys.argv[2], "files": now}, open(L, "w"), indent=1, ensure_ascii=False); print("locked", len(now), "files")
else:
    old = json.load(open(L)); bad = [f for f in FILES if old["files"].get(f) != now[f]]; print("track lock:", "CHANGED " + ", ".join(bad) if bad else "OK, %d files unchanged" % len(FILES)); sys.exit(bool(bad))
