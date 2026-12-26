#!/bin/bash
# Quick look at chosen moments. Usage: bash scripts/test_frames.sh <name> <percent> <frame,frame,...>
BL="/c/Program Files/Blender Foundation/Blender 5.3/blender.exe"
"$BL" --background scenes/music_video.blend --python scripts/render_frames.py -- "renders/$1" "$2" 8 "$3," 2>&1 | grep -E "^FRAME|Error|Traceback|line " 
