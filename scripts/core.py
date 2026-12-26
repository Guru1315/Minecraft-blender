"""Shared building blocks: animation keys, block meshes, materials."""
import bpy, json, math, os
import numpy as np
from mathutils import Vector
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CFG = json.load(open(os.path.join(ROOT, "config.json"), encoding="utf-8"))
FPS, BEAT, FIRST = CFG["fps"], 60 / CFG["bpm"], CFG["first_beat"]
B = lambda n: FIRST + BEAT * n                       # time of beat n
fr = lambda t: int(round(t * FPS)) + 1               # frame shown at time t
lin = lambda h: tuple((lambda x: x / 12.92 if x <= .04045 else ((x + .055) / 1.055) ** 2.4)(int(h[i:i + 2], 16) / 255) for i in (1, 3, 5))

# ---------------------------------------------------------------- animation: collect keys, then write real f-curves once
class Anim:
    """Inside a shot (open/close) keys may run past the cut; close() trims them so every curve starts and ends cleanly on the shot's own frames."""
    def __init__(s): s.c = {}; s.tmp = None
    def key(s, owner, path, i=0, t=None, v=0., mode="BEZIER", frame=None):
        f = fr(t) if frame is None else frame; (s.c if s.tmp is None else s.tmp).setdefault((owner, path, i), {})[f] = (float(v), mode, False)
    def open(s, f0, f1): s.tmp, s.w = {}, (f0, f1)
    def close(s):
        f0, f1 = s.w
        def between(a, b, f): 
            (fa, (va, m, _)), (fb, (vb, _, _)) = a, b; u = (f - fa) / (fb - fa); return va if m == "CONSTANT" else va + (vb - va) * (u if m == "LINEAR" else u * u * (3 - 2 * u))
        for k, keys in s.tmp.items():
            ks = sorted(keys.items()); out = {f: v for f, v in ks if f0 <= f <= f1}
            for edge in (f0, f1):
                if edge in out: v = out[edge]
                else:
                    a = [q for q in ks if q[0] < edge]; b = [q for q in ks if q[0] > edge]; v = (between(a[-1], b[0], edge) if a and b else (a[-1] if a else b[0])[1][0], (a[-1] if a else b[0])[1][1], True)
                out[edge] = (v[0], "CONSTANT" if edge == f1 else v[1], True)
            s.c.setdefault(k, {}).update(out)
        s.tmp = None
    def vec(s, owner, path, t, v, mode="BEZIER", frame=None):
        for i, x in enumerate(v): s.key(owner, path, i, t, x, mode, frame)
    def write(s):
        bags = {}
        for (owner, path, i), keys in s.c.items():
            if owner not in bags:
                ad = owner.animation_data_create(); act = bpy.data.actions.new(owner.name + " action"); slot = act.slots.new(owner.id_type, owner.name)
                st = act.layers.new("Main").strips.new(type="KEYFRAME"); bags[owner] = st.channelbag(slot, ensure=True); ad.action = act; ad.action_slot = slot
            fc = bags[owner].fcurves.new(path, index=i); fs = sorted(keys); fc.keyframe_points.add(len(fs))
            for p, f in zip(fc.keyframe_points, fs):
                v, mode, edge = keys[f]; p.co = (f, v); p.interpolation = mode; p.handle_left_type = p.handle_right_type = "VECTOR" if edge else "AUTO_CLAMPED"
            fc.update()
        return sum(len(k) for k in s.c.values())
A = Anim()

def coll(name):
    c = bpy.data.collections.new(name); bpy.context.scene.collection.children.link(c); return c
def add(name, data, c, loc=(0, 0, 0), rot=(0, 0, 0), scale=1, parent=None):
    o = bpy.data.objects.new(name, data); o.location, o.rotation_euler = loc, rot; o.scale = (scale,) * 3 if isinstance(scale, (int, float)) else scale; o.parent = parent; c.objects.link(o); return o

