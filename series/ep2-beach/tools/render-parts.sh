#!/usr/bin/env bash
# Draw our parts of the second video (1920x1080, 30 fps) without joining them: each into scenes/<p>/<p>.new.mp4 first,
# put in place of the old video only when it is whole (an old video never passes for a new one, a failed render never
# leaves a part without a video). Run through the studio's queue of the video card:
#   node studio/bin/gpu.mjs run --session ... --label ... -- bash series/ep2-beach/tools/render-parts.sh [part ...]
set -uo pipefail
cd "$(dirname "$0")"
EP="$(cd .. && (pwd -W 2>/dev/null || pwd))"
ENGINE="$(cd ../../../sancho-engine && pwd)"
PARTS=("$@"); [ ${#PARTS[@]} -eq 0 ] && PARTS=(part12 part2v part3 part4 part4m part5 part6 part7 part8 part8s part8b part9)
bad=0
for p in "${PARTS[@]}"; do
  echo "== render $p $(date +%H:%M:%S)"
  rm -f "$EP/scenes/$p/$p.new.mp4"
  ( cd "$ENGINE" && node packages/backends/own/tools/render-blocky.ts "$EP/scenes/$p/plan.json" "$EP/scenes/$p/$p.new.mp4" --lib "$EP/lib" 2>&1 | grep -v -i "experimental\|trace-warn\|кадров" | tail -2 )
  if [ -s "$EP/scenes/$p/$p.new.mp4" ] && ffprobe -v error -show_entries format=duration -of csv=p=0 "$EP/scenes/$p/$p.new.mp4" >/dev/null; then
    mv -f "$EP/scenes/$p/$p.new.mp4" "$EP/scenes/$p/$p.mp4"
    echo "ok $p $(ffprobe -v error -show_entries format=duration -of csv=p=0 "$EP/scenes/$p/$p.mp4") s"
  else
    echo "!! no video for $p"; bad=1
  fi
done
exit $bad
