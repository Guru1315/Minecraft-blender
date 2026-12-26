"""Joins test frames into one labelled picture. Usage: python scripts/sheet.py <folder> [columns]"""
import os, sys
from PIL import Image, ImageDraw
d = sys.argv[1]; cols = int(sys.argv[2]) if len(sys.argv) > 2 else 4; fs = sorted(f for f in os.listdir(d) if f.endswith(".png") and f[:4].isdigit() and "part" not in f); ims = [Image.open(os.path.join(d, f)).convert("RGB") for f in fs]; w, h = ims[0].size
sh = Image.new("RGB", (w * cols, h * -(-len(ims) // cols)))
for i, (f, m) in enumerate(zip(fs, ims)): ImageDraw.Draw(m).text((4, 3), f[:4], fill=(255, 255, 0)); sh.paste(m, (i % cols * w, i // cols * h))
sh.save(d.rstrip("/\\") + "_sheet.png"); print(sh.size, len(ims))
