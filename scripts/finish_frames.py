"""Final look and captions: glow, colour, vignette, cut transitions, then the words from captions/captions.ass.
Run: python scripts/finish_frames.py [--in renders/frames] [--out renders/final] [--first 1 --last 1801] [--no-captions]"""
import argparse, json, math, os, re, sys, time
from multiprocessing import Pool
import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFilter
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); CFG = json.load(open(os.path.join(ROOT, "config.json"), encoding="utf-8")); FPS = CFG["fps"]
FONT = {                                                                           # an original 5x7 pixel alphabet
"A":"01110 10001 10001 11111 10001 10001 10001","B":"11110 10001 10001 11110 10001 10001 11110","C":"01111 10000 10000 10000 10000 10000 01111","D":"11110 10001 10001 10001 10001 10001 11110","E":"11111 10000 10000 11110 10000 10000 11111","F":"11111 10000 10000 11110 10000 10000 10000",
"G":"01111 10000 10000 10011 10001 10001 01110","H":"10001 10001 10001 11111 10001 10001 10001","I":"111 010 010 010 010 010 111","J":"00111 00001 00001 00001 10001 10001 01110","K":"10001 10010 10100 11000 10100 10010 10001","L":"10000 10000 10000 10000 10000 10000 11111","M":"10001 11011 10101 10101 10001 10001 10001",
"N":"10001 11001 10101 10101 10011 10001 10001","O":"01110 10001 10001 10001 10001 10001 01110","P":"11110 10001 10001 11110 10000 10000 10000","Q":"01110 10001 10001 10001 10101 10010 01101","R":"11110 10001 10001 11110 10100 10010 10001","S":"01111 10000 10000 01110 00001 00001 11110","T":"11111 00100 00100 00100 00100 00100 00100",
"U":"10001 10001 10001 10001 10001 10001 01110","V":"10001 10001 10001 10001 10001 01010 00100","W":"10001 10001 10001 10101 10101 11011 10001","X":"10001 10001 01010 00100 01010 10001 10001","Y":"10001 10001 01010 00100 00100 00100 00100","Z":"11111 00001 00010 00100 01000 10000 11111",
"0":"01110 10001 10011 10101 11001 10001 01110","1":"00100 01100 00100 00100 00100 00100 01110","2":"01110 10001 00001 00110 01000 10000 11111","3":"11110 00001 00001 01110 00001 00001 11110","4":"10010 10010 10010 11111 00010 00010 00010","5":"11111 10000 11110 00001 00001 10001 01110","6":"01110 10000 11110 10001 10001 10001 01110","7":"11111 00001 00010 00100 00100 01000 01000","8":"01110 10001 10001 01110 10001 10001 01110","9":"01110 10001 10001 01111 00001 00001 01110",
".":"0 0 0 0 0 0 1","!":"1 1 1 1 1 0 1","?":"01110 10001 00001 00110 00100 00000 00100",",":"00 00 00 00 00 01 10","'":"1 1 0 0 0 0 0","-":"000 000 000 111 000 000 000"," ":"000 000 000 000 000 000 000"}
LOOKS = {"Cream": ((255, 246, 224), (236, 214, 170), (74, 48, 30)), "Pink": ((255, 190, 214), (247, 130, 172), (92, 24, 54)), "Gold": ((255, 221, 118), (247, 170, 44), (92, 48, 12))}
def read_ass(path):
    out = []; sec = lambda t: (lambda h, m, s: int(h) * 3600 + int(m) * 60 + float(s))(*t.split(":"))
    for ln in open(path, encoding="utf-8-sig"):
        if ln.startswith("Dialogue:"):
            p = ln.split(":", 1)[1].strip().split(",", 9); txt = re.sub(r"\{[^}]*\}", "", p[9]).replace("\\N", " ").replace("\\n", " ").strip().upper()
            if txt: out.append(dict(a=sec(p[1]), b=sec(p[2]), look=p[3] if p[3] in LOOKS else "Cream", text=txt))
    bad = sorted({c for w in out for c in w["text"] if c not in FONT})
    if bad: print("NOTE: these characters have no pixel glyph and are drawn as '?':", " ".join(bad))
    return sorted(out, key=lambda w: w["a"])
