"""Builds the whole film and saves scenes/music_video.blend.
Run: blender --background --factory-startup --python scripts/build_scene.py            (add  -- vertical  for a 1080x1920 version)"""
import bpy, json, math, os, random, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
T0 = time.time(); bpy.ops.wm.read_factory_settings(use_empty=True)
import numpy as np
from mathutils import Vector
import core, world, hero
from core import A, B, BEAT, CFG, FPS, ROOT, Blocks, add, coll, fr, lin
info = json.load(open(os.path.join(ROOT, "scenes", "audio_analysis.json"))); LAST = math.ceil(info["duration"] * FPS); END = LAST / FPS; R = math.radians; pi = math.pi
sc = bpy.context.scene; sc.frame_start, sc.frame_end, sc.render.fps = 1, LAST, FPS; SHAPE = sys.argv[sys.argv.index("--") + 1] if "--" in sys.argv else CFG["format"]; F = CFG["formats"][SHAPE]; sc.render.resolution_x, sc.render.resolution_y = F["width"], F["height"]
world.mats(); MOON = (-17, 88, 40)
SETS = dict(harbour=world.harbour(), deck=world.deck(), cave=world.cave(), lake=world.lake(MOON), meadow=world.meadow()); O = {k: Vector(v) for k, v in world.ORIGIN.items()}
sea_c = coll("Sea"); w_sun = core.water("Sunset sea", "#123a52", .9); w_night = core.water("Night water", "#07142e", .9)
for k in ("harbour", "deck"): world.sea(SETS[k], O[k], w_sun)
world.sea(SETS["lake"], O["lake"], w_night); print("SETS", round(time.time() - T0, 1), "s", sum(len(o.data.polygons) for c in SETS.values() for o in c.objects if o.type == "MESH"), "faces")
people = coll("Heroes"); a = hero.Hero("hero_a", people, "#b9794f", "#33231a"); b = hero.Hero("hero_b", people, "#f3c9a5", "#b45f20")

# ---------------------------------------------------------------- sky, sun and lights
W = bpy.data.worlds.new("Sky"); sc.world = W; W.use_nodes = True; nt = W.node_tree; n, l = nt.nodes, nt.links; bg = next(x for x in n if x.type == "BACKGROUND")
def val(name, rgb=False): x = n.new("ShaderNodeRGB" if rgb else "ShaderNodeValue"); x.name = name; return x.outputs[0]
def ma(op, x, y=None):
    q = n.new("ShaderNodeMath"); q.operation = op
    for i, v in enumerate((x, y)):
        if v is not None: 
            if isinstance(v, (int, float)): q.inputs[i].default_value = v
            else: l.new(v, q.inputs[i])
    return q.outputs[0]
def mix(f, x, y, mode="MIX"):
    q = n.new("ShaderNodeMix"); q.data_type, q.blend_type = "RGBA", mode
    for i, v in ((0, f), (6, x), (7, y)):
        if isinstance(v, (int, float)): q.inputs[i].default_value = v
        else: l.new(v, q.inputs[i])
    return q.outputs[2]
tc = n.new("ShaderNodeTexCoord"); sp = n.new("ShaderNodeSeparateXYZ"); l.new(tc.outputs["Generated"], sp.inputs[0]); up = ma("POWER", ma("MAXIMUM", ma("MULTIPLY", sp.outputs[2], 1.7), 0), .72)
cx, cy, cz = val("sun x"), val("sun y"), val("sun z"); cb = n.new("ShaderNodeCombineXYZ"); [l.new(v, cb.inputs[i]) for i, v in enumerate((cx, cy, cz))]; dot = n.new("ShaderNodeVectorMath"); dot.operation = "DOT_PRODUCT"; l.new(tc.outputs["Generated"], dot.inputs[0]); l.new(cb.outputs[0], dot.inputs[1])
halo = ma("MULTIPLY", ma("POWER", ma("MAXIMUM", dot.outputs["Value"], 0), 9), val("halo")); sky = mix(ma("MINIMUM", up, 1), val("horizon", True), val("zenith", True)); sky = mix(halo, sky, val("halo colour", True))
vo = n.new("ShaderNodeTexVoronoi"); vo.inputs["Scale"].default_value = 90; l.new(tc.outputs["Generated"], vo.inputs["Vector"]); star = ma("MULTIPLY", ma("LESS_THAN", vo.outputs["Distance"], .055), ma("MULTIPLY", val("stars"), ma("MINIMUM", ma("MAXIMUM", ma("MULTIPLY", sp.outputs[2], 5), 0), 1)))
em = n.new("ShaderNodeCombineColor"); [l.new(star, em.inputs[i]) for i in range(3)]; l.new(mix(1., sky, em.outputs[0], "ADD"), bg.inputs[0]); l.new(val("strength"), bg.inputs[1])
LC = coll("Lights"); sun_d = bpy.data.lights.new("Sun", "SUN"); sun_d.angle = .02; sun = add("Sun", sun_d, LC); fill_d = bpy.data.lights.new("Sky fill", "SUN"); fill_d.use_shadow = False; fill = add("Sky fill", fill_d, LC, rot=(R(35), 0, R(20)))
q = Blocks((0, 0, 0), (0, 0, 0)); q.set(0, 0, 0, "spark"); disc_m = hero.flat("Sun square", "#fff1c9", 9); disc_m.node_tree.links.new(next(x for x in disc_m.node_tree.nodes if x.type == "BSDF_PRINCIPLED").outputs[0], disc_m.node_tree.nodes["Material Output"].inputs["Surface"]); disc = add("Sun square", hero.cube("Sun square", (1, .05, 1), disc_m), LC)
PT = []
for i in range(4): d = bpy.data.lights.new(f"Glow {i + 1}", "POINT"); d.shadow_soft_size = .3; d.use_shadow = i == 0; PT.append(add(d.name, d, LC))
#            sun elevation, azimuth (0 = +y, 90 = +x), colour, energy | horizon, zenith, strength | haze density | halo colour, amount | stars | fill colour, energy | disc size
LOOK = dict(sunset=((9, -28), "#ffa25a", 4.2, "#ff9c58", "#2f62ad", 1., .0042, "#ffd08a", .85, 0, "#b9a5d6", .9, 34), front=((24, 150), "#ffc18c", 4.0, "#ffa365", "#3568b0", .95, .0042, "#ffcf92", .5, 0, "#b9b0dc", .8, 0),
            deck=((18, 150), "#ffbc84", 3.9, "#ff9c5c", "#3060ac", .95, .0035, "#ffcf92", .6, 0, "#bcaedc", .8, 0), cave=((60, 0), "#5f7fd0", .25, "#22326b", "#101a44", .9, .014, "#33509a", .3, 0, "#8a9cf0", 2.1, 0),
            night=((38, -20), "#9db8ff", 1.5, "#27478f", "#0a1538", .85, .0052, "#5b7fd0", .55, 1.6, "#6d8be0", .55, 0), day=((46, 215), "#fff0d2", 4.6, "#c4e4fb", "#3c8ce0", 1.05, .0036, "#ffffff", .15, 0, "#cfe2ff", .9, 0),
            gold=((22, 205), "#ffc98a", 5., "#ffd9ae", "#5a93d6", 1., .0045, "#ffe3b0", .4, 0, "#cbbfe6", .9, 0), dusk=((6, -12), "#ff9a5c", 3.4, "#ff9f78", "#3a4f9e", .95, .0048, "#ffc27a", .9, .25, "#a99be0", .9, 38), late=((8, -30), "#ffa880", 1.2, "#8c4f86", "#101a52", .85, .0036, "#ff9a70", .75, 1.3, "#9aa0ee", .85, 0))
