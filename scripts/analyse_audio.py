"""Measure the song: length, loudness, bass, onsets, tempo, beat grid, section changes and a rough vocal score.
Run: blender --background --factory-startup --python scripts/analyse_audio.py
Writes scenes/audio_analysis.json"""
import aud, json, os
import numpy as np
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
snd = aud.Sound(os.path.join(ROOT, "assets", "audio", "song.mpeg"))
rate, ch = snd.specs; rate = int(rate)
d = snd.data(); x = d.mean(axis=1).astype(np.float64); dur = len(x) / rate
print("rate", rate, "channels", ch, "seconds", round(dur, 3), "peak", round(float(np.abs(d).max()), 3))
hop, win = 512, 2048; n = 1 + (len(x) - win) // hop; w = np.hanning(win); fr = np.fft.rfftfreq(win, 1 / rate)
idx = np.arange(win)[None, :] + hop * np.arange(n)[:, None]
S = np.concatenate([np.abs(np.fft.rfft(x[idx[i:i + 2000]] * w, axis=1)).astype(np.float32) for i in range(0, n, 2000)])
t = (np.arange(n) * hop + win / 2) / rate; fps = rate / hop
band = lambda a, b: S[:, (fr >= a) & (fr < b)]
rms = np.sqrt((S ** 2).mean(axis=1)); low = band(30, 160).sum(axis=1)
def onset(M):
    f = np.r_[0, np.maximum(np.diff(np.log1p(M * 5), axis=0), 0).sum(axis=1)]
    return np.maximum(f - np.convolve(f, np.ones(43) / 43, "same"), 0)
f = onset(S)
ac = np.correlate(f, f, "full")[len(f) - 1:]; lagx = np.arange(len(ac))
c = sorted(((sum(np.interp(60 / b * fps * k, lagx, ac) / k for k in (1, 2, 4)), b) for b in np.arange(60, 190, .25)), reverse=True)
print("tempo candidates", [(float(b), round(float(s / c[0][0]), 3)) for s, b in c[:10]])
bpm = float(c[0][1])
# refine tempo and phase together by scoring a beat comb against the onset curve
best = max(((np.interp(np.arange(p, dur - .1, 60 / b), t, f).mean(), b, p) for b in np.arange(bpm - 1.5, bpm + 1.5, .05) for p in np.arange(0, 60 / b, .01)))
bpm, first = float(best[1]), float(best[2]); print("beat grid bpm", round(bpm, 2), "first beat", round(first, 3), "strength vs mean", round(best[0] / f.mean(), 2))
sec = lambda v: [float(v[(t >= k) & (t < k + 1)].mean()) if ((t >= k) & (t < k + 1)).any() else 0. for k in range(int(dur) + 1)]
pct = lambda v: [round(100 * a / (max(v) or 1)) for a in v]
loud, bass = pct(sec(rms)), pct(sec(low))
# vocal hint: centre-channel mid-band energy versus side energy, and syllable-rate (3-8 Hz) movement of the mid band
mid = band(300, 3400).sum(axis=1); mid_share = mid / (S.sum(axis=1) + 1e-9)
side = float(np.abs(d[:, 0] - d[:, 1]).mean() / (np.abs(d).mean() + 1e-9)) if ch == 2 else 0
print("stereo side/mid", round(side, 3)); voc = [round(100 * v) for v in sec(mid_share)]
print("loudness per second", loud); print("bass per second", bass); print("300-3400 Hz share per second", voc)
quiet = [k for k, v in enumerate(loud) if v < 15]; print("quiet seconds", quiet)
# section changes: novelty between the 4 s before and after each point
edges = np.geomspace(60, 12000, 25); B = np.log1p(np.stack([band(a, b).sum(axis=1) for a, b in zip(edges, edges[1:])], 1))
k = int(4 * fps); nov = np.zeros(n)
for i in range(k, n - k, 8): nov[i] = np.linalg.norm(B[i - k:i].mean(0) - B[i:i + k].mean(0))
pk = []; order = np.argsort(-nov)
for i in order:
    if nov[i] <= 0 or len(pk) >= 12: break
    if all(abs(t[i] - q[0]) > 4 for q in pk): pk.append((float(t[i]), float(nov[i])))
print("section changes", [(round(a, 2), round(b, 2)) for a, b in sorted(pk)])
json.dump(dict(duration=dur, rate=rate, channels=ch, bpm=bpm, first_beat=first, loudness=loud, bass=bass, mid_share=voc,
    sections=sorted(pk)), open(os.path.join(ROOT, "scenes", "audio_analysis.json"), "w"), indent=1)
