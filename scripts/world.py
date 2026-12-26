"""The film's locations. Each function returns the objects of one set, standing at its own origin."""
import bpy, math, random
import numpy as np
from core import A, Blocks, add, coll, hills, textured, water, ROOT, new_mat, lin, finish
import os
BLK = None
ORIGIN = dict(harbour=(0, 0, 0), deck=(0, 400, 0), cave=(400, 0, 0), lake=(800, 0, 0), meadow=(1200, 0, 0))
def mats():
    global BLK; BLK = textured("Blocks", os.path.join(ROOT, "assets", "textures", "blocks.png")); return BLK
def place(c, b, name, o, loc=(0, 0, 0), unit=1., rot=(0, 0, 0)): return add(name, b.mesh(name, BLK, unit), c, [a + q for a, q in zip(o, loc)], rot)
def sea(c, o, mat, z=.7, size=700):
    m = bpy.data.meshes.new("Water"); s = size / 2; m.from_pydata([(-s, -s, 0), (s, -s, 0), (s, s, 0), (-s, s, 0)], [], [(0, 1, 2, 3)]); m.materials.append(mat); return add("Water", m, c, (o[0], o[1], z))
def tree(b, x, y, z, r, leaf="leaves", trunk="log", h=5, size=2.6):
    b.box((x, y, z), (x, y, z + h), trunk); b.ball((x, y, z + h + 1), size, leaf, .8, .5, r, True)
def palm(b, x, y, z, lean=1):
    for k in range(7): b.set(x + (k // 3) * lean, y, z + k, "log")
    tx, tz = x + 2 * lean, z + 7
    for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1), (1, 1), (-1, -1), (1, -1), (-1, 1)):
        for k in range(1, 5): b.set(tx + dx * k, y + dy * k, tz - (k > 2) - (k > 3), "leaves")
    b.set(tx, y, tz, "leaves")
