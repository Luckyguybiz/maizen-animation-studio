#!/bin/zsh
# The film of the third video, 1920x1080: every scene drawn by render-blocky (its words, game sounds and music), the
# scenes joined in the order of the script, the loudness brought to -14 LUFS (at 48 kHz: the loudness filter left 96). One heavy task for the whole film (run it
# through the studio's queue): node studio/bin/gpu.mjs run --label "фильм ep3" -- zsh series/ep3-wolves/tools/render-film.sh
#
#   zsh series/ep3-wolves/tools/render-film.sh [s01 s02 ...]     (only these scenes drawn again; the film joined anew)
#
# Out: series/ep3-wolves/film/parts/<scene>.mp4, series/ep3-wolves/film/ep3-wolves.mp4 (not in git: *.mp4).
set -u
EP=${0:A:h:h}
ENGINE=${EP:h:h}/sancho-engine
LIB=$EP/lib
OUT=$EP/film
mkdir -p $OUT/parts
cd $ENGINE
scenes=(${@:-$(sed -E 's#scenes/([^/]+)/plan.json#\1#' $EP/scenes/film-list.txt)})
for id in $scenes; do
  plan=$EP/scenes/$id/plan.json
  part=$OUT/parts/$id.mp4
  start=$(date +%s)
  caffeinate -dims node --no-warnings packages/backends/own/tools/render-blocky.ts $plan $part.tmp.mp4 --lib $LIB > $OUT/parts/$id.log 2>&1
  code=$?
  if [ $code -eq 0 ] && [ -s $part.tmp.mp4 ]; then mv $part.tmp.mp4 $part; else rm -f $part.tmp.mp4; fi
  echo "$id код $code, $(( $(date +%s) - start )) с"
done
# the film: the parts in their order, joined without encoding again, then the loudness of the whole
list=$OUT/parts/list.txt
: > $list
for id in $(sed -E 's#scenes/([^/]+)/plan.json#\1#' $EP/scenes/film-list.txt); do
  [ -s $OUT/parts/$id.mp4 ] && echo "file '$OUT/parts/$id.mp4'" >> $list
done
ffmpeg -hide_banner -loglevel error -y -f concat -safe 0 -i $list -c copy $OUT/joined.tmp.mp4 || exit 3
ffmpeg -hide_banner -loglevel error -y -i $OUT/joined.tmp.mp4 -c:v copy -af loudnorm=I=-14:TP=-1:LRA=11 -ar 48000 -c:a aac -b:a 256k -movflags +faststart $OUT/ep3-wolves.tmp.mp4 || exit 4
mv $OUT/ep3-wolves.tmp.mp4 $OUT/ep3-wolves.mp4 && rm -f $OUT/joined.tmp.mp4
ffprobe -v error -show_entries format=duration:stream=codec_name,width,height -of compact $OUT/ep3-wolves.mp4
