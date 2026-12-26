"""Joins finished frames and the song into an H.264 / AAC .mp4 with the FFmpeg built into Blender.
Run: blender --background --factory-startup --python scripts/encode.py -- <frames folder> <output.mp4> [first last]"""
import bpy, json, os, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); CFG = json.load(open(os.path.join(ROOT, "config.json"), encoding="utf-8")); a = sys.argv[sys.argv.index("--") + 1:]; folder, out = (os.path.abspath(x) for x in a[:2]); last_all = json.load(open(os.path.join(ROOT, "scenes", "shots.json")))["last"]; first, last = (int(a[2]), int(a[3])) if len(a) > 3 else (1, last_all)
miss = [f for f in range(first, last + 1) if not os.path.exists(os.path.join(folder, f"{f:04d}.png"))]
if miss: sys.exit(f"{len(miss)} frames are missing, starting with {miss[:5]}. Run render_frames.py and finish_frames.py first.")
s = bpy.context.scene; s.render.fps = CFG["fps"]; ed = s.sequence_editor_create().strips; st = ed.new_image("frames", os.path.join(folder, f"{first:04d}.png"), 1, 1)
for f in range(first + 1, last + 1): st.elements.append(f"{f:04d}.png")
snd = ed.new_sound("song", os.path.join(ROOT, CFG["audio"]), 2, 2 - first); s.frame_start, s.frame_end = 1, last - first + 1
s.render.resolution_x, s.render.resolution_y, s.render.resolution_percentage = st.elements[0].orig_width, st.elements[0].orig_height, 100; s.view_settings.view_transform, s.view_settings.look = "Standard", "None"
im = s.render.image_settings
if hasattr(im, "media_type"): im.media_type = "VIDEO"
im.file_format = "FFMPEG"; v = s.render.ffmpeg; v.format, v.codec, v.constant_rate_factor, v.ffmpeg_preset, v.gopsize = "MPEG4", "H264", "HIGH", "GOOD", CFG["fps"]; v.audio_codec, v.audio_bitrate, v.audio_mixrate = "AAC", 256, 48000
s.render.filepath = out; s.render.use_file_extension = False; bpy.ops.render.render(animation=True); print("VIDEO", out, last - first + 1, "frames", round(os.path.getsize(out) / 1e6, 1), "MB")
