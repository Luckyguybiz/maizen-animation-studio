#!/usr/bin/env bash
# Join the probe's frames (probe.py) with JJ's two takes and the game sounds of the dive.
#   bash mux_probe.sh <frames dir> <out.mp4>
set -euo pipefail
FR="$1"; OUT="$2"
ROOT="$(cd "$(dirname "$0")/../../.." && pwd)"
L1="E:/ai-voice/work/ep9/takes/931258926b2e240716d5.wav"    # JJ: Hey! What was THAT?!   (frame 12)
L2="E:/ai-voice/work/ep10/takes/c5748ef8b0bcea02c30a.wav"   # JJ: My own sister wants to EAT me!   (frame 214)
BAT="$ROOT/series/sounds/mob/bat/takeoff.ogg"               # the dive starts (82), the lift (162)
HIT="$ROOT/series/sounds/damage/fallsmall.ogg"              # the contact (156)
ms() { echo $(( ($1 - 1) * 1000 / 30 )); }
ffmpeg -y -loglevel error -framerate 30 -i "$FR/f_%04d.png" -i "$L1" -i "$L2" -i "$BAT" -i "$BAT" -i "$HIT" \
  -filter_complex "\
[1:a]adelay=$(ms 12)|$(ms 12)[a1];\
[2:a]adelay=$(ms 214)|$(ms 214)[a2];\
[3:a]volume=0.6,adelay=$(ms 82)|$(ms 82)[a3];\
[4:a]volume=0.5,adelay=$(ms 162)|$(ms 162)[a4];\
[5:a]volume=0.8,adelay=$(ms 156)|$(ms 156)[a5];\
[a1][a2][a3][a4][a5]amix=inputs=5:normalize=0:duration=longest,apad[a]" \
  -map 0:v -map "[a]" -shortest -c:v libx264 -pix_fmt yuv420p -crf 18 -preset medium -c:a aac -b:a 192k "$OUT"
echo "written $OUT"