def write_srt(words, path):
    c = lambda t: f"{int(t // 3600):02d}:{int(t // 60) % 60:02d}:{int(t % 60):02d},{int(round(t % 1 * 1000)):03d}"; txt = "".join(f"{i}\n{c(w['a'])} --> {c(w['b'])}\n{w['text']}\n\n" for i, w in enumerate(words, 1))
    if not os.path.exists(path) or open(path, encoding="utf-8").read() != txt: open(path, "w", encoding="utf-8").write(txt)
_w = {}
def word(text, look, px):
    if (text, look, px) in _w: return _w[text, look, px]
    rows = [[] for _ in range(7)]
    for ch in text:
        g = FONT.get(ch, FONT["?"]).split()
        for r in range(7): rows[r] += [int(x) for x in g[r]] + [0]
    m = np.array(rows, np.uint8)[:, :-1]; big = Image.fromarray(np.kron(m, np.full((px, px), 255, np.uint8))); w, h = big.size; pad = px * 3; W, H = w + 2 * pad, h + 2 * pad; hi, lo, dark = LOOKS[look]
    base = Image.new("L", (W, H)); base.paste(big, (pad, pad)); ol = base.filter(ImageFilter.MaxFilter(2 * max(2, px // 3) + 1)); im = Image.new("RGBA", (W, H))
    sh = Image.new("L", (W, H)); sh.paste(ol, (px // 2, px)); im.paste((0, 0, 0, 255), (0, 0), sh.filter(ImageFilter.GaussianBlur(px * .7)).point(lambda v: int(v * .6)))
    ext = Image.new("L", (W, H))
    for k in range(1, px * 2 // 3 + 1): ext = ImageChops.lighter(ext, ImageChops.offset(ol, k // 2, k))
    im.paste((*dark, 255), (0, 0), ImageChops.lighter(ext, ol)); gr = Image.new("RGBA", (W, H), (*hi, 255)); d = ImageDraw.Draw(gr); d.rectangle((0, pad + px * 4, W, H), fill=(*lo, 255)); d.rectangle((0, pad + px * 3, W, pad + px * 4 - 1), fill=(*[(p + q) // 2 for p, q in zip(hi, lo)], 255)); im.paste(gr, (0, 0), base); _w[text, look, px] = im; return im
def captions(im, t, words):
    W, H = im.size; upright = H > W
    for w in words:
        if not (w["a"] - .02 <= t < w["b"]): continue
        n = sum(len(FONT.get(c, FONT["?"]).split()[0]) + 1 for c in w["text"]); px = max(3, int(min(W * (.86 if upright else .62) / n, H * (.0165 if not upright else .0135)))); g = word(w["text"], w["look"], px); u = (t - w["a"]) / .16
        sc = 1 if u >= 1 else .72 + .28 * (1 + 2.2 * (max(u, 0) - 1) ** 3 + 1.2 * (max(u, 0) - 1) ** 2) if u > 0 else .72; al = min(1, max(.35, u * 2.2), (w["b"] - t) / .07 + .25)
        if sc != 1: g = g.resize((max(1, int(g.width * sc)), max(1, int(g.height * sc))), Image.BICUBIC)
        if al < 1: g = g.copy(); g.putalpha(g.getchannel("A").point(lambda v: int(v * al)))
        im.paste(g, ((W - g.width) // 2, int(H * (.16 if upright else .125)) - g.height // 2), g)
    return im
def grade(im, f, shots, last):
    W, H = im.size; a = np.asarray(im, np.float32) / 255; small = im.resize((W // 4, H // 4), Image.BILINEAR); s = np.asarray(small, np.float32) / 255
    hot = np.clip((s.max(2, keepdims=True) - .70) / .30, 0, 1) ** 1.5 * s; hot = Image.fromarray((np.clip(hot, 0, 1) * 255).astype(np.uint8)); gl = sum(np.asarray(hot.filter(ImageFilter.GaussianBlur(r * W / 1920)).resize((W, H), Image.BILINEAR), np.float32) / 255 * k for r, k in ((3, .22), (14, .24)))
    a = 1 - (1 - a) * (1 - np.clip(gl, 0, 1)); g = a @ np.array([.3, .59, .11], np.float32); top = a.max(2); strong = (top - a.min(2)) / (top + 1e-4); a = g[..., None] + (a - g[..., None]) * (1.34 - .52 * strong)[..., None]; a = np.clip(a, 0, 1); a = a + (a * a * (3 - 2 * a) - a) * .30; y, x = VIG(W, H); a *= 1 - .30 * np.clip(x + y - .35, 0, 1)[..., None]
    k = next(i for i, q in enumerate(shots) if q["first"] <= f <= q["last"]); q = shots[k]; into = f - q["first"]; nxt = shots[k + 1] if k + 1 < len(shots) else None; left = q["last"] - f
    if q["cut"] == "flash" and into < 6: v = (.85, .6, .38, .2, .1, .04)[into]; a = a * (1 - v) + np.array([1, .97, .84]) * v
    whip = (left + 1) * (nxt is not None and nxt["cut"] == "whip" and left < 4); whip2 = into + 1 if q["cut"] == "whip" and into < 4 and k else 0
    if whip or whip2: n = max(1, int(W * (.16, .10, .05, .02)[(whip or whip2) - 1])); c = np.cumsum(np.concatenate([np.repeat(a[:, :1], n, 1), a, np.repeat(a[:, -1:], n, 1)], 1), 1); a = (c[:, 2 * n:] - c[:, :-2 * n])[:, :W] / (2 * n)
    if q["cut"] == "ripple" and into < 9:
        Y, X = np.mgrid[:H, :W]; r = np.hypot(X - W / 2, Y - H / 2); R = (into + .6) / 8.5 * np.hypot(W, H) / 2; ring = np.exp(-((r - R) / (W * .011)) ** 2)[..., None]; a = np.where((r < R)[..., None], a, a * .05 + np.array([.02, .03, .08])) + ring * np.array([1, .86, .5]) * .9
    if f <= 10: a *= f / 10
    if f > last - 26: a *= max(0, (last - f) / 26)
    return Image.fromarray((np.clip(a, 0, 1) * 255 + .5).astype(np.uint8))
_v = {}
def VIG(W, H):
    if (W, H) not in _v: _v[W, H] = (((np.arange(H, dtype=np.float32) / H - .5) ** 2 * 1.9)[:, None], ((np.arange(W, dtype=np.float32) / W - .5) ** 2 * 1.9)[None])
    return _v[W, H]
def one(job):
    f, src, dst, words, shots, last = job
    try: im = Image.open(src).convert("RGB")
    except FileNotFoundError: return None
    im = grade(im, f, shots, last); im = captions(im, (f - 1) / FPS, words) if words else im; im.save(dst + ".tmp", "PNG", compress_level=1); os.replace(dst + ".tmp", dst); return f
if __name__ == "__main__":
    p = argparse.ArgumentParser(); p.add_argument("--in", dest="src", default="renders/frames"); p.add_argument("--out", default="renders/final"); p.add_argument("--first", type=int, default=1); p.add_argument("--last", type=int); p.add_argument("--no-captions", action="store_true"); p.add_argument("--workers", type=int, default=6); p.add_argument("--new", action="store_true", help="only frames that are missing or older than their source or the captions"); a = p.parse_args()
    J = json.load(open(os.path.join(ROOT, "scenes", "shots.json"))); words = [] if a.no_captions else read_ass(os.path.join(ROOT, CFG["captions"])); words and write_srt(words, os.path.join(ROOT, os.path.splitext(CFG["captions"])[0] + ".srt")); src, out = (os.path.join(ROOT, x) for x in (a.src, a.out)); os.makedirs(out, exist_ok=True); t = time.time(); memo = os.path.join(out, "captions_used.json")
    jobs = [(int(n[:4]), os.path.join(src, n), os.path.join(out, n), words, J["shots"], J["last"]) for n in sorted(os.listdir(src)) if re.fullmatch(r"\d{4}\.png", n) and a.first <= int(n[:4]) <= (a.last or J["last"])]
    if a.new:
        old = json.load(open(memo, encoding="utf-8")) if os.path.exists(memo) else []; diff = [w for w in words if w not in old] + [w for w in old if w not in words]      # only words that were changed, added or removed
        touched = lambda f: any(w["a"] - .05 <= (f - 1) / FPS <= w["b"] + .05 for w in diff); age = lambda q: os.path.getmtime(q) if os.path.exists(q) else 0      # a frame may be removed for re-rendering at any moment
        jobs = [j for j in jobs if age(j[1]) and (age(j[2]) < age(j[1]) or touched(j[0]))]
    with Pool(a.workers) as pool: done = sum(1 for q in pool.imap_unordered(one, jobs, 4) if q)
    if a.first == 1 and not a.last: json.dump(words, open(memo, "w", encoding="utf-8"), ensure_ascii=False)
    print("FINISHED", done, "frames,", len(words), "caption words,", round(time.time() - t, 1), "s")
