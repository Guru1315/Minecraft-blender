"""Paints every texture used in the film: a 16x16-pixel block atlas and two original 64x64 character skins.
Run: python scripts/make_textures.py        (add --keep-skins to leave your own skins untouched)"""
import os, sys, json, random
import numpy as np
from PIL import Image
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "assets", "textures"); os.makedirs(OUT, exist_ok=True)
rng = np.random.default_rng(4)
H = lambda h: np.array([int(h[i:i + 2], 16) for i in (1, 3, 5)], float)

def speck(cols, weights=None):
    c = np.array([H(x) for x in cols]); p = np.array(weights or [1] * len(cols), float); return c[rng.choice(len(cols), (16, 16), p=p / p.sum())]
def jitter(a, n=5): return a + rng.normal(0, n, (16, 16, 1))
def planks(base, dark):
    a = np.tile(H(base), (16, 16, 1)) + rng.normal(0, 4, (16, 1, 1)) + rng.normal(0, 5, (16, 16, 1))
    for y in (3, 7, 11, 15): a[y] = H(dark)
    for i, y in enumerate((0, 4, 8, 12)): a[y:y + 3, (5, 13, 2, 10)[i]] = H(dark) * 1.1
    return a
def log(base, dark):
    a = np.tile(H(base), (16, 16, 1)) + rng.normal(0, 9, (1, 16, 1)) + rng.normal(0, 4, (16, 16, 1))
    for x in (2, 6, 7, 11, 14): a[rng.integers(0, 6):rng.integers(9, 16), x] = H(dark)
    return a
def rings(base, dark):
    y, x = np.mgrid[:16, :16]; r = np.maximum(abs(x - 7.5), abs(y - 7.5)).astype(int); return jitter(np.where((r % 2 == 0)[..., None], H(base), H(dark)), 3)
