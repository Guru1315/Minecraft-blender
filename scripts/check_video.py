"""Checks a finished .mp4: size, frame rate, length, sound level, and whether its sound lines up with the song.
Run: blender --background --factory-startup --python scripts/check_video.py -- <video.mp4> [seconds the clip starts into the song]"""
import aud, bpy, json, os, sys
import numpy as np
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); CFG = json.load(open(os.path.join(ROOT, "config.json"), encoding="utf-8")); a = sys.argv[sys.argv.index("--") + 1:]; path = os.path.abspath(a[0]); start = float(a[1]) if len(a) > 1 else 0
c = bpy.data.movieclips.load(path); print("CHECK picture", tuple(c.size), "at", round(c.fps, 3), "fps,", c.frame_duration, "frames =", round(c.frame_duration / c.fps, 3), "s,", round(os.path.getsize(path) / 1e6, 1), "MB")
def load(p): s = aud.Sound(p); r = int(s.specs[0]); return s.data().mean(axis=1).astype(np.float64), r
v, rv = load(path); m, rm = load(os.path.join(ROOT, CFG["audio"])); print("CHECK sound", round(len(v) / rv, 3), "s at", rv, "Hz, peak", round(float(np.abs(v).max()), 3))
def env(x, r): h = r // 1000; n = len(x) // h; e = np.abs(x[:n * h]).reshape(n, h).mean(1); return e - e.mean()       # 1 ms steps
n = int(min(len(v) / rv, 20) * 1000); q, s = env(v, rv)[:n], env(m, rm)[int(start * 1000):][:n + 400]; best = max(((q[max(0, -o):n - 200] * s[max(0, -o) + o:n - 200 + o]).sum(), o) for o in range(-150, 151)); print("CHECK sound starts", best[1], "ms away from the song's own timing")