# ---------------------------------------------------------------- materials
def haze_group():
    g = bpy.data.node_groups.new("Haze", "ShaderNodeTree"); n, l = g.nodes, g.links
    for d in ("INPUT", "OUTPUT"): g.interface.new_socket("Shader", in_out=d, socket_type="NodeSocketShader")
    gi, go, cd, em, mx = n.new("NodeGroupInput"), n.new("NodeGroupOutput"), n.new("ShaderNodeCameraData"), n.new("ShaderNodeEmission"), n.new("ShaderNodeMixShader")
    dens = n.new("ShaderNodeValue"); dens.name = "density"; col = n.new("ShaderNodeRGB"); col.name = "colour"
    def m(op, a, b=None):
        x = n.new("ShaderNodeMath"); x.operation = op
        for k, v in enumerate((a, b)):
            if v is None: continue
            if isinstance(v, (int, float)): x.inputs[k].default_value = v
            else: l.new(v, x.inputs[k])
        return x.outputs[0]
    f = m("SUBTRACT", 1, m("EXPONENT", m("MULTIPLY", m("POWER", m("MULTIPLY", cd.outputs["View Distance"], dens.outputs[0]), 1.5), -1)))
    l.new(col.outputs[0], em.inputs["Color"]); l.new(f, mx.inputs[0]); l.new(gi.outputs[0], mx.inputs[1]); l.new(em.outputs[0], mx.inputs[2]); l.new(mx.outputs[0], go.inputs[0]); return g
HAZE = None
def finish(mat, shader):
    global HAZE
    HAZE = HAZE or haze_group(); n, l = mat.node_tree.nodes, mat.node_tree.links
    h = n.new("ShaderNodeGroup"); h.node_tree = HAZE; l.new(shader, h.inputs[0]); l.new(h.outputs[0], n["Material Output"].inputs["Surface"])
def new_mat(name):
    m = bpy.data.materials.new(name)
    if not m.node_tree: m.use_nodes = True
    n = m.node_tree.nodes
    for x in list(n):
        if x.type == "BSDF_PRINCIPLED": n.remove(x)
    if "Material Output" not in n: n.new("ShaderNodeOutputMaterial").name = "Material Output"
    return m
def image(path):
    im = bpy.data.images.load(path, check_existing=True); return im
def textured(name, path, rough=1., cull=False):
    """Pixel texture x baked corner shade ('shade' red channel) with glow ('shade' green channel)."""
    m = new_mat(name); n, l = m.node_tree.nodes, m.node_tree.links
    tx = n.new("ShaderNodeTexImage"); tx.image = image(path); tx.interpolation = "Closest"
    at = n.new("ShaderNodeVertexColor"); at.layer_name = "shade"; sp = n.new("ShaderNodeSeparateColor"); l.new(at.outputs[0], sp.inputs[0])
    mu = n.new("ShaderNodeMix"); mu.data_type = "RGBA"; mu.blend_type = "MULTIPLY"; mu.inputs[0].default_value = 1; l.new(tx.outputs[0], mu.inputs[6]); l.new(sp.outputs[0], mu.inputs[7])
    bs = n.new("ShaderNodeBsdfPrincipled"); bs.inputs["Roughness"].default_value = rough; bs.inputs["Specular IOR Level"].default_value = .15
    l.new(mu.outputs[2], bs.inputs["Base Color"]); l.new(tx.outputs[0], bs.inputs["Emission Color"])
    gl = n.new("ShaderNodeMath"); gl.operation = "MULTIPLY"; gl.inputs[1].default_value = 10; l.new(sp.outputs[1], gl.inputs[0]); l.new(gl.outputs[0], bs.inputs["Emission Strength"])
    tr, mx, th = n.new("ShaderNodeBsdfTransparent"), n.new("ShaderNodeMixShader"), n.new("ShaderNodeMath"); th.operation = "GREATER_THAN"; th.inputs[1].default_value = .5
    l.new(tx.outputs[1], th.inputs[0]); l.new(th.outputs[0], mx.inputs[0]); l.new(tr.outputs[0], mx.inputs[1])
    hz = n.new("ShaderNodeGroup"); global HAZE; HAZE = HAZE or haze_group(); hz.node_tree = HAZE; l.new(bs.outputs[0], hz.inputs[0]); l.new(hz.outputs[0], mx.inputs[2]); l.new(mx.outputs[0], n["Material Output"].inputs["Surface"])
    m.surface_render_method = "DITHERED"; m.use_backface_culling = cull; return m
