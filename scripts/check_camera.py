"""Looks through the camera on every frame and reports where something solid is right against the lens.
Run: blender --background scenes/music_video.blend --python scripts/check_camera.py"""
import bpy, json, os
from mathutils import Vector
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); shots = json.load(open(os.path.join(R, "scenes", "shots.json")))["shots"]; s = bpy.context.scene; r = s.render; asp = r.resolution_y / r.resolution_x
SMALL = ("Coin", "Heart", "Firework", "Drifting", "Sun square", "hero_", "lid", "brow", "mouth", "Torch", "Bouquet", "Clouds", "Water")
for o in s.objects:
    if o.type == "MESH" and o.name.startswith(SMALL): o.hide_viewport = True
sets = [o for o in s.objects if o.type == "MESH" and not o.hide_viewport]; bad = 0
import sys
only = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []                 # e.g.  -- 13  checks one shot
for x in [q for q in shots if not only or q["name"][:2] in only]:
    cam = next(m.camera for m in s.timeline_markers if m.frame == x["first"]); w = cam.data.sensor_width / cam.data.lens / 2; near = []
    s.frame_set(x["first"]); on = [o for o in sets if not o.hide_render]
    for o in sets: o.hide_viewport = o.hide_render
    for f in range(x["first"], x["last"] + 1):
        s.frame_set(f); dg = bpy.context.evaluated_depsgraph_get(); M = cam.matrix_world; p = M.translation; hits = 0
        for u in (-.9, -.45, 0, .45, .9):
            for v in (-.8, 0, .8):
                ok, loc, *_ = s.ray_cast(dg, p, (M.to_3x3() @ Vector((u * w, v * w * asp, -1))).normalized(), distance=1.0); hits += ok
        if hits >= 3: near.append((f, hits))
    for o in sets: o.hide_viewport = False
    if near: bad += len(near); print(f"CAMERA {x['name']:28s} {len(near)} frames blocked: {near[0][0]}-{near[-1][0]}, worst covers {max(h for _, h in near)}/15 of the view")
print("CAMERA total blocked frames:", bad)