def light(name, f, o, pts):
    (el, az), scol, sen, hor, zen, st, dens, hc, ha, stars, fc, fe, ds = LOOK[name]; e, z = R(el), R(az); d = Vector((math.sin(z) * math.cos(e), math.cos(z) * math.cos(e), math.sin(e))); k = lambda ow, p, v, i=0: A.key(ow, p, i, frame=f, v=v, mode="CONSTANT")
    node = lambda nm, v: k(nt, f'nodes["{nm}"].outputs[0].default_value', v); rgb = lambda t, nm, h, m=1: [k(t, f'nodes["{nm}"].outputs[0].default_value', c * m if i < 3 else 1, i) for i, c in enumerate((*lin(h), 1))]
    [node(nm, v) for nm, v in (("sun x", d.x), ("sun y", d.y), ("sun z", d.z), ("halo", ha), ("stars", stars), ("strength", st))]; rgb(nt, "horizon", hor); rgb(nt, "zenith", zen); rgb(nt, "halo colour", hc); rgb(core.HAZE, "colour", hor, st * .95); k(core.HAZE, 'nodes["density"].outputs[0].default_value', dens)
    for i, v in enumerate(d.to_track_quat("Z", "Y").to_euler()): k(sun, "rotation_euler", v, i); k(disc, "rotation_euler", v if i == 2 else 0, i)
    [k(sun_d, "color", v, i) for i, v in enumerate(lin(scol))]; k(sun_d, "energy", sen); [k(fill_d, "color", v, i) for i, v in enumerate(lin(fc))]; k(fill_d, "energy", fe); [k(disc, "location", v, i) for i, v in enumerate(o + d * 420)]; [k(disc, "scale", max(ds, .001), i) for i in range(3)]
    for i, p in enumerate(PT):
        if i < len(pts): (pos, h, en) = pts[i]; [k(p, "location", v, j) for j, v in enumerate(o + Vector(pos))]; [k(p.data, "color", v, j) for j, v in enumerate(lin(h))]; k(p.data, "energy", en)
        else: k(p.data, "energy", 0)

# ---------------------------------------------------------------- shots
CAM = coll("Cameras"); SHOTS = []; HIDE = [o for c in SETS.values() for o in c.objects]
class shot:
    def __init__(s, name, b0, b1, place, look, cams, lens=30, pts=(), cut="cut"): s.__dict__.update(name=name, b0=b0, b1=b1, place=place, look=look, cams=cams, lens=lens, pts=pts, cut=cut)
    def __enter__(s):
        s.f0 = 1 if s.b0 < 0 else fr(B(s.b0)); s.f1 = LAST if s.b1 is None else fr(B(s.b1)) - 1; s.o = O[s.place]; t = lambda x: 0 if x is None or B(x) < 0 else min(END, B(x)); light(s.look, s.f0, s.o, s.pts)
        for k, c in SETS.items():
            for ob in c.objects: A.key(ob, "hide_render", frame=s.f0, v=k != s.place, mode="CONSTANT")
        cam = bpy.data.cameras.new(s.name); cam.lens, cam.sensor_fit, cam.clip_end = s.lens * F["lens_scale"], "HORIZONTAL", 900; cam.clip_start = .05; c = add("Cam " + s.name, cam, CAM); e = add("Aim " + s.name, None, CAM); tr = c.constraints.new("TRACK_TO"); tr.target, tr.track_axis, tr.up_axis = e, "TRACK_NEGATIVE_Z", "UP_Y"
        mode = "LINEAR" if len(s.cams) == 2 else "BEZIER"
        for i, (bt, pos, aim) in enumerate(s.cams):
            f = s.f0 if i == 0 else s.f1 if i == len(s.cams) - 1 else fr(B(bt)); A.vec(c, "location", None, s.o + Vector(pos), mode, f); A.vec(e, "location", None, s.o + Vector(aim), mode, f)
        m = sc.timeline_markers.new(s.name, frame=s.f0); m.camera = c; SHOTS.append(dict(name=s.name, first=s.f0, last=s.f1, cut=s.cut)); s.cam = c; A.open(s.f0, s.f1); return s
    def __exit__(s, *x): A.close()
    def p(s, x, y, z=0): return tuple(s.o + Vector((x, y, z)))
