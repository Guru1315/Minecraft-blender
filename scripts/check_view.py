"""Finds frames where scenery hides a character who should be visible, or where a floating light speck gets too close to the camera.
Run: blender --background scenes/music_video.blend --python scripts/check_view.py [-- shot numbers]"""
import bpy, json, os, sys
import numpy as np
from mathutils import Vector
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); shots = json.load(open(os.path.join(R, "scenes", "shots.json")))["shots"]; only = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []; s = bpy.context.scene
HIDE = ("Coin", "Heart", "Firework", "Drifting", "Sun square", "hero_", "lid", "brow", "mouth", "Torch", "Bouquet", "Clouds", "Water"); W, H = 1920, 1920 * s.render.resolution_y / s.render.resolution_x
motes = bpy.data.objects["Drifting motes"]; mv = np.array([v.co for v in motes.data.vertices]).reshape(-1, 4, 3); mc = mv.mean(1); ms = np.abs(mv[:, 2, 0] - mv[:, 0, 0])
path = {c.array_index: c for c in motes.animation_data.action.layers[0].strips[0].channelbags[0].fcurves if c.data_path == "location"}      # hidden objects are not animated, so read the curves
for o in s.objects:
    if o.type == "MESH" and o.name.startswith(HIDE): o.hide_viewport = True
sets = [o for o in s.objects if o.type == "MESH" and not o.hide_viewport]; rigs = [bpy.data.objects["hero_a"], bpy.data.objects["hero_b"]]
runs = lambda q: ", ".join(f"{a}-{b}" for a, b in (lambda g: [(x[0], x[-1]) for x in g])([list(z) for z in np.split(np.array(q), np.where(np.diff(q) > 3)[0] + 1)]))
for x in [q for q in shots if not only or q["name"][:2] in only]:
    cam = next(m.camera for m in s.timeline_markers if m.frame == x["first"]); fpx = W * cam.data.lens / cam.data.sensor_width; s.frame_set(x["first"]); hid = {r.name: [] for r in rigs}; big = []; top = 0
    for o in sets: o.hide_viewport = o.hide_render
    for f in range(x["first"], x["last"] + 1):
        s.frame_set(f); dg = bpy.context.evaluated_depsgraph_get(); M = cam.matrix_world; I = np.array(M.inverted()); p = M.translation
        c = (mc + np.array([path[i].evaluate(f) for i in range(3)])) @ I[:3, :3].T + I[:3, 3]; d = -c[:, 2]; fade = np.clip((d - 1.7) / .2, 0, 1); ok = d > .05; px = np.where(ok, ms * fpx / np.maximum(d, .05), 0) * (fade > .35)      # nearer specks are faded out by their material; inside = ok & (abs(c[:, 0]) * fpx < d * (W / 2 + 40)) & (abs(c[:, 1]) * fpx < d * (H / 2 + 40)); m = (px * inside).max(); top = max(top, m); big += [f] if m > 30 else []
        if f % 2: continue
        for r in rigs:
            blocked = seen = 0
            for bone, part in (("head", .6), ("chest", .7), ("chest", .1), ("hips", .0)):
                b = r.pose.bones[bone]; q = r.matrix_world @ b.head.lerp(b.tail, part); l = np.array(M.inverted() @ q)
                if l[2] > -.1 or abs(l[0]) * fpx > -l[2] * W / 2 or abs(l[1]) * fpx > -l[2] * H / 2: continue
                seen += 1; v = q - p; blocked += s.ray_cast(dg, p, v.normalized(), distance=v.length - .3)[0]
            if seen >= 2 and blocked >= 2: hid[r.name].append(f)
    for o in sets: o.hide_viewport = False
    out = [f"{'he' if k == 'hero_a' else 'she'} is hidden {runs(v)}" for k, v in hid.items() if v] + ([f"speck over 30 px {runs(big)} (largest {top:.0f} px)"] if big else [])
    print(f"VIEW {x['name']:26s} {x['first']}-{x['last']}  " + ("; ".join(out) or "clear"), flush=True)
