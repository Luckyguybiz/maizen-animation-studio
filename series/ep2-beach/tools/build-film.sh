#!/usr/bin/env bash
# The whole second video: the plans made again (they pick up the voice takes and the music that exist), every part
# drawn by the engine (1920x1080, 30 fps), then the parts joined into one film with one encode (x264 CRF 18) and the
# sound brought to -14 LUFS.
#
#   bash ep2-beach/tools/build-film.sh [part ...]       (from the series folder; no parts = all of ours)
#   bash ep2-beach/tools/build-film.sh --join           (only join the videos there are, in the film's order)
#
# The order of the film is scenes/film-order.txt, one scene a line (25.11: the old parts part* and the new scenes x* of
# the session «Ночь: пляж, новые сцены», which draws its own x*/<x>.mp4); without it the old order of the twelve parts.
# Only our parts (part*) are drawn here; a new scene joins the film when its video is there.
set -euo pipefail
cd "$(dirname "$0")"
EP="$(cd .. && (pwd -W 2>/dev/null || pwd))"
ENGINE="$(cd ../../../sancho-engine && pwd)"
ORDER_FILE="$EP/scenes/film-order.txt"
if [ -f "$ORDER_FILE" ]; then
  mapfile -t ORDER < <(grep -v '^\s*#' "$ORDER_FILE" | sed 's/\r$//' | grep -v '^\s*$')
else
  ORDER=(part12 part2v part3 part4 part4m part5 part6 part7 part8 part8s part8b part9)
fi
JOIN_ONLY=0
[ "${1:-}" = "--join" ] && { JOIN_ONLY=1; shift; }
PARTS=("$@")
if [ ${#PARTS[@]} -eq 0 ]; then
  for p in "${ORDER[@]}"; do [[ "$p" == part* ]] && PARTS+=("$p"); done
fi

if [ $JOIN_ONLY -eq 0 ]; then
plans() { for s in part12.py part2v.py part3.py part45.py part678.py part4m8s.py part9.py; do python "$s"; done; }
plans                                                    # the plans pick up the voice takes and grow to fit them
E:/ai-voice/.venv/Scripts/python.exe make-music.py      # the music follows the plans' lengths
plans                                                    # and the plans pick up the music

for p in "${PARTS[@]}"; do
  echo "== render $p"
  rm -f "$EP/scenes/$p/$p.mp4"                           # an old video must never pass for a new one
  ( cd "$ENGINE" && node packages/backends/own/tools/render-blocky.ts "$EP/scenes/$p/plan.json" "$EP/scenes/$p/$p.mp4" \
      --lib "$EP/lib" 2>&1 | grep -v -i "experimental\|trace-warn\|кадров" | tail -3 ) || true
  [ -f "$EP/scenes/$p/$p.mp4" ] || { echo "no video for $p"; exit 1; }
done

fi

# join every scene that has a video, in story order
LIST="$EP/scenes/film-list.txt"
: > "$LIST"
for p in "${ORDER[@]}"; do
  if [ -f "$EP/scenes/$p/$p.mp4" ]; then echo "file '$EP/scenes/$p/$p.mp4'" >> "$LIST"; else echo "!! no video for $p: left out"; fi
done
OUT="$EP/film/ep2-beach.mp4"
mkdir -p "$EP/film"
# the film is written beside it and takes the real name only when whole (25.11.2026: the join wrote over the film the
# manager was watching on the review site for 4.5 min: the player broke and the site hid the note button)
TMP="$OUT.tmp"
ffmpeg -hide_banner -loglevel error -y -f concat -safe 0 -i "$LIST" \
  -vf "scale=1920:1080:flags=lanczos,setsar=1" -c:v libx264 -preset slow -crf 18 -pix_fmt yuv420p -r 30 \
  -af "aresample=48000,loudnorm=I=-14:TP=-1.5:LRA=11" -c:a aac -b:a 192k -ar 48000 -movflags +faststart -f mp4 "$TMP"
mv -f "$TMP" "$OUT"
ffprobe -v error -show_entries format=duration -of default=nw=1 "$OUT"
echo "film: $OUT"