FX = coll("Effects")
def prop(name, mesh, scale=1.): return add(name, mesh, FX, (0, 0, -90), scale=scale)
def show(ob, f0, f1): A.key(ob, "hide_render", frame=1, v=1, mode="CONSTANT"); A.key(ob, "hide_render", frame=f0, v=0, mode="CONSTANT"); A.key(ob, "hide_render", frame=f1 + 1, v=1, mode="CONSTANT")
hb = Blocks((0, 0, 0), (8, 1, 7))
for zz, row in enumerate(["....#....", "...###...", "..#####..", ".#######.", "#########", "#########", "###...###".replace("...", ".#."), ".#.....#."]):
    for xx, ch in enumerate(row):
        if ch == "#" and zz < 8: hb.set(xx, 0, zz, "heart"); hb.set(xx, 1, zz, "heart")
heart_m = hb.mesh("Heart", world.BLK, 1 / 9, (-.5, -.11, -.4)); rnd = random.Random(4)
def hearts(s, at, count, b0, b1, size=.28, rise=1.6, spread=.8):
    keep, A.tmp = A.tmp, None
    for i in range(count):
        h = prop("Heart", heart_m); t = B(b0) + (B(b1) - B(b0)) * i / max(1, count - 1); x, y, z = Vector(at) + s.o + Vector((rnd.uniform(-1, 1) * spread, rnd.uniform(-.3, .3), 0)); show(h, max(s.f0, fr(t)), s.f1); k = size * rnd.uniform(.7, 1.25)
        for j, (dt, sz) in enumerate(((0, .01), (.18, 1.2), (.32, 1), (1.6, .9), (2.4, .01))): A.vec(h, "scale", t + dt, (k * sz,) * 3); A.vec(h, "location", t + dt, (x + math.sin(dt * 3 + i) * .12, y, z + rise * dt / 2.4))
        A.key(h, "rotation_euler", 2, t, -.5); A.key(h, "rotation_euler", 2, t + 2.4, .5)
    A.tmp = keep
cb_ = bpy.data.meshes.new("Coin"); N = 10; vs = [(math.cos(i * 2 * pi / N) * .5, yy, math.sin(i * 2 * pi / N) * .5) for yy in (-.06, .06) for i in range(N)]; cb_.from_pydata(vs, [], [tuple(range(N)), tuple(range(2 * N - 1, N - 1, -1))] + [(i, i + N, (i + 1) % N + N, (i + 1) % N) for i in range(N)]); gold = hero.flat("Coin gold", "#ffc531", .35); g_ = next(x for x in gold.node_tree.nodes if x.type == "BSDF_PRINCIPLED"); g_.inputs["Metallic"].default_value = .7; g_.inputs["Roughness"].default_value = .3; cb_.materials.append(gold)
def coins(s, at, count, b0, b1, up=5., out=2.2, floor=0., size=.2):
    keep, A.tmp = A.tmp, None
    for i in range(count):
        c = prop("Coin", cb_, size * rnd.uniform(.7, 1.2)); t = B(b0) + (B(b1) - B(b0)) * i / count; p = Vector(at) + s.o; v = Vector((rnd.uniform(-1, 1) * out, rnd.uniform(-1, 1) * out, up * rnd.uniform(.7, 1.15))); show(c, max(s.f0, fr(t)), s.f1); u, land = 0, None
        while t + u < B(s.b1 if s.b1 else 124) + .1:
            z = p.z + v.z * u - 4.9 * u * u; z = max(z, s.o.z + floor + .05); A.vec(c, "location", t + u, (p.x + v.x * u, p.y + v.y * u, z), "LINEAR"); A.vec(c, "rotation_euler", t + u, (0 if z > s.o.z + floor + .06 else pi / 2, 0, u * 9), "LINEAR")
            if z <= s.o.z + floor + .06: break
            u += .1
    A.tmp = keep
def burst_mesh(col, seed):
    r = random.Random(seed); m = hero.flat("Firework " + col, col, 1.7); v, f = [], []
    for i in range(150):
        d = Vector((r.gauss(0, 1), r.gauss(0, 1), r.gauss(0, 1))).normalized() * r.choice((1, .97, .66)); h = .03
        k = len(v); v += [tuple(d + Vector(q) * h) for q in ((-1, -1, -1), (1, -1, -1), (1, 1, -1), (-1, 1, -1), (-1, -1, 1), (1, -1, 1), (1, 1, 1), (-1, 1, 1))]; f += [tuple(k + j for j in q) for q in ((3, 2, 1, 0), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7))]
    me = bpy.data.meshes.new("Firework"); me.from_pydata(v, [], f); me.materials.append(m); return me
BM = [burst_mesh(c, i) for i, c in enumerate(("#ffb52e", "#ff3f86", "#3fb8ff", "#ff5a26"))]
def firework(s, at, beat, size, k):
    keep, A.tmp = A.tmp, None; o = prop("Firework", BM[k % 4]); t = B(beat); show(o, fr(t), min(s.f1, fr(t + 1.5))); p = s.o + Vector(at)
    for dt, r_, dz in ((0, .05, 0), (.18, .62, 0), (.6, .95, -.3), (1.5, 1.08, -2.2)): A.vec(o, "scale", t + dt, (size * r_,) * 3); A.vec(o, "location", t + dt, p + Vector((0, 0, dz)))
    A.tmp = keep
mote = Blocks((0, 0, 0), (0, 0, 0)); mote.set(0, 0, 0, "spark"); mv, mf = [], []; rr = random.Random(3)
for i in range(170):
    d = Vector((rr.uniform(-9, 9), rr.uniform(-9, 9), rr.uniform(0, 7))); k = len(mv); h = rr.uniform(.012, .026); mv += [tuple(d + Vector(q) * h) for q in ((-1, 0, -1), (1, 0, -1), (1, 0, 1), (-1, 0, 1))]; mf.append((k, k + 1, k + 2, k + 3))