def water(name, deep, shine):
    m = new_mat(name); n, l = m.node_tree.nodes, m.node_tree.links
    bs = n.new("ShaderNodeBsdfPrincipled"); bs.inputs["Base Color"].default_value = (*lin(deep), 1); bs.inputs["Roughness"].default_value = .12; bs.inputs["Specular IOR Level"].default_value = shine
    ge = n.new("ShaderNodeNewGeometry"); mp = n.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (.35, .8, 1); l.new(ge.outputs["Position"], mp.inputs[0])
    ns = n.new("ShaderNodeTexNoise"); ns.noise_dimensions = "4D"; ns.inputs["Scale"].default_value = 1.6; ns.inputs["Detail"].default_value = 2; l.new(mp.outputs[0], ns.inputs["Vector"])
    A.key(m.node_tree, f'nodes["{ns.name}"].inputs[1].default_value', 0, 0, 0, "LINEAR"); A.key(m.node_tree, f'nodes["{ns.name}"].inputs[1].default_value', 0, 60, 34, "LINEAR")
    bp = n.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = .35; bp.inputs["Distance"].default_value = .5; l.new(ns.outputs[0], bp.inputs["Height"]); l.new(bp.outputs[0], bs.inputs["Normal"]); finish(m, bs.outputs[0]); return m

# ---------------------------------------------------------------- blocks
NAMES = json.load(open(os.path.join(ROOT, "assets", "textures", "blocks.json"))); TILE = {n: i for i, n in enumerate(NAMES)}
KIND = {}                                            # block name -> (top, side, bottom, glow 0..1)
for n in NAMES: KIND[n] = (n, n, n, 0)
KIND.update(grass=("grass_top", "grass_side", "dirt", 0), log=("log_top", "log", "log_top", 0), dark_log=("log_top", "dark_log", "log_top", 0), lantern=("lantern",) * 3 + (.3,), window=("window",) * 3 + (.18,),
            paper=("paper",) * 3 + (.24,), moon=("moon",) * 3 + (.13,), crystal=("crystal",) * 3 + (.11,), flame=("flame",) * 3 + (.9,), heart=("heart",) * 3 + (.09,), coin=("coin",) * 3 + (.07,), gold=("gold",) * 3 + (.02,), spark=("spark",) * 3 + (1.,), cloud=("cloud",) * 3 + (.012,))
ID = {n: i + 1 for i, n in enumerate(KIND)}; BYID = [None] + list(KIND)
DIRS = [((0, 0, 1), 0, ((0, 0, 1), (1, 0, 1), (1, 1, 1), (0, 1, 1))), ((0, 0, -1), 2, ((0, 1, 0), (1, 1, 0), (1, 0, 0), (0, 0, 0))), ((0, -1, 0), 1, ((0, 0, 0), (1, 0, 0), (1, 0, 1), (0, 0, 1))),
        ((0, 1, 0), 1, ((1, 1, 0), (0, 1, 0), (0, 1, 1), (1, 1, 1))), ((1, 0, 0), 1, ((1, 0, 0), (1, 1, 0), (1, 1, 1), (1, 0, 1))), ((-1, 0, 0), 1, ((0, 1, 0), (0, 0, 0), (0, 0, 1), (0, 1, 1)))]
