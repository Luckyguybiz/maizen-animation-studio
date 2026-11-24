#!/usr/bin/env bash
# The whole second video: the plans made again (they pick up the voice takes and the music that exist), every part
# drawn by the engine (1920x1080, 30 fps, a contact sheet each), then the parts joined into one film with one encode
# (x264 CRF 18) and the sound brought to -14 LUFS.
#
#   bash ep2-beach/tools/build-film.sh [part ...]       (from the series folder; no parts = all)
set -euo pipefail
cd "$(dirname "$0")"
EP="$(cd .. && pwd)"
ENGINE="$(cd ../../../sancho-engine && pwd)"
PARTS=("$@")
[ ${#PARTS[@]} -eq 0 ] && PARTS=(part12 part2v part3 part4 part4m part5 part6 part7 part8 part8s part8b part9)

plans() { for s in part12.py part2v.py part3.py part45.py part678.py part4m8s.py part9.py; do python "$s"; done; }
plans                                                    # the plans pick up the voice takes and grow to fit them
E:/ai-voice/.venv/Scripts/python.exe make-music.py      # the music follows the plans' lengths
plans                                                    # and the plans pick up the music

for p in "${PARTS[@]}"; do
  echo "== render $p"
  rm -f "$EP/scenes/$p/$p.mp4"                           # an old video must never pass for a new one
  ( cd "$ENGINE" && node packages/backends/own/tools/render-blocky.ts "$EP/scenes/$p/plan.json" "$EP/scenes/$p/$p.mp4" \
      --lib "$EP/lib" 2>&1 | grep -v -i "experimental\|trace-warn\|кадров" | tail -3 ) || true
  # the contact sheet hung once after all the shots were drawn: sheets are made apart (stills), not in the render
  [ -f "$EP/scenes/$p/$p.mp4" ] || { echo "no video for $p"; exit 1; }
done

# join every part that has a video, in story order
LIST="$EP/scenes/film-list.txt"
: > "$LIST"
for p in part12 part2v part3 part4 part4m part5 part6 part7 part8 part8s part8b part9; do
  [ -f "$EP/scenes/$p/$p.mp4" ] && echo "file '$EP/scenes/$p/$p.mp4'" >> "$LIST"
done
OUT="$EP/film/ep2-beach.mp4"
mkdir -p "$EP/film"
ffmpeg -hide_banner -loglevel error -y -f concat -safe 0 -i "$LIST" \
  -c:v libx264 -preset slow -crf 18 -pix_fmt yuv420p -r 30 \
  -af "loudnorm=I=-14:TP=-1.5:LRA=11" -c:a aac -b:a 192k -ar 48000 "$OUT"
ffprobe -v error -show_entries format=duration -of default=nw=1 "$OUT"
echo "film: $OUT"