mote_m = bpy.data.meshes.new("Motes"); mote_m.from_pydata(mv, [], mf); mote_m.materials.append(hero.flat("Mote", "#fff0cf", 2.2)); mm = mote_m.materials[0].node_tree; mo_, ml = mm.nodes, mm.links; out_ = mo_["Material Output"]; was = out_.inputs["Surface"].links[0].from_socket      # specks fade out close to the lens
cd_, mr_, tr_, mx_ = mo_.new("ShaderNodeCameraData"), mo_.new("ShaderNodeMapRange"), mo_.new("ShaderNodeBsdfTransparent"), mo_.new("ShaderNodeMixShader"); mr_.inputs["From Min"].default_value, mr_.inputs["From Max"].default_value = 1.7, 1.9
ml.new(cd_.outputs["View Distance"], mr_.inputs["Value"]); ml.new(mr_.outputs["Result"], mx_.inputs[0]); ml.new(tr_.outputs[0], mx_.inputs[1]); ml.new(was, mx_.inputs[2]); ml.new(mx_.outputs[0], out_.inputs["Surface"]); mote_m.materials[0].surface_render_method = "DITHERED"      # not BLENDED: that makes Blender compute shadows for the whole cloud of specks
motes = add("Drifting motes", mote_m, FX)
def drift(s, at): A.vec(motes, "location", 0, s.o + Vector(at), "LINEAR", s.f0); A.vec(motes, "location", 0, s.o + Vector(at) + Vector((.7, .3, .9)), "LINEAR", s.f1)
torch_b = Blocks((0, 0, 0), (1, 1, 9)); torch_b.box((0, 0, 0), (1, 1, 7), "log"); torch_b.box((0, 0, 8), (1, 1, 9), "flame"); torch = a.on_bone(torch_b.mesh("Torch", world.BLK, 1 / 14, (-.07, -.07, -.1)), "fore.R", (-.375, -.1, .8), (R(75), 0, 0))
fl = Blocks((0, 0, 0), (0, 0, 0)); fl.g[:] = 0; fl.plant(0, 0, "tulip", 0); fl.plant(.15, .1, "daisy", 0); fl.plant(-.15, .05, "poppy", 0); bunch = a.on_bone(fl.mesh("Bouquet", world.BLK, .75, (-.37, -.37, -.05)), "fore.R", (-.375, -.12, .78), (R(65), 0, 0))
YA, YB = lambda x0, y0, x1, y1: math.atan2(x1 - x0, -(y1 - y0)), None

LK = (1.6, 0)
with shot("01 Galleon at sunset", -1, 6, "harbour", "sunset", [(0, (18, -20, 10), (-4, 24, 11)), (6, (12.5, -11, 6), (-3.5, 24, 9))], 25, [((5, 14, 4), "#ffb560", 60), ((5, 4, 4), "#ffb560", 60)]) as s:
    a.go(s.p(5.1, 12, 2), s.p(5.1, 7.6, 2), -1, 6); b.go(s.p(6.2, 11, 2), s.p(6.2, 6.6, 2), -1, 6); drift(s, (9, -10, 5))
with shot("02 Walking the dock", 6, 14, "harbour", "front", [(6, (9.6, -1.6, 3.5), (5.4, 5.6, 3.3)), (14, (9.0, -6.9, 3.3), (5.4, .2, 3.3))], 32, cut="cut") as s:
    a.go(s.p(5.0, 5.4, 2), s.p(5.0, .4, 2), 6, 14); b.go(s.p(6.25, 5.0, 2), s.p(6.25, 0, 2), 6, 14, first="R")
    for q in (7, 8.5, 10, 11.5, 13): a.look(B(q), 26 if q in (8.5, 10) else 0, 3); b.look(B(q), -28 if q in (10, 11.5) else 0, 3)
    a.mood(B(6)); a.mood(B(9), .5, 0, .8, 1.3); b.mood(B(6)); b.mood(B(10), .5, 0, 1, 1.4); a.blink(B(7.5)); b.blink(B(9)); b.blink(B(12.5)); drift(s, (6, 2, 2))
with shot("03 She waves", 14, 18, "harbour", "front", [(14, (4.2, -7.5, 4.1), (5.35, -1.6, 3.35)), (18, (4.35, -6.9, 4.0), (5.35, -1.6, 3.4))], 40) as s:
    a.stand(B(14), s.p(6.2, -4.3, 2), pi + .15); b.stand(B(14), s.p(5.0, -1.6, 2), .1); b.bounce(14, 18, .05, .02); b.mood(B(14), .4, 0, .9, 1.4); b.mood(B(16), .7, 0, 1.6, 1.5); b.blink(B(15.2)); b.blink(B(17.3))
    for i in range(9): b.arms(B(14 + i / 2), (8, 14, 24), (158, 14 + (16 if i % 2 else -10), 26 if i % 2 else 8)); b.look(B(14 + i / 2), 0, 4, 7 if i % 4 < 2 else -7)
    a.look(B(14), 4, 0); a.look(B(16), 4, 6, 6)
with shot("04 He points the way", 18, 21, "harbour", "front", [(18, (6.35, .5, 3.95), (5.95, -4.3, 3.4)), (21, (6.3, -.1, 3.85), (5.95, -4.3, 3.45))], 40, [((5.8, -2.6, 3.6), "#ffd0a0", 26)]) as s:
    b.stand(B(18), s.p(5.0, -1.75, 2), .1); a.stand(B(18), s.p(6.1, -4.3, 2), pi); a.bounce(18, 21, .045, .015); a.mood(B(18), 0, 0, .4); a.mood(B(18.8), .9, 0, 1.3, 1.4); a.blink(B(18.5)); a.blink(B(20.4)); a.look(B(18)); a.look(B(19), 0, 5); a.look(B(20), 38, 8); a.arms(B(18)); a.arms(B(19), (10, 10, 30), (30, 20, 70)); a.arms(B(19.7), (88, 48, 4), (4, 8, 12)); a.arms(B(21), (92, 52, 2), (4, 8, 12)); b.look(B(19)); b.look(B(20.5), -20, 4)
