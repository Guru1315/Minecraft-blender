"""Scans every finished frame for sudden changes away from a cut, and makes contact sheets of the whole film (two pictures a second).
Run: python scripts/review.py [renders/final]"""
import json, os, sys
from concurrent.futures import ThreadPoolExecutor
import numpy as np
from PIL import Image, ImageDraw
d = sys.argv[1] if len(sys.argv) > 1 else "renders/final"; J = json.load(open("scenes/shots.json")); N = J["last"]; cuts = [s["first"] for s in J["shots"]]
def small(n): m = Image.open(f"{d}/{n:04d}.png"); assert m.size == (1920, 1080), (n, m.size); return m.convert("RGB").reduce(8)
with ThreadPoolExecutor(6) as p: S = list(p.map(small, range(1, N + 1)))
V = np.stack([np.asarray(m.reduce(6), np.float32) for m in S]); body = V[:, 8:]                      # leave out the caption strip
diff = np.abs(np.diff(body, axis=0)).mean((1, 2, 3)); lum = body.mean((1, 2, 3)); near = lambda f: any(-5 <= f - c <= 10 for c in cuts)
odd = [f + 2 for f in range(len(diff)) if not near(f + 2) and 2 < f < N - 30 and diff[f] > 4 and diff[f] > 3.5 * np.median(diff[max(0, f - 12):f + 13])]
dark = [f + 1 for f in range(N) if 12 < f < N - 28 and not near(f + 1) and lum[f] < .5 * np.median(lum[max(0, f - 40):f + 41])]
frozen = [f + 2 for f in range(len(diff)) if diff[f] == 0 and f < N - 5]; print("frames read:", len(S), "| sudden jumps away from cuts:", odd, "| sudden dark frames:", dark, "| repeated frames:", frozen)
fs = list(range(8, N + 1, 15)); w, h = 240, 135
for k in range(2):
    q = fs[k * 60:(k + 1) * 60]; sh = Image.new("RGB", (w * 8, h * 8))
    for i, n in enumerate(q): m = S[n - 1].resize((w, h)); ImageDraw.Draw(m).text((2, 1), f"{(n - 1) / 30:.1f}s", fill=(0, 255, 0)); sh.paste(m, (i % 8 * w, i // 8 * h))
    sh.save(f"renders/review_{k + 1}.png")