def pine(b, x, y, z, h=9):
    b.box((x, y, z), (x, y, z + h - 2), "dark_log")
    for k in range(2, h + 1):
        r = max(0, (h - k) // 2 - (k % 2) * (h - k > 2) + (h - k > 1))
        for i in range(-r, r + 1):
            for j in range(-r, r + 1):
                if abs(i) + abs(j) <= r + (r > 1): b.set(x + i, y + j, z + k, "pine")
def house(b, x, y, z, w=6, d=6, h=4, wall="white_planks", roof="roof_red", post="dark_log"):
    b.box((x, y, z), (x + w, y + d, z + h - 1), wall); b.box((x + 1, y + 1, z), (x + w - 1, y + d - 1, z + h - 1), None); b.box((x, y, z - 2), (x + w, y + d, z - 1), "cobble")
    for i, j in ((0, 0), (w, 0), (0, d), (w, d)): b.box((x + i, y + j, z), (x + i, y + j, z + h - 1), post)
    m = w // 2; b.box((x + m, y, z), (x + m, y, z + 1), "dark_planks")
    for wx in (x + 1 + (w > 6), x + w - 1 - (w > 6)): b.set(wx, y, z + 1, "window"); b.set(wx, y + d, z + 1, "window")
    b.set(x, y + d // 2, z + 1, "window"); b.set(x + w, y + d // 2, z + 1, "window")
    for k in range(m + 2):
        lo, hi = x - 1 + k, x + w + 1 - k
        if lo > hi: break
        b.box((lo, y - 1, z + h + k - 1), (lo, y + d + 1, z + h + k - 1), roof); b.box((hi, y - 1, z + h + k - 1), (hi, y + d + 1, z + h + k - 1), roof)
        if hi - lo > 1: b.box((lo + 1, y, z + h + k - 1), (hi - 1, y, z + h + k - 1), wall); b.box((lo + 1, y + d, z + h + k - 1), (hi - 1, y + d, z + h + k - 1), wall)
    b.set(x + m, y, z + h, "window")
_lamps = {}
def lamp(c, o, x, y, z, h=3):
    """A slim quarter-size lamp post."""
    if h not in _lamps:
        q = Blocks((-2, -2, 0), (2, 2, h * 4 + 6)); q.box((0, 0, 0), (0, 0, h * 4), "dark_log"); q.box((-1, -1, h * 4), (1, 1, h * 4), "dark_planks"); q.box((-1, -1, h * 4 + 1), (1, 1, h * 4 + 3), "lantern"); q.box((-1, -1, h * 4 + 4), (1, 1, h * 4 + 4), "dark_planks"); q.set(0, 0, h * 4 + 5, "dark_planks"); _lamps[h] = q.mesh(f"Lamp {h}", BLK, .22, (-.11, -.11, 0))
    return add("Lamp", _lamps[h], c, (o[0] + x + .5, o[1] + y + .5, o[2] + z))
_ship = None
def ship():
    global _ship
    if _ship: return _ship
    b = Blocks((-24, -9, -3), (28, 9, 38)); D = 5
    wid = lambda x: 5.2 * (1 - (max(0, x - 2) / 21) ** 2.2) if x > 2 else 5.2 - max(0, -x - 12) * .12
    for x in range(-19, 22):
        w0 = wid(x); lift = max(0, (x - 13) // 3) + (2 if x < -11 else 0)
        for z in range(-2, D + lift + 1):
            w = w0 * (.62 + .38 * min(1, (z + 2) / 6)); w = int(round(w))
            if w0 <= .3: continue
            n = "gold" if z == D - 1 else "red_planks" if z == D - 2 else "planks" if z % 3 == 0 else "dark_planks"
            if x in (-19, 21): b.box((x, -w, z), (x, w, z), n)
            else: b.set(x, -w, z, n); b.set(x, w, z, n)
        w = int(round(w0)); b.box((x, -w + 1, D + lift - 1), (x, w - 1, D + lift - 1), "planks")
        for y in (-w, w): b.set(x, y, D + lift, "dark_planks" if x % 3 else "dark_log"); b.set(x, y, D + lift + 1, "dark_log") if x % 3 == 0 else None
    for y in (-4, 4):
        for x in (-8, -4, 0, 4, 8): b.set(x, int(math.copysign(5, y)), 2, "black_wool")
    b.box((-12, -4, D), (-12, 4, D + 1), "dark_planks"); b.box((-12, -1, D), (-12, 0, D + 1), "red_planks"); b.set(-12, -3, D + 1, "window"); b.set(-12, 3, D + 1, "window")
    for k in range(9): b.set(21 + k // 2 if 21 + k // 2 < 28 else 27, 0, D + 3 + k // 3, "dark_log")
    for mx, h in ((-8, 26), (1, 31), (10, 25)):
        b.box((mx, 0, 0), (mx, 0, h), "dark_log")
        for z0, z1, half in ((D + 5, D + 13, 8), (D + 15, D + 21, 6)):
            if z1 > h: continue
            b.box((mx, -half, z1 + 1), (mx, half, z1 + 1), "dark_log")
            for z in range(z0, z1 + 1):
                for y in range(-half + 1, half):
                    u = (z - z0) / (z1 - z0); bulge = int(round(1 + 2.2 * math.sin(math.pi * u) * (1 - (y / half) ** 2)))
                    hx, hz = y, z - (z0 + z1) / 2; e = abs(hx); heart = z0 == D + 5 and mx == 1 and ((e in (1, 2) and -1 <= hz <= 2) or (e <= 3 and 0 <= hz <= 1) or (e == 0 and -2 <= hz <= 1) or (e == 1 and hz == -2) or (e == 0 and hz == -3))
                    b.set(mx + bulge, y, z, "red_wool" if heart else "white_wool" if (abs(y) // 3 + (z - z0) // 4) % 2 or mx == 1 else "black_wool")
        for k in range(4): b.box((mx - 1 - k, 0, h - 1 + (k == 3)), (mx - 1 - k, 0, h), "red_wool")
        b.box((mx - 1, -1, h - 6), (mx + 1, 1, h - 6), "planks")
    for x, y in ((-10, -5), (-10, 5), (12, -4), (12, 4)): b.set(x, y, D + 2, "lantern")
    for x, y in ((6, 3), (7, 3), (6, 2), (-11, 2), (-11, 3)): b.set(x, y, D, "chest" if x != 7 else "hay")
    _ship = b.mesh("Galleon", BLK); return _ship
_cl = None
def clouds(c, o, z=46, seed=3, y=60, rows=1.):
    global _cl
    if not _cl:
        b, r = Blocks((-40, -40, 0), (40, 40, 1)), random.Random(5)
        for _ in range(60):
            x, yy = r.randint(-38, 38), r.randint(-38, 38)
            for _ in range(r.randint(2, 5)): w, d = r.randint(1, 4), r.randint(1, 2); i, j = x + r.randint(-3, 3), yy + r.randint(-2, 2); b.box((i, j, 0), (i + w, j + d, r.randint(0, 1)), "cloud")
        _cl = b.mesh("Clouds", BLK, 5.)
    q = add("Clouds", _cl, c, (o[0], o[1] + y, z)); A.key(q, "location", 0, 0, o[0] - 6, "LINEAR"); A.key(q, "location", 0, 60, o[0] + 26, "LINEAR"); return q

def harbour():
    o, c, r = ORIGIN["harbour"], coll("Harbour"), random.Random(2); b = Blocks((-60, -40, -6), (60, 18, 22))
    X, Y = np.meshgrid(np.arange(-60, 61), np.arange(-40, 19), indexing="ij"); N = hills(X, Y, 3, .09, 1.6)
    top = np.where(Y > -2, -np.clip((Y + 2) * .35, 0, 5), np.clip((-Y - 8) * .2 + N * np.clip((-Y - 8) / 8, 0, 1), 0, 9)).round().astype(int)
    for i in range(121):
        for j in range(59):
            z = top[i, j]; g = Y[i, j] < -21 + N[i, j]; b.g[i, j, : z + 7] = 0; b.box((X[i, j], Y[i, j], -6), (X[i, j], Y[i, j], z), "sand")
            if g: b.set(X[i, j], Y[i, j], z, "grass"); b.set(X[i, j], Y[i, j], z - 1, "dirt")
    b.box((4, -7, 1), (6, 14, 1), "planks")
    for y in range(-6, 15, 5):
        for x in (3, 7): b.box((x, y, -5), (x, y, 1), "log")
    for y in (-6, 4, 14): lamp(c, o, 3, y, 2, 2)
    lamp(c, o, 7, 9, 2, 2); lamp(c, o, 7, 14, 2, 2)
    for x, y, l in ((-9, -10, 1), (-17, -13, -1), (25, -10, 1), (3, -26, -1), (-28, -11, 1), (30, -12, 1), (0, -17, 1)): palm(b, x, y, b.top(x, y) + 1, l)
    for x, y in ((9, -8), (10, -8), (9, -9), (1, -9), (-22, -7)): b.set(x, y, b.top(x, y) + 1, "chest")
    b.set(9, -8, b.top(9, -8) + 1, "hay")
    for _ in range(60): 
        x, y = r.randint(-58, 58), r.randint(-39, -22); b.plant(x, y, r.choice(["tall_grass", "poppy", "daisy", "tulip"]))
    for x, y, s in ((-13, 2, 2.2), (26, 1, 2.8), (-34, 3, 3.4)): b.ball((x, y, 0), s, "cobble", .8, .6, r)
    place(c, b, "Shore", o); add("Galleon at anchor", ship(), c, (o[0] - 9, o[1] + 34, -.4), (0, 0, math.radians(-38))); clouds(c, o); return c
def deck():
    o, c = ORIGIN["deck"], coll("Ship deck"); add("Galleon deck", ship(), c, (o[0], o[1], -.4)); clouds(c, o, 52); return c
def cave():
    o, c, r = ORIGIN["cave"], coll("Crystal cave"), random.Random(9); b = Blocks((-18, -8, -4), (18, 68, 20)); b.box((-18, -8, -4), (18, 68, 20), "dark_stone"); n = np.random.default_rng(3)
    X, Y, Z = np.meshgrid(np.arange(-18, 19), np.arange(-8, 69), np.arange(-4, 21), indexing="ij"); wob = hills(X + Z * 2, Y * 2 + Z, 5, .22, 1.1); 
    tun = (np.abs((X + .0) / (4.6 + wob * .7)) ** 2.4 + np.abs(Z / (6.2 + wob)) ** 2.4 < 1) & (Y < 46) & (Z >= 0); cham = ((X / (13 + wob)) ** 2 + ((Y - 51) / (13 + wob)) ** 2 + (Z / (13 + wob)) ** 2 < 1) & (Z >= 0)
    air = tun | cham; b.g[air] = 0; solid = b.g > 0
    near = solid & (np.roll(air, 1, 0) | np.roll(air, -1, 0) | np.roll(air, 1, 2) | np.roll(air, -1, 1) | np.roll(air, 1, 1)); from core import ID
    q = n.random(b.g.shape); b.g[near & (q < .10)] = ID["cobble"]; b.g[near & (q > .955)] = ID["crystal"]; floor = solid & np.roll(air, -1, 2) & (Z < 1); b.g[floor] = np.where(n.random(floor.sum()) < .4, ID["mossy"], ID["stone"])
    for y in range(3, 45, 7):
        x = 2 * (1 if y % 2 else -1); zs = [z for z in range(3, 12) if b.get(x, y, z)]
        if zs: b.set(x, y, zs[0], "lantern")
    for _ in range(26):                                                              # crystal spikes on the chamber edge and tunnel floor
        a = r.uniform(0, 6.28); R_ = r.uniform(9, 11.5); x, y = int(R_ * math.cos(a)), int(51 + R_ * math.sin(a))
        if y > 41: b.box((x, y, 0), (x, y, r.randint(0, 3)), "crystal")
    for y in range(2, 40, 5): b.set(r.choice((-4, 4)), y, 0, "crystal"); b.plant(r.choice((-3, 3)), y + 2, "web", 0); b.plant(r.choice((-4, 3)), y + 1, "web", 3)
    for cx, cy, h in ((-6, 55, 4), (6, 56, 5), (-7, 48, 2), (7.5, 49, 3), (0, 59, 5), (-3, 58, 3), (4, 60, 3)):
        for x in range(-h - 1, h + 2):
            for y in range(-h - 1, h + 2):
                z = int(h - math.hypot(x, y) + r.random() * .8)
                if z > 0 and not (b.get(int(cx) + x, cy + y, 0)): b.box((int(cx) + x, cy + y, 0), (int(cx) + x, cy + y, z - 1), "gold" if r.random() < .75 else "coin")
    b.box((-2, 50, 0), (1, 52, 0), "stone_brick"); place(c, b, "Cave", o)
    ch = Blocks((0, 0, 0), (13, 8, 6)); ch.box((0, 0, 0), (13, 8, 6), "chest"); ch.box((1, 1, 3), (12, 7, 6), None); ch.box((1, 1, 3), (12, 7, 4), "coin"); ch.box((0, 0, 0), (0, 0, 6), "gold"); ch.box((13, 0, 0), (13, 0, 6), "gold"); place(c, ch, "Chest", o, (-.875, 50.6, 1), .125)
    li = Blocks((0, -8, 0), (13, 0, 3)); li.box((0, -8, 0), (13, 0, 3), "chest"); li.box((1, -7, 0), (12, -1, 1), None); li.box((6, -8, 0), (7, -8, 2), "gold"); lid = place(c, li, "Chest lid", o, (-.875, 51.6, 1.875), .125); c["lid"] = lid.name; return c
def lake(moon_dir):
    o, c, r = ORIGIN["lake"], coll("Lantern lake"), random.Random(6); b = Blocks((-56, -46, -4), (56, 60, 32)); N = hills(*np.meshgrid(np.arange(-56, 57), np.arange(-46, 61), indexing="ij"), 8, .08, 2.2)
    for i in range(113):
        for j in range(107):
            x, y = i - 56, j - 46; d = math.hypot(x * .8, y) - 23 - N[i, j]
            z = int(min(7, d * .28)) if d > 0 else -3
            if d > -1: b.box((x, y, -4), (x, y, z), "dirt"); b.set(x, y, z, "grass" if z > 0 else "sand")
    for hx, hy, ro, wa in ((-14, 27, "roof_blue", "white_planks"), (-3, 30, "roof_red", "planks"), (8, 27, "roof_blue", "stone_brick"), (19, 25, "roof_red", "white_planks"), (-26, 23, "roof_red", "planks"), (2, 41, "roof_blue", "white_planks"), (-14, 40, "roof_red", "brick")):
        z = max(1, b.top(hx + 3, hy) or 1); b.box((hx - 1, hy - 1, 0), (hx + 7, hy + 7, z), "grass"); b.box((hx - 1, hy - 1, z + 1), (hx + 7, hy + 7, z + 10), None); house(b, hx, hy, z + 1, 6, 6, 4, wa, ro)
    for _ in range(150):
        x, y = r.randint(-52, 52), r.randint(-42, 56); d = math.hypot(x * .8, y)
        if d > 29 and (b.top(x, y) or 0) > 0 and b.get(x, y, b.top(x, y)) == "grass" and not (abs(x - 1) < 30 and 21 < y < 46): pine(b, x, y, b.top(x, y) + 1, r.randint(8, 14))
    for a in range(0, 360, 14):
        x, y = int(25.5 / .8 * math.cos(math.radians(a))), int(25.5 * math.sin(math.radians(a)))
        if b.top(x, y) is not None and b.get(x, y, b.top(x, y)) in ("sand", "grass"): lamp(c, o, x, y, max(1, b.top(x, y) + 1), 1)
    place(c, b, "Lake shore", o)
    p = Blocks((-8, -4, 0), (8, 4, 4))
    for x in range(-8, 9):
        w = 4 if abs(x) < 6 else 3 if abs(x) < 8 else 2; p.box((x, -w, 0), (x, w, 0), "planks")
        for z in range(1, 3 + (abs(x) > 6)): p.set(x, -w, z, "planks"); p.set(x, w, z, "planks")
    for x in (-8, 8): p.box((x, -2, 0), (x, 2, 3), "log")
    p.box((-4, -3, 2), (-3, 3, 2), "dark_planks"); p.box((3, -3, 2), (4, 3, 2), "dark_planks"); bt = place(c, p, "Boat", o, (-.1, -.1, .55), .25); c["boat"] = bt.name
    m = Blocks((-14, -2, -14), (14, 2, 14))
    for x in range(-14, 15):
        for z in range(-14, 15):
            if x * x + z * z < 170 and (x - 6) ** 2 + (z - 3) ** 2 > 125: m.box((x, -1, z), (x, 1, z), "moon")
    mo = place(c, m, "Crescent moon", o, [v for v in moon_dir], 1.15); lg = Blocks((0, 0, 0), (2, 2, 3)); lg.box((0, 0, 0), (2, 2, 3), "paper"); me = lg.mesh("Sky lantern", BLK, .22, (-.33, -.33, 0))
    for i in range(110):
        x, y, z = r.uniform(-38, 38), r.uniform(-4, 58), r.uniform(1, 30); v = r.uniform(.25, .6); q = add("Sky lantern", me, c, rot=(0, 0, r.random() * 3), scale=r.uniform(.8, 1.7)); z0 = z - v * 17
        if abs(x) < 5 and y < 6: x += 9 * (1 if x > 0 else -1)
        for t in (17, 27): A.vec(q, "location", t, (o[0] + x + (t - 17) * .12, o[1] + y, z + v * (t - 17) * 1.6), "LINEAR")
    fl = Blocks((0, 0, 0), (1, 1, 1)); fl.box((0, 0, 0), (1, 1, 1), "lantern"); fm = fl.mesh("Water lantern", BLK, .22, (-.22, -.22, 0)); pad = Blocks((0, 0, 0), (3, 3, 0)); pad.box((0, 0, 0), (3, 3, 0), "leaves"); pad.box((1, 1, 0), (2, 2, 0), "blossom"); pm = pad.mesh("Lily", BLK, .25, (-.5, -.5, 0))
    for i in range(46):
        a, d = r.uniform(0, 6.28), r.uniform(3.4, 20); add("Water lantern" if i % 2 else "Lily", fm if i % 2 else pm, c, (o[0] + d * math.cos(a) * 1.1, o[1] + d * math.sin(a), .68 if i % 2 else .5), (0, 0, r.random() * 3))
    return c
def ground_m(x, y): return MH(x, y) + 1.
MH = None
def meadow():
    global MH
    o, c, r = ORIGIN["meadow"], coll("Blossom village"), random.Random(12); lo, hi = (-64, -34, -6), (64, 78, 40); b = Blocks(lo, hi); X, Y = np.meshgrid(np.arange(-64, 65), np.arange(-34, 79), indexing="ij"); N = hills(X, Y, 21, .045, 5) + 1.5
    s = lambda a, q, v: np.clip((v - a) / (q - a), 0, 1) ** 2 * (3 - 2 * np.clip((v - a) / (q - a), 0, 1))
    k = np.minimum(np.where(Y > 0, s(3, 13, np.abs(Y)), s(9, 19, np.abs(Y))), s(3, 11, np.where(Y > 0, np.abs(X), 99))); k = np.minimum(k, s(12, 22, np.hypot(X, Y - 27))); H = N * k; h2 = s(17, 5, np.hypot(X + 38, Y - 14)); H = H * (1 - h2) + 9 * h2; H = H + np.clip(Y - 50, 0, 30) * .35 * k; H = H.round().astype(int)
    MH = lambda x, y: int(H[int(math.floor(x)) + 64, int(math.floor(y)) + 34])
    for i in range(129):
        for j in range(113):
            x, y, z = i - 64, j - 34, H[i, j]; b.box((x, y, max(-6, z - 5)), (x, y, z), "dirt"); b.set(x, y, z, "grass")
            if abs(y + .5) < 1.6 or (abs(x + .5) < 1.6 and 0 < y < 20): b.set(x, y, z, "path") if r.random() < .9 else None
            if math.hypot(x, y - 27) < 8.4: b.set(x, y, z, "stone_brick" if (x + y) % 5 else "cobble")
    for hx, hy, ro, wa in ((-19, 22, "roof_red", "white_planks"), (-17, 34, "roof_blue", "planks"), (-4, 38, "roof_red", "brick"), (10, 35, "roof_blue", "white_planks"), (13, 21, "roof_red", "planks"), (-30, 32, "roof_blue", "white_planks")):
        z = MH(hx + 3, hy + 3); b.box((hx - 1, hy - 1, z - 3), (hx + 7, hy + 7, z), "grass"); b.box((hx - 1, hy - 1, z + 1), (hx + 7, hy + 7, z + 12), None); house(b, hx, hy, z + 1, 6, 6, 4, wa, ro)
    wx, wy = 27, 33; wz = MH(wx, wy)
    for z in range(0, 15):
        w = 4 - z // 5; b.box((wx - w, wy - w, wz + z), (wx + w, wy + w, wz + z), "white_planks" if z > 4 else "cobble")
    for kk in range(4): b.box((wx - 3 + kk, wy - 3 + kk, wz + 15 + kk), (wx + 3 - kk, wy + 3 - kk, wz + 15 + kk), "roof_red")
    b.set(wx, wy - 3, wz + 7, "window"); b.box((wx, wy - 4, wz), (wx, wy - 4, wz + 1), "dark_planks")
    for x, y in ((-8, 20), (7, 20), (-8, 32), (7, 32), (-3, 14), (2, 10), (-3, 5)): lamp(c, o, x, y, MH(x, y) + 1, 3)
    st = Blocks((0, 0, -4), (62, 0, 26)); fl_ = lambda u: 14 - 34 * u * (1 - u)
    for i in range(63):
        z = int(fl_(i / 62)); st.set(i, 0, z, "dark_log")
        if i % 6 == 3: st.set(i, 0, z - 1, "lantern"); st.set(i, 0, z - 2, "lantern")
        elif i % 3 == 1: st.set(i, 0, z - 1, "blossom")
    gm = st.mesh("Garland", BLK, .25)
    add("Garland", gm, c, (o[0] - 7.4, o[1] + 32.5, 1.6))
    for y in (32.5,):
        for x in (-7.5, 8.1): pp = Blocks((0, 0, 0), (0, 0, 27)); pp.box((0, 0, 0), (0, 0, 22 if y > 30 else 27), "dark_log"); place(c, pp, "Garland pole", o, (x - .1, y, 1), .25)
    spots = [(-43, 16, 6, 2.9)]
    for _ in range(400):
        x, y = r.randint(-60, 60), r.randint(-30, 74)
        if abs(y) > 6 and not (abs(x) < 6 and 0 < y < 22) and not (-34 < x < 34 and 17 < y < 44) and math.hypot(x + 38, y - 14) > 8 and not (-56 < x < -27 and 14 < y < 66) and not (-46 < x < -20 and -16 < y < 13) and all(math.hypot(x - q[0], y - q[1]) > 7 for q in spots) and (y > 6 or r.random() < .45): spots.append((x, y, r.randint(4, 6), r.uniform(2.2, 3.4)))
    for i, (x, y, h, sz) in enumerate(spots[:62]): tree(b, x, y, MH(x, y) + 1, r, "blossom" if i % 5 < 3 or i == 0 else "leaves", "log", h, sz)
    for _ in range(1500):
        x, y = r.randint(-62, 62), r.randint(-28, 60)
        if b.top(x, y) == MH(x, y) and b.get(x, y, MH(x, y)) == "grass" and abs(y + .5) > 1.6: b.plant(x, y, r.choice(["tall_grass"] * 4 + ["poppy", "daisy", "tulip", "cornflower"]))
    place(c, b, "Village", o); bl = Blocks((-9, 0, -9), (9, 0, 9)); bl.box((-9, 0, 0), (9, 0, 0), "dark_log"); bl.box((0, 0, -9), (0, 0, 9), "dark_log")
    for a in range(2, 10): bl.box((a, 0, 1), (a, 0, 2), "white_wool"); bl.box((-a, 0, -2), (-a, 0, -1), "white_wool"); bl.box((-2, 0, a), (-1, 0, a), "white_wool"); bl.box((1, 0, -a), (2, 0, -a), "white_wool")
    q = add("Windmill sails", bl.mesh("Sails", BLK, 1, (-.5, 0, -.5)), c, (o[0] + wx + .5, o[1] + wy - 4.4, wz + 12)); A.key(q, "rotation_euler", 1, 33, 0, "LINEAR"); A.key(q, "rotation_euler", 1, 61, 16, "LINEAR"); clouds(c, o, 58, y=30); return c