with shot("05 Into the cave", 21, 25, "cave", "cave", [(21, (.5, 8.6, 1.9), (0, 4.2, 1.35)), (25, (.3, 15.6, 1.7), (0, 11.2, 1.35))], 22, [((0, 8, 2.4), "#ffab55", 60), ((-2, 3, 5), "#ffb560", 90), ((3, 13, 3), "#8f6bff", 60), ((0, 8.2, 3), "#ffc48a", 210)], "whip") as s:
    a.go(s.p(-.85, 3.2), s.p(-.85, 10.2), 21, 25, True); b.go(s.p(.95, 2.0), s.p(.95, 9.0), 21, 25, True, first="R")
    a.mood(B(21), .5, 0, 1.2, 1.2); b.mood(B(21), .8, 0, 1.6, 1.2)
    for q in (21, 22, 23, 24, 25): a.arms(B(q), (-50 if q % 2 else 50, 8, 80), (74, 18, 40)); 
    A.vec(PT[0], "location", B(21), s.p(-1.1, 4.4, 2.6), "LINEAR"); A.vec(PT[0], "location", B(25), s.p(-1.1, 11.4, 2.6), "LINEAR"); A.vec(PT[3], "location", B(21), s.p(.4, 7.4, 2.7), "LINEAR"); A.vec(PT[3], "location", B(25), s.p(.4, 14.4, 2.7), "LINEAR"); drift(s, (0, 9, 0))
with shot("06 A glow ahead", 25, 29, "cave", "cave", [(25, (.6, 20.2, 2.7), (0, 34, 1.9)), (29, (.2, 28.2, 3.0), (0, 48, 2.2))], 24, [((0, 26, 2.4), "#ffab55", 80), ((0, 47, 5), "#ffb03a", 520), ((-6, 44, 4), "#8f6bff", 260), ((6, 46, 3), "#8f6bff", 200)]) as s:
    a.go(s.p(-.85, 25.0), s.p(-.85, 32.2), 25, 29, True); b.go(s.p(.95, 24.2), s.p(.95, 31.4), 25, 29, True, first="R")
    for q in (25, 26, 27, 28, 29): a.arms(B(q), (-50 if q % 2 else 50, 8, 80), (74, 18, 40))
    A.vec(PT[0], "location", B(25), s.p(-1.1, 26.2, 2.6), "LINEAR"); A.vec(PT[0], "location", B(29), s.p(-1.1, 33.4, 2.6), "LINEAR"); drift(s, (0, 30, 0))
GL = [((0, 50.0, 2.7), "#ffb03a", 90), ((-6, 45, 4), "#8f6bff", 200), ((6, 46, 4), "#6a8bff", 200), ((.6, 44, 3.6), "#ffcf9a", 190)]; lid = bpy.data.objects[SETS["cave"]["lid"]]
with shot("07 The chest opens", 29, 33, "cave", "cave", [(29, (3.6, 45.6, 3.1), (0, 50.2, 1.55)), (33, (2.7, 46.4, 2.9), (0, 50.4, 1.75))], 27, GL) as s:
    for h, x in ((a, -.75), (b, .75)):
        h.stand(B(29), s.p(x, 48.75), pi); h.look(B(29), 0, -16); h.look(B(31), 0, -10); h.look(B(32), 22 * (1 if h is a else -1), 0); h.mood(B(29), 0, 0, .4); h.mood(B(30.3), 1, 0, 1.9, 1.2); h.hips(B(29), z=-.02); h.hips(B(30.2), z=-.09); h.hips(B(31), z=-.02); h.rot(B(29), "chest", 10); h.rot(B(30.2), "chest", 14); h.rot(B(31), "chest", -4); h.blink(B(29.6))
    a.arms(B(29), (50, 6, 20), (50, 6, 20)); a.arms(B(30.1), (62, 4, 16), (62, 4, 16)); a.arms(B(31), (112, 12, 30), (112, 12, 30)); a.arms(B(32.5), (40, 30, 70), (40, 30, 70)); b.arms(B(29), (20, 10, 60), (20, 10, 60)); b.arms(B(30.6), (96, 6, 118), (96, 6, 118)); b.arms(B(33), (100, 8, 112), (100, 8, 112))
    A.key(lid, "rotation_euler", 0, B(29.9), 0); A.key(lid, "rotation_euler", 0, B(30.8), R(-112)); A.key(lid, "rotation_euler", 0, B(31.2), R(-102)); coins(s, (0, 51, 1.9), 34, 30.6, 32.8, 4.4, 1.5); drift(s, (0, 50, 0))
with shot("08 Treasure!", 33, 37, "cave", "cave", [(33, (.5, 43.3, 1.5), (0, 48.4, 1.75)), (37, (-.3, 44.4, 1.5), (0, 48.4, 1.75))], 30, GL) as s:
    A.key(lid, "rotation_euler", 0, B(33), R(-104))
    for h, x, w_ in ((a, -.85, 0), (b, .85, .12)):
        h.stand(B(33), s.p(x, 48.4), 0); h.arms(B(33), (140, 14, 20), (140, 14, 20)); h.jump(B(33.5 + w_)); h.jump(B(35.5 + w_), .42); h.mood(B(33), .9, 0, 1.8, 1.5); h.blink(B(35)); up_ = 1 if h is a else -1
        for q in (33.5, 34.3, 35.5, 36.3): h.arms(B(q + w_), (168, 20, 8), (168, 20, 8)); h.arms(B(q + w_ + .45), (138, 34, 46), (138, 34, 46))
        h.look(B(33), 0, 6); h.look(B(34.8), 24 * up_, 4); h.look(B(36.4), 24 * up_, 2, 6 * up_)
    coins(s, (0, 51, 1.9), 60, 33, 36.4, 6.4, 2.6); drift(s, (0, 47, 0))
def seated(h, s, t0, t1, x, yaw):
    h.root(t0, s.p(x, .25, .55), yaw); f = Vector((math.sin(yaw), -math.cos(yaw), 0))
    for t in (t0, t1):
        h.root(t, s.p(x, .25, .62), yaw)
        for sd in "LR": q = h.spot(s.p(x, .25, .92), yaw, sd, .56, .0); h.foot(t, sd, q, yaw, -8)
        h.hips(t, z=-.36); h.rot(t, "hips"); 
    for i in range(7): h.rot(t0 + (t1 - t0) * i / 6, "chest", 3, 0, 5 if i % 2 else -5)
