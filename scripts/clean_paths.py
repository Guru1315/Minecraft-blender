"""Removes personal folder names that Blender stores in a project's window layout (not in the scene), so the file can be shared.
Run with Blender's own Python: "<Blender>/5.3/python/bin/python.exe" scripts/clean_paths.py scenes/music_video.blend ..."""
import io, os, re, sys
import zstandard
USER = re.compile(rb"[A-Za-z]:[\\/]+Users[\\/][^\x00]{0,400}")
for p in sys.argv[1:]:
    raw = open(p, "rb").read(); packed = raw[:4] == b"\x28\xb5\x2f\xfd"; b = zstandard.ZstdDecompressor().stream_reader(io.BytesIO(raw), read_across_frames=True).read() if packed else raw
    c, n = USER.subn(lambda m: b"\x00" * len(m.group(0)), b)                    # same length, so the file's structure is unchanged
    if n: open(p + ".tmp", "wb").write(zstandard.ZstdCompressor(level=9).compress(c) if packed else c); os.replace(p + ".tmp", p)
    print(p, "paths removed:", n)
