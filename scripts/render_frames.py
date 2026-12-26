"""Renders numbered PNG frames. Finished frames are skipped, so it can be stopped and started again.
Run: blender --background scenes/music_video.blend --python scripts/render_frames.py -- <folder> <percent> <samples> <first> <last>   (or 10,50,90 instead of first and last)"""
import bpy, sys, os, time
a = sys.argv[sys.argv.index("--") + 1:]; folder, pct, smp = os.path.abspath(a[0]), int(a[1]), int(a[2]); os.makedirs(folder, exist_ok=True)
frames = [int(x) for x in a[3].split(",") if x] if "," in a[3] else list(range(int(a[3]), int(a[4]) + 1)); s = bpy.context.scene; s.render.resolution_percentage = pct; s.eevee.taa_render_samples = smp; s.render.image_settings.compression = 15; s.render.use_sequencer = False
for f in frames:
    out = os.path.join(folder, f"{f:04d}.png")
    if os.path.exists(out): continue
    t = time.time(); s.frame_set(f); s.render.filepath = os.path.join(folder, f"{f:04d}.part.png"); bpy.ops.render.render(write_still=True); os.replace(s.render.filepath, out); print(f"FRAME {f} {time.time() - t:.1f}s", flush=True)
