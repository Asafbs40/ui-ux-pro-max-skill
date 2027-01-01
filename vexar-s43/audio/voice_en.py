"""English sample announcer: cuts phrases.json into clips and packs them into one file.
  python voice_en.py <kokoro-v1.0.onnx> <voices-v1.0.bin> <out dir>
Voice: Kokoro (model and voices Apache 2.0). It is a computer voice and the app says so. {n} and {m} are their own clips, 1 to 99."""
import sys, re, json, subprocess, numpy as np, soundfile as sf
from concurrent.futures import ThreadPoolExecutor
from kokoro_onnx import Kokoro
model, voices, out = sys.argv[1:4]; VOICE, SPEED, SR = "af_heart", 1.12, 24000
bank = json.load(open("phrases.json")); K = Kokoro(model, voices)
def parts(text):      # must match `clips()` in the app: src/lib/announcer.ts
    r = []
    for p in re.split(r"([Cc]ar \{\w\}|P\{\w\})", text):
        p = p.strip()
        if not p or re.fullmatch(r"[.,!?]", p): continue
        r.append(p)
    return r
frag = {}
for who in ("driver", "viewer"):
    for e in bank[who].values():
        for t in e["en"]:
            for p in parts(t):
                if "{" not in p: frag[p] = p
ONE = "one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen".split(); TEN = "twenty thirty forty fifty sixty seventy eighty ninety".split()
word = lambda n: ONE[n - 1] if n < 20 else TEN[n // 10 - 2] + ("" if n % 10 == 0 else "-" + ONE[n % 10 - 1])
for n in range(1, 100): frag[f"Car {n}"] = f"Car {word(n)},"; frag[f"car {n}."] = f"car {word(n)}."
for n in range(1, 7): frag[f"P{n}"] = f"P {word(n)}."
def make(kv):
    a, _ = K.create(kv[1], voice=VOICE, speed=SPEED, lang="en-us"); a = np.asarray(a, np.float32).reshape(-1)
    loud = np.flatnonzero(np.abs(a) > .012); a = a[max(0, loud[0] - 360):loud[-1] + 900].copy()
    a *= .12 / np.sqrt((a[np.abs(a) > .02] ** 2).mean()); a = np.tanh(a * 1.1) / 1.1; f = 120; a[:f] *= np.linspace(0, 1, f); a[-480:] *= np.linspace(1, 0, 480); return kv[0], a
with ThreadPoolExecutor(2) as ex: clips = list(ex.map(make, frag.items()))
gap = np.zeros(int(.15 * SR), np.float32); pos = SR // 5; buf = [np.zeros(pos, np.float32)]; idx = {}
for k, a in clips: idx[k] = [round(pos / SR, 3), round(len(a) / SR, 3)]; buf += [a, gap]; pos += len(a) + len(gap)
sf.write(f"{out}/en.wav", np.concatenate(buf), SR); subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", f"{out}/en.wav", "-ac", "1", "-b:a", "40k", f"{out}/en.mp3"], check=True)
json.dump(idx, open(f"{out}/en.json", "w"), separators=(",", ":")); print(len(idx), "clips", round(pos / SR, 1), "s")
