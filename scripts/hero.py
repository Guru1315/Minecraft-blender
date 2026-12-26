"""Two-layer block characters built from a standard 64x64 skin, with a full rig and foot-planting walk, run and dance moves."""
import bpy, math, os
import numpy as np
from mathutils import Matrix, Vector
from core import A, B, BEAT, CFG, ROOT, add, fr, textured, new_mat, finish, lin
PX = 1 / 16; HIP, ANKLE = .75, .125; LEG = HIP - ANKLE
R = math.radians
BOX = dict(head=(0, 0, 8, 8, 8), body=(16, 16, 8, 12, 4), arm_r=(40, 16, 4, 12, 4), leg_r=(0, 16, 4, 12, 4), arm_l=(32, 48, 4, 12, 4), leg_l=(16, 48, 4, 12, 4),
           hat=(32, 0, 8, 8, 8), jacket=(16, 32, 8, 12, 4), sleeve_r=(40, 32, 4, 12, 4), sleeve_l=(48, 48, 4, 12, 4), pants_r=(0, 32, 4, 12, 4), pants_l=(0, 48, 4, 12, 4))
sm = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(max(0, min(1, (x - a) / (b - a))))
def flat(name, col, glow=0):
    m = new_mat(name); n = m.node_tree.nodes; b = n.new("ShaderNodeBsdfPrincipled"); b.inputs["Base Color"].default_value = (*lin(col), 1); b.inputs["Roughness"].default_value = 1; b.inputs["Specular IOR Level"].default_value = .1; b.inputs["Emission Color"].default_value = (*lin(col), 1); b.inputs["Emission Strength"].default_value = glow; finish(m, b.outputs[0]); return m
def cube(name, size, mat, off=(0, 0, 0)):
    x, y, z = (s / 2 for s in size); v = [(a * x + off[0], b * y + off[1], c * z + off[2]) for a in (-1, 1) for b in (-1, 1) for c in (-1, 1)]
    m = bpy.data.meshes.new(name); m.from_pydata(v, [], [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]); m.materials.append(mat); m.update(); return m

