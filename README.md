# Block-world music video

A 60-second, 23-shot animated film in a Minecraft-like block style, cut to `assets/audio/song.mpeg`.
Two friends leave their ship, find treasure in a crystal cave, drift across a lantern lake, dance on deck and end under fireworks above a blossom village.

| What | Where |
|---|---|
| Final video | `output/music_video.mp4` |
| Editable Blender project | `scenes/music_video.blend` |
| Captions | `captions/captions.ass` (used by the film) and `captions/captions.srt` |
| Settings | `config.json` |
| Scripts | `scripts/` |

## If you downloaded this from GitHub

These are left out of the repository:

- **The song.** Add your copy as `assets/audio/song.mpeg` before building or encoding.
- **The reference video.** It is not needed to make the film.
- **`renders`** (about 10 GB of frames) and **`tools`** (Whisper and its 3.1 GB model). The scripts make the frames again, and Whisper is only needed to transcribe a song.

Run `scripts/make_textures.py` with `--keep-skins`, as shown below, to keep the skins that come with the project.

## Make the video again

One command does everything after the scene is built: render, captions, encoding and checks. It continues from finished frames if it is interrupted.

```powershell
python scripts/make_film.py
```

Or run the steps yourself:

Run these in PowerShell from this folder. A full render takes about 2 hours on this laptop. The first line is needed once per window.

```powershell
$blender = "C:\Program Files\Blender Foundation\Blender 5.3\blender.exe"
```
```powershell
python scripts/make_textures.py --keep-skins
```
```powershell
& $blender --background --factory-startup --python scripts/analyse_audio.py
```
```powershell
& $blender --background --factory-startup --python scripts/build_scene.py
```
```powershell
& $blender --background scenes/music_video.blend --python scripts/render_frames.py -- renders/frames 100 8 1 1801
```
```powershell
python scripts/finish_frames.py
```
```powershell
& $blender --background --factory-startup --python scripts/encode.py -- renders/final output/music_video.mp4
```

The render can be stopped and started again: finished frames are kept. After changing anything in the 3D scene, delete the affected frames in `renders/frames` first.

Python needs `numpy` and `pillow`. Everything else runs inside Blender.

## Correct the captions

1. Open `captions/captions.ass` in a text editor or Aegisub. Each `Dialogue:` line is one word with its start time, end time and colour (`Cream`, `Pink` or `Gold`).
2. Change the text or times and save.
3. Run `python scripts/make_film.py`. The 3D frames are not rendered again, and only the frames showing a changed word are redone before encoding.

`captions.srt` is a plain copy for players and upload sites. `finish_frames.py` updates it from the `.ass` file, so edit only the `.ass` file.

**Where the words came from**

- **0:00 to 0:33:** read from the reference video's on-screen captions. The reference uses the same recording, and its picture lines up with this song from 12.09 s onward. Start times were moved to the nearest sung onset.
- **0:33 to 0:56:** transcribed on this computer by Whisper large-v3 in two passes, one on the full mix and one with the singing brought forward. On the part with known words, the passes matched 30 and 31 of 39 words, so expect some mistakes. Lines marked `CHECK` in the `.ass` file are the ones the passes disagreed on or that have no certain spelling. The mark is not shown in the film.
- **0:56 to 1:00:** Whisper heard no words.

If the `tools` folder is missing, set Whisper up first (downloads about 3.2 GB):

```powershell
python -m venv tools/whisper-env
```
```powershell
tools/whisper-env/Scripts/python.exe -m pip install faster-whisper==1.2.1
```
```powershell
tools/whisper-env/Scripts/python.exe -c "from huggingface_hub import snapshot_download as d; d('Systran/faster-whisper-large-v3', local_dir='tools/whisper-large-v3')"
```

To transcribe again, or for another song (needs about 4 GB of free memory and roughly 10 minutes per pass):

```powershell
tools/whisper-env/Scripts/python.exe scripts/transcribe.py full,voice ta
```
```powershell
python scripts/compare_words.py captions/whisper_full_ta.json captions/whisper_voice_ta.json
```

The `tools` folder holds Whisper and its 3.1 GB model. The film does not need it, so it can be deleted once the captions are final.

## Use your own skins

Replace `assets/skins/character1.png` and `character2.png` with standard 64x64 skins, then in `config.json`:

- set `slim_arms` to match the skin (3-pixel or 4-pixel arms)
- set `face_rig` to `false`, unless the skin has eyes in the same place as the originals. The moving eyelids, eyebrows and mouth are separate pieces placed for the original faces.

Then rebuild, render, finish and encode. Do not run `make_textures.py` without `--keep-skins`, because it repaints both skins.

## Vertical version

```powershell
& $blender --background --factory-startup --python scripts/build_scene.py -- vertical
```
```powershell
& $blender --background scenes/music_video_vertical.blend --python scripts/render_frames.py -- renders/frames_vertical 100 8 1 1801
```
```powershell
python scripts/finish_frames.py --in renders/frames_vertical --out renders/final_vertical
```
```powershell
& $blender --background --factory-startup --python scripts/encode.py -- renders/final_vertical output/music_video_vertical.mp4
```

## Quality checks

```powershell
& $blender --background scenes/music_video.blend --python scripts/check_motion.py
```
```powershell
& $blender --background --factory-startup --python scripts/check_video.py -- output/music_video.mp4
```

The first measures foot sliding and leg reach on every frame. The second checks size, length and sound timing of the finished file. This one looks for anything solid blocking the camera, so run it after moving a camera and before a long render:

```powershell
& $blender --background scenes/music_video.blend --python scripts/check_camera.py
```

This one finds frames where scenery hides a character or a light speck gets too big:

```powershell
& $blender --background scenes/music_video.blend --python scripts/check_view.py
```

This one scans all finished frames for glitches and saves contact sheets of the whole film in `renders`:

```powershell
python scripts/review.py
```

## What was taken from the reference

- **Captions:** one word at a time, popping in slightly oversized, in chunky pixel letters with a dark raised edge, in cream, pink and gold.
- **Cutting:** most shots last 4 to 8 beats (2 to 4 seconds) and change on the beat, with whip pans, warm flashes and circular wipes at the bigger changes.
- **Places and light:** orange sunset with a galleon, a dark cave with coloured light, a blue night lake with lanterns and a crescent moon, and gold treasure.
- **Camera:** slow push-ins and side tracking, over-the-shoulder pairs, and low angles for dancing.

The story, sets, characters and choreography are new. The reference is square and 46.6 seconds long; this film is 16:9 and 60 seconds.

## Inputs that were not supplied

- **Minecraft world:** none was given, and no Java or Bedrock worlds were found in the usual folders on this computer. The harbour, cave, lake and village are original block-built sets. No world importer is included.
- **Character skins:** none were given. Both skins are original and painted by `make_textures.py`.
- **Reference video:** no path was given, so the WhatsApp video in the project folder was used. It shows the same style and song.

## Good to know

- FFmpeg is not installed as a separate program on this computer. The video is encoded with the FFmpeg built into Blender, and captions are drawn by `finish_frames.py`.
- All block textures, skins, models and the caption lettering were made for this project. No Minecraft game files are used.
- The song belongs to its owners. Check that you have the rights before posting the video publicly.
