"""Measures foot slip, ground contact and leg reach from the finished rig, on every frame.
Run: blender --background scenes/music_video.blend --python scripts/check_motion.py"""
import bpy, json, os
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); shots = json.load(open(os.path.join(R, "scenes", "shots.json")))["shots"]; s = bpy.context.scene; cut = {x["first"] for x in shots}
for c in list(bpy.data.collections):                       # only the rigs matter here, so nothing else is evaluated
    if c.name != "Heroes": c.hide_viewport = True
rigs = [bpy.data.objects["hero_a"], bpy.data.objects["hero_b"]]; prev = {}; worst = {}; gap = {}; low = {}
name = lambda f: next(x["name"] for x in shots if x["first"] <= f <= x["last"])
for f in range(1, s.frame_end + 1):
    s.frame_set(f); n = name(f)
    for r in rigs:
        for sd in "LR":
            p = r.pose.bones["foot." + sd].head.copy(); g = (r.pose.bones["shin." + sd].tail - p).length; k = (r.name, sd); gap[n] = max(gap.get(n, 0), g); low[n] = min(low.get(n, 99), p.z - .125)
            if f not in cut and k in prev:
                q = prev[k]
                if abs(p.z - q.z) < 1e-4 and abs(p.z - .125 - round(p.z - .125, 1)) < .01: worst[n] = max(worst.get(n, 0), (p.xy - q.xy).length)
            prev[k] = p
for x in shots: print(f"MOVE {x['name']:28s} planted-foot slip {100 * worst.get(x['name'], 0):.2f} cm/frame   ankle gap {100 * gap[x['name']]:.1f} cm   lowest sole {low[x['name']]:.2f} m")