boat = bpy.data.objects[SETS["lake"]["boat"]]; NP = [((-3.2, -1.4, 2.4), "#ffb764", 60), ((3.4, -1.2, 2.2), "#ffb764", 60), ((0, 26, 6), "#ffb05a", 420), ((0, 6, 6), "#7f9cff", 120)]
with shot("09 Lantern lake", 37, 45, "lake", "night", [(37, (2.5, -21, 7.5), (0, 16, 8.5)), (45, (.6, -8.6, 2.7), (0, 3, 3.1))], 26, NP, "ripple") as s:
    seated(a, s, B(37), B(45), -1.02, pi / 2); seated(b, s, B(37), B(45), 1.02, -pi / 2); b.arms(B(37), (30, 8, 40), (30, 8, 40)); b.arms(B(41), (30, 8, 40), (30, 8, 40)); b.arms(B(42), (138, 20, 10), (30, 8, 40)); b.arms(B(45), (146, 24, 8), (30, 8, 40)); b.look(B(41)); b.look(B(42.2), -14, 26); a.look(B(41)); a.look(B(43), 16, 20)
    for i in range(9): a.arms(B(37 + i), (52 + 14 * (i % 2), 12, 40), (52 + 14 * (i % 2), 12, 40))
    a.mood(B(37), 0, 0, .5, 1.2); b.mood(B(37), 0, 0, .5, 1.2); b.mood(B(42), .8, 0, 1.3, 1.3)
with shot("10 Over his shoulder", 45, 49, "lake", "night", [(45, (-2.5, -.75, 2.72), (1.1, .4, 2.02)), (49, (-2.25, -.65, 2.62), (1.1, .4, 2.05))], 36, [((-.4, -.8, 2.3), "#ffc27c", 26), ((2.6, 1.4, 3), "#7f9cff", 50), ((0, 26, 6), "#ffb05a", 300), ((.6, 1.6, 2.6), "#ffb764", 24)]) as s:
    seated(a, s, B(45), B(49), -1.02, pi / 2); seated(b, s, B(45), B(49), 1.02, -pi / 2); a.arms(B(45), (40, 8, 40), (40, 8, 40)); b.arms(B(45), (34, 6, 50), (34, 6, 50)); b.arms(B(47), (60, 4, 96), (60, 4, 96)); b.look(B(45), -16, 24); b.look(B(46.4), -10, 20); b.look(B(47.2), 0, 2, 0); b.look(B(48.5), 0, 0, 11); a.look(B(45)); a.look(B(48), 0, 2, -8); b.mood(B(45), .7, 0, .9); b.mood(B(47.4), .3, 0, .6, 1.6); b.blink(B(46.8)); b.blink(B(48.4))
with shot("11 Crescent moon", 49, 53, "lake", "night", [(49, (3.4, -7.8, 2.1), (.4, 1, 2.3)), (51, (2.6, -8.4, 2.3), (-6, 40, 16)), (53, (2, -8.8, 2.5), (-9, 60, 27))], 30, NP) as s:
    seated(a, s, B(49), B(53), -1.02, pi / 2); seated(b, s, B(49), B(53), 1.02, -pi / 2); a.arms(B(49), (60, 10, 20), (60, 10, 20)); b.arms(B(49), (60, 10, 20), (60, 10, 20)); a.look(B(49), 10, 18); b.look(B(49), -10, 18); hearts(s, (0, .2, 2.9), 7, 49, 51.4, .34, 3.2, .7)
DZ = 4.6; DP = [((4, -2, 8.2), "#ffd0a0", 60)]
with shot("12 Circling on deck", 53, 59, "deck", "deck", [(53, (1.6, -3.7, 6.5), (-3.3, .5, 5.75)), (59, (-.6, -4.1, 6.2), (-3.6, .5, 5.8))], 25, DP, "whip") as s:
    arc = lambda u: (lambda q: (s.o.x - 3.7 + 1.55 * math.cos(q), s.o.y + .2 + 1.45 * math.sin(q)))(-2.7 + 4.1 * u); a.stand(B(53), s.p(-3.7, .2, DZ), R(40)); b.go((s.o.x, s.o.y, DZ), None, 53, 59, per_beat=2, curve=arc); a.bounce(53, 59, .035, .012)
    for q, y_ in ((53, -55), (54.5, -20), (56, 25), (57.5, 62), (59, 70)): a.look(B(q), y_, 0)
    a.step_to(B(56.2), B(57.6), s.p(-3.7, .2, DZ), R(95)); 
    for q, y_ in ((55.5, 0), (56.2, 25), (57.6, 0), (59, -8)): a.look(B(q), y_, 0, 5 if q > 57 else 0)
    for q in (53, 54, 55, 56, 57, 58): b.look(B(q), 48, 2)
    a.arms(B(53), (6, 8, 10), (6, 8, 10)); a.arms(B(57), (14, 10, 30), (14, 10, 30)); a.arms(B(58.3), (22, 34, 60), (22, 34, 60)); a.mood(B(53), .6, 0, .5); a.mood(B(58), .9, 0, 1, 1.4); b.mood(B(53), .2, 0, .8, 1.5); a.blink(B(54)); a.blink(B(57)); hearts(s, (-3.6, .2, 6.9), 4, 57, 58.6, .26, .9, .4); drift(s, (-3, 0, 5))
with shot("13 Deck dance", 59, 68, "deck", "deck", [(59, (-7.0, -3.7, 5.5), (-3.6, 1.3, 5.9)), (63.5, (-3.4, -3.75, 5.8), (-3.6, 1.3, 5.8)), (68, (.4, -3.7, 6.3), (-3.6, 1.3, 5.75))], 23, DP, "flash") as s:
    a.dance(s.p(-4.75, 1.3, DZ), 0, 59, 68, 0); b.dance(s.p(-2.95, 1.3, DZ), 0, 59, 68, 0, 1); a.mood(B(59), .7, 0, 1.4, 1.5); b.mood(B(59), .7, 0, 1.5, 1.5)
    for q in (60.5, 63, 66.2): a.blink(B(q)); b.blink(B(q + .6))
    coins(s, (-3.6, 2.4, 5.2), 80, 59, 67, 6.6, 2.6, DZ); drift(s, (-3, 0, 5))