class Hero:
    def __init__(s, key, coll, skin_col, brow_col):
        c = CFG["skins"][key]; s.name = key; s.coll = coll; path = os.path.join(ROOT, c["file"]); slim = c["slim_arms"]; s.aw = 3 if slim else 4
        im = bpy.data.images.load(path, check_existing=True)
        if tuple(im.size) != (64, 64): raise SystemExit(f"{c['file']} must be a 64x64 skin, found {tuple(im.size)}")
        s.rig_up(); s.mat = textured(key + " skin", path); s.mat.use_backface_culling = False; s.build()
        s.face = {}
        if c["face_rig"]:
            sk, bw, mo = flat(key + " lid", skin_col), flat(key + " brow", brow_col), flat(key + " mouth", "#7a2f2a"); f = -.25
            for sd, x in (("L", 2 * PX), ("R", -2 * PX)):
                s.face["lid" + sd] = s.on_head(cube("lid", (2.04 * PX, .012, 2.04 * PX), sk, (0, 0, -1.02 * PX)), (x, f - .004, 1.75 + .002)); s.face["brow" + sd] = s.on_head(cube("brow", (2.1 * PX, .02, .75 * PX), bw), (x, f - .012, 1.75 + .85 * PX))
            s.face["mouth"] = s.on_head(cube("mouth", (2 * PX, .012, PX), mo), (0, f - .002, 1.5 + 1.0 * PX))
        A.key(s.rig, "hide_render", 0, frame=1, v=0, mode="CONSTANT")
    # ---- rig
    def rig_up(s):
        d = bpy.data.armatures.new(s.name + " rig"); s.rig = add(s.name, d, s.coll); bpy.context.view_layer.objects.active = s.rig; bpy.ops.object.mode_set(mode="EDIT"); e = d.edit_bones; ax = (4 + s.aw / 2) * PX
        def bone(n, h, t, p=None, roll_x=True, deform=True):
            b = e.new(n); b.head, b.tail = h, t; b.parent = e[p] if p else None; b.use_deform = deform; v = (b.tail - b.head).normalized(); b.align_roll(Vector((1, 0, 0)).cross(v)); return b
        bone("root", (0, 0, 0), (0, .5, 0), deform=False); bone("hips", (0, 0, HIP), (0, 0, HIP + .25), "root"); bone("chest", (0, 0, 1.0), (0, 0, 1.5), "hips"); bone("head", (0, 0, 1.5), (0, 0, 2.0), "chest")
        for sd, x in (("L", 1), ("R", -1)):
            bone("arm." + sd, (x * ax, 0, 1.375), (x * ax, 0, 1.125), "chest"); bone("fore." + sd, (x * ax, 0, 1.125), (x * ax, 0, .75), "arm." + sd)
            lx = x * 2 * PX; bone("thigh." + sd, (lx, 0, HIP), (lx, -.012, .4375), "hips"); bone("shin." + sd, (lx, -.012, .4375), (lx, 0, ANKLE), "thigh." + sd); bone("foot." + sd, (lx, 0, ANKLE), (lx, .15, ANKLE)); bone("knee." + sd, (lx, -1.2, .45), (lx, -1.05, .45), "root", deform=False)
        s.rest = {b.name: b.head.copy() for b in e}; bpy.ops.object.mode_set(mode="POSE")
        for b in s.rig.pose.bones: b.rotation_mode = "XYZ"
        for sd in "LR":
            c = s.rig.pose.bones["shin." + sd].constraints.new("IK"); c.target = c.pole_target = s.rig; c.subtarget, c.pole_subtarget, c.chain_count, c.use_stretch = "foot." + sd, "knee." + sd, 2, False
        s.rig.pose.bones["hips"].location.y = -.15; best = {}
        for deg in range(-180, 180, 15):
            for sd in "LR": s.rig.pose.bones["shin." + sd].constraints[0].pole_angle = R(deg)
            bpy.context.view_layer.update()
            for sd in "LR": k = s.rig.pose.bones["shin." + sd].head; best[sd] = min(best.get(sd, (9, 0)), (k.y + 3 * abs(k.x - s.rest["shin." + sd].x), deg))
        for sd in "LR": s.rig.pose.bones["shin." + sd].constraints[0].pole_angle = R(best[sd][1])
        s.rig.pose.bones["hips"].location.y = 0
        bpy.ops.object.mode_set(mode="OBJECT"); s.rig.show_in_front = True
    # ---- skin
    def build(s):
        V, F, UV, W = [], [], [], []; aw = s.aw
        def uvbox(part, slim_part):
            u, v, w, h, d = BOX[part]; w = aw if slim_part else w; return u, v, w, h, d
        def limb(part, cx, z0, rows, weights, grow=0., slim_part=False):
            u, v, w, h, d = uvbox(part, slim_part); hw, hd = w * PX / 2 + grow, d * PX / 2 + grow; first = len(V); top = z0 + h * PX
            for r in rows:                                                         # rows are pixels above the bottom of the part
                z = z0 + r * PX + (grow if r == h else -grow if r == 0 else 0)
                for x, y in ((-hw, hd), (-hw, -hd), (hw, -hd), (hw, hd)): V.append((cx + x, y, z)); W.append(weights(r))
            U = [u, u + d, u + d + w, u + 2 * d + w, u + 2 * d + 2 * w]; q = lambda a, b: (a / 64, 1 - b / 64); e = .02
            for i in range(len(rows) - 1):
                y0, y1 = v + d + h - rows[i], v + d + h - rows[i + 1]
                for k in range(4):
                    a, b = first + i * 4 + k, first + i * 4 + (k + 1) % 4; F.append((a, b, b + 4, a + 4)); UV.extend((q(U[k] + e, y0 - e), q(U[k + 1] - e, y0 - e), q(U[k + 1] - e, y1 + e), q(U[k] + e, y1 + e)))
            t = first + (len(rows) - 1) * 4; F.append((t + 1, t + 2, t + 3, t)); UV.extend((q(u + d + e, v + d - e), q(u + d + w - e, v + d - e), q(u + d + w - e, v + e), q(u + d + e, v + e)))
            F.append((first, first + 3, first + 2, first + 1)); UV.extend((q(u + d + w + e, v + e), q(u + d + 2 * w - e, v + e), q(u + d + 2 * w - e, v + d - e), q(u + d + w + e, v + d - e)))
        def leg(sd):
            def f(r):
                a = 1 - sm(1.4, 2.6, r); k = sm(5, 9, r); return {"foot." + sd: a, "shin." + sd: (1 - a) * (1 - k), "thigh." + sd: (1 - a) * k}
            return f
        def arm(sd): return lambda r: {"fore." + sd: 1 - sm(4.2, 7.8, r), "arm." + sd: sm(4.2, 7.8, r)}
        torso = lambda r: {"hips": 1 - sm(1, 7, r), "chest": sm(1, 7, r)}
        LR, AR, TR = (0, 1.4, 2, 2.6, 5, 6, 7, 8, 9, 12), (0, 4.2, 5.1, 6, 6.9, 7.8, 12), (0, 1, 2.5, 4, 5.5, 7, 12)
        for g, names in ((0, ("head", "body", "arm", "leg")), (.32 * PX, ("hat", "jacket", "sleeve", "pants"))):
            limb(names[0], 0, 1.5, (0, 8), lambda r: {"head": 1}, g * 1.5); limb(names[1], 0, .75, TR, torso, g)
            for sd, x in (("L", 1), ("R", -1)): limb(f"{names[2]}_{sd.lower()}", x * (4 + aw / 2) * PX, .75, AR, arm(sd), g, True); limb(f"{names[3]}_{sd.lower()}", x * 2 * PX, 0, LR, leg(sd), g * .8)
        m = bpy.data.meshes.new(s.name + " body"); m.from_pydata(V, [], F); uv = m.uv_layers.new(name="UV")
        for i, c in enumerate(UV): uv.data[i].uv = c
        ca = m.color_attributes.new("shade", "FLOAT_COLOR", "CORNER"); ca.data.foreach_set("color", np.tile(np.array((1, .006, 0, 1), np.float32), len(m.loops))); m.materials.append(s.mat); m.update()
        s.body = add(s.name + " body", m, s.coll, parent=s.rig); gr = {}
        for i, w in enumerate(W):
            for b, x in w.items():
                if x > 0: gr.setdefault(b, s.body.vertex_groups.new(name=b) if b not in gr else gr[b]).add([i], x, "REPLACE")
        mo = s.body.modifiers.new("Rig", "ARMATURE"); mo.object = s.rig
    def on_bone(s, mesh, bone, world, rot=(0, 0, 0), scale=1, name=None):
        o = add(name or mesh.name, mesh, s.coll); o.parent, o.parent_type, o.parent_bone = s.rig, "BONE", bone; b = s.rig.data.bones[bone]
        o.matrix_parent_inverse = (b.matrix_local @ Matrix.Translation((0, b.length, 0))).inverted(); o.location, o.rotation_euler = world, rot; o.scale = (scale,) * 3; return o
    def on_head(s, mesh, at): return s.on_bone(mesh, "head", at)
    # ---- low-level keys. Angles in degrees: forward swing +, outward raise +, twist +
    def rot(s, t, bone, fwd=0, out=0, twist=0, mode="BEZIER"):
        up = bone in ("hips", "chest", "head"); sg = 1 if bone.endswith("L") else -1
        if bone.startswith("arm") and fwd > 90: out = -out
        e = (R(fwd), R(twist), R(out)) if up else (R(-fwd), R(twist * sg), R(-out * sg)); A.vec(s.rig, f'pose.bones["{bone}"].rotation_euler', t, e, mode)
    def hips(s, t, x=0, y=0, z=0, mode="BEZIER"): A.vec(s.rig, 'pose.bones["hips"].location', t, (x, z, -y), mode)
    def root(s, t, p, yaw, mode="BEZIER"): A.vec(s.rig, 'pose.bones["root"].location', t, p, mode); A.key(s.rig, 'pose.bones["root"].rotation_euler', 2, t, yaw, mode); s.at = (Vector(p), yaw)
    def foot(s, t, sd, p, yaw, pitch=0, lift=0, mode="BEZIER"):
        r = s.rest["foot." + sd]; A.vec(s.rig, f'pose.bones["foot.{sd}"].location', t, (p[0] - r.x, p[1] - r.y, p[2] + lift), mode); A.vec(s.rig, f'pose.bones["foot.{sd}"].rotation_euler', t, (R(pitch), 0, yaw), mode)
    def spot(s, p, yaw, sd, fwd=0., wide=0.):
        x = (2 * PX + wide) * (1 if sd == "L" else -1); return (p[0] + math.cos(yaw) * x + math.sin(yaw) * fwd, p[1] + math.sin(yaw) * x - math.cos(yaw) * fwd, p[2])
    def look(s, t, yaw=0, up=0, tilt=0): s.rot(t, "head", -up, tilt, yaw)
    def arms(s, t, L=(0, 6, 8), Rr=(0, 6, 8)):                                        # each: shoulder forward, outward, elbow bend
        for sd, a in (("L", L), ("R", Rr)): s.rot(t, "arm." + sd, a[0], a[1], a[3] if len(a) > 3 else 0); s.rot(t, "fore." + sd, a[2], a[4] if len(a) > 4 else 0)
    def mood(s, t, brow=0, brow_tilt=0, mouth=.35, wide=1., lid=.0):
        """brow: raise in pixels. mouth: 0 closed .. 2 open. lid: 0 open eyes .. 1 shut."""
        if not s.face: return
        for sd, g in (("L", 1), ("R", -1)):
            A.key(s.face["brow" + sd], "location", 2, t, 1.75 + (.85 + brow) * PX); A.key(s.face["brow" + sd], "rotation_euler", 1, t, R(brow_tilt * g)); s.lids(t, lid)
        A.key(s.face["mouth"], "scale", 2, t, max(.12, mouth)); A.key(s.face["mouth"], "scale", 0, t, wide); A.key(s.face["mouth"], "location", 2, t, 1.5 + (1.35 - max(.12, mouth) * .5) * PX)
    def lids(s, t, v):
        for sd in "LR": A.key(s.face["lid" + sd], "scale", 2, t, max(.001, v)); A.key(s.face["lid" + sd], "scale", 1, t, 1 if v > .05 else .001)
    def blink(s, t): 
        if s.face: s.lids(t - .07, 0); s.lids(t, 1); s.lids(t + .04, 1); s.lids(t + .13, 0)
    # ---- moves
    def stand(s, t, p, yaw, wide=.02):
        s.root(t, p, yaw); s.hips(t, z=-.012); s.rot(t, "hips"); s.rot(t, "chest"); s.look(t); s.arms(t)
        for sd in "LR": s.foot(t, sd, s.spot(p, yaw, sd, 0, wide), yaw)
        s.stance = {sd: (s.spot(p, yaw, sd, 0, wide), yaw) for sd in "LR"}
    def go(s, p0, p1, b0, b1, run=False, per_beat=None, ground=None, arms=True, lean=None, first="L", curve=None):
        """Walk or run from p0 to p1 (or along curve(u) -> x, y) between two beats; a foot lands on every step and stays put until it lifts."""
        per = per_beat or (2 if run else 1); n = max(1, round((b1 - b0) * per)); dt = (b1 - b0) * BEAT / n; t0 = B(b0); p0 = Vector(p0); p1 = Vector(p1) if p1 else p0; d = p1 - p0
        gz = ground or (lambda x, y: p0.z); at = (lambda u: Vector((*curve(u), 0))) if curve else (lambda u: Vector((*(p0 + d * u).xy, 0)))
        def yaw(u): q = at(u + .01) - at(u - .01); return math.atan2(q.x, -q.y)
        base = yaw(0); near = lambda a, r: r + (a - r + math.pi) % (2 * math.pi) - math.pi
        ys = [base]
        for i in range(1, n + 3): ys.append(near(yaw(i / n), ys[-1]))
        yw = lambda u: ys[0] if u <= 0 else ys[min(len(ys) - 1, int(u * n))] + (ys[min(len(ys) - 1, int(u * n) + 1)] - ys[min(len(ys) - 1, int(u * n))]) * (u * n - int(u * n))
        length = sum((at((i + 1) / 50) - at(i / 50)).length for i in range(50)); step = length / n; hold = .62 if run else 1.0; put = lambda u: (lambda q: (q.x, q.y, gz(q.x, q.y)))(at(u))
        half = min(step * hold / 2, .42); drop = LEG - math.sqrt(LEG ** 2 - half ** 2); order = [first, "R" if first == "L" else "L"]
        for i in range(n + 1): s.root(t0 + i * dt, put(i / n), yw(i / n), "LINEAR")
        for k in range(-1, n + 1):
            sd = order[k % 2]; land = t0 + k * dt; u = (k + hold / 2) / n; g = s.spot(put(u), yw(u), sd); s.foot(land, sd, g, yw(u)); s.foot(land + hold * dt, sd, g, yw(u))
            u2 = (k + 2 + hold / 2) / n; um = (u + u2) / 2 + (.1 / n if run else 0); a, b, m = put(u), put(u2), put(um)
            s.foot(land + hold * dt + (2 - hold) * dt * .5, sd, s.spot((m[0], m[1], max(a[2], b[2])), yw(um), sd), yw(um), 38 if run else 16, .3 if run else .13)
            if run: e = put(u + (u2 - u) * .2); s.foot(land + hold * dt + (2 - hold) * dt * .16, sd, s.spot((e[0], e[1], a[2]), yw(u), sd), yw(u), 34, .12)
            if k < 0: continue
            s.hips(land, z=-drop - (.045 if run else .02)); s.hips(land + dt * .3, z=-drop - (.085 if run else .0)); s.hips(land + dt * .78, z=(-drop - .03 if run else -.02)); sg = 1 if sd == "L" else -1; tw = 9 if run else 6
            s.rot(land, "hips", 0, 0, -tw * sg * .6); s.rot(land, "chest", (lean if lean is not None else 13 if run else 3), 0, tw * sg)
            if arms:
                sw, el = (58, 78) if run else (30, 16); s.arms(land, (-sw * sg, 7, el), (sw * sg, 7, el))
        s.at = (Vector(put(1)), yw(1))
    def step_to(s, t0, t1, p, yaw, wide=.02, lift=.1):
        """Turn or shift by lifting one foot, then the other."""
        old = s.stance; mid = (t0 + t1) / 2; o = s.at; s.root(t0, o[0], o[1]); s.root(t1, p, yaw)
        for sd, a, b in (("L", t0, mid), ("R", mid, t1)):
            q, y0 = old[sd]; g = s.spot(p, yaw, sd, 0, wide); s.foot(a, sd, q, y0); s.foot((a + b) / 2, sd, tuple((u + v) / 2 for u, v in zip(q, g)), (y0 + yaw) / 2, 10, lift); s.foot(b, sd, g, yaw); s.foot(t1, sd, g, yaw); s.stance[sd] = (g, yaw)
    def bounce(s, b0, b1, deep=.07, sway=.03):
        for i in range(int((b1 - b0) * 2) + 1): s.hips(B(b0 + i / 2), x=sway * (1 if (i // 2) % 2 else -1), z=-.02 if i % 2 else -deep)
    def jump(s, t, high=.5, dur=.42):
        p, yaw = s.at; s.hips(t - .12, z=-.14); s.hips(t, z=-.02); s.root(t - .02, p, yaw); s.root(t + dur / 2, (p[0], p[1], p[2] + high), yaw); s.root(t + dur, p, yaw); s.hips(t + dur, z=-.02); s.hips(t + dur + .08, z=-.13); s.hips(t + dur + .25, z=-.015)
        for sd in "LR":
            g, y = s.stance[sd]; s.foot(t - .02, sd, g, y); s.foot(t + dur / 2, sd, g, y, 22, high * 1.12); s.foot(t + dur, sd, g, y)
        s.at = (Vector(p), yaw)
    def dance(s, p, yaw, b0, b1, style=0, flip=1):
        """Side steps on the beat with matching arm waves."""
        s.stand(B(b0) if b0 > 0 else 0, p, yaw, .05); n = int(b1 - b0); c, sn = math.cos(yaw), math.sin(yaw); off = 0.
        spots = {sd: s.spot(p, yaw, sd, 0, .05) for sd in "LR"}
        for i in range(n):
            t, dr = B(b0 + i), (1 if i % 4 < 2 else -1) * flip; lead = ("L" if dr > 0 else "R") if i % 2 == 0 else ("R" if dr > 0 else "L"); g0 = spots[lead]; g1 = (g0[0] + c * .26 * dr, g0[1] + sn * .26 * dr, g0[2]); h = BEAT
            other = "R" if lead == "L" else "L"; s.foot(t, lead, g0, yaw); s.foot(t + h * .35, lead, tuple((a + b) / 2 for a, b in zip(g0, g1)), yaw, 14, .13); s.foot(t + h * .72, lead, g1, yaw); s.foot(t, other, spots[other], yaw); s.foot(t + h * .72, other, spots[other], yaw); spots[lead] = g1
            off += .13 * dr; s.root(t + h * .72, (p[0] + c * off, p[1] + sn * off, p[2]), yaw); s.hips(t, z=-.1); s.hips(t + h * .45, z=-.035); u = 1 if i % 2 else -1
            s.rot(t, "hips", 0, 5 * u, 8 * u); s.rot(t, "chest", 3, -6 * u, -12 * u); s.look(t, 9 * u, 4, 7 * u)
            if style == 0: s.arms(t, (150 if u > 0 else 35, 24, 28 if u > 0 else 80), (35 if u > 0 else 150, 24, 80 if u > 0 else 28))
            elif style == 1: s.arms(t, (60, 40 + 45 * (u > 0), 70), (60, 40 + 45 * (u < 0), 70))
            else: s.arms(t, (165, 18 + 16 * u, 18), (165, 18 - 16 * u, 18))
        s.at = (Vector((p[0] + c * off, p[1] + sn * off, p[2])), yaw); s.stance = {sd: (spots[sd], yaw) for sd in "LR"}
        t = B(b1); s.hips(t, z=-.085)