def bricks(base, mortar, bw=8, bh=4):
    a = jitter(np.tile(H(base), (16, 16, 1)), 7)
    for row in range(0, 16, bh):
        a[row + bh - 1] = H(mortar)
        for x in range((row // bh % 2) * bw // 2, 16, bw): a[row:row + bh, x] = H(mortar)
    return a
def cobble(cols, gap):
    pts = rng.integers(0, 16, (11, 2)); y, x = np.mgrid[:16, :16]
    d = np.stack([np.hypot((x - p[0] + 8) % 16 - 8, (y - p[1] + 8) % 16 - 8) for p in pts]); o = np.sort(d, 0); k = d.argmin(0)
    c = np.array([H(cols[i % len(cols)]) for i in range(11)])[k]; return jitter(np.where((o[1] - o[0] < 1.1)[..., None], H(gap), c), 4)
def wool(base): 
    y, x = np.mgrid[:16, :16]; return jitter(np.tile(H(base), (16, 16, 1)) + (((x + y) % 4 < 2) * 7)[..., None], 3)
def sprite(rows, pal):
    a = np.zeros((16, 16, 4)); oy = 16 - len(rows)
    for y, r in enumerate(rows):
        for x, ch in enumerate(r.center(16)):
            if ch != " ": a[oy + y, x] = [*H(pal[ch]), 255]
    return a
T = {}
T["grass_top"] = speck(["#6fae3c", "#7cbd45", "#62a035", "#88c94f"], [4, 4, 3, 1])
T["dirt"] = speck(["#8a5f3c", "#7a5233", "#976b46", "#6b472c"], [4, 3, 2, 1])
g = T["dirt"].copy()
for x in range(16): g[:rng.integers(3, 6), x] = speck(["#6fae3c", "#62a035", "#7cbd45"])[0, x]
T["grass_side"] = g
T["stone"] = speck(["#80838a", "#777a82", "#8a8d94", "#6d7078"], [4, 4, 2, 1])
T["cobble"] = cobble(["#868990", "#7a7d85", "#92959b"], "#5b5e66")
T["mossy"] = cobble(["#7c8a6d", "#7a7d85", "#6b8a4c"], "#4f584c")
T["sand"] = speck(["#e6d3a0", "#dcc791", "#eedcac", "#d2bb84"], [4, 4, 3, 1])
T["planks"] = planks("#b98d56", "#7d5a33"); T["dark_planks"] = planks("#6b4427", "#3d2514"); T["red_planks"] = planks("#94432f", "#57231a")
T["log"] = log("#6d5031", "#46321d"); T["log_top"] = rings("#b18a55", "#8b6538"); T["dark_log"] = log("#43301f", "#281b11")
T["leaves"] = speck(["#3f7d2c", "#4c9035", "#356a25", "#28531c"], [4, 4, 3, 2]); T["pine"] = speck(["#2a5a3c", "#234c33", "#336b47", "#193a27"], [4, 4, 2, 2])
T["blossom"] = speck(["#f3a9c6", "#f8c2d8", "#e88fb3", "#d6769d"], [4, 4, 3, 1])
T["white_wool"] = wool("#ece8df"); T["black_wool"] = wool("#2b2b33"); T["red_wool"] = wool("#b3262a")
T["gold"] = bricks("#eba51c", "#b0701a", 16, 8); T["gold"][1, 2:13] = H("#ffd968"); T["gold"][9, 2:13] = H("#ffd968")
T["crystal"] = speck(["#7440d0", "#8d55ea", "#5b2fae", "#b48aff"], [4, 3, 3, 1]); T["brick"] = bricks("#a4543f", "#c9b7a2")
T["stone_brick"] = bricks("#878a91", "#5f626a"); T["dark_stone"] = speck(["#3d4152", "#353949", "#474b5e", "#2c303e"], [4, 4, 2, 1])
T["roof_blue"] = bricks("#35608f", "#22405f", 4, 4); T["roof_red"] = bricks("#a8412f", "#6e2a1f", 4, 4)
w = jitter(np.tile(H("#ffa53c"), (16, 16, 1)), 5); w[[0, 15]] = w[:, [0, 15]] = H("#4b3119"); w[7:9] = w[:, 7:9] = H("#4b3119"); T["window"] = w
l = jitter(np.tile(H("#ff9d33"), (16, 16, 1)), 4); l[[0, 1, 14, 15]] = l[:, [0, 1, 14, 15]] = H("#33363f"); l[5:11, 5:11] = H("#ffc561"); T["lantern"] = l
T["paper"] = jitter(np.tile(H("#ffa443"), (16, 16, 1)), 6); T["paper"][11:] = H("#ff7a1f"); T["moon"] = speck(["#fdf6dc", "#f2e8c6", "#e2d6b0"], [5, 3, 1])
T["path"] = speck(["#b99a63", "#a98a55", "#c4a671"]); T["hay"] = jitter(np.tile(H("#d8b23f"), (16, 16, 1)) + rng.normal(0, 12, (1, 16, 1)), 5); T["hay"][[4, 11]] = H("#a5402f")
T["cloud"] = np.tile(H("#ffffff"), (16, 16, 1)); T["white_planks"] = planks("#e6dcc8", "#b7a98d"); T["coin"] = jitter(np.tile(H("#f7b021"), (16, 16, 1)), 5)
T["heart"] = np.tile(H("#ff2f45"), (16, 16, 1)); T["chest"] = planks("#a8702e", "#5e3b16"); T["chest"][[0, 15]] = T["chest"][:, [0, 15]] = H("#3f2a14")
T["flame"] = jitter(np.tile(H("#ffb03a"), (16, 16, 1)), 8); T["spark"] = np.tile(H("#ffffff"), (16, 16, 1))
P = {"g": "#4c9035", "r": "#e03b3b", "y": "#ffd23f", "w": "#fbf6ee", "b": "#5577ee", "k": "#33343c", "G": "#6fbf48", "p": "#f58ac0"}
T["poppy"] = sprite(["  rr  ", " rrrr ", " rkkr ", "  rr  ", "  g   ", "  g g ", "  gg  ", "  g   "], P)
T["daisy"] = sprite(["  ww  ", " wyyw ", " wyyw ", "  ww  ", "  g   ", " gg   ", "  g   "], P); T["tulip"] = sprite([" p pp ", " pppp ", " pppp ", "  pp  ", "  g   ", " gg g ", "  gg  ", "  g   "], P)
T["cornflower"] = sprite([" b b  ", " bbbb ", "  bb  ", "  g   ", "  gg  ", "  g   "], P)
T["tall_grass"] = sprite(["G    g    G", "G  g g  g G", " G g G  g g", " G gg G g g", " gG g Gg gG", "  Gg gGg G ", "  gG gG gG ", "  gg gg gg "], P)
web = np.zeros((16, 16, 4))
for i in range(16):
    for (x, y) in ((i, i), (i, 15 - i), (i, 7), (7, i)): web[y, x] = [225, 230, 240, 255]
for r in (3, 6):
    for i in range(-r, r + 1):
        for (x, y) in ((7 + i, 7 - r), (7 + i, 7 + r), (7 - r, 7 + i), (7 + r, 7 + i)): web[max(0, min(15, y)), max(0, min(15, x))] = [215, 222, 235, 255]
T["web"] = web
names = list(T); atlas = np.zeros((256, 256, 4), np.uint8)
for i, n in enumerate(names):
    a = np.clip(T[n], 0, 255); a = a if a.shape[2] == 4 else np.dstack([a, np.full((16, 16), 255)])
    r, c = divmod(i, 16); atlas[r * 16:r * 16 + 16, c * 16:c * 16 + 16] = a
Image.fromarray(atlas, "RGBA").save(os.path.join(OUT, "blocks.png")); json.dump(names, open(os.path.join(OUT, "blocks.json"), "w"))

# ------------------------------------------------------------------ skins, in the standard 64x64 layout
class Skin:
    BOX = dict(head=(0, 0, 8, 8, 8), body=(16, 16, 8, 12, 4), arm_r=(40, 16, 4, 12, 4), leg_r=(0, 16, 4, 12, 4), arm_l=(32, 48, 4, 12, 4), leg_l=(16, 48, 4, 12, 4),
               hat=(32, 0, 8, 8, 8), jacket=(16, 32, 8, 12, 4), sleeve_r=(40, 32, 4, 12, 4), sleeve_l=(48, 48, 4, 12, 4), pants_r=(0, 32, 4, 12, 4), pants_l=(0, 48, 4, 12, 4))
    def __init__(s, slim): s.a = np.zeros((64, 64, 4)); s.slim = slim; s.r = np.random.default_rng(8)
    def face(s, part, side):
        u, v, w, h, d = s.BOX[part]; w = 3 if s.slim and ("arm" in part or "sleeve" in part) else w
        return dict(right=(u, v + d, d, h), front=(u + d, v + d, w, h), left=(u + d + w, v + d, d, h), back=(u + 2 * d + w, v + d, w, h), top=(u + d, v, w, d), bottom=(u + d + w, v, w, d))[side]
    def fill(s, part, side, col, x0=0, y0=0, x1=99, y1=99, n=4):
        for sd in (("right", "front", "left", "back") if side == "around" else ("right", "front", "left", "back", "top", "bottom") if side == "all" else (side,)):
            x, y, w, h = s.face(part, sd); X1, Y1 = min(x1, w), min(y1, h)
            if sd in ("top", "bottom") and side == "all": X1, Y1, a, b = w, h, 0, 0
            else: a, b = x0, y0
            if X1 <= a or Y1 <= b: continue
            s.a[y + b:y + Y1, x + a:x + X1, :3] = np.clip(H(col) + s.r.normal(0, n, (Y1 - b, X1 - a, 1)), 0, 255); s.a[y + b:y + Y1, x + a:x + X1, 3] = 255
    def px(s, part, side, col, pts):
        x, y, w, h = s.face(part, side)
        for (i, j) in pts: s.a[y + j, x + i] = [*H(col), 255]
    def save(s, name): Image.fromarray(np.clip(s.a, 0, 255).astype(np.uint8), "RGBA").save(os.path.join(ROOT, "assets", "skins", name))
def eyes(s, iris): 
    s.px("head", "front", "#ffffff", [(1, 4), (1, 5), (6, 4), (6, 5)]); s.px("head", "front", iris, [(2, 4), (2, 5), (5, 4), (5, 5)])

if "--keep-skins" not in sys.argv:
    # Character 1: dark hair, red bandana, open navy waistcoat, teal wrist wraps
    s = Skin(False); skin, hair = "#b9794f", "#33231a"
    s.fill("head", "all", skin); s.fill("head", "top", hair); s.fill("head", "back", hair, 0, 0, 8, 7); s.fill("head", "right", hair, 0, 0, 5, 6); s.fill("head", "left", hair, 3, 0, 8, 6); s.fill("head", "around", hair, 0, 0, 8, 2)
    s.px("head", "right", hair, [(5, 3), (5, 2), (6, 2)]); s.px("head", "left", hair, [(2, 3), (2, 2), (1, 2)]); eyes(s, "#3a2417"); s.px("head", "front", "#a86a43", [(3, 6), (4, 6)])
    s.fill("hat", "around", "#c62f2f", 0, 1, 8, 3); s.fill("hat", "top", "#b82929"); s.fill("hat", "around", "#d84540", 0, 0, 8, 1); s.px("hat", "front", "#f3d9a4", [(1, 1), (4, 2), (6, 1)]); s.px("hat", "back", "#a32222", [(5, 3), (6, 3), (6, 4), (5, 5), (4, 3)]); s.px("hat", "right", "#f3d9a4", [(2, 2), (5, 1)]); s.px("hat", "left", "#f3d9a4", [(2, 1), (5, 2)])
    s.fill("body", "all", "#efe4cf"); s.fill("body", "front", skin, 3, 0, 5, 2); s.fill("body", "front", "#dccdb2", 4, 2, 5, 9); s.fill("body", "around", "#5b351d", 0, 9, 8, 11); s.px("body", "front", "#f0c14b", [(3, 9), (4, 9), (3, 10), (4, 10)]); s.fill("body", "around", "#27324f", 0, 11, 8, 12)
    s.fill("jacket", "front", "#243357", 0, 0, 2, 9); s.fill("jacket", "front", "#243357", 6, 0, 8, 9); s.fill("jacket", "back", "#243357", 0, 0, 8, 9); s.fill("jacket", "right", "#243357", 0, 0, 4, 9); s.fill("jacket", "left", "#243357", 0, 0, 4, 9); s.px("jacket", "front", "#e9b949", [(1, j) for j in range(9)] + [(6, j) for j in range(9)])
    for a in ("arm_r", "arm_l"): s.fill(a, "all", "#efe4cf"); s.fill(a, "around", skin, 0, 6, 4, 12); s.fill(a, "bottom", skin); s.fill(a, "around", "#2fa89a", 0, 8, 4, 10)
    for l_ in ("leg_r", "leg_l"): s.fill(l_, "all", "#2c3a5e"); s.fill(l_, "around", "#4b2d1a", 0, 8, 4, 12); s.fill(l_, "around", "#6a4226", 0, 8, 4, 9); s.fill(l_, "bottom", "#2f1c10")
    s.save("character1.png")
    # Character 2: long copper hair, plum-red waistcoat with gold trim, cream sleeves
    s = Skin(True); skin, hair, hl = "#f3c9a5", "#d9762b", "#e98f3e"
    s.fill("head", "all", skin); s.fill("head", "top", hair, n=8); s.fill("head", "back", hair, n=8); s.fill("head", "right", hair, 0, 0, 6, 8, 8); s.fill("head", "left", hair, 2, 0, 8, 8, 8); s.fill("head", "around", hair, 0, 0, 8, 2, 8)
    s.px("head", "front", hair, [(0, 2), (0, 3), (1, 2), (7, 2), (7, 3), (7, 4), (6, 2), (5, 2), (0, 4)]); s.px("head", "right", hair, [(6, 2), (7, 2), (6, 3)]); s.px("head", "left", hair, [(1, 2), (0, 2), (1, 3)]); eyes(s, "#2f7d5b"); s.px("head", "front", "#f0a48b", [(1, 6), (6, 6)])
    s.fill("hat", "top", hl, 0, 0, 8, 8, 8); s.fill("hat", "back", hl, 0, 0, 8, 8, 8); s.fill("hat", "right", hl, 0, 0, 4, 8, 8); s.fill("hat", "left", hl, 4, 0, 8, 8, 8); s.fill("hat", "front", hl, 0, 0, 8, 1, 8); s.px("hat", "front", hl, [(0, 1), (0, 2), (1, 1), (6, 1), (7, 1), (7, 2), (7, 3)])
    s.px("hat", "right", "#ffd24a", [(2, 2), (3, 2), (2, 3), (3, 3)]); s.px("hat", "right", "#fff3c0", [(2, 2)])
    s.fill("body", "all", "#f6ead6"); s.fill("body", "front", skin, 3, 0, 5, 1); s.fill("body", "around", "#8e1f3a", 0, 2, 8, 9); s.fill("body", "front", "#f6ead6", 3, 1, 5, 6); s.px("body", "front", "#f2c14e", [(2, j) for j in range(2, 8)] + [(5, j) for j in range(2, 8)] + [(3, 7), (4, 7)]); s.fill("body", "around", "#f2c14e", 0, 9, 8, 10); s.fill("body", "around", "#2a2230", 0, 10, 8, 12)
    s.fill("jacket", "back", hair, 1, 0, 7, 5, 8); s.px("jacket", "back", hair, [(2, 5), (3, 5), (5, 5), (4, 6), (3, 6)])
    for a in ("arm_r", "arm_l"): s.fill(a, "all", "#f6ead6"); s.fill(a, "around", "#8e1f3a", 0, 0, 4, 2); s.fill(a, "around", "#f2c14e", 0, 2, 4, 3); s.fill(a, "around", skin, 0, 8, 4, 12); s.fill(a, "bottom", skin); s.fill(a, "around", "#e4d3b8", 0, 7, 4, 8)
    for l_ in ("leg_r", "leg_l"): s.fill(l_, "all", "#2a2230"); s.fill(l_, "around", "#7a4a2a", 0, 7, 4, 12); s.fill(l_, "around", "#9a6238", 0, 7, 4, 8); s.fill(l_, "bottom", "#3b2414")
    s.save("character2.png")
sk = [Image.open(os.path.join(ROOT, "assets", "skins", f"character{i}.png")).convert("RGBA").resize((512, 512), 0) for i in (1, 2)]
pv = Image.new("RGBA", (1536, 512), (60, 70, 90, 255)); pv.alpha_composite(Image.fromarray(atlas, "RGBA").resize((512, 512), 0)); pv.alpha_composite(sk[0], (512, 0)); pv.alpha_composite(sk[1], (1024, 0)); pv.save(os.path.join(ROOT, "renders", "textures_preview.png"))
print("atlas tiles", len(names), "skins ok")