with shot("14 Laughing together", 68, 70, "deck", "deck", [(68, (-3.3, -3.4, 6.35), (-3.62, .6, 6.2)), (70, (-3.35, -2.7, 6.3), (-3.62, .6, 6.22))], 34, DP) as s:
    a.stand(B(68), s.p(-4.15, .5, DZ), R(14)); b.stand(B(68), s.p(-3.1, .5, DZ), R(-14)); a.bounce(68, 70, .06, .02); b.bounce(68, 70, .06, -.02); a.mood(B(68), .8, 0, 1.6, 1.5); b.mood(B(68), .8, 0, 1.6, 1.5); b.blink(B(68.8)); a.blink(B(69.3)); a.arms(B(68), (20, 26, 80), (10, 10, 20)); b.arms(B(68), (10, 10, 20), (84, 8, 112)); a.look(B(68), 10, 4, 5); a.look(B(69), 24, 0, 8); b.look(B(68), -10, 4, -5); b.look(B(69), -24, 0, -8); hearts(s, (-3.6, .7, 6.7), 5, 68, 69.4, .22, .9, .7)
g = lambda s: (lambda x, y: world.ground_m(x - s.o.x, y - s.o.y))
with shot("15 Racing through blossom", 70, 78, "meadow", "day", [(70, (-11.5, -8.2, 2.6), (-12.3, 0, 1.7)), (78, (3.2, -7.8, 2.2), (2.4, 0, 1.75))], 29, cut="flash") as s:
    a.go(s.p(-14.2, .35, 1), s.p(.6, .35, 1), 70, 78, True); b.go(s.p(-11.7, -.55, 1), s.p(3.1, -.55, 1), 70, 78, True, first="R"); a.mood(B(70), .5, 0, 1.2, 1.4); b.mood(B(70), .7, 0, 1.6, 1.5)
    for q in (72, 74, 76): b.look(B(q), 42 if q != 74 else -10, 0); b.blink(B(q + .5)); a.blink(B(q + 1))
    drift(s, (-3, 0, 0))
with shot("16 To the village", 78, 86, "meadow", "day", [(78, (2.2, -4.2, 2.8), (0, 10, 2.6)), (86, (.7, 3.4, 8.2), (-.4, 25, 3.6))], 26, cut="whip") as s:
    a.go(s.p(-.75, 1.4, 1), s.p(-.75, 15.2, 1), 78, 86, True); b.go(s.p(.8, 2.6, 1), s.p(.8, 16.6, 1), 78, 86, True, first="R"); drift(s, (0, 10, 1))
with shot("17 A bunch of flowers", 86, 90, "meadow", "gold", [(86, (.35, 3.5, 2.55), (0, 8.2, 2.3)), (90, (-.1, 4.2, 2.45), (0, 8.2, 2.35))], 31) as s:
    a.stand(B(86), s.p(-.95, 8.2, 1), pi / 2); b.stand(B(86), s.p(.95, 8.2, 1), -pi / 2); a.arms(B(86), (4, 6, 8), (-32, 10, 30)); a.arms(B(87), (4, 6, 8), (-32, 10, 30)); a.arms(B(88), (16, 10, 40), (60, 2, 18)); a.hips(B(87)); a.hips(B(88), z=-.1); a.hips(B(89), z=-.05); a.rot(B(87), "chest", 0); a.rot(B(88), "chest", 13); a.look(B(86)); a.look(B(88.2), 0, 6, 6); a.mood(B(86), .3, 0, .4); a.mood(B(88), .9, 8, .7, 1.4)
    b.arms(B(87.8), (4, 6, 8), (4, 6, 8)); b.arms(B(88.8), (92, 10, 120), (92, 10, 120)); b.look(B(87.6), 0, 0); b.look(B(88.6), 0, -14); b.look(B(89.6), 0, 4, 8); b.mood(B(86), .2, 0, .4); b.mood(B(88.7), 1, 0, 1.7, 1.2); a.blink(B(87)); b.blink(B(88)); b.hips(B(88.4), z=-.012); b.hips(B(89), z=-.07); b.hips(B(89.6), z=-.012); drift(s, (0, 8, 1))
with shot("18 Her smile", 90, 94, "meadow", "gold", [(90, (-1.75, 6.75, 2.95), (.95, 8.35, 2.62)), (94, (-1.35, 6.9, 2.9), (.95, 8.35, 2.64))], 37) as s:
    a.stand(B(90), s.p(-.75, 8.2, 1), pi / 2); b.stand(B(90), s.p(.95, 8.2, 1), -pi / 2); a.arms(B(90), (16, 10, 40), (46, 2, 14)); b.arms(B(90), (92, 10, 118), (92, 10, 118)); b.arms(B(91.2), (92, 10, 118), (92, 10, 118)); b.arms(B(92.4), (58, 4, 50), (58, 4, 50)); b.look(B(90), 0, 4, 6); b.look(B(91.4), 0, -12, 0); b.look(B(92.8), 0, 4, 10); b.mood(B(90), .9, 0, 1.4, 1.2); b.mood(B(92), .3, 0, .7, 1.7); b.blink(B(91.4)); b.blink(B(93.2)); b.bounce(90, 94, .03, .012); hearts(s, (.95, 8.4, 3.2), 5, 91.6, 93.4, .2, .7, .5); drift(s, (0, 8, 1))
VP = [((-6, 21, 5), "#ffc27a", 90), ((7, 21, 5), "#ffc27a", 90), ((-6, 33, 5), "#ffc27a", 90)]
with shot("19 Village dance", 94, 102, "meadow", "gold", [(94, (-6.4, 17.4, 5.2), (0, 26.5, 2.5)), (98, (0, 18.6, 2.7), (0, 26.5, 2.35)), (102, (5.6, 20.4, 2.4), (0, 26.5, 2.4))], 28, VP, "flash") as s:
    a.dance(s.p(-1.1, 26, 1), 0, 94, 102, 2); b.dance(s.p(1.1, 26, 1), 0, 94, 102, 2, -1); a.mood(B(94), .7, 0, 1.5, 1.5); b.mood(B(94), .7, 0, 1.5, 1.5); a.blink(B(96)); b.blink(B(97)); a.blink(B(100)); b.blink(B(100.5)); drift(s, (0, 25, 1))