class Blocks:
    """A numpy grid of blocks that becomes one mesh: hidden faces removed, corners shaded like smooth lighting."""
    def __init__(s, lo, hi): s.lo = np.array(lo); s.g = np.zeros(np.array(hi) - s.lo + 1, np.uint8); s.cross = []
    def ok(s, x, y, z): return all(0 <= v < n for v, n in zip((x - s.lo[0], y - s.lo[1], z - s.lo[2]), s.g.shape))
    def set(s, x, y, z, n):
        if s.ok(x, y, z): s.g[x - s.lo[0], y - s.lo[1], z - s.lo[2]] = ID[n] if n else 0
    def get(s, x, y, z): return BYID[s.g[x - s.lo[0], y - s.lo[1], z - s.lo[2]]] if s.ok(x, y, z) else None
    def box(s, a, b, n):
        a, b = np.minimum(a, b), np.maximum(a, b); i = np.clip(a - s.lo, 0, None); j = np.clip(b - s.lo + 1, 0, None); s.g[i[0]:j[0], i[1]:j[1], i[2]:j[2]] = ID[n] if n else 0
    def ball(s, c, r, n, squash=1., rough=0, rng=None, only_air=False):
        R = int(max(r) if isinstance(r, tuple) else r) + 1
        for x in range(-R, R + 1):
            for y in range(-R, R + 1):
                for z in range(-R, R + 1):
                    if x * x + y * y + (z / squash) ** 2 <= (r + (rng.uniform(-rough, rough) if rng else 0)) ** 2 and not (only_air and s.get(c[0] + x, c[1] + y, c[2] + z)): s.set(c[0] + x, c[1] + y, c[2] + z, n)
    def top(s, x, y):
        c = s.g[x - s.lo[0], y - s.lo[1]]; k = np.nonzero(c)[0]; return int(k[-1] + s.lo[2]) if len(k) else None
    def plant(s, x, y, n, z=None):
        if any(abs(q[0] - x) < .04 and abs(q[1] - y) < .04 and (z is None or q[2] == z) for q in s.cross): return      # two plants in one place render black
        s.cross.append((x, y, (s.top(int(x), int(y)) or 0) + 1 if z is None else z, n))
    def mesh(s, name, mat, unit=1., origin=(0, 0, 0)):
        g = np.pad(s.g, 1); solid = g > 0; rng = np.random.default_rng(1); V, UV, SH = [], [], []
        tone = 1 - rng.random(g.shape) * .09; glow = np.array([0] + [KIND[n][3] for n in KIND]); tiles = np.array([[0] * 3] + [[TILE[KIND[n][k]] for k in range(3)] for n in KIND])
        for d, k, cs in DIRS:
            nb = np.roll(solid, [-v for v in d], (0, 1, 2)); P = np.argwhere(solid & ~nb)
            if not len(P): continue
            ids = g[tuple(P.T)]; t = tiles[ids, k]; n = P + d; ax = [i for i in range(3) if d[i] == 0]; col = np.empty((len(P), 4, 4), np.float32); vs = np.empty((len(P), 4, 3), np.float32)
            for j, c in enumerate(cs):
                o1, o2 = np.zeros(3, int), np.zeros(3, int); o1[ax[0]] = 1 if c[ax[0]] else -1; o2[ax[1]] = 1 if c[ax[1]] else -1
                take = lambda q: solid[tuple(np.clip(q, 0, np.array(g.shape) - 1).T)]
                a, b, e = take(n + o1), take(n + o2), take(n + o1 + o2); ao = np.where(a & b, 3, a.astype(int) + b + e)
                sh = np.array([1, .8, .64, .5])[ao] * tone[tuple(P.T)]; gl = glow[ids]; col[:, j] = np.stack([np.where(gl > .1, 1, sh), gl, 0 * sh, 0 * sh + 1], 1); vs[:, j] = P - 1 + c + s.lo
            r, c_ = t // 16, t % 16; e = .02; uv = np.empty((len(P), 4, 2), np.float32)
            for j, (u, v) in enumerate(((e, e), (1 - e, e), (1 - e, 1 - e), (e, 1 - e))): uv[:, j] = np.stack([(c_ + u) / 16, 1 - (r + 1 - v) / 16], 1)
            V.append(vs); UV.append(uv); SH.append(col)
        for x, y, z, nme in s.cross:
            t = TILE[nme]; r, c_ = divmod(t, 16)
            for (x0, y0, x1, y1) in ((.1, .1, .9, .9), (.1, .9, .9, .1)):
                V.append(np.array([[[x + x0, y + y0, z], [x + x1, y + y1, z], [x + x1, y + y1, z + 1], [x + x0, y + y0, z + 1]]], np.float32)); UV.append(np.array([[[(c_ + u) / 16, 1 - (r + 1 - v) / 16] for u, v in ((.01, .01), (.99, .01), (.99, .99), (.01, .99))]], np.float32)); SH.append(np.full((1, 4, 4), (1, .015, 0, 1), np.float32))
        V, UV, SH = (np.concatenate(q) for q in (V, UV, SH)); V = V.reshape(-1, 3) * unit + np.array(origin); m = bpy.data.meshes.new(name); n = len(V) // 4
        m.vertices.add(n * 4); m.vertices.foreach_set("co", V.astype(np.float32).ravel()); m.loops.add(n * 4); m.loops.foreach_set("vertex_index", np.arange(n * 4)); m.polygons.add(n); m.polygons.foreach_set("loop_start", np.arange(n) * 4)
        m.uv_layers.new(name="UV").data.foreach_set("uv", UV.astype(np.float32).ravel()); m.color_attributes.new("shade", "FLOAT_COLOR", "CORNER").data.foreach_set("color", SH.ravel()); m.materials.append(mat); m.update(); m.validate(); return m
def hills(X, Y, seed=0, scale=.05, amp=4):
    r = np.random.default_rng(seed); z = 0
    for k in range(5): a = r.random() * 6.28; f = scale * 1.7 ** k; z = z + np.sin((X * math.cos(a) + Y * math.sin(a)) * f + r.random() * 6.28) * amp / 1.8 ** k * .6
    return z
