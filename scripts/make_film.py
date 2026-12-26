"""Renders whatever is missing, adds the final look and captions, encodes the film and checks it.
Run: python scripts/make_film.py [vertical]"""
import json, os, subprocess as sp, sys, time
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); os.chdir(ROOT); V = "_vertical" if "vertical" in sys.argv[1:] else ""
BL = os.environ.get("BLENDER", r"C:\Program Files\Blender Foundation\Blender 5.3\blender.exe"); LAST = json.load(open("scenes/shots.json"))["last"]; SMP = "8"
fr, fin, out = f"renders/frames{V}", f"renders/final{V}", f"output/music_video{V}.mp4"; os.makedirs(fr, exist_ok=True); os.makedirs("output", exist_ok=True)
missing = lambda: [f for f in range(1, LAST + 1) if not os.path.exists(f"{fr}/{f:04d}.png")]
finish = lambda workers, must=True: sp.run([sys.executable, "scripts/finish_frames.py", "--in", fr, "--out", fin, "--new", "--workers", str(workers)], check=must, stdout=sp.DEVNULL)
t = time.time()
for attempt in range(4):
    m = missing()
    if not m: break
    print(f"RENDER {len(m)} frames to go (attempt {attempt + 1})", flush=True)
    with open(f"renders/render{V}.log", "a") as log:
        p = sp.Popen([BL, "--background", f"scenes/music_video{V}.blend", "--python", "scripts/render_frames.py", "--", fr, "100", SMP, "1", str(LAST)], stdout=log, stderr=log)
        while p.poll() is None: time.sleep(45); finish(2, False)      # progress only; the full pass below must succeed
if missing(): sys.exit(f"STOPPED: {len(missing())} frames could not be rendered; see renders/render{V}.log")
finish(6); print("FINISHED look and captions", flush=True)
for args in (["scripts/encode.py", "--", fin, out], ["scripts/check_video.py", "--", out]):
    r = sp.run([BL, "--background", "--factory-startup", "--python"] + args, capture_output=True, text=True); print("\n".join(x for x in r.stdout.splitlines() if x.startswith(("VIDEO", "CHECK", "Error"))) or r.stdout[-800:] + r.stderr[-800:], flush=True)
print("DONE", round((time.time() - t) / 60, 1), "minutes", flush=True)