with shot("20 His moves", 102, 106, "meadow", "gold", [(102, (.9, 21.9, 1.7), (0, 26, 2.25)), (106, (-.9, 22.1, 1.8), (0, 26, 2.3))], 31, VP) as s:
    a.dance(s.p(-.1, 26, 1), 0, 102, 106, 1); b.dance(s.p(2.7, 28.2, 1), R(-20), 102, 106, 0); a.mood(B(102), .8, 0, 1.3, 1.5); b.mood(B(102), .7, 0, 1.4, 1.4); a.blink(B(104)); drift(s, (0, 25, 1))
with shot("21 Her moves", 106, 109, "meadow", "gold", [(106, (-1.0, 22.2, 1.8), (0, 26, 2.3)), (109, (.5, 21.9, 1.7), (0, 26, 2.3))], 31, VP) as s:
    b.dance(s.p(.1, 26, 1), 0, 106, 109, 0); a.dance(s.p(-2.7, 28.2, 1), R(20), 106, 109, 1); b.mood(B(106), .8, 0, 1.6, 1.5); a.mood(B(106), .7, 0, 1.2, 1.4); b.blink(B(107.4)); drift(s, (0, 25, 1))
HZ = 10
with shot("22 Sunset on the hill", 109, 117, "meadow", "dusk", [(109, (-36.4, 5.9, 11.6), (-37.6, 18, 11.9)), (117, (-37.0, 9.0, 11.75), (-37.75, 20, 12.0))], 27, [((-37, 11.6, 12.6), "#ffb27c", 22)], "ripple") as s:
    a.stand(B(109), s.p(-38.25, 13.6, HZ), pi - R(6)); b.stand(B(109), s.p(-37.3, 13.6, HZ), pi + R(6)); a.arms(B(109), (6, 8, 10), (6, 8, 10)); b.arms(B(109), (6, 8, 10), (6, 8, 10)); a.look(B(109), 0, 6); b.look(B(109), 0, 6); a.look(B(111)); a.look(B(112.4), -48, 0); a.look(B(114.5), -30, 0, 10); b.look(B(112)); b.look(B(113.4), 48, 0); b.look(B(115), 14, 0, -24); b.look(B(117), 12, 0, -26)
    a.arms(B(112.6), (6, 8, 10), (6, 8, 10)); a.arms(B(114.2), (-10, 14, 10), (-22, 34, 14)); b.rot(B(113.6), "chest"); b.rot(B(115), "chest", 0, -8); hearts(s, (-37.8, 13.8, 12.4), 6, 114, 116.4, .26, 1.6, .5); drift(s, (-38, 14, 10))
with shot("23 Fireworks finale", 117, None, "meadow", "late", [(117, (-36.9, 8.0, 12.0), (-36.4, 24, 14.0)), (126, (-35.6, -2.5, 14.0), (-33.5, 34, 16.9))], 25, [((-37, 11.2, 12.8), "#ffb27c", 40), ((-6, 21, 5), "#ffc27a", 160), ((7, 21, 5), "#ffc27a", 160), ((0, 33, 6), "#ffc27a", 220)], "flash") as s:
    for h, x, yy in ((a, -38.25, 0), (b, -37.3, .3)):
        h.stand(B(117), s.p(x, 13.6, HZ), pi); h.arms(B(117), (20, 10, 20), (20, 10, 20)); h.look(B(117), 0, 10); h.look(B(118), 0, 22); h.look(B(122), 30 if h is b else -30, 6); h.look(B(124), 0, 20)
        for i in range(8): h.arms(B(118 + i + yy), (165, 16 + 12 * (i % 2), 14), (165, 28 - 12 * (i % 2), 14)); h.hips(B(118 + i + yy), z=-.075); h.hips(B(118.5 + i + yy), z=-.015)
    for i, (x, y, z, bt, sz) in enumerate(((-26, 74, 31, 117.2, 8), (-44, 78, 33, 118, 9), (-12, 80, 33, 119, 10), (-31, 80, 36, 120, 12), (-54, 82, 31, 121, 9), (-14, 76, 34, 121.6, 10), (-42, 82, 34, 122.4, 10), (-2, 84, 35, 123, 10), (-52, 78, 36, 123.6, 10), (-27, 80, 36, 124.4, 13))): firework(s, (x, y, z), bt, sz, i)
    drift(s, (-37, 12, 10))
keepvis = [(torch, "05", "06"), (bunch, "17", "18")]
for ob, *names in keepvis:
    for sh in SHOTS: A.key(ob, "hide_render", frame=sh["first"], v=sh["name"][:2] not in names, mode="CONSTANT")
for h in (a, b):                                                                     # keep the relaxed face where a shot sets none
    A.key(h.rig, "hide_render", frame=1, v=0, mode="CONSTANT")
print("KEYS", A.write(), "in", round(time.time() - T0, 1), "s"); assert SHOTS[0]["first"] == 1 and all(x["last"] + 1 == y["first"] for x, y in zip(SHOTS, SHOTS[1:])) and SHOTS[-1]["last"] == LAST
json.dump(dict(last=LAST, shots=SHOTS), open(os.path.join(ROOT, "scenes", "shots.json"), "w"), indent=1)

# ---------------------------------------------------------------- render settings
sc.camera = sc.timeline_markers[0].camera; sc.render.engine = "BLENDER_EEVEE"; e = sc.eevee; e.taa_render_samples = CFG["samples"]; e.use_raytracing = False
for k, v in (("shadow_ray_count", 1), ("shadow_step_count", 3)): setattr(e, k, v)
sc.view_settings.view_transform = "AgX"; sc.view_settings.look = "AgX - Medium High Contrast"; sc.view_settings.exposure = .2; sc.render.image_settings.file_format = "PNG"; sc.render.film_transparent = False
snd = sc.sequence_editor_create().strips.new_sound("Song", os.path.join(ROOT, CFG["audio"]), 1, 1)
out = os.path.join(ROOT, "scenes", "music_video.blend" if SHAPE == "landscape" else f"music_video_{SHAPE}.blend"); bpy.ops.wm.save_as_mainfile(filepath=out); bpy.ops.file.make_paths_relative(); bpy.ops.wm.save_mainfile(); print("SAVED", out, round(os.path.getsize(out) / 1e6, 1), "MB", round(time.time() - T0, 1), "s")
